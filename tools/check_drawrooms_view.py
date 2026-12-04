"""Check room viewport setup, fixed-point projection, and stereo page selection."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP,
    UC_X86_REG_ESP,
)

CASES = ((0, 0, 0, 91, 1541), (1, 0, 7, 113, 1287),
         (1, 1, 7, 104, 1875), (1, 1, 3, 55, 1200))


def check_room(memory, stereo, eye, mode, horizon, angle):
    cpu = engine(memory)

    def put(offset, value):
        cpu.mem_write(DS + offset, pack("<I", value & 0xffffffff))

    def get(offset):
        return unpack("<i", cpu.mem_read(DS + offset, 4))[0]

    left, right, top, bottom, height = 13, 430, 7, 218, 197
    projection, horizon_ratio, view_scale, visibility, aspect = 83491, 54, 42867, 15341, 60102
    position = (24715, -17832, 404)
    frame_old, buffer, clock, old_area = 439120, 771219, 771, 9654
    cosine, sine, eye_shift = -9970, 13007, 97120
    for offset, value in (
        (0x286b98, right), (0x286b9c, left), (0x286b90, bottom), (0x286b94, top),
        (0x286af4, height), (0x286b00, projection), (0x286b14, horizon_ratio),
        (0x286ba0, view_scale), (0x286ba8, visibility), (0x286bac, aspect),
        (0x14010, 17), (0x1400c, old_area), (0x14014, stereo), (0x286b38, eye),
        (0x286b40, eye_shift), (0x286b24, mode), (0x286b74, frame_old),
        (0x13ff0, buffer), (0x287e88, clock),
    ):
        put(offset, value)
    for added, value in ((0, sine), (512, cosine)):
        cpu.mem_write(DS + 0x2300a0 + ((angle + added) & 2047) * 2, pack("<h", value))
    packed_angle = 0x8a19f800 | angle
    for reg, value in zip((UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX),
                          (*position, packed_angle), strict=True):
        cpu.reg_write(reg, value & 0xffffffff)
    cpu.mem_write(FRAME + 0x10, pack("<ii", horizon, 0x2009))
    cpu.emu_start(0x44799, 0x4498c, count=240)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x4498c
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<hh", cpu.mem_read(DS + 0x289148, 4)) == (angle, 0x2009)
    result_horizon = ((horizon - 100) * projection >> 16) + height // 2
    base_vis = visibility * projection >> 16
    aspect_vis = base_vis * aspect >> 16
    assert get(0x14010) == 0
    assert get(0x1400c) == old_area + (right - left + 1) * (bottom - top + 1)
    assert get(0x286ae4) == result_horizon
    assert get(0x286acc) == -result_horizon * horizon_ratio
    assert get(0x286afc) == (height - result_horizon) * horizon_ratio
    assert get(0x286aa0) == view_scale * projection >> 16
    assert get(0x286a9c) == base_vis
    assert get(0x286a98) == aspect_vis
    assert get(0x286a94) == aspect_vis * 320 >> 8
    assert get(0x2863c0) == clock
    assert (get(0x286ac8), get(0x286af8)) == (cosine, sine)
    x, y, z = position
    if stereo:
        side = -1 if eye else 1
        x += side * (sine * eye_shift >> 24)
        y -= side * (cosine * eye_shift >> 24)
    assert (get(0x286ad0), get(0x286ad4), get(0x286ad8)) == (x, y, z)
    assert get(0x286b74) == (buffer + eye * 65536 if stereo and mode == 7 else frame_old)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check_room(raw, *case)
    mutations = ((0x447d5, 3, CASES[0]), (0x447f1, 101, CASES[1]), (0x44985, 2, CASES[2]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check_room(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
