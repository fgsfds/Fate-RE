"""Check every player sprite path with independent Build callback models."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, pack_into, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX as AX, UC_X86_REG_EDX as DX, UC_X86_REG_EBX as BX, UC_X86_REG_ECX as CX,
    UC_X86_REG_ESI as SI, UC_X86_REG_EDI as DI, UC_X86_REG_EBP as BP, UC_X86_REG_ESP as SP,
    UC_X86_REG_EIP as IP,
)

import player_projectile as layout
from check_compiled_runs import check_runs, instructions, reject_corruption
from check_start_hook import image

ENTRY, LENGTH = 0x124a1, 1347
STACK, STOP = 0x3fe000, 0x3fff00
SPRITES, POSITIONS, VISIBLE = 0x2840a0, 0xa0a2c, 0x26cfa0
PLAYER = (0xdad9c, 0xdad5c, 0xdad1c)
SINE, ANGLE, HORIZON, SECTOR = 0x2b00a0, 0xe308c, 0xe2f8c, 0xdacfc
ACTION, ALTERNATE, SELECTED, STOCK = 0x82297, 0xfdee6, 0x82be2, 0x82277
COUNT, LIST, BUFFER, MESSAGE = 0x82bee, 0xf053c, 0xe7e3c, 0x801d4
TRACE, ROOT, LOCATE, SOUND, INSERT, CONTACT, SEQUENCE, FORMAT, ERROR = (
    0x50f15, 0x4ca38, 0x542c4, 0x34f79, 0x508b8, 0x13115, 0x11fdd, 0x601f3, 0x26a03)
SAVED = (BX, CX, DX, SI, DI, BP)
SENTINELS = (0xa56bb433, 0x5a9c37de, 0xcafefeed, 0x12349876, 0xdea51234, 0xba11d00d)
VARIANTS = {1: (27, 0x31d, 0x100), 2: (46, 0x30b, 0xa00), 3: (64, 0x302, 0x100)}


@dataclass(frozen=True)
class Case:
    kind: int
    distance: int = 512
    hit: int = -1
    selected: int = 2
    sector: int = 6
    count: int = 2
    slot: int = 11
    angle: int = 319
    horizon: int = 145
    stock: int = 12
    origin: tuple = (119, -233, 998)
    delta: tuple = (-303, 409, -888)


def cases():
    yield Case(0)
    for kind in VARIANTS:
        yield Case(kind, 511, slot=0, count=510, selected=3)
        yield Case(kind, 512, slot=7, selected=3, angle=2043, horizon=83)
        yield Case(kind, 700, hit=0, slot=8)
        yield Case(kind, 701, hit=51, slot=17)
        yield Case(kind, 1023, hit=99, slot=4095, selected=3, count=511)
        yield Case(kind, 1024, hit=99, slot=1, sector=0, stock=0)
        yield Case(kind, hit=2, sector=-1)
    yield Case(1, sector=-1, selected=3)
    yield Case(2, count=511, horizon=100)
    yield Case(3, 0, hit=7, delta=(0, 0, 0))
    yield Case(1, angle=-1, horizon=-32000, selected=3, stock=-32768,
               origin=(0x7ffffffa, -0x7ffffff0, 0x7ffffff0))
    yield Case(2, 980, hit=19, origin=(0x7fffffff, -0x80000000, 0x7ffffff0),
               delta=(63900, -124050, 0), horizon=32767)


def signed(value, bits=32):
    sign = 1 << (bits - 1)
    return (value + sign) % (2 * sign) - sign


def scenario(code, case, visited, join=None):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(ENTRY, code)
    slot = SPRITES + 44 * case.slot
    old = POSITIONS + 12 * case.slot
    flag = VISIBLE + (case.slot >> 3)
    stock = STOCK + 2 * case.selected
    append = LIST + 2 * (case.count + 1)
    current = bytearray(range(44))
    previous = bytes(range(90, 102))
    cpu.mem_write(slot, bytes(current))
    cpu.mem_write(old, previous)
    cpu.mem_write(flag - 1, b'\x18\xff\x6e')
    cpu.mem_write(append - 2, b'abcdef')
    for addr, value in zip(PLAYER, case.origin):
        cpu.mem_write(addr, pack('<i', value))
    for addr, value in ((ACTION, -1), (ALTERNATE, 0), (SELECTED, case.selected), (SECTOR, 13),
                        (stock, case.stock), (ANGLE, case.angle), (HORIZON, case.horizon),
                        (COUNT, case.count)):
        cpu.mem_write(addr, pack('<h', value))
    # Distinct signed samples make an incorrect axis, wrap or angle observable.
    samples = (0x2871, -0x3fff, -131, 1779)
    for offset, value in zip((512, 0, 527, 15), samples):
        cpu.mem_write(SINE + 2 * ((case.angle + offset) % 2048), pack('<h', value))
    vx, vy = (q >> 5 for q in samples[:2])
    vz = signed((100 - case.horizon) * 64, 16)
    velocity = vx, vy, vz
    hit = tuple(signed(a + b) for a, b in zip(case.origin, case.delta))
    x, y, z = case.origin
    calls = []
    outputs = []
    writes = []

    def record(_cpu, pc, _size, _user):
        eax, edx, ebx, ecx = (cpu.reg_read(r) for r in (AX, DX, BX, CX))
        args = cpu.reg_read(SP) + 4
        if pc == TRACE:
            trace = unpack('<iii6I', cpu.mem_read(args, 36))
            calls.append((pc, signed(eax), signed(edx), signed(ebx), signed(ecx), *trace[:3]))
            for ptr, value, size in zip(trace[3:], (27, 49, case.hit, *hit), (2, 2, 2, 4, 4, 4)):
                assert STACK - 92 <= ptr and ptr + size <= STACK - 24
                assert not set(range(ptr, ptr + size)).intersection(outputs)
                outputs.extend(range(ptr, ptr + size))
                cpu.mem_write(ptr, value.to_bytes(size, 'little', signed=True))
            for reg in (AX, DX, BX, CX):
                cpu.reg_write(reg, 0xba500000 + reg)
        elif pc == ROOT:
            calls.append((pc, eax))
            cpu.reg_write(AX, case.distance if len(calls) == 2 else 13)
        elif pc == LOCATE:
            calls.append((pc, signed(eax), signed(edx)))
            assert STACK - 92 <= ebx <= STACK - 26 and ebx not in outputs
            cpu.mem_write(ebx, pack('<h', case.sector))
            for reg in (AX, DX, BX):
                cpu.reg_write(reg, 0xcdcd0000 + reg)
        elif pc == SOUND:
            calls.append((pc, eax, edx, ebx, ecx))
            for reg in (AX, DX, BX, CX):
                cpu.reg_write(reg, 0xabcd0000 + reg)
        elif pc == INSERT:
            calls.append((pc, signed(eax), signed(edx)))
            cpu.reg_write(AX, 0xbeef0000 | case.slot)
        elif pc == CONTACT:
            calls.append((pc, signed(eax), signed(edx)))
            cpu.reg_write(AX, 0xdeadbeef)
            cpu.reg_write(DX, 0xdeadcafe)
        elif pc == SEQUENCE or pc == ERROR:
            calls.append((pc, eax))
        elif pc == FORMAT:
            calls.append((pc, *unpack('<II', cpu.mem_read(args, 8))))
            cpu.reg_write(AX, 15)
            cpu.reg_write(DX, 0xfafa5a5a)
        else:
            raise AssertionError(hex(pc))

    def wrote(_cpu, _access, address, size, _value, _user):
        if STACK - 144 <= address and address + size <= STACK:
            return
        writes.append((address, size))

    for addr in (TRACE, ROOT, LOCATE, SOUND, INSERT, CONTACT, SEQUENCE, FORMAT, ERROR):
        cpu.mem_write(addr, b'\xc2\x24\x00' if addr == TRACE else b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, record, begin=addr, end=addr)
    cpu.hook_add(UC_HOOK_CODE, lambda _c, pc, _n, _u: visited.add(pc),
                 begin=ENTRY, end=ENTRY + len(code) - 1)
    cpu.hook_add(UC_HOOK_MEM_WRITE, wrote)
    frame = pack('<I', STOP) + b'\x3c' * 32
    cpu.mem_write(STACK - 144, b'\x5a' * 144 + frame)
    for reg, value in zip(SAVED, SENTINELS):
        cpu.reg_write(reg, value)
    cpu.reg_write(AX, 0x9abc0000 | case.kind)
    cpu.reg_write(SP, STACK)
    # For out-of-contract selectors, trace the dispatch only. The original
    # falls through to the common path with no initialized sprite index.
    cpu.emu_start(ENTRY, STOP if join is None else join, count=500)
    if join is None:
        assert (cpu.reg_read(IP), cpu.reg_read(SP)) == (STOP, STACK + 4)
        assert tuple(cpu.reg_read(reg) for reg in SAVED) == SENTINELS
    else:
        assert case.kind > 3
        assert (cpu.reg_read(IP), cpu.reg_read(SP)) == (join, STACK - 92)
    assert cpu.mem_read(STACK, len(frame)) == frame

    expected = []
    allowed = [(ALTERNATE, 2)]
    spawn = case.kind in VARIANTS and case.sector >= 0
    close = case.distance < 1024 and case.hit != -1
    if case.kind:
        allowed = [(ACTION, 2)]
        if case.kind in VARIANTS:
            allowed.append((stock, 2))
        expected += [(TRACE, x, y, signed(z + 2048), 13, *velocity),
                     (ROOT, sum(q*q for q in case.delta[:2]) & 0xffffffff)]
        if close:
            position = hit
        else:
            aim = samples[2:] if case.selected == 3 else samples[:2]
            if case.distance >= 512:
                x, y = signed(x + (aim[0] >> 5)), signed(y + (aim[1] >> 5))
            position = x, y, signed(z + 2048 + vz)
            expected.append((ROOT, vx*vx + vy*vy))
        expected.append((LOCATE, *position[:2]))
    mask = 0xff
    queued = spawn and not close
    if spawn:
        sound, tile, tag = VARIANTS[case.kind]
        expected += [(SOUND, sound, 0, 0, 0), (INSERT, case.sector, 0)]
        allowed += [(slot, 44), (old, 12), (flag, 1)]
        pack_into('<iiiHHbBB', current, 0, *position, 128, tile, -64, 0, 0)
        pack_into('<4B', current, 20, 8, 8, 0, 0)
        pack_into('<8h', current, 28, 0, 1, *velocity, tag, 0, 0)
        previous = current[:12]
        mask ^= 1 << (case.slot & 7)
        if close:
            if case.distance > 700:
                revised = tuple(signed(a - b) for a, b in zip(position, velocity))
                pack_into('<iii', current, 0, *revised)
            expected += [(CONTACT, case.hit, case.slot), (SEQUENCE, case.slot)]
        else:
            allowed += [(COUNT, 2), (append, 2)]
            if case.count >= 511:
                expected += [(FORMAT, BUFFER, MESSAGE), (ERROR, BUFFER)]
    assert calls == expected, (case, calls, expected)
    for address, size in writes:
        assert any(base <= address and address + size <= base + n for base, n in allowed), hex(address)
    assert cpu.mem_read(ACTION, 2) == pack('<h', 2 if case.kind else -1)
    assert cpu.mem_read(ALTERNATE, 2) == pack('<h', int(not case.kind))
    assert cpu.mem_read(stock, 2) == pack('<h', signed(case.stock - (case.kind in VARIANTS), 16))
    assert cpu.mem_read(slot, 44) == current, (case, cpu.mem_read(slot, 44).hex(), current.hex())
    assert cpu.mem_read(old, 12) == previous
    assert cpu.mem_read(flag - 1, 3) == bytes([0x18, mask, 0x6e])
    assert cpu.mem_read(COUNT, 2) == pack('<h', case.count + queued)
    assert cpu.mem_read(append - 2, 6) == (b'ab' + pack('<h', case.slot) + b'ef' if queued else b'abcdef')


def check(executable, build):
    memory = image(executable)
    assert (layout.ENTRY, layout.LENGTH) == (ENTRY, LENGTH)
    placed, candidates, objects = check_runs(executable, memory, build, layout, (346, 40, 14))
    reject_corruption(layout, objects, (b'_sintable', b'_sintablf'), (b'hitscan_', b'hitscaq_'))
    assert memory[0x51fbe:0x51fc1] == b'\xc2\x24\x00'
    images = {'original': memory[ENTRY:ENTRY + LENGTH], 'placed': placed[ENTRY:ENTRY + LENGTH],
              **candidates}
    trials = tuple(cases())
    for name, code in images.items():
        decoded = instructions(code, ENTRY)
        boundaries = {pc for pc, *_ in decoded}
        visited = set()
        for case in trials:
            scenario(code, case, visited)
        last_copy = max(i for i, row in enumerate(decoded) if row[2] == 'rep movsd')
        join = next(pc for pc, _, op, _ in decoded[last_copy:] if op == 'movsx')
        for value in (4, 65535):
            scenario(code, Case(value), visited, join)
        assert visited == boundaries, (name, boundaries ^ visited)
    print(f'PASS: {len(trials)} complete cases and two dispatch probes on {len(images)} images, all instructions, trace outputs and RET 36, '
          '40 LE references and 14 calls.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
