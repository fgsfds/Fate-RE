"""Replay the shared-frame heap dispatch and limit checks."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details

ENTRY, SEPARATE, RETURN, FALLTHROUGH = 0x6553b, 0x65486, 0x65670, 0x6557c
STACK = 0x1f0000


def replay(code, extender, subtype, hook, limit):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(ENTRY, bytes(code))
    cpu.mem_write(SEPARATE, b'\xc3')
    cpu.mem_write(DATA_OFFSETS['_dos_extender_type'], bytes((extender, subtype)))
    cpu.mem_write(DATA_OFFSETS['_runtime_hook'], struct.pack('<I', hook))
    cpu.mem_write(DATA_OFFSETS['_memory_limit'], struct.pack('<I', limit))
    cpu.mem_write(STACK, struct.pack('<I', 0x1234))
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, 0xabcdef01)
    cpu.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
    calls = []

    def observe(machine, address, _size, _data):
        if address == SEPARATE:
            calls.append(machine.reg_read(r.UC_X86_REG_EAX))
            machine.reg_write(r.UC_X86_REG_EAX, 0x76543210)
        elif address in (RETURN, FALLTHROUGH):
            machine.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, observe)
    cpu.emu_start(ENTRY, 0x200000, count=1000)
    registers = (r.UC_X86_REG_EIP, r.UC_X86_REG_EAX, r.UC_X86_REG_ESP,
                 r.UC_X86_REG_EFLAGS)
    return calls, tuple(cpu.reg_read(reg) for reg in registers), bytes(cpu.mem_read(STACK, 4))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference image')
    candidate = bytearray()
    for obj, symbol, address in (('DISPGROW.OBJ', 'dispatch_heap_growth_', ENTRY),
                                 ('LIMDISP.OBJ', 'check_growth_limit_', ENTRY + 40)):
        code, _ = bind_leaf_details((args.build / obj).read_bytes(), symbol, DATA_OFFSETS,
                                    address=address, functions=FUNCTION_ADDRESSES)
        candidate.extend(code)
    original = image[0x8ab3b:0x8ab3b + 65]
    if candidate != original:
        raise ValueError('Placed dispatch bytes differ')
    cases = 0
    for extender in (0, 1, 9, 10):
        for subtype in (0, 1):
            for hook in (0, 1):
                for limit in (0x10000, 0xfffffffe):
                    case = extender, subtype, hook, limit
                    observed = replay(original, *case)
                    if observed != replay(candidate, *case):
                        raise AssertionError(f'Heap dispatch differs for {case}')
                    calls, (entry, result, stack, _flags), saved = observed
                    separate = (extender == 1 and subtype == 0) or extender == 9
                    expected_entry = RETURN if separate or not hook or limit == 0xfffffffe else FALLTHROUGH
                    if (entry != expected_entry or stack != STACK or saved != struct.pack('<I', 0x1234)
                            or calls != ([0x1234] if separate else [])
                            or (entry == RETURN and result != (0x76543210 if separate else 0))):
                        raise AssertionError(f'Unexpected heap dispatch outcome for {case}')
                    cases += 1
    print(f'PASS: 65 exact dispatch bytes, {cases} shared-frame cases')


if __name__ == '__main__':
    main()
