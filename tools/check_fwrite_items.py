"""Run an entire fwrite call through the actual compiler object with modeled I/O."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBP,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
    UC_X86_REG_GDTR, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS,
)
from verify_c_leaf import FUNCTION_ADDRESSES
from verify_stream_items import FWRITE

STACK, STREAM, SOURCE, BUFFER, STOP = 0x3ff000, 0x380000, 0x320010, 0x330010, 0x2000
PAYLOAD = bytes((i * 13 + 0x80) & 255 for i in range(2048))
SAVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
POISON = (0xaabb1122, 0xaabb2233, 0xaabb3344)
WRITE, EOF, ERROR, BINARY = 2, 0x10, 0x20, 0x40
LINE, DIRTY = 0x400, 0x1000


@dataclass(frozen=True)
class Case:
    size: int
    count: int
    # Expected calls and their arguments in order. A direct write includes
    # its source offset, a flush includes the actual pending bytes.
    events: tuple
    result: int
    flags: int = WRITE | BINARY
    buffered: bytes = b''
    pending: bytes = b''
    capacity: int = 8
    allocate: bool = False
    fault: str = ''
    status: int = 0


def cases():
    # Zero products, including unsigned wrap, never allocate.
    for args in ((0, 7), (7, 0), (0x10000, 0x10000)):
        yield Case(*args, (), 0, allocate=True)
    yield Case(2, 3, (('errno', 4),), 0, flags=BINARY, status=ERROR)
    yield Case(2, 3, (('allocate',),), 3, allocate=True, pending=PAYLOAD[:6])
    yield Case(2, 3, (('flush', PAYLOAD[:6]),), 3, flags=WRITE | BINARY | LINE)
    yield Case(2, 3, (('flush', b'abc' + PAYLOAD[:5]),), 3,
               buffered=b'abc', pending=PAYLOAD[5:6])
    yield Case(1, 7, (('flush', b'abc' + PAYLOAD[:5]),), 0, buffered=b'abc',
               pending=b'abc' + PAYLOAD[:5], fault='flush', status=ERROR)
    yield Case(3, 4, (('flush', b'12345678'), ('write', 0, 12)), 4, buffered=b'12345678')
    yield Case(4, 130, (('flush', b'abcde' + PAYLOAD[:3]), ('write', 3, 512)), 130,
               buffered=b'abcde', pending=PAYLOAD[515:520])
    for n in (8, 511, 512, 1024):
        yield Case(1, n, (('write', 0, n),), n, flags=WRITE | BINARY | EOF | ERROR)
    yield Case(3, 171, (('write', 0, 512),), 171, pending=PAYLOAD[512:513])
    yield Case(2, 260, (('allocate',), ('write', 0, 512), ('write', 512, 8)), 260,
               allocate=True)
    # Full, short, zero and failed writes take distinct paths. No retry of
    # a positive short write and no errno override on the -1 return.
    for outcome in ('short', 'zero', 'failed'):
        errno = () if outcome == 'failed' else (('errno', 12),)
        yield Case(3, 171, (('write', 0, 512),) + errno, 0, status=ERROR, fault=outcome)
        yield Case(3, 5, (('flush', b'abc' + PAYLOAD[:5]), ('write', 5, 10)) + errno, 0,
                   buffered=b'abc', status=ERROR, fault=outcome)
    for mode in (0, LINE):
        end = (('flush', b''),) if mode else ()
        for fault, limit, status, result in (('', 6, 0, 3), ('put', 3, ERROR, 0), ('eof', 3, EOF, 1)):
            chars = tuple(('put', c) for c in PAYLOAD[:limit])
            yield Case(2, 3, chars + end, result, flags=WRITE | mode, fault=fault, status=status)
        yield Case(2, 3, tuple(('put', c) for c in PAYLOAD[:6]) + end, 3,
                   flags=WRITE | mode | EOF | ERROR)


def exercise(body, case):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    # Start with ES distinct from DS and require the intrinsic to restore it.
    cpu.mem_write(0x1000, pack('<QQQQ', 0, 0x00cf9a000000ffff, 0x00cf92000000ffff, 0x00cf92100000ffff))
    cpu.reg_write(UC_X86_REG_GDTR, (0, 0x1000, 31, 0))
    for reg, value in ((UC_X86_REG_DS, 0x10), (UC_X86_REG_SS, 0x10), (UC_X86_REG_ES, 0x18)):
        cpu.reg_write(reg, value)
    cpu.mem_write(FWRITE.base, body)
    cpu.mem_write(STACK - 128, b'\x93' * 168)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.mem_write(SOURCE, PAYLOAD)
    cpu.mem_write(BUFFER - 8, b'leftleft' + case.buffered.ljust(case.capacity, b'!') + b'edgeedge')
    base = 0 if case.allocate else BUFFER
    flags = 0xabcd0000 | case.flags | (DIRTY if case.buffered else 0)
    initial = pack('<6I', base + len(case.buffered), len(case.buffered), base, flags, 7, case.capacity)
    cpu.mem_write(STREAM - 8, b'leftleft' + initial + b'edgeedge')
    for reg, value in ((UC_X86_REG_EAX, SOURCE), (UC_X86_REG_EDX, case.size),
                       (UC_X86_REG_EBX, case.count), (UC_X86_REG_ECX, STREAM),
                       (UC_X86_REG_ESP, STACK), *zip(SAVED, POISON)):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0xad7)
    events = []
    sites = {FWRITE.base + site + 4: name for site, name in FWRITE.calls}

    def called(machine, address, _size, _data):
        assert machine.reg_read(UC_X86_REG_ESP) == STACK - 40
        ret, = unpack('<I', machine.mem_read(STACK - 40, 4))
        name = sites[ret]
        assert address == FUNCTION_ADDRESSES[name]
        a, b, d = (machine.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX))
        cursor, count, start, mode = unpack('<4I', machine.mem_read(STREAM, 16))
        result = 0
        if name == 'allocate_stream_buffer_':
            assert a == STREAM and not start
            machine.mem_write(STREAM, pack('<3I', BUFFER, 0, BUFFER))
            events.append(('allocate',))
            result = BUFFER
        elif name == 'set_errno_':
            events.append(('errno', a))
        elif name == 'write_':
            assert a == 7 and SOURCE <= d <= d + b <= SOURCE + len(PAYLOAD)
            events.append(('write', d - SOURCE, b))
            result = {'short': b - 1, 'zero': 0, 'failed': -1}.get(case.fault, b)
            machine.reg_write(UC_X86_REG_EBX, 0xbad0babe)
            machine.reg_write(UC_X86_REG_EDX, 0xbad0dead)
        elif name == 'fputc_':
            assert d == STREAM and (mode & 0x500) == (0x100 if case.flags & LINE else 0)
            events.append(('put', a))
            result = a
            if len(events) == 3 and case.fault in ('put', 'eof'):
                mode |= ERROR if case.fault == 'put' else EOF
                result = -1
            machine.reg_write(UC_X86_REG_EDX, 0xbad0dead)
        else:
            assert name == 'flush_stream_' and a == STREAM
            assert 0 <= count <= case.capacity and cursor == BUFFER + count
            assert (mode & LINE) == (case.flags & LINE)
            events.append(('flush', bytes(machine.mem_read(BUFFER, count))))
            if case.fault == 'flush':
                mode |= ERROR
                result = -1
            else:
                machine.mem_write(STREAM, pack('<2I', BUFFER, 0))
                mode &= ~DIRTY
        machine.mem_write(STREAM + 12, pack('<I', mode))
        machine.reg_write(UC_X86_REG_EAX, result & 0xffffffff)
        machine.reg_write(UC_X86_REG_EFLAGS, 0x202)

    for name in set(sites.values()):
        address = FUNCTION_ADDRESSES[name]
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, called, begin=address, end=address)
    cpu.emu_start(FWRITE.base, STOP, count=10000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(map(cpu.reg_read, SAVED)) == POISON and cpu.reg_read(UC_X86_REG_ES) == 0x18
    assert tuple(events) == case.events, (case, events)
    assert cpu.reg_read(UC_X86_REG_EAX) == case.result, case
    base = BUFFER if ('allocate',) in events else base
    flags = (flags & ~DIRTY) | case.status | (DIRTY if case.pending else 0)
    state = pack('<6I', base + len(case.pending), len(case.pending), base, flags, 7, case.capacity)
    assert cpu.mem_read(STREAM - 8, 40) == b'leftleft' + state + b'edgeedge', case
    assert cpu.mem_read(BUFFER - 8, 8) == b'leftleft'
    assert cpu.mem_read(BUFFER + case.capacity, 8) == b'edgeedge'
    assert cpu.mem_read(BUFFER, len(case.pending)) == case.pending
    assert cpu.mem_read(SOURCE, len(PAYLOAD)) == PAYLOAD


def check(image, obj):
    compiled = FWRITE.bind(image, obj)
    original = image[FWRITE.raw:FWRITE.raw + FWRITE.size]
    tests = list(cases())
    for case in tests:
        for code in (original, compiled):
            exercise(code, case)
    # A positive short write must go through set_errno(12).
    short = next(case for case in tests if case.fault == 'short')
    assert compiled[0xac:0xae] == bytes.fromhex('0f84')
    wrong = compiled[:0xad] + bytes([0x85]) + compiled[0xae:]
    try:
        exercise(wrong, short)
    except AssertionError as error:
        assert error.args == ((short, [('write', 0, 512)]),), str(error)
    else:
        raise AssertionError('Short-write branch reversal escaped the oracle')
    print(f'PASS: {len(tests)} full original and C fwrite calls, reversed short-write branch rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
