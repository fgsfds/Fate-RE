"""Compare DOS break adjustment with modeled DOS and DPMI services."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def check(image, obj):
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, _, externals, _, fixups = parsed_leaf_object(obj)
    original = bytearray(image[0x90569:0x90569 + 191])
    compiled = bytearray(segments[1]['data'])
    symbols = {'_dos_extender_type': 0x1449a, '_extender_subtype': 0x1449b,
               '_memory_limit': 0x1446c, 'get_errno_address_': 0x120000,
               'resize_data_segment_': 0x120010}
    for fix in fixups:
        if fix.segment != 1 or fix.width != 4 or fix.target[0] != 2:
            raise ValueError('Unexpected object fixup')
        value = symbols[externals[fix.target[1]]]
        if fix.relative:
            value -= 0x110000 + fix.offset + 4
        struct.pack_into('<I', compiled, fix.offset, value & 0xffffffff)
    for operand, target in ((0x78, 0x120000), (0x85, 0x120000), (0xb5, 0x120010)):
        struct.pack_into('<I', original, operand, (target - 0x100000 - operand - 4) & 0xffffffff)

    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX,
                 r.UC_X86_REG_EDX, r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)

    def run(code, address, extender, subtype, increment, fail):
        cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(0, 0x300000)
        cpu.mem_write(address, bytes(code))
        cpu.mem_write(0x120000, b'\xc3')
        cpu.mem_write(0x120010, b'\xc3')
        cpu.mem_write(0x1449a, bytes((extender, subtype)))
        cpu.mem_write(0x1446c, struct.pack('<I', 0x220000))
        cpu.mem_write(0x2f0000, struct.pack('<I', 0x130000))
        for reg, value in zip(registers, (increment & 0xffffffff, 0x11223344, 0x55667788,
                                         0x99aabbcc, 0x12345678, 0x87654321, 0xabcdef01)):
            cpu.reg_write(reg, value)
        cpu.reg_write(r.UC_X86_REG_ESP, 0x2f0000)
        cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
        events = []

        def instruction(machine, pc, size, _):
            if pc == 0x120000:
                events.append(('errno',))
                machine.reg_write(r.UC_X86_REG_EAX, 0x180000)
            elif pc == 0x120010:
                requested = machine.reg_read(r.UC_X86_REG_EAX)
                events.append(('resize', requested))
                old = bytes(machine.mem_read(0x1446c, 4))
                machine.mem_write(0x1446c, struct.pack('<I', requested))
                machine.reg_write(r.UC_X86_REG_EAX, struct.unpack('<I', old)[0])
            elif size == 3 and bytes(machine.mem_read(pc, 3)) == b'\x0f\x03\xc0':
                machine.reg_write(r.UC_X86_REG_EAX, 0x223ffff)
                machine.reg_write(r.UC_X86_REG_EIP, pc + 3)

        def interrupt(machine, number, _):
            flags = machine.reg_read(r.UC_X86_REG_EFLAGS)
            if number == 0x31:
                events.append(('dpmi', machine.reg_read(r.UC_X86_REG_EBX) & 0xffff,
                               machine.reg_read(r.UC_X86_REG_ECX) & 0xffff))
                if not fail:
                    for reg, value in ((r.UC_X86_REG_EBX, 0x19), (r.UC_X86_REG_ECX, 0),
                                       (r.UC_X86_REG_ESI, 0x3344), (r.UC_X86_REG_EDI, 0x1122)):
                        machine.reg_write(reg, value)
            elif number == 0x21:
                events.append(('dos', machine.reg_read(r.UC_X86_REG_EBX)))
                machine.reg_write(r.UC_X86_REG_EAX, 8 if fail else 0x190000)
            else:
                raise ValueError(f'Unexpected interrupt {number:#x}')
            machine.reg_write(r.UC_X86_REG_EFLAGS, (flags & ~1) | int(fail))

        cpu.hook_add(UC_HOOK_CODE, instruction)
        cpu.hook_add(UC_HOOK_INTR, interrupt)
        cpu.emu_start(address, 0x130000, count=1000)
        if cpu.reg_read(r.UC_X86_REG_EIP) != 0x130000:
            raise ValueError('Break adjustment did not return')
        return (tuple(cpu.reg_read(reg) for reg in registers), events,
                bytes(cpu.mem_read(0x1446c, 4)), bytes(cpu.mem_read(0x180000, 4)),
                bytes(cpu.mem_read(0x190000, 4)))

    cases = 0
    for extender in range(11):
        for subtype in (0, 1):
            for increment in (-2147483648, -4097, -1, 0, 1, 4095, 4096, 65535,
                              65536, 0x7ffff000, 0x7fffffff):
                for fail in (False, True):
                    a = run(original, 0x100000, extender, subtype, increment, fail)
                    b = run(compiled, 0x110000, extender, subtype, increment, fail)
                    if a != b:
                        raise ValueError(f'Mismatch {extender=}, {subtype=}, {increment=}, {fail=}: {a} != {b}')
                    cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} break adjustment comparisons')
