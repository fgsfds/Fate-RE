"""Local development evidence. Publication and CI always execute their fixtures."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from restoration_build import digest, write_json


def fingerprint(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def read_record(path):
    try:
        data = json.loads(path.read_bytes())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def file_set(paths):
    return {str(path): digest(path) for path in paths}


def link_key(build, snapshot):
    # Called after fresh compilation/assembly and pinned input verification.
    files = [p for root, ext in ((build, '.obj'), (build / 'asm', '.bin'))
             for p in root.iterdir() if p.suffix.lower() == ext]
    files.append(build / 'asm/assembly-build.json')
    provenance = read_record(build / 'build-provenance.json')
    provenance.pop('last_run', None)
    return fingerprint([sys.version, snapshot, provenance, file_set(files)])


def save_link(build, snapshot):
    from compare_exe import TARGET_SHA256
    if digest(build / 'FATE.EXE') != TARGET_SHA256:
        raise ValueError('Cannot cache a nonmatching link')
    write_json(build / 'exact-link.json', dict(key=link_key(build, snapshot), image=TARGET_SHA256))


def matches_link(build, snapshot):
    from compare_exe import TARGET_SHA256
    record = read_record(build / 'exact-link.json')
    try:
        return (record.get('image') == TARGET_SHA256 and digest(build / 'FATE.EXE') == TARGET_SHA256
                and record.get('key') == link_key(build, snapshot))
    except OSError:
        return False


class FixtureCache:
    """Conservative local receipts. Unknown input shapes always execute."""
    def __init__(self, build, image, snapshot, dependencies):
        self.build = build
        self.image = image
        self.directory = build / 'fixture-cache'
        self.directory.mkdir(exist_ok=True)
        self.common = fingerprint([sys.version, sys.executable, digest(image), snapshot, dependencies])
        self.hits = set()
        self.pending = {}

    def commit(self):
        for path, row in self.pending.items():
            write_json(path, row)

    def inputs(self, fixture):
        args = fixture.command(self.image, self.build)
        inputs = {self.build / (obj + '.obj') for obj in fixture.objects}
        outputs = [self.build / 'logs' / (fixture.script + '.log')]
        for i, template in enumerate(fixture.arguments):
            path = Path(args[i+1])
            if template in ('{build}', '{asm}') or '{asm}' in template:
                return None
            if '{build}' in template:
                if path.parent != self.build:
                    return None
                if i and fixture.arguments[i-1] == '--output':
                    outputs.append(path)
                elif path.suffix.lower() in ('.obj', '.json'):
                    inputs.add(path)
                else:
                    return None
        try:
            key = fingerprint([self.common, args, file_set(inputs)])
        except OSError:
            return None
        return key, outputs

    def run(self, fixture, execute):
        info = self.inputs(fixture)
        if not info:
            return execute()
        key, outputs = info
        path = self.directory / (fixture.script + '.json')
        old = read_record(path)
        if old.get('key') == key:
            try:
                if old.get('outputs') == file_set(outputs):
                    self.hits.add(fixture.script)
                    return
            except OSError:
                pass
        path.unlink(missing_ok=True)
        execute()
        if all(p.is_file() for p in outputs) and self.inputs(fixture) == info:
            self.pending[path] = dict(key=key, outputs=file_set(outputs))
