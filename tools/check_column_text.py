"""Check the shared wallscan epilogue in both relocated text and palette callers."""
import argparse
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

import check_draw_screen_text as text
import check_plain_palookup as palette
import video_unit as unit
from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import image
from check_video_unit import check_controls, place_group
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details,
                           parsed_leaf_object, parsed_record_digest)


def check(exe, build):
    blob = (build / (unit.COLUMN_UNIT + '.obj')).read_bytes()
    parsed = parsed_leaf_object(blob)
    segments, publics, names, groups, fixes = parsed
    code = segments[1]['data']
    jumps = unit.column_returns(code, publics, parsed_record_digest(names, groups, fixes),
                                unit.layout(LEAVES, unit.COLUMN_PUBLICS, unit.COLUMN_SIZE))
    callers = (text.SYMBOL, palette.SYMBOL)
    assert jumps == {name: {LEAVES[name][1]-5: ('wallscan_', 3076)} for name in callers}
    controls = dict(zip(unit.COLUMN_PUBLICS, ('wallcols', 'wallcols', 'scrntxt', 'palookmk')))
    assert check_controls(build, parsed, jumps, controls) == (3, 2)

    for base in (0x220000, 0x330000):
        placed, targets = place_group(blob, parsed, base, unit.COLUMN_SIZE, 395, 48)
        restore = targets['wallscan_'] + 3076
        entry = targets[text.SYMBOL]
        body = placed[entry-base:entry-base+LEAVES[text.SYMBOL][1]]
        tail = placed[restore-base:restore-base+6]
        coverage = set()
        for case in text.CASES:
            text.check_case(body, tail, *case, entry=entry, restore=restore, coverage=coverage)
        decoder = Cs(CS_ARCH_X86, CS_MODE_32)
        assert coverage == {(ins.address, ins.size) for ins in decoder.disasm(body, 0)}
        assert sum(size for _, size in coverage) == len(body)
        memory = bytearray(image(exe))
        memory[base:base+len(placed)] = placed
        entry = targets[palette.SYMBOL]
        for _, arguments in palette.cases():
            palette.exercise(bytes(memory), placed[entry-base:], entry=entry, **arguments)

    def reject(candidate):
        try:
            bind_leaf_details(candidate, text.SYMBOL, DATA_OFFSETS,
                              address=text.ENTRY, functions=FUNCTION_ADDRESSES)
        except ValueError:
            return
        raise AssertionError('Accepted changed column return or operand')

    for _, start, name in publics:
        if name in callers:
            site = start + LEAVES[name][1] - 4
            reject(mutate_code(blob, site, code[site] ^ 1))
    reject(mutate_code(blob, 3076, code[3076] ^ 1))
    reject(mutate_external(blob, b'_textfont', b'_textfonX'))
    print(f'PASS: {unit.COLUMN_SIZE} bytes, 395 DATA, 48 relative, {len(coverage)} text instructions, '
          f'{len(text.CASES)} text and {len(palette.cases())} palette cases at both addresses')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
