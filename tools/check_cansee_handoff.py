"""Exercise portal visibility with the original intersection and slope workers."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)

STACK, STOP = 0x3f0000, 0x3ef000
SECTOR, WALL, QUEUE = (DS + DATA_OFFSETS[n] for n in ('_sector', '_wall', '_visibility_queue'))
INTERSECT, SLOPE = (FUNCTION_ADDRESSES[n] for n in ('lintersect_', 'getzsofslope_'))
SAVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)


def cases():
    # Target sector, expected result, queue, number of actual line tests,
    # slope sectors in call order and optional scene overrides.
    yield 0, 1, (), 0, (), dict(end=0)
    yield 1, 0, (), 0, (), dict(end=0)
    yield 2, 0, (0, 1), 1, (0, 1), {}
    yield 0, 1, (0,), 0, (), dict(portals=())
    yield 1, 0, (0,), 0, (), dict(reverse=True)
    yield 1, 0, (0,), 1, (), dict(end=16)
    yield 1, 0, (0,), 1, (), dict(portals=((-1,),))
    yield 1, 1, (0, 1), 1, (0, 1), dict(flags=0xffdf)
    yield 2, 1, (0, 1, 2), 4, (0, 1, 0, 1, 1, 2, 2, 0), dict(portals=((1, 1), (2,), (0,)))
    yield 2, 0, (0, 1), 2, (0, 1), dict(portals=((1, -1),))
    # These positive geometric determinants reverse after 32-bit wrap.
    for wall, eye in (((70000, 40000), (0, 0)), ((64, 1), (-(1 << 31), 0)),
                      ((1, 1), (0, -(1 << 31)))):
        yield 1, 0, (0,), 0, (), dict(wide=wall, eye=eye)
    for bit in range(16):
        blocked = bit == 5
        yield (1, int(not blocked), (0,) if blocked else (0, 1), 1,
               () if blocked else (0, 1), dict(flags=1 << bit))
    for room in (0, 1):
        for height in (-65, -64, -63, -1, 0, 1, 63, 64, 65):
            opened = -64 < height < 64
            slopes = (0, 1) if room or opened else (0,)
            yield (1, int(opened), (0, 1) if opened else (0,), 1, slopes,
                   dict(limited=room, height=height))


def populate(cpu, portals=((1,),), flags=0, end=512, height=0, limited=None,
             reverse=False, wide=None, eye=(0, 0)):
    # Vertical wall segments crossing the horizontal sight line. Each
    # endpoint is stored after the live walls and is never scanned alone.
    first = 0
    for room in range(3):
        edges = portals[room] if room < len(portals) else ()
        limit = 64 if room == limited else 256
        cpu.mem_write(SECTOR + 40 * room, pack('<hhii', first, len(edges), -limit, limit) + bytes(28))
        for dest in edges:
            x, y = 64 * (first + 1), 80 if reverse else -80
            if wide:
                x, y = wide[0], -wide[1]
            cpu.mem_write(WALL + 32 * first, pack('<iihhhH', x, y, first + 8, -1, dest, flags) + bytes(16))
            cpu.mem_write(WALL + 32 * (first + 8), pack('<ii', x, -y) + bytes(24))
            first += 1
    return (*eye, height), (end, 0, height)


def exercise(memory, entry, code, cleanup, tail):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, bytes(memory))
    cpu.mem_write(entry, code)
    cpu.mem_write(cleanup, tail)
    calls = []

    def observe(machine, pc, size, data):
        calls.append('line' if pc == INTERSECT else machine.reg_read(UC_X86_REG_EAX))

    for address in (INTERSECT, SLOPE):
        cpu.hook_add(UC_HOOK_CODE, observe, begin=address, end=address)
    for dest, expected, queue, lines, slopes, scene in cases():
        calls.clear()
        start, end = populate(cpu, **scene)
        for r, v in zip((UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX), start):
            cpu.reg_write(r, v & 0xffffffff)
        cpu.reg_write(UC_X86_REG_ECX, 0x73af0000)
        cpu.mem_write(QUEUE - 4, b'\xa7' * 24)
        frame = pack('<IiiiI', STOP, *end, dest | 0x50910000) + b'\x96' * 16
        cpu.mem_write(STACK, frame)
        cpu.reg_write(UC_X86_REG_ESP, STACK)
        for i, reg in enumerate(SAVED):
            cpu.reg_write(reg, 0x12345678 + i)
        cpu.emu_start(entry, STOP, count=5000)
        assert cpu.reg_read(UC_X86_REG_EIP) == STOP, scene
        assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 20
        assert cpu.mem_read(STACK, len(frame)) == frame
        assert all(cpu.reg_read(r) == 0x12345678 + i for i, r in enumerate(SAVED))
        assert cpu.reg_read(UC_X86_REG_EAX) == expected, (scene, calls, expected)
        assert calls.count('line') == lines and tuple(x for x in calls if x != 'line') == slopes, (scene, calls)
        written = pack('<' + 'h' * len(queue), *queue)
        assert cpu.mem_read(QUEUE - 4, 24) == b'\xa7' * 4 + written + b'\xa7' * (20 - len(written)), scene


def check(exe, build):
    memory = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    raw, size = LEAVES['cansee_']
    entry = raw - 0x25600
    old = FUNCTION_ADDRESSES['finish_visibility_']
    owner = LEAVES['copytilepiece_'][0] - 0x25600
    assert old == owner + 330
    blob = (build / 'vizporta.obj').read_bytes()
    code, refs = bind_leaf_details(blob, 'cansee_', DATA_OFFSETS, address=entry, functions=FUNCTION_ADDRESSES)
    assert code == exe[raw:raw + size] and len(refs) == 8
    assert code[-5] == 0xe9 and entry + size + unpack('<i', code[-4:])[0] == old
    verify_leaf_relocations(code, refs, pointers, entry)
    exercise(memory, entry, bytes(memory[entry:entry + size]), old, bytes(memory[old:old + 6]))

    moved, other = 0x380000, 0x390000
    data = {name: DS + addr for name, addr in DATA_OFFSETS.items()}
    functions = dict(FUNCTION_ADDRESSES, finish_visibility_=other + 330)
    code, _ = bind_leaf_details(blob, 'cansee_', data, address=moved, functions=functions)
    piece, _ = bind_leaf_details((build / 'tilecopy.obj').read_bytes(), 'copytilepiece_', data,
                                 address=other, functions=FUNCTION_ADDRESSES)
    exercise(memory, moved, code, other, piece)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
    print(f'PASS: {len(list(cases()))} visibility cases at each placement, actual crossings and slope calls')
