"""Replay both program-break entries with the original small-model call frame."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn import x86_const as r

from check_start_hook import DS
from heap_fixture import break_images
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

SBRK, BRK = FUNCTION_ADDRESSES['sbrk_'], FUNCTION_ADDRESSES['__brk_']
ERRNO_PTR = FUNCTION_ADDRESSES['__get_errno_ptr_']
CURRENT = DS + DATA_OFFSETS['__curbrk']
TOP = DS + DATA_OFFSETS['__STACKTOP']
EXTENDER = DS + DATA_OFFSETS['__Extender']
SUBTYPE = DS + DATA_OFFSETS['__ExtenderSubtype']
STACK, STOP, GDT = 0x2f0000, 0x130000, 0x2e0000
ERROR, BLOCK, LIMIT = 0x180000, 0x190000, 0x220000
SAVED = (r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX,
         r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)


def exercise(cpu, entry, extender, subtype, amount, fail, secondary=False):
    def put(pos, value):
        cpu.mem_write(pos, pack('<I', value))

    def get(pos):
        return unpack('<I', cpu.mem_read(pos, 4))[0]

    cpu.mem_write(EXTENDER, bytes([extender]))
    cpu.mem_write(SUBTYPE, bytes([subtype]))
    put(TOP, 0x100000)
    put(CURRENT, 0x200000)
    put(ERROR, 0)
    put(BLOCK, 0)
    put(STACK, STOP)
    put(STACK + 4, 0x11223344)
    cpu.reg_write(r.UC_X86_REG_EAX, amount & 0xffffffff)
    for i, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0x12345600 + i)
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
    events = []

    def service(uc, irq, _):
        eax = uc.reg_read(r.UC_X86_REG_EAX)
        ebx = uc.reg_read(r.UC_X86_REG_EBX)
        carry = bool(fail)
        if irq == 0x31 and eax & 0xffff == 0x501:
            events.append(('dpmi', ebx & 0xffff, uc.reg_read(r.UC_X86_REG_ECX) & 0xffff))
            if not carry:
                uc.reg_write(r.UC_X86_REG_EBX, BLOCK >> 16)
                uc.reg_write(r.UC_X86_REG_ECX, BLOCK & 0xffff)
                uc.reg_write(r.UC_X86_REG_ESI, 0x3344)
                uc.reg_write(r.UC_X86_REG_EDI, 0x1122)
        elif irq == 0x21 and eax == 0x80004800:
            events.append(('allocate', ebx))
            uc.reg_write(r.UC_X86_REG_EAX, 8 if carry else BLOCK)
        elif irq == 0x21 and (eax >> 8) & 0xff == 0xed:
            events.append(('query', ebx))
            uc.reg_write(r.UC_X86_REG_EAX, int(secondary))
            uc.reg_write(r.UC_X86_REG_EDI, 24)
            carry = False
        elif irq == 0x21 and (eax >> 8) & 0xff == 0x4a:
            es = uc.reg_read(r.UC_X86_REG_ES)
            events.append(('resize', es, ebx))
            carry = fail == es
            uc.reg_write(r.UC_X86_REG_EAX, 8 if carry else 0)
        else:
            raise ValueError(f'Unexpected interrupt {irq:#x} with EAX={eax:#x}')
        uc.reg_write(r.UC_X86_REG_EFLAGS, (uc.reg_read(r.UC_X86_REG_EFLAGS) & ~1) | int(carry))

    hook = cpu.hook_add(UC_HOOK_INTR, service)
    try:
        cpu.emu_start(entry, STOP, count=500)
    finally:
        cpu.hook_del(hook)
    if (cpu.reg_read(r.UC_X86_REG_EIP) != STOP or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4
            or get(STACK + 4) != 0x11223344 or cpu.reg_read(r.UC_X86_REG_ES) != 0
            or any(cpu.reg_read(reg) != 0x12345600 + i for i, reg in enumerate(SAVED))):
        raise ValueError('Break handler changed its caller frame')
    return cpu.reg_read(r.UC_X86_REG_EAX), events, get(CURRENT), get(ERROR), get(BLOCK)


def machine(image):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x300000)
    cpu.mem_write(SBRK, image[SBRK:SBRK + 385])
    # DS has an inclusive 0x21ffff limit for the actual LSL instruction.
    # SS and the optional second DOS selector use flat writable descriptors.
    flat = bytes.fromhex('ff ff 00 00 00 93 cf 00')
    cpu.mem_write(GDT, bytes(8) + bytes.fromhex('1f 02 00 00 00 93 c0 00') + flat * 2)
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 31, 0))
    cpu.reg_write(r.UC_X86_REG_SS, 16)
    cpu.reg_write(r.UC_X86_REG_DS, 8)
    cpu.mem_write(ERRNO_PTR, b'\xc3')

    def errno_address(uc, pc, size, _):
        uc.reg_write(r.UC_X86_REG_EAX, ERROR)

    cpu.hook_add(UC_HOOK_CODE, errno_address, begin=ERRNO_PTR, end=ERRNO_PTR)
    return cpu


def check(image, obj):
    original, restored = map(machine, break_images(image, obj))
    cases = 0

    def compare(*case):
        nonlocal cases
        expect = exercise(original, *case)
        actual = exercise(restored, *case)
        if actual != expect:
            raise ValueError(f'Break mismatch for {case}: {actual} != {expect}')
        cases += 1
        return actual

    for extender in range(11):
        for subtype in (0, 1):
            for increment in (-2147483648, -4097, -1, 0, 1, 4095, 4096, 65535,
                              65536, 0x7ffff000, 0x7fffffff):
                for fail in (0, 8):
                    result, events, current, error, handle = compare(SBRK, extender, subtype, increment, fail)
                    if (extender == 1 and not subtype) or extender == 9:
                        status = 9 if increment <= 0 else (5 if fail else 0)
                        assert (result, current, error) == (0xffffffff if status else BLOCK, 0x200000, status)
                        assert handle == (0x33441122 if extender == 1 and not status else 0)
                    elif increment == 0 and not fail:
                        base = LIMIT if 2 <= extender <= 8 else 0x200000
                        assert (result, current, error) == (base, base, 0)

    for fail in (0, 8, 24):
        result, events, current, error, _ = compare(BRK, 0, 0, 0x200001, fail, True)
        expected = [('query', 8), ('resize', 24, 0x20001)]
        if fail != 24:
            expected.append(('resize', 8, 0x20001))
        assert events == expected
        assert (result, current, error) == ((0xffffffff, 0x200000, 5) if fail else (0x200000, 0x200001, 0))
    for ext, subtype, next_break, units in ((0, 0, 0xffffffff, 0xfffffff),
                                             (1, 1, 0x200001, 0x20100),
                                             (2, 0, 0xffffffff, 0xfffff)):
        result, events, current, error, _ = compare(BRK, ext, subtype, next_break, 0)
        assert events[-1] == ('resize', 8, units)
        assert (result, current, error) == (0x200000, next_break, 0)
    assert compare(BRK, 0, 0, 0xfffff, 0) == (0xffffffff, [], 0x200000, 5, 0)
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} break adjustment comparisons')
