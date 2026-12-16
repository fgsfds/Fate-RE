"""Find candidate instruction spans shared by compiled C and retained assembly.

Matches are byte-level research leads. Review register meaning, control flow and
ownership before registering a placement with the normal exact-image verifier.
"""
import argparse
from collections import defaultdict
from fnmatch import fnmatchcase
from hashlib import sha256
import json
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from restoration_build import ROOT, assert_fresh, load_units
from verify_c_leaf import parsed_leaf_object


def instruction_windows(data, blocked, minimum=8, maximum=32):
    """Yield instruction-aligned, relocation-free straight-line byte windows."""
    disassembler = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = list(disassembler.disasm(data, 0))
    for index, first in enumerate(instructions):
        end = first.address
        for position in range(index, len(instructions)):
            ins = instructions[position]
            if (ins.address != end
                    or ins.mnemonic.startswith(('j', 'call', 'ret', 'loop', 'enter', 'leave'))):
                break
            end = ins.address + ins.size
            if end - first.address > maximum or any(i in blocked for i in range(first.address, end)):
                break
            if end - first.address >= minimum:
                yield first.address, end, data[first.address:end]


def find_candidates(image, build, source_patterns, target_patterns, minimum=8, maximum=32):
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference image')
    if not 1 <= minimum <= maximum <= 256:
        raise ValueError('Window sizes must satisfy 1 <= minimum <= maximum <= 256')
    units = [u for u in load_units() if any(fnmatchcase(u.source, p) for p in source_patterns)]
    if not units:
        raise ValueError('No source units match the requested patterns')
    assert_fresh(build, [u.name for u in units])
    index = defaultdict(list)
    for unit in units:
        segments, publics, _, _, fixups = parsed_leaf_object((build / (unit.name + '.obj')).read_bytes())
        for segment, item in enumerate(segments):
            if not item or item['cls'] != 'CODE':
                continue
            data = item['data']
            blocked = {n for f in fixups if f.segment == segment for n in range(f.offset, f.offset + f.width)}
            entries = sorted((off, name) for seg, off, name in publics if seg == segment)
            for start, end, chunk in instruction_windows(data, blocked, minimum, maximum):
                owner = next(((off, name) for off, name in reversed(entries) if off <= start), None)
                if owner is None or any(start < off < end for off, _ in entries):
                    continue
                index[chunk].append((unit.name, owner[1], start - owner[0]))
    # CODE file offsets are loaded addresses plus the pinned image's header delta.
    pointers = read_le_fixups(image)['pointers']
    blocked_raw = {n + 0x25600 for p in pointers for n in range(p, p + 4)}
    inventory = json.loads((ROOT / 'tools/data/matching-assembly.json').read_text(encoding='utf-8'))
    if inventory['target_sha256'] != TARGET_SHA256:
        raise ValueError('Assembly inventory belongs to another image')
    found = []
    for row in inventory['spans']:
        if not any(fnmatchcase(row['source'], p) for p in target_patterns):
            continue
        raw = int(row['raw_offset'], 0)
        data = image[raw:raw + row['bytes']]
        if sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Assembly span digest differs')
        blocked = {p - raw for p in blocked_raw if raw <= p < raw + len(data)}
        for start, end, chunk in instruction_windows(data, blocked, minimum, maximum):
            if chunk in index:
                for obj, public, offset in index[chunk]:
                    found.append(dict(target=row['symbol'], raw_offset=hex(raw + start),
                                      bytes=end - start, object=obj, public=public,
                                      public_offset=offset))
    # Prefer longer windows and one source for each nonoverlapping target range.
    chosen, occupied = [], set()
    for row in sorted(found, key=lambda r: (-r['bytes'], int(r['raw_offset'], 0), r['object'], r['public'])):
        start = int(row['raw_offset'], 0)
        sites = set(range(start, start + row['bytes']))
        if not sites & occupied:
            chosen.append(row)
            occupied.update(sites)
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('build', type=Path)
    parser.add_argument('--source', action='append', help='Unit source glob without .c')
    parser.add_argument('--target', action='append', help='Assembly inventory source glob')
    parser.add_argument('--min', type=int, default=8)
    parser.add_argument('--max', type=int, default=32)
    args = parser.parse_args()
    rows = find_candidates(args.image.read_bytes(), args.build,
                           args.source or ['runtime/graphics*', 'runtime/*text*', 'runtime/*video*'],
                           args.target or ['src/runtime/graphics_*'], args.min, args.max)
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
