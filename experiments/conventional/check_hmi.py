"""Check complete audio modules, their WLINK providers and initialized storage."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re

from check_library import CLIB105, LEGACY, batch_scopes, compare_archive
from check_storage import data_scopes, signature
from verify import DEMO, report, require


# Physical library order. CODE bytes, publics, absolute fields, relative fields, demo address.
UNITS = {
    'timercb': (1858, 11, 75, 20, 0x60b2b),
    'hmictrl': (195, 4, 4, 3, 0x61768),
    'drvinit': (2415, 12, 16, 41, 0x6182b),
    'audstart': (650, 5, 3, 1, 0x6219f),
    'audctrl': (1646, 16, 14, 0, 0x62429),
    'hmilock': (1806, 4, 120, 40, 0x657ed),
    'hmiimage': (722, 4, 16, 14, 0x65efb),
    'hmiwork': (276, 6, 6, 4, 0x661cd),
    'hmicaps': (175, 3, 1, 1, 0x662e1),
    'hmindet': (3193, 10, 177, 67, 0x6b0ea),
    'hmierr': (84, 3, 1, 0, 0x6bd63),
}
# Size, native address, demo address. The timer vector code is split in the demo.
DATA = {'timstate': (8252, 0x20280, 0x944f8), 'hmidata': (1384, 0x222bc, 0x96534)}
LITERALS = {'hmiimage': (11, 0x20004, 0x81e80), 'hmindet': (11, 0x20010, 0x81ef0),
            'hmidata': (562, 0x2001c, 0x81c4c)}
CRT = ('strcpy', 'set386', 'fmemcpy', 'memcpy', 'strcat', 'open', 'read', 'lseek', 'close',
       'nmalloc', 'nfree', 'getenv', 'cstrt386', '__stos', 'isatt', 'seterrno', 'dosret',
       'umaskval', 'iomode', 'iob', '_clse', 'memalloc', 'grownear', 'nmemneed', 'heapmod',
       'environ', 'strnicmp', 'cmain386', 'inirt386', 'seg386', 'crwd386', 'errno', 'stinit',
       'minreal', 'heapen', 'sbrk386', 'amblksiz', 'setenvp', 'stack386', 'cinit', '___argc',
       'exit', 'initfile', 'ioexit', 'xmsg', 'allocfp', 'fclose', 'enterdb', 'gtpid', 'flush',
       'ftell', 'remove', 'qwrit', 'tell', 'unlnk')
IMAGES = {
    LEGACY: (10832, 629, 'ed88be2c194df417e1af504544153d350d7b6d71bd56663572c243e1ae2443ba'),
    CLIB105: (11392, 630, 'de367939b9446e67cff792ae85016064b62a7ff95631a98d813de9f875c09fd3'),
}


def check_objects(stage, rekit, controls):
    lib = stage / 'hmi.lib'
    scopes = batch_scopes(rekit, lib, UNITS, controls, direct=('timerirq',))
    require(signature(scopes) == 'c0244d642b1e5d7bcbebfd2f35cb78723efdc22618663de7c77eb0de01698fee',
            'HMI CODE, publics or ordered fixups changed')
    stored = data_scopes(stage, rekit, controls, DATA,
                         'c2c8c4a0675f4cd921683de64285d35a9d3496c7b588d3f9a4ce580b9334bf4d')
    scopes.update(zip(DATA, stored, strict=True))
    strings = data_scopes(stage, rekit, controls, LITERALS,
                          '17d4c2164e7c1c4aeddb3f89812715f712778ee6cdc76dae9efc3a703efd5bfe',
                          segment='CONST')
    for name in LITERALS.keys() & UNITS.keys():
        diff = report(rekit, 'diff', stage / (name + '.obj'), lib, '--segment', 'CONST',
                      '--actual-member', str(list(UNITS).index(name) + 1))
        require(diff['bytes_equal'] and diff['relocations_equal'], f'{name} archived file name')
    return scopes, dict(zip(LITERALS, strings, strict=True))


def verify_bindings(positions, scopes):
    """Check every reference between restored units against its defining public."""
    symbols = {}
    for name, position in positions.items():
        for public in scopes[name]['symbols']:
            if public['local']:
                continue
            require(public['name'] not in symbols, 'Duplicate HMI public')
            symbols[public['name']] = (2 if name in DATA else 1, position['offset'] + public['offset'])
    internal = []
    for position in positions.values():
        for field in position['bindings']:
            target = field['target'].get('external')
            if target in symbols:
                require((field['object'], field['inferred_base']) == symbols[target],
                        f'Incorrect provider for {target}')
                internal.append(target)
    require((len(symbols), len(internal), len(set(internal))) == (101, 407, 53),
            'Unexpected HMI public references')
    callbacks = [field['target'].get('external') for field in positions['hmidata']['bindings']
                 if field['object'] == 1]
    require(callbacks == [f'service_audio_driver_{i}_' for i in range(5)], 'Driver callback order')
    return len(internal)


def verify_literals(stage, rekit, image, positions, strings, demo):
    # Nine library members have no CONST. Check the two with literals separately
    # from the complete CODE scan used to compare named providers.
    lib, state = stage / 'hmi.lib', stage / 'hmidata.obj'
    paired = report(rekit, 'omf-candidates', image, lib, '--segment', '_TEXT',
                    '--with-data-segment', '2', 'CONST', lib, '--with-data', '2', state,
                    '--with-data-segment', '2', 'CONST', state, '--peer-companions')
    code, names, table, messages = paired['inputs']
    require([len(row['matches']) for row in paired['inputs']] == [len(UNITS), 2, 1, 1],
            'Missing HMI constant segments or consumers')
    items = [*names['matches'], *messages['matches']]
    for (name, (size, native, original)), match in zip(LITERALS.items(), items, strict=True):
        ordinal = list(UNITS).index(name) + 1 if name in UNITS else None
        source = code['matches'][ordinal - 1] if ordinal else table['matches'][0]
        owner, = source['placements']
        literal, = match['placements']
        forward, = owner['companions']
        reverse, = literal['companions']
        require(match['member'].get('ordinal') == ordinal and match['sha256'] == source['sha256'] and
                match['segment']['size'] == size and literal['address'] == (original if demo else native)
                and owner['address'] == positions[name]['address'], f'{name} CONST placement')
        require(forward['status'] == 'bytes_equal' and forward['object'] == 2 and
                forward['offset'] == literal['offset'] and forward['sha256'] == strings[name]['segment_sha256']
                and reverse['status'] == 'matched_segment' and reverse['input'] == (1 if ordinal else 3)
                and reverse['offset'] == owner['offset'], f'{name} literal ownership')
        fields = [r for r in owner['bindings'] if r['target'].get('name') == 'CONST']
        require(len(fields) == {'hmiimage': 1, 'hmindet': 2, 'hmidata': 24}[name] and
                all(r['object'] == 2 and r['inferred_base'] == literal['offset'] and
                    0 <= r['addend'] < size for r in fields), f'{name} literal pointers')


def placements(stage, rekit, image, scopes, strings, demo=False):
    lib = stage / 'hmi.lib'
    if demo:
        opts = ['--compare-providers', stage / 'hmi.exe']
    else:
        link_map = stage / 'hmi.map'
        modules = re.findall(r'^Module: .*?clib3r\.lib\(([^)]+)\)', link_map.read_text('ascii'), re.I | re.M)
        require(tuple(modules) == CRT, 'Unexpected CRT selection')
        opts = [stage / 'timerirq.obj', stage / 'hmihost.obj', '--wlink-map', link_map, '--require-clean-map']
    scan = report(rekit, 'omf-candidates', image, lib, *opts, '--segment', '_TEXT',
                  '--with-data', '2', stage / 'timstate.obj',
                  '--with-data-segment', '2', '_DATA', stage / 'hmidata.obj')
    archive, *support, timer, driver = scan['inputs']
    if demo:
        diff = scan['provider_comparison']
        require(diff['equal'] and diff['control_sha256'] == sha256((stage / 'hmi.exe').read_bytes()).hexdigest()
                and (diff['external_names'], diff['providers']) == (121, 121), 'Changed HMI provider identities')
    else:
        proof = scan['wlink_map']
        require(not proof['diagnostics'] and not proof['unsupported_inputs'] and
                (proof['supported_placements'], proof['public_names'], proof['referenced_names']) == (15, 140, 121),
                'Incomplete HMI map evidence')
        for row, (size, address, count) in zip(support, [(158, 0x132ec, 3), (768, 0x1347c, 0)], strict=True):
            module, = row['matches']
            pos, = module['placements']
            require((module['segment']['size'], pos['address'], len(pos['bindings'])) == (size, address, count)
                    and pos['wlink']['supported'], 'Changed IRQ or host module')

    positions = {}
    current = 0x10010
    for (name, spec), module in zip(UNITS.items(), archive['matches'], strict=True):
        size, publics, absolute, relative, original = spec
        pos, = module['placements']
        require(PureWindowsPath(module['member']['name']).stem.lower() == name and
                pos['address'] == (original if demo else current) and module['segment']['size'] == size and
                module['publics'] == scopes[name]['symbols'] and len(module['publics']) == publics and
                len(pos['bindings']) == absolute + relative and
                sum(row['relative'] for row in pos['bindings']) == relative and
                (demo or pos['wlink']['supported']), f'{name} layout or field count')
        current += size
        positions[name] = pos
    for (name, (size, native, original)), row in zip(DATA.items(), [timer, driver], strict=True):
        module, = row['matches']
        pos, = module['placements']
        require(module['segment']['size'] == size and pos['address'] == (original if demo else native)
                and module['publics'] == scopes[name]['symbols'] and
                len(pos['bindings']) == scopes[name]['relocations'] and
                (demo or pos['wlink']['supported']), f'{name} layout or fields')
        positions[name] = pos
    count = verify_bindings(positions, scopes)
    verify_literals(stage, rekit, image, positions, strings, demo)
    return dict(internal=count, addresses={k: v['address'] for k, v in positions.items()})


def verify(stage, rekit, reference, controls=None):
    demo = reference.read_bytes()
    require(sha256(demo).hexdigest() == DEMO, 'Unknown demo')
    key = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown CLIB3R')
    header, records, digest = IMAGES[key]
    image = stage / 'hmi.exe'
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == digest and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, 9, records, records - 1, 1),
            'Unexpected HMI image or LE layout')
    if key == LEGACY:
        require(demo[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    scopes, strings = check_objects(stage, rekit, controls)
    linked = placements(stage, rekit, image, scopes, strings)
    original = placements(stage, rekit, reference, scopes, strings, demo=True)
    return dict(sha256=digest, records=records, code=sum(s[0] for s in UNITS.values()),
                publics=sum(s[1] for s in UNITS.values()), absolute=sum(s[2] for s in UNITS.values()),
                relative=sum(s[3] for s in UNITS.values()), initialized=sum(s[0] for s in DATA.values()),
                constants=sum(s[0] for s in LITERALS.values()),
                data_sites=sum(scopes[name]['relocations'] for name in DATA), runtime_members=len(CRT),
                linked=linked, demo=original)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the loose HMI objects')
    parser.add_argument('--repeat', type=Path, help='A second clean stage made with the same tools')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        for unit in (*UNITS, *DATA, 'hmihost', 'hmimark', 'tvnoop', 'timerirq'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed HMI build')
        results['repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'hmi.lib')
    print(json.dumps(results, indent=2))
