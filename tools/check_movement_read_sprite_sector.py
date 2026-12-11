"""Check the C-owned sprite-sector load at the live ESI pointer."""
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
SPRITE = 0x00300000
STACK = 0x00700000
PUBLIC = 'movement_read_sprite_sector_'
EXPECTED = bytes((0x66, 0x8b, 0x5e, 0x18, 0xc3))
SENTINELS = {
    UC_X86_REG_EAX: 0x11223344,
    UC_X86_REG_ECX: 0x33445566,
    UC_X86_REG_EDX: 0x44556677,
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


def run_one(code, sector):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    for address in (CODE, STOP, SPRITE, STACK):
        machine.mem_map(address, 0x1000)
    machine.mem_write(CODE, code)
    machine.mem_write(SPRITE + 0x18, struct.pack('<h', sector))
    esp = STACK + 0x800
    machine.mem_write(esp, struct.pack('<I', STOP))
    machine.reg_write(UC_X86_REG_ESP, esp)
    machine.reg_write(UC_X86_REG_ESI, SPRITE)
    machine.reg_write(UC_X86_REG_EBX, 0xa1b2c3d4)
    for register, value in SENTINELS.items():
        machine.reg_write(register, value)
    machine.emu_start(CODE, STOP, count=4)
    expected_ebx = (0xa1b2 << 16) | (sector & 0xffff)
    if machine.reg_read(UC_X86_REG_EBX) != expected_ebx:
        raise AssertionError(f'sector {sector}: BX result differs')
    if machine.reg_read(UC_X86_REG_ESI) != SPRITE:
        raise AssertionError('ESI pointer was changed')
    if machine.reg_read(UC_X86_REG_ESP) != esp + 4:
        raise AssertionError('stack is unbalanced')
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
        raise AssertionError(f'compiler load differs: {code.hex(" ")}')
    for sector in (-32768, -1, 0, 1, 32767):
        run_one(code, sector)
    print('PASS: exact four-byte ESI sector load plus RET; signed word and ABI verified')


if __name__ == '__main__':
    main()
