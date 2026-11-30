"""Check clipmove trace publication and the clipped and fallback sector searches."""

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
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

FRAME = STACK - 0xd4 - 60
POS_X, POS_Y, POS_Z, SECTOR = (FRAME - offset for offset in (0x80, 0x7c, 0x78, 0x74))
HIT_TAG, TRACE, CLIPPED, CLIPPED_COUNT, NUMSECTORS, SECTORS = (
    DS + address for address in (0x196750, 0x191748, 0x195f50, 0x28912e, 0x289154, 0x27c3a0)
)
KEEP, INSIDE, CEIL, FLOOR = 0x53c2e, 0x4c88f, 0x5de70, 0x5df75
TRACE_NEXT, LOOKUP, RETURN = 0x529b0, 0x52b51, 0x52c7f
X, Y, Z = 125, -87, 100
MASK = 0xffffffff


def machine(memory, frame):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(POS_X, pack("<3ih", X, Y, Z, 14))
    cpu.mem_write(FRAME, bytes(frame))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EDI, POS_X)
    return cpu


def reg_args(cpu):
    return tuple(cpu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX))


def return_to_caller(cpu, value=None):
    sp = cpu.reg_read(UC_X86_REG_ESP)
    addr, = unpack("<I", cpu.mem_read(sp, 4))
    if value is not None:
        cpu.reg_write(UC_X86_REG_EAX, value & MASK)
    cpu.reg_write(UC_X86_REG_ESP, sp + 4)
    cpu.reg_write(UC_X86_REG_EIP, addr)
    return addr


def commit_trace(memory, remaining, adjusted):
    frame = bytearray(0x44)
    hit_x, hit_y, line = -12, 18, 21
    pack_into("<4i", frame, 0, hit_y, hit_x, 25, 9)
    pack_into("<2I", frame, 0x10, 711, SECTOR)
    pack_into("<I", frame, 0x1c, POS_Y)
    pack_into("<2i", frame, 0x28, line, remaining)
    cpu = machine(memory, frame)
    cpu.mem_write(HIT_TAG + line * 2, pack("<h", -1101))
    events = []

    def hook(emu, at, _size, _data):
        events.append(at)
        if at != KEEP:
            emu.emu_stop()
            return
        if reg_args(emu) != (FRAME + 12, FRAME + 8, line):
            raise AssertionError("Wrong keepaway inputs")
        emu.mem_write(FRAME + 8, pack("<2i", *adjusted[::-1]))
        if return_to_caller(emu) != 0x52ada:
            raise AssertionError("Wrong keepaway return address")

    for addr in (KEEP, TRACE_NEXT, LOOKUP):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=addr, end=addr)
    cpu.emu_start(0x52ac6, 0, count=200)

    next_at = TRACE_NEXT if remaining > 1 and adjusted != (hit_x, hit_y) else LOOKUP
    vec_x, = unpack("<i", cpu.mem_read(FRAME + 0x40, 4))
    result, = unpack("<i", cpu.mem_read(FRAME + 0x10, 4))
    if events != [KEEP, next_at] or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong continuation from trace publication")
    if (vec_x, result) != ((adjusted[0] - hit_x) << 14, -1101 if remaining == 3 else 711):
        raise AssertionError("Wrong residual movement or first hit")
    if unpack("<2i", cpu.mem_read(POS_X, 8)) != (hit_x, hit_y):
        raise AssertionError("Wrong published collision point")
    trace, = unpack("<h", cpu.mem_read(TRACE + 2 * remaining, 2))
    left, = unpack("<i", cpu.mem_read(FRAME + 0x2c, 4))
    if (trace, left) != (line, remaining - 1):
        raise AssertionError("Wrong trace index or budget")


def lookup_sector(memory, clipped, inside_sectors, bounds):
    frame = bytearray(0x44)
    pack_into("<4I", frame, 0x10, 711, SECTOR, POS_Z, POS_Y)
    cpu = machine(memory, frame)
    cpu.mem_write(CLIPPED_COUNT, pack("<h", len(clipped)))
    if clipped:
        cpu.mem_write(CLIPPED, pack("<" + "h" * len(clipped), *clipped))
    cpu.mem_write(NUMSECTORS, pack("<h", len(bounds)))
    for index, (ceiling, floor, use_slope) in enumerate(bounds):
        flags = 2 if use_slope else 0
        cpu.mem_write(SECTORS + 40 * index + 4, pack("<iihh", ceiling, floor, flags, flags))
    reached = []
    visits = []

    def hook(emu, at, _size, _data):
        if at == RETURN:
            reached.append(at)
            emu.emu_stop()
            return
        a, b, c = reg_args(emu)
        if at == INSIDE:
            if (a, b) != (X, Y & MASK):
                raise AssertionError("Wrong position supplied to inside")
            visits.append(c)
            return_to_caller(emu, int(c in inside_sectors))
        else:
            if (b, c) != (X, Y & MASK) or not bounds[a][2]:
                raise AssertionError("Wrong slope inputs")
            return_to_caller(emu, bounds[a][0 if at == CEIL else 1])

    for addr in (INSIDE, CEIL, FLOOR, RETURN):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=addr, end=addr)
    cpu.emu_start(LOOKUP, 0, count=400)

    expected = next((n for n in clipped if n in inside_sectors), None)
    if expected is None:
        eligible = (
            (max(ceiling - Z, Z - floor, 0), -n)
            for n, (ceiling, floor, _) in enumerate(bounds) if n in inside_sectors
        )
        expected = -min(eligible, default=(0, 1))[1]
    if reached != [RETURN] or cpu.reg_read(UC_X86_REG_EAX) != 711 or cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError("Wrong sector lookup return")
    if unpack("<h", cpu.mem_read(SECTOR, 2))[0] != expected:
        raise AssertionError("Wrong containing or nearest sector")
    if expected in clipped and visits != list(clipped[:clipped.index(expected) + 1]):
        raise AssertionError("Wrong order or early exit in the clipped list")


CASES = (
    (commit_trace, 3, (36, 18)),
    (commit_trace, 2, (-12, 18)),
    (commit_trace, 1, (-12, 27)),
    (lookup_sector, (0, 2, 1), {1, 2}, ((0, 160, False),) * 3),
    (lookup_sector, (0,), {1, 2}, ((0, 160, False), (120, 170, True), (130, 170, False))),
    (lookup_sector, (), {0, 2}, ((0, 94, False), (0, 130, False), (0, 94, True))),
    (lookup_sector, (), {0, 1, 2}, ((0, 160, False), (100, 100, True), (0, 77, False))),
    (lookup_sector, (), set(), ((0, 160, False),) * 3),
)
MUTATIONS = (
    (0x52aff, 0x74, 0), (0x52b35, 0x43, 2), (0x52b6f, 0x74, 3),
    (0x52c67, 0x7f, 5), (0x52c5a, 0x7d, 6),
)


def run_case(memory, case):
    check, *args = CASES[case]
    check(memory, *args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError("Unsupported executable SHA-256")
    memory = image(blob)
    for case in range(len(CASES)):
        run_case(memory, case)
    for address, replacement, witness in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            run_case(bytes(changed), witness)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
