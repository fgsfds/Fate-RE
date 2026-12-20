"""Exercise real-mode video buffer allocation, both far copies and the exit callback."""
import argparse
from collections import Counter
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn import x86_const as x86

from check_map_video_memory import EXIT, INT386, STACK, STOP, machine_for
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE = 0x43a50, 216
EAX, EBX, ECX, EDX = x86.UC_X86_REG_EAX, x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX, x86.UC_X86_REG_EDX
SAVED = (ECX, x86.UC_X86_REG_ESI, x86.UC_X86_REG_EDI, x86.UC_X86_REG_EBP)
BUFFER, PACKET = 0x360000, 0x350000
SELECTOR, SEGMENT = 0x83ff, 0xbfff
CALLS = {name: FUNCTION_ADDRESSES[name] for name in (
    'int386_', 'print_runtime_message_', 'exit_', 'register_exit_callback_',
    '_fmemcpy_', 'dpmi_real_mode_far_call_')}
PRINT = CALLS['print_runtime_message_']
REGISTER = CALLS['register_exit_callback_']
COPY, BIOS = CALLS['_fmemcpy_'], CALLS['dpmi_real_mode_far_call_']
FREE = FUNCTION_ADDRESSES['free_video_dos_memory_']
DATA = {name: DATA_OFFSETS[name] for name in (
    '_video_dos_allocation', '_video_dos_segment', '_video_dos_buffer_size', '_video_dos_allocation_error')}


def exercise(body, entry, visited, state, length, capacity):
    cpu = machine_for(body, entry)
    cached, failed = state == 'cached', state == 'failed'
    original = bytes(i % 251 for i in range(length))
    reply = bytes(b ^ 0x55 for b in original)
    cpu.mem_write(BUFFER - 2, b'XY' + original + b'ZT')
    cpu.mem_write(PACKET, pack('<7H', 0x4f00, 1, 2, 3, 4, 5, 6))
    allocation, segment = DS + DATA['_video_dos_allocation'], DS + DATA['_video_dos_segment']
    cpu.mem_write(allocation, pack('<I', SELECTOR if cached else 0))
    cpu.mem_write(segment, pack('<I', SEGMENT if cached else 0))
    cpu.mem_write(DS + DATA['_video_dos_buffer_size'], pack('<I', capacity))
    for reg, value in ((EAX, PACKET), (EDX, BUFFER), (EBX, length)):
        cpu.reg_write(reg, value)
    for n, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0x88880000 + n)
    if failed:
        expected = [INT386, PRINT, EXIT]
    else:
        expected = ([] if cached else [INT386, REGISTER]) + [COPY, BIOS, COPY]
    events = []
    dos = bytearray(length)

    def step(machine, pc, size, data):
        if entry <= pc < entry + SIZE:
            visited.add(pc - entry)
            return
        assert pc == expected[len(events)]
        events.append(pc)
        reg = machine.reg_read
        a, b, c, d = (reg(r) for r in (EAX, EBX, ECX, EDX))
        sp = reg(x86.UC_X86_REG_ESP)
        assert reg(x86.UC_X86_REG_ES) == reg(x86.UC_X86_REG_DS) == 0x10
        assert not reg(x86.UC_X86_REG_EFLAGS) & 0x400
        if pc == INT386:
            assert a == 0x31 and b == d == STACK - 56
            ax, bx = unpack('<2I', machine.mem_read(b, 8))
            assert ax & 0xffff == 0x100 and bx & 0xffff == (capacity + 15) // 16
            machine.mem_write(b, pack('<I', 0xeeee0000 | SEGMENT))
            machine.mem_write(b + 12, pack('<I', 0xdddd0000 | SELECTOR))
            machine.mem_write(b + 24, pack('<I', int(failed)))
            machine.reg_write(x86.UC_X86_REG_ES, 0x18)
            machine.reg_write(x86.UC_X86_REG_EFLAGS, reg(x86.UC_X86_REG_EFLAGS) | 0x400)
        elif pc == PRINT:
            message, = unpack('<I', machine.mem_read(sp + 4, 4))
            assert message == DS + DATA['_video_dos_allocation_error']
        elif pc == EXIT:
            assert a == 0
            machine.emu_stop()
        elif pc == REGISTER:
            assert a == FREE
            assert machine.mem_read(allocation, 4) == pack('<I', SELECTOR)
            assert machine.mem_read(segment, 4) == pack('<I', SEGMENT)
        elif pc == COPY:
            count, = unpack('<I', machine.mem_read(sp + 4, 4))
            assert count == length
            # The far pointer ABI uses DX:EAX and CX:EBX. The high
            # halves of the two selector registers are unspecified.
            if BIOS not in events:
                assert (d & 0xffff, a, c & 0xffff, b) == (SELECTOR, 0, 0x10, BUFFER)
                dos[:] = machine.mem_read(b, count)
            else:
                assert (d & 0xffff, a, c & 0xffff, b) == (0x10, BUFFER, SELECTOR, 0)
                machine.mem_write(a, bytes(dos))
        elif pc == BIOS:
            assert a == 0x10 and b == d == PACKET and c == STACK - 28
            assert machine.mem_read(c, 2) == pack('<H', SEGMENT)
            assert machine.mem_read(PACKET, 14) == pack('<7H', 0x4f00, 1, 2, 3, 4, 0, 6)
            assert dos == original
            dos[:] = reply
            machine.mem_write(PACKET, pack('<H', 0x004f))
            machine.mem_write(c, b'\xff' * 8)
        for name in (EAX, EBX, ECX, EDX):
            machine.reg_write(name, 0xabababab)

    for pc in CALLS.values():
        cpu.mem_write(pc, b'\xc2\x04\x00' if pc == COPY else b'\xc3')
    cpu.hook_add(UC_HOOK_CODE, step)
    cpu.emu_start(entry, STOP, count=256)
    assert events == expected
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == (EXIT if failed else STOP)
    assert cpu.mem_read(BUFFER - 2, length + 4) == b'XY' + (original if failed else reply) + b'ZT'
    assert cpu.mem_read(allocation, 4) == pack('<I', 0 if failed else SELECTOR)
    assert cpu.mem_read(segment, 4) == pack('<I', 0 if failed else SEGMENT)
    assert cpu.mem_read(STACK + 4, 16) == b'\xa5' * 16
    if not failed:
        assert cpu.mem_read(PACKET, 2) == pack('<H', 0x004f)
        assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
        for n, reg in enumerate(SAVED):
            assert cpu.reg_read(reg) == 0x88880000 + n


