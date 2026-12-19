"""Compare the C planar cursor step with the original instruction sequence."""
import argparse
from hashlib import sha256
from pathlib import Path
import random

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from match_objects import read_object


def check(reference, obj):
    image = Path(reference).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, publics = read_object(Path(obj).read_bytes())
    offsets = {name: offset for segment, offset, name in publics if segment == 1}
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    cpu.mem_write(0x120000, image[0x9780a:0x9781b])
    cpu.mem_write(0x121000, image[0x977f8:0x97809])
    rng = random.Random(0x7220a)
    values = [0, 0x5fff, 0x6000, 0xdfff, 0xe000, 0xffff]
    values.extend(rng.getrandbits(32) for _ in range(1024))
    for public, original in (('step_interleaved_down_', 0x120000),
                             ('step_interleaved_up_', 0x121000)):
        for value in values:
            results = []
            for entry in (0x110000 + offsets[public], original):
                cpu.reg_write(r.UC_X86_REG_EDI, value)
                cpu.reg_write(r.UC_X86_REG_EAX, 0x12345678)
                cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
                cpu.reg_write(r.UC_X86_REG_EFLAGS, 2)
                cpu.mem_write(0x13f000, (0x130000).to_bytes(4, 'little'))
                cpu.emu_start(entry, 0x130000, count=20)
                results.append((cpu.reg_read(r.UC_X86_REG_EDI),
                                cpu.reg_read(r.UC_X86_REG_EAX),
                                cpu.reg_read(r.UC_X86_REG_EFLAGS) & 0x8d5,
                                cpu.reg_read(r.UC_X86_REG_ESP),
                                cpu.reg_read(r.UC_X86_REG_EIP)))
            if results[0] != results[1] or results[0][3:] != (0x13f004, 0x130000):
                raise AssertionError(f'{public} differs for {value:#x}')
    return 2 * len(values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.reference, args.object)} planar cursor steps')
