"""Exercise the entire Watcom read function with scripted DOS responses."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBP,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
)
from verify_c_leaf import FUNCTION_ADDRESSES
from verify_stream_items import StreamObject

RAW = StreamObject('read_descriptor_raw_', 0x649a9, 31, ((25, 'set_dos_errno_'),))
READ = StreamObject('read_', 0x615f7, 275, (
    (13, 'get_io_mode_'), (33, 'set_errno_'), (95, 'set_dos_errno_'), (200, 'lseek_'),
))
STACK, BUFFER, STOP = 0x3ff000, 0x320010, 0x2000
SAVED = (UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
POISON = (0xabcddcba, 0xaabb1122, 0xaabb2233, 0xaabb3344)
TEXT, DEVICE, BINARY = 1, 0x2001, 0x41


@dataclass(frozen=True)
class Case:
    mode: int
    size: int
    # Each reply specifies the destination offset, count requested and DOS
    # response. An integer response is an error with the carry flag set.
    replies: tuple
    result: int
    # Include the raw bytes left beyond the compacted text.
    contents: bytes = b''
    final_call: tuple = ()
    seek_result: int = 0


def cases():
    yield Case(0, 5, (), -1, final_call=('errno', 4))
    yield Case(2, 5, (), -1, final_call=('errno', 6))
    for mode in (TEXT, BINARY, DEVICE):
        for n in (0, 5):
            yield Case(mode, n, ((0, n, b''),), 0)
        yield Case(mode, 9, ((0, 9, 0x1234),), -1, final_call=('dos', 0x1234))
    for n in (5, 7, 0x10004):
        yield Case(BINARY, n, ((0, n, b'A\r\n\x1aB'),), 5, b'A\r\n\x1aB')
    yield Case(TEXT, 5, ((0, 5, b'a\r\nb'), (3, 2, b'cd')), 5, b'a\nbcd')
    yield Case(TEXT, 6, ((0, 6, b'\r\r'), (0, 6, b'x\r'), (1, 5, b'')), 1, b'x\r')
    yield Case(TEXT, 5, ((0, 5, b'ab'), (2, 3, 5)), -1, b'ab', ('dos', 5))
    yield Case(TEXT, 4, ((0, 4, b'\x80\x00\xff\n'),), 4, b'\x80\x00\xff\n')
    yield Case(DEVICE, 5, ((0, 5, b'a\rb'),), 2, b'abb')
    yield Case(DEVICE, 4, ((0, 4, b'\r\r'),), 0, b'\r\r')
    # DOS may read ahead past Ctrl-Z. Rewind exactly those bytes with
    # SEEK_CUR, even when zero. The seek result has no effect on the count.
    for seek in (0, -1):
        yield Case(TEXT, 5, ((0, 5, b'\x1aAB'),), 0, b'\x1aAB', ('seek', -2), seek)
        yield Case(TEXT, 5, ((0, 5, b'x\r'), (1, 4, b'y\x1a')), 2, b'xy\x1a', ('seek', 0), seek)
        yield Case(DEVICE, 6, ((0, 6, b'\rA\x1aBC'),), 1, b'AA\x1aBC', ('seek', -2), seek)


def exercise(code, case):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(READ.base, code)
    cpu.mem_write(STACK, pack('<I', STOP))
    initial = b'\xcc' * (case.size + 16)
    cpu.mem_write(BUFFER - 8, initial)
    for reg, value in ((UC_X86_REG_EAX, 7), (UC_X86_REG_EDX, BUFFER), (UC_X86_REG_EBX, case.size),
                       (UC_X86_REG_ESP, STACK), *zip(SAVED, POISON)):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0xad7)
    calls = []
    sites = {READ.base + site + 4: name for site, name in READ.calls}
    reads = []

    def called(machine, address, _size, _data):
        assert machine.reg_read(UC_X86_REG_ESP) == STACK - 44
        ret, = unpack('<I', machine.mem_read(STACK - 44, 4))
        name = sites[ret]
        assert address == FUNCTION_ADDRESSES[name]
        a = machine.reg_read(UC_X86_REG_EAX)
        if name == 'get_io_mode_':
            assert not reads
            calls.append(('mode', a))
            result = case.mode
        elif name == 'set_errno_':
            calls.append(('errno', a))
            result = 17
        elif name == 'set_dos_errno_':
            calls.append(('dos', a))
            result = -1
        else:
            assert name == 'lseek_' and a == 7 and machine.reg_read(UC_X86_REG_EBX) == 1
            offset = machine.reg_read(UC_X86_REG_EDX)
            calls.append(('seek', offset - (1 << 32) if offset >> 31 else offset))
            result = case.seek_result
        machine.reg_write(UC_X86_REG_EAX, result & 0xffffffff)
        machine.reg_write(UC_X86_REG_EFLAGS, 0x202)

    def interrupt(machine, number, _data):
        assert number == 0x21 and machine.reg_read(UC_X86_REG_EAX) >> 8 & 255 == 0x3f
        assert machine.reg_read(UC_X86_REG_EBX) == 7 and machine.reg_read(UC_X86_REG_ESP) == STACK - 40
        assert calls == [('mode', 7)] and len(reads) < len(case.replies)
        offset, count, reply = case.replies[len(reads)]
        assert machine.reg_read(UC_X86_REG_ECX) == count and machine.reg_read(UC_X86_REG_EDX) == BUFFER + offset
        reads.append((offset, count))
        if isinstance(reply, bytes):
            assert len(reply) <= count <= case.size - offset
            if reply:
                machine.mem_write(BUFFER + offset, reply)
            machine.reg_write(UC_X86_REG_EAX, len(reply))
            machine.reg_write(UC_X86_REG_EFLAGS, 0x202)
        else:
            machine.reg_write(UC_X86_REG_EAX, reply)
            machine.reg_write(UC_X86_REG_EFLAGS, 0x203)

    for name in sites.values():
        address = FUNCTION_ADDRESSES[name]
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, called, begin=address, end=address)
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.emu_start(READ.base, STOP, count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(map(cpu.reg_read, SAVED)) == POISON
    assert len(reads) == len(case.replies)
    assert calls == [('mode', 7)] + ([case.final_call] if case.final_call else []), (case, calls)
    assert cpu.reg_read(UC_X86_REG_EAX) == case.result & 0xffffffff, case
    assert cpu.mem_read(BUFFER - 8, len(initial)) == initial[:8] + case.contents + initial[8 + len(case.contents):], case


def exercise_raw(code, requested, transferred, error):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(RAW.base, code)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 7)
    cpu.reg_write(UC_X86_REG_EDX, BUFFER)
    cpu.reg_write(UC_X86_REG_EBX, requested)
    for reg, value in zip(SAVED, POISON):
        cpu.reg_write(reg, value)
    calls = []

    def interrupt(machine, number, _):
        assert number == 0x21 and machine.reg_read(UC_X86_REG_EAX) >> 8 & 0xff == 0x3f
        assert machine.reg_read(UC_X86_REG_EBX) == 7
        assert machine.reg_read(UC_X86_REG_EDX) == BUFFER
        assert machine.reg_read(UC_X86_REG_ECX) == requested
        calls.append('read')
        flags = machine.reg_read(UC_X86_REG_EFLAGS)
        machine.reg_write(UC_X86_REG_EFLAGS, (flags & ~1) | int(bool(error)))
        machine.reg_write(UC_X86_REG_EAX, 0x12340000 | error if error else transferred)

    def dos_errno(machine, *_):
        calls.append(machine.reg_read(UC_X86_REG_EAX))
        machine.reg_write(UC_X86_REG_EAX, 0xffffffff)

    target = FUNCTION_ADDRESSES['set_dos_errno_']
    cpu.mem_write(target, b'\xc3')
    cpu.hook_add(UC_HOOK_CODE, dos_errno, begin=target, end=target)
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.emu_start(RAW.base, STOP, count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(map(cpu.reg_read, SAVED)) == POISON
    assert calls == (['read', error] if error else ['read'])
    assert cpu.reg_read(UC_X86_REG_EAX) == (0xffffffff if error else transferred)


def check_raw(image, obj):
    compiled = RAW.bind(image, obj)
    RAW.check_frame(image, obj)
    tests = ((0, 0, 0), (32, 0, 0), (32, 5, 0), (0x10002, 0x10002, 0), (32, 0, 6))
    for code in (image[RAW.raw:RAW.raw + RAW.size], compiled):
        for test in tests:
            exercise_raw(code, *test)
    print(f'PASS: {len(tests)} original and restored raw read calls, wrong frame rejected')


def check(image, obj):
    compiled = READ.bind(image, obj)
    READ.check_frame(image, obj)
    original = image[READ.raw:READ.raw + READ.size]
    tests = list(cases())
    for case in tests:
        for code in (original, compiled):
            exercise(code, case)
    # Omitting the increment before lseek leaves the marker unread.
    first = next(case for case in tests if case.final_call == ('seek', -2))
    assert compiled[0xc6] == 0x42
    wrong = compiled[:0xc6] + b'\x90' + compiled[0xc7:]
    try:
        exercise(wrong, first)
    except AssertionError as error:
        assert error.args == ((first, [('mode', 7), ('seek', -3)]),), str(error)
    else:
        raise AssertionError('Wrong Ctrl-Z rewind escaped the oracle')
    print(f'PASS: {len(tests)} full original and C read calls, wrong frame and Ctrl-Z rewind rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('--raw-object', type=Path)
    args = parser.parse_args()
    executable = args.executable.read_bytes()
    check(executable, args.object.read_bytes())
    if args.raw_object:
        check_raw(executable, args.raw_object.read_bytes())
