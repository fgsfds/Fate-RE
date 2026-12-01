"""Check front-facing wall projection and viewport clipping for sector scans."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

CASES = (
    ((-220, 1024), (119, 980)), ((-1400, 1200), (220, 950)),
    ((-220, 1000), (1500, 1200)), ((-1300, 1000), (1700, 1150)),
    ((-10, 150), (20, 175)), ((270, 1045), (-241, 1051)),
    ((-1700, 1100), (-1810, 1300)), ((1, 800), (2, 800)),
)
ACCEPT, REJECT = 0x4517c, 0x451cc

def div(a, b):
    mag = abs(a) // abs(b)
    return -mag if (a < 0) != (b < 0) else mag

def expected(first, last, width):
    a, z1 = first
    b, z2 = last
    if max(z1, z2) < 256 or a * z2 - b * z1 >= 0:
        return None
    half = width // 2
    if a >= -z1:
        if a > z1 or not z1:
            return None
        xl = min(width - 1, half + div(a * half, z1) + (a >= 0))
        dl = z1
    else:
        den = z1 - z2 + a - b
        if b < -z2 or not den:
            return None
        xl = 0
        dl = z1 + div((a + z1) * (z2 - z1), den)
    if dl < 256:
        return None
    if b <= z2:
        if b < -z2 or not z2:
            return None
        xr = min(width - 1, half + div(b * half, z2) - (b < 0))
        dr = z2
    else:
        den = b - a + z1 - z2
        if a > z1 or not den:
            return None
        xr = width - 1
        dr = z1 + div((z1 - a) * (z2 - z1), den)
    return (xl, xr, dl, dr) if dr >= 256 and xl <= xr else None

def project(memory, first, last):
    cpu = engine(memory)
    width, index = 320, 17
    cpu.mem_write(FRAME + 4, pack("<i", first[0]))
    cpu.mem_write(FRAME + 0xc, pack("<i", last[0]))
    cpu.reg_write(UC_X86_REG_EBP, first[1])
    cpu.reg_write(UC_X86_REG_EAX, last[1])
    cpu.mem_write(DS + 0x140b5, pack("<i", width))
    cpu.mem_write(DS + 0x286b08, pack("<i", width // 2))
    cpu.mem_write(DS + 0x289130, pack("<h", index))
    values = expected(first, last, width)
    end, other = (ACCEPT, REJECT) if values else (REJECT, ACCEPT)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x44f4e, end, count=230)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if values:
        actual = tuple(unpack("<i", cpu.mem_read(DS + offset + 4 * index, 4))[0]
                       for offset in (0x1c5160, 0x1c3160, 0x1c9160, 0x1c7160))
        assert actual == values

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        project(raw, *case)
    mutations = ((0x44f83, 0x8c, CASES[0]), (0x44fd4, 0x7d, CASES[0]), (0x450d1, 0x7d, CASES[0]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            project(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
