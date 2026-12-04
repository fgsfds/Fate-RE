"""Check projected floor-sprite quad centers, corners, and buffer guards."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into

from check_drawsprite_entry import MASK, STACK, signed
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP

START, END = 0x4f139, 0x4f1f0
SPRITE = DS + 0x1e4300
DEPTH, SIDE = DS + 0x199130, DS + 0x1990b0


def check(memory, pivot, dimensions, repeats, basis):
    frame = bytearray((9 * n + 23) & 255 for n in range(0xc8))
    pack_into('<i', frame, 0x60, dimensions[0])
    pack_into('<I', frame, 0x6c, SPRITE)
    pack_into('<i', frame, 0x80, basis[0])
    pack_into('<i', frame, 0x90, basis[1])
    pack_into('<i', frame, 0x9c, dimensions[1])
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(STACK, bytes(frame))
    cpu.mem_write(SPRITE + 0x14, pack('<BB', *repeats))
    for address, value in ((DEPTH, pivot[0]), (SIDE, pivot[1])):
        cpu.mem_write(address - 4, pack('<I5i', 0xa6499e16, value, 11, -321, 25097, 63))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EDX, SPRITE)
    cpu.emu_start(START, END, count=150)

    sine, cosine = basis
    width = signed(dimensions[0] * repeats[0], 32)
    height = signed(dimensions[1] * repeats[1], 32)
    d0, s0 = pivot
    width_depth = (width * sine) >> 12
    width_side = (width * cosine) >> 12
    height_depth = (height * cosine) >> 12
    height_side = (height * sine) >> 12
    pack_into('<I', frame, 0x1c, height_depth & MASK)
    depths = d0, d0 - width_depth, d0 - width_depth - height_depth, d0 - height_depth
    sides = s0, s0 + width_side, s0 + width_side - height_side, s0 - height_side
    for addr, rows in ((DEPTH, depths), (SIDE, sides)):
        expected = pack('<6I', 0xa6499e16, *(value & MASK for value in rows), 63)
        if cpu.mem_read(addr - 4, len(expected)) != expected:
            raise AssertionError('Wrong projected floor corners or guard')
    for reg, expected in ((UC_X86_REG_ESP, STACK), (UC_X86_REG_EIP, END), (UC_X86_REG_EAX, SPRITE)):
        if cpu.reg_read(reg) != expected:
            raise AssertionError('Wrong projected floor corner continuation')
    if cpu.mem_read(STACK, len(frame)) != frame:
        raise AssertionError('Wrong projected floor corner frame or guard')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = (
        ((319, -497), (33, 49), (84, 94), (13619, 14703)),
        ((-654, 1012), (29, -16), (255, 157), (-11094, 8173)),
        ((-2147483648, 2147483647), (2147483647, -2147483648), (81, 213), (-32768, 32767)),
        ((81, -97), (4001, 3011), (0, 241), (1, -1)),
        ((73, 3), (21, 214), (174, 0), (-32700, -31111)),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x4f160, 13, 0), (0x4f167, 0x01, 0),
                 (0x4f18c, 0x29, 0), (0x4f1c4, 0x3c, 0))
    for addr, byte, case in mutations:
        changed = bytearray(memory)
        assert changed[addr] != byte
        changed[addr] = byte
        try:
            check(bytes(changed), *cases[case])
        except AssertionError:
            continue
        raise AssertionError(f'Fixture accepted mutated floor corner code at {addr:#x}')
    report = json.dumps({'status': 'PASS', 'cases': len(cases), 'mutations': len(mutations)})
    args.output.write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
