"""Compare the compiled CRTC bank selector with the pinned DOS code."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_INSN
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.executable.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, _, externals, _, fixups = parsed_leaf_object(args.object.read_bytes())
    code = bytearray(segments[1]['data'])
    addresses = {'_current_graphics_bank': 0x289249, '_graphics_bank_shift': 0x289248}
    for fix in fixups:
        if fix.width != 4 or fix.relative or fix.target[0] != 2:
            raise ValueError('Unexpected compiler fixup')
        struct.pack_into('<I', code, fix.offset, addresses[externals[fix.target[1]]])
    original = image[0x9804d:0x98080]
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, 0x400000)
    machine.mem_write(0x100000, bytes(code))
    machine.mem_write(0x110000, original)
    events = []

    def read_port(uc, port, size, _):
        events.append(('in', port, size))
        return 0xa5

    def write_port(uc, port, size, value, _):
        events.append(('out', port, size, value))

    machine.hook_add(UC_HOOK_INSN, read_port, None, 1, 0, r.UC_X86_INS_IN)
    machine.hook_add(UC_HOOK_INSN, write_port, None, 1, 0, r.UC_X86_INS_OUT)
    cases = 0
    for bank in range(256):
        for previous in (bank, bank ^ 1, 0xff):
            for shift in (0, 1, 16, 255):
                def run(entry):
                    events.clear()
                    machine.mem_write(0x289248, bytes([shift, previous]))
                    machine.mem_write(0x3f0000, struct.pack('<I', 0x120000))
                    machine.reg_write(r.UC_X86_REG_ESP, 0x3f0000)
                    machine.reg_write(r.UC_X86_REG_EAX, 0x73120000 | bank)
                    machine.reg_write(r.UC_X86_REG_EDX, 0x12345678)
                    machine.emu_start(entry, 0x120000, count=100)
                    return bytes(machine.mem_read(0x289248, 2)), tuple(events)
                a, b = run(0x100000), run(0x110000)
                if a != b:
                    raise ValueError(f'Bank selector mismatch: {bank}, {previous}, {shift}: {a} != {b}')
                cases += 1
    print(f'PASS: {cases} CRTC bank selector comparisons')


if __name__ == '__main__':
    main()
