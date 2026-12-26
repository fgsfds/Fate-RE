"""Check complete audio modules, their WLINK providers and initialized storage."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re

import check_pcm
import check_runtime_startup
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
SERVICE = {'mixserv': (1168, 1, 43, 0, 0x66b75)}
CODE = {**UNITS, **SERVICE, **check_pcm.UNITS}
# Size, native address, demo address. The timer vector code is split in the demo.
DATA = {'timstate': (8252, 0x20280, 0x944f8), 'hmidata': (1384, 0x222bc, 0x96534),
        'dmstate': (250, 0x22824, 0x96b0c), 'mixstate': (72, 0x22920, 0x96c08)}
LITERALS = {'hmiimage': (11, 0x20004, 0x81e80), 'hmindet': (11, 0x20010, 0x81ef0),
            'hmidata': (562, 0x2001c, 0x81c4c)}
CRT = ('strcpy', 'set386', 'fmemcpy', 'memcpy', 'strcat', 'open', 'read', 'lseek', 'close',
       'nmalloc', 'nfree', 'getenv', 'cstrt386', '__stos', 'isatt', 'seterrno', 'dosret',
       'umaskval', 'iomode', 'iob', '_clse', 'memalloc', 'grownear', 'nmemneed', 'heapmod',
       'environ', 'strnicmp', 'cmain386', 'inirt386', 'seg386', 'crwd386', 'errno', 'stinit',
       'minreal', 'heapen', 'sbrk386', 'amblksiz', 'stack386', 'cinit', '___argc',
       'exit', 'initfile', 'ioexit', 'xmsg', 'allocfp', 'fclose', 'enterdb', 'gtpid', 'flush',
       'ftell', 'remove', 'qwrit', 'tell', 'unlnk')
IMAGES = {
    LEGACY: (10832, 11, 1313, '597d9d6a71322f06ba2e75449fc7a29000235f7c6947295713807401c30756e8'),
    CLIB105: (11392, 12, 1314, 'd070a194cbad5af3439b3911b2918a565c974f37a6c678fdbf9c48b5fa3faf01'),
}


def check_objects(stage, rekit, controls):
    lib = stage / 'hmi.lib'
    scopes = batch_scopes(rekit, lib, UNITS, controls, direct=('timerirq',))
    require(signature(scopes) == 'c0244d642b1e5d7bcbebfd2f35cb78723efdc22618663de7c77eb0de01698fee',
            'HMI CODE, publics or ordered fixups changed')
    pcm = batch_scopes(rekit, stage / 'pcm.lib', check_pcm.UNITS, controls,
                       direct=SERVICE, experimental=SERVICE)
    require(signature(pcm) == '3202b5eb9fac13916e324d5598cc47c3eefdd8629f72dd94ee62636d5a757b34',
            'Changed mixer service or PCM dispatch')
    scopes.update(pcm)
    stored = data_scopes(stage, rekit, controls, DATA,
                         'ea804e42def222476ceb4f04ae7eb460c971fc07ac01e64074dc1e7c82d4fd82')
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
    require((len(symbols), len(internal), len(set(internal))) == (293, 1113, 237),
            'Unexpected HMI public references')
    callers = [b['site'] for b in positions['drvinit']['bindings']
               if b['relative'] and b['target'].get('external') == 'service_driver_']
    require(callers == [2240, 2275, 2310, 2345, 2380], 'Mixer service entry points changed')
    tables = [b['target']['external'] for b in positions['mixserv']['bindings'] if b['object'] == 1]
    require(tables == ['_audio_input_dispatch', '_audio_output_dispatch'], 'Mixer dispatch tables')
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
    for name in DATA:
        opts.extend(['--with-data-segment', '2', '_DATA', stage / (name + '.obj')])
    scan = report(rekit, 'omf-candidates', image, lib, stage / 'pcm.lib', stage / 'mixserv.obj',
                  *opts, '--segment', '_TEXT', '--peer-data')
    archive, pcm, service, *support = scan['inputs'][:-len(DATA)]
    storage = scan['inputs'][-len(DATA):]
    require(scan['peer_data']['narrowed'] == 1, 'Expected one repeated DATA block')
    if demo:
        diff = scan['provider_comparison']
        require(diff['equal'] and diff['control_sha256'] == sha256((stage / 'hmi.exe').read_bytes()).hexdigest()
                and (diff['external_names'], diff['providers']) == (296, 296), 'Changed HMI provider identities')
    else:
        proof = scan['wlink_map']
        require(not proof['diagnostics'] and not proof['unsupported_inputs'] and
                (proof['supported_placements'], proof['public_names'], proof['referenced_names']) == (20, 331, 296),
                'Incomplete HMI map evidence')
        for row, (size, address, count) in zip(support, [(158, 0x132ec, 3), (747, 0x161b4, 0)], strict=True):
            module, = row['matches']
            pos, = module['placements']
            require((module['segment']['size'], pos['address'], len(pos['bindings'])) == (size, address, count)
                    and pos['wlink']['supported'], 'Changed IRQ or host module')

    positions = {}
    current = 0x10010
    modules = [*archive['matches'], *service['matches'], *pcm['matches']]
    for (name, spec), module in zip(CODE.items(), modules, strict=True):
        size, publics, absolute, relative, original = spec
        pos, = module['placements']
        if name in SERVICE:
            require(not module['member'] and current == 0x132ec, 'Expected the loose WASM mixer')
            current = 0x1347c  # The IRQ helpers and range markers precede the service.
        else:
            require(PureWindowsPath(module['member']['name']).stem.lower() == name, f'{name} archive order')
        if name in check_pcm.UNITS:
            check_pcm.check_bindings(name, pos, demo)
        require(pos['address'] == (original if demo else current) and module['segment']['size'] == size and
                module['publics'] == scopes[name]['symbols'] and len(module['publics']) == publics and
                len(pos['bindings']) == absolute + relative and
                sum(row['relative'] for row in pos['bindings']) == relative and
                (demo or pos['wlink']['supported']), f'{name} layout or field count')
        current += size
        positions[name] = pos
    for (name, (size, native, original)), row in zip(DATA.items(), storage, strict=True):
        module, = row['matches']
        pos, = module['placements']
        if name == 'dmstate':
            # Long zero runs have many byte matches. The lock and detector
            # modules independently identify the block without using the map.
            proof = module['peer_data']
            claims = proof['evidence']
            require(proof['checked_start'] == pos['offset'] and len(claims) == 12 and
                    {(c['input'], c['member']) for c in claims} == {(1, 6), (1, 10)} and
                    {c['public_offset'] for c in claims} == {0, 228, 232, 236, 240, 246},
                    'Driver state requires independent lock and detector references')
        require(module['segment']['size'] == size and pos['address'] == (original if demo else native)
                and module['publics'] == scopes[name]['symbols'] and
                len(pos['bindings']) == scopes[name]['relocations'] and
                (demo or pos['wlink']['supported']), f'{name} layout or fields')
        positions[name] = pos
    count = verify_bindings(positions, scopes)
    verify_literals(stage, rekit, image, positions, strings, demo)
    return dict(internal=count, addresses={k: v['address'] for k, v in positions.items()})


def verify(stage, rekit, reference, controls=None, *, crt=None, startup_control=None):
    demo = reference.read_bytes()
    require(sha256(demo).hexdigest() == DEMO, 'Unknown demo')
    key = sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest()
    require(key in IMAGES, 'Unknown CLIB3R')
    header, pages, records, digest = IMAGES[key]
    image = stage / 'hmi.exe'
    le = report(rekit, 'le-summary', image)
    require(not le['issues'] and le['sha256'] == digest and
            (le['header_offset'], le['objects'], le['pages'], le['records'], le['unique_sites'],
             le['cross_page_sites']) == (header, 2, pages, records, records - 2, 2),
            'Unexpected HMI image or LE layout')
    if key == LEGACY:
        require(demo[:header] == image.read_bytes()[:header], 'DOS stub or alignment changed')
    scopes, strings = check_objects(stage, rekit, controls)
    linked = placements(stage, rekit, image, scopes, strings)
    original = placements(stage, rekit, reference, scopes, strings, demo=True)
    startup = check_runtime_startup.verify(stage, rekit, reference, controls, 'hmi', key, digest,
                                           crt=crt, control=startup_control)
    return dict(sha256=digest, records=records, code=sum(s[0] for s in CODE.values()),
                publics=sum(s[1] for s in CODE.values()), absolute=sum(s[2] for s in CODE.values()),
                relative=sum(s[3] for s in CODE.values()), initialized=sum(s[0] for s in DATA.values()),
                constants=sum(s[0] for s in LITERALS.values()),
                data_sites=sum(scopes[name]['relocations'] for name in DATA), runtime_members=len(CRT), startup=startup,
                linked=linked, demo=original)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--controls', type=Path, help='Exact build directory with the loose HMI objects')
    parser.add_argument('--repeat', type=Path, help='A second clean stage made with the same tools')
    parser.add_argument('--compare-crt', type=Path, help='Historical 10.0a CLIB3R control for rtstart.lib')
    parser.add_argument('--compare-startup', type=Path, help='Control EXE linked without rtstart.lib')
    args = parser.parse_args()
    results = verify(args.stage, args.rekit, args.reference, args.controls,
                     crt=args.compare_crt, startup_control=args.compare_startup)
    if args.repeat:
        require(not args.stage.samefile(args.repeat), 'Choose a second stage')
        for unit in (*CODE, *DATA, 'hmihost', 'hmimark', 'tvnoop', 'timerirq'):
            name = unit + '.obj'
            require((args.stage / name).read_bytes() == (args.repeat / name).read_bytes(), f'{name} changed')
        require(results == verify(args.repeat, args.rekit, args.reference), 'Changed HMI build')
        results['repeat'] = {lib: compare_archive(args.rekit, args.stage, args.repeat, lib)
                             for lib in ('hmi.lib', 'pcm.lib')}
        results['startup_repeat'] = compare_archive(args.rekit, args.stage, args.repeat, 'rtstart.lib')
    print(json.dumps(results, indent=2))
