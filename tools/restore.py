"""Focused probes, default exact builds, and opt-in regression validation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from compare_exe import TARGET_SHA256
from restoration_build import (
    ROOT, TOOLS, load_units, select_units, compile_units, assert_fresh,
    read_provenance, current_states, is_current, write_json,
    digest, dependencies, staged_sources, INCLUDES,
)
from restoration_registry import fixtures, switch_groups, BEHAVIOR_FIXTURES
from verification_diagnostics import code_mismatch


def registrations():
    # Import the suite too: it supplies additional observed timer entries.
    from verify_c_suite import CODE_TABLES, LEAVES, OBJECT_NAMES
    from bind_x87_dispatch import DISPATCH_TABLES
    result = {}
    for symbol, (offset, size) in LEAVES.items():
        name = OBJECT_NAMES.get(symbol, symbol[:-1])
        result[symbol] = dict(object=name, raw_offset=offset, bytes=size)
    for filename, (_, base, _, parts, _) in switch_groups().items():
        for start, end, symbol, _, _ in parts:
            if symbol:
                result[symbol] = dict(object=Path(filename).stem,
                                      raw_offset=base + 0x25600 + start, bytes=end - start)
    for label, _, address, size in DISPATCH_TABLES:
        result[f'_x87_{label}_dispatch'] = dict(object='fpudisp', raw_offset=address + 0x25600,
                                                bytes=size)
    for name, (_, _, address, size, layout) in CODE_TABLES.items():
        for (start, symbol), end in zip(layout, [p for p, _ in layout[1:]] + [size], strict=True):
            result[symbol] = dict(object=name, raw_offset=address+start+0x25600, bytes=end-start)
    return result


def mixed_routine(selector):
    """Report the final physical partition, including later C placements."""
    name = selector.rstrip('_')
    if Path(name).stem in ('start_sequence', 'startseq'):
        from verify_c_leaf import LEAF_CODE_SLICES, FUNCTION_ADDRESSES
        name = 'start_sequence'
        entry = FUNCTION_ADDRESSES['start_sequence_']
        size = next(size for public, _, _, size in LEAF_CODE_SLICES.values()
                    if public == 'start_sequence_')
    elif 'profile_' in name and '_mode_' in name:
        from actor_patrol_layout import PATROLS
        public = Path(name).stem.removeprefix('update_').removeprefix('actor_') + '_'
        layout = PATROLS.get(public)
        if layout is None:
            return None
        entry, size = layout.ENTRY, layout.LENGTH
    elif Path(name).stem in ('draw2dscreen', 'draw_2d_screen', 'draw_2d_map'):
        from editor_map import ENTRY, SIZE
        name = 'draw2dscreen'
        entry, size = ENTRY, SIZE
    elif name == 'collect_input':
        from verify_c_leaf import INPUT_SELECTION_LAYOUT as layout
        entry, size = layout['original_address'], layout['original_size']
    elif name in ('inventory_panel', 'draw_inventory_panel'):
        from inventory_panel_layout import ENTRY, LENGTH
        entry, size = ENTRY, LENGTH
    else:
        # The historical object can define the complete public even when
        # the bundled build has only fragments. Exclude switch tables and
        # use the correct public for objects with multiple entry points.
        from build_watcom100a import MODULES
        bounds = [(module.raw + module.prefix - 0x25600 + lo, hi - lo)
                  for module in MODULES for lo, hi, public in module.regions
                  if name == public.rstrip('_')]
        if len(bounds) != 1:
            return None
        entry, size = bounds[0]

    # The first phase map can retain old assembly owners even after later
    # aliases or compiler contexts replace them. Use the live registrations
    # so context and batch work before regenerating the checked-in reports.
    from verify_assembly_suite import ROUTINES
    compiled = [(row['raw_offset'] - 0x25600, row['bytes'], row['object'])
                for row in registrations().values()
                if entry <= row['raw_offset'] - 0x25600 < entry + size]
    retained = [(addr, length, symbol) for symbol, _, _, addr, length, _ in ROUTINES
                if entry <= addr < entry + size]
    cursor = entry
    for address, length, _ in sorted(compiled + retained):
        if address != cursor or length <= 0:
            raise ValueError(f'Gap or overlap in {name} at {cursor:#x}')
        cursor += length
    if cursor != entry + size:
        raise ValueError(f'Incomplete partition for {name}')
    return dict(symbol=name, loaded_address=hex(entry), bytes=size,
                compiler_bytes=sum(n for _, n, _ in compiled),
                assembly_bytes=sum(n for _, n, _ in retained),
                objects={unit for _, _, unit in compiled},
                assembly_symbols={symbol for _, _, symbol in retained})


def resolve_units(selector):
    registered = registrations()
    symbol = selector if selector in registered else selector.rstrip('_') + '_'
    if symbol in registered:
        return select_units(load_units(), [registered[symbol]['object']])
    mixed = mixed_routine(selector)
    if mixed:
        return select_units(load_units(), sorted(mixed['objects']))
    normalized = selector.removeprefix('src/').removesuffix('.c')
    units = [unit for unit in load_units()
             if unit.source == normalized or unit.name == Path(selector).stem]
    if not units and '/' not in normalized and '\\' not in normalized:
        # Assembly-only production paths may already have an unlinked C draft.
        # Resolve its source stem before asking for another compiler unit.
        units = [unit for unit in load_units()
                 if Path(unit.source).name == normalized.rstrip('_')]
        if len({unit.source for unit in units}) > 1:
            raise ValueError(f'Ambiguous build source for {selector}; use its source path')
    if not units:
        # A former standalone source can now be an include of a larger unit.
        included = INCLUDES.get(normalized, normalized)
        if included in INCLUDES.values():
            all_units = load_units()
            staged = staged_sources(all_units)
            wanted = 'src/' + included + '.c'
            units = [unit for unit in all_units
                     if wanted in dependencies(ROOT / 'src' / (unit.source + '.c'), staged)]
    if not units:
        raise ValueError(f'No build unit for {selector}; register the candidate in '
                         'tools/data/restoration-units.txt first')
    return units


def interleaved_objects(retained, compiled, units):
    """Report only gaps completely tiled by actual C inventory rows.

    These neighbors can belong to different routines. Never widen the
    requested reference span or add them to the build selection.
    """
    ordered = sorted(retained, key=lambda row: int(row['raw_offset'], 16))
    by_offset = {int(row['raw_offset'], 16): row for row in compiled}
    sources = {unit.name + '.obj': 'src/' + unit.source + '.c' for unit in units}
    objects = {}
    gaps = 0
    for left, right in zip(ordered, ordered[1:]):
        if left['binary'] != right['binary']:
            continue
        pos = int(left['raw_offset'], 16) + left['bytes']
        stop = int(right['raw_offset'], 16)
        rows = []
        while pos < stop:
            row = by_offset.get(pos)
            if not row or row['bytes'] <= 0:
                break
            rows.append(row)
            pos += row['bytes']
        if pos != stop or not rows:
            continue
        gaps += 1
        for row in rows:
            name = row['object']
            obj = objects.setdefault(name, dict(object=name, source=sources.get(name),
                                                first_symbol=row['symbol'], first_raw_offset=row['raw_offset'],
                                                bytes=0, spans=0))
            obj['bytes'] += row['bytes']
            obj['spans'] += 1
    top = sorted(objects.values(), key=lambda row: (-row['bytes'], row['object']))
    return dict(gaps=gaps, spans=sum(r['spans'] for r in top), bytes=sum(r['bytes'] for r in top),
                objects=top[:8], omitted_objects=max(0, len(top) - 8))


def routine_context(selector):
    from restoration_batch import historical_choices
    from verify_assembly_suite import ROUTINES, NON_ROUTINE_UNITS
    selector_stem = Path(selector).stem.rstrip('_')
    by_assembly = selector.lower().endswith('.asm')
    mixed = mixed_routine(selector_stem if by_assembly else selector)
    assembly_scope = None
    split_bounds = None
    if by_assembly:
        # A planner source can own scattered remnants, including several different
        # routines. Use the final physical inventory after C overlaps are removed.
        source = 'src/' + Path(selector).as_posix().removeprefix('src/')
        inventory = json.loads((TOOLS / 'data/matching-assembly.json').read_bytes())
        retained = sorted((r for r in inventory['spans'] if r['source'] == source),
                          key=lambda row: int(row['raw_offset'], 16))
        if not retained:
            raise ValueError('No registered assembly spans for ' + source)
        assembly_scope = dict(source=source, spans=len(retained), bytes=sum(r['bytes'] for r in retained),
                              first_symbol=retained[0]['symbol'], last_symbol=retained[-1]['symbol'],
                              first_raw_offset=retained[0]['raw_offset'])
        retained_symbols = {r['symbol'] for r in retained}
        assembly = [row for row in ROUTINES + NON_ROUTINE_UNITS if row[0] in retained_symbols]
        # Surface related C without confusing a basename with an unrelated DOS alias.
        if mixed and not retained_symbols.intersection(mixed['assembly_symbols']):
            mixed = None
        if mixed:
            units = select_units(load_units(), sorted(mixed['objects']))
        else:
            units = [u for u in load_units() if 'src/' + u.source + '.asm' == source]
    else:
        assembly = [row for row in ROUTINES + NON_ROUTINE_UNITS
                    if row[0].rstrip('_') == selector.rstrip('_')
                    or mixed and row[0] in mixed['assembly_symbols']]
        if not assembly:
            # Split owners retain their original name as the prefix of each
            # generated fragment. Resolve those fragments for context queries.
            prefix = selector.rstrip('_') + '_'
            assembly = [row for row in ROUTINES
                        if row[0].startswith(prefix)
                        and ('_retained_' in row[0][len(prefix)-1:]
                             or '_c_' in row[0][len(prefix)-1:])]
            if assembly:
                split_bounds = (min(row[3] for row in assembly) + 0x25600,
                                max(row[3] + row[4] for row in assembly) + 0x25600)
                inventory = json.loads((TOOLS / 'data/matching-assembly.json').read_bytes())
                retained = {row['symbol'] for row in inventory['spans']}
                assembly = [row for row in assembly if row[0] in retained]
        try:
            units = resolve_units(selector)
        except ValueError:
            if not assembly:
                raise
            if split_bounds:
                related = {row['object'] for row in registrations().values()
                           if split_bounds[0] <= row['raw_offset']
                           and row['raw_offset'] + row['bytes'] <= split_bounds[1]}
                units = select_units(load_units(), sorted(related)) if related else []
            else:
                units = []
    names = {unit.name for unit in units}
    historical = historical_choices(selector, names)
    if mixed:
        # Shared objects can supply fragments to several different functions.
        # Scope the report to this function. Batch still checks every consumer.
        lo = int(mixed['loaded_address'], 16) + 0x25600
        split_bounds = lo, lo + mixed['bytes']
        historical = [m for m in historical if m.raw < split_bounds[1] and lo < m.end]
    registered = registrations()
    entries = [(symbol, row) for symbol, row in registered.items() if row['object'] in names
               and (not split_bounds or split_bounds[0] <= row['raw_offset']
                    and row['raw_offset'] + row['bytes'] <= split_bounds[1])]
    wanted = selector_stem + '_'
    entries.sort(key=lambda item: (item[0] != wanted, item[1]['raw_offset']))
    attempts_path = ROOT / 'docs/C-RESTORATION-ATTEMPTS.md'
    attempts = attempts_path.read_text(encoding='utf-8').splitlines()
    def normalize(text):
        return text.lower().replace('_', ' ').replace('-', ' ').replace('`', '')
    terms = normalize(selector_stem).split()
    needles = {normalize(selector_stem),
               *(normalize(Path(unit.source).name) for unit in units)}
    if len(terms) >= 3:
        needles.add(' '.join(terms[-2:]))
    hits = [i for i, line in enumerate(attempts)
            if any(needle and needle in normalize(line) for needle in needles)]
    attempt_lines = sorted({j for i in hits[:3]
                            for j in range(max(0, i-1), min(len(attempts), i+7))})[:24]
    source_hints = []
    paths = []
    if units:
        staged = staged_sources(load_units())
        for unit in units[:2]:
            path = ROOT / 'src' / (unit.source + '.c')
            paths.append(path)
            paths.extend(ROOT / name for name in dependencies(path, staged) if name.endswith('.c'))
    paths = sorted(dict.fromkeys(paths), key=lambda p: p.stem != selector_stem)
    for path in paths[:4]:
        lines = path.read_text(encoding='latin-1').splitlines()
        relevant = [i for i, line in enumerate(lines) if selector_stem in line][:4]
        matching = list(dict.fromkeys(relevant + [
            i for i, line in enumerate(lines) if '#pragma aux' in line]))[:8]
        source_hints.append(dict(path=path.relative_to(ROOT).as_posix(),
                                 lines=[dict(line=i+1, text=lines[i][:180]) for i in matching]))
    inventory = json.loads((TOOLS / 'data/matching-routines.json').read_text())
    spans = sorted(inventory['spans'], key=lambda row: int(row['raw_offset'], 16))
    if assembly_scope:
        assembly_scope['interleaved'] = interleaved_objects(retained, spans, load_units())
    address = (int(assembly_scope['first_raw_offset'], 16) if assembly_scope else
               entries[0][1]['raw_offset'] if entries else
               assembly[0][3] + 0x25600 if assembly else 0)
    neighbors = sorted(spans, key=lambda row: abs(int(row['raw_offset'], 16) - address))[:3]
    return dict(
        enclosing_routine=({k: value for k,value in mixed.items()
                            if k not in ('objects','assembly_symbols')} if mixed else None),
        units=[dict(source='src/'+unit.source+'.c', object=unit.name+'.obj', flags=unit.flags)
               for unit in units[:4]], omitted_units=max(0, len(units)-4),
        routines=[dict(symbol=symbol, **row) for symbol, row in entries[:12]],
        assembly=[dict(symbol=symbol, source='src/'+source, binary=binary,
                       loaded_address=hex(address), bytes=size, relocation_count=len(pointers),
                       relocation_sample={hex(site): hex(target) for site, target
                                          in sorted(pointers.items())[:12]})
                  for symbol, source, binary, address, size, pointers in assembly[:2]],
        omitted_routines=max(0, len(entries)-12), source_hints=source_hints,
        omitted_assembly=max(0, len(assembly)-2), assembly_source=assembly_scope,
        optional_watcom100a=[dict(symbol=m.symbol, source='src/'+m.unit.source+'.c', object=m.name,
                                  instruction_bytes=m.instructions, table_bytes=m.prefix, fixture=m.fixture,
                                  functions=[s for _, _, s in m.regions])
                             for m in historical],
        fixtures=[fixture.script for fixture in fixtures(names)],
        behavior_fixtures=[BEHAVIOR_FIXTURES[name] for name in sorted(names)
                           if name in BEHAVIOR_FIXTURES],
        attempts=dict(path=attempts_path.relative_to(ROOT).as_posix(),
                      lines=[dict(line=i+1, text=attempts[i]) for i in attempt_lines]),
        nearby_exact_examples=[{key: row[key] for key in ('symbol', 'object', 'raw_offset', 'bytes')}
                               for row in neighbors],
        evidence='Expected addresses, ABI bindings, and relocations remain in the independent verifiers.')


def verified_reference(path):
    blob = path.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Reference does not match the pinned FATE.EXE SHA-256')
    return blob


def verify_objects(reference, build, names):
    from le_fixups import read_le_fixups
    from leaf_batch import production_binder
    from verify_c_leaf import verify_leaf_relocations, DATA_OFFSETS, CODE_OFFSETS, FUNCTION_ADDRESSES
    from verify_c_suite import CONTROL_LEAVES, OBJECT_NAMES, verify_compiler_groups
    exe = verified_reference(reference)
    pointers = read_le_fixups(exe)['pointers']
    assert_fresh(build, names)
    verify_compiler_groups(exe, build, names)
    # Focused checks also accept earlier controls. Keep them out of the
    # placement registry, where overlapping ranges are an error.
    entries = registrations().copy()
    for symbol, (offset, size) in CONTROL_LEAVES.items():
        entries[symbol] = dict(object=OBJECT_NAMES[symbol], raw_offset=offset, bytes=size)
    rows = []
    groups = switch_groups()
    from verify_c_suite import CODE_TABLES, verify_code_table
    bind = production_binder(DATA_OFFSETS, FUNCTION_ADDRESSES, CODE_OFFSETS)
    for name in sorted(names):
        blob = (build / (name + '.obj')).read_bytes()
        selected = [(symbol, row) for symbol, row in entries.items() if row['object'] == name]
        if not selected:
            raise ValueError(f'{name}: no exact CODE registration; use full validation for DATA-only '
                             'objects, or supply --symbol, --raw-offset and --size for a research probe')
        leaves = []
        if name in CODE_TABLES:
            verify_code_table(name, blob, exe, pointers)
        elif name == 'fpudisp':
            from bind_x87_dispatch import verify_dispatch_tables
            verify_dispatch_tables(blob, exe, pointers)
        elif name + '.obj' in groups:
            binder, base, size, _, counts = groups[name + '.obj']
            code, data_refs, code_refs, calls = binder(blob)
            if (len(data_refs), len(code_refs), len(calls)) != counts:
                raise ValueError('Switch-group binding inventory differs: '+name)
            expected = exe[base+0x25600:base+0x25600+size]
            if code != expected:
                raise ValueError(code_mismatch(name, code, expected, base))
            verify_leaf_relocations(code, data_refs | code_refs, pointers, base, code_bindings=code_refs)
            # As in build_object_images, an object may also supply routines
            # outside its contiguous switch group. Check those leaves too.
            start = base + 0x25600
            leaves = [(symbol, row) for symbol, row in selected
                      if not (start <= row['raw_offset']
                              and row['raw_offset'] + row['bytes'] <= start + size)]
        else:
            leaves = selected
        for symbol, row in leaves:
            offset, size = row['raw_offset'], row['bytes']
            code_refs = {}
            code, refs = bind(blob, symbol, offset-0x25600, code_refs)
            expected = exe[offset:offset+size]
            if code != expected:
                raise ValueError(code_mismatch(symbol, code, expected, offset-0x25600))
            verify_leaf_relocations(code, refs, pointers, offset-0x25600, code_bindings=code_refs)
        rows.extend(dict(symbol=symbol, **row) for symbol, row in selected)
    return rows


def research_probe(args, unit):
    from le_fixups import read_le_fixups
    from verify_c_leaf import (
        bind_leaf_details, verify_leaf_relocations, DATA_OFFSETS, CODE_OFFSETS, FUNCTION_ADDRESSES,
    )
    exe = verified_reference(args.reference)
    address = args.raw_offset - 0x25600
    if args.size <= 0 or args.raw_offset < 0x35600 or args.raw_offset + args.size > 0x35600 + 414639:
        raise ValueError('Research span must lie entirely in CODE')
    refs = {}
    code, bindings = bind_leaf_details(
        (args.build / (unit.name + '.obj')).read_bytes(), args.symbol,
        DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES,
        absolute_code=CODE_OFFSETS, code_bindings=refs)
    expected = exe[args.raw_offset:args.raw_offset+args.size]
    if code != expected:
        raise ValueError(code_mismatch(args.symbol, code, expected, address))
    verify_leaf_relocations(code, bindings, read_le_fixups(exe)['pointers'],
                            address, code_bindings=refs)
    return [dict(symbol=args.symbol, raw_offset=args.raw_offset, bytes=args.size,
                 object=unit.name, research_only=True)]


def focused_code(names, data):
    """A verified DATA contribution does not discharge any registered CODE."""
    if not data:
        return set(names)
    from verify_c_suite import CONTROL_LEAVES, OBJECT_NAMES
    owners = {row['object'] for row in registrations().values()}
    owners.update(OBJECT_NAMES[symbol] for symbol in CONTROL_LEAVES)
    return set(names) - (set(data) - owners)


def targeted(args, names):
    from validation_workflow import (
        ensure_dependencies, python_environment, StageRunner, run_fixtures, validation_inputs,
    )
    exe = verified_reference(args.reference)
    snapshot = validation_inputs()
    args.build.mkdir(parents=True, exist_ok=True)
    report_path = args.build / 'targeted-validation.json'
    write_json(report_path, dict(status='pending', mode='targeted'))
    selected = fixtures(set(names)) if args.fixtures else []
    build_names=set(names)
    for fixture in selected:
        build_names.update(fixture.objects)
    result = compile_units(args.build, sorted(build_names), incremental=True)
    data = {}
    if args.command == 'probe' and args.symbol:
        rows = research_probe(args, select_units(load_units(), names)[0])
    else:
        from verify_animation_defaults import SCALAR_OBJECTS
        for name in sorted(SCALAR_OBJECTS.keys() & set(names)):
            assert_fresh(args.build, {name})
            data[name] = SCALAR_OBJECTS[name](exe, (args.build / (name + '.obj')).read_bytes())
        import verify_hmi_state
        import verify_menu_records
        import verify_plain_data
        import verify_runtime_tables
        for verifier in (verify_hmi_state, verify_menu_records, verify_plain_data, verify_runtime_tables):
            for name in sorted(set(verifier.UNITS).intersection(names)):
                assert_fresh(args.build, {name})
                parts = verifier.verify(name, exe, (args.build / (name + '.obj')).read_bytes())
                data[name] = dict(bytes=sum(part['bytes'] for part in parts), spans=parts)
        if 'rtdefs' in names:
            from verify_runtime_data_defaults import verify as verify_runtime_defaults
            assert_fresh(args.build, {'rtdefs'})
            parts = verify_runtime_defaults(exe, (args.build / 'rtdefs.obj').read_bytes())
            data['rtdefs'] = dict(bytes=sum(part['bytes'] for part in parts), spans=parts)
        from verify_initialized_suite import verify_crt_records, verify_descriptors
        for name, check in (('dosdesc', verify_descriptors), ('crtinitr', verify_crt_records)):
            if name in names:
                assert_fresh(args.build, {name})
                table = check(exe, (args.build / (name + '.obj')).read_bytes())
                data[name] = dict(bytes=table['bytes'], spans=[table])
        code = focused_code(names, data)
        rows = verify_objects(args.reference, args.build, code) if code else []
        if 'keyunit' in code:
            # The same object supplies complete CODE, CONST and _DATA segments.
            from verify_key_bindings import verify
            parts = verify(exe, (args.build / 'keyunit.obj').read_bytes())
            data['keyunit'] = dict(bytes=sum(part['bytes'] for part in parts), spans=parts)
    # Byte/LE verification needs only stdlib; install/reuse emulator dependencies
    # only when fixtures are requested and this object has a registered fixture.
    checks = []
    cache = None
    if selected:
        dependencies = ensure_dependencies(args.dependencies)
        print(f'Dependencies: {dependencies}')
        runner = StageRunner(args.build, python_environment(dependencies))
        if any('{asm}' in arg for fixture in selected for arg in fixture.arguments):
            runner.python('targeted-assembly', TOOLS / 'build_assembly.py',
                          TOOLS / 'inputs/nasm/nasm.exe', args.build / 'asm', '--incremental')
        if getattr(args, 'reuse_checks', False):
            from development_cache import FixtureCache
            from validation_workflow import dependency_files
            cache = FixtureCache(args.build, args.reference, snapshot, dependency_files(dependencies))
        checks = run_fixtures(runner, args.reference, set(names), args.jobs, cache=cache)
    assert_fresh(args.build, build_names)
    if validation_inputs() != snapshot:
        raise ValueError('Sources or validation tools changed during the probe; rerun it')
    if cache is not None:
        cache.commit()
    report = dict(
        reused_fixtures=sorted(cache.hits) if cache else [],
        status='passed', mode='targeted', whole_image_verified=False,
        reference_sha256=TARGET_SHA256, routines=rows, initialized_data=data, fixtures=checks,
        fixtures_requested=args.fixtures, compile=result,
        validation_inputs=snapshot,
        unit_keys={name: row['key'] for name, row in assert_fresh(args.build, build_names).items()})
    write_json(report_path, report)
    print(f'PASS: {len(rows)} exact CODE spans, {len(data)} DATA objects, {len(checks)} fixtures; {report_path}')
    if not checks:
        print('Bytes and LE sites/targets only; '
              + ('no behavioral fixture registered.' if args.fixtures
                 else 'behavioral fixtures skipped (opt in with --fixtures).'))
    return report


def behavior(args):
    from validation_workflow import ensure_dependencies, python_environment, StageRunner, validation_inputs
    verified_reference(args.reference)
    units = resolve_units(args.routine)
    if len(units) != 1 or units[0].name not in BEHAVIOR_FIXTURES:
        raise ValueError('No behavior-only fixture registered for this selection')
    unit = units[0]
    snapshot = validation_inputs()
    args.build.mkdir(parents=True, exist_ok=True)
    report = args.build / 'behavior-validation.json'
    write_json(report, dict(status='pending', mode='behavior-only', inventory_eligible=False))
    if args.object is None:
        compile_units(args.build, [unit.name], incremental=True)
        obj = args.build / (unit.name + '.obj')
    else:
        obj = args.object.resolve()
    object_hash = digest(obj)
    runner = StageRunner(args.build, python_environment(ensure_dependencies(args.dependencies)))
    options = ['--case-file', args.case_file.resolve()] if args.case_file else []
    runner.python(
        'behavior-' + unit.name, TOOLS / (BEHAVIOR_FIXTURES[unit.name] + '.py'),
        args.reference, obj, '--behavior-only', '--seed', str(args.seed),
        '--random-cases', str(args.random_cases), '--output', report,
        '--failure-output', args.build / 'behavior-failure.json', *options)
    if digest(obj) != object_hash or validation_inputs() != snapshot:
        write_json(report, dict(status='stale', mode='behavior-only', inventory_eligible=False))
        raise ValueError('Candidate or validation inputs changed during behavioral checks')
    print(f'PASS: behavior only; exact bytes/LE sites are NOT qualified. Report: {report}')


def whole_build(args):
    options = ['--resume'] if args.build.exists() and not args.clean else []
    options.append('--full' if args.full else '--exact')
    if getattr(args, 'reuse_checks', False):
        options.append('--reuse-checks')
    if args.reference:
        options.extend(('--reference', str(args.reference.resolve())))
    if args.watcom100a:
        options.extend(('--watcom100a', str(args.watcom100a.resolve())))
    if args.smoke:
        options.append('--smoke')
    if args.dependencies:
        options.extend(('--dependencies', str(args.dependencies)))
    return subprocess.call([
        sys.executable, str(TOOLS / 'verify_ci_build.py'), '--build', str(args.build),
        '--jobs', str(args.jobs), *options], cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    doctor = commands.add_parser('doctor', help='Check the interpreter and pinned tool inputs')
    doctor.add_argument('--build', type=Path, help='Also check freshness of a completed exact/full build')
    context = commands.add_parser('context', help='Print bounded routine-specific context')
    context.add_argument('routine')
    context.add_argument('--reference', type=Path,
                         help='Include target disassembly and LE relocations from pinned FATE.EXE')
    context.add_argument('--ghidra-dir', type=Path,
                         help='Export a new analysis directory directly under work/ (requires --reference)')
    context.add_argument('--rea-span', action='store_true',
                         help='Also export a raw x86 routine for REA (requires --ghidra-dir)')
    context.add_argument('--dependencies', type=Path,
                         help='Directory containing the pinned Capstone package')
    probe = commands.add_parser('probe', help='Compile one unit and check bytes/LE targets')
    probe.add_argument('routine')
    probe.add_argument('--symbol', help='Unregistered research public (does not update inventories)')
    probe.add_argument('--raw-offset', type=lambda value: int(value, 0))
    probe.add_argument('--size', type=lambda value: int(value, 0))
    behavioral = commands.add_parser('behavior', help='Test nonmatching candidates without exact acceptance')
    behavioral.add_argument('routine')
    behavioral.add_argument('--object', type=Path, help='Use an existing research object instead of compiling')
    behavioral.add_argument('--seed', type=lambda value: int(value, 0), default=0xFACE)
    behavioral.add_argument('--random-cases', type=int, default=48)
    behavioral.add_argument('--case-file', type=Path)
    import watcom_sweep
    sweep = commands.add_parser('sweep', help='Group private whole-unit Watcom candidates and stop on repeats')
    watcom_sweep.configure(sweep)
    batch_check = commands.add_parser('batch', help='Accumulate focused checks, then run one full validation')
    batch_check.add_argument('routines', nargs='*', help='One or more routine or object selectors')
    batch_check.add_argument('--finish', action='store_true', help='Run all tests on the frozen batch')
    batch_check.add_argument('--watcom100a', type=Path, help='Include the pinned local historical kit')
    batch_check.set_defaults(full=True, clean=False, smoke=False, fixtures=True)
    validate = commands.add_parser('validate')
    modes = validate.add_mutually_exclusive_group()
    modes.add_argument('--exact', action='store_true',
                       help='Fresh whole-image acceptance without regression suites (default)')
    modes.add_argument('--changed', action='store_true', help='Requires an existing provenance baseline')
    modes.add_argument('--full', action='store_true',
                       help='Also run tooling tests, compiler regressions, inventories and fixtures')
    validate.add_argument('--watcom100a', type=Path,
                          help='Also build with the specified DOS Watcom 10.0a kit for supported units')
    validate.add_argument('--clean', action='store_true', help='Uncached exact/full build in a NEW directory')
    validate.add_argument('--smoke', action='store_true',
                          help='Opt into DOSBox game smoke (requires --full)')
    for command in (probe, validate):
        command.add_argument('--fixtures', action='store_true',
                             help='Run affected behavioral fixtures with probe/--changed')
    sweep.add_argument('--build', type=Path, required=True, help='Separate research directory under work/')
    sweep.add_argument('--reference', type=Path)
    for command in (probe, validate, behavioral, batch_check):
        command.add_argument('--build', type=Path, default=ROOT / 'work/restoration-build')
        command.add_argument('--reference', type=Path,
                             help='Pinned original or a previously verified FATE.EXE (required for probes)')
        command.add_argument('--dependencies', type=Path)
        command.add_argument('--jobs', type=int, choices=range(1, 9), default=1)
    for command in (batch_check, validate):
        command.add_argument('--reuse-checks', action='store_true',
                             help='Development only: reuse verified results in a focused batch or resumed validation')
    args = parser.parse_args()
    if getattr(args, 'reuse_checks', False) and (getattr(args, 'finish', False)
            or getattr(args, 'clean', False) or getattr(args, 'smoke', False)
            or getattr(args, 'changed', False)):
        parser.error('--reuse-checks is for development only, not finish, clean, smoke or changed')
    try:
        if sys.flags.optimize:
            raise ValueError('Validation requires assertions; do not use Python -O')
        if args.command == 'doctor':
            from verify_ci_build import verify_inputs
            print(f'Python: {sys.executable} ({sys.version.split()[0]})')
            if sys.version_info[:2] != (3, 12):
                raise ValueError('Use 64-bit Python 3.12 for the pinned test wheels')
            verify_inputs()
            print(f'PASS: pinned inputs; {len(load_units())} compiler units; {len(fixtures())} fixtures')
            print('PowerShell: ' + (shutil.which('pwsh') or 'not on PATH (optional for exact builds)'))
            if args.build:
                from validation_workflow import validation_inputs
                build = args.build.resolve()
                report = json.loads((build / 'validation.json').read_text(encoding='utf-8'))
                if (report.get('status') != 'passed' or report.get('mode') not in ('exact', 'full')
                        or report.get('validation_inputs') != validation_inputs()):
                    raise ValueError('Build validation is missing, incomplete, or stale; rerun validate')
                artifacts = report.get('artifact_hashes', {})
                if not artifacts or any(digest(build / name) != value for name, value in artifacts.items()):
                    raise ValueError('Validated build artifacts changed; rerun validate')
                assembly = json.loads((build / 'asm/assembly-build.json').read_text(encoding='utf-8'))
                if any(digest(build / 'asm' / row['binary']) != row['binary_sha256']
                       for row in assembly['units']):
                    raise ValueError('Validated assembly output changed; rerun validate')
                assert_fresh(build)
                verified_reference(build / 'FATE.EXE')
                print(f'PASS: completed {report["mode"]} validation is current')
            return
        if args.command == 'context':
            if args.rea_span and not args.ghidra_dir:
                raise ValueError('--rea-span requires --ghidra-dir')
            if args.ghidra_dir and not args.reference:
                raise ValueError('--ghidra-dir requires --reference')
            if args.dependencies:
                sys.path.insert(0, str(args.dependencies.resolve()))
            context = routine_context(args.routine)
            if args.reference:
                from restoration_context import add_reference_context
                add_reference_context(context, args.routine,
                                      verified_reference(args.reference), args.ghidra_dir,
                                      rea_span=args.rea_span)
            print(json.dumps(context, indent=2))
            return
        args.build = args.build.resolve()
        if args.build.parent != ROOT / 'work' or not re.fullmatch(r'[A-Za-z0-9_-]+', args.build.name):
            raise ValueError('--build must be a named directory directly under work/')
        if args.command == 'sweep':
            raise SystemExit(watcom_sweep.run(args))
        if args.command == 'validate' and args.smoke and not args.full:
            raise ValueError('--smoke requires --full')
        if args.command == 'validate' and args.changed and args.watcom100a:
            raise ValueError('--watcom100a requires whole-image validation')
        if args.command == 'validate' and not args.changed:
            if args.fixtures:
                raise ValueError('--fixtures requires probe or validate --changed; use --full for all fixtures')
            raise SystemExit(whole_build(args))
        if args.reference is None:
            raise ValueError('--reference is required for targeted checks')
        args.reference = args.reference.resolve()
        if args.command == 'batch':
            from restoration_batch import batch
            from verify_ci_build import reference_bytes
            reference_bytes(args.reference, args.build / 'FATE.EXE')
            raise SystemExit(batch(args, resolve_units, targeted, whole_build))
        if args.command == 'behavior':
            behavior(args)
            return
        if args.command == 'probe':
            provided = (args.symbol is not None, args.raw_offset is not None, args.size is not None)
            if any(provided) and not all(provided):
                raise ValueError('Research probes require --symbol, --raw-offset, and --size together')
            units = resolve_units(args.routine)
            if len(units) != 1 and (any(provided) or mixed_routine(args.routine) is None):
                raise ValueError('Choose a single variant by its DOS object name')
            names = [unit.name for unit in units]
        else:
            if args.clean:
                raise ValueError('--clean requires an exact or full build, not --changed')
            previous = read_provenance(args.build)
            if not previous.get('tools'):
                raise ValueError('No provenance baseline; run validate first')
            states = current_states(load_units(), previous['tools'])
            names = [name for name, state in states.items()
                     if not is_current(args.build, name, state, previous['units'])]
            if not names:
                print('No changed compiler units; no validation performed.')
                return
        targeted(args, names)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f'FAIL: {error}\n')


if __name__ == '__main__':
    main()
