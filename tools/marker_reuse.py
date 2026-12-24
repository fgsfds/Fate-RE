"""Reuse only independently verified compiler outputs in isolated marker builds."""
import json
import re
from shutil import copy2

from restoration_build import dependencies, digest, load_units, staged_sources, write_json

MANIFEST = 'marker-cache.json'
COMMAND = re.compile(r'wcc386 (\w{1,8}\.c) (.+) /fo=(\w{1,8})\.obj > \3\.log', re.I)
# Accept the pinned compiler's ordinary switches and explicit -d definitions.
FLAGS = re.compile(r'(?:/(?:[345]r|s|r|ms|zm|fpc|fpi87|o[a-z]+|bt=dos|d\w+(?:=[-\w]+)?)\s*)+', re.I)


def long_includes(sources):
    """Map inactive long spellings to actual staged files, never to the source tree."""
    choices = {}
    for short, original in staged_sources(load_units()).items():
        if short in sources and original.name.lower() not in sources:
            # The same file can be both an include and a standalone compilation.
            # Prefer the registered include. Reject ambiguous source basenames.
            choices.setdefault(original.name, {}).setdefault(original, sources[short])
    return {name: next(iter(files.values())) for name, files in choices.items() if len(files) == 1}


def marker_inputs(directory, dosbox, commands):
    """Use the instrumented DOS files, including generated units and nested includes."""
    directory = directory.resolve()
    tools = {name: digest(directory / name) for name in ('wcc386.exe', 'w32run.exe')}
    tools['dosbox'] = digest(dosbox)
    config = (directory / 'count.conf').read_text(encoding='ascii')
    tools['config'] = config.replace(f'mount c "{directory.as_posix()}"', 'mount c "<stage>"')
    sources = {p.name.lower(): p for p in directory.iterdir()
               if p.suffix.lower() in ('.c', '.h', '.inc') and p.is_file()}
    # Dynamic macros and nonliteral includes must not become stable keys.
    unsafe = {name for name, path in sources.items()
              if re.search(rb'__(?:DATE|TIME|TIMESTAMP)__|#\s*include\b(?![ \t]+["<])',
                           path.read_bytes())}
    keys = {}
    seen = set()
    # A containing conditional can also exclude both branches. Hash both
    # spellings and the complete command instead of interpreting #ifdef.
    extended = {**sources, **long_includes(sources)}
    for command in commands:
        match = COMMAND.fullmatch(command)
        if not match:
            raise ValueError('Unexpected marker command: ' + command)
        source, flags, name = match.groups()
        name = name.lower()
        if name in seen:
            raise ValueError('Duplicate marker output: ' + name)
        seen.add(name)
        if not FLAGS.fullmatch(flags):
            continue
        used = {}
        try:
            files = dependencies(sources[source.lower()], extended, aliases=used, root=directory)
        except (ValueError, KeyError):
            continue
        if any(path.lower() in unsafe for path in files):
            continue
        aliases = {key: value for key, value in used.items() if key not in sources}
        # Require the companion short include in this very same dependency graph.
        if any(path.lower() not in used for path in aliases.values()):
            continue
        keys[name] = {'command': command, 'files': files}
        if aliases:
            keys[name]['aliases'] = aliases
    return {'schema': 1, 'tools': tools, 'keys': keys}


def outputs(directory, name):
    obj, log = (directory / (name + ext) for ext in ('.obj', '.log'))
    if (not obj.is_file() or not obj.stat().st_size or not log.is_file()
            or not re.search(rb', 0 errors?\s*$', log.read_bytes(), re.M)):
        return None
    return {'object': digest(obj), 'log': digest(log)}


def reuse_markers(directory, previous, inputs):
    """Copy output pairs only by validated names from the current stage."""
    if previous.resolve() == directory.resolve():
        raise ValueError('Marker reuse requires a separate prior build')
    if (previous / 'done.txt').read_text(encoding='ascii').strip() != 'DONE':
        raise ValueError('Incomplete previous marker build')
    old = json.loads((previous / MANIFEST).read_bytes())
    if old['schema'] != inputs['schema'] or old['tools'] != inputs['tools']:
        return set()
    reused = set()
    for name, key in inputs['keys'].items():
        if key != old['keys'].get(name):
            continue
        expected = old['outputs'].get(name)
        if not expected or outputs(previous, name) != expected:
            continue
        for ext in ('.obj', '.log'):
            copy2(previous / (name + ext), directory / (name + ext))
        if outputs(directory, name) != expected:
            raise ValueError('Copied marker bytes changed for ' + name)
        reused.add(key['command'])
    return reused


def compile_markers(directory, dosbox, batch_size, run, previous=None):
    """Keep count.bat complete, including commands satisfied by a prior build."""
    commands = [line for line in (directory / 'count.bat').read_text(encoding='ascii').splitlines()
                if re.match(r'^wcc386\s', line, re.I)]
    if not commands or batch_size < 1:
        raise ValueError('Expected marker commands and a positive batch size')
    inputs = marker_inputs(directory, dosbox, commands)
    reused = reuse_markers(directory, previous, inputs) if previous else set()
    pending = [command for command in commands if command not in reused]
    if pending:
        run(directory, dosbox, batch_size, commands=pending)
    else:
        (directory / 'done.txt').write_text('DONE\n', encoding='ascii')
    if (directory / 'done.txt').read_text(encoding='ascii').strip() != 'DONE':
        raise ValueError('Incomplete current marker build')
    if marker_inputs(directory, dosbox, commands) != inputs:
        raise ValueError('Marker inputs changed while compiling')
    records = {}
    for name in inputs['keys']:
        result = outputs(directory, name)
        if result:
            records[name] = result
    write_json(directory / MANIFEST, {**inputs, 'outputs': records})
    print(f'Marker objects: {len(pending)} compiled, {len(reused)} reused')
