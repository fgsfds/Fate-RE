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


if __name__ == '__main__':
    main()
