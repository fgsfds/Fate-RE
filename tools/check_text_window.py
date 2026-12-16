import argparse
import hashlib
from pathlib import Path
import struct
import verify_c_leaf as v
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.x86_const import (UC_X86_REG_EAX as AX, UC_X86_REG_EBX as BX,
    UC_X86_REG_ECX as CX, UC_X86_REG_EDX as DX, UC_X86_REG_ESI as SI,
    UC_X86_REG_EDI as DI, UC_X86_REG_EBP as BP, UC_X86_REG_ESP as SP, UC_X86_REG_EIP as IP)

ROOT = Path.cwd()
ORIGINAL, CANDIDATE, STOP, STACK, TEXT = 0x6e912, 0x100000, 0x3ff000, 0x500800, 0x300000
CALLS = {v.FUNCTION_ADDRESSES[n]: n for n in ('draw_text_character_', 'scroll_text_window_')}

def run(code, start, text, translate, wrap, row, col):
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0, 0x400000)
    u.mem_map(0x500000, 0x10000)
    u.mem_write(start, bytes(code))
    u.mem_write(TEXT, text + b'\0\0')
    u.mem_write(STACK, struct.pack('<I', STOP))
    values = dict(_text_cursor_row=row, _text_cursor_column=col, _text_window_top=2,
        _text_window_bottom=4, _text_window_left=3, _text_window_right=8,
        _text_wrap_enabled=wrap, _active_text_page=1)
    for name, value in values.items():
        u.mem_write(v.DATA_OFFSETS[name], struct.pack('<H', value))
    keep = (CX, SI, DI, BP)
    for i, reg in enumerate(keep):
        u.reg_write(reg, 0x12340000+i)
    u.reg_write(AX, TEXT)
    u.reg_write(DX, len(text))
    u.reg_write(BX, translate)
    u.reg_write(SP, STACK)
    events = []
    def hook(cpu, address, size, data):
        if address == STOP:
            cpu.emu_stop()
        elif address in CALLS:
            name = CALLS[address]
            args = tuple(cpu.reg_read(r) for r in (AX, DX, BX)) if name.startswith('draw') else tuple(cpu.reg_read(r) for r in (AX, DX))
            events.append((name, args))
            sp = cpu.reg_read(SP)
            ret = struct.unpack('<I', cpu.mem_read(sp, 4))[0]
            cpu.reg_write(SP, sp+4)
            cpu.reg_write(IP, ret)
    def interrupt(cpu, number, data):
        events.append(('int', number, tuple(cpu.reg_read(r)&0xffff for r in (AX, BX, CX, DX))))
    u.hook_add(UC_HOOK_CODE, hook)
    u.hook_add(UC_HOOK_INTR, interrupt)
    u.emu_start(start, STOP+1, count=10000)
    assert u.reg_read(IP) == STOP and u.reg_read(SP) == STACK+4
    assert all(u.reg_read(reg) == 0x12340000+i for i, reg in enumerate(keep))
    cursor = tuple(struct.unpack('<H', u.mem_read(v.DATA_OFFSETS[n], 2))[0]
                   for n in ('_text_cursor_row', '_text_cursor_column'))
    return events, cursor

def main():
    parser = argparse.ArgumentParser(description='Compare bounded counted-text behavior')
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe = args.reference.read_bytes()
    from compare_exe import TARGET_SHA256
    assert hashlib.sha256(exe).hexdigest() == TARGET_SHA256
    original = exe[ORIGINAL+0x25600:0x940ae]
    seg, pubs, names, _, fixes = v.parsed_leaf_object(args.object.read_bytes())
    a = next(p[1] for p in pubs if p[2] == 'write_text_window_')
    candidate = bytearray(seg[1]['data'][a:])
    assert hashlib.sha256(candidate).hexdigest() == '5e03ac842f34159b001548475fd212beba6714f3778b786aa38a44a1ac20fcba'
    for f in fixes:
        if f.segment != 1 or f.offset < a:
            continue
        site, name = f.offset-a, names[f.target[1]]
        target = v.FUNCTION_ADDRESSES[name] if f.relative else v.DATA_OFFSETS[name]
        value = target - (CANDIDATE+site+4) if f.relative else target
        candidate[site:site+4] = struct.pack('<I', value & 0xffffffff)
    n = 0
    for text in (b'', b'A', b'abcdefghi', b'A\nB\rC', b'\n\n\n\n', b'A\x00B', b'abcdef\nZ\rQ'):
        for translate in (0, 1):
            for wrap in (0, 1):
                for row, col in ((2, 3), (4, 8)):
                    args = text, translate, wrap, row, col
                    expected, actual = run(original, ORIGINAL, *args), run(candidate, CANDIDATE, *args)
                    if expected != actual:
                        raise AssertionError((args, expected, actual))
                    n += 1
    print(f'PASS: {n} bounded text cases')

if __name__ == '__main__':
    main()
