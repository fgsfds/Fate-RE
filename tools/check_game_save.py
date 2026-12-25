"""Run both complete slot routines with modeled file I/O and real crusher wrappers."""
import argparse
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_GDTR, UC_X86_REG_DS,
    UC_X86_REG_ES, UC_X86_REG_SS,
)

import verify_c_leaf as v
from check_crushers import checked_image
from check_save_field_io import loaded_data
from check_save_players_finish import EXTENT, REGS, STACK, STOP, STREAM, guards, returned
from check_start_hook import DS
from le_fixups import read_le_fixups
from verify_animation_defaults import SLOT_PUBLICS, verify_slot_strings
from verify_shared_data import check_bindings

ARGS = UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX
MASK = 0xffffffff
SLOTS = (('loadslot', 'read_game_data_', 254), ('saveslot', 'write_game_data_', 253))


def offset(name):
    return v.DATA_OFFSETS['_' + name]


def linked_image(exe, build):
    memory = bytearray(checked_image(exe, (build / 'crushers.obj').read_bytes()))
    pointers = read_le_fixups(exe)['pointers']
    strings = verify_slot_strings(exe, (build / 'svtext.obj').read_bytes())
    ds = int(strings['ds_offset'], 16)
    for index, (unit, symbol, count) in enumerate(SLOTS):
        blob = (build / (unit + '.obj')).read_bytes()
        expected = [(name, 0) for name, _ in SLOT_PUBLICS[4*index:4*index+4]]
        check_bindings(unit, blob, ds, strings['bytes'], SLOT_PUBLICS, expected)
        start, size = v.LEAVES[symbol]
        entry = v.FUNCTION_ADDRESSES[symbol]
        assert entry == start - 0x25600
        code, refs = v.bind_leaf_details(blob, symbol, v.DATA_OFFSETS, address=entry,
                                        functions=v.FUNCTION_ADDRESSES)
        assert code == exe[start:start+size] and len(refs) == count
        v.verify_leaf_relocations(code, refs, pointers, entry)
        loaded, _ = v.bind_leaf_details(blob, symbol, loaded_data(), address=entry,
                                       functions=v.FUNCTION_ADDRESSES)
        assert loaded == memory[entry:entry+size]
        memory[entry:entry+size] = loaded
    return bytes(memory)


def layout(sectors, walls):
    """Use the independently audited transfer list as the oracle for both directions."""
    fixed = sorted((field['address'], field['name'], field['size'])
                   for routine in v.SAVE_IO_ROUTINES if routine['symbol'] == 'write_game_data'
                   for run in routine['runs'] for field in run['records'])
    fields = [('player_count', 2)]
    for _, name, size in fixed:
        fields.append((name, size))
        if name == 'numsectors':
            fields.append(('sector', sectors * 40))
        if name == 'numwalls':
            fields.append(('wall', walls * 32))
    fields.append(('crush_banks', 0x64c8))
    assert len(fields) == 237
    return fields


