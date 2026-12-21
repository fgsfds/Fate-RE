"""Check signed mouse scaling against the real x87 conversion helper."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_FPCW, UC_X86_REG_FPSW

from check_start_hook import DS, image
from differential import BehaviorMismatch, Contract, Machine, Region
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations


ENTRY, SIZE, TRUNCATE = 0x3a96d, 61, 0x60304
STACK, STOP, X, Y = 0x3e0000, 0x3ff000, 0x190041, 0x190065
OFFSETS = {'_mouse_x_scale': 0x13a81, '_mouse_y_scale': 0x13a85}
DATA = {key: DS + offset for key, offset in OFFSETS.items()}
# Exactly representable multipliers, products within the signed word range.
CASES = ((0, 0, 1.0, 1.0), (-32768, 32767, 1.0, 1.0), (7, -5, 0.5, 0.75),
         (-9, 21, 1.75, -1.5), (15, -19, -0.25, 0.0), (31, 0, -0.5, 1.5))


def exercise(body, address, helper, case, control, *, alias=False):
    x, y, sx, sy = case
    saved = ('ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp')
    contract = Contract(address, STOP, STACK, 4, preserved=saved, stack_scratch=32, instruction_limit=90)
    machine = Machine(contract, body, [Region('x', X, 2), Region('y', Y, 2)])
    machine.add_code(TRUNCATE, helper)
    machine.write(DATA['_mouse_x_scale'], pack('<f', sx))
    machine.write(DATA['_mouse_y_scale'], pack('<f', sy))
    machine.write(X, pack('<h', x))
    machine.write(Y, pack('<h', y))
    machine.cpu.reg_write(UC_X86_REG_FPCW, control)
    initial_top = machine.cpu.reg_read(UC_X86_REG_FPSW) & 0x3800
    calls = []

    def conversion(cpu, _address, _size, _data):
        calls.append((cpu.reg_read(UC_X86_REG_FPCW), cpu.reg_read(UC_X86_REG_FPSW) & 0x3800))

    machine.cpu.hook_add(UC_HOOK_CODE, conversion, begin=TRUNCATE, end=TRUNCATE)
    registers = {name: 0x12340000 + i for i, name in enumerate(saved)}
    registers.update(eax=X, edx=X if alias else Y)
    result = machine.run(registers)
    first = int(x * sx)
    expected = (int(first * sy), y) if alias else (first, int(y * sy))
    if result.memory != {'x': pack('<h', expected[0]), 'y': pack('<h', expected[1])}:
        raise BehaviorMismatch('Unexpected signed scaling or truncation')
    if (calls != [(control, (initial_top - 0x800) & 0x3800)] * 2 or
            machine.cpu.reg_read(UC_X86_REG_FPCW) != control or
            machine.cpu.reg_read(UC_X86_REG_FPSW) & 0x3800 != initial_top):
        raise BehaviorMismatch('Unexpected conversion sequence or x87 state')


def check(exe, obj):
    mapped = image(exe)
    helper = bytes(mapped[TRUNCATE:TRUNCATE + 29])
    raw, refs = bind_leaf_details(obj, 'scale_mouse_', OFFSETS, address=ENTRY, functions={'__CHP': TRUNCATE})
    start = 0x25600 + ENTRY
    if raw != exe[start:start + SIZE] or len(refs) != 2:
        raise ValueError('Unexpected mouse scaling code or fixups')
    verify_leaf_relocations(raw, refs, read_le_fixups(exe)['pointers'], ENTRY)
    placements = [(ENTRY, bytes(mapped[ENTRY:ENTRY + SIZE]))]
    for address in (ENTRY, 0x350000):
        code, _ = bind_leaf_details(obj, 'scale_mouse_', DATA, address=address, functions={'__CHP': TRUNCATE})
        if address == ENTRY and code != placements[0][1]:
            raise ValueError('Incorrect loaded mouse code')
        placements.append((address, code))
    for address, code in placements:
        for control in (0x037f, 0x077f, 0x0b7f, 0x0f7f):
            for case in CASES:
                exercise(code, address, helper, case, control)
            exercise(code, address, helper, CASES[-1], control, alias=True)

    # Swap scale operands, suppress a stack drop or bypass a truncation call.
    for offset, replacement in ((10, 0x85), (36, 0x81), (14, 0x90), (16, 0x90), (42, 0x90)):
        damaged = bytearray(placements[0][1])
        width = 1 if offset in (10, 36) else 2 if offset == 14 else 5
        damaged[offset:offset + width] = bytes([replacement]) * width
        try:
            exercise(bytes(damaged), ENTRY, helper, CASES[2], 0x037f)
        except BehaviorMismatch:
            continue
        raise AssertionError(f'Accepted scaling mutation at {offset:#x}')
    print('PASS: 84 mouse scaling cases, four rounding modes, two LE fields, five negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
