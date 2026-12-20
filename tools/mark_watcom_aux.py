"""Mark Watcom inline byte streams in a temporary source copy."""
import argparse
from pathlib import Path
import re

PREFIX = re.compile(r'#\s*pragma\s+aux\s+[a-zA-Z_]\w*\s*=\s*')
TOKENS = re.compile(
    r'"(?:\\.|[^"\\])*"|/\*.*?\*/|//[^\n]*|\\\r?\n|[A-Za-z_]\w*|0[xX][0-9a-fA-F]+|\d+|[,;]|[^\s]',
    re.S,
)
METADATA = {'parm', 'value', 'modify', 'aborts', 'loadds', 'nomemory', 'frame', 'far', 'near'}

# Only annotated rel8 branches are adjusted. The object verifier
# independently requires the adjusted jump to reach the same instruction.
# One count describes complete marker pairs. Two counts describe start and end markers.
MARKER_REL8 = re.compile(
    r'"db (7[0-9a-f]|0?eb)h,[ \t]*(?:0)?([0-9a-f]{2})h" '
    r'/\* marker-rel8 ([+-][1-9]\d*|0)(?:,([+-][1-9]\d*|0))?(?: (widen|widen-jcc))? \*/'
)
MARKER_REL32 = re.compile(
    r'0x0f\s+0x(8[0-9a-f])\s+0x([0-9a-f]{2})\s+'
    r'0x([0-9a-f]{2})\s+0x([0-9a-f]{2})\s+0x([0-9a-f]{2})\s+'
    r'/\* marker-rel32 ([+-][1-9]\d*|0),([+-][1-9]\d*|0) \*/'
)


def adjust_short_branches(body, unique_ends):
    def adjust_near(match):
        opcode, *values = match.groups()
        displacement = int.from_bytes(bytes(int(v, 16) for v in values[:4]), 'little', signed=True)
        displacement += int(values[4]) + int(values[5]) * (2 if unique_ends else 1)
        encoded = displacement.to_bytes(4, 'little', signed=True)
        return '0x0f 0x' + opcode + ' ' + ' '.join(f'0x{b:02x}' for b in encoded)

    body = MARKER_REL32.sub(adjust_near, body)
    if 'marker-rel32' in body:
        raise ValueError("Unsupported marker-rel32 annotation")
    def adjust(match):
        opcode, encoded, starts, ends, widen = match.groups()
        before = int(encoded, 16)
        displacement = before if before < 0x80 else before - 0x100
        after = displacement + int(starts) + int(ends or starts) * (2 if unique_ends else 1)
        if widen == 'widen' and opcode not in ('eb', '0eb'):
            raise ValueError("Marker widening requires an unconditional jump")
        if widen == 'widen-jcc' and not 0x70 <= int(opcode, 16) <= 0x7f:
            raise ValueError("Conditional widening requires a conditional jump")
        if not -128 <= after <= 127:
            if not widen:
                raise ValueError("Marker-adjusted short branch exceeds signed byte range")
            # Growth shifts a forward target by the same amount as the JMP.
            # A backward target stays put while the end of the JMP moves.
            if displacement < 0:
                after -= 4 if widen == 'widen-jcc' else 3
            encoded = ', '.join(f'0{byte:02x}h' for byte in after.to_bytes(4, 'little', signed=True))
            if widen == 'widen-jcc':
                return f'"db 0fh, 0{int(opcode, 16) + 0x10:02x}h, {encoded}"'
            return f'"db 0e9h, {encoded}"'
        hex_byte = f'{after & 0xff:02x}'
        if hex_byte[0].isalpha():
            hex_byte = '0' + hex_byte
        return f'"db {opcode}h, {hex_byte}h"'

    adjusted = MARKER_REL8.sub(adjust, body)
    if 'marker-rel8' in adjusted:
        raise ValueError("Unsupported marker-rel8 annotation")
    return adjusted


