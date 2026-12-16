"""Compare span drawing with bounded graphics-device callbacks."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

ORIGINAL, CANDIDATE = 0x735c4, 0x100000
DEVICE, LOCATE, SOLID, PATTERN = 0x210000, 0x120000, 0x120100, 0x120200
STACK, STOP, GDT = 0x500800, 0x3ff000, 0x400000
SCREEN = 0x2891ec
CONTEXT = '7328f8f18f5d25c1893b548836d9a238e2117abbb8a7f20a791660130a51a192'


def bind_object(blob):
    segments, publics, names, _, fixes = verify.parsed_leaf_object(blob)
    if publics != ((1, 0, 'draw_graphics_span_'),):
        raise ValueError('Unexpected graphics span public')
    code = bytearray(segments[1]['data'])
    if hashlib.sha256(code).hexdigest() != CONTEXT:
        raise ValueError('Graphics span compiler context differs')
    values = dict(verify.DATA_OFFSETS, _screen_address=SCREEN)
    for fix in fixes:
        if fix.segment != 1 or fix.width != 4 or fix.target[0] != 2 or fix.relative or fix.displacement:
            raise ValueError('Unexpected graphics span relocation')
        code[fix.offset:fix.offset+4] = struct.pack('<I', values[names[fix.target[1]]])
    return bytes(code)


def run(image, code, start, x, y, width, color, action, enabled, origin_x, origin_y, mutate):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(CANDIDATE, code)
    cpu.mem_write(GDT+16, bytes.fromhex('ffff00000093cf00'))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x1f, 0))
    for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS):
        cpu.reg_write(reg, 0x10)

    def put(address, fmt, *values):
        cpu.mem_write(address, struct.pack(fmt, *values))

    put(STACK, '<I', STOP)
    put(verify.DATA_OFFSETS['_graphics_device'], '<I', DEVICE)
    for off, ptr in ((0x10, LOCATE), (0x38, SOLID), (0x3c, PATTERN)):
        put(DEVICE+off, '<I', ptr)
    for name, value in (('_drawing_color', color), ('_pixel_bit_offset', action),
                        ('_pattern_origin_x', origin_x), ('_pattern_origin_y', origin_y)):
        put(verify.DATA_OFFSETS[name], '<H', value & 0xffff)
    put(verify.DATA_OFFSETS['_fill_pattern_enabled'], '<B', enabled)
    cpu.mem_write(verify.DATA_OFFSETS['_fill_pattern'], bytes((0x81, 0x42, 0x24, 0x18, 0x55, 0xaa, 0xf0, 0x0f)))
    put(SCREEN, '<IH', 0x300000, 0x10)
    regs = ((r.UC_X86_REG_EAX, x), (r.UC_X86_REG_EDX, y), (r.UC_X86_REG_EBX, width),
            (r.UC_X86_REG_ECX, 0x12345678), (r.UC_X86_REG_ESI, 0x11223344),
            (r.UC_X86_REG_EDI, 0x55667788), (r.UC_X86_REG_EBP, 0x76543210),
            (r.UC_X86_REG_ESP, STACK))
    for reg, value in regs:
        cpu.reg_write(reg, value & 0xffffffff)
    calls = []

    def callback(machine, address, _size, _user):
        if address not in (LOCATE, SOLID, PATTERN):
            return
        args = tuple(machine.reg_read(reg) for reg in (r.UC_X86_REG_EAX, r.UC_X86_REG_EDX,
                     r.UC_X86_REG_ECX, r.UC_X86_REG_EBX))
        if address != LOCATE:
            args += (machine.reg_read(r.UC_X86_REG_ES), machine.reg_read(r.UC_X86_REG_EDI))
        calls.append((address, args))
        if address == LOCATE and mutate:
            put(verify.DATA_OFFSETS['_pixel_bit_offset'], '<H', (action + 3) & 0xffff)
            put(verify.DATA_OFFSETS['_drawing_color'], '<H', (color + 1) & 0xffff)
            put(SCREEN, '<IH', 0x300004, 0x10)
        sp = machine.reg_read(r.UC_X86_REG_ESP)
        ret = struct.unpack('<I', machine.mem_read(sp, 4))[0]
        machine.reg_write(r.UC_X86_REG_ESP, sp+4)
        machine.reg_write(r.UC_X86_REG_EIP, ret)

    def write(_cpu, _access, address, size, _value, _user):
        if not STACK-0x100 <= address < address+size <= STACK+4:
            raise ValueError(f'Unexpected graphics span write at {address:#x}')

    cpu.hook_add(UC_HOOK_CODE, callback)
    cpu.hook_add(UC_HOOK_MEM_WRITE, write)
    cpu.emu_start(start, STOP, count=2000)
    assert cpu.reg_read(r.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(r.UC_X86_REG_ESP) == STACK+4
    assert [cpu.reg_read(reg) for reg, _ in regs[3:7]] == [value for _, value in regs[3:7]]
    assert cpu.reg_read(r.UC_X86_REG_ES) == 0x10
    return calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')
    code = bind_object(args.object.read_bytes())
    cases = [(x, y, width, color, action, enabled, ox, oy, mutate)
             for x, y, ox, oy in ((0, 0, 0, 0), (13, 9, 2, 3), (-8, -9, 4, 7),
                                   (32767, -32768, -32768, 32767))
             for width in (-1, 0, 1, 80, 32767)
             for color, action in ((0, 0), (3, 2), (-1, -1)) for enabled in (0, 1) for mutate in (0, 1)]
    for case in cases:
        assert run(image, code, ORIGINAL, *case) == run(image, code, CANDIDATE, *case), case
    print(f'PASS: {len(cases)} bounded graphics-span cases')


if __name__ == '__main__':
    main()
