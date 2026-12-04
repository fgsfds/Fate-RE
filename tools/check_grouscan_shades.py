"""Check the sloped plane's column limits and bidirectional shade interpolation."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP

def put_frame(cpu, index, value):
    cpu.mem_write(FRAME + index, pack("<I", value & 0xffffffff))

def frame(cpu, index):
    return unpack("<I", cpu.mem_read(FRAME + index, 4))[0]

def clipped_column(memory, ceiling, bounds):
    cpu = engine(memory)
    col, bias = 17, 5
    upper, lower, ceiling_clip, floor_clip = bounds
    for address, val in ((0x19e6e0, upper), (0x1a7ce0, lower),
                         (0x19f360, ceiling_clip), (0x1a3e60, floor_clip)):
        cpu.mem_write(DS + address + col * 2, pack("<h", val))
    put_frame(cpu, 0x3c, (bias << 15) | 13)
    put_frame(cpu, 0x48, col)
    cpu.mem_write(FRAME + 0x64, bytes([ceiling]))
    cpu.reg_write(UC_X86_REG_EAX, col)
    top = max(upper, ceiling_clip) if ceiling else upper
    bottom = (lower if ceiling else min(lower, floor_clip)) - 1
    done, other = (0x5fc01, 0x5fe73) if top <= bottom else (0x5fe73, 0x5fc01)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x5fb6a, done, count=120)
    assert cpu.reg_read(UC_X86_REG_EIP) == done
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert frame(cpu, 0x40) == top and frame(cpu, 0x44) == bottom
    if top <= bottom:
        at = DS + 0x1e0a60
        assert cpu.reg_read(UC_X86_REG_EDI) == at + 4 * (top + bias)
        assert frame(cpu, 0x4c) == at + 4 * (bottom + bias)

def shade_lists(memory):
    cpu = engine(memory)
    near, far = 636, -1103
    near_address, far_address = DS + 0x1e0b60, DS + 0x1e0bb8
    step, palette, shade, visibility, value = 57, 0x41700, 12, 261197, 5199201
    for slot, data in ((0x4c, far_address), (0x50, step), (0x54, palette),
                       (0x58, far), (0x5c, near), (0x60, far_address)):
        put_frame(cpu, slot, data)
    for addr, data in ((0x286a88, shade), (0x286ab8, visibility)):
        cpu.mem_write(DS + addr, pack("<i", data))
    expected = []
    for depth in (near, far):
        bits, = unpack("<I", pack("<f", depth))
        slot = (bits & 0x7ff000) >> 10
        cpu.mem_write(DS + 0x1d3160 + slot, pack("<i", value))
        shift = (((bits - 0x3f800000) & 0xffffffff) >> 23) & 31
        reciprocal = (value >> shift) ^ (-1 if depth < 0 else 0)
        expected.append((reciprocal * visibility >> 24) & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EDI, near_address)
    cpu.reg_write(UC_X86_REG_EBP, near_address)
    seen = []
    def lookup(emu, _address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        seen.append((ret, emu.reg_read(UC_X86_REG_EAX), emu.reg_read(UC_X86_REG_EDX)))
        emu.reg_write(UC_X86_REG_EAX, 4 + len(seen))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)
    cpu.hook_add(UC_HOOK_CODE, lookup, begin=0x5fed7, end=0x5fed7)
    cpu.emu_start(0x5fc01, 0x5fd05, count=220)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5fd05
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert seen == [(0x5fc5b, expected[0], shade), (0x5fcdc, expected[1], shade)]
    assert unpack("<I", cpu.mem_read(near_address, 4)) == (palette + (5 << 8),)
    assert unpack("<I", cpu.mem_read(far_address, 4)) == (palette + (6 << 8),)
    assert frame(cpu, 0x5c) == near - step
    assert frame(cpu, 0x58) == (far + step) & 0xffffffff
    assert frame(cpu, 0x60) == far_address + 4
    assert cpu.reg_read(UC_X86_REG_EBP) == near_address - 4

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    cases = ((0, (14, 29, 16, 26)), (0, (8, 17, 11, 29)),
             (1, (12, 34, 18, 38)), (1, (26, 24, 17, 29)))
    for case in cases:
        clipped_column(raw, *case)
    shade_lists(raw)
    mutations = ((0x5fb72, 0x74, clipped_column, cases[0]),
                 (0x5fbe4, 14, clipped_column, cases[2]),
                 (0x5fc61, 7, shade_lists, ()))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=1 + len(cases), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