def distinguish_cleanup_calls(source):
    """Give repeated simple POP helpers separate end tags in diagnostic builds."""
    cleanup = re.compile(
        r'^extern void (?P<name>\w+)\(void\);\r?\n'
        r'#pragma aux (?P=name) = "pop e(?:bp|si|di|bx)" modify exact \[\];(?=\r?$)', re.M)
    for decl in list(cleanup.finditer(source)):
        name = decl['name']
        call = re.compile(r'^([ \t]+)' + re.escape(name) + r'(?=\(\);[ \t]*\r?$)', re.M)
        calls = list(call.finditer(source))
        if len(calls) < 2:
            continue
        copies = []
        for index, match in reversed(list(enumerate(calls[1:], 1))):
            alias = f'{name}_marker_{index}'
            if alias in source:
                raise ValueError(f'Duplicate diagnostic helper {alias}')
            copies.append(re.sub(r'\b' + name + r'\b', alias, decl[0]))
            source = source[:match.start()+len(match[1])] + alias + source[match.end():]
        source = source.replace(decl[0], '\n'.join([decl[0], *copies]), 1)
    return source


def distinguish_graphics_tails(source):
    """Keep Watcom from folding two different callers after markers grow the tails."""
    # Only split these exact single-line helpers. Leave both calls in the
    # begin macro together so its two entries still share their real suffix.
    for helper, declaration, boundary, count in (
        ('restore_bank', 'extern void restore_bank(void);\n'
         '#pragma aux restore_bank = 0x66 0x0b 0xfb modify exact [edi];',
         'void step_cga_up_alternate(void)', 1),
        ('write_graphics_controller', 'extern void write_graphics_controller(int value, short port);\n'
         '#pragma aux write_graphics_controller = "out dx,ax" parm [eax] [edx] modify exact [];',
         '#define DEFINE_END_PLANAR_DRAWING(', 4),
    ):
        if declaration not in source or boundary not in source:
            continue
        head, tail = source.split(boundary, 1)
        alias = helper + '_marker_tail'
        if head.count(declaration) != 1 or alias in source or tail.count(helper + '(') != count:
            raise ValueError('Unexpected graphics helper layout')
        copy = declaration.replace(helper, alias)
        head = head.replace(declaration, declaration + '\n' + copy)
        source = head + boundary + tail.replace(helper + '(', alias + '(')
    return source


def instrument(source, unique_ends=False):
    if unique_ends:
        source = distinguish_graphics_tails(distinguish_cleanup_calls(source))
    units = 0

    def wrap(match):
        nonlocal units
        original = match[0]
        original = adjust_short_branches(original, unique_ends)
        prefix = PREFIX.search(original)
        if not prefix:
            if any(token[0] == '=' for token in TOKENS.finditer(original)):
                raise ValueError(f'Unsupported aux pragma spelling {original!r}')
            return original
        first = last = None
        substantive = False
        commas = []
        for token in TOKENS.finditer(original, prefix.end()):
            value = token[0]
            if value in METADATA or value == ';':
                break
            if value == ',':
                commas.append(token.start())
                continue
            if value in ('\\\n', '\\\r\n') or value.startswith(('/*', '//')):
                continue
            if value[0].isalpha() or value[0] == '_' or value[0].isdigit() or value.startswith('"'):
                first = token.start() if first is None else first
                last = token.end()
                substantive |= value != '""'
            else:
                raise ValueError(f'Unhandled inline operand {value!r} in {original!r}')
        if not substantive:
            return original
        units += 1
        body = ''.join(value for index, value in enumerate(original[first:last], first)
                       if index not in commas)
        trailing = ''.join(value for index, value in enumerate(original[last:], last)
                           if index not in commas)
        if unique_ends:
            if units > 127:
                raise ValueError('Too many distinct end markers in one source file')
            end = f'0xcd {0x80 + units:#x}'
        else:
            end = '0xf4'
        return original[:first] + '0xf1 ' + body + ' ' + end + trailing

    # Preserve physical newlines while joining each pragma's continuation.
    logical = re.compile(r'^[ \t]*#[ \t]*pragma[ \t]+aux\b(?:[^\r\n\\]|\\[^\r\n]|\\\r?\n)*', re.M)
    return logical.sub(wrap, source), units

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('marked', type=Path)
    args = parser.parse_args()
    content, units = instrument(args.source.read_text(encoding='utf-8'))
    args.marked.write_text(content, encoding='utf-8')
    print(f'Marked {units} nonempty pragma bodies')
