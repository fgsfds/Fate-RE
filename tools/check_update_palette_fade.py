"""Verify fade completion, tint priority, clock updates, and VGA palette calls."""
import argparse
from pathlib import Path
from struct import pack, unpack

from check_runtime_copy_interiors import mutate_code
from differential import Contract, Machine, Region
from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

SYMBOL = 'update_palette_fade_'
UNIT = 0x36305
ENTRY, SIZE, BASE = 0x366f2, 574, 0x80000
STACK, STOP = 0x3e0000, 0x3ff000
SCALE, WAIT, WRITE, RESTORE = 0x365b6, 0x40b82, 0x40b99, 0x36587
SAVED = ('ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp')
OFFSET = {
    '_fade_level': 0x12d14, '_qsetmode': 0x140ba, '_totalclock': 0x287e88,
    '_fade_in_active': 0x173d14, '_fade_out_active': 0x173d18,
    '_palette_red_ticks': 0x173d1c, '_palette_green_ticks': 0x173d28, '_palette_blue_ticks': 0x173d20,
    '_fade_speed': 0x173d24, '_fade_last_tick': 0x173d2c,
    '_palette_red_fade': 0x171614, '_palette_green_fade': 0x172214, '_palette_blue_fade': 0x173114,
    '_brightness_palette': 0x27c0a0, '_saved_palette': 0x172e14,
}
DATA = {name: BASE + offset for name, offset in OFFSET.items()}
CALLBACKS = {
    'scale_fade_palette_': SCALE, 'wait_vertical_retrace_': WAIT,
    'write_vga_palette_': WRITE,
}
STATE_FIELDS = ('_fade_in_active', '_fade_out_active', '_fade_level',
                '_palette_red_ticks', '_palette_green_ticks', '_palette_blue_ticks')


def exercise(entry, body, restore, previous, mode, ticks=(100, 90)):
    contract = Contract(entry, STOP, STACK, cleanup=4, preserved=SAVED,
                        stack_scratch=32, instruction_limit=400)
    fields = (*STATE_FIELDS, '_fade_last_tick')
    machine = Machine(contract, body, [Region(key, DATA[key], 4) for key in fields])
    machine.add_code(RESTORE + entry - ENTRY, restore)
    for key, value in zip(STATE_FIELDS, previous, strict=True):
        machine.write(DATA[key], pack('<i', value))
    for key, value in (('_qsetmode', mode), ('_totalclock', ticks[0]),
                       ('_fade_last_tick', ticks[1]), ('_fade_speed', 3)):
        machine.write(DATA[key], pack('<I', value))

    def callback(name, argument):
        def call(m):
            m.record(name, m.register(argument))
            changed = {'eax': 0xbeef}
            if name == 'wait':
                changed.update(ecx=0, edx=0x3da)
            if name == 'write':
                changed.update(ecx=0, edx=0x3c9, esi=m.register('esi') + 768)
            return changed
        return call

    machine.stub(SCALE + entry - ENTRY, callback('scale', 'eax'))
    machine.stub(WAIT, callback('wait', 'ecx'))
    machine.stub(WRITE, callback('write', 'esi'))
    result = machine.run({name: 0x77770000 | i for i, name in enumerate(SAVED, 1)})
    assert unpack('<I', result.memory['_fade_last_tick'])[0] == ticks[0]
    state = tuple(unpack('<i', result.memory[key])[0] for key in STATE_FIELDS)
    return state, list(result.calls)


def verify(executable, obj, pointers, offsets=OFFSET, functions=CALLBACKS):
    code, refs = bind_leaf_details(obj, SYMBOL, offsets, address=ENTRY, functions=functions)
    raw = ENTRY + 0x25600
    if len(refs) != 41 or code != executable[raw:raw + SIZE]:
        raise ValueError('Palette update bytes or reference count differ')
    verify_leaf_relocations(code, refs, pointers, ENTRY)
    table, _ = bind_leaf_details(obj, 'build_palette_fade_tables_', offsets, address=UNIT)
    raw_return = RESTORE + 0x25600
    if len(table) != RESTORE + 7 - UNIT or table[-7:] != executable[raw_return:raw_return + 7]:
        raise ValueError('Shared palette return differs')
    return table[-7:]


