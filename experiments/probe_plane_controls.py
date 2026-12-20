"""Recheck the earlier plane fragments without linking any of them into the game."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from restoration_build import TOOLS, Unit, run_compiler_batch, tool_identity
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, parsed_leaf_object, verify_leaf_relocations,
)

# The four split compilations retain the C versions of parts of the two
# assembly helpers. These offsets and counts only check historical work.
CONTROLS = (
    ('ceilscan_entry', 'ceilentr', 0x478b5, 871, 9),
    ('ceilscan_tail', 'ceiltail', 0x47c1c, 752, 10),
    ('florscan_entry', 'florentr', 0x47f0c, 870, 9),
    ('florscan_tail', 'flortail', 0x48272, 788, 8),
)


def compile_controls(stage):
    compiler = TOOLS / 'inputs/watcom/binw'
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    tool_identity(compiler, dosbox, '105')
    for exe in ('wcc386.exe', 'w32run.exe'):
        shutil.copyfile(compiler / exe, stage / exe)
    units = []
    for source, name, *_ in CONTROLS:
        unit = Unit('engine/' + source, name)
        shutil.copyfile(ROOT / 'src' / (unit.source + '.c'), stage / unit.filename)
        units.append(unit)
    run_compiler_batch(stage, units, dosbox)


def verify_controls(exe, stage):
    if sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Wrong reference image')
    pointers = read_le_fixups(exe)['pointers']
    functions = FUNCTION_ADDRESSES.copy()
    blocks = []
    cursor = 0x478b5
    for _, name, start, length, count in CONTROLS:
        blob = (stage / (name + '.obj')).read_bytes()
        segments, publics, _, _, _ = parsed_leaf_object(blob)
        entries = sorted((off, symbol) for seg, off, symbol in publics if seg == 1)
        if (cursor != start or len(segments[1]['data']) != length or len(entries) != count
                or entries[0][0] != 0):
            raise ValueError(f'Unexpected control layout in {name}')
        for off, symbol in entries:
            if functions.setdefault(symbol, start + off) != start + off:
                raise ValueError(f'Conflicting symbol {symbol}')
            blocks.append((blob, symbol, start + off))
        cursor += length
    total = 0
    cursor = 0x478b5
    for blob, symbol, start in blocks:
        code, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=start, functions=functions)
        raw = start + 0x25600
        if not code or start != cursor or code != exe[raw:raw+len(code)]:
            raise ValueError(f'Different code or placement for {symbol}')
        verify_leaf_relocations(code, refs, pointers, start)
        total += len(refs)
        cursor += len(code)
    if (len(blocks), cursor, total) != (36, 0x48586, 301):
        raise ValueError('Incomplete plane controls')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    args = parser.parse_args()
    scratch = ROOT / 'work'
    scratch.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='plane-controls-', dir=scratch) as folder:
        compile_controls(Path(folder))
        verify_controls(args.executable.read_bytes(), Path(folder))
    print('PASS: 36 split controls, 3281 bytes, 301 LE pointers')
