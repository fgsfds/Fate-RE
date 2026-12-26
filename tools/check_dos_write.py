"""Run full DOS descriptor writes against scripted DOS and stack services."""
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

WRITE = StreamObject('write_', 0x62a97, 465, (
    (0x0d, 'get_io_mode_'), (0x20, 'set_errno_'), (0x67, 'set_dos_errno_'),
    (0x9f, 'set_errno_'), (0xac, 'stackavail_'), (0xba, 'report_stack_overflow_'),
    (0x130, 'set_errno_'), (0x1bc, 'set_errno_'),
))
STACK, SOURCE, STOP = 0x3ff000, 0x320010, 0x2000
FRAME = STACK - 52
SAVED = (UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
POISON = (0xabcddcba, 0xaabb1122, 0xaabb2233, 0xaabb3344)
TEXT, BINARY, APPEND = 2, 0x42, 0x80


@dataclass(frozen=True)
class Case:
    mode: int
    source: bytes
    # Use None when the overflow handler terminates instead of returning.
    result: int | None
    writes: tuple = ()
    available: int = 560
    # The last DOS write can return a short count or a negated DOS error.
    last: int | None = None
    seek: int = 0x1234567
    error: tuple = ()


def cases():
    data = b'A\r\n\x1a\x00\xfe'
    yield Case(0, data, -1, error=('errno', 4))
    yield Case(1, data, -1, error=('errno', 6))
    yield Case(APPEND | 1, data, -1, error=('errno', 6))
    for mode in (TEXT, BINARY):
        yield Case(mode | APPEND, data, -1, seek=-0x1234, error=('dos', 0x1234))
        yield Case(mode | APPEND, data, len(data), (data if mode == BINARY else b'A\r\r\n\x1a\x00\xfe',))
    # A zero-length binary write still reaches DOS. Text mode reserves the
    # stack buffer without issuing an empty write.
    yield Case(BINARY, b'', 0, (b'',))
    yield Case(TEXT, b'', 0)
    yield Case(TEXT, data, None, available=175)
    for n in (0, 2):
        yield Case(BINARY, data, n, (data,), last=n, error=('errno', 12))
        yield Case(TEXT, b'a\nb', n, (b'a\r\nb',), last=n, error=('errno', 12))
    yield Case(BINARY, data, -1, (data,), last=-0x222, error=('dos', 0x222))
    yield Case(TEXT, b'abc', -1, (b'abc',), last=-5, error=('dos', 5))
    for avail, size in ((176, 128), (559, 128), (560, 512), (0xffffffff, 512)):
        block = b'z' * size
        prefix = block[:-1]
        pair = b'\r\n' * (size // 2)
        lines = b'\n' * (size // 2)
        yield Case(TEXT, block, size, (block,), avail)
        yield Case(TEXT, block * 2 + b'X', size * 2 + 1, (block, block, b'X'), avail)
        # Depending on alignment the final byte of a full buffer can be
        # the inserted CR or the LF from the source.
        yield Case(TEXT, prefix + b'\n', size, (prefix + b'\r', b'\n'), avail)
        yield Case(TEXT, lines, len(lines), (pair,), avail)
        yield Case(TEXT, prefix + b'\n', size - 1, (prefix + b'\r', b'\n'), avail, 0,
                   error=('errno', 12))
        for chunk, raw in ((prefix + b'\n', prefix + b'\r'), (lines, pair)):
            yield Case(TEXT, chunk, -1, (raw,), avail, -0x101, error=('dos', 0x101))
            yield Case(TEXT, chunk, size - 2, (raw,), avail, size - 2, error=('errno', 12))
        # A partial result adds the physical count of the failed chunk
        # to the source bytes consumed by the last successful flush.
        yield Case(TEXT, lines + b'abc', len(lines) + 2, (pair, b'abc'), avail, 2,
                   error=('errno', 12))
        yield Case(TEXT, lines + b'abc', -1, (pair, b'abc'), avail, -5, error=('dos', 5))


def exercise(code, case):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(WRITE.base, code)
    cpu.mem_write(STACK, pack('<I', STOP))
    original = b'leftleft' + case.source + b'edgeedge'
    cpu.mem_write(SOURCE - 8, original)
    for reg, value in ((UC_X86_REG_EAX, 7), (UC_X86_REG_EDX, SOURCE), (UC_X86_REG_EBX, len(case.source)),
                       (UC_X86_REG_ESP, STACK), *zip(SAVED, POISON)):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0xad7)
    binary = bool(case.mode & 0x40)
    base = FRAME - (512 if case.available >= 560 else 128)
    cpu.mem_write(base - 12, b'under_stack!')
    sites = {WRITE.base + site + 4: name for site, name in WRITE.calls}
    expected = [('mode', 7)]
    if case.mode & TEXT:
        if case.mode & APPEND:
            expected.append(('seek', 2))
        if not binary and case.seek >= 0:
            expected.append(('stack',))
            if case.available < 176:
                expected.append(('overflow',))
    expected.extend(('write', len(payload)) for payload in case.writes)
    if case.error:
        expected.append(case.error)
    calls = []
    writes = []

    def called(machine, address, _size, _data):
        pos = machine.reg_read(UC_X86_REG_ESP)
        ret, = unpack('<I', machine.mem_read(pos, 4))
        name = sites[ret]
        assert address == FUNCTION_ADDRESSES[name]
        assert pos == (base if writes and not binary else FRAME) - 4
        a = machine.reg_read(UC_X86_REG_EAX)
        if name == 'get_io_mode_':
            calls.append(('mode', a))
            result = case.mode
        elif name == 'set_errno_':
            calls.append(('errno', a))
            result = 17
        elif name == 'set_dos_errno_':
            calls.append(('dos', a))
            result = -1
        elif name == 'stackavail_':
            calls.append(('stack',))
            result = case.available
        else:
            assert name == 'report_stack_overflow_'
            calls.append(('overflow',))
            machine.emu_stop()
            return
        machine.reg_write(UC_X86_REG_EAX, result & 0xffffffff)
        machine.reg_write(UC_X86_REG_EFLAGS, 0x202)

    def interrupt(machine, number, _data):
        a, b, c, d = (machine.reg_read(r) for r in (
            UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX))
        assert number == 0x21 and b == 7
        if (a >> 8) & 255 == 0x42:
            assert c == d == 0 and machine.reg_read(UC_X86_REG_ESP) == FRAME
            calls.append(('seek', a & 255))
            result = case.seek
            machine.reg_write(UC_X86_REG_EDX, abs(result) >> 16)
            machine.reg_write(UC_X86_REG_EAX, abs(result) & 0xffff)
        else:
            assert (a >> 8) & 255 == 0x40 and len(writes) < len(case.writes), (case, calls)
            assert machine.reg_read(UC_X86_REG_ESP) == (FRAME if binary else base)
            assert d == (SOURCE if binary else base)
            assert c == len(case.writes[len(writes)])
            writes.append(bytes(machine.mem_read(d, c)) if c else b'')
            calls.append(('write', c))
            result = case.last if len(writes) == len(case.writes) and case.last is not None else c
            machine.reg_write(UC_X86_REG_EAX, abs(result))
            for reg in (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX):
                machine.reg_write(reg, 0xbad0dead)
        machine.reg_write(UC_X86_REG_EFLAGS, 0x203 if result < 0 else 0x202)

    for name in set(sites.values()):
        address = FUNCTION_ADDRESSES[name]
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, called, begin=address, end=address)
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.emu_start(WRITE.base, STOP, count=100000)
    assert calls == expected, (case, calls)
    assert tuple(writes) == case.writes, (case, writes)
    assert cpu.mem_read(SOURCE - 8, len(original)) == original
    assert cpu.mem_read(base - 12, 8) == b'under_st'
    if case.result is None:
        assert cpu.reg_read(UC_X86_REG_EIP) == FUNCTION_ADDRESSES['report_stack_overflow_']
    else:
        assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
        assert tuple(map(cpu.reg_read, SAVED)) == POISON
        assert cpu.reg_read(UC_X86_REG_EAX) == case.result & 0xffffffff, case


def check(image, obj):
    compiled = WRITE.bind(image, obj)
    WRITE.check_frame(image, obj)
    original = image[WRITE.raw:WRITE.raw + WRITE.size]
    tests = list(cases())
    for case in tests:
        for code in (original, compiled):
            exercise(code, case)
    # A corrupted CR must be observable in the output payload even when
    # the buffer size, count and register contract still hold.
    assert compiled[0x104] == 13
    wrong = compiled[:0x104] + b'\n' + compiled[0x105:]
    line = next(case for case in tests if case.source == b'a\nb')
    try:
        exercise(wrong, line)
    except AssertionError as error:
        assert error.args == ((line, [b'a\n\nb']),), str(error)
    else:
        raise AssertionError('Changed CRLF conversion escaped the oracle')
    print(f'PASS: {len(tests)} original and C writes, wrong frame and CRLF conversion rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
