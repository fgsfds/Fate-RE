"""Bounded research sweeps for complete, self-contained Watcom translation units."""
from functools import partial
from hashlib import sha256
import inspect
import json
import subprocess
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
import time

import restoration_build as rb

DOSBOX = rb.TOOLS / 'inputs/dosbox/DOSBox.exe'
COMPILER = rb.TOOLS / 'inputs/watcom/binw'


DEBUG_ONLY_SEGMENT_CLASSES = frozenset({'DEBSYM', 'DEBTYP'})


def has_non_code_payload(segments):
    """Reject initialized data while allowing compiler-only OMF debug records."""
    return any(segment and segment['cls'] not in DEBUG_ONLY_SEGMENT_CLASSES
               and segment['data'] for segment in segments[2:])

def configure(command):
    command.add_argument('sources', nargs='+', type=Path, help='Standalone C files or flat directories, control first')
    command.add_argument('--rekit', type=Path, required=True, help='Trusted matching-decomp scripts/rekit.py')
    versions = command.add_mutually_exclusive_group()
    versions.add_argument('--watcom100a', type=Path, help='Try this local DOS kit before the bundled 10.5')
    versions.add_argument('--watcom100a-only', type=Path, metavar='KIT',
                          help='Use just the pinned 10.0a kit after comparing both versions')
    command.add_argument('--flags', default=rb.DEFAULT_FLAGS, help='One trusted Watcom profile for this sweep')
    command.add_argument('--chunk', type=int, default=16, help='1 to 125 units per windowless DOSBox run')
    command.add_argument('--keep-going', action='store_true',
                         help='Report rejected sources separately in research batches and still exit 1')
    command.add_argument('--patience', type=int, default=32, help='Consecutive repeated outputs before stopping, 0 disables')
    command.add_argument('--control', type=Path, help='Compare complete OMF CODE against this control object')
    command.add_argument('--all-code', action='store_true',
                         help='Group all CODE segments for per-function output such as /zm')
    command.add_argument('--include-bss', action='store_true',
                         help='Group by CODE and uninitialized storage layout, including for --control')
    command.add_argument('--symbol', help='Whole function public for a pinned executable comparison')
    command.add_argument('--raw-offset', type=lambda value: int(value, 0))
    command.add_argument('--size', type=lambda value: int(value, 0))


def compiler_kits(args):
    if args.watcom100a_only:
        return (args.watcom100a_only,)
    return (args.watcom100a, None) if args.watcom100a else (None,)


def candidates(paths):
    """Stage a stable guest filename per input. Paths and aliases remain in the report."""
    groups = {}
    for item in paths:
        files = [item]
        if item.is_dir():
            files = sorted((f for f in item.iterdir() if f.suffix.lower() == '.c' and f.is_file()),
                           key=lambda p: [int(x) if x.isdigit() else x for x in re.split('([0-9]+)', p.name)])
        if not files:
            raise ValueError(f'No C files in {item}')
        for path in files:
            data = path.read_bytes()
            if not data or path.suffix.lower() != '.c':
                raise ValueError(f'Expected nonempty C source: {path}')
            logical = re.sub(rb'\\\r?\n', b'', data)
            if re.search(rb'^\s*#\s*include|\b__(?:DATE|TIME|TIMESTAMP)__', logical, re.I | re.M):
                raise ValueError(f'Sweep requires a self-contained, time-independent unit: {path}')
            key = sha256(data).hexdigest()
            groups.setdefault(key, []).append(str(path.resolve()))
    return groups


def compiler_pins(kit):
    if not kit:
        return rb.tool_identity(COMPILER, DOSBOX, '105')
    pins = json.loads((rb.TOOLS / 'data/watcom100a-compiler.json').read_bytes())
    for name, expected in pins.items():
        if rb.digest(kit / name) != expected:
            raise ValueError(f'Invalid 10.0a input: {name}')
    return {**pins, 'dosbox': rb.DOSBOX_HASH}


