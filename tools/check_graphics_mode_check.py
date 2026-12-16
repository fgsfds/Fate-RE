"""Compare repeated graphics mode checks with modeled BIOS results."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object

# Original entry and conditional branch after the BIOS mode comparison.
PLACEMENTS = ((0x708d3, 0x708fe), (0x70915, 0x70940),
              (0x7096a, 0x70993), (0x709e2, 0x70a0b),
              (0x70a3c, 0x70a65), (0x70ab3, 0x70ade))


def check(image, obj):
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    segments, publics, _, _, fixups = parsed_leaf_object(obj)
    code = bytes(segments[1]['data'])
    if (publics != ((1, 0, 'check_extended_mode_'),) or fixups
            or hashlib.sha256(code).hexdigest() != 'c2a7bca5028b7bdefc17e53fa2c34393034b408f80cf901305802fc4b0d4ed9c'):
        raise ValueError('Unexpected mode-check object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x70744, image[0x70744+0x25600:0x70b0e+0x25600])
    cpu.mem_write(0x100000, code)
    registers = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX)
    calls, responses = [], []
    stop = 0
    def interrupt(machine, number, _):
        if number != 0x10 or len(calls) >= len(responses):
            raise ValueError('Unexpected BIOS call')
        calls.append(tuple(machine.reg_read(reg) for reg in registers))
        eax = machine.reg_read(r.UC_X86_REG_EAX)
        machine.reg_write(r.UC_X86_REG_EAX, (eax & 0xffff0000) | responses[len(calls)-1])
    def stop_at_branch(machine, address, size, _):
        if address == stop:
            machine.emu_stop()
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.hook_add(UC_HOOK_CODE, stop_at_branch)
    cases = 0
    for entry, branch in PLACEMENTS:
        for mode in (0, 3, 0x13, 0x7f, 0x80, 0x104, 0x8000, 0xffff):
            for reported in (0, 0x83, 0xff, 0xab13):
                results = []
                for start, stop in ((entry, branch), (0x100000, 0x110000)):
                    calls.clear()
                    responses[:] = (0x1234, reported)
                    cpu.mem_write(0x301000, struct.pack('<I', 0x110000))
                    cpu.reg_write(r.UC_X86_REG_ESP, 0x301000)
                    cpu.reg_write(r.UC_X86_REG_ESI, mode)
                    cpu.reg_write(r.UC_X86_REG_EDX, mode)
                    cpu.emu_start(start, 0x110001, count=200)
                    if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
                        raise ValueError('Mode check did not reach its exit')
                    equal = (bool(cpu.reg_read(r.UC_X86_REG_EFLAGS) & 0x40)
                             if start == entry else cpu.reg_read(r.UC_X86_REG_EAX) == 1)
                    results.append((equal, tuple(calls)))
                if results[0] != results[1]:
                    raise ValueError(f'Mode check differs at {entry:#x}, {mode:#x}, {reported:#x}')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} mode checks')
