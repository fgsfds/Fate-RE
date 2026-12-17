"""Compare ordinary C concatenation with the pinned runtime span."""
import argparse
from difflib import SequenceMatcher
from pathlib import Path
from shutil import copy2
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from compare_exe import TARGET_SHA256
from match_objects import read_object
from restoration_build import ROOT, TOOLS, Unit, run_compiler_batch, tool_identity, digest

VARIANTS = {
    'catlen': 'char *catlen(char *d,const char *s) { char *p=d+strlen(d); do { *p++=*s; } while (*s++); return d; }',
    'catpair': 'char *catpair(char *d,const char *s) { char *p=d+strlen(d); char c; for (;;) { c=*s++; *p=c; if (!c) break; c=*s++; ++p; *p++=c; if (!c) break; } return d; }',
    'catpair2': 'char *catpair2(char *d,const char *s) { char *p=d+strlen(d); for (;;) { *p=*s; if (!*s) break; p[1]=s[1]; if (!s[1]) break; p+=2; s+=2; } return d; }',
    'catscal': 'char *catscal(char *d,const char *s) { char *p=d; while (*p) ++p; do { *p++=*s; } while (*s++); return d; }',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args()
    if digest(args.reference) != TARGET_SHA256:
        parser.error('Expected the pinned executable')
    target = args.reference.read_bytes()[0x85823:0x85823 + 47]
    build = (ROOT / 'work/concat-abi-probe').resolve()
    compiler = TOOLS / 'inputs/watcom/binw'
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    tool_identity(compiler, dosbox, '105')
    build.mkdir(parents=True, exist_ok=True)
    for name in ('wcc386.exe', 'w32run.exe'):
        copy2(compiler / name, build / name)
    prefix = 'extern unsigned strlen(const char *);\n#pragma intrinsic(strlen);\n'
    for name, source in VARIANTS.items():
        (build / (name + '.c')).write_text(prefix + source + '\n', encoding='ascii')
    run_compiler_batch(build, [Unit(name, name) for name in VARIANTS], dosbox)
    for name in VARIANTS:
        segments, _ = read_object((build / (name + '.obj')).read_bytes())
        code = bytes(segments[1]['data'])
        blocks = SequenceMatcher(None, target, code, autojunk=False).get_matching_blocks()
        print(name, len(code), [(b.a, b.b, b.size) for b in blocks if b.size >= 4])


if __name__ == '__main__':
    main()
