"""Exercise the compiler-owned opaque sprite pixel and stride code."""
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
PALETTE = 0x00300000
DESTINATION = 0x00400000
STACK = 0x00700000
EXPECTED = bytes((0x8a, 0x80, 0x88, 0x88, 0x88, 0x88,
                  0x88, 0x07, 0x81, 0xc7, 0x40, 0x01, 0x00, 0x00))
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
             if name == 'spritevline_pixel_stride_']
    if len(found) != 1:
        raise ValueError('expected one spritevline_pixel_stride_ compiler public')
    segment, offset = found[0]
    code_segment = segments[segment]['data']
    end = min((at for seg, at, _ in publics if seg == segment and at > offset),
              default=len(code_segment))
    return code_segment[offset:end]


def run_one(code, texel, palette_value, pitch):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    eax = 0xa5c30000 | texel
    patched = bytearray(code)
    patched[2:6] = struct.pack('<I', (PALETTE - (eax & 0xffffff00)) & 0xffffffff)
    patched[10:14] = struct.pack('<I', pitch)
    machine.mem_write(CODE, bytes(patched))
    machine.mem_map(STOP, 0x1000)
    machine.mem_map(STACK, 0x1000)
    machine.mem_map(PALETTE, 0x1000)
    machine.mem_map(DESTINATION, 0x1000)
    machine.mem_write(PALETTE + texel, bytes((palette_value,)))
    machine.mem_write(DESTINATION, b'\x5a')
    esp = STACK + 0xffc
    machine.mem_write(esp, struct.pack('<I', STOP))
    machine.reg_write(UC_X86_REG_ESP, esp)
    machine.reg_write(UC_X86_REG_EAX, eax)
    machine.reg_write(UC_X86_REG_EDI, DESTINATION)
    for register, value in SENTINELS.items():
        machine.reg_write(register, value)
    reads = []
    machine.hook_add(UC_HOOK_MEM_READ,
                     lambda uc, access, address, size, value, user:
                     reads.append(address) if PALETTE <= address < PALETTE + 256 else None)
    try:
        machine.emu_start(CODE, STOP, count=16)
    except Exception as error:
        immediate = struct.unpack('<I', patched[2:6])[0]
        raise RuntimeError(f'texel {texel:#04x}, pitch {pitch}, EAX {eax:#010x}, immediate {immediate:#010x}') from error
    if machine.mem_read(DESTINATION, 1)[0] != palette_value:
        raise AssertionError(f'texel {texel:#04x}: palette store differs')
    if reads != [PALETTE + texel]:
        raise AssertionError(f'texel {texel:#04x}: palette reads {reads!r}')
    if machine.reg_read(UC_X86_REG_EAX) != ((eax & 0xffffff00) | palette_value):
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
    if code != EXPECTED + b'\xc3':
        raise AssertionError(f'compiler slice differs: {code.hex(" ")}')
    for texel in range(256):
        for pitch in (1, 7, 320):
            run_one(code, texel, (texel * 13 + 29) & 0xff, pitch)
    print('PASS: exact 14-byte code; 768 opaque texel/pitch cases and ABI verified')


if __name__ == '__main__':
    main()
