"""Exercise the resolution prompt directly and through its compiled settings caller."""
import argparse
from pathlib import Path
from struct import pack, unpack

import bind_video_prompt as video
from check_apply_video import (COUNT, HEIGHT, MODE, NAMES, SCRAMBLED, SCRAMBLED_TABLES,
                               SELECTED, STOCK, WIDTH, signed)
from check_runtime_copy_interiors import mutate_code
from check_start_hook import DS, image
from differential import Contract, Machine, Region
from le_fixups import read_le_fixups
from match_objects import read_object
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

DEFAULT = video.DEFAULT + 0x10000
SETTINGS = FUNCTION_ADDRESSES['prompt_video_settings_']
BLANK = b'\xb1' + b' ' * 15 + b'\xb1'
BORDER = b'\xb1' * 18
DISPLAY = tuple(name.encode('ascii') for name in NAMES)
CALLS = ('set_background_color_', 'set_text_color_', 'get_text_color_', 'print_video_text_at_')


def settings(blob, base):
    # The two objects are contiguous. Rebind the settings call when moving both.
    return bind_leaf_details(blob, 'prompt_video_settings_', DATA_OFFSETS,
                             address=base + video.SIZE,
                             functions={**FUNCTION_ADDRESSES,
                                        'prompt_video_mode_': base + video.PREFIX})


def cases():
    for mode in range(6):
        for bright in (0, -3):
            yield mode, bright, 0, (320, 200), False
            yield mode, bright, 7, (918, 722), False
            yield mode, bright, -1, (801, -1), False
            dims = SCRAMBLED[mode] if mode < 2 else ((-82, 265),)
            for choice in dims:
                yield mode, bright, 0, choice, True


def predict(case, via_settings):
    mode, bright, selected, current, scrambled = case
    active = not bright
    name = mode if via_settings else (mode + 1) % 6
    choices = SCRAMBLED if scrambled else STOCK
    rows = choices[mode] if mode < 2 else (((-82, 265),) if scrambled else ((320, 200),))
    selected = min(selected, len(rows) - 1)
    if current in rows:
        selected = rows.index(current)
    events = []

    def colors(background, foreground):
        events.extend([('background', background), ('color', foreground)])

    def resolutions():
        colors(11 if bright else 3, 0)
        events.append(('print', 47, 5, b' %-15s ' % DISPLAY[name]))
        colors(1, 11 if bright else 3)
        for index in range(11):
            if index >= len(rows):
                events.append(('print', 47, 6 + index, BLANK))
                continue
            if index == selected:
                colors(7 if bright else 1, 15)
            line = b'\xb1  %4d x %4d  \xb1' % rows[index]
            events.append(('print', 47, 6 + index, line))
            events.append(('read', 15 if index == selected else (11 if bright else 3)))
            if index == selected:
                colors(1, 11 if bright else 3)
        events.append(('print', 47, 17, b'\xb1' * 17))

    if via_settings:
        colors(1, 11 if active else 3)
        events.append(('print', 16, 5, BORDER))
        for i, label in enumerate(DISPLAY):
            if i == mode:
                colors(7 if active else 1, 15)
            events.append(('print', 16, 6 + i * 2, b'\xb1  %-12s  \xb1' % label))
            events.append(('read', 15 if i == mode else (11 if active else 3)))
            if i == mode:
                resolutions()
                colors(1, 11 if active else 3)
            events.append(('print', 16, 7 + i * 2, b'\xb1' + b' ' * 16 + b'\xb1'))
        events.append(('print', 16, 17, BORDER))
    else:
        resolutions()
    return tuple(events), pack('<hh', selected, len(rows))


