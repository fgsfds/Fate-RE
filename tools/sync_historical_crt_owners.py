"""Synchronize historical runtime ownership with the verified assembly inventory."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from build_object_images import read_inventory
from historical_crt import RAW_BIAS, selected_ranges

DATA = Path(__file__).resolve().parent / 'data/historical-crt-bindings.json'


def sync_owners(rows, assembly):
    """Refresh owners and trim historical selections that have moved to C."""
    spans = sorted((int(r['raw_offset'], 16), r['bytes']) for r in assembly)
    if any(n <= 0 for _, n in spans) or any(a + n > b for (a, n), (b, _) in zip(spans, spans[1:])):
        raise ValueError('Invalid or overlapping assembly spans')
    result = deepcopy(rows)
    for row in result:
        start = row['address'] + RAW_BIAS
        end = start + row['size']
        owners = [[a, n] for a, n in spans if a < end and a + n > start]
        selected = selected_ranges(row)
        trimmed = []
        for offset, size in selected:
            lo, hi = start + offset, start + offset + size
            for a, n in owners:
                left, right = max(lo, a), min(hi, a + n)
                if left < right:
                    trimmed.append([left - start, right - left])
        if not trimmed:
            raise ValueError(f"Historical member has no remaining selection: {row['name']}")
        row['owners'] = owners
        if sum(n for _, n in trimmed) != sum(n for _, n in selected):
            row['slices'] = trimmed
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='write the synchronized inventory')
    args = parser.parse_args()
    rows = json.loads(DATA.read_text(encoding='utf-8'))
    updated = sync_owners(rows, read_inventory('matching-assembly'))
    if rows == updated:
        print('Historical ownership is current')
    elif args.write:
        DATA.write_text(json.dumps(updated, indent=2) + '\n', encoding='utf-8', newline='\r\n')
        print('Historical ownership updated')
    else:
        parser.exit(1, 'Historical ownership differs; review with --write\n')


if __name__ == '__main__':
    main()
