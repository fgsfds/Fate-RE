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
VESA = '474574a6a1e65a84e507e80e05b2cb0cbcceec093ba4450cd26408085cba013b'
LEDGER = TOOLS / 'data/build-inline-helpers.json'
RAW, SIZE = 0x68e0a, 116475
PINS = {'engine_object': ENGINE, 'engine_source': SOURCE, 'pragma_header': PRAGMAS, 'vesa_header': VESA}
# Only the named pairs have a reviewed difference between the number of
# source calls (including alternate revisions) and complete object sites.
REVIEWED_COUNTS = {
    ('copybufbyte', 'setvisualpage'): (9, 8),  # Shared final copy in banked mode.
    ('clearbufbyte', 'owallmost'): (6, 3),
    ('clearbufbyte', 'wallmost'): (6, 3),
    ('fillscreen16', 'clear2dscreen'): (3, 1),  # One shared tail for all three sizes.
    ('mulscale16', 'grouscan'): (6, 4),  # The original uses two shifts before the view scaling revision.
    ('mulscale16', 'drawrooms'): (5, 4),  # Visibility uses xdimenscale directly in October 1995.
}


def digest(blob):
    return sha256(blob).hexdigest()


def checked(path, pin):
    b = path.read_bytes()
    if digest(b) != pin:
        raise ValueError(f'Unexpected historical input {path.name}')
    return b


def vesa_pragmas(source):
    """Select the original display-status poll and the flat DOS segment restore."""
    definitions = {}
    for name, occurrence in (('restoresegs', 0), ('qlimitrate', 1)):
        pragmas = re.findall(r'^#pragma aux ' + name + r' =\\\n(?:[^\n]+\\\n)+', source, re.M)
        if len(pragmas) != 2:
            raise ValueError('Unexpected VES2.H definitions of ' + name)
        definitions[name] = pragmas[occurrence].rstrip('\\\n')
    return definitions


def vesa_calls(source):
    """Count early VBE calls by the containing public in the historical object."""
    symbols = ('DPMI_int86', 'DPMI_int86x', 'ExitVBEBuf', 'VBE_callESDI',
               'GetPtrToLFB', 'setvisualpage')
    counts = {}
    for name in symbols:
        body = definition(source, name)
        if name == 'GetPtrToLFB':
            body = body.replace('#define LIMIT (4096*1024)-1', '')
        body = early_paths(body, name, ('19960427', '19970720'))
        counts[name] = Counter(body_calls(body))
    # The compiler emitted the static exit callback after DPMI_int86x.
    # Its 51 bytes precede the next public, VBE_callESDI.
    if [counts[s]['restoresegs'] for s in symbols] != [1, 1, 1, 1, 5, 0]:
        raise ValueError('Unexpected DPMI register restores')
    counts['DPMI_int86x'] += counts.pop('ExitVBEBuf')
    if (counts['setvisualpage']['copybufbyte'], counts['setvisualpage']['qlimitrate']) != (9, 2):
        raise ValueError('Unexpected setvisualpage helper calls')
    return counts


def check_banked_copies(code, copies):
    """The unsplit row jumps into the copy at the end of a split row."""
    start = 0xa16  # setvisualpage_ in ENGINE.OBJ
    branch = start + 0x3cb
    if (len(copies) != 8 or copies[-2:] != [start + 0x3e3, start + 0x478]
            or code[branch] != 0xe9
            or branch + 5 + int.from_bytes(code[branch+1:branch+5], 'little', signed=True) != copies[-1]
            or code[copies[-1]-2:copies[-1]] != b'\x01\xc6'):
        raise ValueError('Unexpected shared banked copy')


def engine_pragma(source, name):
    definitions = re.findall(r'^#pragma aux ' + re.escape(name) + r' =\\\n(?:[^\n]+\\\n)+', source, re.M)
    if len(definitions) != 1:
        raise ValueError('Expected one engine pragma for ' + name)
    if name == 'getclipmask' and definitions[0].count('"adc eax, eax"') != 3:
        raise ValueError('Expected one four-way clip mask')
    return definitions[0].rstrip('\\\n')


def witness(header, vesa, engine):
    from mark_watcom_aux import instrument
    # The first copy is the earlier arithmetic ABI and pre-March byte copy.
    source = header.decode('ascii').replace('\r', '')
    declarations = {}
    for m in re.finditer(r'^#pragma aux (\w+) = *\\\n(.*?)(?=\n\n)', source, re.M | re.S):
        name = m[1]
        if re.fullmatch(r'([dt]?mulscale|divscale)\d*|scale|mul5|clearbufbyte|copybufbyte|copybufreverse|'
                        r'chainblit|redblueblit|limitrate|qinterpolatedown16(short)?|klabs|ksgn|setcolor16|vlin16(first)?|'
                        r'drawpixel16|fillscreen16|swap(char2?|short|long)|setupmouse|readmousexy|readmousebstatus', name):
            declarations.setdefault(name, m.group().rstrip('\\'))
    declarations.update(vesa_pragmas(vesa))
    for name in ('getclipmask', 'getkensmessagecrc'):
        declarations[name] = engine_pragma(engine, name)
    fragments = []
    for name, pragma in declarations.items():
        parameters = re.search(r'parm (?:nomemory )?((?:\[\w+\])+)', pragma)
        if not parameters and name not in ('limitrate', 'restoresegs', 'qlimitrate', 'setupmouse'):
            raise ValueError('Check parameters for ' + name)
        n = parameters[1].count('[') if parameters else 0
        args = [f'a{i}' for i in range(n)]
        params = ', '.join('long ' + a for a in args) or 'void'
        returns = name.startswith(('scale', 'mul', 'dmul', 'tmul', 'div', 'klabs', 'ksgn',
                                   'getclipmask', 'getkensmessagecrc', 'setupmouse'))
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