def check(executable, obj):
    def bind(entry, loaded):
        callback = {'free_video_dos_memory_': FREE if loaded else CODE_OFFSETS['free_video_dos_memory_']}
        local = {}
        data = {name: off + (DS if loaded else 0) for name, off in DATA.items()}
        body, refs = bind_leaf_details(obj, 'get_vesa_mode_info_', data, address=entry,
                                       functions=CALLS, absolute_code=callback, code_bindings=local)
        assert len(body) == SIZE and len(refs) == 9 and list(local.values()) == list(callback.values())
        return body, refs, local

    raw = ENTRY + 0x25600
    code, refs, local = bind(ENTRY, False)
    assert code == executable[raw:raw + SIZE]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY, code_bindings=local)
    original = bytes(image(executable)[ENTRY:ENTRY + SIZE])
    relocated = bind(ENTRY, True)[0]
    assert original == relocated
    other = 0x70000
    cases = [(state, n, capacity) for state in ('new', 'cached', 'failed')
             for n, capacity in ((1, 15), (17, 17), (256, 1024), (512, 512))]
    for entry, body in ((ENTRY, original), (ENTRY, relocated), (other, bind(other, True)[0])):
        insns = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(body, entry))
        expected = Counter(CALLS.values())
        expected[COPY] += 1
        assert Counter(int(op, 16) for _, _, ins, op in insns if ins == 'call') == expected
        visited = set()
        for case in cases:
            exercise(body, entry, visited, *case)
        assert len(visited) == 65 and visited == {pc - entry for pc, *_ in insns}
    print(f'PASS: {SIZE} bytes, eight DATA references, one CODE reference, seven calls and '
          f'{len(cases)} DOS buffer cases on original and two C placements')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
