"""Check automap floor shade, visibility and unaligned inverse transform."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack
from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

BEGIN, UNALIGNED, ALIGNED = 0x5a223, 0x5a516, 0x5a2e2
CASES = ((92, 8, 27, 0), (-12, 32, 0, 0),
         (8, 46, 244, 0), (6, 12, 3, 0x40))
MUTATIONS = ((0x5a25b, 0x40, 0), (0x5a289, 0x11, 0), (0x5a2aa, 0x20, 3))


def check(memory, shade, palette_count, visibility, orientation):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sector, tile = DS + 0x27c3a0, 147
    texture, base_visibility = 0x350000, 27921
    world_x, world_y, inv_cosine, inv_sine = -257, 1794, 1331089, -724119
    for off, value in ((0, world_y), (4, world_x), (0x48, inv_sine),
                       (0x4c, inv_cosine), (0x74, sector)):
        cpu.mem_write(FRAME + off, pack("<i", value))
    cpu.mem_write(sector + 0x1c, pack("<b", shade))
    cpu.mem_write(sector + 0x20, bytes([visibility]))
    cpu.mem_write(DS + 0x289144, pack("<h", tile))
    cpu.mem_write(DS + 0x289156, pack("<h", palette_count))
    cpu.mem_write(DS + 0x1ffca0 + 4 * tile, pack("<I", texture))
    cpu.mem_write(DS + 0x286a98, pack("<i", base_visibility))
    cpu.mem_write(DS + 0x286a84, pack("<I", orientation))
    cpu.mem_write(DS + 0x2891d7, b"\xb7")
    stop, alternate = (ALIGNED, UNALIGNED) if orientation else (UNALIGNED, ALIGNED)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(BEGIN, stop, count=300)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    def word(offset):
        return unpack("<i", cpu.mem_read(DS + offset, 4))[0]

    assert word(0x286a90) == texture
    assert word(0x286a88) == max(0, min(shade, palette_count - 1))
    assert word(0x286ab8) == (base_visibility * ((visibility + 16) & 255) >> 4 if visibility else base_visibility)
    assert cpu.mem_read(DS + 0x2891d7, 1) == b"\0"
    if stop == UNALIGNED:
        for off, expected in ((0x286ad0, world_x), (0x286ad4, world_y),
                              (0x286a80, inv_cosine), (0x286a4c, inv_cosine),
                              (0x286a50, inv_sine)):
            assert word(off) == expected
        assert cpu.reg_read(UC_X86_REG_EAX) == inv_sine & 0xffffffff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement, witness in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
