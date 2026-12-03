"""Check fwrite state updates and the retained branches consuming SUB flags."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)
from check_runtime_copy_interiors import mutate_code
from check_fwrite_header import mutate_private_external
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

ORIGIN, RAW = 0x60944, 0x85f44
START, STOP = ORIGIN + 0x128, ORIGIN + 0x14A
LOOP, EXIT = ORIGIN + 0x66, ORIGIN + 0x1BD
STACK, STREAM, SOURCE = 0x300000, 0x310000, 0x320000
MASK = 0xFFFFFFFF


def subtraction_flags(left, right, result):
    return (
        int(left < right)
        | (int((result & 0xFF).bit_count() % 2 == 0) << 2)
        | (int(bool((left ^ right ^ result) & 0x10)) << 4)
        | (int(result == 0) << 6)
        | (int(bool(result & 0x80000000)) << 7)
        | (int(bool((left ^ right) & (left ^ result) & 0x80000000)) << 11)
    )


def exercise(update, dispatch, chunk, written, remaining, error):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(START, update + dispatch)
    flags = 0x02 | (0x20 if error else 0)
    stream = b'\x35' * 12 + pack('<I', flags) + b'\x5d' * 16
    cpu.mem_write(STREAM, stream)
    stack = b'\x07' * 16 + pack('<6I', 7, SOURCE, 0x30, written, remaining, chunk) + b'\x93' * 16
    cpu.mem_write(STACK - 16, stack)
    for register, value in (
        (UC_X86_REG_EAX, 0xDEADCAFE), (UC_X86_REG_EBX, 0xAABBCCDD),
        (UC_X86_REG_ECX, 0x13572468), (UC_X86_REG_EDX, 0x24681357),
        (UC_X86_REG_ESI, 0x1234ABCD), (UC_X86_REG_EDI, 0x5678DCBA),
        (UC_X86_REG_EBP, STREAM), (UC_X86_REG_ESP, STACK),
    ):
        cpu.reg_write(register, value)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0xAD7)
    accesses = []

    def trace(machine, access, address, size, value, _):
        data = int.from_bytes(machine.mem_read(address, size), 'little') if access == UC_MEM_READ else value
        accesses.append((access == UC_MEM_READ, address, size, data))

    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, trace)
    cpu.emu_start(START, STOP, count=30)
    updated_source = (SOURCE + chunk) & MASK
    updated_written = (written + chunk) & MASK
    updated_remaining = (remaining - chunk) & MASK
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_EFLAGS) & 0x8D5 == subtraction_flags(remaining, chunk, updated_remaining)
    assert tuple(cpu.reg_read(register) for register in (
        UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    )) == (chunk, 0xAABBCCDD, 0x13572468, updated_remaining, updated_source, updated_written, STREAM, STACK)
    assert accesses == [
        (True, STACK + 0x14, 4, chunk), (True, STACK + 4, 4, SOURCE),
        (True, STACK + 0xC, 4, written), (True, STACK + 0x10, 4, remaining),
        (False, STACK + 4, 4, updated_source), (False, STACK + 0xC, 4, updated_written),
        (False, STACK + 0x10, 4, updated_remaining),
    ]
    expected_stop = LOOP if updated_remaining and not error else EXIT
    cpu.emu_start(STOP, expected_stop, count=10)
    assert cpu.reg_read(UC_X86_REG_EIP) == expected_stop
    if updated_remaining:
        assert accesses[7:] == [(True, STREAM + 12, 1, flags)]
    else:
        assert len(accesses) == 7
    assert cpu.mem_read(STREAM, len(stream)) == stream
    assert cpu.mem_read(STACK - 16, len(stack)) == (
        stack[:16] + pack('<6I', 7, updated_source, 0x30, updated_written, updated_remaining, chunk) + stack[-16:]
    )


def check(image, obj):
    code, refs = bind_leaf_details(obj, 'fwrite_binary_advance_', DATA_OFFSETS,
                                  address=START, functions=FUNCTION_ADDRESSES)
    original = image[RAW + 0x128:RAW + 0x14a]
    assert code == original and len(code) == 34 and not refs
    verify_leaf_relocations(code, refs, read_le_fixups(image)['pointers'], START)
    dispatch = image[RAW + 0x14a:RAW + 0x15c]
    assert dispatch[:2] == b'\x0f\x84'
    # Include machine-state wrap/flag boundaries, beyond ordinary valid C counts.
    cases = tuple(product(((1,0,1), (5,3,8), (512,1024,512), (512,1024,900),
                           (0,17,0), (0,17,24), (4096,1,1<<31),
                           (256,0xfffffffe,256), (0x80000001,0,1), (2,0,1)),
                          (False, True)))
    for (chunk, written, remaining), error in cases:
        for body in (original, code):
            exercise(body, dispatch, chunk, written, remaining, error)
    for corrupted in (mutate_code(obj, 0, 0x52), mutate_code(obj, 489, 0xcb),
                      mutate_private_external(obj)):
        try:
            bind_leaf_details(corrupted, 'fwrite_binary_advance_', DATA_OFFSETS,
                              address=START, functions=FUNCTION_ADDRESSES)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs',
                                  'Compiler context fixup records differ'), str(error)
        else:
            raise AssertionError('Private context mutation accepted')
    print(f'PASS: 34 exact bytes, typed LE checked, {len(cases)} original/C updates and retained exits, 3 context negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