def state(memory, sectors, walls, players):
    data = bytearray(memory[DS:DS+EXTENT])
    for index, (name, size) in enumerate(layout(sectors, walls)):
        pos = offset(name)
        pattern = bytes((index * 7 + i * 31) & 255 for i in range(256))
        data[pos:pos+size] = (pattern * ((size + 255) // 256))[:size]
    chain = [-1] * 16
    for current, following in zip(players, players[1:]):
        chain[current] = following
    struct.pack_into('<h', data, offset('player_count'), len(players))
    struct.pack_into('<h', data, offset('first_player'), players[0] if players else -1)
    struct.pack_into('<16h', data, offset('next_player'), *chain)
    struct.pack_into('<h', data, offset('numsectors'), sectors)
    struct.pack_into('<h', data, offset('numwalls'), walls)
    struct.pack_into('<I', data, offset('totalclock'), 0xffffffda)
    struct.pack_into('<4I', data, offset('restore_addresses'), 0, MASK, 1, DS + offset('sector'))
    return data


def convert(words, sign):
    base = (DS + offset('sector')) * 4
    values = ((word + sign * base) & MASK for word in struct.unpack('<512I', words))
    return struct.pack('<512I', *values)


def exercise(memory, source, fields, players, slot, *, payload=None, opened=True, limit=None):
    reading = payload is not None
    direction = 'load' if reading else 'save'
    symbol = SLOTS[0 if reading else 1][1]
    entry = v.FUNCTION_ADDRESSES[symbol]
    target = 'fread_' if reading else 'fwrite_'
    expected = bytearray(source)
    if reading:
        # Use distinct initial values to catch transfers omitted by the reader.
        for name, size in fields:
            pos = offset(name)
            expected[pos:pos+size] = b'\xcd' * size
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x500000)
    cpu.mem_write(0, memory)
    # Native strlen reloads ES from DS.
    cpu.mem_write(0x1000, struct.pack('<QQQ', 0, 0x00cf9a000000ffff, 0x00cf92000000ffff))
    cpu.reg_write(UC_X86_REG_GDTR, (0, 0x1000, 23, 0))
    for reg in (UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS):
        cpu.reg_write(reg, 0x10)
    cpu.mem_write(DS-16, b'\x5a'*16 + bytes(expected) + b'\xa5'*16)
    frame = struct.pack('<I', STOP) + b'\xcc'*60
    cpu.mem_write(STACK-256, b'\x6c'*256 + frame)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    registers = {reg: 0xabc00000+i for i, reg in enumerate(REGS)}
    registers[UC_X86_REG_EAX] = slot
    for reg, value in registers.items():
        cpu.reg_write(reg, value)
    trace = []
    output = bytearray()
    transfers = cursor = 0
    suffix = f'.G{slot:02d}'.encode() + b'\0'

    def hook(m, address, size, name):
        nonlocal transfers, cursor
        esp = m.reg_read(UC_X86_REG_ESP)
        ret, = struct.unpack('<I', m.mem_read(esp, 4))
        a, d, b, c = (m.reg_read(reg) for reg in ARGS)
        if name == 'sprintf_':
            dest, pattern, index = struct.unpack('<3I', m.mem_read(esp + 4, 12))
            assert pattern == DS + offset(direction + '_slot_format') and index == slot
            assert m.mem_read(pattern, 7) == b'.G%.2i\0'
            m.mem_write(dest, suffix)
            result = 4
            trace.append('format')
        elif name == 'fopen_':
            assert m.mem_read(a, 13) == b'GAMEDATA' + suffix
            assert d == DS + offset(direction + '_mode')
            assert m.mem_read(d, 3) == (b'rb\0' if reading else b'wb\0')
            result = STREAM if opened else 0
            trace.append('open')
        elif name == target:
            field, width = fields[transfers]
            pos = offset(field)
            assert opened and (a, d, b, c) == (DS + pos, width, 1, STREAM), field
            amount = width if limit is None else min(width, max(0, limit - cursor))
            if reading:
                buffer = payload[cursor:cursor+amount]
                assert len(buffer) == amount
                if amount:
                    m.mem_write(a, buffer)
                    expected[pos:pos+amount] = buffer
                if field == 'restore_addresses':
                    expected[pos:pos+width] = convert(expected[pos:pos+width], 1)
            else:
                expected_field = expected[pos:pos+width]
                if field == 'restore_addresses':
                    expected_field = convert(expected_field, -1)
                actual = m.mem_read(a, width)
                assert actual == expected_field, field
                output.extend(actual[:amount])
            cursor += amount
            transfers += 1
            for reg in ARGS[1:]:
                m.reg_write(reg, 0xbad00000 + transfers)
            result = int(width > 0 and amount == width)
        elif name == 'initialize_board_entry_':
            trace.append((transfers, a))
            result = MASK
        else:
            assert name == 'fclose_' and a == STREAM and transfers == len(fields)
            trace.append('close')
            result = MASK if limit is not None else 0
        m.reg_write(UC_X86_REG_EAX, result)
        returned(m, esp, ret)

    for name in ('sprintf_', 'fopen_', target, 'initialize_board_entry_', 'fclose_'):
        address = v.FUNCTION_ADDRESSES[name]
        cpu.hook_add(UC_HOOK_CODE, hook, user_data=name, begin=address, end=address)
    cpu.emu_start(entry, STOP, count=50000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    events = ['format', 'open']
    if opened:
        assert transfers == len(fields)
        if reading:
            events.extend((4, player) for player in players)
        events.append('close')
        if reading:
            events.extend((len(fields), player) for player in players)
        message = b'Game loaded.\0' if reading else b'Game saved.\0'
        pos = offset('message_text')
        expected[pos:pos+len(message)] = message
        length = len(message) - 1
        expected[offset('message_length')] = length
        clock, = struct.unpack_from('<I', expected, offset('totalclock'))
        struct.pack_into('<I', expected, offset('message_deadline'), (clock + 360 + length*16) & MASK)
    else:
        assert transfers == 0
    assert trace == events
    registers[UC_X86_REG_EAX] = 0 if opened else MASK
    guards(cpu, expected, frame, registers, private=True)
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    memory = linked_image(args.exe.read_bytes(), args.build)
    for slot, sectors, walls, players in ((0, 0, 0, ()), (9, 3, 7, (15, 0, 6)),
                                         (99, 1024, 8192, (7,))):
        fields = layout(sectors, walls)
        data = state(memory, sectors, walls, players)
        case = memory, data, fields, players, slot
        stream = exercise(*case)
        assert len(stream) == sum(size for _, size in fields)
        exercise(*case, payload=stream)
        if slot == 9:
            exercise(*case, opened=False)
            exercise(*case, payload=b'', opened=False)
            index = fields.index(('restore_addresses', 2048))
            limit = sum(size for _, size in fields[:index]) + 27
            assert exercise(*case, limit=limit) == stream[:limit]
            exercise(*case, payload=stream[:limit], limit=limit)
    print('PASS: 3 slot round trips, failed opens and partial animation tables, 237 calls per path')


if __name__ == '__main__':
    main()
