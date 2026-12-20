"""Check room clipping, the camera scan call, and wall-bunch ordering."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from verify_c_leaf import parsed_leaf_object
from unicorn import UcError, UC_HOOK_CODE, UC_HOOK_INSN
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
)

FIRST, LAST, NEXT = 0x1d7560, 0x1d9560, 0x1d8560
AVAILABLE, SCANS, BUNCHES = 0x289134, 0x289130, 0x289132
UPDATE, SCAN, COMPARE, DRAW = 0x542c4, 0x44bd6, 0x45576, 0x45610

def write(cpu, off, value, width=4):
    cpu.mem_write(DS + off, (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little"))

def read(cpu, off, width=4):
    return int.from_bytes(cpu.mem_read(DS + off, width), "little")

def return_to_caller(cpu):
    sp = cpu.reg_read(UC_X86_REG_ESP)
    address, = unpack("<I", cpu.mem_read(sp, 4))
    cpu.reg_write(UC_X86_REG_ESP, sp + 4)
    cpu.reg_write(UC_X86_REG_EIP, address)

def clip_case(memory, planar, width, sectors):
    cpu = engine(memory)
    left, top = 7, 36
    upper = tuple(43 + j * 5 for j in range(width))
    lower = tuple(201 - j * 3 for j in range(width))
    for off, value, size in ((0x14004, planar, 4), (0x140b5, width, 4),
                             (0x286b9c, left, 4), (0x286b94, top, 4),
                             (0x289154, sectors, 2), (0x140b1, 0, 4)):
        write(cpu, off, value, size)
    for off, data in ((0x1f13a0, upper), (0x1f8020, lower)):
        cpu.mem_write(DS + off + left * 2, pack(f"<{width}h", *data))
    cpu.mem_write(DS + 0x1ecd20, b"\xff" * 32)
    writes = []
    cpu.hook_add(UC_HOOK_INSN, lambda _, port, size, value, user: writes.append((port, size, value)),
                 None, 1, 0, UC_X86_INS_OUT)
    cpu.emu_start(0x4498c, 0x44a54, count=220)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x44a54
    cleared = 4 * ((sectors + 31) // 32)
    assert cpu.mem_read(DS + 0x1ecd20, 32) == b"\x00" * cleared + b"\xff" * (32 - cleared)
    for off, expected in ((0x19e6e0, upper), (0x1a7ce0, lower)):
        actual = unpack(f"<{width}h", cpu.mem_read(DS + off, width * 2))
        assert actual == tuple(v - top for v in expected)
    assert writes == ([(0x3c4, 1, 2)] if planar else [])

def bunch_case(memory, count, width, automap, comparisons, winner):
    cpu = engine(memory)
    start = cpu.reg_read(UC_X86_REG_ESP)
    observed, draws = [], []
    for off, value in ((0x286ad0, 20937), (0x286ad4, -1772), (0x140b5, width)):
        write(cpu, off, value)
    write(cpu, 0x2891d8, automap, 1)
    for idx in range(count):
        write(cpu, FIRST + 2 * idx, 2 * idx, 2)
        write(cpu, LAST + 2 * idx, 2 * idx + 1, 2)
        write(cpu, NEXT + 4 * idx, 2 * idx + 1, 2)
        write(cpu, NEXT + 4 * idx + 2, -1, 2)
        write(cpu, 0x1c2160 + 4 * idx, 11 + 16 * idx, 2)
        write(cpu, 0x1c2160 + 4 * idx + 2, 21 + 16 * idx, 2)
    cpu.mem_write(DS + 0x1ec920, b"\0" * 8)
    cpu.mem_write(DS + 0x1dda60, b"\xff" * 8)
    cpu.mem_write(DS + 0x14029, bytes([1 << i for i in range(8)]))
    calls = []

    def game_call(emu, address, _size, _user):
        calls.append(address)
        eax = emu.reg_read(UC_X86_REG_EAX)
        edx = emu.reg_read(UC_X86_REG_EDX)
        if address == UPDATE:
            assert (eax, edx, emu.reg_read(UC_X86_REG_EBX)) == (20937, -1772 & 0xffffffff, DS + 0x28914a)
            assert read(emu, AVAILABLE, 2) == width
            assert read(emu, SCANS, 2) == read(emu, BUNCHES, 2) == 0
            assert read(emu, 0x287e84) == 0
            write(emu, 0x28914a, 14, 2)
        elif address == SCAN:
            assert eax == 14
            write(emu, BUNCHES, count, 2)
        elif address == COMPARE:
            idx = len(observed)
            assert idx < len(comparisons)
            a, b, result = comparisons[idx]
            assert (eax, edx) == (a, b)
            observed.append((a, b))
            emu.reg_write(UC_X86_REG_EAX, result & 0xffffffff)
        else:
            draws.append(eax)
            assert eax == winner
        return_to_caller(emu)

    for address in (UPDATE, SCAN, COMPARE, DRAW):
        cpu.hook_add(UC_HOOK_CODE, game_call, begin=address, end=address)

    def stop_after_draw(emu, _address, _size, _user):
        if draws:
            emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop_after_draw, begin=0x44aae, end=0x44aae)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=0x4918a, end=0x4918a)
    cpu.emu_start(0x44a54, 0x50000, count=400)
    assert cpu.reg_read(UC_X86_REG_ESP) == start
    assert calls[:2] == [UPDATE, SCAN]
    assert len(observed) == len(comparisons)
    if winner is None:
        assert cpu.reg_read(UC_X86_REG_EIP) == 0x4918a and not draws
        return
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x44aae and draws == [winner]
    assert read(cpu, BUNCHES, 2) == count - 1
    assert read(cpu, FIRST + winner * 2, 2) == 2 * (count - 1)
    assert read(cpu, LAST + winner * 2, 2) == 2 * count - 1
    expected_walls = (1 << (11 + 16 * winner)) | (1 << (21 + 16 * winner)) if automap else 0
    assert read(cpu, 0x1ec920, 8) == expected_walls

def check_object(obj):
    """Check unbound CODE, the message operand and the two external exits."""
    segments, publics, names, _, records = parsed_leaf_object(obj)
    assert publics == ((1, 0, 'drawrooms_'),)
    assert sha256(segments[1]['data']).hexdigest() == (
        'e6c3c9864f7212983b8c019eaed1eefe13130b09a6b26f076c43a81f54d8477b'
    )
    refs = []
    for f in records:
        assert f.segment == 1 and f.width == 4 and f.location == 9 and f.frame == (1, 2)
        assert f.target[0] == 2 and f.displacement == 0
        refs.append((f.offset, names[f.target[1]], f.relative))
    assert len(refs) == 121 and sum(row[2] for row in refs) == 9
    assert (0x2ab, '_engine_signature_failure', False) in refs
    assert (0x324, 'drawrooms_return_', True) in refs
    assert (0x332, 'drawrooms_return_', True) in refs
    text = ''.join(f'{site}:{name}:{int(relative)}\n' for site, name, relative in sorted(refs))
    assert sha256(text.encode('ascii')).hexdigest() == (
        'eca5b6c4d37022e3c1a912a63b69f235c783887254e04ae0f17917eae5ca76a7'
    )


def whole_case(memory, count, covered):
    """Enter at the real prologue, run the loop and return through the shared tail."""
    cpu = engine(memory)
    start = cpu.reg_read(UC_X86_REG_ESP)
    stop = 0x50000
    saved = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
    previous = (0x23578, 0x39abcd, 0x134567)
    for reg, val in zip(saved, previous, strict=True):
        cpu.reg_write(reg, val)
    for reg, val in ((UC_X86_REG_EAX, 217), (UC_X86_REG_EDX, 331),
                     (UC_X86_REG_EBX, 719), (UC_X86_REG_ECX, 518)):
        cpu.reg_write(reg, val)
    cpu.mem_write(start, pack('<Iii', stop, 112, 19))
    for off in (0x14004, 0x14014, 0x140b1, 0x286b9c, 0x286b94):
        write(cpu, off, 0)
    write(cpu, 0x140b5, 4)
    write(cpu, 0x289154, 22, 2)
    write(cpu, 0x2891d8, 0, 1)
    calls = []

    def service(emu, addr, _size, _user):
        calls.append(addr)
        if addr == UPDATE:
            assert read(emu, 0x28914a, 2) == 19
            assert read(emu, 0x286ad8) == 719 and read(emu, AVAILABLE, 2) == 4
            write(emu, 0x28914a, 21, 2)
        elif addr == SCAN:
            assert emu.reg_read(UC_X86_REG_EAX) == 21
            write(emu, BUNCHES, count, 2)
            if covered:
                write(emu, AVAILABLE, 0, 2)
        else:
            assert addr == DRAW and emu.reg_read(UC_X86_REG_EAX) == 0
        return_to_caller(emu)

    for addr in (UPDATE, SCAN, DRAW):
        cpu.hook_add(UC_HOOK_CODE, service, begin=addr, end=addr)
    cpu.emu_start(0x44796, stop, count=1000)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == start + 12
    assert tuple(cpu.reg_read(r) for r in saved) == previous
    assert calls == [UPDATE, SCAN] + ([DRAW] if count and not covered else [])
    assert read(cpu, BUNCHES, 2) == (count if covered else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--object", type=Path)
    args = parser.parse_args()
    if args.object is not None:
        check_object(args.object.read_bytes())
    raw = image(args.exe.read_bytes())
    complete = ((0, False), (1, True), (1, False))
    for case in complete:
        whole_case(raw, *case)
    clips = ((0, 5, 65), (1, 3, 33))
    bunches = ((2, 24, 0, ((1, 0, 1),), 0),
               (3, 30, 1, ((1, 0, -1), (2, 0, 0), (1, 2, 0)), 1),
               (0, 24, 0, (), None), (2, 0, 0, (), None))
    for case in clips:
        clip_case(raw, *case)
    for case in bunches:
        bunch_case(raw, *case)
    mutations = ((0x449b3, 4, clip_case, clips[0]),
                 (0x44b25, 0x74, bunch_case, bunches[1]),
                 (0x44b62, 0x75, bunch_case, bunches[1]))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(complete) + len(clips) + len(bunches), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
