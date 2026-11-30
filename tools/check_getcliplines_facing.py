"""Check clip-line wall facing, search-box cross products, and mask selection."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_ESP

START, WALL_REJECT, WALL_ACCEPT = 0x52e3d, 0x531d3, 0x52f1d
FRAME = STACK - 0xd4 - 0x8c
WALL = DS + 0x2310a0 + 32 * 17
LEFT, RIGHT, TOP, BOTTOM = -10, 10, -10, 10

# Origin, wall start, wall end, next sector, wall flags and clip mode.
CASES = (
    ((0, 0), (-9, -2), (4, -2), -1, 0, 0),
    ((0, 0), (-9, -2), (4, -2), 8, 0x401, 0),
    ((0, 0), (-9, -2), (4, -2), 8, 0x440, 0),
    ((0, 0), (-9, -2), (4, -2), 8, 0x440, 1),
    ((0, 0), (-9, -2), (4, -2), 8, 0x401, 1),
    ((0, 0), (-9, -2), (4, -2), 8, 0x441, 2),
    ((0, -5), (-9, -2), (4, -2), 8, 1, 0),
    ((0, 0), (4, 20), (-9, 20), 8, 1, 0),
    ((0, 0), (4, 5), (-7, -2), 8, 0x40, 1),
    ((0, 0), (-7, -5), (4, 2), 8, 0x41, 0),
    ((0, 0), (0, 0), (0, 0), 8, 0x41, 0),
)
MUTATIONS = (
    (0x52e6e, 0x8d, 6), (0x52ec8, 0x8c, 7), (0x52eda, 0x7c, 0),
    (0x52ef2, 0x40, 1), (0x52f12, 1, 3),
)


def i32(value):
    return (value + 2**31) % 2**32 - 2**31


def check(memory, origin, start, end, next_sector, flags, mode):
    x, y = origin
    x0, y0 = start
    x1, y1 = end
    dx, dy = x1 - x0, y1 - y0
    frame = bytearray(0xa8)
    for offset, value in ((4, y), (8, x), (0x2c, RIGHT), (0x44, TOP), (0x48, LEFT), (0x4c, BOTTOM),
                          (0x64, y1), (0x68, x1), (0x70, y0), (0x74, x0)):
        pack_into("<i", frame, offset, value)
    frame[0x7c] = 0xda
    frame[0xa4] = mode
    wall = bytearray(32)
    pack_into("<hH", wall, 0xc, next_sector, flags)

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(WALL, bytes(wall))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ESI, WALL)
    reached = []

    def stop(emu, addr, _size, _data):
        reached.append(addr)
        emu.emu_stop()

    for addr in (WALL_REJECT, WALL_ACCEPT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=addr, end=addr)
    cpu.emu_start(START, 0, count=150)
    facing = i32((y - y0) * dx) >= i32((x - x0) * dy)
    cross_y = i32(((TOP if dx > 0 else BOTTOM) - y0) * dx)
    cross_x = i32(((RIGHT if dy > 0 else LEFT) - x0) * dy)
    accepted = facing and cross_y < cross_x
    if reached != [WALL_ACCEPT if accepted else WALL_REJECT] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong continuation for the wall cross products")
    blocks = next_sector < 0 or (mode == 0 and flags & 1 != 0) or (mode == 1 and flags & 0x40 != 0)
    if cpu.mem_read(FRAME + 0x7c, 1)[0] != (blocks if accepted else 0xda):
        raise AssertionError("Wrong blocking mode or neighbor flag")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError("Unsupported executable SHA-256")
    memory = image(blob)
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
