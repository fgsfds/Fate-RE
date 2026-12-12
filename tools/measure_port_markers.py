"""Measure isolated Watcom port helpers without moving the surrounding switch."""
import re

from mark_watcom_aux import instrument

# Marking all calls widens a branch and causes Watcom to move a basic block.
# Each probe keeps exactly one group of port helpers marked.
PORTS = {'sxbyte': {'kinp': b'\xec', 'koutp': b'\xee'}, 'sxword': {'koutpw': b'\x66\xef'}}


def port_sources(source):
    if re.search(r'^\s*#\s*include\b', source, re.M):
        raise ValueError('Expected a self-contained port unit')
    marked, total = instrument(source)
    before, after = source.splitlines(keepends=True), marked.splitlines(keepends=True)
    if len(before) != len(after) or total != sum(map(len, PORTS.values())):
        raise ValueError('Port helper inventory changed')
    result = {}
    for name, helpers in PORTS.items():
        lines, seen = before[:], set()
        for i, (old, new) in enumerate(zip(before, after)):
            if old == new:
                continue
            header = re.match(r'^\s*#pragma\s+aux\s+(\w+)\s*=', old)
            if not header:
                raise ValueError('Expected single-line port helpers')
            helper = header[1]
            if helper in helpers:
                lines[i] = new
                seen.add(helper)
        if seen != helpers.keys():
            raise ValueError('Missing port helper')
        result[name] = ''.join(lines)
    return result


def stage_ports(build, directory, commands):
    matches = [line for line in commands if line.lower().startswith('wcc386 setxmode.c ')]
    if not matches:
        return
    command, = matches
    if not all('setxmode.' + ext in command for ext in ('c', 'obj', 'log')):
        raise ValueError('Unrecognized Mode X compile command')
    for name, source in port_sources((build / 'setxmode.c').read_text(encoding='latin-1')).items():
        with (directory / (name + '.c')).open('x', encoding='latin-1') as stream:
            stream.write(source)
        commands.append(command.replace('setxmode.', name + '.'))


def measure_ports(build, directory, original):
    from compare_watcom_markers import compare, decode

    symbol = 'setxmode_'
    decoded = decode(original, symbol, False, ())
    instructions = {(i.address, i.address + i.size): bytes(i.bytes) for i in decoded.instructions}
    ports = {span for span, opcode in instructions.items() if any(
        opcode in helpers.values() for helpers in PORTS.values())}
    measured = set()
    changes = set()
    for name, source in port_sources((build / 'setxmode.c').read_text(encoding='latin-1')).items():
        if (directory / (name + '.c')).read_text(encoding='latin-1') != source:
            raise ValueError('Unverified split marker source')
        log = (directory / (name + '.log')).read_text(encoding='ascii', errors='replace')
        if 'Error!' in log or not re.search(r',\s*0 errors', log):
            raise ValueError('Invalid split marker compilation')
        spans = []
        size, count, _, widths, calls = compare(
            original, (directory / (name + '.obj')).read_bytes(), symbol, invocation_ranges=spans)
        if (size != sum(end - start for start, end in instructions) or not spans
                or len(spans) != calls or count != sum(b - a for a, b in spans)
                or any(instructions.get(span) not in PORTS[name].values() for span in spans)
                or len(set(spans)) != calls or measured.intersection(spans)):
            raise ValueError('Unexpected or overlapping port markers')
        measured.update(spans)
        changes.update(widths)
    if measured != ports:
        raise ValueError('Incomplete port marker coverage')
    return size, sum(b - a for a, b in measured), sorted(measured), sorted(changes), len(measured)
