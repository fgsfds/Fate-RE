"""Replay IRQ1 with modeled ports, non-flat interrupted DS and a real IRETD frame."""
import argparse
from dataclasses import replace
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_MEM_WRITE
from unicorn import x86_const as r

from check_encounter_actor import rewrite_fixup
from check_far_move import descriptor
from check_ripple_stack import mutate_public_byte
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, parsed_leaf_object, verify_leaf_relocations,
)

NAME, ENTRY, SIZE = 'keyboard_interrupt_', 0x2f27e, 336
MOVED, STOP, STACK, GDT = 0x210000, 0x220000, 0x240000, 0x250000
GETDS = 0x601d4
FIFO, KEYS, SCRATCH = 0xe78fc, 0xe793c, 0xff875
REGS = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX,
        r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)


def cases():
    # Test every controller byte in both scan-code banks. Alternate the
    # write index across the ring boundary and start with nonzero data.
    for extended in (0, 128):
        for scan in range(256):
            yield scan, scan ^ 0x51, extended, False, 62 if scan & 1 else 2, scan ^ 0x9a
    for scan in (0, 1, 0x1d, 0x39, 0x7f, 0x80, 0x9d, 0xe0, 0xe1, 0xff):
        for extended in (0, 128):
            yield scan, scan, extended, False, 0, 0x80
            yield scan, scan ^ 1, extended, True, 63, 0x7f


def expected(scan, previous, extended, down, write, control):
    fifo = bytearray(range(64))
    keys = bytearray(256)
    key = (scan & 127) + extended
    keys[key] = down
    scratch = control
    if scan in (0xe0, 0xe1):
        extended = 128
    else:
        if scan != previous:
            scratch = key
            pressed = int(scan < 128)
            if not pressed or not down:
                keys[key] = pressed
                fifo[write] = key
                fifo[(write + 1) % 64] = pressed
                write = (write + 2) % 64
        extended = 0
    return fifo, keys, bytes((scratch, scan, 0x51, write, extended, previous, 0x2a))


def replay(code, entry, reload_ds):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x260000)
    cpu.mem_write(entry, code)
    cpu.mem_write(GETDS, reload_ds + pack('<H', 0x10))
    text = bytearray(descriptor(0))
    text[5] = 0x9b
    cpu.mem_write(GDT + 8, bytes(text) + descriptor(0) + descriptor(0x100000) + descriptor(0x80000))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x27, 0))
    segments = {r.UC_X86_REG_CS: 8, r.UC_X86_REG_SS: 0x10, r.UC_X86_REG_DS: 0x18,
                r.UC_X86_REG_ES: 0x20, r.UC_X86_REG_FS: 0x18, r.UC_X86_REG_GS: 0x20}
    saved = {reg: 0xabe0021 + 29999 * i for i, reg in enumerate(REGS)}
    for reg, value in {**segments, **saved}.items():
        cpu.reg_write(reg, value)
    opened, events, writes = [], [], []

    def check_reload(u, pc, size, _):
        assert u.reg_read(r.UC_X86_REG_DS) == 0x18
        assert not (u.reg_read(r.UC_X86_REG_EFLAGS) & 0x400)
        opened.append(u.reg_read(r.UC_X86_REG_ESP))

    def read(u, port, width, _):
        assert width == 1 and port in (0x60, 0x61)
        events.append(('in', port))
        return scan if port == 0x60 else control

    def out(u, port, width, value, _):
        assert width == 1 and u.reg_read(r.UC_X86_REG_DS) == 0x10
        events.append(('out', port, value))

    def trace(u, access, at, size, value, _):
        if STACK - 52 <= at and at + size <= STACK:
            return
        assert size == 1 and (FIFO <= at < KEYS + 256 or at - SCRATCH in (0, 1, 3, 4, 5))
        writes.append((at, value))

    cpu.hook_add(UC_HOOK_CODE, check_reload, begin=GETDS, end=GETDS)
    cpu.hook_add(UC_HOOK_MEM_WRITE, trace)
    cpu.hook_add(UC_HOOK_INSN, read, None, 1, 0, r.UC_X86_INS_IN)
    cpu.hook_add(UC_HOOK_INSN, out, None, 1, 0, r.UC_X86_INS_OUT)
    result = []
    for case in cases():
        scan, previous, extended, down, write, control = case
        keys = bytearray(256)
        keys[(scan & 127) + extended] = down
        cpu.mem_write(KEYS, bytes(keys))
        cpu.mem_write(FIFO, bytes(range(64)))
        cpu.mem_write(SCRATCH, bytes((0x55, previous, 0x51, write, extended, 0xa7, 0x2a)))
        cpu.mem_write(STACK, pack('<III', STOP, 8, 0x643))
        cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x402)
        cpu.reg_write(r.UC_X86_REG_ESP, STACK)
        opened.clear()
        events.clear()
        writes.clear()
        cpu.emu_start(entry, STOP, count=160)
        assert cpu.reg_read(r.UC_X86_REG_EIP) == STOP and cpu.reg_read(r.UC_X86_REG_ESP) == STACK + 12
        assert cpu.reg_read(r.UC_X86_REG_EFLAGS) == 0x643 and opened == [STACK - 52]
        assert all(cpu.reg_read(reg) == v for reg, v in saved.items())
        assert all(cpu.reg_read(reg) == v for reg, v in segments.items())
        assert events == [('out', 0x20, 0x20), ('in', 0x60), ('in', 0x61),
                          ('out', 0x61, control | 128), ('out', 0x61, control & 127)]
        actual = (cpu.mem_read(FIFO, 64), cpu.mem_read(KEYS, 256), cpu.mem_read(SCRATCH, 7))
        assert actual == expected(*case), case
        result.append(tuple(writes))
    return result


def check(exe, build):
    original = image(exe)
    blob = (build / 'kbdirq.obj').read_bytes()
    fields = parsed_leaf_object(blob)[4]
    assert len(fields) == 37 and [f.offset for f in fields if f.relative] == [11]

    def bind(obj, address=ENTRY, data=DATA_OFFSETS):
        return bind_leaf_details(obj, NAME, data, address=address, functions=FUNCTION_ADDRESSES)

    raw, refs = bind(blob)
    assert raw == exe[0x5487e:0x5487e + SIZE] and len(refs) == 36
    verify_leaf_relocations(raw, refs, read_le_fixups(exe)['pointers'], ENTRY)
    assert DS + DATA_OFFSETS['_key_state'] == KEYS and DS + DATA_OFFSETS['_key_fifo'] == FIFO
    for damaged, found in (
            (mutate_public_byte(blob, NAME, 0x5e), True),
            rewrite_fixup(blob, lambda f: f.offset == 11, lambda f: replace(f, relative=False)),
            rewrite_fixup(blob, lambda f: f.offset == 24, lambda f: replace(f, displacement=1))):
        assert found
        try:
            changed, _ = bind(damaged)
        except ValueError as exc:
            assert 'context fixup records' in str(exc) or 'context digest' in str(exc)
        else:
            assert changed != raw

    # The loader populates the selector word immediately after __GETDS.
    # Exercise the actual shared helper with a controlled selector in all runs.
    helper = bytes(original[GETDS:GETDS + 9])
    wanted = replay(bytes(original[ENTRY:ENTRY + SIZE]), ENTRY, helper)
    loaded = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    for pc in (ENTRY, MOVED):
        code, _ = bind(blob, pc, loaded)
        assert replay(code, pc, helper) == wanted
    print(f'PASS: {len(wanted)} keyboard cases on original and two Watcom placements, '
          '36 LE fields, port order, key state, FIFO writes and interrupt return')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
