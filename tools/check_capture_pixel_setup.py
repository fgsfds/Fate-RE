"""Check exact C ownership of the capture setup prefix."""
import argparse
import hashlib
from pathlib import Path

from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from verify_c_leaf import (
    CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES,
    bind_leaf_details, verify_leaf_relocations,
)

RAW_OFFSET = 0x71b0f
LOADED_ADDRESS = 0x4c50f
SIZE = 19
PUBLIC = 'capture_pixel_setup_'
LOOP_RAW_OFFSET = 0x71b72
LOOP_ADDRESS = 0x4c572
LOOP_SIZE = 4
LOOP_PUBLIC = 'capture_pixel_loop_init_'
MODE_RAW_OFFSET = 0x71b22
MODE_ADDRESS = 0x4c522
MODE_SIZE = 6
MODE_PUBLIC = 'capture_pixel_mode_load_'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    expected = exe[RAW_OFFSET:RAW_OFFSET + SIZE]
    if len(expected) != SIZE:
        raise AssertionError('pinned capture setup bytes are truncated')
    actual, bindings = bind_leaf_details(
        args.object.read_bytes(), PUBLIC, DATA_OFFSETS, address=LOADED_ADDRESS,
        functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS)
    if actual != expected:
        raise AssertionError(
            f'{PUBLIC} differs at {LOADED_ADDRESS:#x}: '
            f'Watcom {len(actual)} bytes vs target {SIZE}; '
            f'{actual[:SIZE].hex(" ")}')
    verify_leaf_relocations(
        actual, bindings, read_le_fixups(exe)['pointers'], LOADED_ADDRESS)
    print(f'PASS: {PUBLIC} matches all {SIZE} target bytes at {LOADED_ADDRESS:#x}')

    expected_loop = exe[LOOP_RAW_OFFSET:LOOP_RAW_OFFSET + LOOP_SIZE]
    loop, loop_bindings = bind_leaf_details(
        args.object.read_bytes(), LOOP_PUBLIC, DATA_OFFSETS, address=LOOP_ADDRESS,
        functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS)
    if loop != expected_loop:
        raise AssertionError(f'{LOOP_PUBLIC} differs at {LOOP_ADDRESS:#x}: {loop.hex(" ")}')
    verify_leaf_relocations(
        loop, loop_bindings, read_le_fixups(exe)['pointers'], LOOP_ADDRESS)
    print(f'PASS: {LOOP_PUBLIC} matches all {LOOP_SIZE} target bytes at {LOOP_ADDRESS:#x}')

    expected_mode = exe[MODE_RAW_OFFSET:MODE_RAW_OFFSET + MODE_SIZE]
    mode, mode_bindings = bind_leaf_details(
        args.object.read_bytes(), MODE_PUBLIC, DATA_OFFSETS, address=MODE_ADDRESS,
        functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS)
    if mode != expected_mode:
        raise AssertionError(f'{MODE_PUBLIC} differs at {MODE_ADDRESS:#x}: {mode.hex(" ")}')
    verify_leaf_relocations(
        mode, mode_bindings, read_le_fixups(exe)['pointers'], MODE_ADDRESS)
    print(f'PASS: {MODE_PUBLIC} matches all {MODE_SIZE} target bytes at {MODE_ADDRESS:#x}')

if __name__ == '__main__':
    main()
