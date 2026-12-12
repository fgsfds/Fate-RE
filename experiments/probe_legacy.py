"""Link restored C, Build assembly and vendor libraries without a game image."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from probe_wlink import ROOT, INPUTS, require, run_dos


PINS = {
    'bin/wlink.lnk': 'f312c29d7fadd5823c0c64746ebc71845fa83198b591f8f3aae763deec990145',
    'binb/wlsystem.lnk': '7efebd9bc495b68c1edcb4674e8d6fb188cbcdf355df8cd91f193a9a752c7bb9',
    'lib386/dos/graph.lib': '93701eb6ae0d6bed268dc2b3217b5fe0b1da6ce43a9bea4b94c223b7ec4cc85e',
    'lib386/dos/emu387.lib': '5b150d1cdca625eb27747b7ac182e36f5a66571e4441ccc19caccc6fbf773b5c',
    'lib386/math3r.lib': 'db3afad55044d3b2ac7cf485936c4e7b86741ddda03774a34ed91c855b546814',
    'bin/wlink.exe': '33379379fe3034b0083c4455b61600a841c7e97d9bd2dbb016176fd4536fb797',
    'bin/w32run.exe': 'd9028582ce7d2d7b0990d677e1947c10e0b0deaefb32d78319fbd2cea603cfcf',
    'bin/dos4gw.exe': 'dd9f4f342533f99570475b62e53231a468de2e3d83e4fc31e80c27d3a7d6b49c',
    'binb/wcc386.exe': 'c3666de94f6fa6800f452dae8acf45505ecdb62f0ade2cc27cc86c2d9e8e2b6b',
    'binb/wstub.exe': '304f5f20b24894489363228d30ea8756025922eb9aecd929f10c2e3ac3e319f3',
    'lib386/dos/clib3r.lib': '8241274ed4fd62f81b1524025cf0207245690241a340ba7388624145518a3eca',
    'lib386/math387r.lib': '0317ecaae6a4f993f991885466a15277c966c0b7e2be64ff9b0fc9812617a889',
}
PREFIX = 'b852ae395b9ad04503fc907ad03fa28ea6a17bf5f6c2be045bf96f7177592699'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stage(watcom):
    pins = {name: value for value, name in
            (line.split() for line in (ROOT / 'tools/inputs.sha256').read_text().splitlines()
             if line.strip() and not line.startswith('#'))}
    for name in ('dosbox/DOSBox.exe', 'dosbox/SDL.dll', 'dosbox/SDL_net.dll', 'nasm/nasm.exe'):
        require(sha((INPUTS / name).read_bytes()) == pins[name], name)
    (ROOT / 'work').mkdir(exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix='wat100-', dir=ROOT / 'work'))
    print(d, flush=True)
    for name, expected in PINS.items():
        payload = (watcom / name).read_bytes()
        require(sha(payload) == expected, f'Expected matching DOS Watcom 10.0a input {name}')
        dest = d / (name if name.endswith('wlsystem.lnk') else Path(name).name)
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(payload)
    return d


def build(watcom):
    d = stage(watcom)
    for name in ('pvcol1.asm', 'vcol1.asm', 'krand.c'):
        shutil.copyfile(ROOT / 'src/engine' / name, d / name)
    (d / 'request.asm').write_text(
        'segment _TEXT public align=1 class=CODE use32\nextern rand_, strlen_, __CHP\n'
        'global request_\n..start:\nrequest_:\ncall rand_\ncall strlen_\ncall __CHP\nret\n'
        'segment _DATA public align=4 class=DATA use32\nglobal _randomseed\n_randomseed dd 1\n',
        encoding='ascii')
    for name in ('pvcol1', 'vcol1', 'request'):
        subprocess.run([INPUTS / 'nasm/nasm.exe', '-f', 'obj', name + '.asm', '-o', name + '.obj'],
                       check=True, cwd=d)
    (d / 'trial.lnk').write_text(
        'format os2 le\noption map=trial.map\noption nodefaultlibs\n'
        'option stub=wstub.exe\nname trial.exe\nfile pvcol1.obj,vcol1.obj,krand.obj,request.obj\n'
        'library clib3r.lib,math387r.lib\n', encoding='ascii')
    (d / 'client.c').write_text(
        'extern short _setvideomode(short);\nextern void _outtext(char *);\n'
        'extern int rand(void);\nextern int krand(void);\nlong randomseed = 1;\n'
        'int main(void) { _setvideomode(3); _outtext("test"); return rand() + krand(); }\n',
        encoding='ascii')
    (d / 'client.lnk').write_text(
        'system dos4g\noption map=client.map\nname client.exe\nlibpath .\n'
        'file client.obj,pvcol1.obj,vcol1.obj,krand.obj\nlibrary graph.lib\n', encoding='ascii')
    run_dos(d, ['@echo off', 'set WATCOM=C:', 'wcc386 krand.c /4r /s /or /bt=dos /fo=krand.obj > cc.log',
                'if errorlevel 1 goto end', 'wlink @trial.lnk > link.log', 'if errorlevel 1 goto end',
                'wcc386 client.c /4r /s /or /bt=dos /fo=client.obj > clientcc.log',
                'if errorlevel 1 goto end', 'wlink @client.lnk > client.log', 'if errorlevel 1 goto end'])
    return d


# Names and hashes are regression assertions only. Neither the map nor a
# comparison image participates in constructing either link response.
WITNESSES = {
    'trial': ('4cf601332022a65f906569a5b5285d7dcd1cd4484a66d12421a0a2918ea37ab2',
              ('rand', 'strlen', 'fchop', 'chk8087', 'ini87386')),
    'client': ('3c2994cf39041657a017c8dcd2627191bd795111943e4403dadbaf1a247c50e6',
               ('rand', 'cstrt386', 'cmain386', 'setvideor', 'outtextr')),
}
OBJECTS = ('krand.obj', 'pvcol1.obj', 'vcol1.obj')


def report(rekit, *args):
    return json.loads(subprocess.check_output([sys.executable, rekit, *args]))


def scan(d, rekit, image):
    hits = {}
    for selector, files in (('_TEXT', (*OBJECTS, 'clib3r.lib', 'math387r.lib')), ('CODE', ('graph.lib',))):
        data = report(rekit, 'omf-candidates', image, *(d / name for name in files), '--segment', selector)
        for source in data['inputs']:
            for match in source['matches']:
                unit = match['member'].get('name', Path(source['path']).name)
                if unit in OBJECTS or any(unit in names for _, names in WITNESSES.values()):
                    require(unit not in hits and len(match['placements']) == 1, f'Ambiguous {unit}')
                    hits[unit] = match
    return hits


def check_map(d, name, hits, needed):
    text = (d / (name + '.map')).read_text(encoding='ascii')
    selected = re.findall(r'^Module: (\w+\.lib)\((\w+)\)', text, re.M | re.I)
    symbols = {key: (int(obj, 16), int(off, 16)) for obj, off, key in
               re.findall(r'^([0-9a-f]+):([0-9a-f]+)[+* ]*\s+(\w+)\s*$', text, re.I | re.M)}
    for key in needed:
        if key not in OBJECTS:
            archive = ('graph.lib' if key in ('outtextr', 'setvideor') else
                       'math387r.lib' if key == 'fchop' else 'clib3r.lib')
            require((archive, key) in selected, f'Missing {archive}({key})')
        row = hits[key]
        pos = row['placements'][0]
        for pub in row['publics']:
            if not pub['local'] and pub['segment'] == row['segment']['segment']:
                require(symbols.get(pub['name']) == (1, pos['offset'] + pub['offset']),
                        f"{key} map definition {pub['name']}")
        for ref in pos['bindings']:
            target = ref['target']
            if 'external' in target and not target['local'] and target['external'] in symbols:
                require(symbols[target['external']] == (ref['object'], ref['inferred_base']),
                        f"{key} map binding {target['external']}")
    return symbols, selected


def verify(d, rekit, reference=None):
    expected = None
    if reference:
        sys.path.insert(0, str(ROOT / 'tools'))
        from compare_exe import TARGET_SHA256
        require(sha(reference.read_bytes()) == TARGET_SHA256, 'Unrecognized comparison image')
        expected = scan(d, rekit, reference)
    for name, (pin, members) in WITNESSES.items():
        path = d / (name + '.exe')
        raw = path.read_bytes()
        summary = report(rekit, 'le-summary', path)
        require(not summary['issues'] and summary['header_offset'] == 10832 and sha(raw[:10832]) == PREFIX,
                f'{name} stub or page conflicts')
        hits = scan(d, rekit, path)
        needed = (*OBJECTS, *members)
        symbols, selected = check_map(d, name, hits, needed)
        rows = report(rekit, 'relocs', path)
        seed = symbols['_randomseed']
        start = symbols['krand_'][1]
        uses = [r for r in rows if r['object'] == 1 and start <= r['object_offset'] < start + 20]
        sites = [r['site'] for r in report(rekit, 'relocs', d / 'krand.obj')]
        require(len(sites) == 2 and [r['object_offset'] - start for r in uses] == sites[::-1] and
                all(r['kind'] == 'LE:7' and r['target'] == dict(object=seed[0], offset=seed[1]) for r in uses),
                'Seed fixup order or binding differs')
        if name == 'client':
            h = summary['header_offset']
            require(symbols['_cstart_'] == (int.from_bytes(raw[h + 24:h + 28], 'little'),
                                            int.from_bytes(raw[h + 28:h + 32], 'little')), 'Startup entry')
            for member in ('std', 'font8x8', 'hercfont'):
                require(('graph.lib', member) in selected, f'Missing font {member}')
        if expected is not None:
            for key in needed:
                source, target = hits[key], expected[key]
                require(source['sha256'] == target['sha256'], f'{key} member changed')
                def classes(row):
                    return [(r['site'], r['relative'], r['object']) for r in row['placements'][0]['bindings']]
                require(classes(source) == classes(target), f'{key} target class changed')
        require(sha(raw) == pin, f'{name} output differs, inspect complete image and map')
        print(f'{name}: {len(raw)} bytes, {summary["records"]} LE records, {len(selected)} selected members, '
              f'{len(needed)} CODE segments checked, reference compared={bool(expected)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('watcom', type=Path)
    parser.add_argument('rekit', type=Path)
    parser.add_argument('--reference', type=Path, help='Read only after both independent links finish')
    args = parser.parse_args()
    verify(build(args.watcom), args.rekit, args.reference)