def check(executable, obj):
    pointers = read_le_fixups(executable)['pointers']
    compiled_return = verify(executable, obj, pointers)
    mapped = image(executable)
    restore = bytes(mapped[RESTORE:RESTORE + 7])
    original = bytes(mapped[ENTRY:ENTRY + SIZE])
    placements = [(ENTRY, original, restore)]
    for address in (ENTRY, 0x340000):
        functions = dict(CALLBACKS, scale_fade_palette_=SCALE + address - ENTRY)
        body, _ = bind_leaf_details(obj, SYMBOL, DATA, address=address, functions=functions)
        placements.append((address, body, compiled_return))

    def display(tint, row=0):
        palette = DATA['_brightness_palette' if tint is None else f'_palette_{tint}_fade']
        return [('wait', 1), ('write', palette + 768 * row)]

    normal = display(None)
    cases = (
        ((0, 0, 40, 0, 0, 0), 200, (0, 0, 40, 0, 0, 0), []),
        ((0, 1, 20, 0, 0, 0), 200, (0, 1, 0, 0, 0, 0), [('scale', 20)] + normal),
        ((0, 1, 0, 0, 0, 0), 200, (0, 0, 0, 0, 0, 0), [('scale', 0)] + normal),
        ((1, 0, 240, 0, 0, 0), 200, (1, 0, 255, 0, 0, 0), [('scale', 240)] + normal),
        ((1, 0, 255, 0, 0, 0), 200, (0, 0, 255, 0, 0, 0), [('scale', 255)] + normal),
        ((0, 0, 80, 80, 60, 40), 200, (0, 0, 80, 70, 50, 30), display('red', 3)),
        ((0, 0, 80, 5, 24, 90), 200, (0, 0, 80, 0, 14, 80), display('green', 1)),
        ((0, 0, 80, 0, 0, 39), 200, (0, 0, 80, 0, 0, 29), display('blue', 2)),
        ((0, 0, 80, 5, 0, 0), 200, (0, 0, 80, 0, 0, 0), normal),
        ((0, 0, 80, 20, 20, 20), 350, (0, 0, 80, 10, 10, 10), []),
        ((1, 1, 100, 0, 0, 0), 200, (1, 1, 70, 0, 0, 0), [('scale', 100)] + normal),
        ((1, 0, 100, 0, 0, 0), 200, (1, 0, 130, 0, 0, 0), [('scale', 100)] + normal),
        ((1, 0, 100, 0, 20, 31), 350, (1, 0, 130, 0, 10, 21), [('scale', 100)]),
        ((0, 0, 80, -1, 0, -2), 200, (0, 0, 80, -1, 0, -2), []),
        ((0, 0, 80, 19, 20, 21), 200, (0, 0, 80, 9, 10, 11), display('green', 1)),
        ((0, 0, 80, 10, 50, 10), 200, (0, 0, 80, 0, 40, 0), display('green', 3)),
    )
    for address, body, restore in placements:
        for prior, mode, state, calls in cases:
            for ticks in ((100, 90), (4, 0xfffffffa)):
                result = exercise(address, body, restore, prior, mode, ticks)
                assert result == (state, calls), (hex(address), prior, mode, result, state, calls)

    def reject(candidate, **kwargs):
        try:
            verify(executable, candidate, pointers, **kwargs)
        except ValueError:
            return
        raise AssertionError('Palette update mutation accepted')

    for site in (0, 0x367ab - ENTRY, SIZE - 5):
        reject(mutate_code(obj, ENTRY - UNIT + site, original[site] ^ 1))
    reject(obj, offsets=dict(OFFSET, _palette_green_fade=OFFSET['_palette_red_fade']))
    reject(mutate_code(obj, RESTORE - UNIT, compiled_return[0] ^ 1))
    print(f'PASS: {SIZE} exact bytes, 41 LE references, {len(cases)} scenarios with two clock pairs '
          f'at {len(placements)} placements, 5 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
