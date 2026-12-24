"""Exercise register and memory transfers with separate DS, ES and SS bases."""
import argparse
from pathlib import Path
import random
import struct

from unicorn import x86_const as r

from bind_x87_dispatch import DISPATCH_TABLES, bind_x87_dispatch, target_addresses
from check_x87_memory import (ES_BASE, FRAME, LOAD_STATES, OPERAND, STACK,
                              call, checked_entry, machine, reach)
from verify_c_leaf import FUNCTION_ADDRESSES, X87_EXTENDED_HANDLERS


SECONDARY = {
    'fnop': {0: 'fnop'},
    'fucompp': {1: 'fucompp'},
    'fpu_control': {2: 'fnclex', 3: 'reset_emulator'},
    'fcompp': {1: 'fcompp'},
    'fnstsw': {0: 'fnstsw_ax'},
}


def check_secondary(cpu, build):
    """Check both the OMF pointers and the decoder jumps, including reserved slots."""
    code, _ = bind_x87_dispatch((build / 'fpudisp.obj').read_bytes())
    targets = target_addresses()
    tested = set()
    for label, offset, table, size in DISPATCH_TABLES:
        if label not in SECONDARY:
            continue
        tested.add(label)
        assert size == 32
        for index in range(8):
            name = SECONDARY[label].get(index, 'skip_register_operation')
            target = targets[name]
            assert struct.unpack_from('<I', code, offset + index * 4)[0] == target - 0x10000
            cpu.reg_write(r.UC_X86_REG_EBX, index)
            cpu.emu_start(table - 8, target, count=1)
            assert cpu.reg_read(r.UC_X86_REG_EIP) == target
    assert tested == set(SECONDARY)
    return len(tested) * 8


def exercise(cpu, address, op, slot, peer, initial, rng):
    write, read = cpu.reg_write, cpu.reg_read
    eax, edx = r.UC_X86_REG_EAX, r.UC_X86_REG_EDX
    esi, edi = r.UC_X86_REG_ESI, r.UC_X86_REG_EDI
    esp, ebp = r.UC_X86_REG_ESP, r.UC_X86_REG_EBP
    frame = bytearray(rng.randbytes(128))
    status, tags = initial
    struct.pack_into('<H', frame, 4, status)
    struct.pack_into('<H', frame, 8, tags)
    cpu.mem_write(FRAME, bytes(frame))
    operand = bytearray(b'\x5a' + rng.randbytes(10) + b'\xa5')
    cpu.mem_write(ES_BASE + OPERAND - 1, bytes(operand))
    source = OPERAND if op.endswith('m80real') else 10 * peer
    ecx = rng.getrandbits(32)
    for reg, value in ((esp, STACK), (ebp, FRAME), (edi, 10 * slot), (esi, source),
                       (r.UC_X86_REG_ECX, ecx), (eax, rng.getrandbits(32)),
                       (edx, rng.getrandbits(32)), (r.UC_X86_REG_EBX, rng.getrandbits(32))):
        write(reg, value)
    top = 0x1c + 10 * slot
    other = 0x1c + 10 * peer
    end = 'decode_next'
    if op in ('fld_sti', 'fld_m80real'):
        value = frame[other:other+10] if op == 'fld_sti' else operand[1:11]
        slot = (slot - 1) & 7
        dest = 0x1c + 10 * slot
        frame[dest:dest+10] = value
        status = (status & 0xc7ff) | (slot << 11)
        tags &= ~(3 << (2 * slot))
    elif op == 'fxch_sti':
        frame[top:top+10], frame[other:other+10] = frame[other:other+10], frame[top:top+10]
        source = FRAME + other
    elif op == 'ffree_sti':
        tags |= 3 << (2 * peer)
    elif op in ('fst_sti', 'fstp_sti'):
        frame[other:other+10] = frame[top:top+10]
        tags &= ~(3 << (2 * peer))
        if op == 'fstp_sti':
            end = 'mark_empty_and_pop'
    elif op == 'fstp_m80real':
        operand[1:11] = frame[top:top+10]
        end = 'mark_empty_and_pop'
    else:
        assert op in ('fcompp', 'fucompp')
        frame[0x6c:0x76] = frame[top:top+10]
        tags |= 3 << (2 * slot)
        slot = (slot + 1) & 7
        status = (status & 0xc7ff) | (slot << 11)
        address = call(cpu, address, 'compare_extended')
        assert (read(eax), read(edx)) == (FRAME + 0x6c, FRAME + 0x1c + 10 * slot)
        write(eax, 0x4100)
        end = 'update_flags_pop'
    struct.pack_into('<H', frame, 4, status)
    struct.pack_into('<H', frame, 8, tags)
    reach(cpu, address, FUNCTION_ADDRESSES[end])
    if end == 'update_flags_pop':
        assert read(eax) == 0x4100
    assert cpu.mem_read(FRAME, len(frame)) == frame
    assert cpu.mem_read(ES_BASE + OPERAND - 1, len(operand)) == operand
    assert read(r.UC_X86_REG_ECX) == ecx
    assert (read(esp), read(ebp), read(edi), read(esi)) == (STACK, FRAME, 10 * slot, source)


def check(exe, build):
    cpu = machine(exe)
    rng = random.Random(0x87)
    cases = check_secondary(cpu, build)
    entries = dict.fromkeys(X87_EXTENDED_HANDLERS, 'fpuxfer')
    entries.update({f'x87_target_{op}_': 'fpuddreg' for op in ('ffree_sti', 'fst_sti', 'fstp_sti')})
    for symbol, unit in entries.items():
        address = checked_entry(exe, build, unit, symbol)
        op = symbol.removeprefix('x87_target_').removesuffix('_')
        for slot in range(8):
            for peer in range(8):
                for initial in (*LOAD_STATES, *((rng.getrandbits(16), rng.getrandbits(16)) for _ in range(8))):
                    try:
                        exercise(cpu, address, op, slot, peer, initial, rng)
                    except AssertionError as error:
                        raise AssertionError((op, slot, peer, initial)) from error
                    cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.build)} x87 transfer and dispatch cases')
