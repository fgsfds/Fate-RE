"""Compare the near-heap allocation draft with bounded, mocked runtime calls."""
import argparse
import hashlib
from itertools import chain, repeat
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

ORIGINAL, CANDIDATE = 0x6126d, 0x100000
STACK, STOP, GDT = 0x500800, 0x3ff000, 0x400000
ALLOCATE, GROW, REQUEST = 0x64f9e, 0x65535, 0x656f0
CONTEXT = '500f8448e36c2cc056ededa26ccaf6984bc49b11bef77b786f5c92978c344013'


def bind_object(blob):
    segments, publics, names, _, fixes = verify.parsed_leaf_object(blob)
    if publics != ((1, 0, 'near_allocate_'),):
        raise ValueError('Unexpected allocation public')
    code = bytearray(segments[1]['data'])
    if CONTEXT and hashlib.sha256(code).hexdigest() != CONTEXT:
        raise ValueError('Allocation compiler context differs')
    values = dict(verify.DATA_OFFSETS)
    values.update({'__MemAllocator': ALLOCATE, 'expand_dgroup_': GROW, 'request_more_heap_': REQUEST})
    for fix in fixes:
        if fix.segment != 1 or fix.width != 4 or fix.target[0] != 2 or fix.displacement:
            raise ValueError('Unexpected allocation relocation')
        value = values[names[fix.target[1]]]
        if fix.relative:
            value -= CANDIDATE + fix.offset + 4
        code[fix.offset:fix.offset+4] = struct.pack('<I', value & 0xffffffff)
    return bytes(code)


def run(image, code, start, size, head, rover, largest, allocation, growth, request):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(CANDIDATE, code)
    cpu.mem_write(GDT+16, bytes.fromhex('ffff00000093cf00'))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 0x1f, 0))
    for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS,
                r.UC_X86_REG_FS, r.UC_X86_REG_GS):
        cpu.reg_write(reg, 0x10)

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
        if address not in responses:
            return
        args = [machine.reg_read(r.UC_X86_REG_EAX)]
        if address == ALLOCATE:
            args.extend(machine.reg_read(reg) for reg in (r.UC_X86_REG_EBX, r.UC_X86_REG_EDX))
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
    code = bind_object(args.object.read_bytes())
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
        expected = run(image, code, ORIGINAL, *case)
        actual = run(image, code, CANDIDATE, *case)
        if actual != expected:
            raise AssertionError((case, expected, actual))
    print(f'PASS: {len(cases)} bounded near-heap cases')


if __name__ == '__main__':
    main()
