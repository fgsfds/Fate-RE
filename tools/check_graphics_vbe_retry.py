"""Compare VBE retry paths with modeled BIOS responses."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def check(image, obj):
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    segments, publics, names, _, fixups = parsed_leaf_object(obj)
    code = bytearray(segments[1]['data'])
    if publics != ((1, 0, 'set_vbe_mode_retry_'),):
        raise ValueError('Unexpected VBE public')
    if hashlib.sha256(code).hexdigest() != 'ba8e3a9330c17b6c90b83ca040df60a8de05c5624cea920539cc2fba11898922':
        raise ValueError('Unexpected VBE code')
    for fix in fixups:
        if fix.relative or fix.width != 4 or names[fix.target[1]] != '_graphics_bank_shift':
            raise ValueError('Unexpected VBE relocation')
        code[fix.offset:fix.offset+4] = struct.pack('<I', 0x289248)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x70744, image[0x70744+0x25600:0x70b0e+0x25600])
    cpu.mem_write(0x100000, bytes(code))
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX)
    calls, answers = [], []
    def interrupt(machine, number, _):
        if number != 0x10 or len(calls) >= len(answers):
            raise ValueError('Unexpected BIOS call')
        calls.append(tuple(machine.reg_read(reg) for reg in registers))
        eax = machine.reg_read(r.UC_X86_REG_EAX)
        machine.reg_write(r.UC_X86_REG_EAX, (eax & 0xffff0000) | answers[len(calls)-1])
    def stop_at_exit(machine, address, size, _):
        if address in (0x70804, 0x70afa, 0x110000):
            machine.emu_stop()
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.hook_add(UC_HOOK_CODE, stop_at_exit)
    cases = 0
    for mode in (0, 0x13, 0x101, 0x104, 0x105, 0x3fff):
        for responses in ((0x4f,), (0x14f, 0x4f), (0x14f, 0x14f)):
            results = []
            for start in (0x7099e, 0x100000):
                calls.clear()
                answers[:] = responses
                cpu.mem_write(0x289248, b'\xa5')
                cpu.mem_write(0x301000, struct.pack('<I', 0x110000))
                cpu.reg_write(r.UC_X86_REG_ESP, 0x301000)
                cpu.reg_write(r.UC_X86_REG_EBP, 0x300000)
                cpu.reg_write(r.UC_X86_REG_ESI, mode)
                cpu.reg_write(r.UC_X86_REG_EDX, mode)
                cpu.emu_start(start, 0x110001, count=1000)
                end = cpu.reg_read(r.UC_X86_REG_EIP)
                if start == 0x7099e:
                    if end not in (0x70804, 0x70afa):
                        raise ValueError('Original did not reach an exit')
                    success = end == 0x70afa
                else:
                    if end != 0x110000:
                        raise ValueError('Candidate did not return')
                    success = cpu.reg_read(r.UC_X86_REG_EAX) == 1
                results.append((success, bytes(cpu.mem_read(0x289248, 1)), tuple(calls)))
            if results[0] != results[1]:
                raise ValueError(f'VBE retry differs for {mode:#x}, {responses}')
            cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} VBE cases')
