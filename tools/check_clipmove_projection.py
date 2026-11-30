"""Check clipmove line projection and rejection of opposed traces."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP

START, ACCEPT, CONFLICT = 0x529df, 0x52ac6, 0x52c7b
FRAME = STACK - 0xd4 - 60
X1, Y1, X2, Y2, TRACE = (DS + address for address in (0x190b60, 0x197350, 0x190360, 0x196b50, 0x191748))
LINE, PRIOR = 9, 13

# line delta, prior line delta, goal, collision point, vectors, traces remaining
CASES = (
    ((10, 0), (1, 0), (46, 22), (15, 8), (640, 0), 3),
    ((-40, 29), (-7, 5), (-38, -24), (8, 17), (-129, 1023), 2),
    ((15, 7), (-15, -7), (80, 90), (18, 40), (380, 140), 2),
    ((0, 0), (4, 7), (80, 90), (18, 40), (380, 140), 3),
    ((0, 16), (0, 11), (-82, -57), (-60, -10), (-21, -256), 2),
    ((-50000, 100), (-300, 10), (-61, -81), (-80, -98), (32000, 1000), 3),
)
MUTATIONS = ((0x52a0f, 0x7f, 3), (0x52a34, 19, 0), (0x52abb, 0x8d, 2), (0x529f8, 0x54, 1))


def i32(value):
    return (value + 2**31) % 2**32 - 2**31


def check(memory, line, prior, goal, hit, vector, remaining):
    frame = bytearray(0x44)
    pack_into("<4i", frame, 0, hit[1], hit[0], goal[1], goal[0])
    pack_into("<2i", frame, 0x20, vector[1], vector[0])
    pack_into("<i", frame, 0x2c, remaining)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(TRACE + 6, pack("<h", PRIOR))
    for index, (dx, dy), (x, y) in ((LINE, line, (97, -29)), (PRIOR, prior, (-17, 66))):
        for table, value in ((X1, x), (Y1, y), (X2, x + dx), (Y2, y + dy)):
            cpu.mem_write(table + 4 * index, pack("<i", value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EAX, LINE | 0x310000)
    reached = []

    def stop(emu, address, _size, _data):
        reached.append(address)
        emu.emu_stop()

    for address in (ACCEPT, CONFLICT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(START, 0, count=200)
    dx, dy = line
    length = i32(dx * dx + dy * dy)
    if length > 0:
        dot = i32((goal[0] - hit[0]) * dx + (goal[1] - hit[1]) * dy)
        scale = (abs(dot) << 20) // length
        if dot < 0:
            scale = -scale
        expected = (i32(hit[0] + ((dx * scale) >> 20)), i32(hit[1] + ((dy * scale) >> 20)))
    else:
        expected = goal
    vx, vy = (v >> 6 for v in vector)
    conflict = remaining == 2 and (i32(dx * vx + dy * vy) < 0) != (
        i32(prior[0] * vx + prior[1] * vy) < 0
    )
    if reached != [CONFLICT if conflict else ACCEPT] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong continuation after previous clip direction test")
    if unpack("<2i", cpu.mem_read(FRAME + 8, 8)) != expected[::-1]:
        raise AssertionError("Wrong projected clip movement")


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
