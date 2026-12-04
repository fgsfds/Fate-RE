"""Check masked and translucent planar polygon rendering at the VGA and hline boundaries."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_opaque import REGISTERS
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE, UC_HOOK_INSN
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

CASES = ((1, 5, 27), (1, 11, 12), (2, 2, 34), (2, 15, 15))
ROUTINES = {0x74a80: 0x5c566, 0x74ad0: 0x5c5cb, 0x74bf0: 0x5c62c, 0x74c40: 0x5c697}


def check_span(memory, mode, left, right):
    cpu = engine(memory)
    row, stride, page, texture = 11, 16524, 12307, 293262
    u, v, u_step, v_step, area = 172003, 97268, 83, -29, 192
    for offset, value in ((0x48, right), (0x4c, left), (0x50, u)):
        cpu.mem_write(FRAME + offset, pack("<I", value))
    for offset, value in ((0x286bb0 + 4 * row, stride), (0x286b4c, page), (0x286a90, texture),
                          (0x14008, area), (0x286aa4, u_step), (0x286aa8, v_step)):
        cpu.mem_write(DS + offset, pack("<I", value & 0xffffffff))
    cpu.mem_write(DS + 0x14003, b"\x01")
    cpu.mem_write(DS + 0x14029, bytes([1, 2, 4, 8]))
    cpu.mem_write(DS + 0x2891d7, bytes([mode]))
    for reg, value in ((UC_X86_REG_EAX, row * 4), (UC_X86_REG_EBP, v), (UC_X86_REG_EBX, mode),
                       (UC_X86_REG_ECX, u_step), (UC_X86_REG_ESI, v_step)):
        cpu.reg_write(reg, value & 0xffffffff)
    calls, ports = [], []

    def draw(emu, address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        steps = unpack("<ii", emu.mem_read(DS + 0x286aa4, 8))
        calls.append((address, ret, *(emu.reg_read(reg) for reg in REGISTERS), *steps))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    def select_plane(_emu, port, size, value, _user):
        ports.append((port, size, value))

    for routine in ROUTINES:
        cpu.hook_add(UC_HOOK_CODE, draw, begin=routine, end=routine)
    cpu.hook_add(UC_HOOK_INSN, select_plane, None, 1, 0, UC_X86_INS_OUT)
    cpu.emu_start(0x5c48e, 0x5c73c, count=600)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5c73c
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    first, later = (0x74a80, 0x74ad0) if mode == 1 else (0x74bf0, 0x74c40)
    expected_calls, expected_ports = [], [] if mode == 1 else [(0x3ce, 1, 4)]
    for i, col in enumerate(range(left, min(right + 1, left + 4))):
        routine = first if i == 0 else later
        expected_calls.append((routine, ROUTINES[routine], texture, u + u_step * i,
                               ((right - col) // 4) << 16, 0, v + v_step * i,
                               page + stride + col // 4, u_step * 4, v_step * 4))
        expected_ports.append((0x3c5, 1, 1 << (col % 4)))
        if mode == 2:
            expected_ports.append((0x3cf, 1, col % 4))
    assert calls == expected_calls
    assert ports == expected_ports
    assert unpack("<ii", cpu.mem_read(DS + 0x286aa4, 8)) == (u_step, v_step)
    assert unpack("<I", cpu.mem_read(DS + 0x14008, 4)) == (area + ((right - left) if mode == 2 else 0),)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check_span(raw, *case)
    mutations = ((0x5c52d, 8, CASES[0]), (0x5c5bd, 0x28, CASES[0]), (0x5c68c, 1, CASES[2]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check_span(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
