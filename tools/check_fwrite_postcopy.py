"""Check the fwrite post-copy C phases; flush is modeled at its ABI boundary."""
import argparse
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from verify_stream_items import FWRITE
from verify_c_leaf import FUNCTION_ADDRESSES
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS, UC_X86_REG_DS, UC_X86_REG_ES,
    UC_X86_REG_SS, UC_X86_REG_GDTR,
)

BASE, START, END, SIZE = 0x60944, 0x60a39, 0x60a6c, 51
STREAM, BUFFER, SOURCE, STACK = 0x380000, 0x330010, 0x350010, 0x3ff000
FLUSH = FUNCTION_ADDRESSES['flush_stream_']


@dataclass(frozen=True)
class Case:
    buffered: int
    chunk: int
    capacity: int
    mode: int
    flush_return: int
    alignment: int


def exercise(code, case):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x1000, pack('<QQQQ', 0, 0x00cf9a000000ffff,
                             0x00cf92000000ffff, 0x00cf92100000ffff))
    cpu.reg_write(UC_X86_REG_GDTR, (0, 0x1000, 31, 0))
    cpu.reg_write(UC_X86_REG_DS, 0x10)
    cpu.reg_write(UC_X86_REG_SS, 0x10)
    cpu.reg_write(UC_X86_REG_ES, 0x18)
    cpu.mem_write(START, code)
    cpu.mem_write(FLUSH, b'\xc3')
    old_next = BUFFER + case.alignment
    flags = 0x89ab0002 | (case.mode << 8)
    initial = pack('<6I', old_next, case.buffered, BUFFER, flags, 7, case.capacity) + b'inline!!'
    cpu.mem_write(STREAM - 8, b'leftleft' + initial + b'edgeedge')
    payload = bytes((i * 31 + 17) & 255 for i in range(256))
    cpu.mem_write(BUFFER - 8, b'leftleft' + payload + b'edgeedge')
    cpu.mem_write(SOURCE - 8, b'leftleft' + payload + b'edgeedge')
    frame = pack('<6I', 3, SOURCE, 0x30, 17, case.chunk + 7, case.chunk)
    cpu.mem_write(STACK - 128, b'\x93' * 176)
    cpu.mem_write(STACK, frame)
    for reg, value in ((UC_X86_REG_EAX, 0xdeadcafe), (UC_X86_REG_EBX, 0xaabbccdd),
                       (UC_X86_REG_ECX, 0x13572468), (UC_X86_REG_EDX, 0x24681357),
                       (UC_X86_REG_ESI, 0x1234abcd), (UC_X86_REG_EDI, 0x5678dcba),
                       (UC_X86_REG_EBP, STREAM), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0x202)
    next_pointer = old_next + case.chunk
    buffered = (case.buffered + case.chunk) & 0xffffffff
    mode = case.mode | 0x10
    updated_flags = 0x89ab0002 | (mode << 8)
    expected = bytearray(pack('<6I', next_pointer, buffered, BUFFER, updated_flags, 7,
                              case.capacity) + b'inline!!')
    should_flush = buffered == case.capacity or bool(mode & 4)
    events = []

    def flush(machine, _address, _size, _data):
        assert machine.reg_read(UC_X86_REG_EAX) == STREAM
        assert machine.reg_read(UC_X86_REG_ESP) == STACK - 4
        assert machine.mem_read(STACK - 4, 4) == pack('<I', END)
        assert machine.mem_read(STREAM, len(expected)) == expected
        events.append(('flush', STREAM))
        # Model flush_stream's unconditional reset and optionally inject its error bit.
        expected[0:8] = pack('<II', BUFFER, 0)
        final_flags = updated_flags & ~0x1000
        if case.flush_return != 0:
            final_flags |= 0x20
        expected[12:16] = pack('<I', final_flags)
        machine.mem_write(STREAM, bytes(expected))
        machine.reg_write(UC_X86_REG_EAX, case.flush_return & 0xffffffff)

    cpu.hook_add(UC_HOOK_CODE, flush, begin=FLUSH, end=FLUSH)
    cpu.emu_start(START, END, count=100)
    assert events == ([('flush', STREAM)] if should_flush else [])
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    assert cpu.reg_read(UC_X86_REG_EAX) == ((case.flush_return & 0xffffffff) if should_flush else buffered)
    assert cpu.reg_read(UC_X86_REG_EBX) == (0xaabbccdd & ~0xff00) | (mode << 8)
    assert cpu.reg_read(UC_X86_REG_ECX) == 0x13572468
    assert cpu.reg_read(UC_X86_REG_EDX) == case.capacity
    assert cpu.reg_read(UC_X86_REG_ESI) == next_pointer
    assert cpu.reg_read(UC_X86_REG_EDI) == buffered
    assert cpu.reg_read(UC_X86_REG_EBP) == STREAM
    assert cpu.reg_read(UC_X86_REG_DS) == cpu.reg_read(UC_X86_REG_SS) == 0x10
    assert cpu.reg_read(UC_X86_REG_ES) == 0x18
    if not should_flush:
        assert cpu.reg_read(UC_X86_REG_EFLAGS) & 0x8c5 == 0x44
    assert cpu.mem_read(STREAM - 8, len(initial) + 16) == b'leftleft' + expected + b'edgeedge'
    assert cpu.mem_read(BUFFER - 8, 272) == b'leftleft' + payload + b'edgeedge'
    assert cpu.mem_read(SOURCE - 8, 272) == b'leftleft' + payload + b'edgeedge'
    assert cpu.mem_read(STACK, 24) == frame
    assert cpu.mem_read(STACK - 128, 124) == b'\x93' * 124
    assert cpu.mem_read(STACK + 24, 24) == b'\x93' * 24


def check(image, obj):
    body = FWRITE.bind(image, obj)
    original = image[FWRITE.raw + 0xf5:FWRITE.raw + 0x128]
    code = body[0xf5:0x128]
    counts = ((0,0,128), (0,1,128), (5,3,8), (5,3,9), (17,7,24),
              (17,7,128), (128,0,128), (0xfffffffe,4,2), (0x7ffffff0,16,0x80000000))
    cases = [Case(*counts, mode, result, alignment)
             for counts, mode, result, alignment in product(counts, (0,1,4,0x10,0x81,0xf5),
                                                            (0,-1), (0,3))]
    for case in cases:
        for body in (original, code):
            exercise(body, case)
    print(f'PASS: 51 exact fwrite postcopy bytes, {len(cases)} original/C cases')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
