"""Trace VGA Mode X and timing port I/O in the original and bound Watcom object."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_INSN, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_INS_IN, UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBX,
    UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
    UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)

STACK, STOP = 0x3ff000, 0x3fff00
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
HORIZONTAL = {
    256: (0x5f00, 0x8203, 0x4e04, 0x9605),
    320: (0x5f00, 0x8203, 0x5404, 0x8005),
    360: (0x6b00, 0x8e03, 0x5e04, 0x8a05),
    400: (0x7400, 0x9203, 0x6504, 0x6c04, 0x8105),
}
VERTICAL = {
    300: (0x4606, 0x1f07, 0x4009, 0x3110, 0x8011, 0x2b12, 0x2f15, 0x4416),
    350: (0x7c06, 0x1f07, 0x4009, 0x6210, 0x8011, 0x5d12, 0x5d15, 0x7a16),
    360: (0xbf06, 0x1f07, 0x4009, 0x8810, 0x8511, 0x6712, 0x6d15, 0xba16),
    400: (0xbf06, 0x1f07, 0x4009, 0x9c10, 0x8e11, 0x8f12, 0x9615, 0xb916),
    480: (0x0d06, 0x3e07, 0x4009, 0xea10, 0xac11, 0xdf12, 0xe715, 0x0616),
    512: (0x2306, 0xb207, 0x6009, 0x0a10, 0xac11, 0xff12, 0x0715, 0x1a16),
    540: (0x3006, 0xf007, 0x6009, 0x2010, 0xa911, 0x1b12, 0x1f15, 0x2f16),
}


def mode_cases():
    for width in (*HORIZONTAL, 0, 255, 257, 319, 321, 359, 361, 399, 401, -1):
        heights = (*VERTICAL, 200, 240, 256, 270) if width in HORIZONTAL else (200,)
        for height in heights:
            for initial in (0, 0xff, 0x5a):
                yield width, height, initial


def expected_mode(width, height, initial):
    # Trace reads as well as writes. Direct data port accesses are bytes.
    trace = [(0x3d4, 1, 0x11), (0x3d5, 1, None), (0x3d5, 1, initial & 127),
             (0x3d4, 2, 0x14), (0x3d4, 2, 0xe317), (0x3c4, 2, 0x604)]
    if width not in HORIZONTAL:
        return trace, 0xffffffff

    def clock(value):
        trace.extend([(0x3c4, 2, 0x100), (0x3cc, 1, None),
                      (0x3c2, 1, value), (0x3c4, 2, 0x300)])

    clock((initial & 0xf3) | (4 if width >= 360 else 0))
    geometry = (width * 64 - 255, width * 64 + 2, width * 32 + 0x13)
    trace.extend((0x3d4, 2, word) for word in (*HORIZONTAL[width], *geometry))
    repeat = int(height < 300)
    lines = height << repeat
    sync = 0x80 if lines <= 350 else 0x40 if lines <= 400 else 0xc0
    clock((initial & 63) | sync)
    trace.extend((0x3d4, 2, word) for word in VERTICAL[lines])
    trace.extend([(0x3d4, 1, 9), (0x3d5, 1, None), (0x3d5, 1, (initial & 0xe0) | repeat)])
    return trace, 0


def trace_ports(machine, entry, initial):
    trace = []

    def read(cpu, port, size, unused):
        trace.append((port, size, None))
        return initial

    def write(cpu, port, size, value, unused):
        trace.append((port, size, value))

    callbacks = [machine.hook_add(UC_HOOK_INSN, read, None, 1, 0, UC_X86_INS_IN),
                 machine.hook_add(UC_HOOK_INSN, write, None, 1, 0, UC_X86_INS_OUT)]
    machine.emu_start(entry, STOP, count=512)
    for callback in callbacks:
        machine.hook_del(callback)
    assert machine.reg_read(UC_X86_REG_EIP) == STOP
    return trace


def run_mode(machine, entry, width, height, initial):
    machine.mem_write(DS + DATA_OFFSETS['_xdim'], pack('<i', width))
    machine.mem_write(DS + DATA_OFFSETS['_ydim'], pack('<i', height))
    machine.mem_write(STACK, pack('<I', STOP))
    machine.reg_write(UC_X86_REG_ESP, STACK)
    # Poison the passed dimensions so a lost reload is observable.
    machine.reg_write(UC_X86_REG_EAX, 0xdead0001)
    machine.reg_write(UC_X86_REG_EDX, 0xdead0002)
    for i, reg in enumerate(SAVED):
        machine.reg_write(reg, 0x12000000 + i)
    trace = trace_ports(machine, entry, initial)
    assert machine.reg_read(UC_X86_REG_ESP) == STACK + 4
    for i, reg in enumerate(SAVED):
        assert machine.reg_read(reg) == 0x12000000 + i
    expected, result = expected_mode(width, height, initial)
    assert machine.reg_read(UC_X86_REG_EAX) == result
    assert trace == expected, (trace, expected)


def timing_cases():
    # Vary the high bits of one argument at a time and together.
    base = (0x34, 0x42, 0x56, 0x78, 0x9a, 0xbc)
    for high in (0, 0x100, 0x200, 0x300):
        for selected in (0, 1, 3, 5, None):
            values = tuple(value | (high if selected in (i, None) else 0)
                           for i, value in enumerate(base))
            for old in (0, 0xff, 0x5a):
                yield (*values, old)


def run_timing(machine, entry, total, blank, end, start, retrace, display, initial):
    machine.mem_write(STACK, pack('<III', STOP, retrace, display))
    machine.reg_write(UC_X86_REG_ESP, STACK)
    for reg, value in zip((UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX),
                          (total, blank, end, start)):
        machine.reg_write(reg, value)
    for i, reg in enumerate(SAVED[2:]):
        machine.reg_write(reg, 0x22334400 + i)
    trace = trace_ports(machine, entry, initial)
    assert machine.reg_read(UC_X86_REG_ESP) == STACK + 12
    for i, reg in enumerate(SAVED[2:]):
        assert machine.reg_read(reg) == 0x22334400 + i

    # CRTC 7 carries four bit-8 fields and three bit-9 fields.
    overflow = initial & 0x10
    for i, value in enumerate((total, display, start, blank)):
        overflow |= ((value >> 8) & 1) << i
        if i < 3:
            overflow |= ((value >> 9) & 1) << (i + 5)
    expected = []
    for register, value, read in (
        (0x11, initial & 127, True), (6, total, False), (7, overflow, True),
        (9, (initial & 0xdf) | ((blank >> 4) & 32), True), (0x10, start, False),
        (0x11, (initial & 0xf0) | (retrace & 15), True), (0x12, display, False),
        (0x15, blank, False), (0x16, end, False), (9, initial & 0xfe, True),
    ):
        expected.append((0x3d4, 1, register))
        if read:
            expected.append((0x3d5, 1, None))
        expected.append((0x3d5, 1, value & 255))
    assert trace == expected, (trace, expected)


def check(executable, obj, symbol, cases, run):
    raw, size = LEAVES[symbol]
    entry = FUNCTION_ADDRESSES[symbol]
    original = image(executable)
    code, bindings = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=entry, functions=FUNCTION_ADDRESSES)
    assert len(code) == size and code == executable[raw:raw + size]
    verify_leaf_relocations(code, bindings, read_le_fixups(executable)['pointers'], entry)
    offsets = {name: DS + off for name, off in DATA_OFFSETS.items()}
    restored, _ = bind_leaf_details(obj, symbol, offsets, address=entry, functions=FUNCTION_ADDRESSES)
    for label, source in (('original', original[entry:entry+size]), ('restored', restored)):
        machine = Uc(UC_ARCH_X86, UC_MODE_32)
        machine.mem_map(0x10000, 0x3f0000)
        machine.mem_write(0x10000, original[0x10000:])
        machine.mem_write(entry, source)
        for args in cases():
            try:
                run(machine, entry, *args)
            except AssertionError as exc:
                raise AssertionError(f'{label} {args}') from exc


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('timing', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    check(exe, args.object.read_bytes(), 'setxmode_', mode_cases, run_mode)
    check(exe, args.timing.read_bytes(), 'set_vga_vertical_timing_', timing_cases, run_timing)
    print(f'PASS: {len(list(mode_cases()))} Mode X and {len(list(timing_cases()))} timing cases per image')
