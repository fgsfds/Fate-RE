"""Check 2D map wall visibility and selected-wall colors."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

WALLS, SHOW, SELECTED, EDITOR = 0x2310a0, 0x1ec920, 0x28913c, 0x14185
CASES = (
    (0, 14, -1, (), -1, -1, 0, 0),
    (0, 5, -1, (5,), 5, -1, 2, 0),
    (0, 13, 7, (7, 13), -1, -1, 0, 1),
    (0, 6, 3, (6,), 3, 6, 2, 1),
    (0, 4, 11, (4, 11), 4, 11, 2, 0),
    (1, 8, 2, (), -1, -1, 0, 0),
    (1, 1, 7, (), 5, -1, 2, 1),
    (1, 9, -1, (), 9, -1, 0, 0),
)


def check_wall(memory, editor, index, neighbor, visible, selected, selected_neighbor, frame, cstat):
    cpu = engine(memory)
    wall = DS + WALLS + index * 32
    cpu.mem_write(DS + EDITOR, pack("<h", editor))
    cpu.mem_write(DS + SELECTED, pack("<h", selected))
    cpu.mem_write(DS + 0x287e74, bytes([frame]))
    cpu.mem_write(DS + 0x14029, bytes([1 << bit for bit in range(8)]))
    cpu.mem_write(wall + 10, pack("<h", neighbor))
    cpu.mem_write(wall + 14, pack("<H", cstat))
    if selected >= 0 and selected != index:
        cpu.mem_write(DS + WALLS + selected * 32 + 10, pack("<h", selected_neighbor))
    visible_bits = bytearray(4)
    for shown in visible:
        visible_bits[shown // 8] |= 1 << (shown % 8)
    cpu.mem_write(DS + SHOW, bytes(visible_bits))
    cpu.mem_write(FRAME + 0x24, pack("<I", index))
    cpu.mem_write(FRAME + 0x4c, b"\xff")
    cpu.reg_write(UC_X86_REG_EBX, index)
    cpu.reg_write(UC_X86_REG_ESI, wall)

    skip = (not editor and index not in visible) or (0 <= neighbor < index and (editor or neighbor in visible))
    end, other = (0x5580d, 0x55382) if skip else (0x55382, 0x5580d)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x55291, end, count=140)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if skip:
        expected = 255
    else:
        highlighted = selected == index or (neighbor >= 0 and selected >= 0 and selected_neighbor == index)
        expected = 7 if neighbor < 0 else 4 + (cstat & 1)
        if highlighted and frame & 2:
            expected += 8
    assert cpu.mem_read(FRAME + 0x4c, 1)[0] == expected



def check_entry(memory, video_mode, editor, count):
    cpu = engine(memory)
    cpu.mem_write(DS + 0x140ba, pack("<I", video_mode))
    cpu.mem_write(DS + EDITOR, pack("<h", editor))
    cpu.mem_write(DS + 0x289152, pack("<h", count))
    # Use nonzero saved arguments at the entry to the editor gate.
    cpu.mem_write(FRAME + 8, pack("<I", 313))
    cpu.mem_write(FRAME + 12, pack("<I", 179))
    cpu.mem_write(FRAME + 0x60, pack("<h", -9))
    calls = []

    def stub(emu, address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        calls.append((address, ret))
        extra = 4 if address == 0x54f84 else 0
        emu.reg_write(UC_X86_REG_ESP, sp + 4 + extra)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for target in (0x31ec4, 0x54f22, 0x54f84):
        cpu.hook_add(UC_HOOK_CODE, stub, begin=target, end=target)
    end, alternate = (0x55e24, 0x55819) if video_mode == 200 else (0x55819, 0x55e24)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=alternate, end=alternate)
    cpu.emu_start(0x55231, end, count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if video_mode == 200:
        assert not calls
    else:
        pre_draw = [(0x31ec4, 0x55250), (0x54f22, 0x55255), (0x31ec4, 0x5525a), (0x54f84, 0x55270)]
        assert calls == ([] if editor else pre_draw) + [(0x31ec4, 0x55275)]
        assert cpu.reg_read(UC_X86_REG_EAX) == (count - 1) & 0xffffffff
        assert cpu.reg_read(UC_X86_REG_ESI) == DS + WALLS + 32 * (count - 1)
        assert unpack("<i", cpu.mem_read(FRAME + 0x24, 4)) == (count - 1,)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    entries = ((200, 0, 50), (320, 0, 19), (480, 1, 0))
    for case in entries:
        check_entry(raw, *case)
    for case in CASES:
        check_wall(raw, *case)
    mutations = ((0x552ac, 3, CASES[1]), (0x5531c, 0x74, CASES[1]), (0x55346, 6, CASES[3]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check_wall(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + len(entries), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
