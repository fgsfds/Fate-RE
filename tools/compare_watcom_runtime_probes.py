"""Compare two pinned Watcom versions on bounded, generic runtime C probes."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import shutil

from build_watcom100a import stage_compiler
from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups
from restoration_build import ROOT, TOOLS, Unit, digest, run_compiler_batch, write_json

# The original continues after each store sequence. The compiler's trailing
# RET is intentionally excluded from this comparison.
PROBES = (
    (Unit('runtime/clear_extended_number', 'clrnum'), 'clear_extended_number_', 0x8f619, 19),
    (Unit('runtime/set_extended_indefinite', 'setindef'), 'set_extended_indefinite_', 0x90103, 23),
)


def compare_probe(blob, public, original, offset, size):
    segments, publics = read_object(blob)
    code = bytes(segments[1]['data'])
    if (publics != [(1, 0, public)] or segments[1]['cls'] != 'CODE'
            or len(code) != size + 1 or code[-1] != 0xc3 or read_fixups(blob)
            or any(s and s['data'] for s in segments[2:])):
        raise ValueError('Unexpected probe object layout')
    if offset < 0 or offset + size > len(original):
        raise ValueError('Probe outside original')
    body = code[:-1]
    return dict(body_bytes=size, body_sha256=sha256(body).hexdigest(),
                matches_original_body=body == original[offset:offset + size],
                original_offset=hex(offset), compiler_return_excluded=True)


def run(original, kit, build):
    original = Path(original).read_bytes()
    if sha256(original).hexdigest() != TARGET_SHA256:
        raise ValueError('Original executable hash mismatch')
    build = Path(build).resolve()
    if build.parent != (ROOT / 'work').resolve():
        raise ValueError('Use a named directory directly under work/')
    report = dict(purpose='compiler comparison only', inventory_eligible=False, versions={})
    for version in ('105', '100a'):
        stage = build / version
        stage.mkdir(parents=True, exist_ok=True)
        if version == '100a':
            pins = stage_compiler(kit, stage)
        else:
            pins = {}
            for name in ('wcc386.exe', 'w32run.exe'):
                shutil.copyfile(TOOLS / 'inputs/watcom/binw' / name, stage / name)
                pins[name] = digest(stage / name)
            from restoration_build import tool_identity
            tool_identity(stage, TOOLS / 'inputs/dosbox/DOSBox.exe', '105')
        for unit, _, _, _ in PROBES:
            shutil.copyfile(ROOT / 'src' / (unit.source + '.c'), stage / unit.filename)
        run_compiler_batch(stage, [p[0] for p in PROBES], TOOLS / 'inputs/dosbox/DOSBox.exe')
        results = {}
        for unit, public, offset, size in PROBES:
            log = (stage / (unit.name + '.log')).read_text(encoding='ascii')
            banner = '10.0a' if version == '100a' else '10.5'
            if f'Version {banner}' not in log or not re.search(r',\s*0 errors', log):
                raise ValueError('Unexpected compiler diagnostics')
            results[unit.name] = compare_probe((stage / (unit.name + '.obj')).read_bytes(),
                                               public, original, offset, size)
            results[unit.name]['source_sha256'] = digest(ROOT / 'src' / (unit.source + '.c'))
        report['versions'][version] = dict(compiler_pins=pins, probes=results)
    build.mkdir(parents=True, exist_ok=True)
    write_json(build / 'report.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('kit', type=Path, help='Local DOS Watcom 10.0a installation')
    parser.add_argument('--build', type=Path, default=ROOT / 'work/watcom-runtime-probes')
    args = parser.parse_args()
    for version, row in run(args.original, args.kit, args.build)['versions'].items():
        print(version, {name: p['matches_original_body'] for name, p in row['probes'].items()})
