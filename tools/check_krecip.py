"""Exercise Build's integer reciprocal across both signs and all table bins."""
import argparse
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_FPCW,
    UC_X86_REG_FPSW,
)

import verify_c_leaf as v
from check_save_field_io import DS, REGS, loaded_data
from le_fixups import read_le_fixups

STACK, STOP = 0x3f0000, 0x3fff00
MASK = 0xffffffff


def exercise(exe, blob):
    symbol = 'krecip_'
    start, size = v.LEAVES[symbol]
    entry = v.FUNCTION_ADDRESSES[symbol]
    assert entry == start - 0x25600
    code, refs = v.bind_leaf_details(blob, symbol, v.DATA_OFFSETS, address=entry)
    assert code == exe[start:start+size] and len(refs) == 5
    v.verify_leaf_relocations(code, refs, read_le_fixups(exe)['pointers'], entry)
    loaded, _ = v.bind_leaf_details(blob, symbol, loaded_data(), address=entry)

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(entry, loaded)
    table = DS + v.DATA_OFFSETS['_reciptable']
    scratch = DS + v.DATA_OFFSETS['_fpuasm']
    # loadtables() fills these entries before rendering.
    data = struct.pack('<2048I', *((1 << 41) // n for n in range(2048, 4096)))
    cpu.mem_write(table, data)
    cpu.mem_write(scratch - 4, b'\xa5' * 12)
    frame = struct.pack('<I', STOP) + b'\x5a' * 32
    cpu.mem_write(STACK, frame)
    cpu.reg_write(UC_X86_REG_FPCW, 0x37f)
    saved = {reg: 0xa5010000 + i for i, reg in enumerate(REGS) if reg != UC_X86_REG_EAX}
    for reg, value in saved.items():
        cpu.reg_write(reg, value)

    magnitudes = set(range(2048, 4096))
    magnitudes.update((1 << k) + delta for k in range(31) for delta in (-1, 0, 1, 3))
    magnitudes.update((1 << 31) - 1 - n for n in (0, 63, 64))
    inputs = magnitudes | {-n for n in magnitudes} | {-(1 << 31)}
    for number in sorted(inputs):
        cpu.reg_write(UC_X86_REG_EAX, number & MASK)
        cpu.reg_write(UC_X86_REG_ESP, STACK)
        cpu.emu_start(entry, STOP, count=40)
        assert cpu.reg_read(UC_X86_REG_EIP) == STOP
        assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
        assert cpu.reg_read(UC_X86_REG_FPSW) & 0x3800 == 0
        assert all(cpu.reg_read(reg) == value for reg, value in saved.items())
        rounded = struct.pack('<f', number)
        assert cpu.mem_read(scratch, 4) == rounded, number
        bits, = struct.unpack('<I', rounded)
        bin_number = (bits >> 12) & 2047
        exponent = ((bits >> 23) - 127) & 31
        value = (1 << 41) // (2048 + bin_number) >> exponent
        assert cpu.reg_read(UC_X86_REG_EAX) == (value ^ (MASK if number < 0 else 0)), number
    assert cpu.mem_read(table, len(data)) == data
    assert cpu.mem_read(scratch - 4, 4) == cpu.mem_read(scratch + 4, 4) == b'\xa5' * 4
    assert cpu.mem_read(STACK, len(frame)) == frame
    print(f'PASS: {len(inputs)} reciprocal inputs, all 2048 bins, x87 rounding and preserved registers')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exercise(args.exe.read_bytes(), args.object.read_bytes())
