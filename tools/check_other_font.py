"""Compare legacy text-font BIOS, port and memory effects in bounded cases."""

import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_INTR, UC_HOOK_INSN, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_GDTR, UC_X86_REG_CS, UC_X86_REG_DS,
    UC_X86_REG_SS, UC_X86_REG_ES, UC_X86_REG_FS, UC_X86_REG_EAX,
    UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI,
    UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
    UC_X86_REG_AX,
)
from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

OBJECT_BASE = 0x100000
STOP = 0x5ff000
STACK = 0x580800
VIDEO = 0x300000
BIOS = 0x310000
GDT = 0x700000
ORIGINAL = 0x712b3
CONTEXT_SHA256 = '1a97d78d54534bbeb985df0a2fb72ddb44e6989d8796d6e9d6767a4aeaaa0380'


def descriptor(base, code=False):
    return struct.pack('<HHBBBB', 0xffff, base & 0xffff, (base >> 16) & 255,
                       0x9a if code else 0x92, 0xcf, (base >> 24) & 255)


def run(image, obj, start, rows, font, shape, mode):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x900000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(OBJECT_BASE, bytes(obj))
    for selector, base in ((8, 0), (16, 0), (0x28, BIOS), (0xa000, VIDEO)):
        cpu.mem_write(GDT+selector, descriptor(base, selector == 8))
    cpu.reg_write(UC_X86_REG_GDTR, (0, GDT, 0xa008-1, 0))
    for reg, selector in ((UC_X86_REG_CS, 8), (UC_X86_REG_DS, 16),
                          (UC_X86_REG_SS, 16), (UC_X86_REG_ES, 16),
                          (UC_X86_REG_FS, 16)):
        cpu.reg_write(reg, selector)
    cpu.mem_write(verify.DATA_OFFSETS['_bios_data_selector'], struct.pack('<H', 0x28))
    cpu.mem_write(verify.DATA_OFFSETS['_bios_data_offset'], struct.pack('<I', 0x1000))
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    for reg, value in ((UC_X86_REG_EAX, rows), (UC_X86_REG_EDX, font),
                       (UC_X86_REG_EBX, shape), (UC_X86_REG_ECX, 0x12345678),
                       (UC_X86_REG_ESI, 0x23456789), (UC_X86_REG_EDI, 0x3456789a),
                       (UC_X86_REG_EBP, 0x456789ab), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(reg, value)
    events = []

    def interrupt(uc, number, _):
        regs = tuple(uc.reg_read(r) & 0xffff for r in
                     (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX))
        events.append(('interrupt', number, regs))
        if regs[0] == 0xf00:
            uc.reg_write(UC_X86_REG_AX, mode)

    def port_out(uc, port, size, value, _):
        events.append(('out', port, size, value))

    def stop(uc, address, size, _):
        if address == STOP:
            uc.emu_stop()

    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.hook_add(UC_HOOK_INSN, port_out, None, 1, 0, UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_CODE, stop)
    cpu.emu_start(start, STOP+1, count=100000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    preserved = tuple(cpu.reg_read(r) for r in
                      (UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                       UC_X86_REG_EBP, UC_X86_REG_ES, UC_X86_REG_FS))
    return (events, bytes(cpu.mem_read(VIDEO, 8192)),
            bytes(cpu.mem_read(BIOS+0x1000, 0x100)),
            bytes(cpu.mem_read(verify.DATA_OFFSETS['_cursor_visible'], 2)), preserved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    assert hashlib.sha256(image).hexdigest() == TARGET_SHA256
    segments, publics, names, _, fixups = verify.parsed_leaf_object(args.object.read_bytes())
    obj = bytearray(segments[1]['data'])
    offset = next(p[1] for p in publics if p[2] == 'configure_other_text_font_')
    assert hashlib.sha256(obj[offset:]).hexdigest() == CONTEXT_SHA256
    for fix in fixups:
        if fix.segment == 1 and fix.offset >= offset:
            assert not fix.relative
            obj[fix.offset:fix.offset+4] = struct.pack('<I', verify.DATA_OFFSETS[names[fix.target[1]]])
    count = 0
    for rows in (40, 50):
        for shape in (0x404, 0x303):
            for mode in (0x03, 0x83):
                expected = run(image, obj, ORIGINAL, rows, 0x1112, shape, mode)
                actual = run(image, obj, OBJECT_BASE+offset, rows, 0x1112, shape, mode)
                assert expected == actual, (rows, shape, mode)
                count += 1
    print(f'PASS: {count} legacy font cases')


if __name__ == '__main__':
    main()

