"""Exercise the simulation timer with recorded I/O and independent packet expectations."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EIP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)

SYMBOL = 'faketimerhandler_'
ENTRY = FUNCTION_ADDRESSES[SYMBOL]
STACK, STOP = 0x3ff000, 0x3fff00
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
CALLEES = ('receive_packets', 'getoutputcirclesize', 'collect_input', 'sendpacket', 'snapshot_input')


def data(name):
    return DS + DATA_OFFSETS['_' + name]


def cases():
    yield 'early', dict(clock=102)
    yield 'paused', dict(enabled=0)
    yield 'queue full', dict(depth=16)
    yield 'queue above limit', dict(depth=17)
    yield 'last free slot', dict(depth=15)
    yield 'tick rollover', dict(last=0xfffffffe, clock=1)
    yield 'signed comparison', dict(last=0x7ffffffd, clock=0x7fffffff)
    for mask in range(32):
        yield f'client {mask}', dict(players=(4, 7), local=7, network=1, mask=mask)
    for count in (1, 2, 3, 4, 15, 16):
        # Nonconsecutive slots distinguish player number from packet order.
        order = tuple((3 + 5*i) % 16 for i in range(count))
        for events in ((), (0x807f, 0xaa01, 0xffff)):
            yield f'host {count} players {len(events)} events', dict(
                players=order, local=order[0], network=1, events=events)
    for value in (-121, -120, -112, -111, 0, 110, 111, 112, 119, 120):
        for local in (0, 3):
            yield f'local {local} motion {value}', dict(
                players=(0, 3), local=local, motion=value, cycle=local == 3)


def run_case(machine, *, clock=103, last=100, depth=0, enabled=1, local=0,
             players=(0,), network=0, mask=None, events=(), motion=0, cycle=False):
    def put(name, fmt, *values):
        machine.mem_write(data(name), pack('<' + fmt, *values))

    def read(name, length):
        return bytes(machine.mem_read(data(name), length))

    links = [-1] * 16
    for player, successor in zip(players, players[1:]):
        links[player] = successor
    put('connectpoint2', '16h', *links)
    put('connecthead', 'h', players[0])
    put('local_player', 'h', local)
    put('player_count', 'h', len(players))
    put('network_enabled', 'B', network)
    put('timer_enabled', 'B', enabled)
    put('totalclock', 'I', clock)
    put('last_tick', 'I', last)
    put('event_read_index', 'I', 255)
    put('event_write_index', 'I', (255 + len(events)) % 256)
    for i, event in enumerate(events):
        machine.mem_write(data('event_queue') + 2*((255+i) % 256), pack('<H', event))
    machine.mem_write(data('packet'), b'\xcc' * 546)
    prior = [bytes([0x10 + player] * 5) for player in range(16)]
    current = [bytes(b ^ (0x95 if player & bit else 0)
                     for b, bit in zip(prior[player], (1, 2, 4, 8, 8))) for player in range(16)]
    original = b''.join(current)
    machine.mem_write(data('current_input'), original)
    machine.mem_write(data('previous_input'), b''.join(prior))
    old = b'\x44\x80\x7f\x45\x98'
    new = bytes(b ^ 0xa5 if mask is None or mask & (1 << i) else b for i, b in enumerate(old))
    machine.mem_write(data('local_input'), new)
    machine.mem_write(data('previous_local_input'), old)
    put('second_player_forward', 'i', motion)
    put('second_player_strafe', 'i', -motion)
    put('second_player_turn', 'i', motion)
    put('second_player_selection', 'i', 2)
    keys = bytearray(256)
    keys[0xb5] = int(cycle)
    key_numbers = (0x45, 0x47, 0x49, 0x37, 0x50, 0x52)
    for i, key in enumerate(key_numbers):
        keys[key] = (i + local) & 1
    machine.mem_write(data('key_state'), bytes(keys))
    calls, sent = [], []

    def record(cpu, address, size, callee):
        calls.append(callee)
        if callee == 'getoutputcirclesize':
            cpu.reg_write(UC_X86_REG_EAX, depth)
        elif callee == 'sendpacket':
            assert cpu.reg_read(UC_X86_REG_EDX) == data('packet')
            length = cpu.reg_read(UC_X86_REG_EBX)
            assert 0 < length <= 546
            sent.append((cpu.reg_read(UC_X86_REG_EAX), read('packet', length)))

    hooks = []
    for callee in CALLEES:
        address = FUNCTION_ADDRESSES[callee + '_']
        hooks.append(machine.hook_add(UC_HOOK_CODE, record, callee, address, address))
    machine.reg_write(UC_X86_REG_ESP, STACK)
    machine.mem_write(STACK, pack('<I', STOP))
    for i, reg in enumerate(SAVED):
        machine.reg_write(reg, 0x123400 + i)
    machine.emu_start(ENTRY, STOP, count=5000)
    for hook in hooks:
        machine.hook_del(hook)
    assert machine.reg_read(UC_X86_REG_EIP) == STOP
    assert machine.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(machine.reg_read(reg) == 0x123400 + i for i, reg in enumerate(SAVED))

    def signed(n):
        return ((n + 0x80000000) & 0xffffffff) - 0x80000000

    due = enabled and signed(clock) >= signed(last + 3)
    tick = (last + 3) & 0xffffffff if due else last
    assert read('last_tick', 4) == pack('<I', tick)
    expected = ['receive_packets', 'getoutputcirclesize'] if due else []
    expected_sends = []
    packet = b''
    cursor = 255
    if due and depth < 16:
        expected.append('collect_input')
        if network and local != players[0]:
            changed = bytes(b for i, b in enumerate(new) if b != old[i])
            packet = bytes([1, mask]) + changed
            expected_sends.append((players[0], packet))
            expected.append('sendpacket')
            old = new
        else:
            current[local] = new
            if network:
                flags, changes = 0, bytearray()
                for j, player in enumerate(players):
                    for bit, field in enumerate((slice(0, 1), slice(1, 2), slice(2, 3), slice(3, 5))):
                        if current[player][field] != prior[player][field]:
                            flags |= 1 << (4*j + bit)
                            changes.extend(current[player][field])
                    prior[player] = current[player]
                cursor = (cursor + len(events)) % 256
                packet = (b'\0' + flags.to_bytes((len(players)+1)//2, 'little') + changes
                          + b''.join(pack('<H', event) for event in events))
                expected_sends = [(player, packet) for player in players[1:]]
                expected.extend(['sendpacket'] * len(expected_sends))
            elif len(players) == 2:
                selection = 0 if cycle else 2
                buttons = (selection << 13) | 256
                for key, shift in zip(key_numbers, (0, 1, 2, 3, 10, 11)):
                    buttons |= keys[key] << shift
                other = players[1] if local == players[0] else players[0]
                current[other] = pack('<bbbH', max(-120, min(119, motion)),
                                      max(-120, min(119, -motion)), max(-112, min(111, motion)), buttons)
                assert read('second_player_input', 5) == current[other]
                assert read('second_player_selection', 4) == pack('<i', selection)
                assert read('key_state', 256)[0xb5] == 0
            expected.append('snapshot_input')
    assert calls == expected
    assert sent == expected_sends
    assert read('packet', 546) == packet.ljust(546, b'\xcc')
    assert read('previous_local_input', 5) == old
    assert read('previous_input', 80) == b''.join(prior)
    assert read('current_input', 80) == b''.join(current)
    assert read('event_read_index', 4) == pack('<I', cursor)


def check(executable, obj):
    original = image(executable)
    raw, size = LEAVES[SYMBOL]
    code, bindings = bind_leaf_details(obj, SYMBOL, DATA_OFFSETS, address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == size and code == executable[raw:raw + size]
    verify_leaf_relocations(code, bindings, read_le_fixups(executable)['pointers'], ENTRY)
    offsets = {name: DS + off for name, off in DATA_OFFSETS.items()}
    restored, _ = bind_leaf_details(obj, SYMBOL, offsets, address=ENTRY, functions=FUNCTION_ADDRESSES)
    for label, source in (('original', original[ENTRY:ENTRY+size]), ('restored', restored)):
        machine = Uc(UC_ARCH_X86, UC_MODE_32)
        machine.mem_map(0x10000, 0x3f0000)
        machine.mem_write(0x10000, original[0x10000:])
        machine.mem_write(ENTRY, source)
        for callee in CALLEES:
            machine.mem_write(FUNCTION_ADDRESSES[callee + '_'], b'\xc3')
        for name, args in cases():
            try:
                run_case(machine, **args)
            except AssertionError as exc:
                raise AssertionError(f'{label} {name}') from exc


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
    print(f'PASS: {len(list(cases()))} timer cases per image')
