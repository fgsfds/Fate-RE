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
import warnings

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from restoration_build import ROOT, assert_fresh, load_units
from verify_c_leaf import parsed_leaf_object, leaf_public_name, LEAF_CODE_SLICES, LEAF_ENTRY_PREFIXES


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


def read_search_object(path, skip_unsupported=False):
    """Read an object, optionally omitting the unsupported OMF LIDATA case."""
    try:
        return parsed_leaf_object(path.read_bytes())
    except ValueError as error:
        if not skip_unsupported or str(error) != 'LIDATA not supported':
            raise
        warnings.warn(f'Skipping {path}: {error}', stacklevel=2)
        return None


def load_attribution(path, image_digest, build, expected_sha256=None):
    """Accept a pinned marker report for the current inventory."""
    audit = json.loads((ROOT / 'tools/data/watcom-attribution-audit.json').read_bytes())
    data = path.read_bytes()
    report = json.loads(data)
    inventory = (build / 'c.json').read_bytes()
    if (sha256(data).hexdigest() != (expected_sha256 or audit['report_sha256'])
            or report['target_sha256'] != image_digest
            or report['inventory_sha256'] != sha256(inventory).hexdigest()):
        raise ValueError('Attribution report does not match the pinned audit and inventory')
    return report['routines']


def native_ranges(rows, publics, segments, fixups, image):
    """Map measured native intervals to ordinary object coordinates conservatively."""
    entries = {name: (seg, offset) for seg, offset, name in publics}
    ranges = defaultdict(list)
    for row in rows:
        if row['status'] != 'measured':
            continue
        symbol = row['symbol']
        public = leaf_public_name(symbol)
        if public not in entries:
            continue
        seg, offset = entries[public]
        start = LEAF_CODE_SLICES.get(symbol, (public, LEAF_ENTRY_PREFIXES.get(symbol, 0)))[1]
        offset += start
        size = row['bytes']
        data = segments[seg]['data'][offset:offset + size]
        raw = int(row['raw_offset'], 0)
        blocked = {n for f in fixups if f.segment == seg for n in range(f.offset, f.offset + f.width)}
        if (len(data) != size or any(data[i] != image[raw+i] for i in range(size)
                                      if offset+i not in blocked)):
            continue
        inline = {i for a, b in row['inline_offsets'] for i in range(a, b)}
        ranges[seg].append((offset, size, inline))
    return ranges


def marker_native_ranges(ordinary, marked, segments, publics):
    """Measure native instruction ranges from a separately compiled marker object."""
    from compare_watcom_markers import compare

    ranges = defaultdict(list)
    for segment, offset, symbol in publics:
        if not segments[segment] or segments[segment]['cls'] != 'CODE':
            continue
        try:
            size, _, inline = compare(ordinary, marked, symbol)[:3]
        except (ValueError, KeyError) as error:
            warnings.warn(f'Skipping unmeasured public {symbol}: {error}', stacklevel=2)
            continue
        if not 0 <= offset < offset + size <= len(segments[segment]['data']):
            raise ValueError(f'Invalid measured extent for {symbol}')
        if any(not 0 <= a < b <= size for a, b in inline):
            raise ValueError(f'Invalid inline extent for {symbol}')
        ranges[segment].append((offset, size, {i for a, b in inline for i in range(a, b)}))
    return ranges


def find_candidates(image, build, source_patterns, target_patterns, minimum=8, maximum=32,
                    skip_unsupported=False, attribution=None, attribution_sha256=None,
                    marker_directory=None):
    if attribution is not None and marker_directory is not None:
        raise ValueError('Choose an attribution report or marker objects')
    if attribution_sha256 and attribution is None:
        raise ValueError('An attribution digest requires a report')
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference image')
    if not 1 <= minimum <= maximum <= 256:
        raise ValueError('Window sizes must satisfy 1 <= minimum <= maximum <= 256')
    units = [u for u in load_units() if any(fnmatchcase(u.source, p) for p in source_patterns)]
    if not units:
        raise ValueError('No source units match the requested patterns')
    assert_fresh(build, [u.name for u in units])
    index = defaultdict(list)
    by_object = defaultdict(list)
    if attribution is not None:
        for row in load_attribution(attribution, sha256(image).hexdigest(), build, attribution_sha256):
            by_object[row['object']].append(row)
    for unit in units:
        parsed = read_search_object(build / (unit.name + '.obj'), skip_unsupported)
        if parsed is None:
            continue
        segments, publics, _, _, fixups = parsed
        native = (native_ranges(by_object[unit.name + '.obj'], publics, segments, fixups, image)
                  if attribution is not None else None)
        if marker_directory is not None:
            ordinary = (build / (unit.name + '.obj')).read_bytes()
            marked = (marker_directory / (unit.name + '.obj')).read_bytes()
            native = marker_native_ranges(ordinary, marked, segments, publics)
        for segment, item in enumerate(segments):
            if not item or item['cls'] != 'CODE':
                continue
            data = item['data']
            blocked = {n for f in fixups if f.segment == segment for n in range(f.offset, f.offset + f.width)}
            if native is not None:
                allowed = {offset + i for offset, size, inline in native[segment]
                           for i in range(size) if i not in inline}
                blocked.update(i for i in range(len(data)) if i not in allowed)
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
    parser.add_argument('--skip-unsupported', action='store_true',
                        help='Warn and skip objects containing unsupported LIDATA records')
    evidence = parser.add_mutually_exclusive_group()
    evidence.add_argument('--attribution', type=Path,
                          help='Pinned marker report; restrict candidates to measured native bytes')
    evidence.add_argument('--marker-directory', type=Path,
                          help='Separately compiled marker objects named like the ordinary objects')
    parser.add_argument('--attribution-sha256', help='Expected hash for a freshly generated marker report')
    args = parser.parse_args()
    if args.attribution_sha256 and not args.attribution:
        parser.error('--attribution-sha256 requires --attribution')
    rows = find_candidates(args.image.read_bytes(), args.build,
                           args.source or ['runtime/graphics*', 'runtime/*text*', 'runtime/*video*'],
                           args.target or ['src/runtime/graphics_*'], args.min, args.max,
                           args.skip_unsupported, args.attribution, args.attribution_sha256,
                           args.marker_directory)
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
