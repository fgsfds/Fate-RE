"""Exercise stack-register arithmetic, comparisons and slot addressing in the x87 emulator."""
import argparse
from pathlib import Path
import struct

from unicorn import x86_const as r

from check_x87_memory import (FRAME, STACK, STOP, OPERAND, ES_BASE, SS_BASE, HELPERS, LOAD_STATES,
                              call, checked_entry, exercise as load, machine, reach)
from verify_c_leaf import FUNCTION_ADDRESSES


UNARY = {'fxam': 'classify_x87', 'frndint': 'round_to_integer', 'fchs': None, 'fabs': None,
         'f2xm1': 'exp2_minus_one', 'fsqrt': 'square_root', 'fsin': 'sine', 'fcos': 'cosine'}
COMPARE = {'fcom_sti': 'fpud8reg', 'fucom_sti': 'fpuddreg',
           'fcomp_sti': 'fpud8reg', 'fucomp_sti': 'fpuddreg'}
BINARY = {f'f{op}_sti_st0': name for op, name in HELPERS.items() if op not in ('com', 'comp')}
TOP_RESULT = {f'f{op}_st0_sti': name for op, name in HELPERS.items() if op not in ('com', 'comp')}
POP = {f'f{op}p': name for op, name in HELPERS.items() if op not in ('com', 'comp')}
REAL = {'fst_m32real': 'fpustor', 'fstp_m32real': 'fpustor',
        'fst_m64real': 'fpudstr', 'fstp_m64real': 'fpudstr'}
INTEGER = {'fistp_m16int': 'fpwm16c', 'fist_m16int': 'fpwm16c',
           'fistp_m32int': 'fpuimm', 'fist_m32int': 'fpuimm', 'store_integer_low_dword': 'fpwmemc'}


def store(cpu, address, op, top, other, control):
    eax, edx = r.UC_X86_REG_EAX, r.UC_X86_REG_EDX
    write, read = cpu.reg_write, cpu.reg_read
    # Include guard bytes on both sides of the memory destination.
    output = bytearray(b'\x55' * 10)
    cpu.mem_write(ES_BASE + OPERAND - 1, bytes(output))
    end = 'mark_empty_and_pop' if op.startswith(('fistp', 'fstp', 'store_')) else 'decode_next'
    if op in REAL:
        double = op.endswith('64real')
        address = call(cpu, address, 'pack_double' if double else 'pack_single')
        assert read(eax) == top
        write(eax, 0xf1235678)
        write(edx, 0x40abcdef)
        struct.pack_into('<I', output, 1, read(eax))
        if double:
            struct.pack_into('<I', output, 5, read(edx))
    else:
        preserve = op.startswith('fist_')
        saved = 12 if preserve else 0
        address = call(cpu, address, 'round_to_integer', saved)
        assert read(eax) == top and (read(edx) & 0xffff) == (control & 0xc00)
        if preserve:
            cpu.mem_write(top, b'\xfa' * 10)
        write(eax, 0xf1e2d3c4)
        pack = 'pack_unsigned_integer' if op.startswith('store_') else 'pack_signed_integer'
        address = call(cpu, address, pack, saved)
        assert read(eax) == top
        value = (-32769, -32768, -1, 0, 1, 32767, 32768, 0x76543210)[other]
        write(eax, value & 0xffffffff)
        if op.endswith('16int'):
            struct.pack_into('<h', output, 1, value if -32768 <= value <= 32767 else -32768)
        else:
            struct.pack_into('<i', output, 1, value)
    return address, end, output