def compile_pair(normal, marked, *, headers=()):
    from restoration_build import Unit, run_compiler_batch, tool_identity
    compiler = TOOLS / 'inputs/watcom/binw'
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    tool_identity(compiler, dosbox, '105')
    units = [Unit('origwit', 'origwit'), Unit('markwit', 'markwit')]
    with TemporaryDirectory(prefix='helper-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        for exe in ('wcc386.exe', 'w32run.exe'):
            shutil.copyfile(compiler / exe, stage / exe)
        for path in headers:
            shutil.copyfile(path, stage / path.name)
        for unit, text in zip(units, (normal, marked)):
            (stage / unit.filename).write_text(text, encoding='ascii')
        run_compiler_batch(stage, units, dosbox)
        blobs = [(stage / (u.name + '.obj')).read_bytes() for u in units]
    return blobs


def compile_helpers(header, vesa, source):
    normal, marked, names = witness(header, vesa, source)
    return compiled_helpers(*compile_pair(normal, marked), names)


def definition(source, name):
    """Locate a unique function body after its optional declaration."""
    prefix = r'^(?:(?:static|void|short|long|char|unsigned|int|inline|far|__interrupt|signed|_interrupt)\s+)*'
    matches = [m.start() for m in re.finditer(prefix + re.escape(name) + r'\s*\(', source, re.M)
               if not source[m.start():source.index('\n', m.start())].endswith(';')]
    if len(matches) != 1:
        return ''
    start = matches[0]
    return source[start:source.index('\n}', start) + 2]


def body_calls(body):
    return re.findall(r'\b(\w+)\s*\(', re.sub(r'//[^\n]*|/\*.*?\*/', '', body, flags=re.S))


def call_order(source, name):
    return body_calls(definition(source, name))


def calls(source, name):
    return Counter(call_order(source, name))


# These three routines have two mutually exclusive sector parameter types.
# Count just the earlier signatures and paths in the pinned ENGINE.C.
EARLY_SCANS = ('ceilscan', 'florscan', 'grouscan')


def early_scan(source, name):
    start = source.index('\n' + name + ' (') + 1
    start = source.rindex('\n#if ', 0, start) + 1
    end = source.index('\n}', start) + 2
    result = early_paths(source[start:end], name, ('19960320', '19960427', '19961012'))
    if not result.startswith(name + ' (') or 'short sectnum' not in result.splitlines()[0]:
        raise ValueError('Incomplete early definition of ' + name)
    return result


# Single-definition functions with alternative drawing paths in ENGINE.C.
EARLY_DRAW = ('dorotatesprite', 'setview', 'drawsprite', 'drawalls', 'drawmapview', 'wallscan', 'maskwallscan',
              'alignceilslope', 'alignflorslope', 'draw2dgrid', 'preparemirror',
              'completemirror', 'nextpage', 'scansector', 'drawmasks', 'drawrooms', 'hitscan')
DRAW_CUTOFFS = ('19960320', '19960427', '19960820', '19961006', '19961112',
                '19970212', '19970522', '19970602', '20000614')


def early_paths(body, name, cutoffs):
    """Select the reviewed October 1995 branches, including nested alternatives."""
    if not body:
        raise ValueError('Expected one definition for ' + name)
    # Each level records the active branch, any branch taken, and a final else.
    guards, lines = [], []
    for line in body.splitlines():
        directive = line.split('//')[0].strip()
        if not directive.startswith('#'):
            if all(active for active, _, _ in guards):
                lines.append(line)
            continue
        match = re.fullmatch(r'#(if|elif) \(LIBVER_BUILDREV (<|>=) (\d{8})L\)', directive)
        if ((match and match[3] in cutoffs) or
                (directive == '#ifdef SUPERBUILD' and name == 'drawsprite')):
            # Each cutoff postdates the object. SUPERBUILD is off.
            condition = bool(match and match[2] == '<')
            taken = False
            if match and match[1] == 'elif':
                if not guards or guards[-1][2]:
                    raise ValueError('Unexpected elif in ' + name)
                _, taken, _ = guards.pop()
            guards.append((condition and not taken, taken or condition, False))
        elif directive == '#else' and guards and not guards[-1][2]:
            _, taken, _ = guards.pop()
            guards.append((not taken, True, True))
        elif directive in ('#endif', '#endif /* LIBVER_BUILDREV */') and guards:
            guards.pop()
        else:
            raise ValueError('Unreviewed engine revision guard ' + directive)
    if guards:
        raise ValueError('Incomplete revision guard in ' + name)
    return '\n'.join(lines)


def early_public(source, name):
    """Recover only the matching part of a later merged, split or duplicated public."""
    if name == 'setgamemode':
        # The 1995 entry has no parameters and returns no mode number.
        signature = 'setgamemode(char davidoption, long daxdim, long daydim)'
        if source.count('\n' + signature + '\n') != 1:
            raise ValueError('Unexpected video mode entry')
        pos = source.index('\n' + signature + '\n')
        start = source.rindex('#if (LIBVER_BUILDREV >= 19961006L)', 0, pos)
        body = early_paths(source[start:source.index('\n}', pos)+2], name, DRAW_CUTOFFS + ('19960301',))
        if not body.startswith('setgamemode()\n{') or 'return(0);' in body:
            raise ValueError('Unexpected early video mode path')
        return body
    if name == 'getcliplines':
        # The following collision response loop belongs to clipmove. In
        # particular its klabs call cannot qualify a hit in getcliplines.
        body = definition(source, 'clipmove')
        stop = '} while (clipsectcnt < clipsectnum);'
        if body.count(stop) != 1 or body.count('clipnum = 0;') != 1:
            raise ValueError('Unexpected clip line loop')
        body = body[body.index('clipnum = 0;'):body.index(stop) + len(stop)]
        return early_paths(body, name, DRAW_CUTOFFS)
    if name == 'makeradarang':
        # Only the radar angle loop in the later combined aspect routine.
        start = 'if ((xdimen != oxdimen) || (viewingrange != oviewingrange))'
        stop = 'radarang2[i] = (short)(((long)radarang[k]+j)>>6);'
        if (source.count(start) != 1 or source.count(stop) != 1 or
                'xinc = mulscale32(viewingrange*320,xdimenrecip);' not in
                source[source.index(start):source.index(stop)]):
            raise ValueError('Unexpected angle table loop')
        return source[source.index(start):source.index(stop) + len(stop)]
    if name == 'setaspect':
        # dosetaspect was split out in April 1996. Stop before the next
        # calculation, which still had its own makeradarang public here.
        start = '\nsetaspect(long daxrange, long daaspect)'
        stop = 'if ((xdimen != oxdimen) || (viewingrange != oviewingrange))'
        if source.count(start) != 1 or source.count(stop) != 1:
            raise ValueError('Unexpected aspect split')
        return early_paths(source[source.index(start):source.index(stop)], name, DRAW_CUTOFFS)
    start = '#if (LIBVER_BUILDREV < 19970602L)\ntransmaskvline (long x)'
    if source.count(start) != 1:
        raise ValueError('Unexpected early translucent columns')
    body = definition(source[source.index(start):], name)
    return early_paths(body, name, DRAW_CUTOFFS)


def engine_calls(source, name):
    if name in EARLY_SCANS:
        source = early_scan(source, name)
    elif name in EARLY_DRAW:
        source = early_paths(definition(source, name), name, DRAW_CUTOFFS)
        if name == 'drawrooms' and source.count('i = mulscale16(xdimenscale,viewingrangerecip);') != 1:
            raise ValueError('Unexpected visibility scaling')
    elif name in ('setgamemode', 'getcliplines', 'makeradarang', 'setaspect', 'transmaskvline', 'transmaskvline2'):
        return Counter(body_calls(early_public(source, name)))
    return calls(source, name)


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
        if (source.count(radius) != 1 or calls(source, public)[helper] or
                early_public(source, public).count(radius) != 1):
            raise ValueError('Unexpected clip radius source')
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


# Short arithmetic forms also need an exact measured pragma,
# matching source call count and full instruction boundaries in ENGINE.OBJ.
SHORT = {
    'mul5': (3, 'ff80bd472b7c64a72d4d7752ae5b2b651bc198bc2858104dbca7d139179ca8b3'),
    'divscale32': (4, 'f1330879d7bf1fd9b41b287d56b23f7126725fe4ec912033773da6ce4e8807cd'),
    'scale': (4, '591c84725ffbd3f4570bd6cff56431aa19e152b88f8da24a6bcc6163cc2a516e'),
    'mulscale': (5, '2bd44f131831e5cc5e37ed9429f1a2847d066f074e5bccef57a1b449219aee2d'),
}


def init_switch(code, fixups, start, end, targets):
    """Verify the eight local offsets immediately preceding initengine."""
    refs = [f for f in fixups if f.segment == 1 and f.offset < end and f.offset + f.width > start]
    if (end - start != 32 or sorted(f.offset for f in refs) != list(range(start, end, 4))
            or any((f.width, f.location, f.relative, f.frame, f.target, f.displacement)
                   != (4, 9, False, (1, 2), (0, 1), 0) for f in refs)):
        raise ValueError('Unexpected initengine switch fixups')
    destinations = [int.from_bytes(code[f.offset:f.offset+4], 'little') for f in refs]
    if len(set(destinations)) != 6 or not set(destinations) <= targets:
        raise ValueError('Unexpected initengine switch targets')


def check_boundaries(code, publics, table, fixups=()):
    """Decode each owning public once, including the relocated witnesses."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    entries = sorted((off, name.removesuffix('_')) for seg, off, name in publics if seg == 1)
    ends = [off for off, _ in entries[1:]] + [len(code)]
    ranges = {name: (off, end) for (off, name), end in zip(entries, ends)}
    if len(entries) != len(ranges) or any(not 0 <= a < b <= len(code) for a, b in ranges.values()):
        raise ValueError('Ambiguous helper public')
    boundaries = {}

    def decode(symbol):
        lo, hi = ranges[symbol]
        edges = {lo}
        for pc, size, _, _ in decoder.disasm_lite(bytes(code[lo:hi]), lo):
            edges.add(pc + size)
        if hi not in edges:
            raise ValueError('Incomplete instruction stream in ' + symbol)
        return edges

    if any('transmaskvline2' in row['sites'] for row in table.values()):
        if 'initengine' not in ranges or 'transmaskvline2' not in ranges:
            raise ValueError('Missing initengine switch owner')
        lo, hi = ranges['transmaskvline2']
        if hi != ranges['initengine'][0] or lo >= hi - 32:
            raise ValueError('Unexpected initengine switch position')
        boundaries['initengine'] = decode('initengine')
        init_switch(code, fixups, hi-32, hi, boundaries['initengine'] - {ranges['initengine'][1]})
        ranges['transmaskvline2'] = (lo, hi-32)

    for name, row in table.items():
        for symbol, sites in row['sites'].items():
            if symbol not in ranges:
                raise ValueError('Missing helper public ' + symbol)
            if symbol not in boundaries:
                boundaries[symbol] = decode(symbol)
            edges = boundaries[symbol]
            for site in sites:
                pos = int(site, 0)
                if pos not in edges or pos + row['bytes'] not in edges:
                    raise ValueError(f'Partial {name} instruction in {symbol}')


def match_sites(helpers, code, publics, fixups, relocated=None):
    """Exclude relocated operands and shorter prefixes of larger expansions."""
    entries = sorted((o, n) for k, o, n in publics if k == 1)
    offsets = [o for o, _ in entries] + [len(code)]
    taken = {i for f in fixups if f.segment == 1 for i in range(f.offset, f.offset + f.width)}
    # ksqrtasm starts with the complete six-byte klabs instruction sequence.
    # Reserve the entire relocated witness before looking for shorter helpers.
    for entry in (relocated or {}).values():
        for positions in entry['sites'].values():
            for offset in positions:
                start = int(offset, 0)
                taken.update(range(start, start + entry['bytes']))
    sites = {}
    for name, body in sorted(helpers.items(), key=lambda pair: -len(pair[1])):
        if len(body) < 6 and SHORT.get(name) != (len(body), digest(body)):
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


# One- and two-byte port opcodes are too short to search for as byte strings.
# Only accept them inside a separately reproduced public. The second count
# is the number emitted by the compiler after common code is shared.
MODE_X, MODE_X_SIZE = 0x18f97, 1528
PORTS = {'koutpw': (b'\x66\xef', 101, 92), 'koutp': (b'\xee', 15, 15), 'kinp': (b'\xec', 13, 13)}


def mode_x_code(engine):
    """Read the complete function and its six symbolic dimension references."""
    segments, publics, externals, groups, fixups = engine
    start, = [pos for seg, pos, name in publics if seg == 1 and name == 'setxmode_']
    code = segments[1]['data']
    end = min((pos for seg, pos, _ in publics if seg == 1 and pos > start), default=len(code))
    references = []
    for fix in fixups:
        if fix.segment != 1 or fix.offset >= end or fix.offset + fix.width <= start:
            continue
        if (not start <= fix.offset <= end - 4 or fix.relative or fix.width != 4
                or fix.location != 9 or fix.displacement or fix.target[0] != 2
                or fix.frame[0] != 1 or fix.frame[1] not in groups):
            raise ValueError('Unexpected Mode X fixup')
        references.append((fix.offset - start, externals[fix.target[1]]))
    if (end - start != MODE_X_SIZE or sorted(references) !=
            [(54, '_xdim'), (412, '_xdim'), (435, '_xdim'), (451, '_xdim'), (467, '_ydim'), (1368, '_ydim')]):
        raise ValueError('Mode X extent or dimension references differ')
    return start, bytes(code[start:end])


def compile_mode_x_pair(probe):
    directory = ROOT / 'src/engine'
    restored = (directory / 'setxmode.c').read_text(encoding='ascii')
    return compile_pair(probe, restored, headers=(directory / 'vgaport.h',))


def mode_x_sites(source, header, engine):
    """Compare both C implementations before crediting the port instructions."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from verify_c_leaf import parsed_leaf_object
    calls_by_name = calls(source, 'setxmode')
    probe = ('extern long xdim, ydim;\nextern void koutp(long, long), koutpw(long, long);\n'
             'extern long kinp(long);\n')
    pragmas = header.decode('ascii').replace('\r', '')
    for name, (_, count, _) in PORTS.items():
        if calls_by_name[name] != count:
            raise ValueError('Mode X source calls differ for ' + name)
        start = pragmas.index('#pragma aux ' + name + ' =')
        probe += pragmas[start:pragmas.index('\n\n', start)].rstrip('\\') + ';\n'
    probe += 'long ' + definition(source, 'setxmode') + '\n'
    start, code = mode_x_code(engine)
    if start != MODE_X:
        raise ValueError('Unexpected Mode X public offset')
    for blob in compile_mode_x_pair(probe):
        if mode_x_code(parsed_leaf_object(blob)) != (0, code):
            raise ValueError('Mode X compiler output differs')
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, start))
    if sum(i.size for i in instructions) != len(code):
        raise ValueError('Incomplete Mode X code')
    table = {}
    for name, (opcode, _, count) in PORTS.items():
        offsets = [hex(i.address) for i in instructions if bytes(i.bytes) == opcode]
        if len(offsets) != count:
            raise ValueError('Mode X port count differs for ' + name)
        table[name] = dict(bytes=len(opcode), sha256=digest(opcode), sites={'setxmode': offsets})
    return table


