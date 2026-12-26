"""Corroborate retained assembly using pinned Watcom members and source declarations."""
import argparse
import hashlib
import json
from pathlib import Path
import re


EVIDENCE = json.loads((Path(__file__).parent / 'data/watcom-assembly-evidence.json').read_bytes())


def assembly_source(kind, member):
    """Call only after verifying the archive, entire member image and relocations."""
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


def verify_sources(root):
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
    for kind, member, _ in bundled_members():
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
    result = verify_sources(parser.parse_args().source)
    print(f'Verified {sum(result.values())} public names across {len(result)} assembly members.')
