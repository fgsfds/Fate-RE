"""Compare the two legacy graphics BIOS queries at their exit boundary."""
import argparse
import hashlib
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def check(image, obj):
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    segments, publics, _, _, fixups = parsed_leaf_object(obj)
    code = bytes(segments[1]['data'])
    if (publics != ((1, 0, 'detect_legacy_video_bios_'),) or fixups
            or hashlib.sha256(code).hexdigest() != 'ea5154f5ca800626dcec1b6f29fe4550dc5c73ee479fcc2ab902b4988f2512b8'):
        raise ValueError('Unexpected legacy BIOS object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x730da, image[0x730da+0x25600:0x7311f+0x25600])
    cpu.mem_write(0x100000, code)
    calls = []
    first = second = stop = 0
    def interrupt(machine, number, _):
        if number != 0x10 or len(calls) >= 2:
            raise ValueError('Unexpected BIOS interrupt')
        service = machine.reg_read(r.UC_X86_REG_EAX) & 0xffff
        calls.append(service)
        if service == 0x6f00:
            machine.reg_write(r.UC_X86_REG_EBX, first)
        elif service == 0x5f00:
            machine.reg_write(r.UC_X86_REG_EAX, second)
        else:
            raise ValueError('Unexpected BIOS service')
    def exit_hook(machine, address, size, _):
        if address == stop:
            machine.emu_stop()
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.hook_add(UC_HOOK_CODE, exit_hook)
    cases = 0
    for first in (0, 0x5637, 0x5638, 0xffff):
        for second in (0, 0x5f, 0xff5f, 0x60):
            results = []
            for start in (0x730da, 0x100000):
                calls.clear()
                cpu.mem_write(0x301000, (0x110000).to_bytes(4, 'little'))
                cpu.reg_write(r.UC_X86_REG_ESP, 0x301000)
                stop = (0x73262 if first == 0x5637 or second & 0xff == 0x5f else 0x7311f) if start == 0x730da else 0x110000
                cpu.emu_start(start, 0x110001, count=200)
                if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
                    raise ValueError('Legacy BIOS query did not exit')
                result = (cpu.reg_read(r.UC_X86_REG_EAX) if stop == 0x73262 else 0) if start == 0x730da else cpu.reg_read(r.UC_X86_REG_EAX)
                results.append((result, tuple(calls)))
            if results[0] != results[1]:
                raise ValueError(f'Legacy BIOS queries differ for {first:#x}, {second:#x}')
            cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} legacy BIOS cases')
