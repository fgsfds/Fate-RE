"""Check permanent tile allocation and metadata writes in both CODE bodies."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations

SYMBOL = 'allocatepermanenttile_'
RAW, SIZE = LEAVES[SYMBOL]
ENTRY = RAW - 0x25600
ALLOC = FUNCTION_ADDRESSES['allocache_']
STACK, STOP, PIXELS = 0x3e0000, 0x3fff00, 0x350100
SAVED = (UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
FIELDS = {'walock': 1, 'waloff': 4, 'tilesizx': 2, 'tilesizy': 2, 'picanm': 4, 'picsiz': 1}
CASES = (
    (-32768, 16, 32), (-1, 16, 32), (4096, 16, 32), (32767, 16, 32),
    (7, 0, 8), (7, 8, 0), (7, -1, 8), (7, 8, -1),
    (0, 1, 1), (4095, 2, 4), (23, 7, 9), (24, 64, 31),
    (1023, 32767, 8), (4094, 32768, 2), (3, 65537, 65537),
)


def run(code, tile, width, height):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(ENTRY, code)
    cpu.mem_write(ALLOC, b'\xc3')
    cpu.mem_write(STACK, pack('<I', STOP) + b'edge')
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    for reg in SAVED:
        cpu.reg_write(reg, 0xaabb0000 + reg)
    # The tile is a signed short. Poison the unused upper half of EAX.
    cpu.reg_write(UC_X86_REG_EAX, 0x5aa50000 | (tile & 0xffff))
    cpu.reg_write(UC_X86_REG_EDX, width & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EBX, height & 0xffffffff)
    bases = {name: DS + DATA_OFFSETS['_' + name] for name in FIELDS}
    tables = {name: bytearray(b'\xa7' * (4096 * size)) for name, size in FIELDS.items()}
    for name, contents in tables.items():
        cpu.mem_write(bases[name], bytes(contents))
    powers = pack('<16I', *(1 << bit for bit in range(16)))
    cpu.mem_write(DS + DATA_OFFSETS['_pow2long'], powers)
    calls = []

    def allocate(machine, _ip, _size, _data):
        handle = machine.reg_read(UC_X86_REG_EAX)
        count = machine.reg_read(UC_X86_REG_EDX)
        lock = machine.reg_read(UC_X86_REG_EBX)
        calls.append((handle, count, lock))
        assert handle == bases['waloff'] + 4 * tile and lock == bases['walock'] + tile
        assert machine.mem_read(lock, 1) == b'\xff'
        assert machine.mem_read(handle, 4) == b'\xa7' * 4
        machine.mem_write(handle, pack('<I', PIXELS))
        for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX):
            machine.reg_write(reg, 0x55440000 + reg)

    cpu.hook_add(UC_HOOK_CODE, allocate, begin=ALLOC, end=ALLOC)
    cpu.emu_start(ENTRY, STOP, count=512)
    valid = 0 <= tile < 4096 and width > 0 and height > 0
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.mem_read(STACK + 4, 4) == b'edge'
    assert all(cpu.reg_read(reg) == 0xaabb0000 + reg for reg in SAVED)
    assert cpu.reg_read(UC_X86_REG_EAX) == (PIXELS if valid else 0)
    expected = []
    if valid:
        expected.append((bases['waloff'] + 4 * tile, (width * height) & 0xffffffff, bases['walock'] + tile))
        x = min(15, max(1, width.bit_length() - 1))
        y = min(15, max(1, height.bit_length() - 1))
        for name, value in (('walock', 255), ('waloff', PIXELS), ('picanm', 0),
                            ('tilesizx', width & 0xffff), ('tilesizy', height & 0xffff), ('picsiz', x | y << 4)):
            size = FIELDS[name]
            tables[name][tile * size:(tile + 1) * size] = value.to_bytes(size, 'little')
    assert calls == expected
    for name, contents in tables.items():
        assert cpu.mem_read(bases[name], len(contents)) == contents, (tile, width, height, name)
    assert cpu.mem_read(DS + DATA_OFFSETS['_pow2long'], len(powers)) == powers


def check(exe, obj):
    code, refs = bind_leaf_details(obj, SYMBOL, DATA_OFFSETS, address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == SIZE and code == exe[RAW:RAW + SIZE] and len(refs) == 12
    verify_leaf_relocations(code, refs, read_le_fixups(exe)['pointers'], ENTRY)
    data = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    loaded, _ = bind_leaf_details(obj, SYMBOL, data, address=ENTRY, functions=FUNCTION_ADDRESSES)
    original = image(exe)
    for body in (bytes(original[ENTRY:ENTRY + SIZE]), loaded):
        for case in CASES:
            run(body, *case)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
    print(f'PASS: {SIZE} bytes, 12 LE references, {len(CASES)} original and restored permanent tile cases')