# These one- and two-byte helpers have no useful standalone signature.
# Validate the whole four-public unit and both returns to wallscan first.
# The last column gives source calls and distinct emitted instructions.
COLUMN_TEXT = {
    'wallscan':     (0x4d7c, 3082, 200, {'koutp': (2, 2)}),
    'maskwallscan': (0x5986, 3137, 213, {'koutp': (2, 2)}),
    'printext16':   (0x12622, 690, 3, {'koutp': (17, 15), 'kinp': (2, 2),
                                      'readpixel': (10, 8), 'drawpixel': (10, 8)}),
    'printext256':  (0x128d4, 519, 13, {'koutp': (3, 3)}),
}
VGA_BYTES = {name: spec[0] for name, spec in PORTS.items()}
VGA_BYTES.update(readpixel=b'\x8a\x07', drawpixel=b'\x88\x07')
TEXT_NAMES = {'draw_ega_text': 'printext16', 'draw_screen_text': 'printext256'}
CLIP_NAMES = {'_room_upper_clip': '_umost', '_room_lower_clip': '_dmost'}


def column_signature(parsed, *, historical=False):
    """Compare every instruction and OMF field, including the local jump targets."""
    segments, publics, externals, groups, fixups = parsed
    code = segments[1]['data']
    entries = sorted((pos, name.removesuffix('_')) for seg, pos, name in publics if seg == 1)
    entries = [(pos, TEXT_NAMES.get(name, name)) for pos, name in entries]
    spans = {name: (a, b) for (a, name), (b, _) in zip(entries, entries[1:]+[(len(code), '')])}
    if (len(spans) != len(entries) or not COLUMN_TEXT.keys() <= spans.keys()
            or not historical and set(spans) != COLUMN_TEXT.keys()):
        raise ValueError('Unexpected column text public list')
    restore = spans['wallscan'][0] + 3076
    if code[restore:restore+6] != bytes.fromhex('5d5f5ec20800'):
        raise ValueError('Unexpected wallscan return')
    expected, result = 0, {}
    for name, (off, size, count, _) in COLUMN_TEXT.items():
        start, end = spans[name]
        if start != (off if historical else expected) or end != start + size:
            raise ValueError('Unexpected column text layout in ' + name)
        expected += size
        body = bytes(code[start:end])
        if name.startswith('printext'):
            if body[-5] != 0xe9 or end + int.from_bytes(body[-4:], 'little', signed=True) != restore:
                raise ValueError('Text jump misses wallscan return')
            body = body[:-4]  # Distance checked above, different layouts.
        fields = []
        for f in fixups:
            if f.segment != 1 or f.offset >= end or f.offset + f.width <= start:
                continue
            if (not start <= f.offset <= start + len(body) - 4 or f.width != 4
                    or f.location != 9 or f.displacement or f.target[0] != 2
                    or f.frame[0] != 1 or f.frame[1] not in groups):
                raise ValueError('Invalid column text fixup')
            target = externals[f.target[1]]
            fields.append((f.offset - start, f.relative, CLIP_NAMES.get(target, target)))
        if len(fields) != count or len({site for site, _, _ in fields}) != count:
            raise ValueError('Column text reference count differs in ' + name)
        result[name] = (body, fields)
    return result


