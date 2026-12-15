"""Build a second exact executable with complete DOS Watcom 10.0a source modules."""
import argparse
from dataclasses import dataclass
from functools import cached_property, lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from compare_exe import TARGET_SHA256
from mark_watcom_aux import instrument
from restoration_build import DEFAULT_FLAGS, ROOT, TOOLS, Unit, digest, run_compiler_batch, write_json


@lru_cache(maxsize=1)
def bundled_owners():
    from build_object_images import read_inventory
    return sorted((int(r['raw_offset'], 16), r['bytes'], r.get('object') or r['binary'])
                  for group in ('matching-assembly', 'matching-routines') for r in read_inventory(group))


@dataclass(frozen=True)
class Module:
    unit: Unit
    symbol: str
    instructions: int
    prefix: int
    data: tuple
    fixture: str
    calls: tuple = ()

    @cached_property
    def raw(self):
        from verify_c_leaf import FUNCTION_ADDRESSES
        return FUNCTION_ADDRESSES[self.symbol] + 0x25600 - self.prefix

    @property
    def end(self):
        return self.raw + self.prefix + self.instructions

    @cached_property
    def prior(self):
        """An object may also supply other functions. Only omit complete spans here."""
        cursor = self.raw
        result = {}
        for pos, length, owner in bundled_owners():
            if pos >= self.end or pos + length <= self.raw:
                continue
            if pos != cursor or length <= 0 or pos + length > self.end:
                raise ValueError(f'Incomplete or overlapping input at {cursor:#x} in {self.name}')
            result[pos] = owner
            cursor += length
        if cursor != self.end:
            raise ValueError(f'Incomplete input for {self.name} at {cursor:#x}')
        return result

    @property
    def replaces(self):
        return tuple(sorted(set(self.prior.values())))

    @property
    def name(self):
        return self.unit.name + '.obj'

    def bind(self, blob, *, base=None, loaded=False):
        from bind_melee_group import bind_switch_group
        from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
        result = bind_switch_group(
            blob, base=self.raw - 0x25600 if base is None else base, loaded=loaded, symbol=self.symbol,
            prefix_size=self.prefix, data_targets={n: DATA_OFFSETS[n] for n in self.data},
            call_targets={n: FUNCTION_ADDRESSES[n] for n in self.calls})
        if len(result[0]) != self.instructions + self.prefix:
            raise ValueError(f'Wrong complete CODE size for {self.name}')
        return result


def patrol(profile, mode):
    number = ('zero', 'one', 'two', 'three', 'four', 'five', 'six')
    role = f'profile_{number[profile]}_mode_'
    flags = f'{DEFAULT_FLAGS} /dPROFILE={profile} /dMODE={mode}'
    data = ('_actor_engaged', '_actor_sprite_index', '_actor_sequence_initial', '_actor_tiles',
            '_player_sector', '_player_z', '_player_y', '_player_x', '_sprite', '_actor_visibility_timer',
            '_advance_clock', '_actor_kind', '_actor_x', '_actor_sector', '_actor_y', '_player_action')
    data += ('_actor_destinations',) if mode in (4, 5) else ('_startup_actor_waypoints', '_patrol_points')
    if mode in (3, 4):
        data += ('_actor_has_fired',)
    calls = (role + ('two_' if mode in (3, 4) else 'one_'), 'cansee_', 'updatesector_', 'move_actor_',
             'getangle_', 'abs_', 'rand_', 'play_sound_', 'labs_')
    unit = Unit('fate/actor_patrol', f'patrol{profile}{mode}', flags)
    return Module(unit, role + number[mode] + '_', {3: 1651, 4: 1641, 5: 1573, 6: 1544}[mode],
                  0, data, 'check_actor_patrol', calls)


