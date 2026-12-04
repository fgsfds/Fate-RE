"""Check the linked polygon clipper's viewport setup and first left-edge pass."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP

BEGIN, PAIRS, REJECT, BYPASS = 0x5b230, 0x5b5ce, 0x5bfad, 0x5b919
FRAME = STACK - 0x6c
SCREEN = (10, 17, 301, 197)
RX1, RY1, RX2, RY2 = 0x1cd160, 0x1d1160, 0x1cb160, 0x1cf160
IN_LINKS, OUT_LINKS, CUTS = 0x1c5160, 0x1c3160, 0x1d8560
CASES = (
    (8, (((21, 24), (117, 29), (90, 101)),)),
    (8, (((2, 40), (37, 22), (88, 71), (5, 109)),)),
    (8, (((-7, 89), (2, 79), (9, 41)),)),
    (2, (((29, 35), (86, 47), (39, 82)), ((5, 26), (39, 51), (60, 27)))),
    (8, (((47, 35), (80, 49)),)),
    (0, (((1, 24), (39, 34), (57, 49)),)),
)
MUTATIONS = ((0x5b252, 15, 1), (0x5b2d6, 0x7c, 1), (0x5b3dd, 5, 0))


def trunc(numerator, denominator):
    magnitude = abs(numerator) // abs(denominator)
    return -magnitude if (numerator < 0) != (denominator < 0) else magnitude


def check(memory, flags, loops):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    left, top, right, bottom = SCREEN
    for off, value in ((0x286b9c, left), (0x286b94, top), (0x286b98, right), (0x286b90, bottom)):
        cpu.mem_write(DS + off, pack("<i", value))
    projected = []
    output_links, crossings = [], []
    cursor = 0
    for loop in loops:
        vertices = [(x << 16, y << 16) for x, y in loop]
        base = len(projected)
        for local, ((x, y), (nx, ny)) in enumerate(zip(vertices, vertices[1:] + vertices[:1], strict=True)):
            for off, value in ((RX1, x), (RY1, y), (IN_LINKS, cursor + (local + 1) % len(vertices))):
                cpu.mem_write(DS + off + (cursor + local) * 4, pack("<i", value))
            d0, d1 = (left << 16) - x, (left << 16) - nx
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

    reached = BYPASS if not flags & 10 else PAIRS if len(projected) >= 3 else REJECT
    for address in (BYPASS, PAIRS, REJECT):
        if address != reached:
            cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                         begin=address, end=address)
    cpu.reg_write(UC_X86_REG_EAX, cursor)
    cpu.reg_write(UC_X86_REG_EDX, flags)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.emu_start(BEGIN, reached, count=2500)
    assert cpu.reg_read(UC_X86_REG_EIP) == reached
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    def word(address):
        return unpack("<i", cpu.mem_read(address, 4))[0]

    for offset, expected in ((0, flags), (4, cursor), (0x18, (bottom + 1) << 16),
                             (0x1c, top << 16), (0x20, left << 16), (0x24, (right + 1) << 16)):
        assert word(FRAME + offset) == expected, hex(offset)
    if reached != BYPASS:
        assert word(FRAME + 0x50) == len(projected)
        assert word(FRAME + 0x28) == len(projected)
        assert word(FRAME + 0x4c) == len(crossings)
        assert [word(DS + IN_LINKS + n * 4) for n in range(cursor)] == [-1] * cursor
        assert [(word(DS + RX2 + n * 4), word(DS + RY2 + n * 4)) for n in range(len(projected))] == projected
        assert [word(DS + OUT_LINKS + n * 4) for n in range(len(output_links))] == output_links
        assert [unpack("<H", cpu.mem_read(DS + CUTS + i * 2, 2))[0] for i in range(len(crossings))] == crossings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check(raw, *case)
    for address, replacement, witness in MUTATIONS:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
