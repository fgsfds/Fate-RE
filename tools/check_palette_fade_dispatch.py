"""Verify the shared palette loop through both entry points and after callback changes."""
import argparse
from pathlib import Path
from struct import pack, unpack

from check_runtime_copy_interiors import mutate_code
from check_start_hook import DS, image
from differential import Contract, Machine, Region
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

UNIT, BASE, END = 0x36305, 0x3658e, 0x366dd
STACK, STOP = 0x3ff000, 0x3fff00
# Watcom puts 64 bytes of loop code after the dimmed test's single-byte return.
PUBLICS = {
    'capture_fade_palette_': (BASE, 4), 'scale_fade_palette_': (0x365b6, 2),
    'palette_is_dimmed_': (0x365db, 5), 'start_fade_out_': (0x3662e, 5),
    'palette_fade_out_entry_': (0x36662, 0), 'start_fade_in_': (0x36669, 5),
    'palette_fade_in_entry_': (0x366a0, 0), 'run_palette_fade_': (0x366a5, 2),
    'reset_palette_fade_': (0x366c6, 3),
}
FUNCTIONS = {
    'memmove_': 0x62d49, 'build_palette_fade_tables_': 0x36305,
    'presentation_reset_': 0x36246, 'presentation_input_': 0x3625c,
    'update_palette_fade_': 0x366f2,
}
OFFSETS = {
    '_brightness_palette': 0x27c0a0, '_saved_palette': 0x172e14,
    '_totalclock': 0x287e88, '_fade_last_tick': 0x173d2c, '_fade_level': 0x12d14,
    '_fade_in_active': 0x173d14, '_fade_out_active': 0x173d18, '_fade_speed': 0x173d24,
    '_dispatch_play': 0x772b8,
}
FIELDS = ('_fade_in_active', '_fade_out_active', '_fade_speed')
PRESERVED = ('ebx', 'ecx', 'edx', 'ebp', 'esi', 'edi')


def bind(obj, base, *, loaded=False, offsets=OFFSETS):
    targets = {name: value + (DS if loaded else 0) for name, value in offsets.items()}
    functions = {**FUNCTIONS, **{k: base + addr - BASE for k, (addr, _) in PUBLICS.items()}}
    for key in ('build_palette_fade_tables_', 'update_palette_fade_'):
        functions[key] += base - BASE
    code = bytearray()
    refs = {}
    for name, (addr, count) in PUBLICS.items():
        body, fields = bind_leaf_details(obj, name, targets, address=functions[name],
                                         functions=functions)
        if BASE + len(code) != addr or len(fields) != count:
            raise ValueError(f'{name}: public placement or reference count differs')
        refs.update((len(code) + site, value) for site, value in fields.items())
        code.extend(body)
    if len(code) != END - BASE:
        raise ValueError('Palette group size differs')
    return bytes(code), refs


def verify(executable, obj, pointers, offsets=OFFSETS):
    code, refs = bind(obj, BASE, offsets=offsets)
    verify_leaf_relocations(code, refs, pointers, BASE)
    if code != executable[BASE + 0x25600:END + 0x25600]:
        raise ValueError('Palette group bytes differ')


def exercise(base, code, entry, level, state, inputs, playing=True):
    target = base + PUBLICS[entry][0] - BASE
    contract = Contract(target, STOP, STACK, cleanup=4, preserved=PRESERVED,
                        results=('eax',), stack_scratch=48, instruction_limit=400)
    regions = [Region(key, DS + OFFSETS[key], 4) for key in FIELDS]
    machine = Machine(contract, code, regions, code_address=base)
    answers = iter(inputs)

    def put(key, value):
        machine.write(DS + OFFSETS[key], pack('<i', value))

    def set_state(values):
        for field, value in zip(FIELDS, values, strict=True):
            put(field, value)

    def read_state():
        return tuple(unpack('<i', machine.read(DS + OFFSETS[key], 4))[0] for key in FIELDS)

    def update(m):
        m.record('step', *read_state())
        return {'eax': 0xfade}

    def poll(m):
        pressed, replacement = next(answers)
        m.record('input')
        if replacement is not None:
            set_state(replacement)
        return {'eax': pressed}

    put('_fade_level', level)
    put('_dispatch_play', playing)
    set_state(state)
    machine.stub(FUNCTIONS['presentation_reset_'], lambda m: m.record('reset'))
    machine.stub(FUNCTIONS['presentation_input_'], poll)
    machine.stub(FUNCTIONS['update_palette_fade_'] + base - BASE, update)
    result = machine.run({'eax': 17, **{name: 0xa000 + i for i, name in enumerate(PRESERVED)}})
    assert next(answers, None) is None
    if entry == 'palette_is_dimmed_':
        assert result.registers['eax'] == (level != 255)
    return result.calls, read_state()


