"""Check packed and planar polygon span arguments at the horizontal renderer boundary."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE, UC_HOOK_INSN
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

REGISTERS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
             UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)
CASES = ((0, 9, 24), (1, 3, 24), (2, 8, 8), (1, 11, 12))
START, END, HLINE = 0x5c375, 0x5c73c, 0x74150


def opaque_span(memory, chain, left, right):
    cpu = engine(memory)
    row, row_base, packed_page, planar_page = 17, 22344, 31438, 51272
    u, v, u_step, v_step, shade = 908119, 977331, 237, -53, 37
    for offset, value in (
        (0x18, right - left), (0x24, row), (0x48, right), (0x4c, left), (0x50, u)
    ):
        cpu.mem_write(FRAME + offset, pack("<I", value))
    for offset, value in (
        (0x286bb0 + 4 * row, row_base), (0x286b74, packed_page), (0x286b4c, planar_page),
        (0x286a88, shade), (0x286aa4, u_step), (0x286aa8, v_step),
    ):
        cpu.mem_write(DS + offset, pack("<I", value & 0xffffffff))
    cpu.mem_write(DS + 0x14003, bytes([chain]))
    cpu.mem_write(DS + 0x14029, bytes([1, 2, 4, 8]))
    for reg, value in ((UC_X86_REG_EAX, row * 4), (UC_X86_REG_EBP, v),
                       (UC_X86_REG_ECX, u_step), (UC_X86_REG_ESI, v_step)):
        cpu.reg_write(reg, value & 0xffffffff)
    calls, ports = [], []

    def draw(emu, _address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        steps = unpack("<ii", emu.mem_read(DS + 0x286aa4, 8))
        calls.append((ret, *(emu.reg_read(reg) for reg in REGISTERS), *steps))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    def select_plane(_emu, port, size, value, _user):
        ports.append((port, size, value))

    cpu.hook_add(UC_HOOK_CODE, draw, begin=HLINE, end=HLINE)
    cpu.hook_add(UC_HOOK_INSN, select_plane, None, 1, 0, UC_X86_INS_OUT)
    cpu.emu_start(START, END, count=800)
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if chain:
        columns = range(left, min(right + 1, left + 4))
        assert ports == [(0x3c5, 1, 1 << (col % 4)) for col in columns]
        assert calls == [
            (0x5c41c, (right - col) // 4, 0xffffffff, shade << 8,
             v + (col - left) * v_step, u + (col - left) * u_step,
             planar_page + row_base + col // 4, u_step * 4, v_step * 4)
            for col in columns
        ]
        assert unpack("<I", cpu.mem_read(FRAME + 0x4c, 4)) == (columns.stop,)
    else:
        assert not ports
        assert calls == [(0x5c489, right - left, 0xffffffff, shade << 8, v, u,
                          packed_page + row_base + left, u_step, v_step)]
    assert unpack("<ii", cpu.mem_read(DS + 0x286aa4, 8)) == (u_step, v_step)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        opaque_span(raw, *case)
    mutations = ((0x5c386, 1, CASES[1]), (0x5c3a4, 3, CASES[1]), (0x5c472, 7, CASES[0]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            opaque_span(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
