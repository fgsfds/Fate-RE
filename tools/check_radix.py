"""Run the four DOS integer formatters across the supported bases and input limits."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack

from unicorn import x86_const as r

from check_format_engine import mirror_alphabets
from check_start_hook import image
from check_string_search import HAYSTACK, STACK, STOP, PRESERVED, machine
from compare_exe import TARGET_SHA256
from verify_c_leaf import FUNCTION_ADDRESSES


def digits(value, base, signed):
    if signed and base == 10 and value >= 0x80000000:
        return str(value - 0x100000000).encode('ascii')
    result = bytearray()
    while True:
        value, digit = divmod(value, base)
        result.append(ord('0') + digit if digit < 10 else ord('a') + digit - 10)
        if not value:
            return bytes(reversed(result))


def check(cpu, public, base, value):
    saved = {reg: 0x50000000 + reg for reg in PRESERVED if reg != r.UC_X86_REG_EBX}
    for reg, initial in saved.items():
        cpu.reg_write(reg, initial)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.mem_write(HAYSTACK - 1, b'\xa5' * 36)
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, value)
    cpu.reg_write(r.UC_X86_REG_EDX, HAYSTACK)
    cpu.reg_write(r.UC_X86_REG_EBX, base)
    cpu.emu_start(FUNCTION_ADDRESSES[public], STOP, count=3000)
    text = digits(value, base, public in ('itoa_', 'ltoa_')) + b'\0'
    expected = b'\xa5' + text + b'\xa5' * (35 - len(text))
    if (cpu.mem_read(HAYSTACK - 1, 36) != expected
            or cpu.reg_read(r.UC_X86_REG_EAX) != HAYSTACK
            or cpu.reg_read(r.UC_X86_REG_EIP) != STOP
            or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4
            or any(cpu.reg_read(reg) != initial for reg, initial in saved.items())):
        raise ValueError(f'Unexpected output or ABI for {public}({value:#x}, base {base})')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    exe = parser.parse_args().executable.read_bytes()
    if sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    memory = image(exe)
    cpu = machine(memory)
    mirror_alphabets(cpu, memory)
    count = 0
    for public in ('utoa_', 'itoa_', 'ultoa_', 'ltoa_'):
        for base in range(2, 37):
            for value in (0, 1, base - 1, base, base + 1, 0x12345678, 0x7fffffff,
                          0x80000000, 0x80000001, 0xfffffffe, 0xffffffff):
                check(cpu, public, base, value)
                count += 1
    print(f'PASS: {count} radix conversions across four entry points and all bases 2 to 36')


if __name__ == '__main__':
    main()
