"""Check exact C ownership of the capture setup prefix."""
import argparse
import hashlib
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from verify_c_leaf import (
    CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES,
    bind_leaf_details, verify_leaf_relocations,
)

PUBLIC = 'capture_pixel_setup_'
LOOP_RAW_OFFSET = 0x71b72
LOOP_ADDRESS = 0x4c572
LOOP_SIZE = 4
LOOP_PUBLIC = 'capture_pixel_loop_init_'
MODE_RAW_OFFSET = 0x71b22
MODE_ADDRESS = 0x4c522
MODE_SIZE = 6
MODE_PUBLIC = 'capture_pixel_mode_load_'


def check_write(exe, pointers, obj, symbol, buffer, length):
    raw, size = LEAVES[symbol]
    address = raw - 0x25600
    body, fields = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=address,
                                     functions=FUNCTION_ADDRESSES)
    assert size == 19 and body == exe[raw:raw + size]
    verify_leaf_relocations(body, fields, pointers, address)
    # Exercise the instruction sequence in place. Do not add an ordinary
    # call frame before it. Stop at write and verify its return address.
    data_base = 0x80000
    relocated, _ = bind_leaf_details(obj, symbol,
                                     {k: v + data_base for k, v in DATA_OFFSETS.items()},
                                     address=address, functions=FUNCTION_ADDRESSES)
    entry = FUNCTION_ADDRESSES['write_']
    stack = 0x3f0000
    for descriptor in (0, 13, 0xffffffff):
        cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(0x10000, 0x3f0000)
        cpu.mem_write(address, relocated)
        locals_ = pack('<4I', 0x12345678, 0x9abcdef0, descriptor, 0xaaaaaaaa)
        cpu.mem_write(stack, locals_)
        cpu.reg_write(UC_X86_REG_ESP, stack)
        cpu.emu_start(address, entry, count=5)
        assert cpu.reg_read(UC_X86_REG_EIP) == entry
        assert cpu.reg_read(UC_X86_REG_EAX) == descriptor
        assert cpu.reg_read(UC_X86_REG_EBX) == length
        assert cpu.reg_read(UC_X86_REG_EDX) == data_base + DATA_OFFSETS[buffer]
        assert cpu.reg_read(UC_X86_REG_ESP) == stack - 4
        assert cpu.mem_read(stack - 4, 20) == pack('<I', address + size) + locals_


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('full_buffer', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    pointers = read_le_fixups(exe)['pointers']
    assert LEAVES[PUBLIC] == (0x71b0f, 19)
    check_write(exe, pointers, args.object.read_bytes(), PUBLIC, '_pcx_header', 128)
    for index in range(5):
        check_write(exe, pointers, args.full_buffer.read_bytes(),
                    f'capture_write_full_buffer_{index}_', '_capture_buffer', 4096)
    print('PASS: header and five full-buffer writes preserve live stack slots')
    expected_loop = exe[LOOP_RAW_OFFSET:LOOP_RAW_OFFSET + LOOP_SIZE]
    loop, loop_bindings = bind_leaf_details(
        args.object.read_bytes(), LOOP_PUBLIC, DATA_OFFSETS, address=LOOP_ADDRESS,
        functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS)
    if loop != expected_loop:
        raise AssertionError(f'{LOOP_PUBLIC} differs at {LOOP_ADDRESS:#x}: {loop.hex(" ")}')
    verify_leaf_relocations(
        loop, loop_bindings, pointers, LOOP_ADDRESS)
    print(f'PASS: {LOOP_PUBLIC} matches all {LOOP_SIZE} target bytes at {LOOP_ADDRESS:#x}')

    expected_mode = exe[MODE_RAW_OFFSET:MODE_RAW_OFFSET + MODE_SIZE]
    mode, mode_bindings = bind_leaf_details(
        args.object.read_bytes(), MODE_PUBLIC, DATA_OFFSETS, address=MODE_ADDRESS,
        functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS)
    if mode != expected_mode:
        raise AssertionError(f'{MODE_PUBLIC} differs at {MODE_ADDRESS:#x}: {mode.hex(" ")}')
    verify_leaf_relocations(
        mode, mode_bindings, pointers, MODE_ADDRESS)
    print(f'PASS: {MODE_PUBLIC} matches all {MODE_SIZE} target bytes at {MODE_ADDRESS:#x}')

if __name__ == '__main__':
    main()