def text_probes(source, header):
    """Use the original helper declarations and make 10.5 promote the font selector."""
    directory = ROOT / 'src/engine'

    def read(name):
        return (directory / (name + '.c')).read_text(encoding='ascii') + '\n'

    common = ('#define FATE_ENGINE_UNIT\n#define FATE_WALL_UNIT\n' +
              read('wall_columns') + '#undef min\n#undef max\n#undef FP_OFF\n')
    original = ('extern char textfont[], smalltextfont[];\n'
                'extern void readpixel(), drawpixel();\nextern long kinp();\n')
    pragmas = header.decode('ascii').replace('\r', '')
    for name in ('koutp', 'kinp', 'drawpixel', 'readpixel'):
        start = pragmas.index('#pragma aux ' + name + ' =')
        pragma = pragmas[start:pragmas.index('\n\n', start)].rstrip('\\') + ';\n'
        if name == 'koutp':
            a = common.index('#pragma aux koutp')
            common = common[:a] + pragma + common[common.index(';', a)+1:]
        else:
            original += pragma
    original += 'void ' + definition(source, 'printext16').replace(
        'if (fontsize == 1)', 'if ((long)fontsize == 1)') + '\n'
    original += 'void ' + definition(source, 'printext256') + '\n'
    return common + original, common + read('print_text_16') + read('draw_screen_text')


