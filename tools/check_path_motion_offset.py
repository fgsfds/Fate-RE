"""Check the C-generated avoidance heading offset."""
import argparse
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_EDX
from verify_c_leaf import parsed_leaf_object

CODE = 0x00100000
CASES = (
    ('add_avoidance_offset_600_', 0x3efa1, 0x600, bytes.fromhex('8d 91 00 06 00 00')),
    ('add_avoidance_offset_200_', 0x3f033, 0x200, bytes.fromhex('8d 91 00 02 00 00')),
    ('add_avoidance_offset_800_', 0x3ef7f, 0x800, bytes.fromhex('8d 91 00 08 00 00')),
    ('add_avoidance_offset_400_', 0x3f011, 0x400, bytes.fromhex('8d 91 00 04 00 00')),
)


def public_code(object_path, public):
    segments, publics, _, _, _ = parsed_leaf_object(Path(object_path).read_bytes())
    found = [(segment, offset) for segment, offset, name in publics if name == public]
    if len(found) != 1:
        raise ValueError(f'expected one {public} compiler public')
    segment, offset = found[0]
    code = segments[segment]['data']
    end = min((at for seg, at, _ in publics if seg == segment and at > offset),
              default=len(code))
    return code[offset:end]


def check(value, offset, expected):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_write(CODE, expected)
    machine.reg_write(UC_X86_REG_ECX, value)
    machine.reg_write(UC_X86_REG_EDX, 0x12345678)
    machine.emu_start(CODE, CODE + len(expected), count=1)
    if machine.reg_read(UC_X86_REG_EDX) != (value + offset) & 0xffffffff:
        raise AssertionError(f'ECX {value:#010x}: adjusted EDX differs')
    if machine.reg_read(UC_X86_REG_ECX) != value:
        raise AssertionError(f'ECX {value:#010x}: input register changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    for public, image_offset, offset, expected in CASES:
        if exe[image_offset:image_offset + len(expected)] != expected:
            raise AssertionError(f'pinned executable {public} differs')
        code = public_code(args.object, public)
        if not code.startswith(expected):
            raise AssertionError(f'Watcom C emitted {code.hex(" ")}, expected prefix {expected.hex(" ")}')
    for value in (0, 1, 0x7fffffff, 0xfffffa00, 0xffffffff):
        for _, _, offset, expected in CASES:
            check(value, offset, expected)
    print(f'PASS: exact 6-byte ECX-to-EDX offset LEAs; {len(CASES) * 5} wraparound cases verified')


if __name__ == '__main__':
    main()
