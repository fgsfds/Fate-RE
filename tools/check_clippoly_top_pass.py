"""Check the polygon clipper's top-edge pass after the left-edge buffer swap."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

BEGIN, PAIRS, REJECT = 0x5b5d8, 0x5b90f, 0x5b428
FRAME = STACK - 0x6c
SCREEN = (10, 17, 301, 197)
RX_IN, RY_IN, RX_OUT, RY_OUT = 0x1cb160, 0x1cf160, 0x1cd160, 0x1d1160
IN_LINKS, OUT_LINKS, CUTS = 0x1c3160, 0x1c5160, 0x1d8560
CASES = (
    (((21, 24), (117, 29), (90, 101)),),
    (((32, 5), (37, 22), (88, 71), (95, 14)),),
    (((71, 5), (62, 14), (89, 11)),),
    (((29, 35), (86, 47), (39, 82)), ((5, 16), (39, 51), (60, 27))),
    (((47, 35), (80, 49)),),
)
MUTATIONS = ((0x5b5eb, 0x18, 1), (0x5b61a, 0x7c, 1), (0x5b721, 5, 0))


def trunc(numerator, denominator):
    magnitude = abs(numerator) // abs(denominator)
    return -magnitude if (numerator < 0) != (denominator < 0) else magnitude


def check(memory, loops):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    _left, top, _right, bottom = SCREEN
    cpu.mem_write(FRAME + 0x1c, pack("<i", top << 16))
    cpu.mem_write(FRAME + 0x18, pack("<i", (bottom + 1) << 16))
    projected = []
    output_links, crossings = [], []
    cursor = 0
    for loop in loops:
        vertices = [(x << 16, y << 16) for x, y in loop]
        base = len(projected)
        for local, ((x, y), (nx, ny)) in enumerate(zip(vertices, vertices[1:] + vertices[:1], strict=True)):
            for off, value in ((RX_IN, x), (RY_IN, y), (IN_LINKS, cursor + (local + 1) % len(vertices))):
                cpu.mem_write(DS + off + (cursor + local) * 4, pack("<i", value))
            d0, d1 = (top << 16) - y, (top << 16) - ny
            if d0 < 0:
                projected.append((x, y))
            if (d0 < 0) != (d1 < 0):
                if d0 < 0:
                    crossings.append(len(projected))
                projected.append((x + trunc((nx - x) * d0, d0 - d1),
                                  y + trunc((ny - y) * d0, d0 - d1)))
        if len(projected) - base < 3:
            del projected[base:]
        else:
            output_links.extend(range(base + 1, len(projected)))
            output_links.append(base)
        cursor += len(loop)

    reached = PAIRS if len(projected) >= 3 else REJECT
    for address in (PAIRS, REJECT):
        if address != reached:
            cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                         begin=address, end=address)
    cpu.mem_write(FRAME + 0x50, pack("<i", cursor))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(BEGIN, reached, count=2500)
    assert cpu.reg_read(UC_X86_REG_EIP) == reached
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    def word(address):
        return unpack("<i", cpu.mem_read(address, 4))[0]

    assert word(FRAME + 4) == len(projected)
    assert word(FRAME + 0x28) == len(projected)
    assert word(FRAME + 0x4c) == len(crossings)
    assert [word(DS + IN_LINKS + n * 4) for n in range(cursor)] == [-1] * cursor
    assert [(word(DS + RX_OUT + n * 4), word(DS + RY_OUT + n * 4)) for n in range(len(projected))] == projected
    assert [word(DS + OUT_LINKS + n * 4) for n in range(len(output_links))] == output_links
    assert [unpack("<H", cpu.mem_read(DS + CUTS + i * 2, 2))[0] for i in range(len(crossings))] == crossings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check(raw, case)
    for address, replacement, witness in MUTATIONS:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
