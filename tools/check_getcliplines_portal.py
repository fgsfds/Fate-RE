"""Check clip-line portal sampling, height thresholds, and parallax exemptions."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

START, BLOCKED, OPEN = 0x52f1d, 0x5306d, 0x53183
INTERSECT, FLOOR, CEILING = 0x5272c, 0x5df75, 0x5de70
FRAME = STACK - 0xd4 - 0x8c
WALL, SECTOR, EDIT, QUEUE = (DS + address for address in (0x2310a0 + 32 * 17, 0x27c3a0, 0x14185, 0x195f50))
CURRENT, OTHER = 4, 7
ORIGIN, HIT, RAY = (151, -193), (137, -156), (-18, 49)
WALL_START, WALL_END = (138, -234), (150, -111)

# Editor mode, intersected, prior blocking, Z, floor pair, ceiling pair, parallax floor and ceiling.
CASES = (
    (False, True, False, 555, (1000, 650), (0, 100), False, False),
    (False, False, False, 550, (1000, 650), (0, 100), False, False),
    (False, False, False, 555, (1000, 650), (0, 100), True, False),
    (False, True, False, 399, (1000, 900), (0, 300), False, False),
    (False, True, False, 399, (1000, 900), (0, 300), False, True),
    (False, True, False, 700, (1000, 744), (0, 100), False, False),
    (False, True, True, 400, (1000, 900), (0, 100), False, False),
    (True, True, False, 555, (1000, 650), (0, 100), False, False),
    (True, True, True, 555, (1000, 650), (0, 100), False, False),
)
MUTATIONS = (
    (0x52f3b, 0x84, 7), (0x52f85, 0x74, 0), (0x52fd1, 0x7f, 5),
    (0x52fdb, 2, 2), (0x53044, 2, 4), (0x5305b, 0x7e, 3),
)


def check(memory, editor, intersected, prior_blocked, z, floors, ceilings, floor_sky, ceiling_sky):
    frame = bytearray(0xa8)
    starting_fields = ((0, z), (4, ORIGIN[1]), (8, ORIGIN[0]), (0x38, 2), (0x3c, RAY[1]),
                       (0x40, RAY[0]), (0x64, WALL_END[1]), (0x68, WALL_END[0]),
                       (0x70, WALL_START[1]), (0x74, WALL_START[0]), (0x9c, 100), (0xa0, 100))
    for offset, value in starting_fields:
        pack_into("<i", frame, offset, value)
    frame[0x7c] = prior_blocked

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for address, data in (
        (FRAME, bytes(frame)), (WALL + 0xc, pack("<h", OTHER)), (EDIT, pack("<h", editor)),
        (QUEUE + 4, pack("<h", CURRENT)),
        (SECTOR + OTHER * 40 + 0xc, pack("<hh", ceiling_sky, floor_sky)),
    ):
        cpu.mem_write(address, data)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ESI, WALL)
    samples = []
    reached = []
    sample_point = HIT if intersected else ORIGIN

    def hook(emu, addr, _size, _data):
        if addr in (BLOCKED, OPEN):
            reached.append(addr)
            emu.emu_stop()
            return
        eax, edx, ebx, ecx, sp = [emu.reg_read(reg) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESP
        )]
        ret, = unpack("<I", emu.mem_read(sp, 4))
        if addr == INTERSECT:
            expected = (0x52f83, RAY[1], 0, *WALL_START, *WALL_END, FRAME + 0x24, FRAME + 0x20, FRAME + 0x28)
            if unpack("<I9i", emu.mem_read(sp, 40)) != expected or (eax, edx, ebx, ecx) != (
                ORIGIN[0], ORIGIN[1] & 0xffffffff, 0, RAY[0] & 0xffffffff
            ):
                raise AssertionError("Wrong wall intersection arguments")
            if intersected:
                emu.mem_write(FRAME + 0x20, pack("<2i", HIT[1], HIT[0]))
            value, discard = int(intersected), 40
            samples.append((INTERSECT, None))
        else:
            if eax not in (CURRENT, OTHER) or (edx, ebx) != (sample_point[0], sample_point[1] & 0xffffffff):
                raise AssertionError("Wrong sampled sector or portal point")
            slots = {(FLOOR, CURRENT): 0x52fb0, (FLOOR, OTHER): 0x52fc5,
                     (CEILING, CURRENT): 0x53019, (CEILING, OTHER): 0x5302e}
            if ret != slots[addr, eax]:
                raise AssertionError("Wrong slope call continuation")
            value = (floors if addr == FLOOR else ceilings)[eax == OTHER]
            discard = 4
            samples.append((addr, eax))
        emu.reg_write(UC_X86_REG_EAX, value & 0xffffffff)
        emu.reg_write(UC_X86_REG_ESP, sp + discard)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (INTERSECT, FLOOR, CEILING, BLOCKED, OPEN):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(START, 0, count=250)

    floor_blocks = floors[1] < floors[0] - 256 and not floor_sky and floors[1] - 99 <= z
    ceiling_blocks = ceilings[1] > ceilings[0] + 256 and not ceiling_sky and ceilings[1] + 99 >= z
    expected_samples = [] if editor else [(INTERSECT, None), (FLOOR, CURRENT), (FLOOR, OTHER)]
    if not (editor or floor_blocks or prior_blocked):
        expected_samples += [(CEILING, CURRENT), (CEILING, OTHER)]
    expected_block = prior_blocked or (not editor and (floor_blocks or ceiling_blocks))
    if samples != expected_samples or reached != [BLOCKED if expected_block else OPEN]:
        raise AssertionError("Wrong portal call sequence or block decision")
    if cpu.mem_read(FRAME + 0x7c, 1)[0] != expected_block or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong portal flag or restored stack")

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
