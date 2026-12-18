"""Compare the counted text-window C draft with the reference in Unicorn."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

BASE, STACK, STOP, TEXT = 0x400000, 0x500800, 0x3ff000, 0x300000
GLOBALS = ('_text_cursor_row', '_text_cursor_column', '_text_window_left',
           '_text_window_right', '_text_window_bottom', '_text_wrap_enabled',
           '_active_text_page')


def bind_draft(blob):
    segments, publics, externals, _, fixes = verify.parsed_leaf_object(blob)
    segment, start = next((s, o) for s, o, n in publics if n == 'write_text_window_')
    end = min([o for s, o, _ in publics if s == segment and o > start]
              + [len(segments[segment]['data'])])
    code = bytearray(segments[segment]['data'][start:end])
    if sha256(code).hexdigest() != verify.LEAF_CONTEXT_SHA256['write_text_window_']:
        raise ValueError('Unexpected text-window compiler context')
    for fix in fixes:
        if fix.segment != segment or not start <= fix.offset < end:
            continue
        if fix.width != 4 or fix.target[0] != 2:
            raise ValueError('Unexpected text-window relocation')
        name = externals[fix.target[1]]
        if fix.relative:
            value = verify.FUNCTION_ADDRESSES[name] - (BASE + fix.offset - start + 4)
        else:
            value = verify.DATA_OFFSETS[name]
        at = fix.offset - start
        addend = int.from_bytes(code[at:at+4], 'little')
        code[at:at+4] = ((value + addend + fix.displacement) & 0xffffffff).to_bytes(4, 'little')
    return bytes(code)


def execute(image, code, case):
    text, length, translate, values = case
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    start = 0x6e912 if code is None else BASE
    if code is not None:
        cpu.mem_write(BASE, code)
    cpu.mem_write(TEXT, text + b'\0\0')
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    for name, value in zip(GLOBALS, values):
        cpu.mem_write(verify.DATA_OFFSETS[name], struct.pack('<H', value & 0xffff))
    for reg, value in ((r.UC_X86_REG_EAX, TEXT), (r.UC_X86_REG_EDX, length & 0xffffffff),
                       (r.UC_X86_REG_EBX, translate), (r.UC_X86_REG_ESP, STACK),
                       (r.UC_X86_REG_ECX, 0x12345678), (r.UC_X86_REG_ESI, 0x23456789),
                       (r.UC_X86_REG_EDI, 0x3456789a), (r.UC_X86_REG_EBP, 0x456789ab)):
        cpu.reg_write(reg, value)
    events = []
    callbacks = {verify.FUNCTION_ADDRESSES['draw_text_character_']: 'draw',
                 verify.FUNCTION_ADDRESSES['scroll_text_window_']: 'scroll'}

    def callback(uc, address, _size, _data):
        if address not in callbacks:
            return
        kind = callbacks[address]
        regs = (r.UC_X86_REG_EAX, r.UC_X86_REG_EDX, r.UC_X86_REG_EBX)
        events.append((kind, *(uc.reg_read(reg) & 0xffff for reg in regs[:3 if kind == 'draw' else 2])))
        sp = uc.reg_read(r.UC_X86_REG_ESP)
        dest, = struct.unpack('<I', uc.mem_read(sp, 4))
        uc.reg_write(r.UC_X86_REG_ESP, sp + 4)
        uc.reg_write(r.UC_X86_REG_EIP, dest)

    def interrupt(uc, number, _data):
        if number != 0x10:
            raise ValueError(f'Unexpected interrupt {number}')
        events.append(('bios', *(uc.reg_read(reg) & 0xffff for reg in
                                (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX,
                                 r.UC_X86_REG_ECX, r.UC_X86_REG_EDX))))

    for address in callbacks:
        cpu.hook_add(UC_HOOK_CODE, callback, begin=address, end=address)
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.emu_start(start, STOP, count=200000)
    if cpu.reg_read(r.UC_X86_REG_EIP) != STOP or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4:
        raise ValueError('Text-window stack or return mismatch')
    for reg, expected in ((r.UC_X86_REG_ESI, 0x23456789), (r.UC_X86_REG_EDI, 0x3456789a),
                          (r.UC_X86_REG_EBP, 0x456789ab), (r.UC_X86_REG_ECX, 0x12345678)):
        if cpu.reg_read(reg) != expected:
            raise ValueError('Text-window preserved register mismatch')
    state = tuple(bytes(cpu.mem_read(verify.DATA_OFFSETS[name], 2)) for name in GLOBALS)
    return events, state


def cases():
    rng = random.Random(19961018)
    texts = (b'', b'Hello', b'A\nB\rC', b'1234567890', b'\n\n\r\r',
             bytes((1, 9, 10, 13, 127, 128, 255)))
    for text in texts:
        for translate in (0, 1):
            for wrap in (0, 1):
                for row, column in ((1, 1), (3, 5), (4, 2)):
                    yield text, len(text), translate, (row, column, 1, 5, 4, wrap, 2)
    for _ in range(120):
        text = bytes(rng.choice((10, 13, 32, 65, 90, 128, 255)) for _ in range(rng.randrange(1, 20)))
        yield text, rng.randrange(-1, len(text)+1), rng.randrange(2), (
            rng.randrange(1, 5), rng.randrange(1, 6), 1, 5, 4, rng.randrange(2), rng.randrange(4))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')
    draft = bind_draft(args.object.read_bytes())
    count = 0
    for case in cases():
        expected = execute(image, None, case)
        actual = execute(image, draft, case)
        if actual != expected:
            raise AssertionError(f'Text-window behavior differs for {case!r}\n{expected!r}\n{actual!r}')
        count += 1
    print(f'PASS: {count} text-window cases, including callbacks and BIOS cursor state')


if __name__ == '__main__':
    main()
