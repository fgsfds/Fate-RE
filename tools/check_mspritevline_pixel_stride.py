"""Exercise the compiler-owned masked-column pixel/stride code."""
import argparse
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
)
from verify_c_leaf import parsed_leaf_object

CODE = 0x00100000
STOP = 0x00200000
STACK = 0x00700000
PALETTE = 0x00300000
DESTINATION = 0x00400000
SENTINELS = {
    UC_X86_REG_EBX: 0x11223344,
    UC_X86_REG_ECX: 0x55667788,
    UC_X86_REG_EDX: 0x99aabbcc,
    UC_X86_REG_ESI: 0xddeeff00,
    UC_X86_REG_EBP: 0x12345678,
}


def code_public(obj_path):
    segments, publics, _, _, _ = parsed_leaf_object(Path(obj_path).read_bytes())
    found = [(segment, offset) for segment, offset, name in publics
             if name == 'mspritevline_pixel_stride_']
    if len(found) != 1:
        raise ValueError('expected one mspritevline_pixel_stride_ compiler public')
    segment, offset = found[0]
    code_segment = segments[segment]['data']
    end = min((at for seg, at, _ in publics if seg == segment and at > offset),
              default=len(code_segment))
    return code_segment[offset:end]


def run_one(code, texel, palette_value, pitch):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    # Simulate msetupspritevline and setvlinebpl live writes.
    patched = bytearray(code)
    patched[6:10] = struct.pack('<I', PALETTE)
    patched[14:18] = struct.pack('<I', pitch)
    machine.mem_write(CODE, bytes(patched))
    machine.mem_map(STOP, 0x1000)
    machine.mem_map(STACK, 0x1000)
    machine.mem_map(PALETTE, 0x1000)
    machine.mem_map(DESTINATION, 0x1000)
    machine.mem_write(PALETTE, bytes((i * 37 + 11) & 0xff for i in range(256)))
    machine.mem_write(PALETTE + texel, bytes((palette_value,)))
    machine.mem_write(DESTINATION, b'\x5a')
    esp = STACK + 0xffc
    machine.mem_write(esp, struct.pack('<I', STOP))
    machine.reg_write(UC_X86_REG_ESP, esp)
    eax = texel
    machine.reg_write(UC_X86_REG_EAX, eax)
    machine.reg_write(UC_X86_REG_EDI, DESTINATION)
    for register, value in SENTINELS.items():
        machine.reg_write(register, value)
    reads = []
    machine.hook_add(UC_HOOK_MEM_READ,
                     lambda uc, access, address, size, value, user:
                     reads.append(address) if PALETTE <= address < PALETTE + 256 else None)
    machine.emu_start(CODE, STOP, count=32)
    output = machine.mem_read(DESTINATION, 1)[0]
    expected_output = palette_value if texel != 0xff else 0x5a
    if output != expected_output:
        raise AssertionError(f'texel {texel:#04x}: output {output:#04x}, expected {expected_output:#04x}')
    expected_reads = [] if texel == 0xff else [PALETTE + texel]
    if reads != expected_reads:
        raise AssertionError(f'texel {texel:#04x}: reads {reads!r}, expected {expected_reads!r}')
    if machine.reg_read(UC_X86_REG_EAX) != ((eax & 0xffffff00) | (palette_value if texel != 0xff else texel)):
        raise AssertionError(f'texel {texel:#04x}: EAX upper/low byte differs')
    if machine.reg_read(UC_X86_REG_EDI) != DESTINATION + pitch:
        raise AssertionError(f'texel {texel:#04x}: destination pitch differs')
    if machine.reg_read(UC_X86_REG_ESP) != esp + 4:
        raise AssertionError(f'texel {texel:#04x}: stack is unbalanced')
    for register, value in SENTINELS.items():
        if machine.reg_read(register) != value:
            raise AssertionError(f'texel {texel:#04x}: register {register} changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    if not args.executable.is_file():
        raise SystemExit(f'missing validated executable: {args.executable}')
    code = code_public(args.object)
    if len(code) != 19:
        raise ValueError(f'expected 18-byte slice plus RET, found {len(code)} bytes')
    for texel in range(256):
        for pitch in (1, 7, 320):
            run_one(code, texel, (texel * 13 + 29) & 0xff, pitch)
    print('PASS: 768 texel/pitch cases; transparent read skipped; palette store, stride, and ABI verified')


if __name__ == '__main__':
    main()