def exercise(cpu, address, op, slot, other):
    eax, edx, ebx = r.UC_X86_REG_EAX, r.UC_X86_REG_EDX, r.UC_X86_REG_EBX
    esi, edi, ebp, esp = r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP, r.UC_X86_REG_ESP
    write, read = cpu.reg_write, cpu.reg_read
    control = 0xf3ff | ((other & 3) << 10)
    frame = bytearray((i * 17 + other * 71) & 255 for i in range(128))
    struct.pack_into('<H', frame, 0, control)
    struct.pack_into('<I', frame, 0x76, STOP)
    cpu.mem_write(FRAME, bytes(frame))
    source = 10 * other if op in BINARY or op in TOP_RESULT or op in POP or op in COMPARE else OPERAND
    for reg, val in ((ebp, FRAME), (edi, 10 * slot), (esi, source), (esp, STACK),
                     (eax, 0x11223344), (edx, 0x778899aa), (ebx, 0xffeeddcc)):
        write(reg, val)
    top = FRAME + 0x1c + slot * 10
    peer = FRAME + 0x1c + other * 10
    end = 'decode_next'
    if op in UNARY:
        if UNARY[op]:
            address = call(cpu, address, UNARY[op])
            assert read(eax) == top
            if op == 'frndint':
                assert (read(edx) & 0xffff) == (control & 0xc00)
            elif op != 'fxam':
                end = None
        else:
            sign = top - FRAME + 9
            if op == 'fabs':
                frame[sign] &= 0x7f
            else:
                frame[sign] ^= 0x80
    elif op == 'fnstcw':
        output = bytearray(b'\x55' * 4)
        cpu.mem_write(ES_BASE + OPERAND - 1, bytes(output))
        struct.pack_into('<H', output, 1, control)
    elif op == 'fnclex':
        frame[4] = 0
        frame[5] &= 0x7f
    elif op == 'fnstsw_ax':
        cpu.mem_write(SS_BASE + STACK + 0x28, b'\x00' * 4)
    elif op in TOP_RESULT:
        address = call(cpu, address, TOP_RESULT[op])
        expected = (peer, top) if op.startswith(('fsubr', 'fdivr')) else (top, peer)
        assert (read(eax), read(edx)) == expected and read(ebx) == top
        end = None
    elif op in BINARY or op in POP:
        address = call(cpu, address, POP[op] if op in POP else BINARY[op])
        expected = (top, peer) if op.startswith(('fsubr', 'fdivr')) else (peer, top)
        assert (read(eax), read(edx)) == expected and read(ebx) == peer
        if op in POP:
            # Simulate a result at the destination before the pop resumes.
            value = bytes(range(10, 20))
            cpu.mem_write(peer, value)
            frame[peer - FRAME:peer - FRAME + 10] = value
            status, = struct.unpack_from('<H', frame, 4)
            tags, = struct.unpack_from('<H', frame, 8)
            next_slot = (slot + 1) % 8
            struct.pack_into('<H', frame, 4, (status & 0xc7ff) | (next_slot << 11))
            struct.pack_into('<H', frame, 8, tags | (3 << (slot * 2)))
            slot = next_slot
        end = None
    elif op in COMPARE:
        address = call(cpu, address, 'compare_extended')
        assert (read(eax), read(edx)) == (top, peer)
        write(eax, 0x4100)
        end = 'update_flags_pop' if op.endswith('p_sti') else 'update_flags'
    else:
        address, end, output = store(cpu, address, op, top, other, control)
    reach(cpu, address, FUNCTION_ADDRESSES[end] if end else STOP)
    if op in COMPARE:
        assert read(eax) == 0x4100
    if op == 'fnstsw_ax':
        assert cpu.mem_read(SS_BASE + STACK + 0x28, 4) == frame[4:6] + b'\x00\x00'
    if op in REAL or op in INTEGER or op == 'fnstcw':
        assert cpu.mem_read(ES_BASE + OPERAND - 1, len(output)) == output
    assert cpu.mem_read(FRAME, len(frame)) == frame
    frame_base = STACK if op == 'fnstsw_ax' else FRAME
    assert (read(esp), read(ebp), read(edi), read(esi)) == (STACK, frame_base, 10 * slot, source)


def check(exe, build):
    cpu = machine(exe)
    registers = [*UNARY, *BINARY, 'fnstcw', 'fnclex', 'fnstsw_ax']
    entries = dict.fromkeys(registers, 'fpuentr') | COMPARE | REAL | INTEGER
    entries.update(dict.fromkeys(TOP_RESULT, 'fpud8reg'))
    entries.update({op: 'fpuamp' if op in ('faddp', 'fmulp') else 'fpusdp' for op in POP})
    cases = 0
    for op, unit in entries.items():
        name = ('x87_target_' if op in POP or op in TOP_RESULT or op in COMPARE else '') + op + '_'
        address = checked_entry(exe, build, unit, name)
        for slot in range(8):
            for other in range(8):
                try:
                    exercise(cpu, address, op, slot, other)
                except AssertionError as error:
                    raise AssertionError((op, slot, other)) from error
                cases += 1
    for name, unit, kind, converter in (
            ('fild_m16int_', 'fpwm16c', 'm16int', 'extend_integer'),
            ('fild_m32int_', 'fpuimm', 'm32int', 'extend_integer'),
            ('load_integer_low_dword_', 'fpwm16c', 'm32int', 'extend_unsigned_entry')):
        address = checked_entry(exe, build, unit, name)
        for slot in range(8):
            for bits in (0x7fff7fff, 0x80008000):
                for initial in LOAD_STATES:
                    try:
                        load(cpu, address, kind, 'ld', slot, bits, converter, initial)
                    except AssertionError as error:
                        raise AssertionError((name, slot, hex(bits), initial)) from error
                    cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.build)} x87 register and store cases')
