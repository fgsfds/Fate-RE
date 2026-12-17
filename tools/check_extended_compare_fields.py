"""Check register-bound extended comparison helpers on random operands."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups


def check(executable, build):
    image = Path(executable).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    blob = (Path(build) / 'cmpfld.obj').read_bytes()
    segments, publics = read_object(blob)
    names = ['left_sign_word_', 'right_sign_word_', 'left_nan_low_', 'merge_magnitudes_']
    if (publics != [(1, off, name) for off, name in zip((0, 4, 8, 11, 22, 35, 40),
            names + ['same_exponent_', 'same_high_', 'same_low_'])] or read_fixups(blob)):
        raise ValueError('Unexpected comparison field object')

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x50000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    regs = [getattr(r, 'UC_X86_REG_' + n) for n in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP')]
    rng = random.Random(0x87)
    cases = 0
    for _ in range(1000):
        left, right = rng.randbytes(10), rng.randbytes(10)
        high, bits = rng.getrandbits(32), rng.getrandbits(32)
        cpu.mem_write(0x120000, left)
        cpu.mem_write(0x120020, right)
        low_l, high_l = struct.unpack_from('<II', left)
        low_r, high_r = struct.unpack_from('<II', right)
        results = (int.from_bytes(left[6:10], 'little'), int.from_bytes(right[6:10], 'little'),
                   high | low_l, bits | low_l | low_r | high_l | high_r)
        for index, (_, offset, _) in enumerate(publics[:4]):
            values = [0x120000, rng.getrandbits(32), rng.getrandbits(32), 0x120020, high, bits, 0x12345678]
            expected = values.copy()
            expected[(4, 5, 4, 5)[index]] = results[index]
            for reg, value in zip(regs, values):
                cpu.reg_write(reg, value)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x14f000)
            cpu.mem_write(0x14f000, struct.pack('<I', 0x140000))
            cpu.emu_start(0x110000 + offset, 0x140000, count=20)
            if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x140000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x14f004
                    or [cpu.reg_read(reg) for reg in regs] != expected):
                raise AssertionError(f'Incorrect {names[index]} result')
            cases += 1
        exponent = int.from_bytes(right[8:10], 'little')
        for index, (_, offset, name) in enumerate(publics[4:]):
            for value in ((exponent, exponent ^ 1) if index == 0 else
                          (high_r, high_r ^ 1) if index == 1 else (low_r, low_r ^ 1)):
                values = [rng.getrandbits(32) for _ in regs]
                values[3] = 0x120020
                values[4 if index == 0 else 5] = value
                expected = values.copy()
                expected[0] = int((value & 0xffff if index == 0 else value) ==
                                  (exponent, high_r, low_r)[index])
                for reg, initial in zip(regs, values):
                    cpu.reg_write(reg, initial)
                cpu.reg_write(r.UC_X86_REG_ESP, 0x14f000)
                cpu.mem_write(0x14f000, struct.pack('<I', 0x140000))
                cpu.emu_start(0x110000 + offset, 0x140000, count=20)
                if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x140000
                        or cpu.reg_read(r.UC_X86_REG_ESP) != 0x14f004
                        or [cpu.reg_read(reg) for reg in regs] != expected):
                    raise AssertionError(f'Incorrect {name} result')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable, args.build)} comparison field checks')
