"""Compile the startup initializer, link with typed storage and check every OMF fixup."""
import argparse
from collections import Counter
from pathlib import Path
import shutil

from probe_legacy import ROOT, report, require, run_dos, sha, stage


def build(watcom):
    d = stage(watcom)
    shutil.copyfile(ROOT / 'src/fate/initialize_board_actors.c', d / 'actinit.c')
    shutil.copyfile(ROOT / 'experiments/startup_host.c', d / 'host.c')
    shutil.copyfile(d / 'host.c', d / 'records.c')
    commands = ['@echo off', 'set WATCOM=C:']
    for name in ('actinit', 'host', 'records'):
        flags = '/dRECORDS' if name == 'records' else ''
        commands += [f'wcc386 {name}.c /4r /s /or /bt=dos {flags} /fo={name}.obj > {name}.log',
                     'if errorlevel 1 goto end']
    for name, order in (('startup', 'actinit,records,host'), ('swapped', 'host,records,actinit')):
        (d / (name + '.lnk')).write_text(
            f'system dos4g\noption map={name}.map\nname {name}.exe\nlibpath .\nfile {order}\n',
            encoding='ascii')
        commands += [f'wlink @{name}.lnk > {name}.log', 'if errorlevel 1 goto end']
    run_dos(d, commands)
    return d


def initializer(scan):
    """Return the compiler fields without consulting a placement or fixup inventory."""
    source = scan['inputs'][0]
    match, = source['matches']
    placement, = match['placements']
    require(match['segment']['size'] == 32303 and match['literal_bytes'] == 21987,
            'Wrong startup initializer size or literal coverage')
    bases, fields = {}, {}
    for row in placement['bindings']:
        target = row['target']
        require(not row['relative'] and row['object'] == 2 and not target['local'],
                'Unexpected initializer reference')
        name, site, base = target['external'], row['site'], row['inferred_base']
        require(bases.setdefault(name, base) == base and site not in fields,
                'Inconsistent or repeated initializer field')
        fields[site] = name, row['addend'], row['offset']
    require(len(fields) == 2579 and len(bases) == 13, 'Incomplete startup references')
    return placement['address'], fields, bases


def linked(d, rekit, name):
    image = d / (name + '.exe')
    files = [d / (unit + '.obj') for unit in ('actinit', 'host', 'records')]
    scan = report(rekit, 'omf-candidates', image, *files, '--peer-companions', '--fold-case',
                  '--wlink-map', d / (name + '.map'), '--require-clean-map')
    proof, shared = scan['wlink_map'], scan['correlations']
    require(proof['supported_placements'] == 3 and proof['public_names'] == 16 and
            proof['referenced_names'] == 15 and not proof['unsupported_inputs'] and
            not proof['diagnostics'], 'Incomplete independent map proof')
    require(shared['shared_symbols'] == 15 and not shared['conflicts'] and
            not shared['competing_starts'], 'Competing names or placements')
    address, fields, bases = initializer(scan)
    providers, extents = {}, []
    for source, path in zip(scan['inputs'], files, strict=True):
        require(source['sha256'] == sha(path.read_bytes()), 'Unexpected object input')
        match, = source['matches']
        position, = match['placements']
        require(position['wlink']['supported'], 'WLINK rejected a placement')
        if path == files[0]:
            require(not position['companions'], 'Unexpected initializer storage')
            continue
        storage, = position['companions']
        require(storage['status'] == 'virtual_reservation' and storage['object'] == 2 and
                storage['segment']['class'] == 'BSS', 'Unexpected storage class')
        start = storage['offset']
        extents.append((start, start + storage['segment']['size']))
        evidence = {r['public'] for r in storage['peer_evidence'] if r['input'] == 1}
        for public in match['publics']:
            if public['segment'] != storage['segment']['segment']:
                continue
            symbol = public['name']
            require(symbol in evidence and symbol not in providers and
                    public['offset'] < storage['segment']['size'], 'Unproven array provider')
            providers[symbol] = start + public['offset']
    left, right = sorted(extents)
    require(left[1] <= right[0] and sum(b - a for a, b in extents) == 32064 and
            providers == bases, 'Wrong startup storage layout')
    print(f'{name}: {address:#x}, {len(fields)} verified fields, {len(bases)} arrays, 32064 BSS bytes')
    return address, fields, bases


def compare(first, second):
    require(first.keys() == second.keys(), 'Operand sites changed')
    delta = Counter()
    for site, (symbol, addend, value) in first.items():
        other, after, moved = second[site]
        require((symbol, addend) == (other, after), 'Reference target or addend changed')
        delta[moved - value] += 1
    return delta


def verify(d, rekit, reference=None):
    entry, fields, bases = linked(d, rekit, 'startup')
    moved, other, _ = linked(d, rekit, 'swapped')
    shifts = compare(fields, other)
    require(entry != moved and 0 not in shifts and len(shifts) == 2,
            'Expected every address to move with one of the two provider units')
    print('Swapped operand deltas:', sorted(shifts.items()))
    if reference is None:
        return
    # The comparison image is available only after both ordinary links and their checks.
    expected = '61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f'
    original = report(rekit, 'omf-candidates', reference, d / 'actinit.obj')
    require(original['image_sha256'] == expected, 'Wrong comparison image')
    addr, original_fields, symbols = initializer(original)
    require(addr == 0x1e91a, 'Wrong original initializer location')
    compare(fields, original_fields)
    gaps = {symbols[key] - base for key, base in bases.items()}
    print(f'Original at {addr:#x}: same literals, sites, symbols and addends. '
          f'{len(gaps)} distinct array base differences.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('watcom', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    verify(build(args.watcom), args.rekit, args.reference)
