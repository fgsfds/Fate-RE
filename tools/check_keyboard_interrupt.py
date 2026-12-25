"""Replay IRQ1 installation, hardware input, interrupt return and vector restoration."""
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
    CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, parsed_leaf_object,
    verify_leaf_relocations,
)

NAME, ENTRY, SIZE = 'keyboard_interrupt_', 0x2f27e, 336
INSTALL, RESTORE = 'install_keyboard_interrupt_', 'restore_keyboard_interrupt_'
LAYOUT = ((INSTALL, 0, 90, 6), (RESTORE, 90, 38, 2), (NAME, 128, SIZE, 36))
KEYBOARD_OFFSET = 457  # The leader handoff precedes the vector pair.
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


def vectors(code, entry, original, selector):
    """Run the vector pair with real CLI/STI and modeled DOS vector services."""
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x260000)
    cpu.mem_write(entry, code)
    text = bytearray(descriptor(0))
    text[5] = 0x9b
    cpu.mem_write(GDT + 8, bytes(text) + descriptor(0) + bytes(text))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x1f, 0))
    cpu.reg_write(r.UC_X86_REG_CS, selector)
    for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_SS, r.UC_X86_REG_ES):
        cpu.reg_write(reg, 0x10)
    for pc in (0x603dc, 0x60409):
        cpu.mem_write(pc, original[pc:pc + 2])
    saved = DS + 0x7abb4
    old_offset, old_selector = 0x8123f456, 0x2347
    old = pack('<IH', old_offset, old_selector)
    cpu.mem_write(saved, b'\xa5' * 6)
    cpu.mem_write(KEYS - 1, b'\x55' * 258)
    cpu.mem_write(SCRATCH + 3, b'\x77\x66\x55\x44')
    cpu.mem_write(0x416, b'\xa5\xff\xff\x5a')
    events = []

    def service(u, pc, size, _):
        assert u.reg_read(r.UC_X86_REG_EAX) == 9
        enabled = bool(u.reg_read(r.UC_X86_REG_EFLAGS) & 0x200)
        if pc == 0x603a8:
            assert u.mem_read(KEYS - 1, 258) == b'\x55' + bytes(256) + b'\x55'
            assert u.mem_read(SCRATCH + 3, 4) == b'\0\x66\x55\0'
            events.append(('get', enabled))
            u.reg_write(r.UC_X86_REG_EAX, old_offset)
            u.reg_write(r.UC_X86_REG_EDX, 0xbeef0000 | old_selector)
        else:
            assert u.mem_read(saved, 6) == old
            events.append(('set', enabled, u.reg_read(r.UC_X86_REG_EBX), u.reg_read(r.UC_X86_REG_CX)))

    for pc in (0x603a8, 0x603de):
        cpu.mem_write(pc, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
    cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
    for pc in (entry, entry + 90):
        cpu.mem_write(STACK, pack('<I', STOP))
        cpu.reg_write(r.UC_X86_REG_ESP, STACK)
        cpu.emu_start(pc, STOP, count=2000)
        assert cpu.reg_read(r.UC_X86_REG_EIP) == STOP and cpu.reg_read(r.UC_X86_REG_ESP) == STACK + 4
        assert cpu.reg_read(r.UC_X86_REG_EFLAGS) & 0x200
        if pc == entry:
            assert events == [('get', True), ('set', False, entry + 128, selector)]
            assert cpu.mem_read(0x416, 4) == b'\xa5\xff\xff\x5a'
    assert events[2:] == [('set', True, old_offset, old_selector)]
    assert cpu.mem_read(0x416, 4) == b'\xa5\xf0\xfc\x5a'


def check(exe, build):
    original = image(exe)
    blob = (build / 'gamekeys.obj').read_bytes()
    records = parsed_leaf_object(blob)[4]
    fields = [f for f in records if KEYBOARD_OFFSET <= f.offset < KEYBOARD_OFFSET + 464]
    assert len(records) == 105 and len(fields) == 50
    assert [f.offset - KEYBOARD_OFFSET for f in fields if f.relative] == [48, 67, 77, 82, 111, 139]
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + offset for name, offset in DATA_OFFSETS.items()}

    def bind(obj, irq=None):
        result = bytearray()
        for name, start, size, count in LAYOUT:
            pc = (irq or ENTRY) - 128 + start
            targets = {}
            code, refs = bind_leaf_details(
                obj, name, DATA_OFFSETS if irq is None else loaded, address=pc,
                functions=FUNCTION_ADDRESSES, absolute_code=CODE_OFFSETS if irq is None else {NAME: irq},
                code_bindings=targets)
            assert len(code) == size and len(refs) == count
            if irq is None:
                verify_leaf_relocations(code, refs, pointers, pc, code_bindings=targets)
            result.extend(code)
        return bytes(result)

    raw = bind(blob)
    assert raw == exe[0x547fe:0x5487e + SIZE]
    assert DS + DATA_OFFSETS['_key_state'] == KEYS and DS + DATA_OFFSETS['_key_fifo'] == FIFO
    def corrupt(offset, **changes):
        return rewrite_fixup(blob, lambda f: f.offset == KEYBOARD_OFFSET + offset,
                             lambda f: replace(f, **changes))

    for damaged, found in (
            (mutate_public_byte(blob, NAME, 0x5e), True),
            corrupt(43, relative=True), corrupt(100, displacement=2),
            corrupt(139, relative=False), corrupt(152, displacement=1)):
        assert found
        try:
            changed = bind(damaged)
        except ValueError as exc:
            assert 'context fixup records' in str(exc) or 'context digest' in str(exc)
        else:
            assert changed != raw

    # The loader populates the selector word immediately after __GETDS.
    # Exercise the actual shared helper with a controlled selector in all runs.
    helper = bytes(original[GETDS:GETDS + 9])
    wanted = replay(bytes(original[ENTRY:ENTRY + SIZE]), ENTRY, helper)
    vectors(original[ENTRY - 128:ENTRY], ENTRY - 128, original, 8)
    for pc, selector in ((ENTRY, 8), (MOVED, 0x18)):
        code = bind(blob, pc)
        vectors(code[:128], pc - 128, original, selector)
        assert replay(code[128:], pc, helper) == wanted
    print(f'PASS: {len(wanted)} keyboard cases on original and two Watcom placements, '
          '44 LE fields, vector pair, BIOS flags, port order, key state, FIFO writes and interrupt return')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
