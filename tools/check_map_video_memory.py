"""Verify the framebuffer selector and each DPMI service on the original and C objects."""
import argparse
from collections import Counter
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as x86

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, STACK, STOP = 0x43b71, 411, 0x3f0000, 0x3ff000
INT386, PRINTF, EXIT = (FUNCTION_ADDRESSES[name] for name in ('int386_', 'printf_', 'exit_'))
MAPPED = DS + DATA_OFFSETS['_mapped_video_base']
ERROR = {0: 'allocate', 0x800: 'linear', 7: 'base', 8: 'limit'}
SERVICES = (0, 9, 0x800, 7, 8)
SAVED = (x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX, x86.UC_X86_REG_ESI,
         x86.UC_X86_REG_EDI, x86.UC_X86_REG_EBP)


def machine_for(body, entry):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x1000, pack('<4Q', 0, 0x00cf9a000000ffff, 0x00cf92000000ffff, 0x00cf92000000ffff))
    cpu.reg_write(x86.UC_X86_REG_GDTR, (0, 0x1000, 31, 0))
    cpu.reg_write(x86.UC_X86_REG_DS, 0x10)
    cpu.reg_write(x86.UC_X86_REG_SS, 0x10)
    cpu.reg_write(x86.UC_X86_REG_ES, 0x10)
    cpu.mem_write(entry, body)
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xa5' * 16)
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    return cpu


def exercise(body, entry, visited, physical, linear, selector, fail):
    cpu = machine_for(body, entry)
    cpu.mem_write(MAPPED - 4, b'\xa5' * 12)
    cpu.reg_write(x86.UC_X86_REG_EAX, physical)
    for n, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0x77770000 + n)
    calls, errors = [], []
    # Allocation returns a selector. Setting access rights (service 9)
    # has no carry check in the demo, unlike the other four operations.
    stops = fail in ERROR
    expected = SERVICES[:SERVICES.index(fail) + 1] if stops else SERVICES

    def step(machine, pc, size, data):
        if entry <= pc < entry + SIZE:
            visited.add(pc - entry)
            return
        reg = machine.reg_read
        sp = reg(x86.UC_X86_REG_ESP)
        assert reg(x86.UC_X86_REG_ES) == reg(x86.UC_X86_REG_DS) == 0x10
        assert not reg(x86.UC_X86_REG_EFLAGS) & 0x400
        if pc == PRINTF:
            assert stops and not errors
            text, = unpack('<I', machine.mem_read(sp + 4, 4))
            assert text == DS + DATA_OFFSETS['_map_video_' + ERROR[fail] + '_error']
            errors.append(text)
            return
        if pc == EXIT:
            assert errors and reg(x86.UC_X86_REG_EAX) == 0
            machine.emu_stop()
            return
        assert pc == INT386 and reg(x86.UC_X86_REG_EAX) == 0x31
        packet = reg(x86.UC_X86_REG_EBX)
        assert packet == reg(x86.UC_X86_REG_EDX) == sp + 4 == STACK - 16 - 28
        ax, bx, cx, dx, si, di, _ = (n & 0xffff for n in unpack('<7I', machine.mem_read(packet, 28)))
        assert ax == expected[len(calls)]
        calls.append(ax)
        if ax == 0:
            assert cx == 1
            machine.mem_write(packet, pack('<I', 0xcccc0000 | selector))
        elif ax == 9:
            assert (bx, cx) == (selector, 0x8092)
        elif ax == 0x800:
            assert bx << 16 | cx == physical and si << 16 | di == 0x3fffff
            machine.mem_write(packet + 4, pack('<II', 0xabcd0000 | (linear >> 16),
                                                0x12340000 | (linear & 0xffff)))
        elif ax == 7:
            assert bx == selector and cx << 16 | dx == linear
            assert machine.mem_read(MAPPED, 4) == pack('<I', linear)
        else:
            assert (bx, cx, dx) == (selector, 0x3f, 0xffff)
        machine.mem_write(packet + 24, pack('<I', int(ax == fail)))
        for name in (x86.UC_X86_REG_EAX, x86.UC_X86_REG_EBX, x86.UC_X86_REG_EDX):
            machine.reg_write(name, 0xdead1234)
        machine.reg_write(x86.UC_X86_REG_ES, 0x18)
        machine.reg_write(x86.UC_X86_REG_EFLAGS, reg(x86.UC_X86_REG_EFLAGS) | 0x400)

    for pc in (INT386, PRINTF, EXIT):
        cpu.mem_write(pc, b'\xc3')
    cpu.hook_add(UC_HOOK_CODE, step)
    cpu.emu_start(entry, STOP, count=512)
    assert tuple(calls) == expected and len(errors) == int(stops)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == (EXIT if stops else STOP)
    assert cpu.mem_read(STACK + 4, 16) == b'\xa5' * 16
    stored = linear if 7 in expected else 0xa5a5a5a5
    assert cpu.mem_read(MAPPED - 4, 12) == pack('<3I', 0xa5a5a5a5, stored, 0xa5a5a5a5)
    if not stops:
        assert cpu.reg_read(x86.UC_X86_REG_ES) == 0x10
        assert not cpu.reg_read(x86.UC_X86_REG_EFLAGS) & 0x400
        assert cpu.reg_read(x86.UC_X86_REG_EDX) == selector and cpu.reg_read(x86.UC_X86_REG_EAX) == 0
        assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
        for n, reg in enumerate(SAVED):
            assert cpu.reg_read(reg) == 0x77770000 + n


def check(executable, obj):
    def bind(entry, loaded):
        names = ['_mapped_video_base'] + ['_map_video_' + key + '_error' for key in ERROR.values()]
        data = {name: DATA_OFFSETS[name] + (DS if loaded else 0) for name in names}
        calls = {name: FUNCTION_ADDRESSES[name] for name in ('int386_', 'exit_', 'printf_')}
        code, refs = bind_leaf_details(obj, 'map_video_memory_', data, address=entry, functions=calls)
        assert len(code) == SIZE and len(refs) == 6
        return code, refs

    raw = ENTRY + 0x25600
    code, refs = bind(ENTRY, False)
    assert code == executable[raw:raw + SIZE]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    original = bytes(image(executable)[ENTRY:ENTRY + SIZE])
    relocated = bind(ENTRY, True)[0]
    assert original == relocated
    values = ((0, 0, 7), (0xe1234567, 0x7fff1234, 0x80ff), (0xffffffff, 0x8000ffff, 0xffef))
    cases = [(*args, fail) for args in values for fail in (None, *SERVICES)]
    other = 0x70000
    for address, body in ((ENTRY, original), (ENTRY, relocated), (other, bind(other, True)[0])):
        insns = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(body, address))
        targets = Counter(int(op, 16) for _, _, ins, op in insns if ins == 'call')
        assert targets == {INT386: 5, PRINTF: 4, EXIT: 4} and len(insns) == 119
        visited = set()
        for case in cases:
            exercise(body, address, visited, *case)
        assert visited == {pc - address for pc, *_ in insns}
    print(f'PASS: {SIZE} bytes, six LE relocations, 13 calls and {len(cases)} DPMI cases '
          'on original and two C placements')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
