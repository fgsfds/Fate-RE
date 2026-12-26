"""Verify a source-only string and memory link. Library controls are read after linking."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from check_library import CLIB105, LEGACY
from verify import DEMO, report, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, RADIX_ALPHABET, parsed_leaf_object
from verify_c_suite import GROUPS


CODE = tuple('''
    rtstrcpy rtstrlen rtmemst rtatoi rtitoa rtmemmv rtstric asciiup rtfill
    rtstrupr strfind rttok rtfmove rtmemcpy rtfmemcp rtncpy rtncmp delimmap
    rtltoa rtnicmp rtstrchr
'''.split())
IMAGES = {
    11392: '52b883a041bc3167973ece4bd0f3471ca646557fae3d6248019cd6f394c297b0',
    10832: '29777e18e710280efc094f1069be06d722471c1796da670b1777c3c0b4559e1b',
}
# Physical CLIB3R ordinals in CODE order, then the separate character table.
MEMBERS = {
    LEGACY: (111, 116, 11, 363, 365, 253, 115, 391, 56, 130, 128, 129, 246, 251,
             244, 120, 119, 80, 366, 121, 109, 387),
    CLIB105: (87, 92, 247, 513, 515, 245, 91, 541, 19, 106, 104, 105, 238, 243,
              236, 96, 95, 57, 516, 97, 56, 537),
}
OLDER_ONLY = {'rtatoi', 'rtmemmv', 'rtstric', 'rtstrupr', 'strfind',
              'rtmemcpy', 'rtfmemcp', 'rtltoa', 'rtnicmp', 'rtstrchr'}
ALIASES = {'rtstric': ('_stricmp_', 'strcmpi_'), 'rtstrupr': ('_strupr_',),
           'rtitoa': ('_itoa_',), 'rtltoa': ('_ltoa_',), 'asciiup': ('_toupper_',)}
EXACT_MEMBERS = {'rtstrcpy', 'rtstrlen', 'rttok', 'rtfmove', 'rtncpy', 'rtncmp', 'delimmap'}


def layout(unit):
    """Derive whole demo ranges, including the two private CODE alphabets."""
    if unit == 'rtfill':
        base = FUNCTION_ADDRESSES['__STOSB']
        second = FUNCTION_ADDRESSES['fill_dword_pattern_'] - base
        return base, second + 108, {'__STOSB': 0, '__STOSD': second}
    names = ('_fmemmove_',) if unit == 'rtfmove' else GROUPS[unit][1]
    size = len(RADIX_ALPHABET) if unit in ('rtitoa', 'rtltoa') else 0
    base = LEAVES[names[0]][0] - size
    entries = {}
    for name in names:
        raw, length = LEAVES[name]
        require(raw == base + size, f'Noncontiguous string object {unit}')
        entries[name] = size
        size += length
    return base - 0x25600, size, entries


def checked_match(source):
    match, = source['matches']
    require(not source['skipped'] and len(match['placements']) == 1,
            f"Missing or ambiguous placement for {source['path']}")
    return match


def check_image(stage, rekit, image, *, demo=False, reference=None):
    args = ['--companions', '--with-data-segment', '2', 'CONST2', stage / 'rtctype.obj']
    if not demo:
        args += ['--wlink-map', stage / 'strings.map', '--require-clean-map']
        if reference:
            args += ['--compare-providers', reference]
    proof = report(rekit, 'omf-candidates', image, *(stage / (n + '.obj') for n in CODE), *args)
    if reference:
        graph = proof['provider_comparison']
        require(graph['equal'] and graph['providers'] == graph['external_names'] == 7,
                'Symbol providers differ from demo')
    if not demo:
        link = proof['wlink_map']
        require(not link['unsupported_inputs'] and not link['diagnostics'] and
                (link['supported_placements'], link['public_names'], link['referenced_names']) == (22, 26, 7),
                'Incomplete string link map')
    matches = dict(zip((*CODE, 'rtctype'), map(checked_match, proof['inputs']), strict=True))
    data = {n: DATA_OFFSETS[n] if demo else offset for n, offset in
            (('__IsTable', 0), ('__Bits', 260), ('_nexttok', 268))}
    table = matches['rtctype']
    require(table['segment']['size'] == 257 and table['placements'][0]['offset'] == data['__IsTable']
            and table['publics'] == [dict(name='__IsTable', segment=3, offset=0, local=False)],
            'Incorrect CRT character table')
    code = previous = cursor = 0
    targets, calls, fields = {}, Counter(), Counter()
    for unit in CODE:
        start, size, names = layout(unit)
        require(start >= previous, f'Out-of-order demo object {unit}')
        previous = start + size
        para = unit in ('rtmemst', 'rtfill')
        if para:
            cursor = (cursor + 15) & ~15
        match = matches[unit]
        pos, = match['placements']
        require(match['segment']['size'] == size and match['segment']['attributes'] == (0x69 if para else 0x29)
                and pos['address'] == (start if demo else 0x10000 + cursor)
                and [(p['name'], p['offset']) for p in match['publics']
                     if p['segment'] == 1 and not p['local']] == list(names.items()),
                f'String layout differs for {unit}')
        if unit in ('delimmap', 'rttok'):
            part, = pos['companions']
            symbol, length = ('__Bits', 8) if unit == 'delimmap' else ('_nexttok', 4)
            require(part['object'] == 2 and part['offset'] == data[symbol] and
                    part['segment']['size'] == length, f'Invalid companion for {unit}')
            if demo or unit == 'delimmap':
                require(part['status'] == 'bytes_equal', f'Different initialized DATA in {unit}')
            else:
                require(part['status'] == 'zero_fill_tail' and part['stored_bytes'] == 0 and
                        part['zero_fill_bytes'] == 4, 'Wrong tokenizer continuation state')
        else:
            require(not pos['companions'], f'Unexpected string DATA in {unit}')
        for name, offset in names.items():
            require(name not in targets, 'Duplicate public ' + name)
            targets[name] = pos['offset'] + offset
        cursor += size
        code += size
    for unit in CODE:
        pos, = matches[unit]['placements']
        for binding in pos['bindings']:
            name = binding['target']['external']
            require(binding['target']['local'] == (name in ('_Alphabet', '_nexttok'))
                    and not binding['addend'], f'Incorrect scope or addend for {name}')
            if binding['relative']:
                require(binding['object'] == 1 and binding['offset'] == targets[name], 'Wrong call to ' + name)
                calls[name] += 1
            else:
                expected = (1, pos['offset']) if name == '_Alphabet' else (2, data[name])
                require((binding['object'], binding['offset']) == expected, 'Wrong reference to ' + name)
                fields[name] += 1
    require(calls == Counter(['__STOSB', 'utoa_', '__setbits_', 'memset_', 'ultoa_']) and
            fields == {'_Alphabet': 2, '__IsTable': 2, '__Bits': 3, '_nexttok': 3},
            'Changed string call or relocation set')
    require(code == 1554 and len(targets) == 24, 'Changed string scope')
    return matches, dict(code=code, publics=len(targets), calls=sum(calls.values()), sites=sum(fields.values()))


def check_archive(archive, image, rekit, matches):
    """Compare physical members without extracting them into the build."""
    key = sha256(archive.read_bytes()).hexdigest()
    require(key in MEMBERS, 'Unrecognized Watcom string library')
    *code, table = MEMBERS[key]
    by_ordinal = dict(zip(code, CODE, strict=True))
    result = report(rekit, 'omf-candidates', image, archive, '--companions', '--members',
                    ','.join(map(str, sorted(code))))
    probe, = result['inputs']
    require(probe['sha256'] == key and probe['counts']['compared'] == len(code) and not probe['skipped'],
            'Incomplete historical string comparison')
    data, = report(rekit, 'omf-candidates', image, archive, '--data', '--object', '2',
                   '--segment', 'CONST2', '--members', str(table), '--companions')['inputs']
    found, identical = set(), set()
    for member in [*probe['matches'], checked_match(data)]:
        ordinal = member['member']['ordinal']
        unit = 'rtctype' if ordinal == table else by_ordinal[ordinal]
        require(unit not in found, 'Duplicate member ' + unit)
        found.add(unit)
        source = matches[unit]
        pos, = source['placements']
        compared = {k: v for k, v in pos.items() if k != 'wlink'}
        extra = ALIASES.get(unit, ())
        aliases = [p for p in member['publics'] if p['name'] in extra]
        require(tuple(p['name'] for p in aliases) == extra and all(
            not a['local'] and any(p['segment'] == a['segment'] and p['offset'] == a['offset']
                                   and not p['local'] for p in source['publics']) for a in aliases),
            'Unexpected library aliases for ' + unit)
        require([p for p in member['publics'] if p not in aliases] == source['publics']
                and member['segment'] == source['segment'] and member['literal_bytes'] == source['literal_bytes']
                and member['placements'] == [compared], 'Different layout or fixups for ' + unit)
        if member['sha256'] == source['sha256']:
            identical.add(unit)
    expected = set(matches) - (OLDER_ONLY if key == CLIB105 else set())
    require(found == expected and identical == (EXACT_MEMBERS if key == CLIB105 else set()),
            'Unexpected complete members or OMF identities')
    return dict(code_modules=len(found) - 1, character_table=True, identical_objects=sorted(identical))


def verify(stage, rekit, reference=None, controls=None, libraries=()):
    image = stage / 'strings.exe'
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == IMAGES.get(le['header_offset']) and
            (le['objects'], le['pages'], le['records'], le['unique_sites'], le['cross_page_sites']) ==
            (3, 2, 10, 10, 0), 'Changed string image')
    require(not list(stage.rglob('*.lib')) and not re.search(r'\.lib\(', (stage / 'strings.map').read_text('ascii'), re.I),
            'Unexpected library in the source-only trial')
    if controls:
        for unit in (*CODE, 'rtctype'):
            if unit != 'rtfill':
                obj = unit + '.obj'
                require(parsed_leaf_object((stage / obj).read_bytes()) ==
                        parsed_leaf_object((controls / obj).read_bytes()), 'Changed exact-build object ' + obj)
    if reference:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
    matches, trial = check_image(stage, rekit, image, reference=reference)
    result = dict(sha256=le['sha256'], trial=trial)
    if reference:
        _, demo = check_image(stage, rekit, reference, demo=True)
        require(demo == trial, 'Different contributions in the demo')
        result['demo'] = demo
    for path in libraries:
        key = sha256(path.read_bytes()).hexdigest()
        result[key] = check_archive(path, image, rekit, matches)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path)
    parser.add_argument('--compare-clib', type=Path, action='append', default=[])
    parser.add_argument('--repeat', type=Path)
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls, args.compare_clib)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require(all(result[k] == v for k, v in other.items()), 'Changed repeated link')
        for unit in (*CODE, 'rtctype', 'strstart'):
            obj = unit + '.obj'
            require((args.stage / obj).read_bytes() == (args.repeat / obj).read_bytes(), 'Changed object ' + obj)
    print(json.dumps(result, indent=2))
