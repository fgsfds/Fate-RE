"""Exercise complete Watcom tokenizer and bitmap objects with the linked runtime."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

from unicorn import x86_const as r

from check_start_hook import image
from check_string_search import HAYSTACK, NEEDLE, STACK, STOP, PRESERVED, machine
from compare_exe import TARGET_SHA256
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES


# Whole OMF members in the pinned 10.5 CLIB3R.LIB, including local storage.
MEMBERS = {
    'rttok': '704d0a679fba7f3ed3e0c8b38cfafd93ce2023915b702977e87012a68c654ade',
    'delimmap': '3fad691169ae50a49e7150bec96cd161be3dd47f939aa78b6b3b2587745c125d',
}


def call(cpu, public, left, right):
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, left)
    cpu.reg_write(r.UC_X86_REG_EDX, right)
    for reg in PRESERVED:
        cpu.reg_write(reg, 0x12340000 + reg)
    cpu.emu_start(FUNCTION_ADDRESSES[public], STOP, count=100000)
    if (cpu.reg_read(r.UC_X86_REG_EIP) != STOP or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4
            or cpu.reg_read(r.UC_X86_REG_ES) != 0x18
            or not all(cpu.reg_read(reg) == 0x12340000 + reg for reg in PRESERVED)):
        raise ValueError('String ABI differs for ' + public)
    return cpu.reg_read(r.UC_X86_REG_EAX)


def check_map(cpu):
    for ch in range(256):
        cpu.mem_write(HAYSTACK - 1, b'\xa5' * 34)
        cpu.mem_write(NEEDLE, bytes((ch, ch, 0, 1, 0)))
        call(cpu, '__setbits_', HAYSTACK, NEEDLE)
        bits = bytearray(32)
        if ch:
            bits[ch >> 3] = 1 << (ch & 7)
        if cpu.mem_read(HAYSTACK - 1, 34) != b'\xa5' + bits + b'\xa5':
            raise ValueError(f'Invalid delimiter bit for {ch}')


def check_tokens(cpu, text, steps):
    cursor = 0x80000 + DATA_OFFSETS['_nexttok']
    cpu.mem_write(cursor, bytes(4))
    cpu.mem_write(HAYSTACK - 1, b'\xa5' + text + b'\0\xa5')
    expected = bytearray(text + b'\0')
    for index, (separators, first, resume) in enumerate(steps):
        cpu.mem_write(NEEDLE, separators + b'\0')
        found = call(cpu, 'strtok_', HAYSTACK if not index else 0, NEEDLE)
        if first is not None and resume is not None:
            expected[resume - 1] = 0
        want = 0 if first is None else HAYSTACK + first
        nexttok = 0 if resume is None else HAYSTACK + resume
        if (found != want or unpack('<I', cpu.mem_read(cursor, 4))[0] != nexttok
                or cpu.mem_read(HAYSTACK - 1, len(expected) + 2) != b'\xa5' + expected + b'\xa5'
                or cpu.mem_read(NEEDLE, len(separators) + 1) != separators + b'\0'):
            raise ValueError(f'Token, cursor or buffer differs at step {index} for {text!r}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    for unit, expected in MEMBERS.items():
        if sha256((args.build / (unit + '.obj')).read_bytes()).hexdigest() != expected:
            raise ValueError('Complete Watcom object differs for ' + unit)
    cpu = machine(image(exe))
    check_map(cpu)
    check_tokens(cpu, b'', [(b'', None, None), (b' ', None, None)])
    check_tokens(cpu, b'..', [(b'.', None, None)])
    check_tokens(cpu, b'a:b,c', [(b':', 0, 2), (b',', 2, 4), (b'', 4, None), (b'', None, None)])
    check_tokens(cpu, b'\xff\xfe,,A\x80B', [(b'\xff,', 1, 3), (b',\x80', 4, 6), (b'', 6, None)])
    check_tokens(cpu, b'x,,', [(b',', 0, 2), (b',', None, 2), (b'', 2, None)])
    print('PASS: 256 delimiter bitmaps and 13 tokenizer calls, including cursor, buffer and ABI')


if __name__ == '__main__':
    main()
