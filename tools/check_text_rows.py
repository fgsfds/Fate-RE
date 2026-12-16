"""Compare text-row movement in a flat protected-mode segment fixture."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

STACK, STOP, BASE, GDT = 0x500800, 0x3ff000, 0x100000, 0x400000
CONTEXT = '3d134f0f9a259f612288dc9aaf4abd36efce8bc796b88d7f4d4be7e64525a08a'


def bind_object(blob, *, frame=False):
    segments, publics, names, _, fixups = verify.parsed_leaf_object(blob)
    public = 'move_text_rows_frame_' if frame else 'move_text_rows_'
    expected = '2c67cbd5187fb4448f75f8ea5dcd79b4a3b112157cc59938fffefa8f3b075bb7' if frame else CONTEXT
    if publics != ((1, 0, public),):
        raise ValueError('Unexpected text-row public layout')
    code = bytearray(segments[1]['data'])
    if hashlib.sha256(code).hexdigest() != expected:
        raise ValueError('Text-row compiler context differs')
    for fix in fixups:
        if fix.segment != 1 or fix.target[0] != 2 or fix.relative:
            raise ValueError('Unexpected text-row relocation')
        code[fix.offset:fix.offset+4] = struct.pack('<I', verify.DATA_OFFSETS[names[fix.target[1]]])
    return bytes(code)


def run(image, code, start, case):
    mode, page, columns, source, destination, step, count, first, last = case
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(BASE, code)
    cpu.mem_write(GDT+16, bytes.fromhex('ffff00000093cf00'))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x1f, 0))
    for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS):
        cpu.reg_write(reg, 0x10)

    def put(name, fmt, value):
        cpu.mem_write(verify.DATA_OFFSETS[name], struct.pack(fmt, value))

    for name, value in (('_video_mode', mode), ('_active_text_page', page), ('_text_columns', columns)):
        put(name, '<H', value)
    for name in ('_mono_text_selector', '_color_text_selector', '_bios_data_selector'):
        put(name, '<H', 0x10)
    for name, value in (('_mono_text_offset', 0x300000), ('_color_text_offset', 0x310000),
                        ('_bios_data_offset', 0x320000)):
        put(name, '<I', value)
    cpu.mem_write(0x32004c, struct.pack('<H', columns * 25 * 2))
    cpu.mem_write(0x300000, bytes(range(256)) * 1024)
    cpu.mem_write(0x340000, bytes(reversed(range(256))) * 1024)
    cpu.mem_write(STACK, struct.pack('<III', STOP, first, last))
    registers = ((r.UC_X86_REG_EAX, source), (r.UC_X86_REG_EDX, destination),
                 (r.UC_X86_REG_EBX, step), (r.UC_X86_REG_ECX, count),
                 (r.UC_X86_REG_ESI, 0x12345678), (r.UC_X86_REG_EDI, 0x76543210),
                 (r.UC_X86_REG_EBP, 0x11223344), (r.UC_X86_REG_ESP, STACK))
    for reg, value in registers:
        cpu.reg_write(reg, value & 0xffffffff)

    def check_write(_cpu, _access, address, size, _value, _user):
        if not (0x300000 <= address and address + size <= 0x320000
                or STACK - 0x1000 <= address and address + size <= STACK + 12):
            raise ValueError(f'Unexpected text-row write at {address:#x}')

    cpu.hook_add(UC_HOOK_MEM_WRITE, check_write)
    cpu.emu_start(start, STOP, count=100000)
    assert cpu.reg_read(r.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(r.UC_X86_REG_ESP) == STACK + 12
    assert [cpu.reg_read(reg) for reg, _ in registers[4:7]] == [value for _, value in registers[4:7]]
    assert all(cpu.reg_read(reg) == 0x10 for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS))
    return bytes(cpu.mem_read(0x300000, 0x80000)), cpu.reg_read(r.UC_X86_REG_ES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('--frame', action='store_true', help='Check the alternate entry-frame draft')
    parser.add_argument('--frame-object', type=Path, help='Also check an alternate entry-frame object')
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')
    code = bind_object(args.object.read_bytes(), frame=args.frame)
    candidates = [code]
    if args.frame_object:
        candidates.append(bind_object(args.frame_object.read_bytes(), frame=True))
    cases = [(mode, page, columns, source, destination, step, count, first, last)
             for mode, page, columns in ((7, 0, 80), (3, 1, 80), (3, 2, 40))
             for source, destination, step, count in ((2, 3, 1, 3), (6, 5, -1, 3),
                                                       (0, 1, 1, 0), (5, 2, 2, 2))
             for first, last in ((0, 0), (1, 7), (0, columns-1))]
    for case in cases:
        expected = run(image, code, 0x6f8c7, case)
        for candidate in candidates:
            assert expected == run(image, candidate, BASE, case), case
    print(f'PASS: {len(cases)} segmented text-row cases, {len(candidates)} drafts')


if __name__ == '__main__':
    main()
