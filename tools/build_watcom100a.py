"""Build a second exact executable with complete DOS Watcom 10.0a source modules."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from compare_exe import TARGET_SHA256
from mark_watcom_aux import instrument
from restoration_build import ROOT, TOOLS, Unit, digest, run_compiler_batch, write_json


@dataclass(frozen=True)
class Module:
    unit: Unit
    symbol: str
    instructions: int
    prefix: int
    replaces: tuple
    data: tuple
    fixture: str
    calls: tuple = ()

    @property
    def raw(self):
        from verify_c_leaf import LEAVES
        return LEAVES[self.symbol][0] - self.prefix

    @property
    def name(self):
        return self.unit.name + '.obj'

    def bind(self, blob):
        from bind_melee_group import bind_switch_group
        from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
        result = bind_switch_group(
            blob, base=self.raw - 0x25600, loaded=False, symbol=self.symbol,
            prefix_size=self.prefix, data_targets={n: DATA_OFFSETS[n] for n in self.data},
            call_targets={n: FUNCTION_ADDRESSES[n] for n in self.calls})
        if len(result[0]) != self.instructions + self.prefix:
            raise ValueError(f'Wrong complete CODE size for {self.name}')
        return result


MODULES = (
    Module(Unit('fate/sector_panning', 'pan100'), 'update_sector_panning_', 262, 48,
           ('sectpan.obj', 'sector_panning.bin'),
           ('_sector', '_pan_sectors', '_pan_sector_count', '_actor_clock'), 'check_sector_panning'),
)


def artifacts():
    return ['wat100a/' + n for n in ('FATE.EXE', 'report.json', *(m.name for m in MODULES))]


def stage_compiler(kit, stage):
    pins = json.loads((TOOLS / 'data/watcom100a-compiler.json').read_text(encoding='ascii'))
    for path, expected in pins.items():
        target = stage / Path(path).name
        shutil.copyfile(kit / path, target)
        if digest(target) != expected:
            raise ValueError(f'Wrong DOS Watcom 10.0a dependency: {path}')
    return pins


def compile_modules(kit, stage):
    pins = stage_compiler(kit, stage)
    rows = {}
    for module in MODULES:
        unit = module.unit
        source = ROOT / 'src' / (unit.source + '.c')
        staged = stage / unit.filename
        shutil.copyfile(source, staged)
        text = staged.read_text(encoding='ascii')
        # Current alternatives are self-contained C. An include or authored
        # instruction needs its own provenance and measurement before credit.
        if instrument(text)[1] or re.search(r'^\s*#\s*include|\b_*(?:asm|emit)\b', text, re.I | re.M):
            raise ValueError(f'Review {source} dependencies or inline instructions')
        rows[module.name] = dict(source=source.relative_to(ROOT).as_posix(), source_sha256=digest(staged),
                                 command=unit.command)
    run_compiler_batch(stage, [m.unit for m in MODULES], TOOLS / 'inputs/dosbox/DOSBox.exe')
    for module in MODULES:
        log = (stage / (module.unit.name + '.log')).read_text(encoding='ascii')
        if 'Version 10.0a' not in log or not re.search(r',\s*0 errors', log) or 'Error!' in log:
            raise ValueError(f'Compiler diagnostics for {module.name}: {log[-512:]}')
        rows[module.name]['object_sha256'] = digest(stage / module.name)
    return dict(compiler=pins, modules=rows)


def link(build, alternatives):
    """Exclude both former owners before opening their files. No image is edited."""
    from build_fate_exe import pack
    from build_object_images import CODE_RAW, CODE_SIZE, DATA_RAW, DATA_SIZE, code_images, data_images, place
    from graphics_font_dependency import GRAPH_LIBRARY

    omitted = [name for module in alternatives for name in module.replaces]
    if len(omitted) != len(set(omitted)):
        raise ValueError('Competing alternative owners')
    parts = list(code_images(build, build / 'asm', exclude=set(omitted)))
    parts.extend((module.raw, result[0]) for module, result in alternatives.items())
    code = place(parts, CODE_RAW, CODE_SIZE)
    library = (ROOT / GRAPH_LIBRARY).read_bytes()
    data = place(data_images(build, build / 'asm', library), DATA_RAW, DATA_SIZE)
    order = json.loads((TOOLS / 'data/le-relocation-order.json').read_text(encoding='utf-8'))
    image = pack(code, data, (TOOLS / 'inputs/demo/dos-stub.bin').read_bytes(), order)
    return image


def verify(image, alternatives, rows):
    from build_fate_exe import TARGET_SIZE
    from le_fixups import read_le_fixups
    from verify_c_leaf import verify_leaf_relocations

    if len(image) != TARGET_SIZE or sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Watcom 10.0a build differs from the pinned executable')
    pointers = read_le_fixups(image)['pointers']
    for module, (body, data, code, calls) in alternatives.items():
        if image[module.raw:module.raw + len(body)] != body:
            raise ValueError(f'Wrong placement for {module.name}')
        verify_leaf_relocations(body, {**data, **code}, pointers, module.raw - 0x25600, code_bindings=code)
        rows[module.name].update(
            raw_offset=hex(module.raw), symbol=module.symbol, replaces=module.replaces,
            instruction_bytes=module.instructions, table_bytes=module.prefix, inline_bytes=0,
            data_references=len(data), code_references=len(code), calls=len(calls),
            bound_sha256=sha256(body).hexdigest())


def inventory_modules(build):
    """Only credit a complete, verified build with current C and matching objects."""
    receipt = json.loads((build / 'validation.json').read_bytes())
    hashes = receipt.get('artifact_hashes', {})
    if receipt.get('status') != 'passed' or receipt.get('mode') != 'full' or any(
            name not in hashes or not (build / name).is_file() or hashes[name] != digest(build / name)
            for name in artifacts()):
        raise ValueError('Run full --watcom100a validation before reporting coverage')
    out = build / 'wat100a'
    report = json.loads((out / 'report.json').read_bytes())
    if report.get('status') != 'passed' or not report.get('fixtures'):
        raise ValueError('Incomplete 10.0a report')
    alternatives = {}
    for m in MODULES:
        row = report['modules'][m.name]
        source = ROOT / 'src' / (m.unit.source + '.c')
        if (row['source_sha256'] != digest(source) or row['source'] != source.relative_to(ROOT).as_posix()
                or row['command'] != m.unit.command or row['object_sha256'] != digest(out / m.name)):
            raise ValueError(f'Stale 10.0a module: {m.name}')
        alternatives[m] = m.bind((out / m.name).read_bytes())
    verify((out / 'FATE.EXE').read_bytes(), alternatives, report['modules'])
    return MODULES


def rebuild(build, kit, fixtures):
    from verify_ci_build import verify_inputs
    verify_inputs()
    out = build / 'wat100a'
    out.mkdir(exist_ok=True)
    write_json(out / 'report.json', dict(status='pending'))
    with TemporaryDirectory(prefix='w100-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        report = compile_modules(kit, stage)
        alternatives = {m: m.bind((stage / m.name).read_bytes()) for m in MODULES}
        image = link(build, alternatives)
        verify(image, alternatives, report['modules'])
        if fixtures:
            from importlib import import_module
            for module, (body, *_) in alternatives.items():
                import_module(module.fixture).check_generated(body)
        for module in MODULES:
            shutil.copyfile(stage / module.name, out / module.name)
    (out / 'FATE.EXE').write_bytes(image)
    report.update(status='passed', executable_sha256=TARGET_SHA256, fixtures=fixtures)
    write_json(out / 'report.json', report)
    print(f'PASS: complete 10.0a modules {len(MODULES)}, {len(image)} exact bytes, SHA-256 {TARGET_SHA256}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('kit', type=Path)
    parser.add_argument('--fixtures', action='store_true')
    args = parser.parse_args()
    build = args.build.resolve()
    if sys.flags.optimize or build.parent != ROOT / 'work' or not build.is_dir():
        parser.error('Use a named work/ build and enable Python assertions')
    rebuild(build, args.kit.resolve(), args.fixtures)
