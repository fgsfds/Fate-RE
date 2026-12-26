"""Verify the full near-heap allocator with bounded, mocked runtime calls."""
import argparse
import hashlib
from itertools import chain, repeat
from pathlib import Path
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

ORIGINAL, CANDIDATE = 0x6126d, 0x100000
STACK, STOP, GDT = 0x500800, 0x3ff000, 0x400000
ALLOCATE, GROW, REQUEST = 0x64f9e, 0x65535, 0x656f0
SIZE = 227
CALLS = {0x78: ALLOCATE, 0xa4: GROW, 0xaf: REQUEST}


def bind_object(blob, address):
    _, publics, names, _, fixes = verify.parsed_leaf_object(blob)
    if publics != ((1, 0, 'near_allocate_'),):
        raise ValueError('Unexpected allocation public')
    calls = {fix.offset: names[fix.target[1]] for fix in fixes if fix.relative}
    if (len(fixes) != 12 or calls != {0x78: '__MemAllocator', 0xa4: 'expand_dgroup_',
                                     0xaf: 'request_more_heap_'}):
        raise ValueError('Unexpected allocator fixups')
    code, sites = verify.bind_leaf_details(blob, 'near_allocate_', verify.DATA_OFFSETS,
                                           address=address, functions=verify.FUNCTION_ADDRESSES)
    if len(code) != SIZE or len(sites) != 9:
        raise ValueError('Unexpected near-heap extent or data references')
    for offset, target in CALLS.items():
        disp, = struct.unpack_from('<i', code, offset)
        if code[offset-1] != 0xe8 or address + offset + 4 + disp != target:
            raise ValueError('Unexpected near-heap call destination')
    return bytes(code), sites


def heap_machine(image, code, selector=0x10):
    """Give the original and the relocated wrapper a flat, nonzero data selector."""
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(CANDIDATE, code)
    cpu.mem_write(GDT+selector, bytes.fromhex('ffff00000093cf00'))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x1f, 0))
    for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS,
                r.UC_X86_REG_FS, r.UC_X86_REG_GS):
        cpu.reg_write(reg, selector)
    return cpu


def run(image, code, start, size, head, rover, largest, allocation, growth, request, visited):
    cpu = heap_machine(image, code)

    def put(address, value):
        cpu.mem_write(address, struct.pack('<I', value))

    for addr, value in ((0x141b8, head), (0x141bc, rover), (0x141c0, largest)):
        put(addr, value)
    cpu.mem_write(0x2891e5, b'\x01')
    for addr, following, maximum in ((0x220000, 0x220100, 32), (0x220100, 0, 128)):
        put(addr+8, following)
        put(addr+20, maximum)
    put(STACK, STOP)
    regs = ((r.UC_X86_REG_EAX, size), (r.UC_X86_REG_EBX, 0x11111111),
            (r.UC_X86_REG_ECX, 0x22222222), (r.UC_X86_REG_EDX, 0x33333333),
            (r.UC_X86_REG_ESI, 0x44444444), (r.UC_X86_REG_EDI, 0x55555555),
            (r.UC_X86_REG_EBP, 0x66666666), (r.UC_X86_REG_ESP, STACK))
    for reg, value in regs:
        cpu.reg_write(reg, value)
    calls = []
    def sequence(values):
        return chain(values, repeat(values[-1]))

    responses = {ALLOCATE: sequence(allocation), GROW: sequence(growth), REQUEST: sequence(request)}

    def hook(machine, address, _size, _user):
        if start <= address < start + SIZE:
            visited.add(address-start)
        if address not in responses:
            return
        args = [machine.reg_read(r.UC_X86_REG_EAX)]
        if address == ALLOCATE:
            args.extend(machine.reg_read(reg) for reg in (r.UC_X86_REG_EBX, r.UC_X86_REG_EDX))
            # Model a callee that changes the three saved segment registers.
            for reg in (r.UC_X86_REG_ES, r.UC_X86_REG_FS, r.UC_X86_REG_GS):
                machine.reg_write(reg, 0)
        calls.append((address, tuple(args)))
        result = next(responses[address])
        sp = machine.reg_read(r.UC_X86_REG_ESP)
        ret = struct.unpack('<I', machine.mem_read(sp, 4))[0]
        machine.reg_write(r.UC_X86_REG_EAX, result)
        machine.reg_write(r.UC_X86_REG_ESP, sp+4)
        machine.reg_write(r.UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, hook)
    cpu.emu_start(start, STOP, count=100000)
    if cpu.reg_read(r.UC_X86_REG_EIP) != STOP:
        raise ValueError('Allocation did not return')
    if any(cpu.reg_read(reg) != 0x10 for reg in (r.UC_X86_REG_ES, r.UC_X86_REG_FS,
                                                  r.UC_X86_REG_GS, r.UC_X86_REG_DS)):
        raise AssertionError('Heap wrapper failed to restore a segment register')
    if any(cpu.reg_read(reg) != value for reg, value in regs[1:-1]) or cpu.reg_read(r.UC_X86_REG_ESP) != STACK+4:
        raise AssertionError('Heap wrapper changed preserved registers or stack')
    return (calls, [cpu.reg_read(reg) for reg, _ in regs],
            bytes(cpu.mem_read(0x141b8, 12)), bytes(cpu.mem_read(0x2891e5, 1)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')
    blob = args.object.read_bytes()
    original, sites = bind_object(blob, ORIGINAL)
    raw = ORIGINAL + 0x25600
    if original != image[raw:raw+SIZE]:
        raise ValueError('Original near-heap allocator differs')
    verify.verify_leaf_relocations(original, sites, verify.read_le_fixups(image)['pointers'], ORIGINAL)
    code, moved = bind_object(blob, CANDIDATE)
    if moved != sites:
        raise ValueError('Data references changed after moving code')
    required = {i.address for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(original, 0)}
    seen_original, seen_candidate = set(), set()
    cases = []
    for size in (0, 1, 11, 12, 13, 32, 128, 0xffffffd4, 0xffffffd5, 0xffffffff):
        for head, rover, largest in ((0, 0, 0), (0x220000, 0, 0),
                                     (0x220000, 0x220100, 64)):
            # All-failure responses, with both successful and unsuccessful growth.
            for allocation, growth, request in (((0, 0, 0, 0, 0, 0), (0,), (0,)),
                                                 ((0, 0, 0, 0, 0, 0), (1,), (0,)),
                                                 ((0x330000, 0, 0, 0, 0, 0), (0,), (0,)),
                                                 ((0, 0, 0, 0x330000, 0, 0), (1,), (1, 0)),
                                                 ((0, 0, 0, 0, 0, 0x330000), (0,), (1, 0))):
                cases.append((size, head, rover, largest, allocation, growth, request))
    for case in cases:
        expected = run(image, code, ORIGINAL, *case, seen_original)
        actual = run(image, code, CANDIDATE, *case, seen_candidate)
        if actual != expected:
            raise AssertionError((case, expected, actual))
    if seen_original != required or seen_candidate != required:
        raise AssertionError(('Missing allocator instructions', required-seen_original, required-seen_candidate))
    print(f'PASS: {SIZE} bytes, {len(sites)} LE sites, {len(CALLS)} calls, '
          f'{len(required)} instructions at two placements, {len(cases)} near-heap cases')


if __name__ == '__main__':
    main()
