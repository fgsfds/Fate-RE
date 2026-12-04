"""Check fwrite text-mode entry and ordered volatile mode transitions."""
import argparse
from itertools import product
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)
from check_runtime_copy_interiors import mutate_code
from check_fwrite_header import mutate_private_external
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

START, STOP = 0x60aa0, 0x60abe
STACK, STREAM = 0x300020, 0x310000
MODE = STREAM + 13


def exercise(code, mode, register_seed):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for page in (0x60000, 0x300000, STREAM):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(START, code)
    stream = bytes(range(13)) + bytes([mode]) + bytes(range(14, 32))
    frame = bytes(range(36))
    cpu.mem_write(STREAM, stream)
    cpu.mem_write(STACK, frame)
    registers = (
        UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    )
    for register, value in zip(registers, (*register_seed, STREAM, STACK)):
        cpu.reg_write(register, value)
    initial_flags = 0xED7
    cpu.reg_write(UC_X86_REG_EFLAGS, initial_flags)
    accesses = []

    def trace(machine, access, address, size, value, _):
        if access == UC_MEM_READ:
            value = int.from_bytes(machine.mem_read(address, size), 'little')
        accesses.append((access == UC_MEM_READ, address, size, value))

    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, trace)
    cpu.emu_start(START, STOP, count=20)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    expected_accesses = [(True, MODE, 1, mode)]
    eax, ebx, ecx, edx, esi, _ = register_seed
    ecx = (ecx & ~0xff) | mode
    changed = bool(mode & 4)
    expected_mode = mode
    if changed:
        cleared = mode & ~5
        expected_mode = cleared | 1
        expected_accesses.extend([(False, MODE, 1, cleared), (False, MODE, 1, expected_mode)])
        ecx = (ecx & ~0xff00) | (cleared << 8)
        eax = (eax & ~0xff) | expected_mode
    assert accesses == expected_accesses
    assert tuple(cpu.reg_read(r) for r in registers) == (eax, ebx, ecx, edx, esi, int(changed), STREAM, STACK)
    assert cpu.mem_read(STACK, len(frame)) == frame
    assert cpu.mem_read(STREAM, len(stream)) == stream[:13] + bytes([expected_mode]) + stream[14:]
    result = expected_mode if changed else 0
    parity = int(result.bit_count() % 2 == 0) << 2
    sign = (result & 0x80)
    zero = int(result == 0) << 6
    assert cpu.reg_read(UC_X86_REG_EFLAGS) & 0x8C5 == parity | sign | zero
    assert cpu.reg_read(UC_X86_REG_EFLAGS) & 0x600 == initial_flags & 0x600


def check(image,obj):
    code,refs=bind_leaf_details(obj,'fwrite_text_mode_',DATA_OFFSETS,address=START,functions=FUNCTION_ADDRESSES)
    original=image[0x860a0:0x860be]
    assert code==original and len(code)==30 and not refs
    verify_leaf_relocations(code,refs,read_le_fixups(image)['pointers'],START)
    cases=tuple(product(range(256),(
        (0x30,0x12345678,0xdeadbeef,0x60,0,0xaabbccdd),
        (0xabcd1357,0xfedcba98,0x11223344,0x55667788,0x99aabbcc,0xddeeff00),
    )))
    for mode,registers in cases:
        for body in (original,code):
            exercise(body,mode,registers)
    for corrupted in (mutate_code(obj,0,0x52),mutate_code(obj,487,0xcb),mutate_private_external(obj)):
        try:
            bind_leaf_details(corrupted,'fwrite_text_mode_',DATA_OFFSETS,address=START,functions=FUNCTION_ADDRESSES)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else:
            raise AssertionError('Private context mutation accepted')
    print(f'PASS:30 exact bytes, typed LE checked,{len(cases)} original/C mode transitions,3 context negatives')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
