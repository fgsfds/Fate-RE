"""Verify the three source-built CLIB3R startup members and their distinct consumers."""
from hashlib import sha256
import re

from check_library import CLIB105, LEGACY, check_sections
from verify import DEMO, report, require


# WLIB order. The demo ranges are only used in verification.
MEMBERS = (('chk8087', (('_TEXT', 132, 14),)),
           ('initargv', (('_TEXT', 422, 16),)),
           ('setenvp', (('_TEXT', 212, 11),)))
RANGES = ((0x645f7, 132, 12), (0x63415, 422, 13), (0x6e6b9, 212, 7))
# Member ordinal, public and referenced names, private references and CODE offsets.
TRIALS = {
    'menus': (1, 3, 8, [('__save_8087_', 0), ('__rest_8087_', 5)]),
    'front': (2, 1, 7, [('_SplitParms_', 189)] * 2),
    'hmi': (3, 1, 6, []),
}
# Remove only "library rtstart.lib" from the staged response for this comparison.
CONTROL105 = {
    'front': ('09d8774ff170d855dc0c44ef2327cc2d8004a08c1d88a03e01dc6b2f68d11fa1',
              [6, 7, 8, 9, 10, 11, 12, 13, 14, 16], 789, 376),
    'menus': ('45d12a77c1cd271f67ed67eaaf82f926e5b37c39b1085fd8b8909801e4a8b5a3',
              [5, 6, 7, 8, 9, 11], 268, 266),
}


def verify(stage, rekit, reference, controls, trial, runtime, digest, *, crt=None, control=None):
    archive = stage / 'rtstart.lib'
    image = stage / (trial + '.exe')
    link = stage / (trial + '.map')
    ordinal, publics, externals, private = TRIALS[trial]
    name, sections = MEMBERS[ordinal - 1]
    address, size, sites = RANGES[ordinal - 1]
    fields = sections[0][2]
    names = re.findall(r'^Module: .*?rtstart\.lib\(([^)]+)\)', link.read_text('ascii'), re.M | re.I)
    require(names == [name], f'Expected only {name} from rtstart.lib')
    check_sections(stage, rekit, archive, MEMBERS)
    if controls:
        for unit, _ in MEMBERS:
            obj = unit + '.obj'
            require((stage / obj).read_bytes() == (controls / obj).read_bytes(), f'{obj} differs from exact build')
    if crt:
        require(sha256(crt.read_bytes()).hexdigest() == LEGACY, 'Expected 10.0a CLIB3R')
        check_sections(stage, rekit, crt, MEMBERS, (189, 197, 354))
    if control:
        diff = report(rekit, 'le-summary', image, '--compare', control)['comparison']
        if runtime == CLIB105 and trial in CONTROL105:
            stamp, pages, moved, changed = CONTROL105[trial]
            require(diff['control_sha256'] == stamp and diff['changed_record_pages'] == pages and
                    diff['binding_changes'] == dict(added=moved, removed=moved, changed=changed),
                    f'Unexpected difference from the 10.5 {trial} control')
        else:
            require(diff['identical'], f'Changed {trial} vendor control')

    def placement(file, demo):
        opts = (['--compare-providers', image] if demo else
                ['--wlink-map', link, '--require-clean-map', '--require-all-members'])
        proof = report(rekit, 'omf-candidates', file, archive, '--members', str(ordinal), '--companions', *opts)
        source, = proof['inputs']
        require(proof['image_sha256'] == (DEMO if demo else digest) and not source['skipped']
                and source['counts']['archive_members'] == len(MEMBERS)
                and source['counts']['modules'] == source['counts']['compared'] == 1,
                f'Incomplete archive comparison for {name}')
        part, = source['matches']
        pos, = part['placements']
        bindings = pos['bindings']
        require((part['member']['ordinal'], part['member']['name']) == (ordinal, name)
                and (part['segment']['name'], part['segment']['size']) == ('_TEXT', size)
                and part['literal_bytes'] == size - 4 * fields and len(bindings) == fields
                and sum(not b['relative'] for b in bindings) == sites and not pos['companions'],
                f'Changed CODE or fixups for {name}')
        local = [b for b in bindings if b['target'].get('local')]
        require([(b['target']['external'], b['offset'] - pos['offset']) for b in local] == private
                and all(not b['addend'] and b['object'] == 1 and b['relative'] == (trial == 'front')
                        for b in local), f'Changed private startup targets for {name}')
        if demo:
            info = proof['provider_comparison']
            require(pos['address'] == address and info['equal'] and info['control_sha256'] == digest
                    and info['external_names'] == info['providers'] == externals, f'Changed providers for {name}')
        else:
            info = proof['wlink_map']
            require(pos['wlink']['supported'] and not info['diagnostics']
                    and (info['public_names'], info['referenced_names'], info['supported_placements'])
                    == (publics, externals, 1), f'Incomplete map evidence for {name}')
        return pos['address']

    return dict(member=name, code=size, absolute=sites, relative=fields - sites,
                linked=placement(image, False), demo=placement(reference, True))
