"""Compare the adapter override entry and its BIOS fallback boundary."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def check(image, obj):
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    segments, publics, names, _, fixups = parsed_leaf_object(obj)
    code = bytearray(segments[1]['data'])
    if (publics != ((1, 0, 'probe_video_adapter_override_'),)
            or hashlib.sha256(code).hexdigest() != 'cd359df5f1b5e2e34400c8af332176d0df30a0cd37fb99dc04f16e7eb07fea25'):
        raise ValueError('Unexpected override object')
    for fix in fixups:
        name = names[fix.target[1]]
        if fix.width != 4 or name != ('detect_video_adapter_' if fix.relative else '_video_adapter_override'):
            raise ValueError('Unexpected override relocation')
        value = 0x72ef1 - (0x100000 + fix.offset + 4) if fix.relative else 0x289236
        code[fix.offset:fix.offset+4] = struct.pack('<I', value & 0xffffffff)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x72edc, image[0x72edc+0x25600:0x72ef1+0x25600])
    cpu.mem_write(0x100000, bytes(code))
    stop = 0
    def hook(machine, address, size, _):
        if address == stop:
            machine.emu_stop()
    cpu.hook_add(UC_HOOK_CODE, hook)
    for override in (0, 1, 2, 0x7fff, 0x8000, 0xffff):
        results = []
        for start in (0x72edc, 0x100000):
            stop = (0x72ef1 if not override else 0x73262) if start == 0x72edc else (
                0x72ef1 if not override else 0x110000)
            cpu.mem_write(0x289236, struct.pack('<H', override))
            cpu.mem_write(0x301000, struct.pack('<I', 0x110000))
            cpu.reg_write(r.UC_X86_REG_ESP, 0x301000)
            cpu.reg_write(r.UC_X86_REG_EAX, 0x12345678)
            cpu.emu_start(start, 0x110001, count=100)
            if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
                raise ValueError('Override did not reach its exit')
            results.append((stop == 0x72ef1, cpu.reg_read(r.UC_X86_REG_EAX) & 0xffff))
        if results[0] != results[1]:
            raise ValueError(f'Override differs for {override:#x}')
    return 6


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} override cases')