def add_column_sites(table, source, header, engine):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from verify_c_leaf import parsed_leaf_object
    signature = column_signature(engine, historical=True)
    for blob in compile_pair(*text_probes(source, header)):
        if column_signature(parsed_leaf_object(blob)) != signature:
            raise ValueError('Original or restored column text differs')
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    for public, (start, size, _, counts) in COLUMN_TEXT.items():
        code = engine[0][1]['data'][start:start+size]
        instructions = list(decoder.disasm(code, start))
        if sum(i.size for i in instructions) != size:
            raise ValueError('Incomplete column text disassembly')
        uses = calls(source, public)
        for helper, (count, n) in counts.items():
            opcode = VGA_BYTES[helper]
            offsets = [hex(i.address) for i in instructions if bytes(i.bytes) == opcode]
            if uses[helper] != count or len(offsets) != n:
                raise ValueError('Column text call count differs in ' + public)
            entry = table.setdefault(helper, dict(bytes=len(opcode), sha256=digest(opcode), sites={}))
            entry['sites'][public] = offsets


def column_inline_sites(name, raw, size):
    """Return all proven hardware sites relative to a measured text public."""
    if name not in COLUMN_TEXT:
        raise ValueError('Missing column text evidence')
    start, length, _, counts = COLUMN_TEXT[name]
    ledger = json.loads(LEDGER.read_bytes())
    if (raw, size) != (RAW + start, length) or ledger['pins'] != PINS:
        raise ValueError('Column text address or evidence differs')
    result = set()
    for helper in counts:
        row = ledger['helpers'][helper]
        if vga_sites(helper, row['sites']) != (row['bytes'], row['sha256']):
            raise ValueError('Invalid column text helper')
        for offset in row['sites'][name]:
            lo = int(offset, 0) - start
            result.update(range(lo, lo + row['bytes']))
    if len(result) != sum(len(VGA_BYTES[h]) * n for h, (_, n) in counts.items()):
        raise ValueError('Overlapping column text helpers')
    return result


def vga_sites(name, sites):
    """Validate the per-public scope in the portable ledger without running DOS."""
    opcode = VGA_BYTES[name]
    scopes = {fn: (a, size, counts[name][1]) for fn, (a, size, _, counts) in COLUMN_TEXT.items()
              if name in counts}
    if name in PORTS:
        scopes['setxmode'] = MODE_X, MODE_X_SIZE, PORTS[name][2]
    if name == 'koutpw':
        scopes['dorotatesprite'] = SPRITE, ROTATE_END - SPRITE, len(SPRITE_PORTS)
        if sites.get('dorotatesprite') != [hex(SPRITE + i) for i in SPRITE_PORTS]:
            raise ValueError('Unexpected sprite VGA writes')
    if sites.keys() != scopes.keys():
        raise ValueError('Unexpected VGA helper functions')
    for public, (start, size, count) in scopes.items():
        offsets = [int(site, 0) for site in sites[public]]
        if (len(offsets) != count or offsets != sorted(set(offsets))
                or any(not start <= site <= start + size - len(opcode) for site in offsets)):
            raise ValueError('Unexpected VGA instruction range in ' + public)
    return len(opcode), digest(opcode)


ROTATE, SPRITE, ROTATE_END = 0x13977, 0x13ba2, 0x1592b
SPRITE_PORTS = (0x1c2a, 0x1c49)
INTERPOLATE = 'qinterpolatedown16short'


def rotation_signature(parsed, *, historical=False):
    """Compare both publics, including unbound addends and ordered symbolic fields."""
    segments, publics, externals, groups, fixups = parsed
    code = segments[1]['data']
    start = ROTATE if historical else 0
    end = start + ROTATE_END - ROTATE
    entries = sorted((o, n) for k, o, n in publics if k == 1)
    expected = [(start, 'rotatesprite_'), (start + SPRITE - ROTATE, 'dorotatesprite_')]
    if historical:
        entries = [(o, n) for o, n in entries if start <= o <= end]
        expected.append((end, 'clippoly4_'))
    if entries != expected or len(code) < end or (not historical and len(code) != end):
        raise ValueError('Unexpected rotation public layout')
    fields = []
    for f in fixups:
        if f.segment != 1 or f.offset >= end or f.offset + f.width <= start:
            continue
        if (not start <= f.offset <= end - 4 or f.width != 4 or f.location != 9 or
                f.displacement or f.frame != (1, 2) or 2 not in groups or
                f.target[0] != 2 or not 0 < f.target[1] < len(externals)):
            raise ValueError('Unexpected rotation fixup')
        name = externals[f.target[1]]
        if historical and name == '_vidoption':
            name = '_video_backend'
        fields.append((f.offset - start, f.relative, name))
    if (len(fields) != 360 or len({i for i, _, _ in fields}) != 360 or
            sum(rel for _, rel, _ in fields) != 67):
        raise ValueError('Unexpected rotation reference counts')
    return code[start:end], fields


