"""Compare CGA two-bit pixel addressing against the original in a bounded CPU fixture."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

ORIGINAL, CANDIDATE = 0x7015e, 0x100000
STACK, STOP = 0x500800, 0x3ff000
CONTEXT = '3c26a45e98ad783ef14a693ce3cc12e8d3d441894b72098499e5ee85ce68c8dc'
OUTPUTS = ('_pixel_bit_offset', '_pixel_selector', '_pixel_address', '_pixel_mask', '_pixel_color')


def bind_object(blob):
    segments, publics, names, _, fixes = verify.parsed_leaf_object(blob)
    if publics != ((1, 0, 'address_cga_two_bit_pixel_'),):
        raise ValueError('Unexpected CGA public')
    code = bytearray(segments[1]['data'])
    if hashlib.sha256(code).hexdigest() != CONTEXT:
        raise ValueError('CGA compiler context differs')
    for fix in fixes:
        if fix.segment != 1 or fix.width != 4 or fix.target[0] != 2 or fix.relative or fix.displacement:
            raise ValueError('Unexpected CGA relocation')
        code[fix.offset:fix.offset+4] = struct.pack('<I', verify.DATA_OFFSETS[names[fix.target[1]]])
    return bytes(code)


def run(image, code, start, x, y, color, offset, selector):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(CANDIDATE, code)
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    cpu.mem_write(verify.DATA_OFFSETS['_current_buffer_offset'], struct.pack('<I', offset))
    cpu.mem_write(verify.DATA_OFFSETS['_current_buffer_selector'], struct.pack('<H', selector))
    for name in OUTPUTS:
        cpu.mem_write(verify.DATA_OFFSETS[name], b'\xa5' * (4 if name == '_pixel_address' else 2))
    regs = ((r.UC_X86_REG_EAX, x), (r.UC_X86_REG_EDX, y), (r.UC_X86_REG_EBX, color),
            (r.UC_X86_REG_ECX, 0x12345678), (r.UC_X86_REG_ESI, 0x11223344),
            (r.UC_X86_REG_EDI, 0x55667788), (r.UC_X86_REG_EBP, 0x76543210),
            (r.UC_X86_REG_ESP, STACK))
    for reg, value in regs:
        cpu.reg_write(reg, value & 0xffffffff)
    allowed = [(verify.DATA_OFFSETS[name], 4 if name == '_pixel_address' else 2) for name in OUTPUTS]

    def check_write(_cpu, _access, address, size, _value, _user):
        if not (STACK-0x100 <= address and address+size <= STACK+4
                or any(a <= address and address+size <= a+n for a, n in allowed)):
            raise ValueError(f'Unexpected CGA write at {address:#x}')

    cpu.hook_add(UC_HOOK_MEM_WRITE, check_write)
    cpu.emu_start(start, STOP, count=1000)
    assert cpu.reg_read(r.UC_X86_REG_EIP) == STOP
    assert [cpu.reg_read(reg) for reg, _ in regs[2:7]] == [v & 0xffffffff for _, v in regs[2:7]]
    assert cpu.reg_read(r.UC_X86_REG_ESP) == STACK+4
    return tuple(bytes(cpu.mem_read(a, n)) for a, n in allowed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')
    code = bind_object(args.object.read_bytes())
    cases = [(x, y, color, offset, selector)
             for x in (-32768, -5, -1, 0, 1, 2, 3, 4, 159, 319, 32767)
             for y in (-3, -1, 0, 1, 2, 99, 199, 32767)
             for color, offset, selector in ((0, 0, 0x10), (3, 0xa0000, 0x20), (0xff, 0xfffffff0, 0x30))]
    for case in cases:
        assert run(image, code, ORIGINAL, *case) == run(image, code, CANDIDATE, *case), case
    print(f'PASS: {len(cases)} bounded CGA pixel cases')


if __name__ == '__main__':
    main()