def cached(folder, state):
    """A damaged cache is a miss. A previous report never qualifies a new output."""
    try:
        receipt = json.loads((folder / 'record.json').read_bytes())
        return (receipt['identity'] == state and rb.digest(folder / 'source.c') == state['source']
                and rb.digest(folder / 'code.obj') == receipt['object']
                and rb.digest(folder / 'compile.log') == receipt['log'])
    except (OSError, ValueError, KeyError, TypeError):
        return False


def compile_chunk(build, jobs, kit, *, trials=None):
    from build_watcom100a import stage_compiler
    with TemporaryDirectory(prefix='sweep-', dir=build) as temp:
        stage = Path(temp)
        if kit:
            stage_compiler(kit, stage)
        else:
            for name in ('wcc386.exe', 'w32run.exe'):
                shutil.copyfile(COMPILER / name, stage / name)
            rb.tool_identity(stage, DOSBOX, '105')
        units = [unit for unit, _, _, _ in jobs]
        if len({unit.name for unit in units}) != len(units):
            raise ValueError('Guest filename collision. Reduce --chunk.')
        for unit, source, _, state in jobs:
            staged = stage / unit.filename
            shutil.copyfile(source, staged)
            if rb.digest(staged) != state['source']:
                raise ValueError(f'Source changed while staging {source}')
        try:
            # The guest exits before any log or object is processed.
            rejected = {}
            if trials:
                rb.run_compiler_batch(stage, units, DOSBOX, trials=True)
                outcome = trials(stage, '10.0a' if kit else '10.5', [unit.name for unit in units])
                rejected = outcome['rejected']
            else:
                rb.run_compiler_batch(stage, units, DOSBOX)
            for unit in units:
                if unit.name in rejected:
                    continue
                log = (stage / (unit.name + '.log')).read_text(encoding='ascii', errors='replace')
                if ('Version ' + ('10.0a' if kit else '10.5') not in log
                        or 'Error!' in log or not re.search(r',\s*0 errors', log)):
                    raise ValueError(f'Compiler diagnostics for {unit.name}: {log[-512:]}')
        except (ValueError, OSError, subprocess.SubprocessError):
            for log in stage.glob('*.log'):
                shutil.copyfile(log, build / ('failed-' + log.name))
            raise
        for unit, _, folder, state in jobs:
            if unit.name in rejected:
                name = f"rejected-{state['profile']}-{folder.name}.log"
                if (build / name).resolve() != build / name:
                    raise ValueError('Unexpected rejection log path')
                shutil.copyfile(stage / (unit.name + '.log'), build / name)
                rejected[unit.name]['log'] = name
                continue
            folder.mkdir(exist_ok=True)
            for name, dst in ((unit.filename, 'source.c'), (unit.name + '.obj', 'code.obj'),
                              (unit.name + '.log', 'compile.log')):
                shutil.copyfile(stage / name, folder / dst)
            rb.write_json(folder / 'record.json', dict(identity=state, object=rb.digest(folder / 'code.obj'),
                                                       log=rb.digest(folder / 'compile.log')))
        return rejected


def group_signature(signature, include_bss, all_code=False):
    if not (include_bss or all_code):
        return signature
    options = {}
    for key, enabled, version in (('include_bss', include_bss, '2.5.161'), ('all_code', all_code, '2.5.197')):
        if enabled:
            if key not in inspect.signature(signature).parameters:
                raise ValueError(f'--{key.replace("_", "-")} requires matching-decomp {version} or newer')
            options[key] = True
    return partial(signature, **options)


