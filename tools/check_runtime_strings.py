"""Exercise the linked Watcom character, string and fill routines in Unicorn."""
import argparse
from pathlib import Path
from struct import pack

from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EFLAGS,
    UC_X86_REG_EIP, UC_X86_REG_ES, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from check_string_search import HAYSTACK, NEEDLE, PRESERVED, STACK, STOP, machine
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES


def check_table(memory):
    # Index zero is EOF. Independently classify the 256 possible input bytes.
    start = DS + DATA_OFFSETS['__IsTable']
    expected = bytearray(257)
    for c in range(128):
        bits = 1 if c < 32 or c == 127 else 8
        if c in b' \t\r\n\v\f':
            bits |= 2
        elif 48 <= c <= 57:
            bits |= 32
        elif 65 <= c <= 90:
            bits |= 64
        elif 97 <= c <= 122:
            bits |= 128
        elif 32 < c < 127:
            bits |= 4
        if c in b'0123456789ABCDEFabcdef':
            bits |= 16
        expected[c + 1] = bits
    assert memory[start:start + len(expected)] == expected


def difference(left, right, count=None):
    for a, b in zip((left + b'\0')[:count], (right + b'\0')[:count]):
        if a != b or not a:
            return (a - b) & 0xffffffff
    return 0


def verify(memory):
    check_table(memory)
    cpu = machine(memory)
    calls = 0

    def call(name, first, second=0, third=None):
        nonlocal calls
        cpu.mem_write(STACK, pack('<I', STOP))
        cpu.reg_write(UC_X86_REG_ESP, STACK)
        cpu.reg_write(UC_X86_REG_EAX, first)
        cpu.reg_write(UC_X86_REG_EDX, second)
        kept = [r for r in PRESERVED if third is None or r != UC_X86_REG_EBX]
        for reg in kept:
            cpu.reg_write(reg, 0x12340000 + reg)
        if third is not None:
            cpu.reg_write(UC_X86_REG_EBX, third)
        cpu.emu_start(FUNCTION_ADDRESSES[name + '_'], STOP, count=4096)
        assert cpu.reg_read(UC_X86_REG_EIP) == STOP, name
        assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4, name
        assert cpu.reg_read(UC_X86_REG_ES) == 0x18, name
        assert not cpu.reg_read(UC_X86_REG_EFLAGS) & 0x400, name
        assert all(cpu.reg_read(r) == 0x12340000 + r for r in kept), name
        calls += 1
        return cpu.reg_read(UC_X86_REG_EAX)

    for raw, result in ((b'', 0), (b' \t\r\n\v\f-21x', -21), (b'+039', 39), (b'--2', 0),
                        (b' - 9', 0), (b'12\x003', 12), (b'\xff5', 0), (b'\x805', 0),
                        (b'2147483648', 0x80000000), (b'4294967298', 2)):
        cpu.mem_write(HAYSTACK, raw + b'\0')
        assert call('atoi', HAYSTACK) == result & 0xffffffff, raw

    for left, right in ((b'', b''), (b'', b'A'), (b'z', b''), (b'AbCd', b'aBCd'),
                        (b'abZ', b'ab['), (b'@', b'\x60'), (b'\xff', b'\x80'), (b'x\0Z', b'x\0Y')):
        cpu.mem_write(HAYSTACK, left + b'\0')
        cpu.mem_write(NEEDLE, right + b'\0')
        a, b = left.lower(), right.lower()
        assert call('stricmp', HAYSTACK, NEEDLE) == difference(a, b)
        for n in (0, 1, 2, 3, 8):
            assert call('strnicmp', HAYSTACK, NEEDLE, n) == difference(a, b, n)
            assert call('strncmp', HAYSTACK, NEEDLE, n) == difference(left, right, n)

    guard = b'\xa5'
    for value in (b'', b'b', b'ab', b'abc', b'baZz', b'abc\0skip', b'\xffab\x80'):
        text = value.partition(b'\0')[0]
        cpu.mem_write(NEEDLE, value + b'\0')
        assert call('strlen', NEEDLE) == len(text)
        for ch in (0, 97, 98, 255, 128):
            pos = (text + b'\0').find(bytes([ch]))
            assert call('strchr', NEEDLE, ch) == (0 if pos < 0 else NEEDLE + pos)
        for n in (0, 1, len(text), len(text) + 1, len(text) + 4):
            cpu.mem_write(HAYSTACK - 1, guard * (n + 2))
            assert call('strncpy', HAYSTACK, NEEDLE, n) == HAYSTACK
            assert cpu.mem_read(HAYSTACK - 1, n + 2) == guard + text[:n].ljust(n, b'\0') + guard
        for name, prefix in (('strcpy', b''), ('strcat', b'xy')):
            expected = guard + prefix + text + b'\0' + guard
            cpu.mem_write(HAYSTACK - 1, guard + prefix + b'\0' + guard * (len(text) + 1))
            assert call(name, HAYSTACK, NEEDLE) == HAYSTACK
            assert cpu.mem_read(HAYSTACK - 1, len(expected)) == expected
        assert cpu.mem_read(NEEDLE, len(value) + 1) == value + b'\0'
        assert call('strupr', NEEDLE) == NEEDLE
        assert cpu.mem_read(NEEDLE, len(value) + 1) == text.upper() + value[len(text):] + b'\0'

    for offset in range(4):
        base = HAYSTACK + offset
        for n in (0, 1, 2, 3, 4, 7, 8, 15, 16, 17, 31, 32, 33, 64, 97, 256):
            cpu.mem_write(base - 1, guard * (n + 2))
            assert call('memset', base, 0x123456fe, n) == base
            assert cpu.mem_read(base - 1, n + 2) == guard + b'\xfe' * n + guard
    return calls


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    args = parser.parse_args()
    calls = verify(image(args.executable.read_bytes()))
    print(f'PASS: 257 classification entries and {calls} runtime string and memory calls')
