"""Exercise the D9 register and reset handlers up to their helper boundaries."""
import argparse
from pathlib import Path
import struct

from unicorn import x86_const as r

from bind_x87_dispatch import DISPATCH_TABLES
from check_x87_memory import FRAME, LOAD_STATES, STACK, STOP, call, checked_entry, machine, reach
from verify_c_leaf import FUNCTION_ADDRESSES, X87_D9_HANDLERS, X87_STATE_HANDLERS

# The emulator's extended constants, ordered by the low opcode bits.
CONSTANTS = {
    'fld1': (0x8000000000000000, 0x3fff),
    'fldl2t': (0xd49a784bcd1b8afe, 0x4000),
    'fldl2e': (0xb8aa3b295c17f0bc, 0x3fff),
    'fldpi': (0xc900daa22168c235, 0x4000),
    'fldlg2': (0x9a209a84fbcff799, 0x3ffd),
    'fldln2': (0xb17217f7d1cf79ac, 0x3ffe),
    'fldz': (0, 0),
}
GROUPS = {
    'sign_test': {4: 'ftst'},
    'constant': dict(enumerate(CONSTANTS)),
    'd9_stack': {1: 'fyl2x', 2: 'fptan', 3: 'fpatan', 5: 'fprem1', 6: 'fdecstp', 7: 'fincstp'},
    'd9_math': {0: 'fprem', 1: 'fyl2xp1', 3: 'fsincos'},
    'fpu_control': {3: 'reset_emulator'},
}


def exercise(cpu, start, index, op, slot, peer):
    read, write = cpu.reg_read, cpu.reg_write
    eax, edx = r.UC_X86_REG_EAX, r.UC_X86_REG_EDX
    state = bytearray((i * 17 + peer * 71) & 255 for i in range(128))
    status, tags = LOAD_STATES[peer % len(LOAD_STATES)]
    struct.pack_into('<H', state, 4, status)
    struct.pack_into('<H', state, 8, tags)
    struct.pack_into('<I', state, 0x76, STOP)
    cpu.mem_write(FRAME, bytes(state))
    for reg, value in ((r.UC_X86_REG_ESP, STACK), (r.UC_X86_REG_EBP, FRAME),
                       (r.UC_X86_REG_EDI, slot * 10), (r.UC_X86_REG_ESI, peer * 10),
                       (r.UC_X86_REG_EBX, index), (eax, 0xdeadbeef), (edx, 0xaabbccdd)):
        write(reg, value)

    top = 0x1c + slot * 10
    end = FUNCTION_ADDRESSES['decode_next']
    if op == 'reset_emulator':
        struct.pack_into('<H', state, 0, 0x033f)
        status, tags, slot = 0, 0xffff, 0
        struct.pack_into('<I', state, 0x76, end)
    elif op == 'ftst':
        start = call(cpu, start, 'compare_extended')
        assert (read(eax), read(edx)) == (FRAME + top, FRAME + 0x6c)
        state[0x6c:0x76] = bytes(10)
        write(eax, 0x4100)
        end = FUNCTION_ADDRESSES['update_flags']
    elif op in ('fprem', 'fprem1'):
        start = call(cpu, start, 'partial_remainder')
        assert (read(eax), read(edx)) == (FRAME + top, FRAME + 0x1c + peer * 10)
        write(eax, 0xfffffff8 | peer)
        # Quotient bits 0, 1 and 2 map to C1, C3 and C0 respectively.
        status = (status & 0xb8ff) | ((peer & 1) << 9) | ((peer & 2) << 13) | ((peer & 4) << 6)
        end = STOP
    else:
        if op in ('fyl2x', 'fyl2xp1', 'fpatan'):
            tags |= 3 << (2 * slot)
            slot = (slot + 1) % 8
            helper = {'fyl2x': 'log2_multiply', 'fyl2xp1': 'log1p_multiply', 'fpatan': 'arctangent'}[op]
            start = call(cpu, start, helper)
            new_slot = FRAME + 0x1c + slot * 10
            if op == 'fpatan':
                assert (read(eax), read(edx), read(r.UC_X86_REG_EBX)) == (new_slot, FRAME + top, new_slot)
            else:
                assert (read(eax), read(edx)) == (FRAME + top, new_slot)
            end = STOP
        elif op in ('fincstp', 'fdecstp'):
            slot = (slot + (1 if op == 'fincstp' else -1)) % 8
        else:
            slot = (slot - 1) % 8
            new_top = 0x1c + slot * 10
            tags &= ~(3 << (2 * slot))
            if op in ('fptan', 'fsincos'):
                # Overwrite the input like the first helper. Cosine must see the saved original.
                original = state[top:top+10]
                if op == 'fsincos':
                    start = call(cpu, start, 'sine', saved=12)
                else:
                    start = call(cpu, start, 'tangent')
                assert read(eax) == FRAME + top
                state[top:top+10] = b'SIN_OR_TAN'
                cpu.mem_write(FRAME + top, bytes(state[top:top+10]))
                write(eax, 0xdead0001)
                if op == 'fsincos':
                    start = call(cpu, start, 'cosine')
                    assert read(eax) == FRAME + new_top
                    assert cpu.mem_read(FRAME + new_top, 10) == original
                    state[new_top:new_top+10] = original
            if op != 'fsincos':
                constant = 'fld1' if op == 'fptan' else op
                struct.pack_into('<QH', state, new_top, *CONSTANTS[constant])
                if op == 'fldz':
                    tags |= 1 << (2 * slot)
        status = (status & 0xc7ff) | (slot << 11)
    struct.pack_into('<H', state, 4, status)
    struct.pack_into('<H', state, 8, tags)
    reach(cpu, start, end)
    if op == 'ftst':
        assert read(eax) == 0x4100
    if op == 'reset_emulator':
        assert read(edx) == end and read(eax) == 0xdeadbeef
    assert read(r.UC_X86_REG_ESP) == STACK and read(r.UC_X86_REG_EBP) == FRAME
    assert read(r.UC_X86_REG_EDI) == slot * 10
    assert cpu.mem_read(FRAME, len(state)) == state


def check(exe, build):
    cpu = machine(exe)
    cases = 0
    tested = set()
    for group, _, table, _ in DISPATCH_TABLES:
        for index, op in GROUPS.get(group, {}).items():
            symbol = f'x87_target_{op}_'
            unit = 'fpurstat' if symbol in X87_STATE_HANDLERS else 'fpud9reg'
            address = checked_entry(exe, build, unit, symbol)
            assert struct.unpack('<I', cpu.mem_read(table + 4 * index, 4))[0] == address
            tested.add(symbol)
            for slot in range(8):
                for peer in range(8):
                    try:
                        exercise(cpu, table - 8, index, op, slot, peer)
                    except AssertionError as error:
                        raise AssertionError((op, slot, peer)) from error
                    cases += 1
    assert tested == X87_D9_HANDLERS.keys() | X87_STATE_HANDLERS.keys()
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.build)} x87 D9 and reset cases')
