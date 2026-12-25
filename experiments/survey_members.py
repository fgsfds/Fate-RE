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


def dispatch_table(segment, placement):
    """Verify all table entries, including the variant with contiguous LEDATA."""
    offset, size = 1, 1024
    first = offset + size
    entries = [b for b in placement['bindings'] if offset <= b['site'] < first]
    require(entries and all(b['site'] == offset + 4 * i and b['object'] == 1 and not b['relative']
                            and b['target'].get('segment') == segment['segment']
                            and b['inferred_base'] == placement['offset']
                            and first <= b['addend'] < segment['size'] - 1
                            for i, b in enumerate(entries)), 'Unexpected SOS dispatch target')
    require(len({b['addend'] for b in entries}) == len(entries), 'Duplicate SOS dispatch target')
    result = dict(offset=offset, size=size, entries=len(entries))
    if 'lidata_overlays' in segment:
        table, = segment['lidata_overlays']
        writes = table['writes']
        require(table['offset'] == offset and table['size'] == size and len(writes) == len(entries)
                and all(w['offset'] == b['site'] and w['size'] == 4 for w, b in zip(writes, entries)),
                'Unexpected SOS dispatch writes')
        result['overlay'] = True
    return result


def interrupt_members(args, paths, packages, rows):
    """Keep the ordinary scan intact. Only two complete short members have independent evidence."""
    options = ('--segment', '_TEXT', '--min-literal-bytes', '2')
    scan = report(args.rekit, 'omf-candidates', args.executable, paths['crt'], paths['multi'],
                  *options, '--peer-code', '--peer-code-brackets')
    check = report(args.rekit, 'omf-candidates', args.executable, paths['crt'], *options, '--companions')
    archive, network = scan['inputs']
    control, = check['inputs']
    require(scan['image_sha256'] == check['image_sha256'] == TARGET_SHA256 and
            archive['sha256'] == control['sha256'] == packages['crt']['sha256'] and
            network['sha256'] == packages['multi']['sha256'], 'Changed interrupt provider inputs')
    candidates = {m['member']['ordinal']: m for m in archive['matches'] if 'peer_code' in m}
    require(scan['peer_code']['narrowed'] == 2 and set(candidates) == {270, 271},
            'Changed interrupt provider candidates')
    neighbors = {r['ordinal']: r for r in rows if r['package'] == 'crt' and r['status'] == 'candidate'}
    for ordinal, match in candidates.items():
        member = match['member']['name']
        position, = match['placements']
        proof = match['peer_code']
        before, after = proof['brackets']
        for witness in (before, after):
            row = neighbors[witness['member']]
            require(witness['input'] == 1 and witness['sha256'] == row['member_sha256'] and
                    witness['offset'] + 0x10000 == int(row['address'], 16) and witness['size'] == row['size'],
                    'Changed adjacent CRT provider')
        require(before['offset'] + before['size'] == position['offset'] == after['offset'] - 2 and
                match['segment']['size'] == match['literal_bytes'] == 2, 'Incomplete interrupt member')
        calls = proof['evidence']
        require([e['caller'] for e in calls] == ['comon_', 'comoff_'] and
                all(e['input'] == 2 and e['public'] == '_' + member + '_' and e['public_offset'] == 0
                    and e['inferred_base'] == position['offset'] for e in calls), 'Unexpected serial callers')
        original, = [m for m in control['matches'] if m['member']['ordinal'] == ordinal]
        require(original['sha256'] == match['sha256'] and
                original['placements'] == [dict(p, companions=[]) for p in [position, *proof['rejected']]],
                'Unexpected companion or alternate interrupt placement')
        yield dict(package='crt', ordinal=ordinal, member=member, member_sha256=match['sha256'],
                   address=hex(position['address']), size=2, references=0, status='candidate',
                   callers={e['caller']: hex(e['site']) for e in calls}, caller_package='multi',
                   neighbors=[before['member'], after['member']],
                   rejected_addresses=[hex(p['address']) for p in proof['rejected']])


def survey(args):
    reference = args.executable.read_bytes()
    require(sha(reference) == TARGET_SHA256, 'Unknown verification target')
    packages, rows, paths = {}, [], {}
    for key, path, pin, role, origin in inputs(args):
        require(sha(path.read_bytes()) == pin, f'Wrong input {key}')
        paths[key] = path
        selector = '_TEXT' if key == 'crt' else 'CODE'
        # The SOS assembler initializes a zero table before emitting its entries.
        options = ['--lidata-overlays'] if key in ('sos40', 'sosrr') else []
        result = report(args.rekit, 'omf-candidates', args.executable, path, '--companions',
                        '--segment', selector, *options)
        require(not options or result.get('lidata_overlays'), 'Missing LIDATA overlay evidence')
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
            if options and member.lower() in ('mixmix.asm', 'mixxfer.asm'):
                item['dispatch_table'] = dispatch_table(match['segment'], placement)
            else:
                require('lidata_overlays' not in match['segment'], 'Unexpected LIDATA overlay')
            if companions:
                item['companions'] = [
                    dict(name=s['segment']['name'], size=s['segment']['size'], status=s['status'],
                         **(dict(object=s['object'], offset=hex(s['offset'])) if 'offset' in s else {}))
                    for s in companions]
            rows.append(item)
    rows.extend(interrupt_members(args, paths, packages, rows))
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
