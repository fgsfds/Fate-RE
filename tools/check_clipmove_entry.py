"""Check clipmove goal setup and the call contracts of its first trace."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESP,
)

START, GET_LINES, RAYTRACE = 0x5291f, 0x52c88, 0x53cd5
ZERO, PROJECT, STORE = 0x52c7f, 0x529df, 0x52b1e
ENTRY, FRAME = STACK - 0xd4, STACK - 0xd4 - 60
X, Y, Z, SECTOR = (FRAME - offset for offset in (0x80, 0x7c, 0x78, 0x74))
MASK = 0xffffffff
CASES = (
    (320, -20, 40, 4, 0, 0, 0x10020, 0),
    (320, -20, 40, 4, 32769, -8193, 0x10020, 2),
    (-92, 380, 44, -1, -1, -65537, 0xff00f3, 0x10000),
    (0, 0, -40, 0x7fff, -28161, 1, 0x80, 0x1ffff),
    (-240, -90, 4000, 89, 0, 62591, 0x487988, 0xffff0001),
)
MUTATIONS = ((0x5293e, 0x85, 0), (0x52953, 0xf, 1), (0x5296e, 0x50, 2),
             (0x529a4, 2, 1), (0x529da, 0x8d, 3))


def check(memory, x, y, z, sector, vx, vy, wall_mask, trace):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(X, pack("<3ih", x, y, z, sector))
    cpu.mem_write(ENTRY, pack("<7I", 0, vx & MASK, vy & MASK, 17, 19, 23, wall_mask))
    for register, value in zip(
        (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESP),
        (X, Y, Z, SECTOR, ENTRY), strict=True
    ):
        cpu.reg_write(register, value)
    goal = (x + (vx >> 14), y + (vy >> 14))
    resolved = (goal[0] - 7, goal[1] + 5)
    calls = []
    reached = []

    def hook(emu, address, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        if address in (ZERO, PROJECT, STORE):
            reached.append(address)
            emu.emu_stop()
            return
        calls.append(address)
        regs = tuple(emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        if address == GET_LINES:
            args = unpack("<7I", emu.mem_read(sp, 28))
            expected = tuple(value & MASK for value in (0x529a3, goal[1], sector, 17, 19, 23, wall_mask & 255))
            if args != expected or regs != tuple(value & MASK for value in (x, y, z, goal[0])):
                raise AssertionError("Wrong collision-line arguments")
            emu.reg_write(UC_X86_REG_ESP, sp + 28)
            emu.reg_write(UC_X86_REG_EIP, args[0])
        else:
            if regs != (x & MASK, y & MASK, FRAME + 4, FRAME):
                raise AssertionError("Wrong raytrace arguments")
            if unpack("<2i", emu.mem_read(FRAME, 8)) != goal[::-1]:
                raise AssertionError("Wrong initial raytrace destination")
            if unpack("<3i", emu.mem_read(FRAME + 0x20, 12))[:2] != (vy, vx):
                raise AssertionError("Wrong saved fixed-point vectors")
            if unpack("<i", emu.mem_read(FRAME + 0x2c, 4))[0] != 3:
                raise AssertionError("Wrong trace budget")
            ret, = unpack("<I", emu.mem_read(sp, 4))
            if ret != 0x529d2:
                raise AssertionError("Wrong raytrace return address")
            emu.mem_write(FRAME, pack("<2i", *resolved[::-1]))
            emu.reg_write(UC_X86_REG_EAX, trace)
            emu.reg_write(UC_X86_REG_ESP, sp + 4)
            emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (GET_LINES, RAYTRACE, ZERO, PROJECT, STORE):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=address, end=address)
    cpu.emu_start(START, 0, count=200)
    if not (vx or vy):
        if calls or reached != [ZERO] or cpu.reg_read(UC_X86_REG_EAX):
            raise AssertionError("Zero displacement did not exit immediately")
        return
    if calls != [GET_LINES, RAYTRACE] or reached != [STORE if trace & 0x8000 else PROJECT]:
        raise AssertionError("Wrong signed line decision or call sequence")
    if cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong stack after collision calls")
    if unpack("<I", cpu.mem_read(FRAME + 0x28, 4))[0] != trace:
        raise AssertionError("Wrong saved line index")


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
