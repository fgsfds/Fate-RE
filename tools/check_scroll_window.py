"""Compare bounded scroll-window call effects and preserved registers."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import verify_c_leaf as v
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
    UC_X86_REG_ESP, UC_X86_REG_EIP)

ORIGINAL, CANDIDATE, STOP, STACK = 0x6f5cf, 0x100000, 0x3ff000, 0x500800
NAMES = ('move_text_rows_', 'move_graphics_rows_', 'clear_text_region_', 'clear_graphics_region_')
CALLS = {v.FUNCTION_ADDRESSES[n]: n for n in NAMES}
REGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
KEEP = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)

def word(n):
    return struct.pack('<H', n & 0xffff)

def run(blob, start, graphics, direction, count, dimensions):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_map(0x500000, 0x10000)
    cpu.mem_write(start, bytes(blob))
    values = dict(_graphics_active=graphics, _pixel_height=dimensions[0],
        _pixel_width=dimensions[1], _text_rows=dimensions[2], _text_columns=dimensions[3],
        _text_window_top=2, _text_window_bottom=dimensions[2]-3,
        _text_window_left=3, _text_window_right=dimensions[3]-4)
    for name, value in values.items():
        cpu.mem_write(v.DATA_OFFSETS[name], bytes([value]) if name == '_graphics_active' else word(value))
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    for i, reg in enumerate(KEEP):
        cpu.reg_write(reg, 0x12340000+i)
    cpu.reg_write(UC_X86_REG_EAX, direction)
    cpu.reg_write(UC_X86_REG_EDX, count)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    events = []
    def hook(uc, address, size, data):
        if address == STOP:
            uc.emu_stop()
        elif address in CALLS:
            name = CALLS[address]
            sp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(sp, 4))[0]
            args = tuple(uc.reg_read(reg) for reg in REGS)
            extra = tuple(struct.unpack('<II', uc.mem_read(sp+4, 8))) if name.startswith('move_') else ()
            events.append((name, args, extra))
            uc.reg_write(UC_X86_REG_ESP, sp + (12 if extra else 4))
            uc.reg_write(UC_X86_REG_EIP, ret)
    cpu.hook_add(UC_HOOK_CODE, hook)
    cpu.emu_start(start, STOP+1, count=5000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK+4
    assert all(cpu.reg_read(reg) == 0x12340000+i for i, reg in enumerate(KEEP))
    return events

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe = args.reference.read_bytes()
    from compare_exe import TARGET_SHA256
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference image')
    original = exe[ORIGINAL+0x25600:0x6f796+0x25600]
    segments, publics, externals, _, fixes = v.parsed_leaf_object(
        args.object.read_bytes())
    offset = next(p[1] for p in publics if p[2] == 'scroll_text_window_')
    candidate = bytearray(segments[1]['data'][offset:])
    if hashlib.sha256(candidate).hexdigest() != 'dfb18a59595d04b371b36adb88ef93e71832ad1b40569c377fae9d70de0ddd99':
        raise ValueError('Unexpected scroll compiler bytes')
    records = [(x.offset-offset, x.width, x.location, x.relative, x.frame, x.target[0],
                externals[x.target[1]], x.displacement) for x in fixes
               if x.segment == 1 and x.offset >= offset]
    if hashlib.sha256(json.dumps(records, separators=(',', ':')).encode()).hexdigest() != 'a24bf3fe77db37f5b6567628995158c21274ded3b450093ca74ab6432737a563':
        raise ValueError('Unexpected scroll compiler fixups')
    for fix in fixes:
        if fix.segment != 1 or fix.offset < offset:
            continue
        site = fix.offset-offset
        name = externals[fix.target[1]]
        target = v.FUNCTION_ADDRESSES[name] if fix.relative else v.DATA_OFFSETS[name]
        value = target - (CANDIDATE+site+4) if fix.relative else target
        candidate[site:site+4] = struct.pack('<I', value & 0xffffffff)
    cases = 0
    for dims in ((350, 640, 25, 80), (480, 640, 50, 80), (200, 320, 25, 40)):
        for graphics in (0, 1):
            for direction in (0, 1, 2):
                for count in (0, 1, 3):
                    args = graphics, direction, count, dims
                    expected = run(original, ORIGINAL, *args)
                    actual = run(candidate, CANDIDATE, *args)
                    if expected != actual:
                        raise AssertionError((args, expected, actual))
                    cases += 1
    print(f'PASS: {cases} bounded scroll cases')

if __name__ == '__main__':
    main()
