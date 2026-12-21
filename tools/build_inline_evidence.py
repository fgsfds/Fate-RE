"""Reproduce evidence for inline helpers in the original Build object.

The optional research path consumes a pinned source tree and historical
object. Production builds read only the reviewed digests and ranges.
"""
import argparse
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from restoration_build import ROOT, TOOLS

ENGINE = '42559c74a9cd3bc22e11e6e123f3c72ac345326b66076250eab9c1915e4d8561'
SOURCE = '5efdbeef9c80c609dbd30b72bd0d19ee149ade4b65857471161caacaeac9f417'
PRAGMAS = 'b5e5dfafa92d1496165a28490e4dc2f13a54edf096a51568bf26fbd103b911a9'
LEDGER = TOOLS / 'data/build-inline-helpers.json'
RAW, SIZE = 0x68e0a, 116475
PINS = {'engine_object': ENGINE, 'engine_source': SOURCE, 'pragma_header': PRAGMAS}
# Only the named pairs have a reviewed difference between the number of
# source calls (including alternate revisions) and complete object sites.
REVIEWED_COUNTS = {
    ('clearbufbyte', 'drawsprite'): (4, 3),
    ('clearbufbyte', 'owallmost'): (6, 3),
    ('clearbufbyte', 'wallmost'): (6, 3),
    ('clearbufbyte', 'preparemirror'): (3, 2),
    ('copybufbyte', 'completemirror'): (3, 2),   # Two early paths and a later linear-only variant.
    ('copybufreverse', 'completemirror'): (3, 2),
    ('fillscreen16', 'clear2dscreen'): (3, 1),  # One shared tail for all three sizes.
    ('mulscale16', 'grouscan'): (6, 4),  # The original uses two shifts before the view scaling revision.
    ('redblueblit', 'nextpage'): (2, 1),  # One call in each mutually exclusive stereo path.
    ('mulscale14', 'draw2dgrid'): (11, 6),  # Five calls in mutually exclusive alternatives.
}


def digest(blob):
    return sha256(blob).hexdigest()


def checked(path, pin):
    b = path.read_bytes()
    if digest(b) != pin:
        raise ValueError(f'Unexpected historical input {path.name}')
    return b


def witness(header):
    from mark_watcom_aux import instrument
    # The first copy is the earlier arithmetic ABI and pre-March byte copy.
    source = header.decode('ascii').replace('\r', '')
    declarations = {}
    for m in re.finditer(r'^#pragma aux (\w+) = *\\\n(.*?)(?=\n\n)', source, re.M | re.S):
        name = m[1]
        if re.fullmatch(r'([dt]?mulscale|divscale)\d*|clearbufbyte|copybufbyte|copybufreverse|'
                        r'chainblit|redblueblit|limitrate|qinterpolatedown16(short)?|klabs|ksgn|setcolor16|vlin16(first)?|'
                        r'drawpixel16|fillscreen16|swap(char2?|short|long)|readmousexy', name):
            declarations.setdefault(name, m.group().rstrip('\\'))
    fragments = []
    for name, pragma in declarations.items():
        parameters = re.search(r'parm (?:nomemory )?((?:\[\w+\])+)', pragma)
        if not parameters and name != 'limitrate':
            raise ValueError('Check parameters for ' + name)
        n = parameters[1].count('[') if parameters else 0
        args = [f'a{i}' for i in range(n)]
        params = ', '.join('long ' + a for a in args) or 'void'
        returns = name.startswith(('mul', 'dmul', 'tmul', 'div', 'klabs', 'ksgn'))
        kind, op = ('long', 'return ') if returns else ('void', '')
        fragments.append(f'extern {kind} {name}({params});\n{pragma};\n'
                         f'{kind} witness_{name}({params}) {{ {op}{name}({", ".join(args)}); }}\n')
    text = '\n'.join(fragments)
    marked, count = instrument(text)
    if count != len(fragments):
        raise ValueError('Marker count differs')
    return text, marked, tuple(declarations)


