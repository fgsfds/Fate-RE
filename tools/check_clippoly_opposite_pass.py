"""Verify right- and bottom-edge clipping of linked automap loops."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_clippoly_first_pass import CUTS, FRAME, RX1, RX2, RY1, RY2, IN_LINKS, OUT_LINKS, trunc
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

REJECT = 0x5b428
LOOPS = (
    (((8, 9), (15, 19), (21, 24)),),
    (((11, 17), (71, 18), (13, 55), (40, 62)),),
    (((57, 51), (70, 65), (89, 70)),),
    (((7, 12), (21, 25), (21, 40)), ((23, 11), (33, 53), (11, 25))),
)
MUTATIONS = ((0x5b967, 0x7c, 0, 1), (0x5bc79, 0x1c, 1, 1), (0x5ba6e, 5, 0, 0))


def check(memory, axis, loops):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    bound = (31 if axis == 0 else 45) << 16
    boundary_offset, count_in, count_out = (0x24, 4, 0x50) if axis == 0 else (0x18, 0x50, 4)
    x_in, y_in, x_out, y_out = (RX1, RY1, RX2, RY2) if axis == 0 else (RX2, RY2, RX1, RY1)
    link_in, link_out = (IN_LINKS, OUT_LINKS) if axis == 0 else (OUT_LINKS, IN_LINKS)
    cpu.mem_write(FRAME, pack("<I", 5))
    cpu.mem_write(FRAME + boundary_offset, pack("<i", bound))
    cpu.mem_write(FRAME + 0x1c, pack("<i", 10 << 16))
    projected, links, cuts = [], [], []
    count = 0
    for loop in loops:
        vertices = [(x << 16, y << 16) for x, y in loop]
        base = len(projected)
        for i, (p0, p1) in enumerate(zip(vertices, vertices[1:] + vertices[:1], strict=True)):
            for off, value in ((x_in, p0[0]), (y_in, p0[1]), (link_in, count + (i + 1) % len(vertices))):
                cpu.mem_write(DS + off + (count + i) * 4, pack("<i", value))
            d0, d1 = p0[axis] - bound, p1[axis] - bound
            if d0 < 0:
                projected.append(p0)
            if (d0 < 0) != (d1 < 0):
                if d0 < 0:
                    cuts.append(len(projected))
                projected.append(tuple(a + trunc((b - a) * d0, d0 - d1) for a, b in zip(p0, p1)))
        if len(projected) - base < 3:
            del projected[base:]
        else:
            links.extend(range(base + 1, len(projected)))
            links.append(base)
        count += len(vertices)
    cpu.mem_write(FRAME + count_in, pack("<i", count))
    begin, pairs = (0x5b919, 0x5bc5c) if axis == 0 else (0x5bc66, 0x5bf9f)
    stop, alternate = (pairs, REJECT) if len(projected) >= 3 else (REJECT, pairs)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=alternate, end=alternate)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(begin, stop, count=2500)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    def word(addr):
        return unpack("<i", cpu.mem_read(addr, 4))[0]

    assert word(FRAME + count_out) == word(FRAME + 0x28) == len(projected)
    assert word(FRAME + 0x4c) == len(cuts)
    assert [word(DS + link_in + n * 4) for n in range(count)] == [-1] * count
    assert [(word(DS + x_out + n * 4), word(DS + y_out + n * 4)) for n in range(len(projected))] == projected
    assert [word(DS + link_out + n * 4) for n in range(len(links))] == links
    assert [unpack("<H", cpu.mem_read(DS + CUTS + i * 2, 2))[0] for i in range(len(cuts))] == cuts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for axis in range(2):
        for loops in LOOPS:
            check(raw, axis, loops)
    for address, replacement, axis, index in MUTATIONS:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), axis, LOOPS[index])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=2 * len(LOOPS), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
