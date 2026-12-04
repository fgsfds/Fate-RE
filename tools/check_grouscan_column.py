"""Check sloped-plane column setup, screen addresses, and raster loop advancement."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE, UC_HOOK_INSN
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ARGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
        UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)

def put(cpu, offset, value):
    cpu.mem_write(DS + offset, pack("<I", value & 0xffffffff))

def get(cpu, offset):
    return unpack("<i", cpu.mem_read(DS + offset, 4))[0]

def set_frame(cpu, **slots):
    for offset, value in slots.items():
        cpu.mem_write(FRAME + int(offset[1:], 16), pack("<I", value & 0xffffffff))

def setup_case(memory, planar):
    cpu = engine(memory)
    x, y, step, offset = -428541, 991721, -86623, 27771
    top, bottom = 18, 36
    for address, value in ((0x286a4c, x), (0x286a58, y), (0x286a8c, step), (0x286a60, offset)):
        put(cpu, address, value)
    cpu.mem_write(DS + 0x14003, bytes([planar]))
    set_frame(cpu, p40=top, p44=bottom)
    end, other = (0x5fd63, 0x5fde7) if planar else (0x5fde7, 0x5fd63)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x5fd05, end, count=120)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert (get(cpu, 0x286a48), get(cpu, 0x286a54)) == (x >> 10, y >> 10)
    assert get(cpu, 0x286aac) == (bottom * step >> 16) + (offset >> 6)
    assert unpack("<i", cpu.mem_read(FRAME + 0x38, 4)) == (bottom - top + 1,)
    assert cpu.reg_read(UC_X86_REG_ESI) == bottom * 4

def draw_case(memory, planar, column, last):
    cpu = engine(memory)
    bottom, pitch, row, base, length, shade_list = 24, 69, 10279, 720, 17, 419
    x, y, z, dx, dy, dz = 9321, -572, 50104, -898, 22, -3199
    reciprocal, tex_x, tex_y, page, viewport = 5781, 6386, 7761, 19324, 5
    for off, value in ((0x286bb0 + bottom * 4, row), (0x286b4c, page), (0x286b74, page),
                       (0x286ae8, viewport), (0x286a4c, x), (0x286a58, y), (0x286a60, z),
                       (0x286a78, dx), (0x286a7c, dy), (0x286a70, dz)):
        put(cpu, off, value)
    set_frame(cpu, p0=last, p10=pitch, p38=length, p3c=base, p48=column, p4c=shade_list)
    for reg, value in ((UC_X86_REG_EAX, reciprocal), (UC_X86_REG_EDX, tex_x),
                       (UC_X86_REG_ESI, bottom * 4), (UC_X86_REG_EDI, tex_y)):
        cpu.reg_write(reg, value)
    calls, timer = [], []
    def stub(emu, address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        if address == 0x74f70:
            calls.append((ret, *(emu.reg_read(reg) for reg in ARGS)))
        else:
            timer.append(ret)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)
    for address in (0x74f70, 0x31ec4):
        cpu.hook_add(UC_HOOK_CODE, stub, begin=address, end=address)
    end, other = (0x5fb6a, 0x5fed0) if column < last else (0x5fed0, 0x5fb6a)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x5fdcc if planar else 0x5fe32, end, count=160)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    destination = page + row + ((column + viewport) // 4 if planar else column + viewport)
    assert calls == [(0x5fe67, destination, reciprocal, shade_list, length, tex_x, tex_y)]
    assert timer == ([0x5fe73] if column % 16 == 0 else [])
    assert (get(cpu, 0x286a4c), get(cpu, 0x286a58), get(cpu, 0x286a60)) == (x + dx, y + dy, z + dz)
    for off, value in ((0x14, destination), (0x3c, base + pitch), (0x48, column + 1)):
        assert unpack("<i", cpu.mem_read(FRAME + off, 4)) == (value,)

def reciprocal_case(memory, planar, depth):
    cpu = engine(memory)
    x, y, lookup = 3910, 14725, 72803542
    for off, val in ((0x286aac, depth), (0x286a80, x), (0x286a50, y)):
        put(cpu, off, val)
    arg = depth >> 3
    bits, = unpack("<I", pack("<f", arg))
    index = (bits & 0x7ff000) >> 10
    shift = (((bits - 0x3f800000) & 0xffffffff) >> 23) & 31
    put(cpu, 0x1d3160 + index, lookup)
    start, end = (0x5fd81, 0x5fdcc) if planar else (0x5fde7, 0x5fe32)
    cpu.emu_start(start, end, count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert (get(cpu, 0x286b20) & 0xffffffff) == bits
    sign = -1 if arg < 0 else 0
    assert cpu.reg_read(UC_X86_REG_EAX) == ((lookup >> shift) ^ sign) & 0xffffffff
    assert cpu.reg_read(UC_X86_REG_EDX) == x
    assert cpu.reg_read(UC_X86_REG_EDI) == y

def plane_case(memory, column, viewport):
    cpu = engine(memory)
    set_frame(cpu, p48=column)
    put(cpu, 0x286ae8, viewport)
    cpu.mem_write(DS + 0x14029, b"\x01\x02\x04\x08")
    writes = []
    cpu.hook_add(UC_HOOK_INSN, lambda _, port, size, value, user: writes.append((port, size, value)),
                 None, 1, 0, UC_X86_INS_OUT)
    cpu.emu_start(0x5fd63, 0x5fd81, count=30)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5fd81
    assert writes == [(0x3c5, 1, 1 << ((column + viewport) & 3))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    cases = ((0, 16, 18), (1, 15, 15), (1, 32, 33))
    for planar in (0, 1):
        setup_case(raw, planar)
    for case in cases:
        draw_case(raw, *case)
    reciprocal = ((1, 6221), (0, -17099))
    for case in reciprocal:
        reciprocal_case(raw, *case)
    plane_case(raw, 11, 5)
    mutations = ((0x5fd0c, 9, setup_case, (0,)), (0x5fdd8, 1, draw_case, cases[1]),
                 (0x5fe6c, 0x74, draw_case, cases[0]),
                 (0x5fd8e, 4, reciprocal_case, reciprocal[0]), (0x5fd77, 0xc4, plane_case, (11, 5)))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=3 + len(cases) + len(reciprocal), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
