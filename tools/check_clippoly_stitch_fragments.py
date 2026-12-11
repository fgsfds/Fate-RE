"""Check exact C ownership of two polygon-successor accesses."""
import argparse
import hashlib
from pathlib import Path

from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from verify_c_leaf import (
    CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES,
    bind_leaf_details, verify_leaf_relocations,
)

CASES = (
    ('clippoly_successor_load_', 0x81236, 0x5bc36,
     bytes.fromhex('8b 04 95 60 31 1c 00')),
    ('clippoly_successor_store_', 0x8124b, 0x5bc4b,
     bytes.fromhex('89 34 95 60 31 1c 00')),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    pointers = read_le_fixups(exe)['pointers']
    obj = args.object.read_bytes()
    for public, raw_offset, address, expected in CASES:
        actual, bindings = bind_leaf_details(
            obj, public, DATA_OFFSETS, address=address,
            functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS)
        if actual != expected or exe[raw_offset:raw_offset + len(expected)] != expected:
            raise AssertionError(f'{public} does not match its seven target bytes')
        verify_leaf_relocations(actual, bindings, pointers, address)
        print(f'PASS: {public} matches 7 bytes and relocations at {address:#x}')


if __name__ == '__main__':
    main()
