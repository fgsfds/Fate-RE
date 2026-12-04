"""Verify the four world-space corners of an automap floor sprite."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EDI,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

CASES = ((83, 66, 9, 11, -3, 7, 16384, 0),
         (59, 45, 82, 37, -119, 101, -12425, 13116),
         (1, 3, 19, 193, 56, -182, 7280, -14679),
         (15, 22, 0, 1, -6, 30, -7012, 7731))
MUTATIONS = ((0x5a8d3, 0xf5, 0), (0x5a9c2, 3, 1), (0x5aa45, 0x80, 1))


def check(memory, width, height, repeat_x, repeat_y, offset_x, offset_y, cosine, sine):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sprite, tile = DS + 0x2040a0 + 73 * 44, 719
    x, y, origin_x, origin_y, scaled_cosine = -27923, 19733, 7893, -10937, 44217
    for field, value in ((0, origin_y), (4, origin_x), (0xc, cosine), (0x10, width),
                         (0x38, sine), (0x54, scaled_cosine), (0x58, 77913),
                         (0x7c, sprite), (0x84, 12), (0x98, 17)):
        cpu.mem_write(FRAME + field, pack("<i", value))
    cpu.mem_write(sprite, pack("<ii", x, y))
    cpu.mem_write(sprite + 0x14, bytes([repeat_x, repeat_y]))
    cpu.mem_write(DS + 0x1f4020 + 2 * tile, pack("<h", height))
    cpu.mem_write(DS + 0x1c5160, b"\xfe" * 16)
    cpu.reg_write(UC_X86_REG_EAX, tile)
    cpu.reg_write(UC_X86_REG_EBX, offset_x & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EDX, offset_y & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(0x5a8ca, 0x5aa49, count=500)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5aa49
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    u = (width // 2 + offset_x) * repeat_x
    v = (height // 2 + offset_y) * repeat_y
    u_length, v_length = width * repeat_x, height * repeat_y
    x0 = x + (sine * u >> 16) + (cosine * v >> 16)
    y0 = y + (sine * v >> 16) - (cosine * u >> 16)
    x1 = x0 - (sine * u_length >> 16)
    y1 = y0 + (cosine * u_length >> 16)
    step_x, step_y = cosine * v_length >> 16, sine * v_length >> 16
    for offset, expected in (
        (0x14, x0), (0x40, y0), (0x30, x1), (0x34, y1),
        (0x2c, x1 - step_x), (0x28, y1 - step_y),
        (0x20, x0 - step_x), (0x24, y0 - step_y),
        (0x84, 4), (0x94, y0 - origin_y), (0x98, 0),
    ):
        assert unpack("<i", cpu.mem_read(FRAME + offset, 4)) == (expected,), hex(offset)
    assert unpack("<4I", cpu.mem_read(DS + 0x1c5160, 16)) == (1, 2, 3, 0)
    for reg, expected in ((UC_X86_REG_EAX, x0 - origin_x), (UC_X86_REG_EDX, 4),
                          (UC_X86_REG_ESI, origin_y - y0), (UC_X86_REG_EDI, scaled_cosine)):
        assert cpu.reg_read(reg) == expected & 0xffffffff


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
