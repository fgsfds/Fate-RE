"""Compare both distance computations through the original action gates."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as reg

from actor_action_distances import PATHS, placements
from actor_response import actions, sightings, placements as responses
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

RETURNS = (0x17113, 0x1777b, 0x17da0, 0x183c5, 0x18a2e, 0x190a2, 0x196aa)
STACK, ABS = 0x3ff000, 0x602c3
MASK = 0xffffffff


def magnitude(value):
    wrapped = (value + 0x80000000) % (1 << 32) - 0x80000000
    return wrapped if wrapped == -0x80000000 else abs(wrapped)


def exercise(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(ABS, bytes(memory[ABS:ABS + 7]))
    calls = []

    def record(machine, address, size, data):
        calls.append(machine.reg_read(reg.UC_X86_REG_EAX))

    cpu.hook_add(UC_HOOK_CODE, record, begin=ABS, end=ABS)
    for number, ((_, x, y), (_, at, size, _, _)) in enumerate(zip(PATHS, actions(), strict=True)):
        end = y + 27
        limit = 4000 if number % 2 else 3000
        reject = RETURNS[number // 2]
        assert at == end
        cpu.mem_write(x, bytes(memory[x:at + size]))
        actor = 2 + number
        active = DS + 0x7e0f8 + actor
        timer = DS + 0x7f48a + actor
        tile = 0x910 + number
        cpu.mem_write(DS + 0x7abca + 18 * actor, pack('<H', tile))
        index = number + 31
        stacked = number in (0, 1, 10, 11, 12, 13)
        di = 0xaaaa0000 | (index + 1 if stacked else index)
        frame = pack('<III', 0xcccc0000 | actor, 0x55550000 | (index if stacked else index + 1), 11)
        sx, sy = 0x7ffffff3, 0x80000011
        cpu.mem_write(DS + 0x2040a0 + index * 44, pack('<II', sx, sy))
        for dx, dy in ((0, 0), (limit, -limit), (-limit, limit), (limit + 1, 0),
                       (-limit - 1, 1), (1, limit + 1), (-2, -limit - 1),
                       (-0x80000000, 1), (4, -0x80000000)):
            calls.clear()
            for where in (active, timer):
                cpu.mem_write(where - 1, b'\xa5\x00\x5a')
            cpu.mem_write(DS + 0x5ad9c, pack('<I', (sx + dx) & MASK))
            cpu.mem_write(DS + 0x5ad5c, pack('<I', (sy + dy) & MASK))
            cpu.mem_write(STACK, frame)
            cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
            cpu.reg_write(reg.UC_X86_REG_EDI, di)
            cpu.reg_write(reg.UC_X86_REG_EDX, 0x123456)
            early = magnitude(dx) > limit
            target = reject if early or magnitude(dy) > limit else end
            cpu.emu_start(x, target, count=32)
            assert cpu.reg_read(reg.UC_X86_REG_EIP) == target
            assert calls == ([dx & MASK] if early else [dx & MASK, dy & MASK])
            assert cpu.reg_read(reg.UC_X86_REG_EAX) == (magnitude(dx if early else dy) & MASK)
            if target == end:
                cpu.emu_start(end, at + size, count=14)
                assert cpu.reg_read(reg.UC_X86_REG_EIP) == at + size
                assert cpu.reg_read(reg.UC_X86_REG_AX) == tile
                if stacked:
                    assert cpu.reg_read(reg.UC_X86_REG_EBX) == actor
                else:
                    assert cpu.reg_read(reg.UC_X86_REG_ESI) == actor * 9
            for where, expected in ((active, 1), (timer, 30)):
                assert cpu.mem_read(where - 1, 3) == bytes((0xa5, expected if target == end else 0, 0x5a))
            assert cpu.reg_read(reg.UC_X86_REG_EDX) == index * 44
            assert cpu.reg_read(reg.UC_X86_REG_EDI) == di
            assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK and cpu.mem_read(STACK, len(frame)) == frame


def exercise_sight(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    for _, at, size, _, unit in sightings():
        cpu.mem_write(at, bytes(memory[at:at + size]))
        for actor in (-1, 0, 47):
            frame = pack('<III', 0xaaaa0000 | (actor & 0xffff), 0x11112222, 0x33334444)
            cpu.mem_write(STACK, frame)
            cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
            cpu.reg_write(reg.UC_X86_REG_EDI, 0x12345678)
            cpu.reg_write(reg.UC_X86_REG_EAX, 0xff)
            cpu.reg_write(reg.UC_X86_REG_EDX, 0xfe)
            cpu.mem_write(DS + 0x7abca + actor * 18, pack('<H', 0x9b8 + actor))
            stores = ((DS + 0x7e0f8 + actor, 1), (DS + 0x7f48a + actor, 30))
            for where, _ in stores:
                cpu.mem_write(where - 1, bytes((0xa5, 0, 0x5a)))
            cpu.emu_start(at, at + size, count=12)
            assert cpu.reg_read(reg.UC_X86_REG_EIP) == at + size
            assert cpu.reg_read(reg.UC_X86_REG_AX) == 0x9b8 + actor
            assert cpu.reg_read(reg.UC_X86_REG_EDX) == (actor * (1 if unit == 'ar6' else 9)) & MASK
            assert cpu.reg_read(reg.UC_X86_REG_EDI) == 0x12345678
            assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK and cpu.mem_read(STACK, len(frame)) == frame
            for where, expected in stores:
                assert cpu.mem_read(where - 1, 3) == bytes((0xa5, expected, 0x5a))


def check(exe, build):
    original = image(exe)
    restored = bytearray(original)
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}
    total = sites = 0
    for symbol, address, size, _, unit in (*placements(), *responses()):
        blob = (build / (unit + '.obj')).read_bytes()
        code, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)
        start = address + 0x25600
        assert len(code) == size and code == exe[start:start + size]
        verify_leaf_relocations(code, refs, pointers, address)
        live, _ = bind_leaf_details(blob, symbol, loaded, address=address, functions=FUNCTION_ADDRESSES)
        restored[address:address + size] = live
        total += size
        sites += len(refs)
    assert (total, sites) == (1253, 119) and restored == original
    exercise(original)
    exercise(restored)
    exercise_sight(original)
    exercise_sight(restored)
    print('PASS: 1253 exact bytes, 119 LE sites, 147 original and restored distance and response cases')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