def comparison(args, signature):
    """Use the project's existing symbolic binder. Never normalize branch or operand bytes."""
    fields = (args.reference, args.symbol, args.raw_offset, args.size)
    if all(x is None for x in fields):
        if not args.control:
            return {}, None
        raw = args.control.read_bytes()
        control = signature(raw)
        field = 'same_code_and_bss' if args.include_bss else 'same_code_scope'
        return dict(control_sha256=sha256(raw).hexdigest()), lambda blob, key: {field: key == control}
    if getattr(args, 'all_code', False):
        raise ValueError('--all-code accepts an object control, not a single reference range')
    if (args.control or any(x is None for x in fields) or not args.symbol or args.size <= 0
            or not 0x35600 <= args.raw_offset < args.raw_offset + args.size <= 0x35600 + 414639):
        raise ValueError('Use --control alone or --reference --symbol --raw-offset --size for a whole CODE unit')
    from compare_exe import TARGET_SHA256
    from le_fixups import read_le_fixups
    from verify_c_leaf import (bind_leaf_details, verify_leaf_relocations, DATA_OFFSETS, CODE_OFFSETS,
                               FUNCTION_ADDRESSES, parsed_leaf_object, LEAF_CODE_SLICES)
    original = args.reference.read_bytes()
    if sha256(original).hexdigest() != TARGET_SHA256:
        raise ValueError('Unpinned sweep reference')
    pointers = read_le_fixups(original)['pointers']
    address = args.raw_offset - 0x25600
    expected = original[args.raw_offset:args.raw_offset+args.size]

    def check(blob, key):
        try:
            segments, publics, _, _, _ = parsed_leaf_object(blob)
            if (publics != ((1, 0, args.symbol),) or args.symbol in LEAF_CODE_SLICES
                    or has_non_code_payload(segments)):
                raise ValueError('Expected one complete CODE public at offset zero, with no other payload')
            codes = {}
            body, refs = bind_leaf_details(blob, args.symbol, DATA_OFFSETS, address=address,
                                          functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS,
                                          code_bindings=codes)
            if len(body) != len(segments[1]['data']):
                raise ValueError('A partial binding cannot represent a complete translation unit')
        except ValueError as exc:
            return dict(error=str(exc), bytes_equal=False, le_equal=None)
        result = dict(bytes_equal=body == expected, size=len(body), le_equal=None,
                      differing_bytes=abs(len(body)-len(expected))+sum(a != b for a, b in zip(body, expected)))
        if len(body) == len(expected):
            try:
                verify_leaf_relocations(body, refs, pointers, address, code_bindings=codes)
                result['le_equal'] = True
            except ValueError as exc:
                result.update(le_equal=False, error=str(exc))
        return result

    return dict(reference_sha256=TARGET_SHA256, symbol=args.symbol, raw_offset=args.raw_offset, size=args.size), check


def profile(args, sources, kit, signature, group_type, check):
    name = '100a' if kit else '105'
    identity = dict(tools=compiler_pins(kit), profile=name, flags=args.flags,
                    timezone=list(time.tzname), driver=rb.digest(rb.__file__), sweep=rb.digest(__file__))
    if kit:
        identity['staging'] = rb.digest(rb.TOOLS / 'build_watcom100a.py')
    trials = getattr(args, 'trial_checker', None)
    if trials:
        identity['trial_checker'] = rb.digest(sys.modules[trials.__module__].__file__)
    seen, rows, runs = group_type(), {}, 0
    rejected = []
    hits = 0
    keys = list(sources)
    stop = None
    for start in range(0, len(keys), args.chunk):
        batch = []
        for key in keys[start:start+args.chunk]:
            unit = rb.Unit('probe', 'p'+key[:7], args.flags)
            state = dict(identity, source=key, command=unit.command)
            folder = args.build / sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()
            if folder.resolve() != folder or any(
                    (folder / f).resolve() != folder / f for f in ('code.obj', 'source.c', 'compile.log', 'record.json')):
                raise ValueError('Unexpected sweep cache path')
            batch.append((unit, Path(sources[key][0]), folder, state))
        pending = [job for job in batch if not cached(job[2], job[3])]
        hits += len(batch)-len(pending)
        failures = {}
        if pending:
            if trials:
                failures = compile_chunk(args.build, pending, kit, trials=trials)
            else:
                compile_chunk(args.build, pending, kit)
            runs += 1
        for unit, _, folder, state in batch:
            if unit.name in failures:
                rejected.append(dict(source_sha256=state['source'], paths=sources[state['source']],
                                     guest=unit.name, **failures[unit.name]))
                continue
            blob = (folder / 'code.obj').read_bytes()
            key = signature(blob)
            if seen.add(key):
                row = rows[key] = dict(signature=key, representative=str(folder / 'code.obj'), inputs=[])
                if check:
                    row['comparison'] = check(blob, key)
            rows[key]['inputs'].append(dict(source_sha256=state['source'], paths=sources[state['source']],
                                            object_sha256=sha256(blob).hexdigest(), folder=folder.name))
        # Do not abandon a running compiler or apply a plateau to another profile.
        if seen.total + len(rejected) < len(keys) and args.patience and seen.repeats >= args.patience:
            stop = 'consecutive repeated outputs'
            break
    def priority(row):
        result = row.get('comparison', {})
        match = (result.get('same_code_scope') or result.get('same_code_and_bss')
                 or result.get('bytes_equal') and result.get('le_equal'))
        return not match, result.get('le_equal') is not True, result.get('differing_bytes', float('inf'))

    return dict(profile=name, **seen.summary(), cache_hits=hits, compiled=seen.total-hits,
                launches=runs, stop=stop, rejected=rejected, unvisited=keys[seen.total+len(rejected):],
                outputs=sorted(rows.values(), key=priority))