def check_sprite_paths(instructions, fields, body, image, pointers, data):
    """Both clip arrays reach the same code by one jump and one fallthrough."""
    lo, entry, end = 0x484, 0x4eb, 0x532
    edges = []
    for pc, (_, op, dest) in instructions.items():
        if not op.startswith('j'):
            continue
        target = int(dest, 0) if dest.startswith('0x') else -1
        if entry <= pc < end:
            if not entry <= target <= end or target not in instructions:
                raise ValueError('Unexpected interpolation helper branch')
        elif lo <= pc < entry or lo <= target < end:
            edges.append((pc, op, target))
    if (edges != [(0x492, 'jle', 0x4be), (0x4bc, 'jmp', entry)] or
            instructions.get(0x4e9) != (2, 'mov', 'ecx, edi') or
            not {lo, 0x4be, entry, end} <= instructions.keys()):
        raise ValueError('Unexpected sprite interpolation branches')
    operands = [(0x4b8, False, '_uplc'), (0x4e5, False, '_dplc')]
    caller = bytearray(body[lo:end])
    if [(i, r, n) for i, r, n in fields if lo - 4 < i < end] != operands:
        raise ValueError('Unexpected sprite interpolation operands')
    targets = []
    raw = RAW + SPRITE
    base = raw - 0x25600
    for off, _, name in operands:
        if any(caller[off-lo:off-lo+4]):
            raise ValueError('Unexpected sprite interpolation addend')
        caller[off-lo:off-lo+4] = data[name].to_bytes(4, 'little')
        targets.append((base + off, 0x80000 + data[name]))
    if (caller != image[raw+lo:raw+end] or
            list(pointers.between(base+lo, base+end)) != targets):
        raise ValueError('Unexpected sprite interpolation context or LE targets')


