"""Verify optional local OMF packages and reproduce the post-link evidence ledger."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from probe_build import BUILD
from probe_legacy import PINS, ROOT, report, require, sha

sys.path.insert(0, str(ROOT / 'tools'))
from compare_exe import TARGET_SHA256


LEDGER = ROOT / 'tools/data/historical-members.json'
SOS = '284d392503609b21753b74c78d0ca5cee6ecf14694d55a8e9f0c239c5d164aa3'
RR_SOS = '9b6aa90d6e3eee26678bf10c2403ac42ed54aab3a401f60aefaf8427c151b161'
ROLES = {'cache1d': 'Build cache', 'multi': 'Build multiplayer',
         'engine': 'Build engine', 'a': 'Build raster assembly'}


def inputs(args):
    for short, package, role in (
        ('crt', 'lib386/dos/clib3r.lib', 'Watcom runtime and C library'),
        ('graphics', 'lib386/dos/graph.lib', 'Watcom graphics'),
        ('math', 'lib386/math387r.lib', 'Watcom math'),
    ):
        yield short, args.watcom / package, PINS[package], role, 'Watcom 10.0a DOS subset'
    yield 'sos40', args.sos40, SOS, 'HMI audio', 'Corridor 8 SOS40'
    yield 'sosrr', args.rr_sos, RR_SOS, 'HMI audio', 'Redneck Rampage SOS'
    for file, digest in BUILD.items():
        short = Path(file).stem
        yield short, args.objects / file, digest, ROLES[short], 'Witchaven II SRC'


def survey(args):
    reference = args.executable.read_bytes()
    require(sha(reference) == TARGET_SHA256, 'Unknown verification target')
    packages, rows = {}, []
    for key, path, pin, role, origin in inputs(args):
        require(sha(path.read_bytes()) == pin, f'Wrong input {key}')
        selector = '_TEXT' if key == 'crt' else 'CODE'
        result = report(args.rekit, 'omf-candidates', args.executable, path, '--companions',
                        '--segment', selector)
        source, = result['inputs']
        require(source['sha256'] == pin and result['image_sha256'] == TARGET_SHA256, 'Scan input drift')
        packages[key] = dict(origin=origin, file=path.name.lower(), role=role, sha256=pin,
                             selector=selector, counts=source['counts'])
        for match in source['matches']:
            info = match['member']
            placement, = match['placements']
            member = info.get('name', path.name.lower()).replace('\\', '/').split('/')[-1]
            companions = placement['companions']
            status = 'candidate'
            if any(s['status'] in ('different', 'out_of_bounds', 'unexpected_le_fixup') for s in companions):
                status = 'companion-conflict'
            if key == 'graphics' and member in ('transparr', 'wraponr', 'stylwrapr'):
                # The same globals are referenced from the independently linked mode setter.
                setter, = [m for m in source['matches'] if m['member']['name'] == 'setvideor']
                def bindings(pos):
                    return {r['target']['external']: (r['object'], r['inferred_base']) for r in pos['bindings']
                            if 'external' in r['target'] and not r['target']['local']}
                expected = bindings(setter['placements'][0])
                require(any(n in expected and value != expected[n] for n, value in bindings(placement).items()),
                        'Expected graphics binding conflict')
                status = 'symbol-conflict'
            item = dict(package=key, ordinal=info.get('ordinal'), member=member, member_sha256=match['sha256'],
                        address=hex(placement['address']), size=match['segment']['size'],
                        references=len(placement['bindings']), status=status)
            if companions:
                item['companions'] = [
                    dict(name=s['segment']['name'], size=s['segment']['size'], status=s['status'],
                         **(dict(object=s['object'], offset=hex(s['offset'])) if 'offset' in s else {}))
                    for s in companions]
            rows.append(item)
    rows.sort(key=lambda r: (int(r['address'], 16), r['package'], r['member']))
    return dict(target_sha256=TARGET_SHA256, packages=packages, members=rows)


def encode(document):
    head = {k: v for k, v in document.items() if k != 'members'}
    rows = ',\n'.join('    ' + json.dumps(row) for row in document['members'])
    return json.dumps(head, indent=2)[:-2] + ',\n  "members": [\n' + rows + '\n  ]\n}\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('executable', 'rekit', 'watcom', 'objects', 'sos40', 'rr_sos'):
        parser.add_argument(flag, type=Path)
    parser.add_argument('--output', type=Path, help='Create a new report instead of checking the ledger')
    args = parser.parse_args()
    document = survey(args)
    if args.output:
        with args.output.open('x', encoding='utf-8', newline='\n') as out:
            out.write(encode(document))
    else:
        require(document == json.loads(LEDGER.read_bytes()), 'Historical evidence changed')
    print('Evidence only', dict(Counter(r['status'] for r in document['members'])))