def input_collection():
    data = (
        '_input_mode', '_key_toggle_mode', '_key_state', '_toggled_mode', '_selection',
        *(f'_selection_{n}_enabled' for n in range(1, 8)),
        *(f'_selection_{n}_stock' for n in range(2, 8)), '_selection_2_alternate_stock',
        '_key_strafe', '_key_left', '_keyboard_turn', '_key_right', '_strafe_step', '_keyboard_strafe',
        '_strafe_limit', '_key_toggle_word', '_toggled_word', '_key_reset_view', '_view_adjustment',
        '_mouse_buttons', '_mouse_dy', '_mouse_dx', '_key_forward', '_active_mouse_buttons',
        '_keyboard_forward', '_key_backward', '_key_strafe_left', '_key_strafe_right', '_local_input',
        '_cursor_mode', '_map_mode', '_cursor_x', '_cursor_y', '_map_x', '_map_scale_or_y',
        '_map_offset_y', '_mouse_motion_disabled', '_key_adjust_view', '_adjust_view_held',
        '_mouse_history_index', '_mouse_history', '_smoothed_mouse_dx',
        *(f'_key_action_{n}' for n in (0, 1, 2, 3, 4, 5, 10, 11, 12)),
        '_key_run', '_saved_mouse_buttons', '_button_latch_disabled', '_prior_action_word',
        '_button_alternate', '_primary_button_latch', '_secondary_button_latch', '_key_latched_secondary',
        '_brightness', '_brightness_palette', '_key_fifo_read', '_key_fifo_write',
    )
    return Module(Unit('fate/collect_input', 'inp100'), 'collect_input_', 3097, 0, data,
                  'check_collect_input', ('getmousevalues_', 'scale_mouse_', 'setbrightness_'))


MODULES = (
    Module(Unit('fate/sector_panning', 'pan100'), 'update_sector_panning_', 262, 48,
           ('_sector', '_pan_sectors', '_pan_sector_count', '_actor_clock'), 'check_sector_panning'),
    *(patrol(1, mode) for mode in (3, 4, 5, 6)),
    *(patrol(2, mode) for mode in (3, 4, 5)),
    input_collection(),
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


def compile_modules(kit, stage, modules=MODULES):
    pins = stage_compiler(kit, stage)
    rows = {}
    for module in modules:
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
    run_compiler_batch(stage, [m.unit for m in modules], TOOLS / 'inputs/dosbox/DOSBox.exe')
    for module in modules:
        log = (stage / (module.unit.name + '.log')).read_text(encoding='ascii')
        if 'Version 10.0a' not in log or not re.search(r',\s*0 errors', log) or 'Error!' in log:
            raise ValueError(f'Compiler diagnostics for {module.name}: {log[-512:]}')
        rows[module.name]['object_sha256'] = digest(stage / module.name)
    return dict(compiler=pins, modules=rows)


def link(build, alternatives):
    """Omit replaced spans before reading inputs. Shared objects still supply other functions."""
    from build_fate_exe import pack
    from build_object_images import CODE_RAW, CODE_SIZE, DATA_RAW, DATA_SIZE, code_images, data_images, place
    from graphics_font_dependency import GRAPH_LIBRARY

    omitted = [pos for module in alternatives for pos in module.prior]
    if len(omitted) != len(set(omitted)):
        raise ValueError('Competing alternative owners')
    parts = list(code_images(build, build / 'asm', exclude_offsets=set(omitted)))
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


def probe_modules(reference, kit, modules):
    """Test selected complete historical objects without replacing either executable."""
    from importlib import import_module
    from verify_ci_build import verify_inputs
    verify_inputs()
    with TemporaryDirectory(prefix='probe100-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        rows = compile_modules(kit, stage, modules)['modules']
        objects = {m: (stage / m.name).read_bytes() for m in modules}
        verify(reference.read_bytes(), {m: m.bind(blob) for m, blob in objects.items()}, rows)
        for m, blob in objects.items():
            import_module(m.fixture).check_generated(m, blob)
            rows[m.name]['fixture'] = m.fixture
        return rows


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
            for module in MODULES:
                import_module(module.fixture).check_generated(module, (stage / module.name).read_bytes())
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
