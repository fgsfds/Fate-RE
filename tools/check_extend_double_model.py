"""Compare the compiled binary64 expansion model with the original routine."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups


def check(executable, obj):
    image = Path(executable).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    blob = Path(obj).read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'extend_double_model_')] or read_fixups(blob):
        raise ValueError('Unexpected expansion object')
    original = bytearray(image[0x8f1d8:0x8f258])
    if original[0x37] != 0xe8:
        raise ValueError('Unexpected exception call')
    # Observe the notification without executing the external runtime handler.
    original[0x37:0x3c] = b'\x90' * 5
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x50000)
    cpu.mem_write(0x100000, bytes(original))
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    notifications = []
    cpu.hook_add(UC_HOOK_CODE, lambda *_: notifications.append(1),
                 begin=0x100037, end=0x100037)

    def run(entry, low, high):
        notifications.clear()
        cpu.mem_write(0x120000, b'\xa5' * 16)
        cpu.mem_write(0x14f000, struct.pack('<I', 0x140000))
        for reg, value in ((r.UC_X86_REG_EAX, low), (r.UC_X86_REG_EDX, high),
                           (r.UC_X86_REG_EBX, 0x120000), (r.UC_X86_REG_ECX, 0x12345678),
                           (r.UC_X86_REG_ESP, 0x14f000), (r.UC_X86_REG_EFLAGS, 2)):
            cpu.reg_write(reg, value)
        cpu.emu_start(entry, 0x140000, count=1000)
        if cpu.reg_read(r.UC_X86_REG_EIP) != 0x140000:
            raise AssertionError('Expansion did not return')
        data = bytes(cpu.mem_read(0x120000, 16))
        if data[10:] != b'\xa5' * 6:
            raise AssertionError('Expansion wrote past the extended number')
        return data[:10], len(notifications) if entry == 0x100000 else cpu.reg_read(r.UC_X86_REG_EAX)

    rng = random.Random(0x8f1d8)
    cases = [(lo, sign | (exp << 20) | frac)
             for lo in (0, 1, 0x80000000, 0xffffffff)
             for sign in (0, 0x80000000)
             for exp in (0, 1, 0x3ff, 0x7fe, 0x7ff)
             for frac in (0, 1, 0x80000, 0xfffff)]
    cases.extend((rng.getrandbits(32), rng.getrandbits(32)) for _ in range(3000))
    cases.extend((rng.getrandbits(32), rng.getrandbits(20) | sign)
                 for sign in (0, 0x80000000) for _ in range(300))
    for low, high in cases:
        if run(0x100000, low, high) != run(0x110000, low, high):
            raise AssertionError(f'Expansion differs for {high:08x}{low:08x}')
    return len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable, args.object)} binary64 expansion comparisons')
