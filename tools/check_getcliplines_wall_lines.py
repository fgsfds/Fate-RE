"""Check the five emitted wall lines and the open-wall clip-sector queue."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

EMIT, ENQUEUE, NEXT_WALL, ADDLINE = 0x5306d, 0x53183, 0x531d3, 0x53bed
FRAME = STACK - 0xd4 - 0x8c
WALL, COUNT, QUEUE = (DS + address for address in (0x2310a0 + 32 * 17, 0x28912e, 0x195f50))
RID = 3
CASES = (
    (True, (4, -2), (-12, -14), (18, 33), 9, (1, 2)),
    (True, (-5, 10), (18, -14), (-12, 33), 5, (1, 2)),
    (True, (0, 0), (18, 10), (-12, -33), 4, ()),
    (True, (1, 0), (18, 10), (18, 10), 0, (5, 7)),
    (False, (0, 0), (18, 10), (34, 40), 4, (1, 2)),
    (False, (0, 0), (18, 10), (34, 40), 4, (1, RID, 5)),
    (False, (0, 0), (18, 10), (34, 40), 4, ()),
)
MUTATIONS = (
    (0x5307a, 0x7c, 1), (0x530d1, 0x7c, 0), (0x53143, 0x7c, 1),
    (0x5319d, 0x75, 4), (0x531bf, 0x4a, 4),
)


def signed32(value):
    return (value + 2**31) % 2**32 - 2**31


def check(memory, blocked, delta, start, end, distance, queue):
    dx, dy = delta
    x0, y0 = start
    x1, y1 = end
    wall_dx, wall_dy = x1 - x0, y1 - y0
    frame = bytearray(0xa8)
    for offset, value in (
        (0x3c, dy), (0x40, dx), (0x5c, wall_dy), (0x64, y1), (0x68, x1), (0x6c, 17),
        (0x70, y0), (0x74, x0), (0x98, distance)
    ):
        pack_into("<i", frame, offset, value)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in (
        (FRAME, bytes(frame)), (WALL + 0xc, pack("<h", RID)),
        (COUNT, pack("<h", len(queue))), (QUEUE, pack("<4h", *(queue + (-1,) * (4 - len(queue))))),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ESI, WALL)
    cpu.reg_write(UC_X86_REG_EBP, wall_dx & 0xffffffff)
    lines, stops = [], []

    def hook(emu, addr, _size, _data):
        if addr == NEXT_WALL:
            stops.append(addr)
            emu.emu_stop()
            return
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, tag = unpack("<2I", emu.mem_read(sp, 8))
        args = tuple(signed32(emu.reg_read(reg)) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX
        ))
        lines.append((args, tag, ret))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (ADDLINE, NEXT_WALL):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(EMIT if blocked else ENQUEUE, 0, count=200)

    vert = distance if dx >= 0 else -distance
    horz = distance if dy >= 0 else -distance
    off_x = -distance if wall_dy > 0 else distance
    off_y = -distance if wall_dx < 0 else distance
    expected = [
        ((x0 - vert, y0 - vert, x0 - vert, y0 + vert), 0x8011, 0x530a6),
        ((x1 - vert, y1 - vert, x1 - vert, y1 + vert), 0x8011, 0x530c4),
        ((x0 + horz, y0 - horz, x0 - horz, y0 - horz), 0x8011, 0x530fd),
        ((x1 + horz, y1 - horz, x1 - horz, y1 - horz), 0x8011, 0x5311b),
        ((x0 + off_x, y0 + off_y, x1 + off_x, y1 + off_y), 0x8011, 0x53181),
    ] if blocked else []
    if lines != expected or stops != [NEXT_WALL] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong emitted line, hit tag, or stack handoff")
    expected_queue = queue if blocked or RID in queue else queue + (RID,)
    actual_count, = unpack("<h", cpu.mem_read(COUNT, 2))
    if actual_count != len(expected_queue) or unpack("<4h", cpu.mem_read(QUEUE, 8))[:actual_count] != expected_queue:
        raise AssertionError("Wrong queued neighbor or duplicate detection")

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