def scenarios():
    idle = (0, 0, 9)
    fade_in, fade_out = (1, 0, 9), (0, 1, 9)
    reset, poll = ('reset',), ('input',)
    run = 'run_palette_fade_'
    yield (run, 42, idle, []), ((reset,), idle)
    yield ('reset_palette_fade_', 42, (1, 1, 7), []), ((), (0, 0, 0))
    for level in (-1, 0, 254, 255, 256):
        yield ('palette_is_dimmed_', level, idle, []), ((), idle)
    for direction, active, other, limit in (('in', fade_in, fade_out, 255),
                                             ('out', fade_out, fade_in, 0)):
        entry = f'palette_fade_{direction}_entry_'
        starter = f'start_fade_{direction}_'
        start = (*active[:2], 17)
        fast = (*active[:2], 255)
        reverse = (*other[:2], 255)
        initial = ('step', *start)
        step = ('step', *active)
        yield (starter, 42, other, [], False), ((), start)
        yield (entry, limit, idle, []), ((('step', *idle), reset), idle)
        yield (entry, 42, idle, [(1, None)]), ((initial, reset, initial, poll, ('step', *fast)), fast)
        yield (run, 42, active, [(0, idle)]), ((reset, step, poll), idle)
        yield (run, 42, active, [(1, idle)]), ((reset, step, poll), idle)
        yield (run, 42, active, [(-1, other)]), ((reset, step, poll, ('step', *reverse)), reverse)
        yield (run, 42, active, [(0, other), (1, None)]), (
            (reset, step, poll, ('step', *other), poll, ('step', *reverse)), reverse)
        yield (run, 42, active, [(0, idle)], False), ((reset, poll), idle)
    # Fade out has priority before and after input, even with conflicting flags.
    both = (1, 1, 9)
    yield (run, 42, both, [(1, both)]), (
        (reset, ('step', *fade_out), poll, ('step', 0, 1, 255)), (0, 1, 255))


def check(executable, obj):
    pointers = read_le_fixups(executable)['pointers']
    verify(executable, obj, pointers)
    original = bytes(image(executable)[BASE:END])
    placements = [(BASE, original)]
    for base in (BASE, 0x340000):
        placements.append((base, bind(obj, base, loaded=True)[0]))
    cases = list(scenarios())
    for case, expected in cases:
        for base, code in placements:
            actual = exercise(base, code, *case)
            assert actual == expected, (hex(base), case, actual, expected)

    def reject(candidate, offsets=OFFSETS):
        try:
            verify(executable, candidate, pointers, offsets)
        except ValueError:
            return
        raise AssertionError('Palette transition mutation accepted')

    # Shared return, both tail jumps, the out wrapper and the loop back edge.
    for address in (0x365ed, 0x3661c, 0x3662c, 0x36667, 0x366c1):
        site = address - BASE
        reject(mutate_code(obj, address - UNIT, original[site] ^ 1))
    reject(obj, dict(OFFSETS, _fade_in_active=OFFSETS['_fade_out_active']))
    print(f'PASS: {END - BASE} exact palette bytes, 26 LE references, '
          f'{len(cases)} cases at {len(placements)} placements, 6 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
