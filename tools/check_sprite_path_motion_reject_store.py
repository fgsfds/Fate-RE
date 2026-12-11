"""Check the C-owned 32-bit rejected-sector stack store."""
import argparse
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
)
from verify_c_leaf import parsed_leaf_object

CODE = 0x00100000
STOP = 0x00200000
STACK = 0x00700000
PUBLIC = 'movement_reject_tag_store_'
STORE = bytes((0xc7, 0x44, 0x24, 0x1c, 0xff, 0xff, 0xff, 0xff))
EXPECTED = STORE + bytes((0xc2, 0x1c, 0x00))
SENTINELS = {
    UC_X86_REG_EAX: 0x11223344,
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


def run_one(code):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_map(STOP, 0x1000)
    machine.mem_map(STACK, 0x1000)
    machine.mem_write(CODE, code)
    esp = STACK + 0x800
    frame_slot = esp + 0x1c
    machine.mem_write(esp, struct.pack('<I', STOP))
    machine.mem_write(frame_slot, b'\x78\x56\x34\x12')
    machine.reg_write(UC_X86_REG_ESP, esp)
    for register, value in SENTINELS.items():
        machine.reg_write(register, value)
    machine.emu_start(CODE, STOP, count=8)
    if machine.mem_read(frame_slot, 4) != b'\xff\xff\xff\xff':
        raise AssertionError('rejected sector slot was not set to -1')
    if machine.reg_read(UC_X86_REG_ESP) != esp + 0x20:
        raise AssertionError('stack argument cleanup differs')
    for register, value in SENTINELS.items():
        if machine.reg_read(register) != value:
            raise AssertionError(f'register {register} changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    if not args.executable.is_file():
        raise SystemExit(f'missing validated executable: {args.executable}')
    code = code_public(args.object)
    if code != EXPECTED:
        raise AssertionError(f'compiler store differs: {code.hex(" ")}')
    run_one(code)
    print('PASS: exact eight-byte store plus unplaced RET 1c; stack/register contract verified')


if __name__ == '__main__':
    main()
