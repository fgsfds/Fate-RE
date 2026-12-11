"""Check the C-generated signed waypoint-index conversion."""
import argparse
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESI
from verify_c_leaf import parsed_leaf_object

CODE = 0x00100000
PUBLIC = 'sign_extend_waypoint_index_'
IMAGE_OFFSET = 0x3f4d5
EXPECTED = bytes.fromhex('0f bf c6')


def public_code(object_path):
    segments, publics, _, _, _ = parsed_leaf_object(Path(object_path).read_bytes())
    found = [(segment, offset) for segment, offset, name in publics if name == PUBLIC]
    if len(found) != 1:
        raise ValueError(f'expected one {PUBLIC} compiler public')
    segment, offset = found[0]
    code = segments[segment]['data']
    end = min((at for seg, at, _ in publics if seg == segment and at > offset),
              default=len(code))
    return code[offset:end]


def check(value):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_write(CODE, EXPECTED)
    machine.reg_write(UC_X86_REG_ESI, 0xa5a50000 | value)
    machine.reg_write(UC_X86_REG_EAX, 0x12345678)
    machine.emu_start(CODE, CODE + len(EXPECTED), count=1)
    expected = value if value < 0x8000 else value - 0x10000
    if machine.reg_read(UC_X86_REG_EAX) != expected & 0xffffffff:
        raise AssertionError(f'index {value:#06x}: sign extension differs')
    if machine.reg_read(UC_X86_REG_ESI) != 0xa5a50000 | value:
        raise AssertionError(f'index {value:#06x}: source ESI changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    if args.executable.read_bytes()[IMAGE_OFFSET:IMAGE_OFFSET + len(EXPECTED)] != EXPECTED:
        raise AssertionError('pinned executable waypoint conversion differs')
    code = public_code(args.object)
    if not code.startswith(EXPECTED):
        raise AssertionError(f'Watcom C emitted {code.hex(" ")}, expected prefix {EXPECTED.hex(" ")}')
    for value in (0, 1, 0x7fff, 0x8000, 0xffff):
        check(value)
    print('PASS: exact 3-byte signed index conversion; five register cases verified')


if __name__ == '__main__':
    main()
