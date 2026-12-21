"""Check all mixer slots and exercise failure paths against the real OMF tables."""
import argparse
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pcm_byte_layout as pcm
from le_fixups import read_le_fixups
from verify_c_leaf import parsed_leaf_object, verify_leaf_relocations
from verify_c_suite import GROUPS


def check(exe, folder):
    pointers = read_le_fixups(exe)['pointers']
    rejected = 0
    for name, (direction, count) in pcm.TABLES.items():
        blob = (folder / name).read_bytes()
        table, refs = pcm.bind_pcm_dispatch(name, blob)
        address, _ = pcm.pcm_region(direction)
        raw = address + 0x25600
        assert table == exe[raw:raw+1024] and len(refs) == count
        verify_leaf_relocations(table, refs, pointers, address, code_bindings=refs)
        segs, publics, ext, groups, fixes = parsed_leaf_object(blob)
        bank = 'pcminput' if direction == 'input' else 'pcmaudio'
        assert tuple(ext[f.target[1]] for f in fixes[:count]) == tuple(GROUPS[bank][1])

        # Change one aspect of the parsed OMF at a time, retaining the actual
        # symbol indices and segment conventions of this compiler.
        payload = segs[1]['data']
        tainted = bytearray(payload)
        tainted[pcm.TABLE_SIZE - 1] = 1
        bad_tail = (segs[0], dict(segs[1], data=bytes(tainted)), *segs[2:])
        for segments, records in (
            (segs, fixes[1:]),
            (segs, (replace(fixes[0], target=fixes[1].target), *fixes[1:])),
            (segs, (replace(fixes[0], relative=True), *fixes[1:])),
            (segs, (replace(fixes[0], location=1, width=2), *fixes[1:])),
            (segs, (replace(fixes[0], width=2), *fixes[1:])),
            (segs, (replace(fixes[0], displacement=4), *fixes[1:])),
            (segs, (replace(fixes[0], offset=4), *fixes[1:])),
            (bad_tail, fixes),
        ):
            parsed = (segments, publics, ext, groups, records)
            with (patch.object(pcm, 'parsed_leaf_object', return_value=parsed),
                  patch('verify_c_leaf.parsed_leaf_object', return_value=parsed)):
                try:
                    pcm.bind_pcm_dispatch(name, blob)
                except ValueError:
                    rejected += 1
                else:
                    raise AssertionError(f'{name} accepted a changed table')
    assert rejected == 16
    print(f'PASS: 512 PCM slots, 160 symbolic CODE pointers, {rejected} rejected changes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
