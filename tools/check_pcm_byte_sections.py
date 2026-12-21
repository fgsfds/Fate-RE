"""Check compiled PCM high-byte loads, register preservation and bounded reads."""
import argparse
from pathlib import Path
from hashlib import sha256
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
)
from pcm_byte_layout import OWNERS, verify_context
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations
from le_fixups import read_le_fixups
from compare_exe import TARGET_SHA256
SOURCE_PAGE, SOURCE_END = 0x21000, 0x22000
STACK_PAGE, STACK = 0x30000, 0x30800
REGISTERS = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX,
                 edx=UC_X86_REG_EDX, esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI,
                 ebp=UC_X86_REG_EBP, esp=UC_X86_REG_ESP, flags=UC_X86_REG_EFLAGS)
OPERATIONS = {
    'pcm_left_byte_': ('eax', 0), 'pcm_right_byte_': ('ebx', 1),
    'pcm_swapped_left_byte_': ('eax', 1), 'pcm_swapped_right_byte_': ('ebx', 0),
}
CASES = (
    (0xace0784d, 0x761235c1, b'\x00\xff', 0x8d7),
    (0x2156c3a5, 0xd95080b6, b'\x80\x7f', 0x202),
    (0xff817f00, 0x1234ff00, b'\x7f\x80', 0xa83),
    (0x2581ffff, 0xe3057fff, b'\xff\x00', 0xad6),
)


def run(code, operation, address, case):
    old_eax, old_ebx, pcm, flags = case
    dest, offset = OPERATIONS[operation]
    data = pcm[:offset + 1]
    source = SOURCE_END - len(data)
    guard = b'pcm guard' + data
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(address & ~0xfff, 0x1000)
    uc.mem_map(SOURCE_PAGE, 0x1000)
    uc.mem_map(STACK_PAGE, 0x1000)
    uc.mem_write(SOURCE_END - len(guard), guard)
    uc.mem_write(address, code)
    stack_start = STACK - 32
    stack = bytearray(b'\xa6' * 64)
    uc.mem_write(stack_start, bytes(stack))
    start, stop = address, address + len(code)
    values = dict(eax=old_eax, ebx=old_ebx, ecx=0x4373c464, edx=0x511d8c94,
                  esi=source, edi=0xe53cda21, ebp=0xa1236c65, esp=STACK, flags=flags)
    for name, value in values.items():
        uc.reg_write(REGISTERS[name], value)
    expected = values.copy()
    expected[dest] = (values[dest] & 0xffff00ff) | (data[offset] << 8)
    reads = []
    uc.hook_add(UC_HOOK_MEM_READ,
                lambda _uc, _kind, addr, size, _value, _context: reads.append((addr, size)),
                begin=SOURCE_PAGE, end=SOURCE_END - 1)
    uc.emu_start(start, stop, count=10)
    actual = {name: uc.reg_read(reg) for name, reg in REGISTERS.items()}
    assert actual == expected, (operation, expected, actual)
    assert reads == [(source + offset, 1)], (operation, reads)
    assert uc.reg_read(UC_X86_REG_EIP) == stop
    assert uc.mem_read(SOURCE_END - len(guard), len(guard)) == guard
    assert uc.mem_read(stack_start, len(stack)) == stack


def check(executable, obj):
    assert sha256(executable).hexdigest() == TARGET_SHA256
    pointers = read_le_fixups(executable)['pointers']
    verify_context(obj)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    total = fields = loads = 0
    rejected = set()
    for name, (_, size, address) in OWNERS.items():
        code, refs = bind_leaf_details(obj, name, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES)
        raw = address + 0x25600
        assert len(code) == size and code == executable[raw:raw + size], name
        verify_leaf_relocations(code, refs, pointers, address)
        total += size
        fields += len(refs)
        if not name.endswith('_8_'):
            continue
        if '_swapped_stereo_to_' in name:
            operations = ['pcm_swapped_right_byte_', 'pcm_swapped_left_byte_']
        elif '_stereo_to_' in name:
            operations = ['pcm_left_byte_', 'pcm_right_byte_']
        else:
            operations = ['pcm_left_byte_']
        readers = [(at, width) for at, width, mnemonic, args in decoder.disasm_lite(code, address)
                   if mnemonic == 'mov' and args.startswith(('ah, ', 'bh, '))]
        assert len(readers) == len(operations), name
        for (at, width), operation in zip(readers, operations):
            body = code[at - address:at - address + width]
            assert body[0] == 0x8a and len(body) in (2, 3)
            for case in CASES:
                run(body, operation, at, case)
            loads += 1
            if operation not in rejected:
                changed = bytearray(body)
                changed[1] ^= 0x20  # Write AL or BL instead of AH or BH.
                try:
                    run(bytes(changed), operation, at, CASES[0])
                except AssertionError:
                    rejected.add(operation)
                else:
                    raise AssertionError('Missed wrong PCM byte register')
    assert (total, fields, loads) == (6976, 480, 96) and rejected == set(OPERATIONS)
    print(f'PASS: {total} PCM bytes, {fields} LE fields, {loads * len(CASES)} byte loads, '
          f'{len(rejected)} rejected mutations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
