"""Run the whole text archive object with its real tick conversion."""
import argparse
from pathlib import Path
from struct import pack, pack_into, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details,
                           verify_leaf_relocations)


STACK, STOP = 0x3ff000, 0x3fff00
ENTRY, LENGTH = 0x3803e, 334
EAX, EDX, EBX = reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX
ESP, EIP = reg.UC_X86_REG_ESP, reg.UC_X86_REG_EIP
SAVED = (EDX, EBX, reg.UC_X86_REG_ECX, reg.UC_X86_REG_EBP, reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI)
ARCHIVE = ('open_text_archive_', 'close_text_archive_', 'select_item_')


def data(name):
    return DS + DATA_OFFSETS['_' + name]


def exercise(memory, pieces):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    for pc, code in pieces.items():
        cpu.mem_write(pc, code)
    read, write = cpu.reg_read, cpu.reg_write
    visited, events = set(), []

    def get(name):
        return unpack('<i', cpu.mem_read(data(name), 4))[0]

    def put(name, value):
        cpu.mem_write(data(name), pack('<i', value))

    def trace(machine, address, size, user):
        visited.add(address)

    def handle(machine, address, size, name):
        if name == 'open':
            assert get('text_archive_open') == 0
            filename, flags = unpack('<II', cpu.mem_read(read(ESP) + 4, 8))
            assert filename == data('text_archive_filename') and flags == 0x200
            value = descriptor
        elif name == 'report_game_error':
            events.append((name, read(EAX)))
            machine.emu_stop()  # The real error handler exits.
            return
        else:
            assert read(EAX) == 91
            if name == 'lseek':
                assert read(EBX) == 0 and read(EDX) == 46 * get('text_archive_index')
                value = -1 if bad_seek else read(EDX)
            elif name == 'read':
                assert read(EDX) == data('text_archive_record') and read(EBX) == 46
                value = next(lengths)
                if value > 0:
                    cpu.mem_write(read(EDX), b'R' * value)
            else:
                assert name == 'close'
                value = 0
        events.append((name, value))
        write(EAX, value & 0xffffffff)

    cpu.hook_add(UC_HOOK_CODE, trace, begin=ENTRY, end=ENTRY + LENGTH - 1)
    for name in ('open', 'report_game_error', 'lseek', 'read', 'close'):
        pc = FUNCTION_ADDRESSES[name + '_']
        cpu.mem_write(pc, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, handle, user_data=name, begin=pc, end=pc)

    def run(symbol, argument=0, error=None):
        events.clear()
        for i, r in enumerate(SAVED):
            write(r, 0xdead0100 + i)
        write(EAX, argument & 0xffffffff)
        write(ESP, STACK)
        cpu.mem_write(STACK, pack('<I', STOP))
        cpu.emu_start(LEAVES[symbol][0] - 0x25600, STOP, count=1000)
        if error:
            assert events[-1] == ('report_game_error', data(error))
            return
        assert read(EIP) == STOP and read(ESP) == STACK + 4
        assert all(read(r) == 0xdead0100 + i for i, r in enumerate(SAVED))
        return read(EAX)

    descriptor, bad_seek = -1, False
    put('text_archive_open', 1)
    put('text_archive_records', 25)
    assert run(ARCHIVE[0]) == 0xffffffff and events == [('open', -1)]
    assert get('text_archive_handle') == -1 and get('text_archive_records') == 25
    assert run(ARCHIVE[1]) == 1 and not events

    descriptor = 91
    for samples in ((0,), (46, -1), (46, 46, 11)):
        lengths = iter(samples)
        assert run(ARCHIVE[0]) == 1
        assert events == [('open', 91)] + [('read', n) for n in samples]
        assert get('text_archive_open') == 1 and get('text_archive_index') == -1
        assert get('text_archive_records') == len(samples) - 1

    for item in (-1, 3):
        assert run(ARCHIVE[2], item) == 0xffffffff and not events
        assert get('text_archive_index') == -1

    # The upper bound is inclusive. Cached selection returns 1 and still
    # refreshes the timer. Start just below wrap to exercise 32-bit addition.
    for item in (0, 2):
        put('totalclock', -5)
        lengths = iter([46])
        assert run(ARCHIVE[2], item) == item
        assert events == [('lseek', 46 * item), ('read', 46)]
        assert get('active_text_message') == data('text_archive_record') + 4
        assert get('text_message_timeout') == 355
        put('totalclock', 87)
        assert run(ARCHIVE[2], item) == 1 and not events
        assert get('text_message_timeout') == 447

    bad_seek = True
    run(ARCHIVE[2], 0, 'text_seek_error')
    assert events[:-1] == [('lseek', -1)]
    bad_seek, lengths = False, iter([45])
    run(ARCHIVE[2], 1, 'text_read_error')
    assert events[:-1] == [('lseek', 46), ('read', 45)]
    assert run(ARCHIVE[1]) == 1 and events == [('close', 0)]
    assert get('text_archive_open') == 0 and get('text_archive_handle') == 91
    assert run(ARCHIVE[2], 0) == 0xffffffff and not events
    assert get('text_message_timeout') == 447
    ins = Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(memory[ENTRY:ENTRY + LENGTH], ENTRY)
    assert {pc for pc, _, _, _ in ins} == visited


def check(executable, build):
    memory = image(executable)
    pointers = read_le_fixups(executable)['pointers']
    pieces = {}
    for unit, symbols in [('itemsel', ARCHIVE), ('distime', ['dispatch_ticks_'])]:
        obj = (build / (unit + '.obj')).read_bytes()
        for symbol in symbols:
            offset, size = LEAVES[symbol]
            address = offset - 0x25600
            code, refs = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=address,
                                           functions=FUNCTION_ADDRESSES)
            assert code == executable[offset:offset + size]
            verify_leaf_relocations(code, refs, pointers, address)
            placed = bytearray(code)
            for site, target in refs.items():
                pack_into('<I', placed, site, DS + target)
            assert placed == memory[address:address + size]
            pieces[address] = bytes(placed)
    exercise(memory, {})
    exercise(memory, pieces)
    print('PASS: all text archive instructions, actual tick conversion, partial reads, '
          'cached messages, overflow, errors and saved registers. File calls modeled.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
