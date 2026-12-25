"""Test both passes of the linked four-corner sprite clipper independently."""
import argparse
from pathlib import Path
from struct import pack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, bind_leaf_details, verify_leaf_relocations

ENTRY, RAW, SIZE = 0x59135, 0x7e735, 639
STACK, STOP = 0x3e0000, 0x3f0000
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
PRESERVED = (reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
ARRAYS = tuple(DS + DATA_OFFSETS[name] for name in ('_rx1', '_ry1', '_rx2', '_ry2'))


def strip(points, axis, low, high):
    """Keep vertices inside the strip and insert crossings in traversal order."""
    result = []
    for p, q in zip(points, points[1:] + points[:1]):
        a, b = p[axis], q[axis]
        if low <= a <= high:
            result.append(p)
        # The inclusive vertex test and the half-open edge test are different.
        # An endpoint on the low boundary can appear twice in the output.
        for boundary in sorted((low, high), reverse=b < a):
            if min(a, b) <= boundary < max(a, b):
                offset = (q[1-axis] - p[1-axis]) * abs(boundary - a)
                delta = abs(offset) // abs(b - a)
                other = p[1-axis] + (delta if offset >= 0 else -delta)
                result.append((other, boundary) if axis else (boundary, other))
    return result


def cases():
    for points in (
            [(2, 2), (12, 2), (12, 6), (2, 6)],
            [(-9, 3), (-1, 1), (-2, 9), (-8, 8)],
            [(1, 15), (12, 17), (10, 22), (0, 20)],
            [(-3, -5), (20, -5), (20, 14), (-3, 14)],
            [(7, -3), (18, 4), (7, 12), (-4, 4)],
            [(0, 0), (15, 0), (15, 9), (0, 9)],
            [(-4, 2), (0, 0), (13, 5), (9, 9)],
            [(9, -1), (16, 7), (14, 11), (6, 3)],
            [(15, 0), (17, 0), (17, 9), (15, 9)]):
        for scale in (1, 65536):
            vertices = [(x * scale, y * scale) for x, y in points]
            for low in (0, 1):
                bounds = low, low, 15 * scale - low, 9 * scale - low
                yield vertices, bounds
                yield vertices[::-1], bounds


def write_axis(buffer, points, axis):
    # Preserve the guard words, unused slots and any surviving input vertices.
    assert len(points) <= 16
    buffer[4:4 + 4 * len(points)] = pack(f"<{len(points)}i", *(p[axis] for p in points))


def exercise(base, code):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(base, code)
    seen = set()
    cpu.hook_add(UC_HOOK_CODE, lambda _, addr, size, data: seen.add(addr))
    for index, (vertices, bounds) in enumerate(cases(), 1):
        left, top, right, bottom = bounds
        scratch = strip(vertices, 0, left, right)
        result = strip(scratch, 1, top, bottom) if len(scratch) >= 3 else []
        expected = {}
        for k, addr in enumerate(ARRAYS):
            buf = bytearray(b"\xa5" * 72)
            if k < 2:
                write_axis(buf, vertices, k)
            cpu.mem_write(addr - 4, bytes(buf))
            write_axis(buf, result if k < 2 else scratch, k % 2)
            expected[addr] = buf
        for r, value in zip(ARGS, bounds):
            cpu.reg_write(r, value)
        for r in PRESERVED:
            cpu.reg_write(r, 0x81000000 + r)
        cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
        cpu.mem_write(STACK, pack("<I", STOP))
        cpu.emu_start(base, STOP, count=4000)
        assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
        assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 4
        assert all(cpu.reg_read(r) == 0x81000000 + r for r in PRESERVED)
        assert cpu.reg_read(reg.UC_X86_REG_EAX) == len(result), index
        for addr, buf in expected.items():
            assert cpu.mem_read(addr - 4, len(buf)) == buf, (index, hex(addr))
    instructions = {i.address for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, base)}
    assert len(instructions) == 193 and seen == instructions, sorted(instructions - seen)
    print(f"PASS: four-corner clipping at {base:#x}, {index} cases, {len(seen)} instructions")


def check(executable, blob):
    code, refs = bind_leaf_details(blob, "clippoly4_", DATA_OFFSETS, address=ENTRY)
    assert len(refs) == 30 and code == executable[RAW:RAW + SIZE]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)["pointers"], ENTRY)
    data = {key: DATA_OFFSETS[key] + DS for key in ("_rx1", "_ry1", "_rx2", "_ry2")}
    original = image(executable)[ENTRY:ENTRY + SIZE]
    for base in (ENTRY, 0x330000):
        loaded, _ = bind_leaf_details(blob, "clippoly4_", data, address=base)
        assert loaded == original
        exercise(base, loaded)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("object", type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
