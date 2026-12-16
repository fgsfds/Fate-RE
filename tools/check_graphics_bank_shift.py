"""Compare the VBE bank-shift calculation against the original instructions."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def check(image, obj):
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    segments, publics, names, _, fixups = parsed_leaf_object(obj)
    code = bytearray(segments[1]['data'])
    if publics != ((1, 0, 'calculate_bank_shift_'),):
        raise ValueError('Unexpected bank-shift public')
    if hashlib.sha256(code).hexdigest() != 'd8d3e636f89011fef2f23674307e2e2de40529b3fc4fea695855f6915de542e1':
        raise ValueError('Unexpected bank-shift code')
    for fix in fixups:
        if fix.relative or fix.width != 4 or names[fix.target[1]] != '_graphics_bank_shift':
            raise ValueError('Unexpected bank-shift relocation')
        code[fix.offset:fix.offset+4] = struct.pack('<I', 0x289248)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x70837, image[0x70837+0x25600:0x70863+0x25600])
    cpu.mem_write(0x100000, bytes(code))
    for granularity in list(range(1, 257)) + [512, 1024, 32767, 32768, 65535]:
        results = []
        for start, stop in ((0x70837, 0x70afa), (0x100000, 0x110000)):
            cpu.mem_write(0x289248, b'\xa5')
            cpu.mem_write(0x300000-0x108, struct.pack('<H', granularity))
            cpu.mem_write(0x301000, struct.pack('<I', 0x110000))
            cpu.reg_write(r.UC_X86_REG_EBP, 0x300000)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x301000)
            cpu.reg_write(r.UC_X86_REG_ECX, granularity)
            cpu.emu_start(start, stop, count=1000)
            if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
                raise ValueError('Calculation did not reach its exit')
            results.append(bytes(cpu.mem_read(0x289248, 1)))
        if results[0] != results[1]:
            raise ValueError(f'Bank shift differs for granularity {granularity}')
    return len(range(1, 257)) + 5


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} granularities')