def exercise(memory, base, group, caller, case, via_settings):
    mode, bright, selected, (width, height), scrambled = case
    entry = base + (video.SIZE if via_settings else video.PREFIX)
    saved = ('ebx', 'ecx', 'esi', 'edi', 'ebp') + (('edx',) if via_settings else ())
    machine = Machine(Contract(entry, 0x3fff00, 0x3ff000, 4, preserved=saved,
                               stack_scratch=112, instruction_limit=5000),
                      group[video.PREFIX:], [Region('selection', SELECTED, 4)],
                      code_address=base + video.PREFIX)
    machine.write(base, group[:video.PREFIX])
    if via_settings:
        machine.add_code(base + video.SIZE, caller)
    machine.write(DS, memory[DS:DS + 0x13000])
    machine.write(DEFAULT, memory[DEFAULT:DEFAULT + 8])
    machine.write(MODE, pack('<iii', mode if via_settings else (mode + 1) % 6, width, height))
    machine.write(SELECTED, pack('<hh', selected, -88))
    if scrambled:
        machine.write(DEFAULT, pack('<Ihh', 0, -82, 265))
        for at, cells in SCRAMBLED_TABLES.items():
            machine.write(at, pack('<' + 'h' * len(cells), *cells))

    def string(at):
        data, end, _ = machine.read(at, 80).partition(b'\0')
        assert end
        return data

    color = -1

    def invoke(m, name):
        nonlocal color
        value = m.register('eax')
        result = 0xdf230016
        if name == 'set_background_color_':
            m.record('background', signed(value, 32))
        elif name == 'set_text_color_':
            color = signed(value, 16)
            m.record('color', color)
        elif name == 'get_text_color_':
            m.record('read', color)
            result = 0x3b520000 | color
        elif name == 'print_video_text_at_':
            x, y, fmt, a, b = unpack('<iiIII', m.read(m.register('esp') + 4, 20))
            line = string(fmt)
            if b'%4d' in line:
                line = line % (signed(a, 32), signed(b, 32))
            elif b'%' in line:
                line = line % string(a)
            m.record('print', x, y, line)
        return {'eax': result}

    for name in CALLS:
        machine.stub(FUNCTION_ADDRESSES[name], lambda m, n=name: invoke(m, n))
    registers = dict(ebx=0x73d5b837, ecx=0x23617712, edi=0xf00df055,
                     esi=0xcafebabe, ebp=0x3b420069, edx=0xffe10000 | (bright & 0xffff),
                     eax=0x803d0000 | (int(not bright) if via_settings else mode))
    result = machine.run(registers)
    return result.calls, result.memory['selection']


def check(reference, blob, settings_blob):
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    memory = image(reference)
    pointers = read_le_fixups(reference)['pointers']
    code, data, refs, _ = video.bind(blob)
    verify_leaf_relocations(code, data | refs, pointers, video.BASE, code_bindings=refs)
    assert SETTINGS == video.BASE + video.SIZE and WIDTH == MODE + 4 and HEIGHT == MODE + 8
    assert COUNT == SELECTED + 2
    raw, sites = settings(settings_blob, video.BASE)
    verify_leaf_relocations(raw, sites, pointers, SETTINGS)
    variants = [(video.BASE, memory[video.BASE:SETTINGS], memory[SETTINGS:SETTINGS + len(raw)])]
    for base in (video.BASE, 0x340000):
        group, _, code_refs, _ = video.bind(blob, loaded=True, base=base)
        assert sorted(v for v in code_refs.values() if DEFAULT <= v < DEFAULT + 8) == [
            DEFAULT, DEFAULT + 4, DEFAULT + 6]
        assert all(base + video.PREFIX <= code_refs[i] < base + video.SIZE
                   for i in range(0, video.PREFIX, 4))
        body, sites = settings(settings_blob, base)
        caller = bytearray(body)
        for site, target in sites.items():
            caller[site:site + 4] = pack('<I', target + DS)
        variants.append((base, group, bytes(caller)))
    assert variants[0] == variants[1]
    tested = 0
    for case in cases():
        for nested in (False, True):
            expected = predict(case, nested)
            for base, group, caller in variants:
                actual = exercise(memory, base, group, caller, case, nested)
                if actual != expected:
                    raise AssertionError((case, nested, base, actual, expected))
            tested += 1

    # Changing an external CODE field must fail even with a valid OMF checksum.
    literal = next(site for site, target in refs.items() if target == video.DEFAULT)
    original = read_object(blob)[0][1]['data']
    try:
        video.bind(mutate_code(blob, literal, original[literal] + 1))
    except ValueError as error:
        assert 'CODE literal addend' in str(error)
    else:
        raise AssertionError('Accepted a non-field offset in the default record')
    print(f'PASS: {tested} direct and nested prompt cases at three placements, '
          'six switch slots, three external CODE fields and one rejected field mutation')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), (args.build / 'vidprmpt.obj').read_bytes(),
          (args.build / 'prvset.obj').read_bytes())
