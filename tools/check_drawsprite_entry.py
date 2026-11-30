"""Verify the sprite renderer's initial frame and projected input handoff."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP,
)
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256

STACK = 0x3ff000


def check_sprite_entry(memory, index, screen, depth):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for base, value in ((0x19c6e0, screen), (0x19d6e0, depth)):
        cpu.mem_write(DS + base + index * 4, struct.pack('<i', value))
    poison = ((UC_X86_REG_EBX, 0x33445566), (UC_X86_REG_ECX, 0x55667788),
              (UC_X86_REG_EDX, 0x99887766), (UC_X86_REG_ESI, 0xfedcba98),
              (UC_X86_REG_EDI, 0xabcdeff0), (UC_X86_REG_EBP, 0xabcdef11))
    for reg, value in (*poison, (UC_X86_REG_EAX, index), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(reg, value)
    frame = STACK - 0xe0
    guard = bytes(range(0xc8))
    cpu.mem_write(frame, guard)
    stop = 0x4d6fa
    cpu.emu_start(0x4d6ca, stop, count=50)
    pointer = DS + 0x2710a0 + 44 * index
    expected = guard[:0x68] + struct.pack('<iI', depth, pointer) + guard[0x70:]
    actual = cpu.mem_read(frame, 0xc8)
    if actual != expected:
        raise AssertionError('Sprite frame did not retain the two projected input fields')
    regs = tuple(cpu.reg_read(reg) for reg in (
        UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX,
        UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP))
    if regs != (stop, frame, depth & 0xffffffff, index, screen & 0xffffffff,
                0x55667788, 0xfedcba98, 0xabcdeff0, 0xabcdef11):
        raise AssertionError(f'Wrong sprite entry live registers: {regs!r}')
    saved = struct.unpack('<6I', cpu.mem_read(frame + 0xc8, 24))
    if saved != tuple(value for _, value in reversed(poison)):
        raise AssertionError('Original sprite save order or values changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((0, 0, 0), (4, -10, 1024), (31, 17, 2147483647), (1023, -2147483648, -45))
    for case in cases:
        check_sprite_entry(memory, *case)
    result = json.dumps({'status': 'PASS', 'cases': len(cases)})
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
