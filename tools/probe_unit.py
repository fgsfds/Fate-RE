"""Compile a private candidate with the selected production unit's exact flags."""
import argparse
import json
from pathlib import Path
import re
import shutil

from restoration_build import (ROOT, TOOLS, digest, load_units, run_compiler_batch,
                               select_units, staged_sources, tool_identity, write_json)


def compile_probe(name, candidate, stage):
    selected = select_units(load_units(), [name])
    if len(selected) != 1:
        raise ValueError('Select exactly one production unit')
    unit, = selected
    stage = Path(stage).resolve()
    if stage.parent != (ROOT / 'work').resolve() or not re.fullmatch(r'[\w-]+', stage.name, re.ASCII):
        raise ValueError('Use a new named directory directly under work/')
    candidate = Path(candidate).resolve(strict=True)
    if not candidate.is_file():
        raise ValueError('Candidate must be a C source file')
    compiler = TOOLS / 'inputs/watcom/binw'
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    identity = tool_identity(compiler, dosbox, '105')
    stage.mkdir(parents=False, exist_ok=False)
    for filename, source in staged_sources([]).items():
        shutil.copy2(source, stage / filename)
    shutil.copy2(candidate, stage / unit.filename)
    for filename in ('wcc386.exe', 'w32run.exe'):
        shutil.copy2(compiler / filename, stage / filename)
    run_compiler_batch(stage, [unit], dosbox)
    log = (stage / (unit.name + '.log')).read_text(encoding='ascii', errors='replace')
    if re.search(r'\bError!', log) or not re.search(r',\s*0 errors', log):
        raise ValueError('Compiler diagnostics failed: ' + unit.name)
    obj = stage / (unit.name + '.obj')
    report = dict(purpose='diagnostic_only', unit=unit.source, object=unit.name,
                  flags=unit.flags, source_sha256=digest(candidate),
                  object_sha256=digest(obj), tools=identity)
    write_json(stage / 'probe.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('unit', help='Production object name from restoration-units.txt')
    parser.add_argument('candidate', type=Path)
    parser.add_argument('stage', type=Path, help='New directory directly under work/')
    args = parser.parse_args()
    print(json.dumps(compile_probe(args.unit, args.candidate, args.stage), indent=2))


if __name__ == '__main__':
    main()
