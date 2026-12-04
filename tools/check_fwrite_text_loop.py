"""Check the full fwrite text loop; fputc and flush are modeled at ABI boundaries."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
)
from check_runtime_copy_interiors import mutate_code
from check_fwrite_header import mutate_private_external
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

ORIGIN, RAW = 0x60944, 0x85f44
START, STOP = ORIGIN + 0x15c, ORIGIN + 0x1bd
FPUTC, FLUSH = FUNCTION_ADDRESSES['fputc_'], FUNCTION_ADDRESSES['flush_stream_']
STACK, STREAM, SOURCE = 0x300020, 0x310000, 0x320000
MODES = (0, 1, 4, 5, 0x42, 0xa7, 0xfa, 0xff)


def expected_trace(mode, statuses, payload, mode_update):
    low_status = 2
    accesses = [(True, STREAM + 13, 1, mode)]
    changed = bool(mode & 4)
    if changed:
        cleared = mode & ~5
        mode = cleared | 1
        accesses.extend([(False, STREAM + 13, 1, cleared), (False, STREAM + 13, 1, mode)])
    emitted = []
    written = 0
    for offset, (status, byte) in enumerate(zip(statuses, payload)):
        accesses.extend([
            (True, STACK + 4, 4, SOURCE + offset),
            (True, SOURCE + offset, 1, byte),
            (False, STACK + 4, 4, SOURCE + offset + 1),
        ])
        emitted.append(byte)
        low_status = 2 | status
        if mode_update is not None:
            mode = mode_update
        accesses.append((True, STREAM + 12, 1, low_status))
        if status & 0x30:
            break
        accesses.extend([(True, STACK + 12, 4, written), (False, STACK + 12, 4, written + 1)])
        written += 1
    if changed:
        accesses.append((True, STREAM + 13, 1, mode))
        cleared = mode & ~5
        mode = cleared | 4
        accesses.extend([(False, STREAM + 13, 1, cleared), (False, STREAM + 13, 1, mode)])
    return accesses, emitted, written, mode, low_status, int(changed)


def exercise(code, mode, statuses, payload, mode_update):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for page in (0x60000, 0x64000, 0x300000, STREAM, SOURCE):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(START, code)
    cpu.mem_write(FPUTC, b'\xc3')
    cpu.mem_write(FLUSH, b'\xc3')
    cpu.mem_write(SOURCE, payload)
    stream = bytes(range(12)) + bytes([2, mode]) + bytes(range(14, 32))
    frame = pack('<6I', 1, SOURCE, 0x30, 0, 0x76543210, 0xAA55AA55) + bytes(range(12))
    cpu.mem_write(STREAM, stream)
    cpu.mem_write(STACK, frame)
    for register, value in (
        (UC_X86_REG_EAX, 0x30), (UC_X86_REG_EBX, len(payload)),
        (UC_X86_REG_ECX, 0x13572468), (UC_X86_REG_EDX, 2),
        (UC_X86_REG_ESI, 0xABCD1234), (UC_X86_REG_EDI, 0x1234ABCD),
        (UC_X86_REG_EBP, STREAM), (UC_X86_REG_ESP, STACK),
    ):
        cpu.reg_write(register, value)
    accesses, emitted, flushes = [], [], []

    def trace(machine, access, address, size, value, _):
        if address == STACK - 4:
            return  # The only out-of-frame stack word holds the call return address.
        if access == UC_MEM_READ:
            value = int.from_bytes(machine.mem_read(address, size), 'little')
        accesses.append((access == UC_MEM_READ, address, size, value))

    def call(machine, address, size, _):
        if address in (FPUTC, FLUSH):
            assert machine.reg_read(UC_X86_REG_ESP) == STACK - 4
            assert machine.mem_read(STACK - 4, 4) == pack("<I", ORIGIN + (0x18e if address == FPUTC else 0x1bd))
        if address == FPUTC:
            count = len(emitted)
            assert count < len(payload)
            assert machine.reg_read(UC_X86_REG_EDX) == STREAM
            assert machine.reg_read(UC_X86_REG_EBX) == len(payload)
            emitted.append(machine.reg_read(UC_X86_REG_EAX))
            assert unpack('<I', machine.mem_read(STACK + 4, 4))[0] == SOURCE + count + 1
            machine.mem_write(STREAM + 12, bytes([2 | statuses[count]]))
            if mode_update is not None:
                machine.mem_write(STREAM + 13, bytes([mode_update]))
            machine.reg_write(UC_X86_REG_EAX, 0x13579BDF)
            machine.reg_write(UC_X86_REG_EDX, 0x2468ACE0)
            machine.reg_write(UC_X86_REG_EFLAGS, 0x202)
        elif address == FLUSH:
            assert machine.reg_read(UC_X86_REG_EAX) == STREAM
            flushes.append(machine.mem_read(STREAM + 13, 1)[0])
            machine.reg_write(UC_X86_REG_EAX, 0x89ABCDEF)
            machine.reg_write(UC_X86_REG_EFLAGS, 0x202)

    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, trace)
    cpu.hook_add(UC_HOOK_CODE, call)
    cpu.emu_start(START, STOP, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK and cpu.reg_read(UC_X86_REG_EBP) == STREAM
    assert cpu.reg_read(UC_X86_REG_ESI) == 0xABCD1234
    expected_accesses, expected_bytes, written, final_mode, low_status, changed = expected_trace(
        mode, statuses, payload, mode_update,
    )
    assert cpu.reg_read(UC_X86_REG_EDI) == changed
    assert emitted == expected_bytes and accesses == expected_accesses
    assert flushes == ([final_mode] if changed else [])
    assert cpu.mem_read(STREAM, len(stream)) == stream[:12] + bytes([low_status, final_mode]) + stream[14:]
    assert cpu.mem_read(STACK, len(frame)) == (
        frame[:4] + pack('<I', SOURCE + len(expected_bytes)) + frame[8:12] + pack('<I', written) + frame[16:]
    )


def check(image,obj):
    address=ORIGIN+0x17a
    code,refs=bind_leaf_details(obj,'fwrite_text_loop_',DATA_OFFSETS,address=address,functions=FUNCTION_ADDRESSES)
    assert len(code)==67 and code==image[RAW+0x17a:RAW+0x1bd] and not refs
    verify_leaf_relocations(code,refs,read_le_fixups(image)['pointers'],address)
    original=image[RAW+0x15c:RAW+0x1bd]
    hybrid=original[:30]+code
    status_cases=((0,),(0x10,),(0x20,),(0x30,),(0,0,0,0),
                  (0,0x10,0,0),(0,0x20,0,0),(0,0,0x30,0))
    cases=tuple(product(MODES,status_cases,(None,0x51,0xb6)))
    for mode,statuses,mode_update in cases:
        payload=bytes((0,1,0x80,0xff)[:len(statuses)])
        for body in (original,hybrid):
            exercise(body,mode,statuses,payload,mode_update)
    for corrupt in (mutate_code(obj,0,0x52),mutate_code(obj,496,0xcb),mutate_private_external(obj)):
        try:
            bind_leaf_details(corrupt,'fwrite_text_loop_',DATA_OFFSETS,address=address,functions=FUNCTION_ADDRESSES)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else:
            raise AssertionError('Private context mutation accepted')
    print(f'PASS:67 exact bytes, typed LE checked,{len(cases)} original/C complete text loops,3 context negatives;I/O modeled')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
