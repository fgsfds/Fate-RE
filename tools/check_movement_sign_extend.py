"""Check C restoration of the path-motion CWDE instruction."""
import argparse
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EFLAGS,
)
from verify_c_leaf import parsed_leaf_object

CODE = 0x00100000
STOP = 0x00200000
STACK = 0x00700000
PUBLIC = 'movement_sign_extend_short_'
SENTINELS = {
    UC_X86_REG_EBX: 0x22334455,
    UC_X86_REG_ECX: 0x33445566,
    UC_X86_REG_EDX: 0x44556677,
    UC_X86_REG_ESI: 0x55667788,
    UC_X86_REG_EDI: 0x66778899,
    UC_X86_REG_EBP: 0x778899aa,
}


def code_public(obj_path):
    segments, publics, _, _, _ = parsed_leaf_object(Path(obj_path).read_bytes())
    found = [(segment, offset) for segment, offset, name in publics if name == PUBLIC]
    if len(found) != 1:
        raise ValueError(f'expected one {PUBLIC} compiler public')
    segment, offset = found[0]
    code_segment = segments[segment]['data']
    end = min((at for seg, at, _ in publics if seg == segment and at > offset),
              default=len(code_segment))
    return code_segment[offset:end]


def run_one(code, value):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    for address in (CODE, STOP, STACK):
        machine.mem_map(address, 0x1000)
    machine.mem_write(CODE, code)
    esp = STACK + 0x800
    machine.mem_write(esp, STOP.to_bytes(4, 'little'))
    machine.reg_write(UC_X86_REG_ESP, esp)
    machine.reg_write(UC_X86_REG_EAX, 0x12340000 | (value & 0xffff))
    flags = 0x8d7
    machine.reg_write(UC_X86_REG_EFLAGS, flags)
    for register, sentinel in SENTINELS.items():
        machine.reg_write(register, sentinel)
    machine.emu_start(CODE, STOP, count=12)
    expected = value & 0xffff
    if expected & 0x8000:
        expected |= 0xffff0000
    if machine.reg_read(UC_X86_REG_EAX) != expected:
        raise AssertionError(f'{value}: expected EAX={expected:#010x}')
    if machine.reg_read(UC_X86_REG_ESP) != esp + 4:
        raise AssertionError('stack is unbalanced')
    after_flags = machine.reg_read(UC_X86_REG_EFLAGS)
    if (after_flags & 0x8d7) != flags:
        raise AssertionError('CWDE flags changed')
    for register, sentinel in SENTINELS.items():
        if machine.reg_read(register) != sentinel:
            raise AssertionError(f'register {register} changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    if not args.executable.is_file():
        raise SystemExit(f'missing validated executable: {args.executable}')
    code = code_public(args.object)
    if not code.startswith(b'\x98'):
        raise AssertionError(f'compiler did not emit exact CWDE: {code.hex(" ")}')
    for value in (-32768, -32767, -1, 0, 1, 32767):
        run_one(code, value)
    print('PASS: exact CWDE prefix; six sign-extension cases, flags, and ABI verified')


if __name__ == '__main__':
    main()
