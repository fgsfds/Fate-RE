"""Exercise both translucent column paths and Watcom's shared return."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI,
    UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations

SINGLE, PAIR = 0x4aa28, 0x4abc5
SHADE, SETUP, ONE, TWO, TIMER = 0x5fed7, 0x74d20, 0x744d0, 0x74d50, 0x31ec4
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI)
SAVED = ARGS[1:] + (UC_X86_REG_EBP,)
STACK, STOP, WIDTH = 0x3f0000, 0x3ff000, 16
# The lower clip limit is exclusive. Window clipping narrows these to [1, 14).
CASES = (
    (-1, (3, 9), (4, 10)), (WIDTH, (3, 9), (4, 10)),
    (WIDTH - 1, (1, 5), (2, 8)), (WIDTH - 1, (3, 3), (4, 6)),
    (2, (1, 1), (5, 11)), (2, (2, 9), (14, 18)), (2, (7, 6), (5, 4)),
    (2, (1, 9), (1, 9)), (2, (0, 17), (3, 11)), (2, (4, 12), (-2, 16)),
    (2, (4, 7), (6, 9)), (2, (5, 6), (5, 6)), (2, (4, 9), (2, 8)),
    (2, (2, 7), (5, 11)), (2, (2, 5), (7, 12)), (2, (8, 10), (1, 4)),
)


def run_case(code, planar, x, left, right):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(SINGLE, code)

    def addr(name):
        return DS + DATA_OFFSETS['_' + name]

    def put(name, value, width=4, index=0):
        mask = (1 << (8 * width)) - 1
        cpu.mem_write(addr(name) + width * index, (value & mask).to_bytes(width, 'little'))

    def get(name):
        return int.from_bytes(cpu.mem_read(addr(name), 4), 'little')

    pitch = 80 if planar else 320
    step = 4 if planar else 1
    for name, value in (
        ('xdimen', WIDTH), ('windowx1', 10), ('windowy1', 6),
        ('viewoffset', 7), ('frameplace', 0x120000), ('chainplace', 0x130000),
        ('globalpal', 2), ('globalshade', -3), ('globvis', 0x18000),
        ('globalyscale', 0x43012345), ('globalzd', 0x8000), ('globalhoriz', 6),
        ('globalxpanning', 3), ('transarea', 71),
    ):
        put(name, value)
    put('chainstat', int(planar), 1)
    put('globalpicnum', 9, 2)
    put('translucent_tile_shift', -5, 2)
    put('palookup', 0x135000, index=2)
    put('tilesizx', 8, 2, 9)
    put('tilesizy', 32, 2, 9)
    put('waloff', 0x146000, index=9)
    for row in range(16):
        put('ylookup', row * pitch, index=row)
    for lane, (top, bottom) in enumerate((left, right)):
        column = x + step * lane
        if 0 <= column < WIDTH:
            put('uwall', top, 2, column)
            put('dwall', bottom, 2, column)
            put('startumost', 7, 2, column + 10)
            put('startdmost', 20, 2, column + 10)
            put('swall', (5, 11)[lane], index=column)
            put('lwall', (1, 20)[lane], index=column)

    # Stub the renderer at the register boundary. The single-column fallback
    # runs its real body. A paired raster call returns two positions in memory.
    calls = []
    arity = {SHADE: 0, SETUP: 3, ONE: 6, TWO: 6, TIMER: 0}

    def hook(uc, pc, size, _):
        args = tuple(uc.reg_read(r) for r in ARGS[:arity[pc]])
        if pc == SHADE:
            args = (uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EDX))
            uc.reg_write(UC_X86_REG_EAX, args[0] + 1)
        elif pc == ONE:
            uc.reg_write(UC_X86_REG_EAX, (args[3] + args[0] * (args[2] + 1)) & 0xffffffff)
        elif pc == TWO:
            args += (get('asm1'), get('asm2'))
            put('asm1', 0xabcdef01)
            put('asm2', 0x12345678)
        calls.append((pc, *args))

    for pc in arity:
        cpu.mem_write(pc, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, x & 0xffffffff)
    prior = tuple(0x81820304 + i for i in range(len(SAVED)))
    for reg, value in zip(SAVED, prior):
        cpu.reg_write(reg, value)
    cpu.emu_start(PAIR, STOP, count=1600)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(cpu.reg_read(reg) for reg in SAVED) == prior
    return calls, get('transarea')


def expected(planar, x, left, right):
    calls, area = [], 71
    if not 0 <= x < WIDTH:
        return calls, area
    top = [max(a, 1) for a, _ in (left, right)]
    last = [min(b, 14) - 1 for _, b in (left, right)]
    pitch = 80 if planar else 320
    start = 0x130000 + (x + 7) // 4 if planar else 0x120000 + x + 7
    # Fixed-point distances 5 and 11 scaled by 1.5, with a synthetic shade +1.
    shade = [(SHADE, value, 0xfffffffd) for value in (7, 16)]
    palette = [0x135800, 0x136100]
    texture = [0x146080, 0x1460e0]
    inc = [(n * 0x43012345) & 0xffffffff for n in (5, 11)]
    pos = [(0x8000 + d * (a - 5)) & 0xffffffff for a, d in zip(top, inc)]

    def single(lane, first, end):
        calls.append((ONE, inc[lane], palette[lane], end - first, pos[lane],
                      texture[lane], start + pitch * first + lane))
        pos[lane] = (pos[lane] + (end - first + 1) * inc[lane]) & 0xffffffff

    visible = [i for i in (0, 1) if last[i] >= top[i] and (i == 0 or x != WIDTH - 1)]
    if len(visible) < 2:
        for i in visible:
            calls.append(shade[i])
            single(i, top[i], last[i])
            area += last[i] - top[i]
        return calls, area

    calls.extend(shade)
    calls.append((SETUP, 0xfffffffb, *palette))
    first, end = max(top), min(last)
    if top[0] != top[1]:
        i = top.index(min(top))
        single(i, top[i], first - 1)
    if end > first:
        calls.append((TWO, pos[1], inc[0], *texture, pos[0], start + pitch * first,
                      inc[1], start + pitch * end + 1))
        pos[:] = [0xabcdef01, 0x12345678]
        area += (end - first) * 2
    if last[0] != last[1]:
        i = last.index(max(last))
        single(i, end + 1, last[i])
    calls.append((TIMER,))
    return calls, area


def check(exe, obj, control):
    original = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    relocated = {name: value + DS for name, value in DATA_OFFSETS.items()}
    restored = b''
    for symbol, address in (('transmaskvline_', SINGLE), ('transmaskvline2_', PAIR)):
        raw, length = LEAVES[symbol]
        code, refs = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES)
        assert code == exe[raw:raw + length] and address == SINGLE + len(restored)
        verify_leaf_relocations(code, refs, pointers, address)
        body, _ = bind_leaf_details(obj, symbol, relocated, address=address,
                                    functions=FUNCTION_ADDRESSES)
        restored += body
    # The two inclusive lengths used to be separate three-byte C placements.
    # Keep checking the old compiler output without linking it a second time.
    extent, refs = bind_leaf_details(control, 'presentation_extent_ebx_', {})
    assert not refs and len(extent) == 4
    for site in (0x4ad86, 0x4ada3):
        assert restored[site - SINGLE:site - SINGLE + 3] == extent[:3]
    # Both entry points share a single stack teardown. Execute it in the
    # original LE mapping and the independently relocated Watcom object.
    for name, code in (('original', original[SINGLE:SINGLE + len(restored)]), ('restored', restored)):
        for planar in (False, True):
            for case in CASES:
                actual = run_case(code, planar, *case)
                wanted = expected(planar, *case)
                assert actual == wanted, (name, planar, case, actual, wanted)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('control', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes(), args.control.read_bytes())
    print(f'PASS: {len(CASES) * 2} translucent column cases on original and restored code')
