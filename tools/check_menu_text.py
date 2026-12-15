"""Exercise both tile fonts, the shadow pass and the compiler's shared return."""
import argparse
from pathlib import Path
from struct import pack, unpack

from check_runtime_copy_interiors import mutate_code
from check_start_hook import DS, image
from differential import Contract, Machine
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

SMALL, MENU, END = 0x385f4, 0x386d3, 0x38800
ROUTINES = (('draw_small_tile_text_', SMALL, 223, 8), ('draw_menu_text_', MENU, 301, 6))
TEXT, STACK, STOP = 0x310000, 0x3ff000, 0x3fff00
X, Y, WIDTH, HEIGHT = 80, 24, 640, 480
ZOOMS, SPACING = (0x7000, 0x5400), (8, 11)
GLYPHS = {ord('A'): 123, ord('B'): 0, ord('C'): 456}
WINDOW = (11, 17, 298, 167)
FUNCTIONS = {
    'strlen_': 0x60381, 'menu_glyph_tile_': 0x38499,
    'draw_screen_text_': 0x560de, 'rotatesprite_': 0x57181,
}
OFFSETS = {
    '_presentation_width': 0x287e90, '_presentation_height': 0x287e8c,
    '_menu_font_zoom': 0x12de8, '_small_text_character_widths': 0x12df4,
    '_character_types': 0x1f20, '_window_left': 0x286b9c, '_window_top': 0x286b94,
    '_window_right': 0x286b98, '_window_bottom': 0x286b90,
}


def bind_pair(obj, base=SMALL, *, loaded=False, offsets=OFFSETS):
    targets = {key: value + (DS if loaded else 0) for key, value in offsets.items()}
    for symbol, entry, size, count in ROUTINES:
        body, refs = bind_leaf_details(obj, symbol, targets, address=base + entry - SMALL,
                                       functions=FUNCTIONS)
        if len(body) != size or len(refs) != count:
            raise ValueError(f'{symbol}: size or relocation count differs')
        yield entry, body, refs


def verify(executable, obj, pointers, offsets=OFFSETS):
    for entry, body, refs in bind_pair(obj, offsets=offsets):
        verify_leaf_relocations(body, refs, pointers, entry)
        raw = entry + 0x25600
        if body != executable[raw:raw + len(body)]:
            raise ValueError('Text renderer bytes differ')


def exercise(base, code, small, font, shade, text):
    start = base if small else base + MENU - SMALL
    contract = Contract(start, STOP, STACK, cleanup=8, stack_scratch=64 if small else 68)
    machine = Machine(contract, code, code_address=base)
    machine.write(TEXT, text + b'\0')

    def data(name, value, delta=0):
        machine.write(DS + OFFSETS[name] + delta, value)

    data('_presentation_width', pack('<I', WIDTH))
    data('_presentation_height', pack('<I', HEIGHT))
    for key, value in zip(('left', 'top', 'right', 'bottom'), WINDOW):
        data('_window_' + key, pack('<I', value))
    data('_menu_font_zoom', pack('<II', *ZOOMS))
    data('_small_text_character_widths', pack('<II', *SPACING))
    data('_character_types', b'\x40', ord('A') + 1)
    data('_character_types', b'\x20', ord('7') + 1)
    data('_character_types', b'\x80', 0)  # 0xff + 1 wraps to unsigned char.
    data('_character_types', b'\xe0', ord('Z') + 1)

    def measure(m):
        assert m.register('eax') == TEXT
        m.record('length', len(text))
        return {'eax': len(text)}

    def lookup(m):
        value = m.register('eax')
        m.record('lookup', value)
        return {'eax': GLYPHS[value]}

    def draw(kind, words):
        def capture(m):
            args = unpack(f'<{words}I', m.read(m.register('esp') + 4, words * 4))
            m.record(kind, *(m.register(k) for k in ('eax', 'edx', 'ebx', 'ecx')), args)
            return {'eax': 0x1234, 'edx': 0x5678, 'ebx': 0x9abc, 'ecx': 0xdef0}
        return capture

    machine.stub(FUNCTIONS['strlen_'], measure)
    machine.stub(FUNCTIONS['menu_glyph_tile_'], lookup)
    for target, kind, words in (('draw_screen_text_', 'shadow', 2), ('rotatesprite_', 'glyph', 8)):
        address = FUNCTIONS[target]
        machine.add_code(address, b'\xc2' + pack('<H', words * 4))
        machine.stubs[address] = draw(kind, words)
    registers = dict(eax=X, edx=Y, ebx=shade, ecx=TEXT, ebp=0x1234, esi=0x5678, edi=0x9abc)
    return machine.run(registers, (font,)).calls


def expected(small, font, shade, text):
    if not small and font == 2:
        return (('shadow', X, Y, 0x60, 0xffffffff, (TEXT, 0)),
                ('shadow', X - 1, Y - 1, 0x70, 0 if shade == -1 else 0xffffffff, (TEXT, 0)))
    events = [('length', len(text))]
    for index, ch in enumerate(text):
        if not small and font == 0:
            events.append(('lookup', ch))
            tile = GLYPHS[ch]
        elif ch in (ord('A'), ord('Z'), 0xff):
            tile = ch + 0x7c4
        elif ch == ord('7'):
            tile = ch + 0x7c9
        else:
            tile = 0
        if tile:
            position = X + index * SPACING[font]
            bounds = WINDOW if small else (0, 0, WIDTH - 1, HEIGHT - 1)
            signed_shade = ((shade + 128) % 256 - 128) & 0xffffffff
            events.append(('glyph', position << 16, Y << 16, 65536 if small else ZOOMS[font], 0,
                           (tile, signed_shade, 0, 0x92 if small else 0x12, *bounds)))
    return tuple(events)


def check(executable, obj):
    pointers = read_le_fixups(executable)['pointers']
    verify(executable, obj, pointers)
    original = image(executable)[SMALL:END]
    placements = [(SMALL, original)]
    for base in (SMALL, 0x340000):
        code = b''.join(body for _, body, _ in bind_pair(obj, base, loaded=True))
        placements.append((base, code))

    cases = [(False, 0, -6, b'ABC'), (False, 0, 7, b''), (False, 0, 0x80, b'BBCA')]
    cases.extend((False, 2, shade, b'ABC') for shade in (-1, 0, 255, -128))
    cases.extend((small, font, shade, text) for small, font in ((True, 0), (True, 1), (False, 1))
                 for shade, text in ((4, b'A!7'), (-1, b''), (128, b'  7'), (0x1ff, b'Z\xff!A')))
    for case in cases:
        want = expected(*case)
        for base, code in placements:
            result = exercise(base, code, *case)
            assert result == want, (hex(base), case, result, want)

    def reject(candidate, offsets=OFFSETS):
        try:
            verify(executable, candidate, pointers, offsets)
        except ValueError:
            return
        raise AssertionError('Text renderer mutation accepted')

    # Include the shared six-byte epilogue and the jump back from the menu text.
    for offset in (0, MENU - SMALL - 6, MENU - SMALL, len(original) - 5):
        reject(mutate_code(obj, offset, original[offset] ^ 1))
    reject(obj, dict(OFFSETS, _window_top=OFFSETS['_window_left']))
    reject(obj, dict(OFFSETS, _menu_font_zoom=OFFSETS['_small_text_character_widths']))
    print(f'PASS: 524 exact text renderer bytes, 14 LE references and shared return, '
          f'{len(cases)} cases at {len(placements)} placements, 6 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
