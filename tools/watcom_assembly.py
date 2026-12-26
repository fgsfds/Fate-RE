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
    if member['sha256'] != witness['member_sha256'] or path not in EVIDENCE['sources']:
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


def math_evidence(image=None, archive=None):
    """Check recorded member images separately from the bundled libraries.

    Offline audits use hashes of the two complete bound segments. The
    optional source check can regenerate those segments from original media.
    Neither path changes the bytes supplied by the assembler or compiler.
    """
    from historical_crt import RAW_BIAS, bound_member_images
    from historical_vendor import PACKAGES, inventory

    rows = inventory('math')
    if archive is not None:
        pairs = bound_member_images(archive.read_bytes(), PACKAGES['math'][1], rows)
    else:
        def recorded(row):
            start = row['address'] + RAW_BIAS
            return image[start:start + row['size']] if image is not None else None

        pairs = ((row, recorded(row)) for row in rows)
    for row, code in pairs:
        witness = EVIDENCE['members'].get('math/' + row['name'])
        if witness is None:
            continue
        if code is not None and hashlib.sha256(code).hexdigest() != witness['linked_sha256']:
            raise ValueError('Historical math CODE differs for ' + row['name'])
        yield 'math', row, code


def verify_sources(root, math=None):
    """Optional offline source cross-check. No external tree is needed for the build."""
    from historical_vendor import bundled_members

    sources = {}
    for path, expected in EVIDENCE['sources'].items():
        raw = (root / path).read_bytes().replace(b'\r\n', b'\n').rstrip()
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
    for kind, member, _ in (*bundled_members(), *math_evidence(archive=math)):
        path = assembly_source(kind, member)
        if path is None:
            continue
        names = declarations(sources[path])
        if path == 'bld/graphlib/386asm/fsmath.asm':
            names = {'_GR' + item for item in names}
        key = kind + '/' + member['name']
        expected = {name for _, _, name in member['publics']}
        if not expected or not expected <= names:
            raise ValueError(f'{key} missing assembly declarations: {sorted(expected - names)}')
        verified[key] = len(expected)
    if set(verified) != set(EVIDENCE['members']):
        raise ValueError('Watcom assembly evidence missing from the verified archives')
    return verified


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Open Watcom source at ' + EVIDENCE['revision'])
    parser.add_argument('--math', type=Path, help='Reverify full bound segments from Watcom 10.0a MATH387R.LIB')
    args = parser.parse_args()
    result = verify_sources(args.source, args.math)
    print(f'Verified {sum(result.values())} public names across {len(result)} assembly members.')