def compiled_helpers(original, marked, names):
    from compare_watcom_markers import compare
    from verify_c_leaf import parsed_leaf_object
    segments, publics, _, _, fixups = parsed_leaf_object(original)
    offsets = {name: off for seg, off, name in publics if seg == 1}
    if len(names) != len(offsets) or any(f.segment == 1 for f in fixups):
        raise ValueError("Unexpected helper public or relocation")
    out = {}
    for name in names:
        fn = f'witness_{name}_'
        start = offsets[fn]
        size, n, spans, _, uses = compare(original, marked, fn)
        if uses != 1 or len(spans) != 1:
            raise ValueError('Expected one measured invocation for ' + name)
        lo, hi = spans[0]
        if not 0 <= lo < hi <= size or hi - lo != n:
            raise ValueError('Bad interval for ' + name)
        out[name] = segments[1]['data'][start+lo:start+hi]
    return out


def compile_pair(normal, marked):
    from restoration_build import Unit, run_compiler_batch, tool_identity
    compiler = TOOLS / 'inputs/watcom/binw'
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    tool_identity(compiler, dosbox, '105')
    units = [Unit('origwit', 'origwit'), Unit('markwit', 'markwit')]
    with TemporaryDirectory(prefix='helper-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        for exe in ('wcc386.exe', 'w32run.exe'):
            shutil.copyfile(compiler / exe, stage / exe)
        for unit, text in zip(units, (normal, marked)):
            (stage / unit.filename).write_text(text, encoding='ascii')
        run_compiler_batch(stage, units, dosbox)
        blobs = [(stage / (u.name + '.obj')).read_bytes() for u in units]
    return blobs


def compile_helpers(header):
    normal, marked, names = witness(header)
    return compiled_helpers(*compile_pair(normal, marked), names)


def call_order(source, name):
    """Find named calls in a single identifiable source definition."""
    prefix = r'^(?:(?:static|void|short|long|char|unsigned|int|inline|far|__interrupt|signed|_interrupt)\s+)*'
    matches = [m.start() for m in re.finditer(prefix + re.escape(name) + r'\s*\(', source, re.M)
               if not source[m.start():source.index('\n', m.start())].endswith(';')]
    if len(matches) != 1:
        return []
    start = matches[0]
    body = source[start:source.index('\n}', start) + 2]
    return re.findall(r'\b(\w+)\s*\(', re.sub(r'//[^\n]*|/\*.*?\*/', '', body, flags=re.S))


def calls(source, name):
    return Counter(call_order(source, name))


# These three routines have two mutually exclusive sector parameter types.
# Count just the earlier signatures and paths in the pinned ENGINE.C.
EARLY_SCANS = ('ceilscan', 'florscan', 'grouscan')


def early_scan(source, name):
    start = source.index('\n' + name + ' (') + 1
    start = source.rindex('\n#if ', 0, start) + 1
    end = source.index('\n}', start) + 2
    active, lines = [], []
    for line in source[start:end].splitlines():
        if line.startswith('#if '):
            cond = re.fullmatch(r'#if \(LIBVER_BUILDREV (<|>=) 1996(?:0320|0427|1012)L\)(?: //.*)?', line)
            if not cond:
                raise ValueError('Unreviewed engine revision guard ' + line)
            active.append(cond[1] == '<')
        elif line.startswith('#else') and active:
            active[-1] = not active[-1]
        elif line.startswith('#endif') and active:
            active.pop()
        elif line.startswith('#'):
            raise ValueError('Unexpected scan directive ' + line)
        elif all(active):
            lines.append(line)
    if active or not lines or not lines[0].startswith(name+' (') or 'short sectnum' not in lines[0]:
        raise ValueError('Incomplete early definition of ' + name)
    return '\n'.join(lines)


def engine_calls(source, name):
    return calls(early_scan(source, name) if name in EARLY_SCANS else source, name)


RELOCATED = ('setgotpic', 'nsqrtasm', 'ksqrtasm', 'krecipasm')


def relocated_witness(source):
    from mark_watcom_aux import instrument
    pieces = ['extern unsigned char walock[], gotpic[], pow2char[];',
              'extern unsigned short sqrtable[];', 'extern long fpuasm, reciptable[];']
    for name, arg, result, op in (('setgotpic', 'short', 'void', ''), ('nsqrtasm', 'long', 'long', 'return '),
                                  ('ksqrtasm', 'long', 'long', 'return '), ('krecipasm', 'long', 'long', 'return ')):
        # The first nsqrtasm is the original x87 version.
        start = source.index('#pragma aux ' + name + ' =')
        pragma = source[start:source.index('\n\n', start)].rstrip('\\')
        pieces += [f'extern {result} {name}({arg});', pragma+';',
                   f'{result} witness_{name}({arg} a) {{ {op}{name}(a); }}']
    normal = '\n'.join(pieces)+'\n'
    marked, count = instrument(normal)
    if count != len(RELOCATED):
        raise ValueError('Unexpected engine helper count')
    return normal, marked


def check_local_table(row, hit, engine):
    """Verify the one reviewed change from an external reference to a local."""
    from verify_c_leaf import DATA_OFFSETS
    segments, publics, *_ = engine
    table = '_sqrtable'
    if row['name'] not in ('nsqrtasm', 'ksqrtasm'):
        raise ValueError('Unreviewed helper binding change')
    fields = hit['local_references']
    expected = [hit['offset'] + f['offset'] for f in row['fixups'] if f['target'] == table]
    if (len(expected) != 2 or [item['site'] for item in fields] != expected
            or fields[0]['definition'] != fields[1]['definition']):
        raise ValueError('Expected both relocated square-root table operands')
    definition = fields[0]['definition']
    segment, offset = definition['segment'], definition['offset']
    if (not 0 < segment < len(segments) or definition['name'] != table or definition['local'] is not True
            or segments[segment]['cls'] != 'BSS' or not 0 <= offset < len(segments[segment]['data'])):
        raise ValueError('Expected a local BSS square-root table')
    anchors = ('_walock', '_gotpic', '_globalpicnum', '_fpuasm')
    for name in anchors:
        sites = [value for seg, value, symbol in publics if seg == segment and symbol == name]
        if len(sites) != 1 or DATA_OFFSETS[name] - sites[0] + offset != DATA_OFFSETS[table]:
            raise ValueError('Inconsistent BSS base at ' + name)


def relocated_calls(source, public, helper):
    # The early radius calculation in the released source is inside
    # clipmove. The object still has a separate getcliplines public.
    if (public, helper) == ('getcliplines', 'ksqrtasm'):
        radius = 'rad = ksqrtasm(gx*gx + gy*gy) + MAXCLIPDIST+walldist + 8;'
        if source.count(radius) != 1 or engine_calls(source, public)[helper]:
            raise ValueError('Unexpected clip radius source')
        public = 'clipmove'
    return engine_calls(source, public)[helper]


def relocated_sites(source, engine, obj, rekit):
    """Bind only the witness for measurement. Keep registration independent of the kit."""
    import subprocess
    import sys
    from compare_watcom_markers import compare
    from verify_c_leaf import DATA_OFFSETS, bind_leaf_details, parsed_leaf_object
    normal, marked = compile_pair(*relocated_witness(source))
    _, pubs, *_ = parsed_leaf_object(normal)
    runs, plans = {}, []
    for name in RELOCATED:
        symbol = f'witness_{name}_'
        offset, = [pos for seg, pos, label in pubs if seg == 1 and label == symbol]
        size, n, spans, _, uses = compare(normal, marked, symbol)
        if uses != 1 or len(spans) != 1 or spans[0][1] - spans[0][0] != n:
            raise ValueError('Expected one measured expansion of ' + name)
        lo, hi = spans[0]
        code, refs = bind_leaf_details(normal, symbol, DATA_OFFSETS)
        if len(code) != size or not refs or any(not lo <= pos <= hi-4 for pos in refs):
            raise ValueError('Unexpected helper fixup extent')
        runs[name] = (offset+lo, code[lo:hi], {pos-lo for pos in refs})
        plans.extend(('--range', name, str(offset+lo), str(n)))
    with TemporaryDirectory(prefix='helper-proof-', dir=ROOT / 'work') as tmp:
        path = Path(tmp) / 'witness.obj'
        path.write_bytes(normal)
        proc = subprocess.run([sys.executable, rekit, 'omf-expansions', path, obj,
                               '--review-local', *plans], capture_output=True)
        # Scope changes intentionally do not satisfy external equality.
        if proc.returncode not in (0, 1):
            raise ValueError(proc.stderr.decode(errors='replace'))
        report = json.loads(proc.stdout)
    if (report['witness_sha256'] != digest(normal) or report['object_sha256'] != ENGINE
            or [row['name'] for row in report['expansions']] != list(RELOCATED)):
        raise ValueError('Wrong helper evidence inputs')
    table = {}
    for row in report['expansions']:
        name = row['name']
        start, body, positions = runs[name]
        if (row['witness']['offset'] != start or row['bytes'] != len(body)
                or {f['offset'] for f in row['fixups']} != positions
                or any(f['width'] != 4 or f['relative'] for f in row['fixups'])):
            raise ValueError('Incorrect witness fixup signature for ' + name)
        sites = {}
        hits = row['candidates'] + row['scope_changes']
        if len(hits) != {'setgotpic': 10, 'nsqrtasm': 8, 'ksqrtasm': 9, 'krecipasm': 9}[name]:
            raise ValueError('Incomplete helper site list for ' + name)
        for hit in hits:
            if 'local_references' in hit:
                check_local_table(row, hit, engine)
            symbol = hit['public'].removesuffix('_')
            sites.setdefault(symbol, []).append(hit['offset'])
        if not sites or any(relocated_calls(source, key, name) != len(offsets)
                            for key, offsets in sites.items()):
            raise ValueError('Historical call count differs for ' + name)
        table[name] = dict(bytes=len(body), sha256=digest(body),
                           sites={k: list(map(hex, sorted(v))) for k, v in sites.items()})
    return table


def match_sites(helpers, code, publics, fixups):
    """Exclude relocated operands and shorter prefixes of larger expansions."""
    entries = sorted((o, n) for k, o, n in publics if k == 1)
    offsets = [o for o, _ in entries] + [len(code)]
    taken = {i for f in fixups if f.segment == 1 for i in range(f.offset, f.offset + f.width)}
    sites = {}
    for name, body in sorted(helpers.items(), key=lambda pair: -len(pair[1])):
        if len(body) < 6:
            continue
        for m in re.finditer(re.escape(bytes(body)), code):
            a, b = m.span()
            index = bisect_right(offsets, a) - 1
            if index < 0 or b > offsets[index + 1] or not taken.isdisjoint(range(a, b)):
                continue
            symbol = entries[index][1].removesuffix('_')
            sites.setdefault((symbol, name), []).append(a)
            taken.update(range(a, b))
    return sites


def generate(directory, obj, rekit=None):
    from verify_c_leaf import parsed_leaf_object
    source = checked(directory / 'ENGINE.C', SOURCE).decode('cp437').replace('\r', '')
    header = checked(directory / 'PRAGMAS.H', PRAGMAS)
    engine = parsed_leaf_object(checked(obj, ENGINE))
    segments, publics, _, _, fixups = engine
    code = segments[1]['data']
    if len(code) != SIZE:
        raise ValueError('Wrong engine CODE extent')
    helpers = compile_helpers(header)
    if len(helpers) != 151 or len(set(helpers.values())) != len(helpers):
        raise ValueError('Ambiguous or incomplete helper set')
    sites = match_sites(helpers, code, publics, fixups)
    table = {}
    counts = {symbol: engine_calls(source, symbol) for symbol in sorted({s for s, _ in sites})}
    for (symbol, name), offsets in sorted(sites.items()):
        count = counts[symbol][name]
        if count != len(offsets) and REVIEWED_COUNTS.get((name, symbol)) != (count, len(offsets)):
            continue
        body = helpers[name]
        entry = table.setdefault(name, dict(bytes=len(body), sha256=digest(body), sites={}))
        entry['sites'][symbol] = [hex(off) for off in offsets]
    if rekit is not None:
        table.update(relocated_sites(source, engine, obj, rekit))
    return dict(pins=PINS, helpers=table)


def ranges(image, evidence, ledger):
    """Read only verified object-relative ranges. No original object is needed."""
    member = [m for m in evidence['members'] if m['package'] == 'engine' and m['member'] == 'engine.obj']
    if (ledger['pins'] != PINS or len(member) != 1 or member[0]['member_sha256'] != ENGINE or
            member[0]['status'] != 'candidate' or member[0]['size'] != SIZE or
            int(member[0]['address'], 0) != RAW - 0x25600):
        raise ValueError('Missing Build helper provenance')
    result = []
    for name, entry in ledger['helpers'].items():
        size = entry['bytes']
        if type(size) is not int or size < 6:
            raise ValueError(f'Invalid {name} helper size')
        for symbol, offsets in entry['sites'].items():
            for offset in offsets:
                lo = RAW + int(offset, 0)
                end = lo + size
                if lo < RAW or end > RAW + SIZE or digest(image[lo:end]) != entry['sha256']:
                    raise ValueError(f'Unverified {name} expansion in {symbol} at {lo:#x}')
                result.append((lo, end, name, symbol))
    result.sort()
    if any(a[1] > b[0] for a, b in zip(result, result[1:])):
        raise ValueError('Overlapping Build helpers')
    return result


GAME = '054f06aa497958293fe2224064d25ab752d21fc313c1dd3755ec53999ba3b67d'
OVERLAY_SOURCE = 'src/fate/draw_map_overlays.c'
OVERLAY_START, OVERLAY_SIZE = 0x57d9b, 4638
# Named calls in the pinned GAME.C, drawoverheadmap. Ignore all other calls.
SINGLE, DOUBLE = 'mulscale16', 'dmulscale16'
OVERLAY = ((SINGLE,) * 2 + (DOUBLE,) * 4 + (SINGLE,) * 2 + (DOUBLE,) * 4 +
           (SINGLE,) * 7 + (DOUBLE,) * 6 + (SINGLE,) * 4 + (DOUBLE,) * 12)


def overlay_calls(text, function):
    return tuple(n for n in call_order(text, function) if n in (SINGLE, DOUBLE))


def overlay_evidence(rows, image, ledger):
    """Recognize only complete marker expansions in the game source adaptation."""
    inline = [r for r in rows if r.get('source') == OVERLAY_SOURCE
              and r['implementation'] == 'inline assembly']
    if not inline:
        return
    if ledger['pins'] != PINS or len(inline) != len(OVERLAY):
        return
    source = (ROOT / OVERLAY_SOURCE).read_text(encoding='ascii')
    if overlay_calls(source, 'draw_map_overlays') != OVERLAY:
        return
    last = OVERLAY_START
    for row, name in zip(inline, OVERLAY, strict=True):
        start = int(row['raw_offset'], 0)
        end = start + row['bytes']
        expansion = ledger['helpers'][name]
        if (start < last or end > OVERLAY_START + OVERLAY_SIZE or row['region'] != 'CODE'
                or row['component'] != 'Fate' or row['evidence'] != 'source role only'
                or row['bytes'] != expansion['bytes'] or digest(image[start:end]) != expansion['sha256']):
            return
        last = end
    for row, name in zip(inline, OVERLAY, strict=True):
        row.update(historical_assembly=True, historical_helper=name, historical_function='drawoverheadmap',
                   evidence='GAME.C call order and verified Build helper')


MOTION_SOURCE = 'src/fate/player_vertical_pose.c'
SIGN_START = 0x510f8


def motion_evidence(rows, image, ledger):
    """Identify the Build helper, without inferring the original game source."""
    inline = [r for r in rows if r.get('source') == MOTION_SOURCE
              and r['implementation'] == 'inline assembly']
    if len(inline) != 1 or ledger['pins'] != PINS:
        return
    row, = inline
    sign = ledger['helpers'].get('ksgn', {})
    if (row['component'] != 'Fate' or row['region'] != 'CODE'
            or row['evidence'] != 'source role only' or row.get('object') != 'pvpose.obj'
            or int(row['raw_offset'], 0) != SIGN_START or row['bytes'] != 8
            or sign.get('bytes') != 8 or not sign.get('sites', {}).get('keepaway')
            or digest(image[SIGN_START:SIGN_START+8]) != sign['sha256']):
        return
    source = (ROOT / MOTION_SOURCE).read_text(encoding='ascii')
    if calls(source, 'update_vertical_pose')['ksgn'] == 1:
        row.update(historical_assembly=True, historical_helper='ksgn',
                   historical_function='update_vertical_pose',
                   evidence='Complete signed damping helper matches Build PRAGMAS.H and ENGINE.OBJ')


def partition(rows, sites):
    """Preserve measured assembly inside proven helpers. Leave all C owners intact."""
    starts = [lo for lo, *_ in sites]
    for row in rows:
        if row['implementation'] not in ('standalone assembly', 'inline assembly'):
            yield row
            continue
        lo = int(row['raw_offset'], 0)
        end = lo + row['bytes']
        i = max(0, bisect_right(starts, lo) - 1)
        while i < len(sites) and sites[i][0] < end:
            a, b, helper, symbol = sites[i]
            i += 1
            if b <= lo:
                continue
            if (row['region'] != 'CODE' or row['component'] != 'Build engine' or
                    row.get('evidence') != 'OMF comparison' or
                    row.get('alternatives') != ['engine/engine.obj']):
                raise ValueError(f'Unexpected historical provider at {lo:#x}')
            if a > lo:
                yield dict(row, raw_offset=hex(lo), bytes=a-lo)
                lo = a
            hi = min(end, b)
            yield dict(row, raw_offset=hex(lo), bytes=hi-lo, historical_assembly=True,
                       historical_helper=helper, historical_function=symbol)
            lo = hi
        if lo < end:
            yield dict(row, raw_offset=hex(lo), bytes=end-lo)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='Pinned Build reference source directory')
    parser.add_argument('obj', type=Path, help='Original October 1995 ENGINE.OBJ for comparison')
    parser.add_argument('--game-source', type=Path, help='Optional pinned GAME.C for the overlay call sequence')
    parser.add_argument('--rekit', type=Path, help='Also recheck relocated helpers with matching-decomp 2.5.157+')
    args = parser.parse_args()
    if args.game_source:
        text = checked(args.game_source, GAME).decode('cp437').replace('\r', '')
        if overlay_calls(text, 'drawoverheadmap') != OVERLAY:
            raise ValueError('Unexpected overhead map helper sequence in the original GAME.C')
        print(f'PASS: {len(OVERLAY)} historical overhead map helper calls')
    result = generate(args.directory, args.obj, args.rekit)
    expected = json.loads(LEDGER.read_bytes())
    if args.rekit is None:
        for name in RELOCATED:
            del expected['helpers'][name]
        print('SKIPPED: supply --rekit to verify the relocated helpers')
    if result != expected:
        raise ValueError('Historical helper evidence differs from the reviewed ledger')
    print(f'PASS: {len(result["helpers"])} historical Build helpers')
