"""Generate pinned Watcom library bindings from a matching-decomp survey."""
import argparse
import json
from pathlib import Path

from historical_crt import inventory as crt_inventory, selected_ranges, RAW_BIAS
from historical_vendor import PACKAGES, inventory
from research_historical_crt import generate


def positions(rows):
    return {p for row in rows for start, size in selected_ranges(row)
            for p in range(row['address'] + RAW_BIAS + start,
                           row['address'] + RAW_BIAS + start + size)}


def generate_vendor(kind, image, library, survey):
    if kind not in PACKAGES:
        raise ValueError('Unknown historical library')
    excluded = set()
    if kind != 'clib105':
        excluded.update(positions(crt_inventory()))
    if kind in ('math', 'graphics105', 'clib105', 'emu387'):
        excluded.update(positions(inventory('graphics')))
    if kind in ('graphics105', 'clib105', 'emu387'):
        excluded.update(positions(inventory('math')))
    if kind in ('clib105', 'emu387'):
        excluded.update(positions(inventory('graphics105')))
    if kind == 'emu387':
        excluded.update(positions(inventory('clib105')))
    return generate(image, library, survey, library_sha=PACKAGES[kind][1],
                    excluded=excluded, initial=())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=PACKAGES)
    parser.add_argument('reference', type=Path)
    parser.add_argument('library', type=Path)
    parser.add_argument('survey', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = generate_vendor(args.kind, args.reference.read_bytes(), args.library.read_bytes(),
                           json.loads(args.survey.read_text(encoding='utf-8')))
    args.output.write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
