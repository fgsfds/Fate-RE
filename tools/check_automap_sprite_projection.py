"""Verify automap floor sprite projected vertices and packed viewport masks."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

BEGIN, ACCEPT, REJECT = 0x5aa29, 0x5ad12, 0x5b216
CASES = (
    (((1200, 1300), (2200, 3500), (1790, 2100)), (0, 0, 319, 199)),
    (((-5000, 4800), (7100, 5700), (9100, 13200)), (17, 20, 319, 155)),
    (((10200, 1250), (12200, 2500), (11000, 3170)), (0, 0, 105, 199)),
    (((-12200, -6300), (-9900, -7200), (-9100, -10100)), (33, 18, 299, 190)),
)
MUTATIONS = ((0x5aa64, 14, 0), (0x5aadb, 5, 1), (0x5ad0d, 0x84, 0))


def check(memory, vertices, bounds):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    ox, oy = 1091, 1127
    width, height = 320, 200
    sine, cosine, aspect_sine, aspect_cosine = 3300000, -1800000, 2960000, -2210000
    left, top, right, bottom = bounds
    left, top = left << 16, top << 16
    right, bottom = ((right + 1) << 16) - 1, ((bottom + 1) << 16) - 1
    (x0, y0), (x1, y1), (x2, y2) = vertices
    for off, value in ((0, oy), (4, ox), (0x14, x0), (0x40, y0), (0x30, x1),
                       (0x34, y1), (0x2c, x2), (0x28, y2), (0x54, cosine), (0x58, sine),
                       (0x5c, aspect_sine), (0x60, aspect_cosine), (0x64, bottom),
                       (0x68, left), (0x6c, top), (0x70, right), (0x98, 0)):
        cpu.mem_write(FRAME + off, pack("<i", value))
    cpu.mem_write(DS + 0x287e90, pack("<i", width))
    cpu.mem_write(DS + 0x287e8c, pack("<i", height))
    for reg, value in ((UC_X86_REG_EBX, sine), (UC_X86_REG_EBP, x0),
                       (UC_X86_REG_ECX, ox), (UC_X86_REG_EDX, 4),
                       (UC_X86_REG_ESI, oy), (UC_X86_REG_ESP, FRAME)):
        cpu.reg_write(reg, value & 0xffffffff)
    xs = [((x - ox) * sine - (y - oy) * cosine >> 12) + (width << 15) for x, y in vertices]
    ys = [((y - oy) * aspect_sine + (x - ox) * aspect_cosine >> 12) + (height << 15) for x, y in vertices]
    xs.append(xs[0] + xs[2] - xs[1])
    ys.append(ys[0] + ys[2] - ys[1])
    expected = 0
    for x, y in zip(xs, ys, strict=True):
        outside = (x < left) * 8 + (x > right) * 4 + (y < top) * 2 + (y > bottom)
        expected |= ((outside ^ 15) << 4) | outside
    stop, alternate = (ACCEPT, REJECT) if expected & 0xf0 == 0xf0 else (REJECT, ACCEPT)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.emu_start(BEGIN, stop, count=1100)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert list(unpack("<4i", cpu.mem_read(DS + 0x1cd160, 16))) == xs
    assert list(unpack("<4i", cpu.mem_read(DS + 0x1d1160, 16))) == ys
    assert unpack("<I", cpu.mem_read(FRAME + 0x98, 4)) == (expected,)


def check_mask(memory, bits):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for reg, bit in ((UC_X86_REG_EAX, 8), (UC_X86_REG_EBX, 4),
                     (UC_X86_REG_ECX, 2), (UC_X86_REG_EDX, 1)):
        cpu.reg_write(reg, (-7123 if bits & bit else 103121) & 0xffffffff)
    cpu.emu_start(0x59f9d, 0x59fb5, count=30)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x59fb5
    assert cpu.reg_read(UC_X86_REG_EAX) == ((bits ^ 15) << 4) | bits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check(raw, *case)
    for address, replacement, witness in MUTATIONS:
        memory = bytearray(raw)
        assert memory[address] != replacement
        memory[address] = replacement
        try:
            check(bytes(memory), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    for bits in range(16):
        check_mask(raw, bits)
    memory = bytearray(raw)
    assert memory[0x59fa2] != 0x01
    memory[0x59fa2] = 0x01
    try:
        check_mask(bytes(memory), 4)
    except (AssertionError, UcError):
        pass
    else:
        raise AssertionError("Fixture accepted removal of the right-edge carry")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + 16, mutations=len(MUTATIONS) + 1))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
