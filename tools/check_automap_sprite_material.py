"""Check automap floor sprite clipping, tile service calls and material setup."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

BEGIN, END, SKIP = 0x5ad39, 0x5aeff, 0x5b216
CLIP, ANIMATE, LOAD = 0x5b230, 0x50758, 0x4bb0d
CASES = (
    (31, 0, 0, True, True, False, 56, True, 27),
    (-13, 1, 5, False, True, True, -28, False, 0),
    (4096, 0, 0, False, True, True, 3, True, 247),
    (147, 4, 2, False, True, False, 9, False, 12),
    (319, 0, 0, True, False, False, 9, True, 1),
    (520, 0, 0, True, True, True, -9, False, 1),
)
MUTATIONS = ((0x5ae4b, 2, 2), (0x5aea7, 7, 5),
             (0x5adef, 128, 0), (0x5ad69, 2, 3))


def check(memory, tile, flags, clipped, animated, has_size, cached, sprite_shade, sky, visibility):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sprite_id, sector_id, sort_index = 17, 13, 2
    sprite = DS + 0x2040a0 + sprite_id * 44
    viewer = DS + 0x27c3a0
    sector = viewer + sector_id * 40
    original_tile = tile if 0 <= tile < 4096 else 0
    rendered = (not flags or clipped >= 3) and has_size
    final_tile = original_tile + (2 if animated and rendered else 0)
    palette_num, palette, pixels = 53, 0x351200, 0x3a1000
    base_visibility, ceiling_shade, floor_shade, shade_count = 22672, 13, 27, 64
    projected_y, presentation_height = -11321, 200
    for off, value in ((0x74, viewer), (0x78, sort_index), (0x7c, sprite), (0x84, 4), (0x98, flags)):
        cpu.mem_write(FRAME + off, pack("<I", value))
    cpu.mem_write(sprite + 0x0e, pack("<hbB", tile, sprite_shade, palette_num))
    cpu.mem_write(sprite + 0x18, pack("<h", sector_id))
    cpu.mem_write(sector + 12, pack("<h", int(sky)))
    cpu.mem_write(sector + 20, pack("<b", ceiling_shade))
    cpu.mem_write(sector + 28, pack("<b", floor_shade))
    cpu.mem_write(viewer + 32, bytes([visibility]))
    cpu.mem_write(DS + 0x287e8c, pack("<i", presentation_height))
    cpu.mem_write(DS + 0x286a98, pack("<i", base_visibility))
    cpu.mem_write(DS + 0x289156, pack("<h", shade_count))
    cpu.mem_write(DS + 0x203ca0 + 4 * palette_num, pack("<I", palette))
    cpu.mem_write(DS + 0x1f2020 + 2 * original_tile, pack("<h", 16 if has_size else 0))
    cpu.mem_write(DS + 0x1f4020 + 2 * original_tile, pack("<h", 23))
    cpu.mem_write(DS + 0x1ed3a0 + 4 * original_tile, bytes([64 if animated else 0]))
    cpu.mem_write(DS + 0x1ffca0 + 4 * final_tile, pack("<I", pixels if cached else 0))
    cpu.mem_write(DS + 0x1f8ca0 + original_tile, b"\x07")
    cpu.mem_write(DS + 0x1ecda0 + original_tile // 8, b"\0")
    cpu.mem_write(DS + 0x14029, bytes(1 << bit for bit in range(8)))
    events = []

    def service(emu, address, *_):
        eax = emu.reg_read(UC_X86_REG_EAX)
        if address == LOAD:
            events.append((address, eax))
            emu.mem_write(DS + 0x1ffca0 + 4 * eax, pack("<I", pixels))
        else:
            events.append((address, eax, emu.reg_read(UC_X86_REG_EDX)))
            emu.reg_write(UC_X86_REG_EAX, clipped if address == CLIP else 2)
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(stack, 4))
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (CLIP, ANIMATE, LOAD):
        cpu.hook_add(UC_HOOK_CODE, service, begin=address, end=address)
    stop, alternate = (END, SKIP) if rendered else (SKIP, END)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.reg_write(UC_X86_REG_EAX, projected_y & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EBP, flags)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(BEGIN, stop, count=1100)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<i", cpu.mem_read(FRAME + 0x3c, 4)) == (projected_y + (presentation_height << 15),)
    expected = ([(CLIP, 4, flags)] if flags else [])
    if rendered and animated:
        expected.append((ANIMATE, original_tile, sort_index))
    if rendered and not cached:
        expected.append((LOAD, final_tile))
    assert events == expected, (events, expected)
    if not flags or clipped >= 3:
        assert unpack("<h", cpu.mem_read(DS + 0x289144, 2)) == (final_tile,)
        assert cpu.mem_read(DS + 0x1f8ca0 + original_tile, 1) == b"\xc7"
        assert cpu.mem_read(DS + 0x1ecda0 + original_tile // 8, 1) == bytes([1 << (original_tile & 7)])
    if rendered:
        shade = max(0, min(shade_count - 1, sprite_shade + (ceiling_shade if sky else floor_shade) + 6))
        scaled = base_visibility * ((visibility + 16) & 255) >> 4 if visibility else base_visibility
        for off, value in ((0x286a90, pixels), (0x286a88, shade), (0x286aac, palette + (shade << 8)),
                           (0x286ab8, scaled)):
            assert unpack("<i", cpu.mem_read(DS + off, 4)) == (value,), hex(off)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check(raw, *case)
    for address, replacement, witness in MUTATIONS:
        memory = bytearray(raw)
        assert memory[address] != replacement
        memory[address] = replacement
        try:
            check(bytes(memory), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
