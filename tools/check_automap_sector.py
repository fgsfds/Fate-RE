"""Check automap polygon gating, floor sprite selection and sector bitmap."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

BEGIN, END, SKIP, CLIP = 0x5a02a, 0x5a144, 0x5a733, 0x5b230
SECTOR_INDEX, INITIAL_SPRITES, POINTS = 17, 2, 8
SPRITES = ((7, 0x6020), (5, 0x48), (3, 0x68), (16, 0x28), (1, 0x60), (12, 0x20))
CASES = ((0xf0, 0), (0xf1, 5), (0xf4, 2), (0xe8, 0))
MUTATIONS = ((0x5a03a, 0xe0), (0x5a0c6, 16), (0x5a0d7, 0x40), (0x5a12a, 2))


def check(memory, flags, clipped_points):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sector = DS + 0x27c3a0 + 40 * SECTOR_INDEX
    orientation = -32751
    for off, value in ((0x74, sector), (0x78, SECTOR_INDEX), (0x84, POINTS),
                       (0x88, INITIAL_SPRITES), (0x98, flags)):
        cpu.mem_write(FRAME + off, pack("<I", value))
    cpu.mem_write(sector + 14, pack("<h", orientation))
    bitmap = DS + 0x1ecd20 + SECTOR_INDEX // 8
    cpu.mem_write(bitmap, b"\x40")
    cpu.mem_write(DS + 0x14029, bytes(1 << x for x in range(8)))
    cpu.mem_write(DS + 0x28891e + 2 * SECTOR_INDEX, pack("<h", SPRITES[0][0]))
    for (index, status), (next_index, _) in zip(SPRITES, SPRITES[1:] + ((-1, 0),), strict=True):
        cpu.mem_write(DS + 0x2040ac + index * 44, pack("<H", status))
        cpu.mem_write(DS + 0x1f9ca0 + 2 * index, pack("<h", next_index))
    scratch_owners = DS + 0x2710be
    for index in range(12):
        cpu.mem_write(scratch_owners + index * 44, pack("<h", -234))

    calls = []

    def clip(emu, *_):
        calls.append((emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX)))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(stack, 4))
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EAX, clipped_points)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, clip, begin=CLIP, end=CLIP)
    rejected = flags & 0xf0 != 0xf0 or (flags & 15 and clipped_points < 3)
    stop = SKIP if rejected else END
    alternate = END if rejected else SKIP
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(BEGIN, stop, count=1000)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    should_clip = flags & 0xf0 == 0xf0 and bool(flags & 15)
    assert calls == ([(POINTS, flags)] if should_clip else [])
    assert unpack("<i", cpu.mem_read(FRAME + 0x84, 4)) == (clipped_points if should_clip else POINTS,)
    expected = [] if rejected else [i for i, status in SPRITES if status & 0x30 == 0x20 and status & 0x48 != 0x48]
    assert unpack("<i", cpu.mem_read(FRAME + 0x88, 4)) == (INITIAL_SPRITES + len(expected),)
    assert cpu.mem_read(bitmap, 1) == (b"\x40" if rejected else b"\x42")
    if not rejected:
        assert unpack("<i", cpu.mem_read(DS + 0x286a84, 4)) == (orientation,)
        assert unpack("<i", cpu.mem_read(FRAME + 0x98, 4)) == (-1,)
    want = [-234] * INITIAL_SPRITES + expected
    want += [-234] * (12 - len(want))
    assert [unpack("<h", cpu.mem_read(scratch_owners + index * 44, 2))[0]
            for index in range(12)] == want


def check_material(memory, tile, locked, animation, dimensions, cached, pal_changed):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sector = DS + 0x27c3a0 + 40 * SECTOR_INDEX
    palette_number, palette = 9, 0x376e20
    original_tile = tile if 0 <= tile < 4096 else 0
    width, height = dimensions
    nonempty = width > 0 and height > 0
    final_tile = original_tile + (3 if animation and nonempty else 0)
    cpu.mem_write(FRAME + 0x74, pack("<II", sector, SECTOR_INDEX))
    cpu.mem_write(sector + 0x18, pack("<h", tile))
    cpu.mem_write(sector + 0x1d, bytes([palette_number]))
    cpu.mem_write(DS + 0x203ca0 + 4 * palette_number, pack("<I", palette))
    cpu.mem_write(DS + 0x286af0, pack("<I", palette if not pal_changed else palette - 1))
    cpu.mem_write(DS + 0x1f8ca0 + original_tile, bytes([locked]))
    cpu.mem_write(DS + 0x1ecda0 + original_tile // 8, bytes([0xff ^ (1 << (original_tile & 7))]))
    cpu.mem_write(DS + 0x1f2020 + 2 * original_tile, pack("<h", width))
    cpu.mem_write(DS + 0x1f4020 + 2 * original_tile, pack("<h", height))
    cpu.mem_write(DS + 0x1ed3a0 + 4 * original_tile, bytes([0x40 if animation else 0x1f]))
    cpu.mem_write(DS + 0x1ffca0 + 4 * final_tile, pack("<I", 0x380000 if cached else 0))
    events = []

    def service(emu, address, *_):
        eax = emu.reg_read(UC_X86_REG_EAX)
        if address == 0x50758:
            events.append((address, eax, emu.reg_read(UC_X86_REG_EDX)))
            emu.reg_write(UC_X86_REG_EAX, 3)
        else:
            events.append((address, eax))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(stack, 4))
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (0x740e0, 0x50758, 0x4bb0d):
        cpu.hook_add(UC_HOOK_CODE, service, begin=address, end=address)
    stop = 0x5a223 if nonempty else SKIP
    alternate = SKIP if nonempty else 0x5a223
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(0x5a151, stop, count=1000)
    expected = ([(0x740e0, palette)] if pal_changed else [])
    if animation and nonempty:
        expected.append((0x50758, original_tile, SECTOR_INDEX))
    if not cached and nonempty:
        expected.append((0x4bb0d, final_tile))
    assert events == expected, (events, expected)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<I", cpu.mem_read(DS + 0x286af0, 4)) == (palette,)
    assert unpack("<h", cpu.mem_read(DS + 0x289144, 2)) == (final_tile,)
    assert cpu.mem_read(DS + 0x1f8ca0 + original_tile, 1) == bytes([199 if locked < 200 else locked])
    assert cpu.mem_read(DS + 0x1ecda0 + original_tile // 8, 1) == b"\xff"


MATERIAL_CASES = (
    (49, 22, True, (16, 7), False, True),
    (-6, 200, False, (7, 8), True, False),
    (4096, 254, True, (0, 5), False, True),
    (4000, 198, False, (42, -2), False, False),
)
MATERIAL_MUTATIONS = ((0x5a18e, 0x75, 1), (0x5a1a8, 201, 1),
                      (0x5a1f9, 0x80, 0), (0x5a1eb, 0xfd, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[0])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    for case in MATERIAL_CASES:
        check_material(memory, *case)
    for address, replacement, witness in MATERIAL_MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check_material(bytes(changed), *MATERIAL_CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + len(MATERIAL_CASES),
                             mutations=len(MUTATIONS) + len(MATERIAL_MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
