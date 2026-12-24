"""Check both selection markers, the alternate icon and all renderer arguments."""
import argparse
from pathlib import Path
from struct import pack, unpack

from check_start_hook import image
from bind_menus import BASE as UNIT
from check_runtime_copy_interiors import mutate_code
from differential import Contract, Machine
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, DATA = 0x39143, 242, 0x80000
STACK, STOP, ROTATE = 0x3f0000, 0x3ff000, 0x57181
ROWS, ITEM, SECOND = 0x311000, 0x312000, 0x313000
OFFSETS = {
    '_tilesizy': 0x1f4020, '_presentation_width': 0x287e90, '_presentation_height': 0x287e8c,
    '_menu_tile_frame': 0x12de0, '_menu_marker_scale': 0x12de8,
}
MARKER_TILE = 0x824


def bind(obj, entry=ENTRY, *, loaded=False, offsets=OFFSETS):
    targets = {name: value + (DATA if loaded else 0) for name, value in offsets.items()}
    return bind_leaf_details(obj, 'draw_menu_selection_marker_', targets, address=entry,
                             functions={'rotatesprite_': ROTATE})


def verify(executable, obj, pointers, offsets=OFFSETS):
    body, refs = bind(obj, offsets=offsets)
    verify_leaf_relocations(body, refs, pointers, ENTRY)
    raw = ENTRY + 0x25600
    if len(refs) != 9 or body != executable[raw:raw + SIZE]:
        raise ValueError('Selection marker bytes or reference count differ')


def exercise(entry, body, selected, kind, scale, tile, y, height):
    contract = Contract(entry, STOP, STACK, cleanup=4, stack_scratch=48,
                        preserved=('ecx', 'ebp', 'esi', 'edi'))
    machine = Machine(contract, body)
    row = ROWS + 4 * selected
    machine.write(row, pack('<I', ITEM))
    machine.write(ITEM + 1, pack('<h', kind))
    machine.write(ITEM + 7, pack('<ii', tile, 0x13456))
    machine.write(ITEM + 17, pack('<hh', y, scale))
    machine.write(SECOND + 19, pack('<h', 3))

    def write(key, fmt, value, offset=0):
        machine.write(DATA + OFFSETS[key] + offset, pack(fmt, value))

    write('_tilesizy', '<h', height, 2 * MARKER_TILE)
    write('_presentation_width', '<I', 640)
    write('_presentation_height', '<I', 480)
    write('_menu_tile_frame', '<h', 2)
    write('_menu_marker_scale', '<I', 0x10345, scale * 4)
    write('_menu_marker_scale', '<I', 0x22345, 3 * 4)

    def rotate(m):
        regs = [m.register(key) for key in ('eax', 'edx', 'ebx', 'ecx')]
        m.record('rotate', *regs, *unpack('<8I', m.read(m.register('esp') + 4, 32)))
        # The second marker must reload the row, frame, scale and viewport.
        m.write(row, pack('<I', SECOND))
        write('_presentation_width', '<I', 800)
        write('_presentation_height', '<I', 600)
        write('_menu_tile_frame', '<h', -1)
        return {'eax': 0xaa, 'edx': 0xbb, 'ebx': 0xcc, 'ecx': 0xdd}

    machine.add_code(ROTATE, b'\xc2\x20\x00')
    machine.stubs[ROTATE] = rotate
    registers = {
        'eax': 0x55000000 | (selected & 0xffff), 'edx': 0x66008005, 'ebx': ROWS,
        'ecx': 0x44444444, 'esi': 0x11111111, 'edi': 0x22222222, 'ebp': 0x33333333,
    }
    return machine.run(registers).calls


def expected(kind, scale, tile, y, height):
    if scale == 0 or (kind == 6 and tile == 0):
        return ()
    if kind == 6:
        signed = ((tile + 0x8000) & 0xffff) - 0x8000
        return (('rotate', 90 << 16, 100 << 16, 0x13456, 512, signed & 0xffffffff,
                 0, 0, 0x44, 0, 0, 639, 479),)
    center = ((y + height // 2 - height // 4) << 16) & 0xffffffff
    return (
        ('rotate', 32 << 16, center, 0x10345, 0, MARKER_TILE + 2, 0, 0, 2, 0, 0, 639, 479),
        ('rotate', 288 << 16, center, 0x22345, 0, MARKER_TILE - 1, 0, 0, 2, 0, 0, 799, 599),
    )


def check(executable, obj):
    pointers = read_le_fixups(executable)['pointers']
    verify(executable, obj, pointers)
    original = image(executable)[ENTRY:ENTRY + SIZE]
    relocated = 0x340000
    placements = [(ENTRY, original), (ENTRY, bind(obj, loaded=True)[0]),
                  (relocated, bind(obj, relocated, loaded=True)[0])]
    cases = [(2, 6, 0, 1, 20, 12), (1, 0, 0, 0, 20, 12), (-1, 6, 1, 0, 20, 12)]
    cases.extend((3, 6, 1, tile, 20, 12) for tile in (0x321, 0x10000, 0x18000, -1))
    cases.extend((selected, kind, scale, 0, y, height)
                 for selected, kind, scale in ((0, 0, 1), (-2, -1, 2), (3, 0x106, -1))
                 for y, height in ((24, 16), (-3, 15), (0, -7), (32767, 1), (-32768, 0)))
    for case in cases:
        want = expected(*case[1:])
        for entry, body in placements:
            actual = exercise(entry, body, *case)
            assert actual == want, (hex(entry), case, actual, want)

    def reject(candidate, offsets=OFFSETS):
        try:
            verify(executable, candidate, pointers, offsets)
        except ValueError:
            return
        raise AssertionError('Selection marker mutation accepted')

    for offset in (0, 0x75, SIZE - 1):
        reject(mutate_code(obj, ENTRY - UNIT + offset, original[offset] ^ 1))
    reject(obj, dict(OFFSETS, _menu_tile_frame=OFFSETS['_menu_tile_frame'] + 2))
    print(f'PASS: {SIZE} exact marker bytes, 9 LE targets, two draw calls, '
          f'{len(cases)} cases at {len(placements)} placements, 4 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
