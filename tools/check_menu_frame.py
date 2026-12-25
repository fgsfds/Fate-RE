"""Check menu redraw, argument widths and the shared renderer return path."""
import argparse
from pathlib import Path
from struct import pack, unpack

from check_start_hook import image
from bind_menus import UNIT
from check_runtime_copy_interiors import mutate_code
from differential import Contract, Machine
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, DATA = 0x39511, 298, 0x80000
STACK, STOP, CONTEXT = 0x3f0000, 0x3ff000, 0x311000
ADVANCE, ROTATE, ENTRIES, MARKER = 0x390c7, 0x57181, 0x38ac0, 0x39143
PREVIEW, FLIP, RETURN = 0x39c45, 0x4b496, 0x386cd
FUNCTIONS = {
    'advance_menu_animation_': ADVANCE, 'rotatesprite_': ROTATE,
    'draw_menu_entries_': ENTRIES, 'draw_menu_selection_marker_': MARKER,
    'draw_save_slot_preview_': PREVIEW, 'nextpage_': FLIP,
}
OFFSETS = {
    '_game_in_progress': 0x772b8, '_presentation_width': 0x287e90,
    '_presentation_height': 0x287e8c, '_save_slot_menu_rows': 0x173fc0,
}
SAVE_ROWS = DATA + OFFSETS['_save_slot_menu_rows']


def bind(obj, entry=ENTRY, *, loaded=False, offsets=OFFSETS):
    targets = {name: value + (DATA if loaded else 0) for name, value in offsets.items()}
    return bind_leaf_details(obj, 'draw_menu_frame_', targets, address=entry, functions=FUNCTIONS)


def verify(executable, obj, pointers, offsets=OFFSETS):
    body, refs = bind(obj, offsets=offsets)
    verify_leaf_relocations(body, refs, pointers, ENTRY)
    raw = ENTRY + 0x25600
    if len(refs) != 8 or body != executable[raw:raw + SIZE]:
        raise ValueError('Menu frame bytes or reference count differ')


def exercise(entry, body, tail, animation, redraw, tile, rows):
    # Three saves, one local, eight stack arguments and a return address.
    machine = Machine(Contract(entry, STOP, STACK, cleanup=8, stack_scratch=52), body)
    machine.add_code(RETURN + entry - ENTRY, tail)
    for name, value in (('_game_in_progress', redraw), ('_presentation_width', 641),
                        ('_presentation_height', 479)):
        machine.write(DATA + OFFSETS[name], pack('<I', value))

    def observe(name, registers=(), words=0):
        def call(m):
            args = [m.register(key) for key in registers]
            if words:
                args.extend(unpack('<' + 'I' * words, m.read(m.register('esp') + 4, 4 * words)))
            m.record(name, *args)
            if name == 'advance':
                return {'eax': animation}
            return {reg: 0x60000000 + i for i, reg in enumerate(registers or ('eax',))}
        return call

    arguments = ('eax', 'edx', 'ebx', 'ecx')
    machine.stub(ADVANCE, observe('advance'))
    machine.stub(PREVIEW, observe('preview'))
    machine.stub(FLIP, observe('flip'))
    machine.stub(MARKER, observe('marker', arguments[:3]))
    for target, label, words in ((ROTATE, 'rotate', 8), (ENTRIES, 'entries', 1)):
        machine.add_code(target, b'\xc2' + pack('<H', 4 * words))
        machine.stubs[target] = observe(label, arguments, words)

    registers = {
        'eax': 0x5500fffe, 'edx': 0x66008005, 'ebx': 0x77000000 | (tile & 0xffff),
        'ecx': CONTEXT, 'esi': 0x11111111, 'edi': 0x22222222, 'ebp': 0x33333333,
    }
    return machine.run(registers, (rows,)).calls


def expected(animation, redraw, tile, rows):
    calls = [('advance',)]
    if animation or redraw:
        if tile in (0x820, 0x874, 0x875):
            background = 0x81f
        elif tile in (0x834, 0x835, 0x836, 0x837, 0x83e):
            background = 0x821
        else:
            background = None
        if background is not None:
            calls.append(('rotate', 0, 0, 65536, 0, background, 0, 0, 0x92, 0, 0, 640, 478))
        calls.append(('entries', 0x5500fffe, 0xffff8005, tile & 0xffffffff, CONTEXT, rows))
        calls.append(('marker', 0xfffffffe, 0xffff8005, rows))
        if rows == SAVE_ROWS:
            calls.append(('preview',))
        calls.append(('flip',))
    return tuple(calls)


def check(executable, obj):
    pointers = read_le_fixups(executable)['pointers']
    verify(executable, obj, pointers)
    loaded = image(executable)
    original = loaded[ENTRY:ENTRY + SIZE]
    tail = loaded[RETURN:RETURN + 6]
    relocated = 0x340000
    placements = [(ENTRY, original), (ENTRY, bind(obj, loaded=True)[0]),
                  (relocated, bind(obj, relocated, loaded=True)[0])]
    tiles = (-2, 0, 0x81f, 0x820, 0x821, 0x833, 0x834, 0x835, 0x836, 0x837, 0x838,
             0x83d, 0x83e, 0x83f, 0x873, 0x874, 0x875, 0x876)
    cases = [(0, 0, 0x820, SAVE_ROWS), (1, 1, -2, SAVE_ROWS)]
    cases.extend((animation, redraw, tile, rows) for tile in tiles
                 for animation, redraw, rows in ((2, 0, SAVE_ROWS), (0, 0x100, SAVE_ROWS + 4)))
    for case in cases:
        want = expected(*case)
        for entry, body in placements:
            actual = exercise(entry, body, tail, *case)
            assert actual == want, (hex(entry), case, actual, want)

    def reject(candidate, offsets=OFFSETS):
        try:
            verify(executable, candidate, pointers, offsets)
        except ValueError:
            return
        raise AssertionError('Menu frame mutation accepted')

    for offset in (0, SIZE - 8, SIZE - 5):
        reject(mutate_code(obj, ENTRY - UNIT + offset, original[offset] ^ 1))
    # WCC emits the jump within the segment, with no external operand.
    reject(mutate_code(obj, ENTRY - UNIT + SIZE - 4, original[-4] ^ 1))
    reject(obj, dict(OFFSETS, _save_slot_menu_rows=OFFSETS['_save_slot_menu_rows'] + 4))
    print(f'PASS: {SIZE} exact menu frame bytes, 8 LE targets, 6 calls and shared return, '
          f'{len(cases)} cases at {len(placements)} placements, 5 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
