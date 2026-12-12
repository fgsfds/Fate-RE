"""Exercise both profiles' sound choices through the retained jumps to playback."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as x86

from actor_mode_five_sounds import placements, size
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

RANDOM, PLAY = 0x602d0, 0x34f79
STACK = 0x3ff000
AX, BX, CX, DX = (x86.UC_X86_REG_EAX, x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX, x86.UC_X86_REG_EDX)
SLOTS = ((31, 5), (56, 2), (84, 3), (70, 3))
PATHS = (
    ((0x2b8, 0x2e0, 0x308, 0x330), 0x362),
    ((0x415, 0x43d, 0x45f, 0x481), 0x4ad),
    ((0x569, 0x591, 0x5b3, 0x5d5), 0x601),
)
VALUES = (0, 1, 2, 3, 4, 5, 0x7fff, -7)


def exercise(body, base):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(base, body)
    calls = []

    def record(machine, address, length, data):
        if address == RANDOM:
            calls.append('random')
            machine.reg_write(AX, value & 0xffffffff)
        else:
            calls.append(tuple(machine.reg_read(reg) for reg in (AX, DX, BX, CX)))

    for routine in (RANDOM, PLAY):
        cpu.mem_write(routine, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, record, begin=routine, end=routine)
    for path, (offsets, end) in enumerate(PATHS):
        for slot, (offset, (first, count)) in enumerate(zip(offsets, SLOTS, strict=True)):
            for value in VALUES:
                index = 123 + slot * 11 + path
                x, y = 0xf0000040 + index, 0x11223344 - index
                cpu.mem_write(DS + 0x2040a0 + index * 44, pack('<II', x, y))
                for reg in (AX, BX, CX, DX, x86.UC_X86_REG_ESI):
                    cpu.reg_write(reg, 0xbaad0000 + reg)
                # Action choices after the first inherit the scaled byte offset.
                scaled = path != 0 and slot != 0
                di = 0xabcd0000 | (index + 1 if scaled else index)
                cpu.reg_write(x86.UC_X86_REG_EDI, di)
                if scaled:
                    cpu.reg_write(DX, index * 44)
                cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
                calls.clear()
                cpu.emu_start(base + offset, base + end, count=40)
                remainder = abs(value) % count
                expected = first + (-remainder if value < 0 else remainder)
                assert calls == ['random', (expected, x, y, 4)], (base, path, slot, value, calls)
                assert cpu.reg_read(x86.UC_X86_REG_EIP) == base + end
                assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK
                assert cpu.reg_read(x86.UC_X86_REG_EDI) == di


def check(exe, build):
    mapped = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}
    for base in (0x17784, 0x17da9):
        original = bytes(mapped[base:base + 1573])
        restored = bytearray(original)
        total = sites = 0
        for symbol, address, public, unit in placements():
            if not base <= address < base + 1573:
                continue
            blob = (build / (unit + '.obj')).read_bytes()
            raw, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)
            start = address + 0x25600
            assert len(raw) == size(public) and raw == exe[start:start + len(raw)]
            verify_leaf_relocations(raw, refs, pointers, address)
            body, _ = bind_leaf_details(blob, symbol, loaded, address=address, functions=FUNCTION_ADDRESSES)
            restored[address - base:address - base + len(body)] = body
            total += len(body)
            sites += len(refs)
        assert (total, sites) == (456, 24) and original == restored
        exercise(original, base)
        exercise(bytes(restored), base)
    print('PASS: 912 exact bytes, 48 LE sites, 192 sound choices on original and restored paths')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
