"""Exercise point rotation and the shared stack return in the clipping unit."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)

STACK, STOP, OUTPUT = 0x3f0000, 0x3ef000, 0x3e8000
SINE = DS + DATA_OFFSETS['_sintable']
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
SAVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
# Every table index is distinct. Use signed words, including both endpoints.
TABLE = tuple(((i * 15881) & 65535) - 32768 for i in range(2047)) + (32767,)


def signed(x):
    return (x + 0x80000000) % (1 << 32) - 0x80000000


def rotated(px, py, x, y, angle):
    dx, dy = signed(x - px), signed(y - py)
    sine, cosine = TABLE[angle & 2047], TABLE[(angle + 512) & 2047]
    return (signed(px + ((dx * cosine + signed(-dy) * sine) >> 14)),
            signed(py + ((dy * cosine + dx * sine) >> 14)))


def cases():
    for i in range(2048):
        yield (137, -231, 40067, -13387, i), False
    lo, hi = -(1 << 31), (1 << 31) - 1
    for points in ((1, 5, 1, 5), (3, 1, 2, 2), (0, 0, lo, lo),
                   (hi, lo, lo, hi), (lo, hi, 0, -1), (-1, -1, hi, hi)):
        for angle in (-32768, -2049, -1, 0, 511, 512, 2048, 32767):
            for alias in (False, True):
                yield points + (angle,), alias


def exercise(entry, body, clip, line):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(entry, body)
    cpu.mem_write(clip, line)
    cpu.mem_write(SINE, pack('<2048h', *TABLE))
    for args, alias in cases():
        x, y = rotated(*args)
        for reg, value in zip(ARGS, args):
            cpu.reg_write(reg, value & 0xffffffff)
        for i, reg in enumerate(SAVED):
            cpu.reg_write(reg, 0xabcdef01 + i)
        cpu.mem_write(OUTPUT - 4, b'\xa5' * 16)
        frame = pack('<4I', STOP, (args[4] & 65535) | 0x73120000,
                     OUTPUT, OUTPUT if alias else OUTPUT + 4) + b'\x5a' * 16
        cpu.mem_write(STACK, frame)
        cpu.reg_write(UC_X86_REG_ESP, STACK)
        cpu.emu_start(entry, STOP, count=80)
        assert cpu.reg_read(UC_X86_REG_EIP) == STOP
        assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 16
        assert cpu.mem_read(STACK, len(frame)) == frame
        assert all(cpu.reg_read(r) == 0xabcdef01 + i for i, r in enumerate(SAVED))
        expected = pack('<i', y) + b'\xa5' * 4 if alias else pack('<ii', x, y)
        assert cpu.mem_read(OUTPUT - 4, 16) == b'\xa5' * 4 + expected + b'\xa5' * 4, args


def check(exe, build):
    original = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    entry, clip = FUNCTION_ADDRESSES['rotatepoint_'], FUNCTION_ADDRESSES['clipinsideboxline_']
    shared = FUNCTION_ADDRESSES['finish_rotation_']
    assert shared == clip + 216
    body, line = (build / 'rotpoint.obj').read_bytes(), (build / 'clipline.obj').read_bytes()
    for blob, name, at in ((body, 'rotatepoint_', entry), (line, 'clipinsideboxline_', clip)):
        raw, size = LEAVES[name]
        code, refs = bind_leaf_details(blob, name, DATA_OFFSETS, address=at, functions=FUNCTION_ADDRESSES)
        assert code == exe[raw:raw + size]
        verify_leaf_relocations(code, refs, pointers, at)
        if name == 'rotatepoint_':
            assert refs == {37: SINE - DS, 70: SINE - DS}
            assert code[-5] == 0xe9 and at + size + unpack('<i', code[-4:])[0] == shared
    exercise(entry, bytes(original[entry:entry + 146]), clip, bytes(original[clip:clip + 225]))
    # Move both functions independently. A stale tail target now misses its cleanup.
    moved, owner = 0x380000, 0x390000
    data = {'_sintable': SINE}
    code, _ = bind_leaf_details(body, 'rotatepoint_', data, address=moved,
                                functions={'finish_rotation_': owner + shared - clip})
    cleanup, _ = bind_leaf_details(line, 'clipinsideboxline_', DATA_OFFSETS, address=owner,
                                   functions=FUNCTION_ADDRESSES)
    exercise(moved, code, owner, cleanup)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
    print(f'PASS: {len(list(cases()))} rotations per placement, shared return and aliased outputs')
