"""Exercise the presentation key scan and the Build mouse driver together."""
import argparse
from dataclasses import replace
from pathlib import Path
from struct import pack

from unicorn import UC_HOOK_INTR

from check_start_hook import DS, image
from differential import BehaviorMismatch, Contract, Machine, Region
from verify_c_leaf import bind_leaf_details

PRESENT, MOUSE, FILL = 0x36246, 0x5440e, 0x62de0
STACK, STOP = 0x3e0000, 0x3ff000
KEYS, X, Y, BUTTONS = DS + 0x6793c, DS + 0x7deda, DS + 0x7dedc, DS + 0x7dee2
PREVIOUS, ACTIVE = DS + 0x173d34, DS + 0x14002
DATA = {'_presentation_keys': KEYS, '_presentation_mouse_x': X, '_presentation_mouse_y': Y,
        '_presentation_buttons': BUTTONS, '_presentation_previous_buttons': PREVIOUS, '_moustat': ACTIVE}


def bind(input_obj, mouse_obj, pres, mouse):
    functions = {'__STOSB': FILL, 'presentation_reset_': pres, 'getmousevalues_': mouse + 22}

    def pair(blob, start, first, second, split, total):
        first_part, _ = bind_leaf_details(blob, first, DATA, address=start, functions=functions)
        last_part, _ = bind_leaf_details(blob, second, DATA, address=start + split, functions=functions)
        if len(first_part) != split or len(last_part) != total - split:
            raise ValueError('Unexpected input function sizes')
        return first_part + last_part

    return (pair(input_obj, pres, 'presentation_reset_', 'presentation_input_', 22, 191),
            pair(mouse_obj, mouse, 'initialize_mouse_', 'getmousevalues_', 22, 90))


def exercise(pres, mouse, input_code, driver, enabled):
    regs = ('ecx', 'esi', 'edi', 'ebp')
    contract = Contract(mouse, STOP, STACK, cleanup=4, preserved=regs, results=('eax',),
                        instruction_limit=2500, stack_scratch=64)
    regions = [Region('active', ACTIVE, 1), Region('keys', KEYS, 256), Region('previous', PREVIOUS, 4),
               Region('x', X, 2), Region('y', Y, 2), Region('buttons', BUTTONS, 2)]
    machine = Machine(contract, driver, regions)
    machine.add_code(pres, input_code)
    interrupts = []
    buttons = 0

    def interrupt(_cpu, number, _data):
        command = machine.register('eax') & 0xffff
        interrupts.append((number, command))
        if command == 0:
            machine.set_register('eax', 0xffff if enabled else 0)
        elif command == 11:
            machine.set_register('ecx', 0xfffd)
            machine.set_register('edx', 7)
        elif command == 5:
            machine.set_register('eax', buttons)
            machine.set_register('ebx', 0)
        else:
            raise BehaviorMismatch('Unexpected mouse command')

    def fill(m):
        if (m.register('eax'), m.register('edx'), m.register('ecx')) != (KEYS, 0, 256):
            raise BehaviorMismatch('Unexpected keyboard reset')
        m.write(KEYS, bytes(256))
        return {'eax': KEYS + 256, 'ecx': 0}

    machine.cpu.hook_add(UC_HOOK_INTR, interrupt)
    machine.stub(FILL, fill)
    seed = {key: 0x550000 + i for i, key in enumerate((*regs, 'ebx', 'edx'))}
    initial = machine.run(seed)
    if (interrupts != [(0x33, 0)] or initial.registers['eax'] != 255 * enabled
            or initial.memory['active'] != bytes([255 * enabled])):
        raise BehaviorMismatch('Mouse reset state differs')
    machine.contract = replace(contract, entry=pres + 22, preserved=(*regs, 'ebx', 'edx'))
    # Check button edges across consecutive reads. Key 170 alone is ignored.
    for buttons, expected in ((1, 28), (1, 0), (3, 0), (0, 0), (2, 1), (0, 0), (4, 1), (0, 0), (7, 28)):
        machine.write(KEYS + 170, b'\x01')
        interrupts.clear()
        result = machine.run(seed, boundary_hooks=True)
        x, y, mask = (-3, 7, buttons) if enabled else (0, 0, 0)
        if (interrupts != ([(0x33, 11), (0x33, 5)] if enabled else [])
                or result.registers['eax'] != (expected if enabled else 0)
                or result.memory['previous'] != pack('<i', mask)
                or result.memory['keys'][170] != 1
                or b''.join(result.memory[name] for name in ('x', 'y', 'buttons')) != pack('<hhh', x, y, mask)):
            raise BehaviorMismatch('Mouse movement or button edge differs')
    interrupts.clear()
    machine.write(KEYS + 27, b'\x01')
    machine.write(KEYS + 42, b'\x01')
    key = machine.run(seed)
    if (interrupts or key.registers['eax'] != 27 or any(key.memory['keys'])
            or key.memory['previous'] != result.memory['previous']):
        raise BehaviorMismatch('First key, keyboard reset or mouse priority differs')


def check(exe, input_obj, mouse_obj):
    mapped = image(exe)
    original = bytes(mapped[PRESENT:PRESENT + 191]), bytes(mapped[MOUSE:MOUSE + 90])
    if bind(input_obj, mouse_obj, PRESENT, MOUSE) != original:
        raise ValueError('Input bytes or loaded bindings differ')
    for pres, mouse in ((PRESENT, MOUSE), (0x320000, 0x340000)):
        code = original if pres == PRESENT else bind(input_obj, mouse_obj, pres, mouse)
        for enabled in (False, True):
            exercise(pres, mouse, *code, enabled)
    print('PASS: 281 input bytes, four driver resets and 40 consecutive keyboard and mouse polls')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('input', type=Path)
    parser.add_argument('mouse', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.input.read_bytes(), args.mouse.read_bytes())
