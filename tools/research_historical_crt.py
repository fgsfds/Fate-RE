"""Generate checked bindings for authentic Watcom CRT CODE, outside the build.

The survey is produced by matching-decomp's omf-candidates command. The
reference is used only to verify complete member placement during research.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from build_object_images import read_inventory
from compare_exe import TARGET_SHA256
from historical_crt import LIB_SHA256, RAW_BIAS, CODE_BASE
from match_objects import read_object
from omf_fixups import read_fixups
from omf_metaware import extended_records, record_features

INITIAL = ('cstrt386', 'intxa386', 'spawn386', 'hook387', 'io386')


def digest(data):
    return sha256(data).hexdigest()


def runs(positions, base):
    result = []
    for pos in sorted(positions):
        if result and base + result[-1][0] + result[-1][1] == pos:
            result[-1][1] += 1
        else:
            result.append([pos - base, 1])
    return result


def generate(image, library, survey, *, library_sha=LIB_SHA256, excluded=(), initial=INITIAL):
    if digest(image) != TARGET_SHA256 or digest(library) != library_sha:
        raise ValueError('Unexpected reference or runtime archive')
    assembly = read_inventory('matching-assembly')
    covered = set()
    for row in assembly:
        start = int(row['raw_offset'], 16)
        covered.update(range(start, start + row['bytes']))
    covered.difference_update(excluded)
    candidates = []
    for match in survey['inputs'][0]['matches']:
        if len(match['placements']) != 1 or match['segment']['class'].upper() != 'CODE':
            continue
        placement = match['placements'][0]
        address = placement['address']
        raw = address + RAW_BIAS
        size = match['segment']['size']
        positions = covered.intersection(range(raw, raw + size))
        if not positions:
            continue
        info = match['member']
        member = library[info['offset']:info['offset'] + info['size']]
        metaware, iterated = record_features(member)
        segments, publics = read_object(extended_records(member) if metaware else member)
        segment = match['segment']['segment']
        code = bytearray(segments[segment]['data'])
        if segments[segment]['cls'] != 'CODE' or len(code) != size:
            raise ValueError('Unexpected runtime segment')
        bindings = {b['site']: b for b in placement['bindings']}
        fixups = []
        for fix in read_fixups(member, metaware=metaware, allow_unfixed_lidata=iterated):
            if fix.segment != segment:
                continue
            binding = bindings.pop(fix.offset)
            if (fix.width != 4 or fix.location != 9 or fix.relative != binding['relative']
                    or binding['object'] not in (1, 2) or (fix.relative and binding['object'] != 1)):
                raise ValueError('Unsupported runtime fixup')
            original = struct.unpack_from('<I', code, fix.offset)[0]
            fixups.append(dict(site=fix.offset, relative=fix.relative, frame=list(fix.frame),
                               target=list(fix.target), displacement=fix.displacement,
                               original=original, object=binding['object'], offset=binding['offset']))
            value = binding['offset']
            if fix.relative:
                value -= address - CODE_BASE + fix.offset + 4
            struct.pack_into('<I', code, fix.offset, value & 0xffffffff)
        if bindings or code != image[raw:raw + size]:
            raise ValueError(f"Runtime CODE does not match: {info['name']}")
        owners = sorted([int(r['raw_offset'], 16), r['bytes']] for r in assembly
                        if int(r['raw_offset'], 16) < raw + size
                        and int(r['raw_offset'], 16) + r['bytes'] > raw)
        row = dict(name=info['name'], member_offset=info['offset'], member_size=info['size'],
                   sha256=digest(member), address=address, size=size,
                   publics=[list(p) for p in publics], fixups=fixups, owners=owners)
        if metaware:
            row['metaware'] = True
        if iterated:
            row['unfixed_lidata'] = True
        if segment != 1:
            row['code_segment'] = segment
        candidates.append((row, positions))

    def priority(item):
        row, positions = item
        name = row['name']
        return (0, initial.index(name)) if name in initial else (1, -len(positions), name, row['address'])

    used, rows = set(), []
    for row, positions in sorted(candidates, key=priority):
        available = positions - used
        if not available:
            continue
        raw = row['address'] + RAW_BIAS
        selected = runs(available, raw)
        if selected != [[0, row['size']]]:
            row['slices'] = selected
        rows.append(row)
        used.update(available)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('library', type=Path)
    parser.add_argument('survey', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = generate(args.reference.read_bytes(), args.library.read_bytes(),
                    json.loads(args.survey.read_text(encoding='utf-8')))
    args.output.write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
