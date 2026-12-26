"""Corroborate retained assembly using pinned Watcom members and source declarations."""
import argparse
import hashlib
import json
from pathlib import Path
import re


EVIDENCE = json.loads((Path(__file__).parent / 'data/watcom-assembly-evidence.json').read_bytes())


def assembly_source(kind, member):
    """Use with verified full member images, pinned provenance and LE fields."""
    key = kind + '/' + member['name']
    witness = EVIDENCE['members'].get(key)
    if witness is None:
        return None
    path = witness['source']
    provenance = EVIDENCE['early_clib'] if kind == 'crt' else EVIDENCE
    if member['sha256'] != witness['member_sha256'] or path not in provenance['sources']:
        raise ValueError('Stale Watcom assembly evidence for ' + key)
    return path


def declarations(source):
    """Read only the public declarations used by the pinned 32-bit modules."""
    names = set()
    for line in source.splitlines():
        text = line.split(';', 1)[0].strip()
        entry = re.fullmatch(r'(?:public|xdefp)\s+(.+)', text, re.I)
        if entry:
            args = [s.strip() for s in entry.group(1).split(',')]
            if len(args) == 2 and args[0] == '"C"':
                names.add(args[1] + '_')
            else:
                names.update(args)
    return names

def recorded_segments(kind, rows, library_hash, image, archive):
    """Check the complete bound CODE, independently of any selected library slices."""
    from historical_crt import CODE_BASE, RAW_BIAS, bound_member_images

    if archive is not None:
        pairs = bound_member_images(archive.read_bytes(), library_hash, rows)
    else:
        def recorded(row):
            start = row['address'] + RAW_BIAS
            return image[start:start + row['size']] if image is not None else None

        pairs = ((row, recorded(row)) for row in rows)
    for row, code in pairs:
        witness = EVIDENCE['members'][kind + '/' + row['name']]
        assembly_source(kind, row)
        if row.get('address') == CODE_BASE and 'begtext' in witness:
            witness = witness['begtext']
        if code is not None and hashlib.sha256(code).hexdigest() != witness['linked_sha256']:
            raise ValueError(f"Historical {kind} CODE differs for {row['name']}")
        yield kind, row, code


def math_evidence(image=None, archive=None):
    from historical_vendor import PACKAGES, inventory
    rows = [r for r in inventory('math') if 'math/' + r['name'] in EVIDENCE['members']]
    yield from recorded_segments('math', rows, PACKAGES['math'][1], image, archive)


def crt_evidence(image=None, archive=None):
    """Verify both startup CODE segments and the four other assembler members."""
    from historical_crt import CODE_BASE, LIB_SHA256, inventory
    rows = []
    for row in inventory():
        witness = EVIDENCE['members'].get('crt/' + row['name'])
        if witness is None:
            continue
        rows.append(row)
        if 'begtext' in witness:
            part = witness['begtext']
            rows.append(dict(row, address=CODE_BASE, code_segment=part['segment'],
                             size=part['size'], fixups=[]))

    # The x87 helper has no fixups. Keep this whole-member comparison out
    # of the optional build's table of selected library contributions.
    history = json.loads((Path(__file__).parent / 'data/historical-members.json').read_bytes())
    for key, witness in EVIDENCE['members'].items():
        if not key.startswith('crt/') or 'unselected' not in witness:
            continue
        name = key.split('/')[1]
        entry, = (r for r in history['members'] if r['package'] == 'crt' and r['member'] == name)
        if history['packages']['crt']['sha256'] != LIB_SHA256 or entry['references']:
            raise ValueError('Unexpected runtime archive or fixups for ' + name)
        rows.append(dict(witness['unselected'], name=name, sha256=entry['member_sha256'],
                         address=int(entry['address'], 16), size=entry['size'], fixups=[]))
    yield from recorded_segments('crt', rows, LIB_SHA256, image, archive)



def verify_sources(root, math=None, *, early_clib=None, crt=None):
    """Optional offline source cross-check. No external tree is needed for the build."""
    from historical_vendor import bundled_members

    sources = {}
    if crt and not early_clib:
        raise ValueError('Use --early-clib with --crt to check the earlier declarations')
    for directory, evidence in ((root, EVIDENCE), (early_clib, EVIDENCE['early_clib'])):
        if directory is None:
            continue
        for path, expected in evidence['sources'].items():
            raw = (directory / path).read_bytes().replace(b'\r\n', b'\n').rstrip()
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError('Watcom source hash differs for ' + path)
            sources[path] = raw.decode('ascii')

    graphics = sources['bld/graphlib/fix/master.mif']
    if '/fsmath.obj' not in graphics or '-m=_GR* -s=stb.tmp' not in graphics:
        raise ValueError('Missing GRAPH.LIB symbol prefix rule')
    emulator = sources['bld/fpuemu/386/asm/emu387.asm']
    if ('emu387.obj: emu387.asm' not in sources['bld/fpuemu/386/master.mif']
            or not re.search(r'^\s*include\s+386fpemu\.inc\b', emulator, re.I | re.M)):
        raise ValueError('Missing emulator assembly rule')

    verified = {}
    runtime = crt_evidence(archive=crt) if early_clib else ()
    for kind, member, _ in (*bundled_members(), *math_evidence(archive=math), *runtime):
        path = assembly_source(kind, member)
        if path is None:
            continue
        names = declarations(sources[path])
        if path == 'bld/graphlib/386asm/fsmath.asm':
            names = {'_GR' + item for item in names}
        key = kind + '/' + member['name']
        # The early startup module also declares DATA symbols (e.g. TIB
        # and TIE) outside the two measured CODE segments.
        expected = {name for segment, _, name in member['publics']
                    if kind != 'crt' or segment == member.get('code_segment', 1)}
        if not expected or not expected <= names:
            raise ValueError(f'{key} missing assembly declarations: {sorted(expected - names)}')
        verified[key] = verified.get(key, 0) + len(expected)
    required = {k for k in EVIDENCE['members'] if early_clib or not k.startswith('crt/')}
    if set(verified) != required:
        raise ValueError('Watcom assembly evidence missing from the verified archives')
    return verified


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Open Watcom source at ' + EVIDENCE['revision'])
    parser.add_argument('--math', type=Path, help='Reverify full bound segments from Watcom 10.0a MATH387R.LIB')
    parser.add_argument('--early-clib', type=Path, help='Open Watcom source at ' + EVIDENCE['early_clib']['revision'])
    parser.add_argument('--crt', type=Path, help='Reverify bound segments from Watcom 10.0a DOS CLIB3R.LIB')
    args = parser.parse_args()
    result = verify_sources(args.source, args.math, early_clib=args.early_clib, crt=args.crt)
    print(f'Verified {sum(result.values())} public names across {len(result)} assembly members.')
