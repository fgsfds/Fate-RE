"""Reusable dependency environment, bounded stage logs, and fixture scheduling."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import threading
import time

from restoration_build import ROOT, TOOLS, digest, write_json
from restoration_registry import fixtures


def validation_inputs():
    paths = set(TOOLS.glob('*.py')) | set((TOOLS / 'tests').glob('*.py'))
    paths.update(path for path in (TOOLS / 'tests/fixtures').rglob('*')
                 if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc')
    paths.update(path for path in (ROOT / 'src').rglob('*')
                 if path.suffix.lower() in ('.c', '.h', '.asm', '.inc'))
    paths.update(path for path in (TOOLS / 'data').iterdir() if path.is_file())
    paths.update((TOOLS / 'inputs.sha256', ROOT / 'docs/RECONSTRUCTION.md'))
    return {path.relative_to(ROOT).as_posix(): digest(path) for path in sorted(paths)}


def dependency_files(directory):
    return {p.relative_to(directory).as_posix(): digest(p)
            for p in sorted(directory.rglob('*')) if p.is_file()
            and '__pycache__' not in p.parts and p.suffix != '.pyc'
            and p.name != 'dependencies.json'}


def ensure_dependencies(directory=None, *, capstone_only=False):
    wheels = TOOLS / 'inputs/wheels'
    pins = dict(line.split('  ', 1)[::-1] for line in
                (TOOLS / 'inputs.sha256').read_text(encoding='ascii').splitlines())
    for wheel in wheels.glob('*.whl'):
        if digest(wheel) != pins.get('wheels/' + wheel.name):
            raise ValueError('Pinned dependency wheel changed: ' + wheel.name)
    identity = dict(python=sys.implementation.cache_tag, machine=platform.machine(),
                    wheels={p.name: digest(p) for p in sorted(wheels.glob('*.whl'))})
    full_identity = identity
    packages = ['capstone==5.0.9'] if capstone_only else ['unicorn==2.1.4', 'capstone==5.0.9']
    if capstone_only:
        identity = dict(identity, packages=packages)
    key = sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:20]
    directory = Path(directory or ROOT / 'work/cache/python' / key).resolve()
    record = directory / 'dependencies.json'
    if directory.exists():
        if not record.is_file():
            raise ValueError(f'Incomplete/unmanaged dependency cache: {directory}; choose another directory')
        state = json.loads(record.read_text(encoding='utf-8'))
        # A fully verified regression cache is a valid superset for exact builds.
        compatible = state['identity'] == identity or capstone_only and state['identity'] == full_identity
        if not compatible or state['files'] != dependency_files(directory):
            raise ValueError(f'Dependency cache changed: {directory}; choose another directory')
    else:
        directory.mkdir(parents=True)
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check',
             '--no-index', '--find-links', wheels, '--target', directory,
             *packages],
            cwd=ROOT, capture_output=True, text=True)
        if result.returncode:
            (directory / 'install.log').write_text(result.stdout + result.stderr, encoding='utf-8')
            raise ValueError(f'Dependency install failed; {directory / "install.log"}\n'
                             + '\n'.join((result.stdout + result.stderr).splitlines()[-12:]))
        write_json(record, dict(identity=identity, files=dependency_files(directory)))
    return directory


def python_environment(dependencies):
    env = dict(os.environ)
    env['PYTHONPATH'] = os.pathsep.join((str(TOOLS), str(dependencies)))
    # Assertions are part of behavioral fixture validation. Never inherit -O.
    env.pop('PYTHONOPTIMIZE', None)
    return env


class StageRunner:
    def __init__(self, build, env):
        self.build = Path(build)
        self.env = env
        self.rows = []
        self.lock = threading.Lock()
        (self.build / 'logs').mkdir(parents=True, exist_ok=True)

    def call(self, name, command, timeout=180, quiet=False):
        path = self.build / 'logs' / (name + '.log')
        start = time.perf_counter()
        status = 'failed'
        try:
            with path.open('w', encoding='utf-8') as log:
                result = subprocess.run(command, cwd=ROOT, env=self.env, stdout=log,
                                        stderr=subprocess.STDOUT, timeout=timeout)
            if result.returncode:
                tail = '\n'.join(path.read_text(encoding='utf-8', errors='replace').splitlines()[-14:])
                raise ValueError(f'{name} failed ({result.returncode}); full log: {path}\n{tail}')
            status = 'passed'
        finally:
            seconds = round(time.perf_counter() - start, 4)
            with self.lock:
                self.rows.append(dict(stage=name, seconds=seconds, status=status,
                                      command=[str(arg) for arg in command], log=str(path)))
                if not quiet or status == 'failed' or len(self.rows) % 32 == 0:
                    write_json(self.build / 'stages.json', self.rows)
        if not quiet:
            print(f'{name}: PASS ({seconds:.2f}s)', flush=True)

    def python(self, name, *arguments):
        # A clean compile runs several serial compiler batches. Each DOSBox
        # process still has its own 180 second timeout in restoration_build.
        timeout = 600 if name in ('unit-tests', 'compile') else 180
        self.call(name, [sys.executable, *arguments], timeout=timeout)


# This fixture's bounded emulation can hit its wall timeout under CPU contention.
EXCLUSIVE_FIXTURES = frozenset({'check_sendpacket'})


def run_fixtures(runner, executable, objects=None, jobs=1, cache=None):
    if not 1 <= jobs <= 8:
        raise ValueError('Fixture jobs must be between 1 and 8')
    selected = fixtures(objects)
    start = time.perf_counter()

    def run(fixture):
        def execute():
            runner.call(fixture.script, [sys.executable, *fixture.command(executable, runner.build)],
                        quiet=True)
        if cache is None:
            execute()
        else:
            cache.run(fixture, execute)

    def schedule():
        if jobs == 1:
            for fixture in selected:
                run(fixture)
        else:
            parallel = [fixture for fixture in selected if fixture.script not in EXCLUSIVE_FIXTURES]
            exclusive = [fixture for fixture in selected if fixture.script in EXCLUSIVE_FIXTURES]
            with ThreadPoolExecutor(max_workers=jobs) as pool:
                list(pool.map(run, parallel))
            for fixture in exclusive:
                run(fixture)
    try:
        schedule()
    finally:
        if isinstance(runner, StageRunner):
            write_json(runner.build / 'stages.json', runner.rows)
    if cache is not None:
        print(f'Cached fixtures: {len(cache.hits)} of {len(selected)}')
    print(f'Fixtures: {len(selected)} passed ({time.perf_counter()-start:.2f}s, {jobs} workers)')
    return [fixture.script for fixture in selected]
