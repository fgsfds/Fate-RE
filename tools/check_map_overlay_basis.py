"""Check the overhead-map basis and initial sector cursor."""
import argparse
from pathlib import Path
from struct import pack, unpack

from check_map_overlay_traversal import DS, STACK, engine, image
from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EIP

SINE = DS + 0x2300a0
ASPECT = DS + 0x287e7c
CASES = (
    (0, 128, 65536, 0, 16384),
    (773, 1550, 49152, -10203, 8191),
    (-909, 65537, 65536, -32768, 29852),
    (2047, 1000, 98765, 16384, -32768),
)


def signed32(value):
    return (value + (1 << 31)) % (1 << 32) - (1 << 31)


def check(memory, angle, zoom, aspect, sin_x, sin_y):
    cpu = engine(memory)
    cpu.reg_write(UC_X86_REG_EBX, zoom)
    cpu.reg_write(UC_X86_REG_ECX, angle & 0xffffffff)
    for addr, value in ((STACK + 4, zoom), (STACK + 0x74, 0xdeadbeef), (ASPECT, aspect)):
        cpu.mem_write(addr, pack("<I", value))
    for index, value in (((-angle) & 2047, sin_x), ((1536 - angle) & 2047, sin_y)):
        cpu.mem_write(SINE + index * 2, pack("<h", value))
    cpu.emu_start(0x327a8, 0x32825, count=80)

    x1, x0 = signed32(zoom * sin_x), signed32(zoom * sin_y)
    y1, y0 = signed32(x1 * aspect >> 16), signed32(x0 * aspect >> 16)
    return (cpu.reg_read(UC_X86_REG_EIP) == 0x32825
            and unpack("<4i", cpu.mem_read(STACK + 0x80, 16)) == (y0, y1, x0, x1)
            and unpack("<I", cpu.mem_read(STACK + 0x74, 4))[0] == 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert check(memory, *case), case
    for at, was, now in ((0x327b6, 0xbf, 0xb7), (0x32824, 0x74, 0x70)):
        assert memory[at] == was
        altered = memory[:at] + bytes([now]) + memory[at+1:]
        assert not check(altered, *CASES[2]), hex(at)
    print("PASS: four map-basis cases and two mutation controls")


if __name__ == "__main__":
    main()
