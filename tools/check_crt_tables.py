"""Test packed runtime table traversal, callback priorities and completed flags."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as x86

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, bind_leaf_details, verify_leaf_relocations

STACK, STOP, STUB = 0x3ff000, 0x3fff00, 0x380000
SAVED = (x86.UC_X86_REG_EBX, x86.UC_X86_REG_ESI, x86.UC_X86_REG_EDI)


def exercise(code, start, final, priorities, lower, upper, done=(), missing=()):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x1000, pack('<QQQQ', 0, 0x00cf9a000000ffff, 0x00cf92000000ffff, 0x00cf92000000ffff))
    cpu.reg_write(x86.UC_X86_REG_GDTR, (0, 0x1000, 31, 0))
    cpu.reg_write(x86.UC_X86_REG_DS, 0x10)
    cpu.reg_write(x86.UC_X86_REG_SS, 0x10)
    cpu.reg_write(x86.UC_X86_REG_ES, 0x18)
    cpu.mem_write(start, code)
    table = DS + (0x199d8 if final else 0x199b4)
    assert len(priorities) == (2 if final else 6)

    def records(processed):
        return b''.join(pack('<BBI', 2 if i in processed else 0, level,
                             0 if i in missing else STUB + i)
                        for i, level in enumerate(priorities))

    eligible = [i for i, level in enumerate(priorities)
                if i not in done and (level >= lower if final else level <= upper)]
    eligible.sort(key=lambda i: (-priorities[i] if final else priorities[i], -i))
    expected = [i for i in eligible if i not in missing and priorities[i] <= upper]
    calls = []

    def on_call(machine, address, size, data):
        assert machine.reg_read(x86.UC_X86_REG_ES) == 0x10
        calls.append(address - STUB)
        machine.reg_write(x86.UC_X86_REG_EDX, 0xdeadbeef)

    guard = b'\xa5' * 8
    cpu.mem_write(table - 8, guard + records(done) + guard)
    cpu.mem_write(STUB, b'\xc3' * 6)
    cpu.hook_add(UC_HOOK_CODE, on_call, begin=STUB, end=STUB + 5)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    cpu.reg_write(x86.UC_X86_REG_EAX, lower if final else upper)
    cpu.reg_write(x86.UC_X86_REG_EDX, upper if final else 0xabcd)
    for reg in SAVED:
        cpu.reg_write(reg, 0x1000000 + reg)
    cpu.emu_start(start, STOP, count=3000)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(x86.UC_X86_REG_ES) == 0x18
    assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
    for reg in SAVED:
        assert cpu.reg_read(reg) == 0x1000000 + reg
    assert calls == expected, (calls, expected)
    assert cpu.mem_read(table - 8, len(priorities)*6 + 16) == guard + records(set(done) | set(eligible)) + guard


def check(exe, obj, final):
    name, offset, size = ('__FiniRtns', 0x889c5, 79) if final else ('__InitRtns', 0x8897a, 75)
    start = offset - 0x25600

    def bind(data):
        return bind_leaf_details(obj, name, data, address=start)

    raw, bindings = bind(DATA_OFFSETS)
    assert raw == exe[offset:offset + size] and len(bindings) == 2
    verify_leaf_relocations(raw, bindings, read_le_fixups(exe)['pointers'], start)
    loaded, _ = bind({k: v + DS for k, v in DATA_OFFSETS.items()})
    for code in (bytes(image(exe)[start:start + size]), loaded):
        if final:
            for levels in ((0, 255), (8, 8), (20, 5), (5, 20)):
                for low, high in ((0, 255), (5, 8), (8, 8), (21, 128)):
                    exercise(code, start, True, levels, low, high)
            exercise(code, start, True, (7, 9), 0, 255, done=(1,))
            exercise(code, start, True, (7, 9), 0, 255, missing=(0,))
        else:
            for high in (0, 7, 8, 255):
                exercise(code, start, False, (8, 1, 8, 0, 255, 7), 0, high)
                exercise(code, start, False, (7, 0, 5, 7, 4, 8), 0, high, done=(2,), missing=(3,))
    print(f'PASS: {name}, {size} exact bytes and 2 LE sites')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('objects', type=Path)
    args = parser.parse_args()
    for final, file in enumerate(('crtinit.obj', 'crtfinal.obj')):
        check(args.exe.read_bytes(), (args.objects / file).read_bytes(), final)
