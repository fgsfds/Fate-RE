"""Check both diagonal tile exchanges and the non-square early exit."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn import x86_const as x86

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations

SYMBOL = 'squarerotatetile_'
RAW, SIZE = LEAVES[SYMBOL]
ENTRY, STACK, STOP = RAW - 0x25600, 0x3ff000, 0x3fff00
PIXELS = 0x370000
SAVED = (x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX, x86.UC_X86_REG_EDX,
         x86.UC_X86_REG_ESI, x86.UC_X86_REG_EDI, x86.UC_X86_REG_EBP)
CASES = [(n, n) for n in (*range(18), 32, 63)] + [(1, 2), (8, 7), (0, 9), (17, 4)]


def exercise(memory, code, tile, width, height):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(ENTRY, code)
    start = PIXELS + (tile & 3)
    for name, size in (('_tilesizx', width), ('_tilesizy', height)):
        cpu.mem_write(DS + DATA_OFFSETS[name] + 2 * tile, pack('<h', size))
    cpu.mem_write(DS + DATA_OFFSETS['_waloff'] + 4 * tile, pack('<I', start))
    data = bytes((index * 53 + index // 11 + 31) & 255 for index in range(width * height))
    cpu.mem_write(start - 16, b'\x8c' * 16 + data + b'\xfe' * 16)
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xad' * 16)
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    cpu.reg_write(x86.UC_X86_REG_EAX, 0x75310000 | tile)
    for reg in SAVED:
        cpu.reg_write(reg, 0x12340000 + reg)

    # Every off-diagonal pixel must be written exactly once. Neither the
    # diagonal nor the guards may be touched, even by a same-value store.
    writes = bytearray(len(data))

    def record(uc, access, address, size, value, user_data):
        if STACK - 64 <= address and address + size <= STACK:
            return
        assert start <= address and address + size <= start + len(data), (address, size)
        for pos in range(address - start, address - start + size):
            writes[pos] += 1

    cpu.hook_add(UC_HOOK_MEM_WRITE, record)
    cpu.emu_start(ENTRY, STOP, count=100000)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
    assert cpu.mem_read(STACK + 4, 16) == b'\xad' * 16
    assert all(cpu.reg_read(reg) == 0x12340000 + reg for reg in SAVED)
    expected = data
    if width == height:
        expected = bytes(data[x * width + y] for y in range(height) for x in range(width))
    assert writes == bytes(width == height and x != y for y in range(height) for x in range(width))
    assert cpu.mem_read(start - 16, len(data) + 32) == b'\x8c' * 16 + expected + b'\xfe' * 16


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe, obj = args.executable.read_bytes(), args.object.read_bytes()
    code, refs = bind_leaf_details(obj, SYMBOL, DATA_OFFSETS, address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == SIZE and code == exe[RAW:RAW + SIZE] and len(refs) == 3
    verify_leaf_relocations(code, refs, read_le_fixups(exe)['pointers'], ENTRY)
    restored, _ = bind_leaf_details(obj, SYMBOL, {k: DS + v for k, v in DATA_OFFSETS.items()},
                                   address=ENTRY, functions=FUNCTION_ADDRESSES)
    memory = image(exe)
    for body in (memory[ENTRY:ENTRY + SIZE], restored):
        for index, (width, height) in enumerate(CASES):
            exercise(memory, body, (0, 1, 14, 4095)[index % 4], width, height)
    print(f'PASS: {SIZE} exact bytes, {len(refs)} LE sites, {len(CASES)} original and restored tile cases')


if __name__ == '__main__':
    main()
