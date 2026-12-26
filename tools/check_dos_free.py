"""Exercise the original near-heap release wrapper and its relocated C object."""
import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn import x86_const as r

from check_near_malloc import CANDIDATE, STACK, STOP, heap_machine
from compare_exe import TARGET_SHA256
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details,
                           read_le_fixups, verify_leaf_relocations)

RAW, SIZE = LEAVES['free_']
ENTRY = FUNCTION_ADDRESSES['free_']
RELEASE = FUNCTION_ADDRESSES['__MemFree']
HEAD = DATA_OFFSETS['_near_heap_head']
CLEAN = DATA_OFFSETS['_near_heap_clean']
REGIONS = (0x220000, 0x220100, 0x220500)
SAVED = (r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX,
         r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)


def run(image, code, start, block, rover, available, selector, visited):
    cpu = heap_machine(image, code, selector)
    # A pointer below all regions, including null, reaches the unbounded last
    # region too. The low-level release implementation decides its validity.
    owner = next((lo for lo, hi in zip(REGIONS, REGIONS[1:]) if lo <= block < hi), REGIONS[-1])
    for heap, following in zip(REGIONS, (*REGIONS[1:], 0), strict=True):
        cpu.mem_write(heap + 8, struct.pack('<I', following))
        cpu.mem_write(heap + 20, struct.pack('<I', 0xffffffff))
    cpu.mem_write(HEAD, struct.pack('<3I', REGIONS[0], rover, 64))
    cpu.mem_write(CLEAN, b'\x01')
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, block)
    saved = {reg: 0x11111111 * i for i, reg in enumerate(SAVED, 1)}
    for reg, value in saved.items():
        cpu.reg_write(reg, value)
    calls = []

    def hook(machine, address, _size, _data):
        if start <= address < start + SIZE:
            visited.add(address - start)
        elif address == RELEASE:
            args = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_EDX)
            calls.append(tuple(machine.reg_read(reg) for reg in args))
            # Change the largest free block during release. Only the new
            # value may raise the cache, and only outside the current rover.
            machine.mem_write(owner + 20, struct.pack('<I', available))
            machine.reg_write(r.UC_X86_REG_EAX, 0xabcdef01)
            machine.reg_write(r.UC_X86_REG_EDX, 0xcccccccc)
            sp = machine.reg_read(r.UC_X86_REG_ESP)
            ret, = struct.unpack('<I', machine.mem_read(sp, 4))
            machine.reg_write(r.UC_X86_REG_ESP, sp + 4)
            machine.reg_write(r.UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, hook)
    cpu.emu_start(start, STOP, count=100)
    if (cpu.reg_read(r.UC_X86_REG_EIP) != STOP or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4
            or cpu.reg_read(r.UC_X86_REG_DS) != selector
            or any(cpu.reg_read(reg) != value for reg, value in saved.items())):
        raise AssertionError('Changed free ABI')
    cache = struct.unpack('<3I', cpu.mem_read(HEAD, 12))
    maximum = 64 if owner == rover else max(64, available)
    if (calls != [(block, owner, selector)] or cache != (REGIONS[0], rover, maximum)
            or cpu.mem_read(CLEAN, 1) != b'\0'):
        raise AssertionError((block, owner, selector, rover, available, calls, cache))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image, obj = args.reference.read_bytes(), args.object.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')

    def bind(address):
        return bind_leaf_details(obj, 'free_', DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)

    original, sites = bind(ENTRY)
    code, moved = bind(CANDIDATE)
    if original != image[RAW:RAW + SIZE] or len(sites) != 6 or moved != sites:
        raise ValueError('Changed release wrapper or data sites')
    verify_leaf_relocations(original, sites, read_le_fixups(image)['pointers'], ENTRY)
    required = {i.address for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(original, 0)}
    blocks = (0, REGIONS[0] - 1, *REGIONS, REGIONS[1] - 1, REGIONS[2] - 1, 0xffffffff)
    cases = list(product(blocks, (0, REGIONS[1]), (32, 64, 0x80000001), (0x10, 0x18)))
    for start in (ENTRY, CANDIDATE):
        visited = set()
        for case in cases:
            run(image, bytes(code), start, *case, visited)
        if visited != required:
            raise AssertionError(('Missing release instructions', required - visited))
    print(f'PASS: {SIZE} bytes, {len(sites)} LE sites, {len(required)} instructions, '
          f'{len(cases)} cases at two placements')


if __name__ == '__main__':
    main()
