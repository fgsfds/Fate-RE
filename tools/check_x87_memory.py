"""Check the emulator memory handlers at the conversion, arithmetic and dispatch boundaries."""
import argparse
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from check_start_hook import image
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES
from verify_c_suite import production_binder


FRAME, STACK, OPERAND = 0x120000, 0x190000, 0x80041
ES_BASE, SS_BASE, STOP = 0x100000, 0x200000, 0x340000
FORMATS = {
    'm32real': ('fcomsng', 'fpu1ar', 'extend_single'),
    'm64real': ('fcomdbl', 'fpudsv', 'extend_double'),
    'm32int': ('fcomint', 'fpuari', 'extend_integer'),
    'm16int': ('fcomwrd', 'fpuwrd', 'extend_integer'),
}
HELPERS = {'add': 'add_extended', 'mul': 'multiply_extended', 'sub': 'subtract_extended',
           'subr': 'subtract_extended', 'div': 'divide_extended', 'divr': 'divide_extended',
           'com': 'compare_extended', 'comp': 'compare_extended'}


def machine(exe):
    memory = image(exe)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, bytes(memory))
    # Separate ES from DS for operand loads and SS from DS for EBP-based state.
    gdt = 0x3f0000
    for i, base in enumerate((0, ES_BASE, SS_BASE), 1):
        cpu.mem_write(gdt + 8*i, bytes((255, 255, 0, 0, base >> 16, 0x93, 0xcf, 0)))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, gdt, 31, 0))
    for i, reg in enumerate((r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS), 1):
        cpu.reg_write(reg, i * 8)
    return cpu


def reach(cpu, address, end):
    cpu.emu_start(address, end, count=24)
    assert cpu.reg_read(r.UC_X86_REG_EIP) == end


def call(cpu, address, name, saved=0):
    reach(cpu, address, FUNCTION_ADDRESSES[name])
    stack = STACK - saved
    assert cpu.reg_read(r.UC_X86_REG_ESP) == stack - 4
    resume, = struct.unpack('<I', cpu.mem_read(SS_BASE + stack - 4, 4))
    cpu.reg_write(r.UC_X86_REG_ESP, stack)
    return resume


def checked_entry(exe, build, unit, name):
    bind = production_binder(DATA_OFFSETS, FUNCTION_ADDRESSES, CODE_OFFSETS)
    raw, size = LEAVES[name]
    address = raw - 0x25600
    code, _ = bind((build / (unit + '.obj')).read_bytes(), name, address, {})
    if code != exe[raw:raw+size]:
        raise ValueError(f'{name} differs from the reference')
    return address


LOAD_STATES = ((0xffff, 0xffff), (0, 0), (0x5aa5, 0xa55a), (0xa55a, 0x5aa5))


def exercise(cpu, start, kind, op, slot, bits, converter=None, initial=LOAD_STATES[0]):
    write, read = cpu.reg_write, cpu.reg_read
    eax, ebx, edx = r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_EDX
    esp, edi = r.UC_X86_REG_ESP, r.UC_X86_REG_EDI
    state = bytearray(b'\xff' * 128)
    status, tags = initial
    struct.pack_into('<H', state, 4, status)
    struct.pack_into('<H', state, 8, tags)
    struct.pack_into('<I', state, 0x76, STOP)
    cpu.mem_write(FRAME, bytes(state))
    cpu.mem_write(ES_BASE + OPERAND, struct.pack('<Q', bits))
    for reg, value in ((r.UC_X86_REG_EBP, FRAME), (edi, 10*slot), (r.UC_X86_REG_ESI, OPERAND),
                       (esp, STACK), (eax, 123), (ebx, 456), (edx, 789)):
        write(reg, value)

    resume = call(cpu, start, converter or FORMATS[kind][2])
    temporary = FRAME + 0x6c
    if op == 'ld':
        slot = (slot - 1) % 8
        struct.pack_into('<H', state, 4, (status & 0xc7ff) | (slot << 11))
        struct.pack_into('<H', state, 8, tags & ~(3 << (2 * slot)))
    top = FRAME + 0x1c + 10*slot
    target = top if op == 'ld' else temporary
    low = bits & 0xffffffff
    if kind == 'm16int':
        low = ((low & 0xffff) ^ 0x8000) - 0x8000
    assert read(eax) == (low & 0xffffffff)
    if kind == 'm64real':
        assert (read(edx), read(ebx)) == (bits >> 32, target)
    else:
        assert read(edx) == target

    # Model only the helper ABI. Overwrite argument registers to expose stale addresses.
    write(eax, 0xdead0001)
    write(edx, 0xdead0002)
    if kind == 'm64real':
        write(ebx, 0xdead0003)
    if op == 'ld':
        reach(cpu, resume, FUNCTION_ADDRESSES['decode_next'])
    else:
        resume = call(cpu, resume, HELPERS[op])
        expected = (temporary, top) if op in ('subr', 'divr') else (top, temporary)
        assert (read(eax), read(edx)) == expected
        if op in ('com', 'comp'):
            write(eax, 0x4100)
            reach(cpu, resume, FUNCTION_ADDRESSES['update_flags_pop' if op == 'comp' else 'update_flags'])
            assert read(eax) == 0x4100
        else:
            assert read(ebx) == top
            reach(cpu, resume, STOP)
    assert read(esp) == STACK and read(edi) == 10*slot and read(r.UC_X86_REG_EBP) == FRAME
    assert read(r.UC_X86_REG_ESI) == OPERAND and read(r.UC_X86_REG_ES) == 16
    assert cpu.mem_read(FRAME, len(state)) == state
    assert cpu.mem_read(ES_BASE + OPERAND, 8) == struct.pack('<Q', bits)


def check(exe, build):
    cpu = machine(exe)
    cases = 0
    for kind, (comparison, arithmetic, _) in FORMATS.items():
        for op in list(HELPERS) + (['ld'] if kind.endswith('real') else []):
            prefix = 'fi' if kind.endswith('int') else 'f'
            name = f'{prefix}{op}_{kind}_'
            unit = comparison if op in ('com', 'comp') else arithmetic
            if kind == 'm64real' and op in ('add', 'mul', 'ld'):
                unit = 'fpudam'
            address = checked_entry(exe, build, unit, name)
            for slot in range(8):
                for bits in (0x4008000012347fff, 0xbff01234cdef8000):
                    for initial in LOAD_STATES if op == 'ld' else LOAD_STATES[:1]:
                        try:
                            exercise(cpu, address, kind, op, slot, bits, initial=initial)
                        except AssertionError as error:
                            raise AssertionError((name, slot, hex(bits), initial)) from error
                        cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.build)} x87 memory operand cases')