def run(args):
    if not 1 <= args.chunk <= 125 or args.patience < 0:
        raise ValueError('Choose a chunk size of 1 to 125 and nonnegative patience')
    flags = args.flags.split()
    if not flags or not all(re.fullmatch(r'/[A-Za-z0-9_]+(?:=[A-Za-z0-9_]+)?', f) for f in flags):
        raise ValueError('Unsafe Watcom flags')
    args.flags = ' '.join(flags)
    if len(args.flags) > 85:
        raise ValueError('Watcom flags exceed the guest command budget')
    root = args.rekit.resolve()
    if root.name != 'rekit.py' or not root.is_file() or not (root.parent / 'probe_groups.py').is_file():
        raise ValueError('Use matching-decomp 2.5.45 or newer with omf-groups')
    sys.path.insert(0, str(root.parent))
    from probe_groups import omf_signature, OutputGroups
    signature = group_signature(omf_signature, args.include_bss, args.all_code)
    scope = ('all CODE' if args.all_code else 'CODE') + ('+BSS' if args.include_bss else '')
    if args.keep_going:
        try:
            from dos_results import watcom_trials
        except ImportError as exc:
            raise ValueError('--keep-going requires matching-decomp 2.5.156 or newer') from exc
        args.trial_checker = watcom_trials
    if rb.digest(DOSBOX) != rb.DOSBOX_HASH:
        raise ValueError('Unpinned DOSBox')
    sources = candidates(args.sources)
    target, check = comparison(args, signature)
    report = args.build / 'sweep.json'
    if args.build.exists() and (not report.is_file() or json.loads(report.read_bytes()).get('kind') != 'watcom-sweep'):
        raise ValueError('Use a new sweep directory or a previous sweep, separate from the exact build')
    args.build.mkdir(exist_ok=True, parents=True)
    state = dict(kind='watcom-sweep', status='pending', production_qualified=False, target=target,
                 sources=sum(map(len, sources.values())), distinct_inputs=len(sources), source_paths=sources,
                 flags=args.flags, include_bss=args.include_bss, all_code=args.all_code,
                 chunk=args.chunk, patience=args.patience, keep_going=args.keep_going, profiles=[])
    rb.write_json(report, state)
    for kit in compiler_kits(args):
        result = profile(args, sources, kit, signature, OutputGroups, check)
        state['profiles'].append(result)
        rb.write_json(report, state)
        print(f"{result['profile']}: {result['compiled']} compiled, {result['cache_hits']} cached, "
              f"{result['new_outputs']} unique {scope} outputs, {result['repeats']} repeats, "
              f"{len(result['rejected'])} rejected, {len(result['unvisited'])} unvisited")
        if check and result['outputs']:
            best = result['outputs'][0]
            print(f'Best {scope} representative:', best['representative'], best['comparison'])
    if any(rb.digest(path) != key for key, paths in sources.items() for path in paths):
        raise ValueError('Sweep inputs changed while compiling')
    state['status'] = ('stopped' if any(p['unvisited'] for p in state['profiles']) else
                       'rejected' if any(p['rejected'] for p in state['profiles']) else 'complete')
    rb.write_json(report, state)
    print(f"Research only. {state['status']}: {report}")
    return 0 if state['status'] == 'complete' else 1
