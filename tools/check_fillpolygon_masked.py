"""Check polygon masking dispatch, planar setup, and scanline continuation."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_opaque import REGISTERS
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)


def put(cpu, address, value):
    cpu.mem_write(address, pack("<I", value & 0xffffffff))


def get(cpu, address):
    return unpack("<I", cpu.mem_read(address, 4))[0]


def span(memory, chain, mode, left, right):
    cpu = engine(memory)
    row, stride, page, texture = 4, 1199, 21613, 299325
    u, v, u_step, v_step, count = 45102, 39289, 127, 38, 273
    for offset, value in ((0x18, right - left), (0x48, right), (0x4c, left), (0x50, u)):
        put(cpu, FRAME + offset, value)
    for offset, value in ((0x286bb0 + 4 * row, stride), (0x286b4c, page + 110),
                          (0x286b74, page), (0x286a90, texture), (0x14008, count),
                          (0x286aa4, u_step), (0x286aa8, v_step)):
        put(cpu, DS + offset, value)
    cpu.mem_write(DS + 0x14003, bytes([chain]))
    for reg, value in ((UC_X86_REG_EAX, row * 4), (UC_X86_REG_EBP, v), (UC_X86_REG_EBX, mode),
                       (UC_X86_REG_ECX, u_step), (UC_X86_REG_ESI, v_step)):
        cpu.reg_write(reg, value)
    calls = []

    def draw(emu, address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = get(emu, sp)
        calls.append((address, ret, *(emu.reg_read(reg) for reg in REGISTERS)))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for routine in (0x74a80, 0x74bf0):
        cpu.hook_add(UC_HOOK_CODE, draw, begin=routine, end=routine)
    end = 0x5c4e6 if chain else 0x5c73c
    wrong = 0x5c73c if chain else 0x5c4e6
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=wrong, end=wrong)
    cpu.emu_start(0x5c48e, end, count=180)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if chain:
        assert not calls
        assert get(cpu, FRAME + 0x40) == min(right, left + 3)
        assert get(cpu, FRAME + 0x44) == page + 110 + stride
        assert get(cpu, DS + 0x286aa4) == u_step * 4
        assert get(cpu, DS + 0x286aa8) == v_step * 4
    else:
        routine, ret = (0x74a80, 0x5c71a) if mode == 1 else (0x74bf0, 0x5c732)
        assert calls == [(routine, ret, texture, u, (right - left) << 16, 0, v, page + stride + left)]
        assert get(cpu, DS + 0x14008) == count + (right - left if mode == 2 else 0)


def continuation(memory, spans, row, maximum):
    cpu = engine(memory)
    x, y, x_step, y_step, samples = 5193, 997, -31, 766, 0x354100
    for offset, value in ((8, maximum), (0x1c, spans), (0x24, row), (0x30, samples)):
        put(cpu, FRAME + offset, value)
    for offset, value in ((0x286a80, x_step), (0x286a58, y_step), (0x286ad0, x), (0x286ad4, y)):
        put(cpu, DS + offset, value)
    endpoints = (0x5c294, 0x5c274, 0x5c794)
    end = endpoints[0 if spans else 1 if row < maximum else 2]
    for alternate in endpoints:
        if end != alternate:
            cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=alternate, end=alternate)
    cpu.emu_start(0x5c73c, end, count=160)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert get(cpu, FRAME + 0x1c) == (spans - 1) & 0xffffffff
    adv = int(spans == 0)
    assert get(cpu, FRAME + 0x30) == samples + 84 * adv
    assert get(cpu, FRAME + 0x24) == row + adv
    assert get(cpu, DS + 0x286ad0) == x + x_step * adv
    assert get(cpu, DS + 0x286ad4) == y + y_step * adv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    spans = ((0, 1, 3, 31), (0, 2, 7, 10), (1, 1, 7, 8), (2, 2, 6, 20))
    rows = ((2, 7, 8), (0, 7, 8), (0, 8, 8))
    for case in spans:
        span(raw, *case)
    for case in rows:
        continuation(raw, *case)
    mutations = ((0x5c4c8, 4, span, spans[3]), (0x5c6fe, 8, span, spans[0]),
                 (0x5c767, 0x50, continuation, rows[1]))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(spans) + len(rows), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
