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
                    if trimmed and start + trimmed[-1][0] + trimmed[-1][1] == left:
                        trimmed[-1][1] += right - left
                    else:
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
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--vendor', help='Synchronize one historical vendor inventory')
    scope.add_argument('--all', action='store_true', help='Synchronize CRT and all vendor inventories')
    args = parser.parse_args()
    from historical_vendor import PACKAGES
    if args.vendor and args.vendor not in PACKAGES:
        parser.error('Unknown historical vendor')
    vendors = list(PACKAGES) if args.all else ([args.vendor] if args.vendor else [])
    paths = ([DATA] if args.all or not args.vendor else []) + [
        DATA.parent / f'historical-{kind}-bindings.json' for kind in vendors]
    assembly = read_inventory('matching-assembly')
    changed = []
    for path in paths:
        rows = json.loads(path.read_text(encoding='utf-8'))
        updated = sync_owners(rows, assembly)
        if rows != updated:
            changed.append((path, updated))
    if not changed:
        print('Historical ownership is current')
    elif args.write:
        for path, updated in changed:
            path.write_text(json.dumps(updated, indent=2) + '\n', encoding='utf-8', newline='\r\n')
            print(f'Historical ownership updated: {path.name}')
    else:
        parser.exit(1, 'Historical ownership differs: ' + ', '.join(p.name for p, _ in changed)
                    + '; review with --write\n')


if __name__ == '__main__':
    main()