def add_sprite_sites(table, source, engine, kit, reference):
    from build_watcom100a import compile_modules, rotated_sprite
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from compare_exe import TARGET_SHA256
    from le_fixups import read_le_fixups
    from verify_c_leaf import DATA_OFFSETS, parsed_leaf_object
    image = reference.read_bytes()
    if digest(image) != TARGET_SHA256:
        raise ValueError('Expected exact demo image')
    code, fields = rotation_signature(engine, historical=True)
    module = rotated_sprite()
    with TemporaryDirectory(prefix='rotation-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        compile_modules(kit, stage, [module])
        rebuilt = parsed_leaf_object((stage / module.name).read_bytes())
    if rotation_signature(rebuilt) != (code, fields):
        raise ValueError('Restored rotation differs from ENGINE.OBJ')
    text = (ROOT / 'src/engine/rotated_sprite.c').read_text(encoding='ascii')
    restored = definition(text[text.index('void rotatesprite('):], 'dorotatesprite')
    early = early_paths(definition(source, 'dorotatesprite'), 'dorotatesprite', DRAW_CUTOFFS)
    for caller in (early, restored):
        args = re.findall(r'\bqinterpolatedown16short\(([^;]+)\);', re.sub(r'\s+', '', caller))
        if (args != ['(long)(&uplc[dax1]),dax2-dax1,yplc,yinc',
                     '(long)(&dplc[dax2]),dax1-dax2,yplc,yinc'] or
                body_calls(caller).count('koutpw') != 2):
            raise ValueError('Unexpected sprite helper calls')
    shift = SPRITE - ROTATE
    body = code[shift:]
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {pc: (size, op, args) for pc, size, op, args in decoder.disasm_lite(body, 0)}
    check_sprite_paths(instructions, [(i-shift, r, n) for i, r, n in fields], body,
                       image, read_le_fixups(image)['pointers'], DATA_OFFSETS)
    writes = tuple(pc for pc, ins in instructions.items() if ins == (2, 'out', 'dx, ax'))
    if (writes != SPRITE_PORTS or any(i-3 <= off-shift < i+2 for i in writes for off, _, _ in fields)
            or any(image[RAW+SPRITE+i:RAW+SPRITE+i+2] != VGA_BYTES['koutpw'] for i in writes)):
        raise ValueError('Unexpected sprite VGA instructions')
    table['koutpw']['sites']['dorotatesprite'] = [hex(SPRITE+i) for i in writes]


# For these revision differences check all three views together. Counts in
# the later ENGINE.C and the recovered caller precede offsets relative to
# the original public. Some paths converge on one expansion in the object.
DRAW_SITES = {
    'drawline16': ('drawline16', {'mul5': (4, 4, (0x23f, 0x2ac, 0x3c9, 0x44e))}),
    'draw2dscreen': ('draw_2d_screen', {'mul5': (2, 2, (0x386, 0x770))}),
    'screencapture': ('screencapture', {'mul5': (1, 1, (0x1ff,))}),
    'drawalls': ('wall_bunch', {
        'mulscale16': (8, 2, (0x159, 0x794)),
        'copybufbyte': (4, 4, (0x15e0, 0x1b81)),
    }),
    'drawsprite': ('world_sprite', {
        'mulscale16': (18, 8, (0x1ce, 0x2b8, 0xb0b, 0xb1d, 0xb3b, 0xb4f, 0x24cf, 0x25c5)),
        'mulscale8': (2, 2, (0x4da,)),
        'divscale32': (1, 1, (0x3b3,)),
    }),
    'dorotatesprite': ('rotated_sprite', {
        INTERPOLATE: (2, 2, (0x4eb,)),
        'scale': (3, 3, (0x14c, 0x15e)),
        'mulscale16': (9, 8, (0x185, 0x195, 0x1f6, 0x20d, 0x4a6, 0x4d0, 0x660, 0x677)),
        'divscale32': (1, 1, (0x605,)),
    }),
    'drawmapview': ('drawmapview', {
        'getclipmask': (5, 5, (0x271, 0xd8c, 0xe52, 0xf20, 0xfa1)),
    }),
    'makeradarang': ('rebuild_view_angle_table', {'mulscale16': (1, 2, (0x14, 0x52))}),
    'setview': ('setview', {'divscale16': (2, 1, (0xaf,)), 'divscale32': (2, 1, (0x6a,))}),
    'setaspect': ('setview', {'divscale32': (2, 1, (0x1c,))}),
}


def check_row_offsets(source, symbol, argument, count):
    """Only the 640-pixel row calculation qualifies this three-byte LEA."""
    body = re.sub(r'//[^\n]*|/\*.*?\*/', '', definition(source, symbol), flags=re.S)
    args = re.findall(r'\bmul5\s*\(([^()]+)\)\s*<<\s*7\b', body)
    if ([re.sub(r'\s+', '', arg) for arg in args] != [argument] * count or
            body_calls(body).count('mul5') != count):
        raise ValueError('Unexpected 640-pixel row calculation in ' + symbol)


def check_draw_sites(publics, counts, sites, source=None):
    starts = {name.removesuffix('_'): off for seg, off, name in publics if seg == 1}
    reviewed = set()
    for symbol, (file, groups) in DRAW_SITES.items():
        text = (ROOT / 'src/engine' / (file + '.c')).read_text(encoding='ascii')
        if symbol == 'dorotatesprite':
            # Skip the multiline prototype before the page queue.
            text = text[text.index('void rotatesprite('):]
        restored = calls(text, file if symbol == 'makeradarang' else symbol)
        for name, (early, current, positions) in groups.items():
            if name == 'mul5':
                arg = {'drawline16': 'y1', 'draw2dscreen': '200+yp1', 'screencapture': 'qsetmode'}[symbol]
                check_row_offsets(text, symbol, arg, current)
                if source is not None:
                    check_row_offsets(source, symbol, arg, early)
            alias = 'wall_copybufbyte' if (symbol, name) == ('drawalls', 'copybufbyte') else name
            if (counts.get(symbol, {}).get(name) != early or restored[alias] != current or
                    symbol not in starts or sites.get((symbol, name)) != [starts[symbol]+i for i in positions]):
                raise ValueError(f'Unverified {name} layout in {symbol}')
            reviewed.add((symbol, name))
    return reviewed


def generate(directory, obj, rekit=None, *, rotation=None):
    from verify_c_leaf import parsed_leaf_object
    source = checked(directory / 'ENGINE.C', SOURCE).decode('cp437').replace('\r', '')
    header = checked(directory / 'PRAGMAS.H', PRAGMAS)
    vesa = checked(directory / 'VES2.H', VESA).decode('cp437').replace('\r', '')
    engine = parsed_leaf_object(checked(obj, ENGINE))
    segments, publics, _, _, fixups = engine
    code = segments[1]['data']
    if len(code) != SIZE:
        raise ValueError('Wrong engine CODE extent')
    helpers = compile_helpers(header, vesa, source)
    if len(helpers) != 159 or len(set(helpers.values())) != len(helpers):
        raise ValueError('Ambiguous or incomplete helper set')
    for name, expected in SHORT.items():
        body = helpers[name]
        if (len(body), digest(body)) != expected:
            raise ValueError('Unexpected short arithmetic witness ' + name)
    table = relocated_sites(source, engine, obj, rekit) if rekit is not None else {}
    sites = match_sites(helpers, code, publics, fixups, table)
    check_banked_copies(code, sites.get(('setvisualpage', 'copybufbyte'), []))
    counts = vesa_calls(vesa)
    for symbol, _ in sites:
        if symbol not in counts:
            counts[symbol] = engine_calls(source, symbol)
    reviewed = check_draw_sites(publics, counts, sites, source)
    for (symbol, name), offsets in sorted(sites.items()):
        count = counts[symbol][name]
        if name == 'mul5' and (symbol, name) not in reviewed:
            raise ValueError('Unreviewed mul5 caller ' + symbol)
        if ((symbol, name) not in reviewed and count != len(offsets) and
                REVIEWED_COUNTS.get((name, symbol)) != (count, len(offsets))):
            continue
        body = helpers[name]
        entry = table.setdefault(name, dict(bytes=len(body), sha256=digest(body), sites={}))
        entry['sites'][symbol] = [hex(off) for off in offsets]
    table.update(mode_x_sites(source, header, engine))
    add_column_sites(table, source, header, engine)
    if rotation:
        add_sprite_sites(table, source, engine, *rotation)
    else:
        del table[INTERPOLATE]['sites']['dorotatesprite']
    check_boundaries(code, publics, table, fixups)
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
        expected = SHORT.get(name)
        if name in VGA_BYTES:
            expected = vga_sites(name, entry['sites'])
        if type(size) is not int or (expected is None and size < 6):
            raise ValueError(f'Invalid {name} helper size')
        if expected and expected != (size, entry['sha256']):
            raise ValueError(f'Invalid {name} short signature')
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


# These offsets are evidence in the verified image, never linker inputs.
# Require one whole object sequence, including the profile-specific frame.
GAME_GROUPS = (
    ('sprite_interaction', 'interact_with_sector_sprites',
     (0x4eb01, 0x4eb17, 0x4eb55), ('klabs',) * 3, (('pickup.obj',) * 3,)),
    ('find_spawn_position', 'find_spawn_position', (0x53c22,), (SINGLE,), (('spawnpos.obj',),)),
    ('initialize_ripple_tables', 'initialize_ripple_tables', (0x5412e,), ('klabs',), (('ripinit.obj',),)),
    ('interpolation_draw', 'dointerpolations', (0x59be5,), (SINGLE,), (('intdraw.obj',),)),
    ('crushers', 'init_crush_bank', (0x65563,), ('klabs',), (('crushers.obj',),)),
    ('crushers', 'update_level_effects', (0x65d0c,), ('klabs',), (('crushers.obj',),)),
    ('moving_sprite_physics', 'update_moving_sprite_physics',
     (0x39013, 0x3904d, 0x39073), ('mulscale13', 'dmulscale14', 'dmulscale14'),
     (('mpkick.obj',) * 3,)),
    ('sprite_view', 'update_sprite_view',
     (0x4fa89, 0x4faa0, 0x4fab8, 0x4fadf, 0x4faf2), (SINGLE,) * 3 + ('klabs',) * 2,
     (('sprview.obj',) * 5,)),
    ('render_gameplay_frame', 'render_playback_frame',
     (0x51ae6, 0x51b0f, 0x51b38, 0x51b61, 0x51b8a, 0x51bc4, 0x51ca4, 0x5258c),
     (SINGLE,) * 6 + ('dmulscale12', 'scale'),
     (('frcamera.obj',) * 6 + ('frselect.obj',) * 2, ('frame100.obj',) * 8)),
    ('menus', 'render_save_slot_preview',
     (0x5f065, 0x5f095, 0x5f0c1, 0x5f0ed, 0x5f11e, 0x5f152), (SINGLE,) * 6,
     (('menuunit.obj',) * 6,)),
)


def game_calls(text, function, helpers):
    """Check the restored calls without assuming the game's historical source."""
    order = call_order(text, function)
    if function == 'update_sprite_view':
        # INTERPOLATE expands once for each coordinate.
        macro = re.findall(r'^#define INTERPOLATE\(field, reg\) (.*)$', text.replace('\\\n', ' '), re.M)
        if len(macro) != 1 or [k for k in body_calls(macro[0]) if k in helpers] != [SINGLE]:
            return ()
        order = [SINGLE if k == 'INTERPOLATE' else k for k in order]
    order = tuple(k for k in order if k in helpers)
    if function == 'update_moving_sprite_physics':
        # Three alternative storage choices in the source, one in mpkick.
        if order[:3] != ('mulscale13',) * 3:
            return ()
        order = order[2:]
    return order


def mixed_absolute_values(rows, image, helper):
    """Check all six bytes, then tag only the inline sign test and conditional jump."""
    if helper.get('bytes') != 6 or not any(helper.get('sites', {}).values()):
        return
    for function, offsets, unit, obj, tail_unit, tail_obj, call in (
            ('play_crusher_sound', (0x65af9, 0x65b0b), 'crushers', 'crushers',
             'crushers', 'crushers', 'skip_nonnegative_distance'),
            ('tagcode', (0x50882,), 'tagcode', 'tagcode', 'board_environment_late', 'blatemov', 'klabs')):
        path = f'src/fate/{unit}.c'
        region = [r for r in rows if offsets[0] <= int(r['raw_offset'], 0) < offsets[-1] + 6]
        if (len(region) != len(offsets) * 2 or
                calls((ROOT / path).read_text(encoding='ascii'), function)[call] != len(offsets)):
            continue
        for start, head, tail in zip(offsets, region[::2], region[1::2], strict=True):
            if (any(r['region'] != 'CODE' or r['component'] != 'Fate' or r['evidence'] != 'source role only'
                    for r in (head, tail))
                    or head['implementation'] != 'inline assembly' or head['bytes'] != 4
                    or head['source'] != path or head.get('object') != obj + '.obj'
                    or tail['implementation'] != 'compiler instructions' or tail['bytes'] < 2
                    or tail['source'] != f'src/fate/{tail_unit}.c' or tail.get('object') != tail_obj + '.obj'
                    or int(head['raw_offset'], 0) != start or int(tail['raw_offset'], 0) != start + 4
                    or digest(image[start:start+6]) != helper['sha256']):
                break
        else:
            for head in region[::2]:
                head.update(historical_assembly=True, historical_helper='klabs', historical_function=function,
                            evidence='Build klabs sign test and branch with a verified compiler NEG')


def game_evidence(rows, image, ledger):
    """Accept only complete marker groups with an independently verified witness."""
    if ledger.get('pins') != PINS:
        return
    helpers = ledger['helpers']
    mixed_absolute_values(rows, image, helpers.get('klabs', {}))
    inline = [r for r in rows if r['implementation'] == 'inline assembly' and r['component'] == 'Fate']
    for unit, fn, offsets, names, profiles in GAME_GROUPS:
        path = f'src/fate/{unit}.c'
        group = [r for r in inline if r['source'] == path and
                 offsets[0] <= int(r['raw_offset'], 0) <= offsets[-1]]
        if (tuple(int(r['raw_offset'], 0) for r in group) != offsets or
                tuple(r.get('object') for r in group) not in profiles):
            continue
        text = (ROOT / path).read_text(encoding='ascii')
        if unit == 'menus':
            if text.count('#include "save_slot_preview.c"') != 1:
                continue
            text = (ROOT / 'src/fate/save_slot_preview.c').read_text(encoding='ascii')
        if game_calls(text, fn, helpers) != names:
            continue
        for row, start, name in zip(group, offsets, names, strict=True):
            entry = helpers[name]
            n = row['bytes']
            if (row['region'] != 'CODE' or row['evidence'] != 'source role only'
                    or n != entry['bytes'] or not any(entry['sites'].values())
                    or digest(image[start:start+n]) != entry['sha256']
                    or (n < 6 and SHORT.get(name) != (n, entry['sha256']))):
                break
        else:
            for row, name in zip(group, names, strict=True):
                row.update(historical_assembly=True, historical_helper=name, historical_function=fn,
                           evidence='Restored call order and complete Build PRAGMAS.H and ENGINE.OBJ helper')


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
    parser.add_argument('--rotation', type=Path, nargs=2, metavar=('WATCOM100A', 'REFERENCE'),
                        help='Rebuild the full sprite unit and check both paths against the demo')
    args = parser.parse_args()
    if args.game_source:
        text = checked(args.game_source, GAME).decode('cp437').replace('\r', '')
        if overlay_calls(text, 'drawoverheadmap') != OVERLAY:
            raise ValueError('Unexpected overhead map helper sequence in the original GAME.C')
        print(f'PASS: {len(OVERLAY)} historical overhead map helper calls')
    result = generate(args.directory, args.obj, args.rekit, rotation=args.rotation)
    expected = json.loads(LEDGER.read_bytes())
    if not args.rotation:
        for name in (INTERPOLATE, 'koutpw'):
            del expected['helpers'][name]['sites']['dorotatesprite']
        print('SKIPPED: supply --rotation to verify sprite interpolation and VGA writes')
    if args.rekit is None:
        for name in RELOCATED:
            del expected['helpers'][name]
        # Without the two ksqrtasm witnesses we cannot separate their klabs prefixes.
        del expected['helpers']['klabs']['sites']['hitscan']
        print('SKIPPED: supply --rekit to verify relocated helpers and hitscan klabs')
    if result != expected:
        raise ValueError('Historical helper evidence differs from the reviewed ledger')
    print(f'PASS: {len(result["helpers"])} historical Build helpers')
