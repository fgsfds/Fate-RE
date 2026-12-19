"""Exercise the compiled VGA read-map selector calculations."""
import argparse
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r
from match_objects import read_object


def check(path):
    segments, publics = read_object(Path(path).read_bytes())
    offsets = {name: offset for segment, offset, name in publics if segment == 1}
    code = bytes(segments[1]['data'])
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x40000)
    cpu.mem_write(0x110000, code)
    for index in range(256):
        for public, expected in (
                ('select_interleaved_plane_', 0x202 + (index & 1) * 0x100),
                ('four_plane_selector_', 0x301)):
            cpu.reg_write(r.UC_X86_REG_EDI, index)
            cpu.reg_write(r.UC_X86_REG_EBX, 0)
            cpu.reg_write(r.UC_X86_REG_ESP, 0x13f000)
            cpu.mem_write(0x13f000, (0x130000).to_bytes(4, 'little'))
            cpu.emu_start(0x110000 + offsets[public], 0x130000, count=30)
            if (cpu.reg_read(r.UC_X86_REG_EBX) != expected
                    or cpu.reg_read(r.UC_X86_REG_EDI) != index
                    or cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000
                    or cpu.reg_read(r.UC_X86_REG_ESP) != 0x13f004):
                raise AssertionError(f'Incorrect selector: {public}, {index}')
    return 512


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', type=Path)
    print(f'PASS: {check(parser.parse_args().object)} plane selectors')
