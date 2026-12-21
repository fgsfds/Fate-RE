"""Follow each color adjustment through the fade tables and real DAC loop."""
import argparse
from dataclasses import replace
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_INSN
from unicorn.x86_const import UC_X86_INS_IN, UC_X86_INS_OUT

from check_palette_fade_dispatch import FUNCTIONS
from check_palette_fade_tables import ARENA, PALETTE_BYTES, expected_tables
from check_start_hook import DS, image
from check_update_palette_fade import DATA, SAVED, STACK, STOP, UNIT
from check_vga_palette import WAIT, WRITE
from differential import BehaviorMismatch, Contract, Machine, Region
from verify_c_leaf import LEAVES, bind_leaf_details
from verify_c_suite import PALETTE_FADE

COLORS = ('red', 'green', 'blue')
TIMERS = tuple(f'_palette_{color}_ticks' for color in COLORS)
OFFSETS = {name: LEAVES[name][0] - 0x25600 - UNIT for name in PALETTE_FADE}
SIZE = 1605


def bind(obj, ports, base, io):
    functions = dict(FUNCTIONS, wait_vertical_retrace_=io, write_vga_palette_=io + WRITE - WAIT)
    functions.update({key: base + offset for key, offset in OFFSETS.items()})
    data = dict(DATA, _dispatch_play=DS + 0x772b8)
    code = bytearray()
    for symbol, offset in OFFSETS.items():
        if len(code) != offset:
            raise ValueError(f'Unexpected palette placement for {symbol}')
        body, _ = bind_leaf_details(obj, symbol, data, address=base + offset, functions=functions)
        code.extend(body)
    vga = b''.join(bind_leaf_details(ports, name, {}, address=functions[name])[0]
                   for name in ('wait_vertical_retrace_', 'write_vga_palette_'))
    if len(code) != SIZE or len(vga) != 50:
        raise ValueError('Palette or VGA group length differs')
    return bytes(code), vga


def exercise(base, code, io, vga, entries=OFFSETS):
    def block(name, size):
        return Region(name, DATA[name], size)

    regions = [block(key, 4) for key in (*TIMERS, '_fade_last_tick')]
    regions.extend(block(f'_palette_{color}_fade', 4 * PALETTE_BYTES) for color in COLORS)
    regions.append(block('_saved_palette', PALETTE_BYTES))
    contract = Contract(base, STOP, STACK, cleanup=4, preserved=SAVED,
                        stack_scratch=128, instruction_limit=400000, wall_timeout_us=5000000)
    machine = Machine(contract, code, regions)
    machine.add_code(io, vga)
    samples, outputs = [], []

    def read_port(_cpu, port, width, _data):
        samples.append((port, width))
        return 8 if len(samples) % 2 == 0 else 0

    def write_port(_cpu, port, width, value, _data):
        outputs.append((port, width, value))

    def copy(m):
        dest, source, length = (m.register(reg) for reg in ('eax', 'edx', 'ebx'))
        if (dest, source, length) != (DATA['_saved_palette'], DATA['_brightness_palette'], PALETTE_BYTES):
            raise BehaviorMismatch('Unexpected palette copy')
        m.write(dest, m.read(source, length))
        return {'eax': dest}

    machine.cpu.hook_add(UC_HOOK_INSN, read_port, None, 1, 0, UC_X86_INS_IN)
    machine.cpu.hook_add(UC_HOOK_INSN, write_port, None, 1, 0, UC_X86_INS_OUT)
    machine.stub(FUNCTIONS['memmove_'], copy)

    def call(symbol, argument=0):
        machine.contract = replace(contract, entry=base + entries[symbol])
        machine.run(dict(eax=argument, **{reg: 0x12770000 + i for i, reg in enumerate(SAVED)}),
                    boundary_hooks=True)

    source = bytes((i * 17 + i // 3) & 63 for i in range(PALETTE_BYTES))
    tables = expected_tables(source)
    machine.write(DATA['_brightness_palette'], source)
    machine.write(DATA['_qsetmode'], pack('<I', 200))
    machine.write(DATA['_totalclock'], pack('<I', 100))
    call('capture_fade_palette_')
    for index, color in enumerate(COLORS):
        samples.clear()
        outputs.clear()
        row = 3 - index
        call('reset_palette_color_scales_')
        call(f'adjust_palette_{color}_', (row + 1) * 10 - 1)
        machine.write(DATA['_totalclock'], pack('<I', 110 + index * 10))
        call('update_palette_fade_')
        timers = [unpack('<i', machine.read(DATA[name], 4))[0] for name in TIMERS]
        if timers != [row * 10 if i == index else 0 for i in range(3)]:
            raise BehaviorMismatch(f'{color} adjustment selected the wrong timer')
        start = DATA[f'_palette_{color}_fade'] - DS - ARENA + row * PALETTE_BYTES
        expected = tables[start:start + PALETTE_BYTES]
        if samples != [(0x3da, 1)] * 2 or outputs != [(0x3c8, 1, 0)] + [(0x3c9, 1, b) for b in expected]:
            raise BehaviorMismatch(f'{color} adjustment selected the wrong DAC row')


def check(exe, obj, ports):
    memory = image(exe)
    original = bytes(memory[UNIT:UNIT + SIZE]), bytes(memory[WAIT:WAIT + 50])
    if bind(obj, ports, UNIT, WAIT) != original:
        raise ValueError('Loaded palette groups differ from the original')
    exercise(UNIT, original[0], WAIT, original[1])
    base, io = 0x340000, 0x320000
    code, vga = bind(obj, ports, base, io)
    exercise(base, code, io, vga)
    # The provisional names for the green and blue entries used to be reversed.
    swapped = dict(OFFSETS, adjust_palette_green_=OFFSETS['adjust_palette_blue_'],
                   adjust_palette_blue_=OFFSETS['adjust_palette_green_'])
    try:
        exercise(base, code, io, vga, swapped)
    except BehaviorMismatch as error:
        if 'green adjustment selected the wrong timer' not in str(error):
            raise
    else:
        raise AssertionError('Swapped palette adjustments were accepted')
    print('PASS: three tint timers through capture, update and DAC at two placements, swapped colors rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('palette', type=Path)
    parser.add_argument('ports', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.palette.read_bytes(), args.ports.read_bytes())
