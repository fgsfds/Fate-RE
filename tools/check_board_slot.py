"""Exercise the original numbered-board loop with all sixteen player slots."""
import argparse
from pathlib import Path
from struct import pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as reg

from board_slot import SLOTS, SIZE
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


def exercise(memory):
    for _, address, _, _ in SLOTS:
        for seed in (0, 0x8000ffff, 0xffffffff):
            state = bytearray(memory)
            x, y, z, horizon, extra, sector, angle = values = [
                (seed + i * 0x11421687) & 0xffffffff for i in range(7)]
            for i, (offset, value) in enumerate(zip(
                    (0x5ad9c, 0x5ad5c, 0x5ad1c, 0x62f8c, 0x5ae1c, 0x5acfc, 0x6308c), values)):
                pack_into('<I' if i < 5 else '<H', state, DS + offset, value if i < 5 else value & 0xffff)
            cpu = Uc(UC_ARCH_X86, UC_MODE_32)
            cpu.mem_map(0, len(state))
            cpu.mem_write(0, bytes(state))
            cpu.reg_write(reg.UC_X86_REG_ECX, 0xdeadbeef)
            end = address + SIZE + 9
            cpu.emu_start(address - 12, end, count=600)
            assert cpu.reg_read(reg.UC_X86_REG_EIP) == end
            assert cpu.reg_read(reg.UC_X86_REG_ECX) == 16
            assert cpu.reg_read(reg.UC_X86_REG_EBX) == extra
            assert cpu.reg_read(reg.UC_X86_REG_EDX) == z
            for slot in range(1, 17):
                for offset, word in ((0x62f2a, -1), (0x6308a, angle), (0x5acfa, sector),
                                     (0x5acda, sector), (0x209fa, angle)):
                    pack_into('<H', state, DS + offset + slot * 2, word & 0xffff)
                for offset, value in ((0x5ad98, x), (0x5ad58, y), (0x62ed8, 0),
                                      (0x2caa8, x), (0x2cae8, y), (0x5ad18, z),
                                      (0x2ca28, horizon), (0x2ca68, z), (0x2cb28, extra)):
                    pack_into('<I', state, DS + offset + slot * 4, value)
            assert cpu.mem_read(0, len(state)) == state


def check(exe, build):
    original = image(exe)
    restored = bytearray(original)
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}
    total = sites = 0
    for symbol, address, unit, _ in SLOTS:
        size = SIZE
        blob = (build / (unit + '.obj')).read_bytes()
        code, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)
        start = address + 0x25600
        assert len(code) == size and code == exe[start:start + size]
        verify_leaf_relocations(code, refs, pointers, address)
        live, _ = bind_leaf_details(blob, symbol, loaded, address=address, functions=FUNCTION_ADDRESSES)
        restored[address:address + size] = live
        total += size
        sites += len(refs)
    assert (total, sites) == (168, 24) and restored == original
    exercise(original)
    exercise(restored)
    print('PASS: 168 exact bytes, 24 LE sites, three original and restored 16-slot loops')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
