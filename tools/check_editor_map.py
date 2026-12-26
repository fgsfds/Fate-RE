"""Validate the entire map public, including the instructions supplied by C helpers."""
import argparse
from collections import Counter
from pathlib import Path
from struct import unpack_from

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

import editor_map as layout
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details,
                           parsed_leaf_object, verify_leaf_relocations)


def require(test, message):
    if not test:
        raise ValueError(message)


def check(image, editor, pixels):
    base = layout.ENTRY
    code, data = bind_leaf_details(editor, layout.PUBLIC, DATA_OFFSETS,
                                   address=base, functions=FUNCTION_ADDRESSES)
    raw = base + 0x25600
    require(len(code) == layout.SIZE and code == image[raw:raw + layout.SIZE],
            'Editor differs from the linked map')
    verify_leaf_relocations(code, data, read_le_fixups(image)['pointers'], base)
    require(len(data) == 51,
            'Unexpected map DATA count')
    _, publics, externals, _, fixups = parsed_leaf_object(editor)
    # INT 5 and RET also occur elsewhere. The historical object identifies
    # the editor copy by its position immediately before the line routine.
    entry = FUNCTION_ADDRESSES['printscreeninterrupt_']
    trap, refs = bind_leaf_details(editor, 'printscreeninterrupt_', DATA_OFFSETS,
                                   address=entry, functions=FUNCTION_ADDRESSES)
    require(trap == bytes.fromhex('cd05c3') and not refs and
            entry + len(trap) == FUNCTION_ADDRESSES['drawline256_'],
            'Wrong Print Screen instruction, placement or relocation')
    start = layout.GROUP[-1][1]
    require(tuple((name, off) for seg, off, name in publics if seg == 1) == layout.GROUP,
            'Editor group public offsets differ')
    calls = Counter()
    for fix in fixups:
        if fix.offset < start or not fix.relative:
            continue
        pos = fix.offset - start
        name = externals[fix.target[1]]
        require(code[pos - 1] == 0xe8,
                'Expected a direct near call')
        require(base + pos + 4 + unpack_from('<i', code, pos)[0] == FUNCTION_ADDRESSES[name],
                'Editor call target differs')
        calls[name] += 1
    require(calls == dict(drawline16_=11, faketimerhandler_=5, clear2dscreen_=1, draw2dgrid_=1),
            'Editor call counts differ')
    # The jump is already resolved in the object, without a FIXUPP field.
    require(code[-5] == 0xe9,
            'Missing shared return jump')
    require(base + len(code) + unpack_from('<i', code, len(code) - 4)[0] == FUNCTION_ADDRESSES['drawline256_'] + 1117,
            'Wrong shared return target')

    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    require(len(instructions) == 817 and sum(n for _, n, _, _ in instructions) == len(code),
            'Incomplete editor disassembly')
    cuts = {pc for pc, *_ in instructions} | {len(code)}
    cursor = count = replaced = 0
    for pos, name, lo, hi, _ in layout.placements():
        require(pos == cursor and pos in cuts and pos + hi - lo in cuts,
                'Editor placement splits an instruction or leaves a gap')
        if name == layout.PUBLIC:
            require(pos == lo,
                    'Displaced editor fragment')
        else:
            part, refs = bind_leaf_details(pixels, name, {})
            require(not refs and part[lo:hi] == code[pos:pos + hi - lo],
                    'C pixel primitive differs from editor expansion')
            replaced += hi - lo
        cursor += hi - lo
        count += 1
    require((cursor, count, replaced) == (len(code), 143, 916),
            'Unexpected editor partition')
    print(f'PASS: {len(code)} editor bytes, {len(data)} LE fields, {sum(calls.values())} calls, '
          f'{replaced} bytes from C primitives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'editor', 'pixels'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    check(args.image.read_bytes(), args.editor.read_bytes(), args.pixels.read_bytes())
