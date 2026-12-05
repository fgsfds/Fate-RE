"""Check the exact native C replacement for the x87 absolute address helper."""
import sys
from pathlib import Path

from verify_c_leaf import parsed_leaf_object


def check(exe, obj):
    segments, publics, _, _, fixups = parsed_leaf_object(obj)
    found = [(segment, offset) for segment, offset, name in publics
             if name == 'fpu_address_absolute_context_']
    if len(found) != 1:
        raise ValueError('Expected one absolute-address C public')
    segment, start = found[0]
    end = min((offset for other, offset, _ in publics
               if other == segment and offset > start),
              default=len(segments[segment]['data']))
    code = segments[segment]['data'][start:end]
    expected = bytes.fromhex('8b1e83c604c3')
    if code != expected or exe[0x8d6ce:0x8d6ce + len(expected)] != expected:
        raise ValueError('Absolute-address C bytes differ')
    if any(f.segment == segment and start <= f.offset < end for f in fixups):
        raise ValueError('Unexpected absolute-address LE fixup')
    print('PASS:6 exact native C bytes; no LE fixups')


if __name__ == '__main__':
    check(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]).read_bytes())
