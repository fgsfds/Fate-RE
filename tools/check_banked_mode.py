"""Compare banked graphics mode setup with the original using mocked device calls."""

import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
)
from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

BASE, STOP, STACK = 0x100000, 0x3ff000, 0x500800
ORIGINAL = 0x70b1e
PROBE, EXTENDED, APPLY = 0x72ed2, 0x70774, 0x6fe1e
CONTEXT_SHA256 = '154856a275512319934227cbc6ed437525cabfa5e1edea89ac09108c5b10e4e4'
DATA = dict(verify.DATA_OFFSETS, _vendor_mode_numbers=0x16f48,
            _bank_selector_table=0x171c8, _current_graphics_bank=0x289249)
FUNCTIONS = dict(verify.FUNCTION_ADDRESSES, set_extended_graphics_mode_=EXTENDED)
KEEP = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI,
        UC_X86_REG_EDI, UC_X86_REG_EBP)


def run(image, obj, start, adapter, mode, success, missing):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(BASE, bytes(obj))
    # The original uses a CS-relative table. Translate its entries to flat addresses.
    table = struct.unpack('<6I', image[0x96106:0x96106+24])
    cpu.mem_write(0x60b06, struct.pack('<6I', *((x+0x10000) & 0xffffffff for x in table)))
    for a in range(1, 8):
        cpu.mem_write(DATA['_bank_selector_table']+a*4, struct.pack('<I', 0x11110000+a))
    if adapter > 1 and 0x100 <= mode <= 0x105:
        index = (adapter-2)*6+mode
        cpu.mem_write(DATA['_vendor_mode_numbers']+index*2,
                      struct.pack('<H', 0 if missing else 0x120+mode-0x100))
    cpu.mem_write(DATA['_graphics_offset'], struct.pack('<I', 0x123456))
    cpu.mem_write(DATA['_graphics_selector'], struct.pack('<H', 0x44))
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    for i, reg in enumerate(KEEP):
        cpu.reg_write(reg, 0x12340000+i)
    cpu.reg_write(UC_X86_REG_EAX, mode)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    events = []

    def hook(uc, address, size, _):
        if address == STOP:
            uc.emu_stop()
            return
        if address not in (PROBE, EXTENDED, APPLY):
            return
        sp = uc.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack('<I', uc.mem_read(sp, 4))[0]
        if address == PROBE:
            events.append(('probe',))
            uc.reg_write(UC_X86_REG_EAX, adapter)
        elif address == EXTENDED:
            events.append(('extended', uc.reg_read(UC_X86_REG_EAX) & 65535,
                           uc.reg_read(UC_X86_REG_EDX) & 65535))
            uc.reg_write(UC_X86_REG_EAX, success)
        else:
            regs = tuple(uc.reg_read(r) & 65535 for r in
                         (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
            events.append(('apply', regs, struct.unpack('<5I', uc.mem_read(sp+4, 20))))
        uc.reg_write(UC_X86_REG_ESP, sp+(24 if address == APPLY else 4))
        uc.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, hook)
    cpu.emu_start(start, STOP+1, count=10000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert all(cpu.reg_read(reg) == 0x12340000+i for i, reg in enumerate(KEEP))
    globals_ = tuple(bytes(cpu.mem_read(DATA[k], size)) for k, size in
                     (('_bank_selector_callback', 4), ('_current_graphics_bank', 1),
                      ('_adapter_class', 2), ('_video_mode', 2), ('_text_columns', 2), ('_text_rows', 2)))
    return events, globals_, cpu.reg_read(UC_X86_REG_EAX) & 65535


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    assert hashlib.sha256(image).hexdigest() == TARGET_SHA256
    segments, publics, names, _, fixups = verify.parsed_leaf_object(args.object.read_bytes())
    obj = bytearray(segments[1]['data'])
    offset = next(p[1] for p in publics if p[2] == 'set_banked_graphics_mode_')
    assert hashlib.sha256(obj[offset:]).hexdigest() == CONTEXT_SHA256
    for fix in fixups:
        if fix.segment != 1 or fix.offset < offset - 24:
            continue
        if fix.target == (0, 1) and not fix.relative:
            value = BASE + int.from_bytes(obj[fix.offset:fix.offset+4], 'little')
            obj[fix.offset:fix.offset+4] = struct.pack('<I', value)
            continue
        name = names[fix.target[1]]
        target = FUNCTIONS[name] if fix.relative else DATA[name]
        value = target-(BASE+fix.offset+4) if fix.relative else target
        obj[fix.offset:fix.offset+4] = struct.pack('<I', value & 0xffffffff)
    count = 0
    cases = [(a, m, success, missing) for a in range(8)
             for m in range(0x100, 0x106) for success, missing in
             ((0, False), (1, False), (1, True))]
    cases.extend((1, m, 1, False) for m in (0, 0xff, 0x106, 0x107))
    # The interface uses the low word of adapter and mode values.
    cases.extend((0x12340000 | a, 0x56780000 | m, success, False)
                 for a in (0, 1, 2, 7) for m in (0x100, 0x105)
                 for success in (0, 1))
    for case in cases:
        expected = run(image, obj, ORIGINAL, *case)
        actual = run(image, obj, BASE+offset, *case)
        assert expected == actual, case
        count += 1
    print(f'PASS: {count} banked graphics mode cases')


if __name__ == '__main__':
    main()

