"""Check the CRT argument initializer against the DOS code with a modeled allocator."""
import argparse
import hashlib
from pathlib import Path
import random
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_CALL
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.executable.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    segments, _, externals, _, fixes = parsed_leaf_object(args.object.read_bytes())
    code = bytearray(segments[1]['data'])
    addresses = {'_command_line': 0x14470, '_program_name': 0x14474,
                 '_argument_vector': 0x141a0, '_argument_count': 0x1419c,
                 '_argc_value': 0x28924c, '_argv_pointer': 0x289250,
                 'parse_command_line_': 0x130000, 'malloc_': 0x140000}
    for fix in fixes:
        value = addresses[externals[fix.target[1]]]
        if fix.relative:
            value -= 0x100000 + fix.offset + 4
        struct.pack_into('<I', code, fix.offset, value & 0xffffffff)
    original = bytearray(image[0x88a15:0x88ad2])
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True
    for ins in decoder.disasm(bytes(original), 0x63415):
        if ins.group(CS_GRP_CALL):
            target = {0x634d2: 0x130000, 0x6126d: 0x140000}[ins.operands[0].imm]
            off = ins.address - 0x63415
            struct.pack_into('<i', original, off + 1, target - (0x110000 + off + 5))
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, 0x400000)
    # Use flat 32-bit protected-mode segments, including a 32-bit stack.
    machine.mem_write(0x3000, struct.pack('<QQQ', 0, 0x00cf9b000000ffff, 0x00cf93000000ffff))
    machine.reg_write(r.UC_X86_REG_GDTR, (0, 0x3000, 23, 0))
    machine.reg_write(r.UC_X86_REG_CS, 8)
    for segment in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_SS):
        machine.reg_write(segment, 16)

    machine.mem_write(0x100000, bytes(code))
    machine.mem_write(0x110000, bytes(original))
    machine.mem_write(0x130000, image[0x88ad2:0x88ad2 + 233])
    machine.mem_write(0x140000, b'\xc3')
    allocations = []
    fail = False

    def allocate(uc, address, size, _):
        allocations.append(uc.reg_read(r.UC_X86_REG_EAX))
        uc.reg_write(r.UC_X86_REG_EAX, 0 if fail else 0x190000)

    machine.hook_add(UC_HOOK_CODE, allocate, begin=0x140000, end=0x140000)
    regs = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX,
            r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP, r.UC_X86_REG_ESP)
    rng = random.Random(0x63415)
    lines = [b'', b'one', b' one two ', b'"two words" three', b'a\t"b c" d',
             b'"unterminated', b'a\\"b c', b'"" ""', b'  \t  ']
    alphabet = b'abc  \t"\\'
    lines += [bytes(rng.choice(alphabet) for _ in range(rng.randrange(60))) for _ in range(300)]
    cases = 0
    for line in lines:
        for fail in (False, True):
            initial = [rng.getrandbits(32) for _ in regs]
            initial[-1] = 0x3ef000

            def run(entry):
                allocations.clear()
                machine.mem_write(0x180000, line + b'\0')
                machine.mem_write(0x181000, b'game.exe\0')
                machine.mem_write(0x14470, struct.pack('<II', 0x180000, 0x181000))
                machine.mem_write(0x1419c, bytes(8))
                machine.mem_write(0x28924c, bytes(8))
                machine.mem_write(0x190000, b'\xcc' * 1024)
                machine.mem_write(0x3ef000, struct.pack('<I', 0x120000))
                for reg, value in zip(regs, initial):
                    machine.reg_write(reg, value)
                machine.reg_write(r.UC_X86_REG_EFLAGS, 0x202)
                machine.emu_start(entry, 0x120000, count=20000)
                if machine.reg_read(r.UC_X86_REG_EIP) != 0x120000:
                    raise ValueError(f'Execution did not return: {machine.reg_read(r.UC_X86_REG_EIP):#x}')
                return (tuple(machine.reg_read(reg) for reg in regs), tuple(allocations),
                        bytes(machine.mem_read(0x1419c, 8)), bytes(machine.mem_read(0x28924c, 8)),
                        bytes(machine.mem_read(0x190000, 1024)))

            a, b = run(0x100000), run(0x110000)
            if a != b:
                raise ValueError(f'Argument initialization mismatch: {line!r}, failure={fail}, registers={a[0]} vs {b[0]}, allocations={a[1]} vs {b[1]}, globals={a[2:4]} vs {b[2:4]}, memory={a[4][:32].hex()} vs {b[4][:32].hex()}')
            cases += 1
    print(f'PASS: {cases} argument initialization comparisons')


if __name__ == '__main__':
    main()
