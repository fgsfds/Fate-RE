"""Verify two complete PCM modules after the isolated WMAKE build."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re

from check_library import Archive, CLIB105, batch_scopes, check_units, compare_archive
from verify import DEMO, report, require


# CODE length, publics, absolute and relative bindings and demo placement.
UNITS = {
    'pcminput': (8000, 129, 608, 0, 0x6bdb9),
    'pcmaudio': (2408, 33, 32, 0, 0x6dcfd),
}
CRT = ('cstrt386', 'cmain386', 'inirt386', 'seg386', 'crwd386', 'stack386',
       'cinit', '___argc', 'exit', 'amblksiz')
PCM = Archive('pcm', UNITS, CRT, {'pcmhost.obj': (27, 0x10010)}, (3, 163, 168))
EXPECTED = 'e1e432fce8d17f0758b8e0464448aef886a54f50426eb7ae93a85b65f62137ea'
SOS_EXPECTED = '6604948ce1c04f6a4a5ad94e02a2a24bb8f3344e3ad34ca635bdc96bdb32448c'


def check_bindings(unit, position, demo):
    fields = position['bindings']
    count = UNITS[unit][1] - 1
    slots, state = fields[:count], fields[count:]
    require([b['site'] for b in slots] == list(range(0, count * 4, 4)),
            f'{unit} dispatch slot order')
    require(all(b['object'] == 1 and b['addend'] == 0 for b in slots) and
            slots[0]['offset'] == position['offset'] + 1024 and
            [b['offset'] for b in slots] == sorted({b['offset'] for b in slots}) and
            slots[-1]['offset'] < position['offset'] + UNITS[unit][0],
            f'{unit} function pointers must point inside the same CODE module')
    require(all(b['object'] == 2 and b['site'] >= 1024 for b in state),
            f'{unit} state must refer to DATA')
    if unit == 'pcminput':
        require({b['target']['external'] for b in state} == {
            '_pcm_sample_end', '_pcm_mix_end', '_pcm_left_gain', '_pcm_right_gain',
            '_pcm_fractional_step', '_pcm_source_step'}, 'Mixer state providers')


def check_image(rekit, image, expected):
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == expected and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'])
            == (11392, 2, 4, 692, 692), f'Unexpected {image.name} or LE layout')
    return le


def check_sos(stage, rekit):
    """Verify the original library link and independently match the restored C inside it."""
    image, archive = stage / 'pcmsos.exe', stage / 'sosw1cr.lib'
    le = check_image(rekit, image, SOS_EXPECTED)
    ledger = json.loads((Path(__file__).parents[2] / 'tools/data/historical-members.json').read_bytes())
    pin = sha256(archive.read_bytes()).hexdigest()
    package, = [k for k in ('sos40', 'sosrr') if ledger['packages'][k]['sha256'] == pin]
    expected = {r['member_sha256']: r for r in ledger['members']
                if r['package'] == package and r['status'] == 'candidate' and 'dispatch_table' in r}
    link_map = image.with_suffix('.map')
    selected = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)', link_map.read_text('ascii'), re.I | re.M)
    require(tuple(selected) == CRT, 'SOS comparison changed CRT providers')
    info = report(rekit, 'omf-candidates', image, archive, stage / 'pcmhost.obj', '--lidata-overlays',
                  '--wlink-map', link_map, '--wlink-aliases', image.with_suffix('.rsp'), '--require-clean-map')
    proof = info['wlink_map']
    require(info['lidata_overlays'] and not proof['diagnostics'] and not proof['unsupported_inputs']
            and (proof['supported_placements'], proof['public_names'], proof['referenced_names']) == (3, 9, 8)
            and len(proof['aliases']) == 8 and all(a['verified'] for a in proof['aliases']),
            'Incomplete SOS map or aliases')
    vendor, host = info['inputs']
    require(vendor['sha256'] == pin and len(expected) == 2
            and {m['sha256'] for m in vendor['matches']} == expected.keys(), 'SOS member selection')
    caller, = host['matches']
    start, = caller['placements']
    require(start['address'] == 0x10010 and start['wlink']['supported'], 'SOS host placement')
    # The C symbols belong to the separate source link, so compare them here without a vendor map.
    restored, = report(rekit, 'omf-candidates', image, stage / 'pcm.lib')['inputs']
    raw = image.read_bytes()
    page = le['layout']['data_pages_offset']
    prior = None
    total = 0
    members = sorted(vendor['matches'], key=lambda m: m['placements'][0]['address'])
    for unit, m, c in zip(UNITS, members, restored['matches'], strict=True):
        row = expected[m['sha256']]
        original, = m['placements']
        pos, = c['placements']
        size, _, fields, _, address = UNITS[unit]
        require(PureWindowsPath(c['member']['name']).stem.lower() == unit and
                (c['segment']['size'], pos['address']) == (size, original['address'] + 1)
                and original['wlink']['supported'] and int(row['address'], 0) == address - 1
                and m['segment']['size'] == row['size'] == size + 2
                and bool(m['segment'].get('lidata_overlays')) == row['dispatch_table'].get('overlay', False),
                f'{unit} original lock markers or member layout')
        check_bindings(unit, pos, False)
        def targets(placement, delta):
            return [(b['site'] + delta, b['object'], b['offset'], b['relative']) for b in placement['bindings']]
        require(len(pos['bindings']) == fields == row['references'] and targets(pos, 1) == targets(original, 0),
                f'{unit} source and original relocation targets')
        begin = page + original['offset']
        require(raw[begin] == raw[begin + size + 1] == 0xc3 and original['offset'] % 4 == 0,
                f'{unit} marker or alignment')
        if prior is not None:
            require(raw[prior:begin] == bytes(2) and begin - prior == 2, 'Unexpected SOS member gap')
        prior = begin + size + 2
        total += fields
    return dict(package=package, sha256=le['sha256'], shared_sites=total)


def verify(stage, rekit, reference=None, controls=None):
    image = stage / 'pcm.exe'
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == CLIB105,
            'Unknown PCM runtime')
    le = check_image(rekit, image, EXPECTED)
    scopes = batch_scopes(rekit, stage / 'pcm.lib', UNITS, controls)
    code = check_units(PCM, rekit, stage, image, scopes=scopes, check_bindings=check_bindings)
    require(code == {'pcminput': 0x1002b, 'pcmaudio': 0x11f6b}, 'Native mixer order or alignment')
    result = dict(sha256=EXPECTED, records=le['records'], code=code)
    if any((stage / name).exists() for name in ('pcmsos.exe', 'pcmsos.map', 'sosw1cr.lib', 'pcmsos.rsp')):
        result['sos'] = check_sos(stage, rekit)
    if reference is not None:
        require(sha256(reference.read_bytes()).hexdigest() == DEMO, 'Unknown reference')
        result['demo'] = check_units(PCM, rekit, stage, reference, demo=True, check_bindings=check_bindings)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--controls', type=Path, help='Exact build with both mixer objects')
    parser.add_argument('--repeat', type=Path, help='Second clean WMAKE stage')
    args = parser.parse_args()
    result = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(args.stage.resolve() != args.repeat.resolve(), 'Use a second stage')
        other = verify(args.repeat, args.rekit, controls=args.controls)
        require(result['code'] == other['code'], 'Repeated link changed the mixer placements')
        require(result.get('sos') == other.get('sos'), 'Repeated SOS comparison changed')
        result['archive'] = compare_archive(args.rekit, args.stage, args.repeat, 'pcm.lib')
    print(json.dumps(result, indent=2))
