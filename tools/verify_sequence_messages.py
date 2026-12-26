"""Verify the compiler-owned diagnostic block and its independent CODE consumers."""
from collections import Counter
from pathlib import Path
import argparse

from le_fixups import read_le_fixups
from verify_animation_defaults import verify_scalars
from verify_c_leaf import DATA_OFFSETS, parsed_leaf_object

DS = 0x108
RAW = 0x9b600 + DS
SIZE = 384

# Keep consumer identity independent of PUBDEF order. The existing CODE
# verifiers establish the target of each named external in the original.
CONSUMERS = {
    'sprmake': ('_sprite_event_overflow_text', '_record_icon_error', '_record_type_error'),
    'panreg': ('_pan_overflow',),
    'startseq': ('_start_sequence_overflow_text',),
    'playproj': ('_player_projectile_overflow',),
    'actshot': ('_actor_projectile_overflow',),
    'add': ('_listed_sprite_overflow_text',),
    'floatnew': ('_float_sprite_overflow',),
    'telterm': ('_terminal_table_error',),
}
PUBLICS = [(name, DATA_OFFSETS[name] - DS) for names in CONSUMERS.values() for name in names]


def verify(exe, blob):
    result = verify_scalars(exe, blob, RAW, DS, SIZE, PUBLICS)
    expected = Counter(0x80000 + DATA_OFFSETS[name] for name, _ in PUBLICS)
    seen = Counter(value for value in read_le_fixups(exe)['pointers'].values()
                   if 0x80000 + DS <= value < 0x80000 + DS + SIZE)
    if expected != seen:
        raise ValueError('Expected exactly one reference to each diagnostic start')
    return result


def check_consumer(unit, blob, *, consumers=CONSUMERS):
    segments, _, externals, groups, fixups = parsed_leaf_object(blob)
    names = dict(PUBLICS)
    seen = []
    for fix in fixups:
        if fix.target[0] != 2:
            continue
        if not 0 < fix.target[1] < len(externals):
            raise ValueError('Invalid diagnostic external index')
        name = externals[fix.target[1]]
        if name not in names:
            continue
        segment = segments[fix.segment]
        if (segment['cls'] != 'CODE' or fix.relative or fix.location != 9 or fix.width != 4
                or fix.frame[0] != 1 or fix.frame[1] not in groups or fix.displacement
                or segment['data'][fix.offset:fix.offset + 4] != bytes(4)):
            raise ValueError(f'Invalid {unit} diagnostic binding for {name}')
        seen.append(name)
    if tuple(seen) != consumers[unit]:
        raise ValueError(f'Unexpected diagnostic providers for {unit}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    verify(args.exe.read_bytes(), (args.build/'seqtexts.obj').read_bytes())
    for unit in CONSUMERS:
        check_consumer(unit, (args.build/(unit + '.obj')).read_bytes())
    print('PASS: ten aligned diagnostics, 384 initialized bytes, nine code objects and ten LE targets')
