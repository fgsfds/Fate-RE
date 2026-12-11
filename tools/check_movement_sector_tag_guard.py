"""Check the C-generated sector-lotag guard and its sentinel store."""
import argparse
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP
from verify_c_leaf import parsed_leaf_object

CODE = 0x00100000
STACK = 0x00700000
PUBLIC = 'move_sprite_toward_target_'
IMAGE_OFFSET = 0x3f1f3
GUARD = bytes.fromhex(
    '83 f8 04 74 07 3d 00 01 00 00 75 08 '
    'c7 44 24 1c ff ff ff ff'
)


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


def check_behavior(code, value, should_reject):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_map(STACK, 0x1000)
    machine.mem_write(CODE, code)
    esp = STACK + 0x800
    sentinel = 0x12345678
    machine.mem_write(esp + 0x1c, sentinel.to_bytes(4, 'little'))
    machine.reg_write(UC_X86_REG_ESP, esp)
    machine.reg_write(UC_X86_REG_EAX, value)
    machine.emu_start(CODE, CODE + len(GUARD), count=8)
    actual = int.from_bytes(machine.mem_read(esp + 0x1c, 4), 'little')
    expected = 0xffffffff if should_reject else sentinel
    if actual != expected:
        raise AssertionError(f'lotag {value}: expected sentinel {expected:#010x}, got {actual:#010x}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if exe[IMAGE_OFFSET:IMAGE_OFFSET + len(GUARD)] != GUARD:
        raise AssertionError('pinned executable sector guard differs')
    code = code_public(args.object)
    starts = [i for i in range(len(code)) if code.startswith(GUARD, i)]
    if len(starts) != 1:
        raise AssertionError(f'expected one exact C sector guard, found {len(starts)}')
    for value, rejected in ((4, True), (256, True), (0, False), (5, False), (-1, False)):
        check_behavior(GUARD, value, rejected)
    print('PASS: exact 12-byte C compare/branch plus 8-byte store; five lotag cases verified')


if __name__ == '__main__':
    main()
