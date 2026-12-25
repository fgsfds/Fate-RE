"""Run the linked crusher bank in isolation at the demo address and after relocation."""
import argparse
from collections import Counter
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_EIP, UC_X86_REG_ESP)
import bind_crushers as unit
from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, verify_leaf_relocations

STACK, STOP = 0x3ff000, 0x3fff00
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
BANK = 7
SPEEDS = (1, 4, 12, 32, 128) + (1, 6, 32, 64, 160) * 2


def data(name):
    return DS + DATA_OFFSETS['_' + name]


def extent(symbol):
    (start, end, count), = [(s, e, n) for s, e, name, _, n in unit.PARTS if name == symbol]
    assert FUNCTION_ADDRESSES[symbol] == unit.BASE + start
    return end - start, count


def checked_image(exe, obj):
    """Validate literal bytes and all LE targets before running restored callers."""
    code, refs, pointers, _ = unit.bind(obj)
    start = unit.BASE + 0x25600
    assert code == exe[start:start+unit.SIZE]
    verify_leaf_relocations(code, refs | pointers, read_le_fixups(exe)['pointers'],
                            unit.BASE, code_bindings=pointers)
    memory = bytearray(image(exe))
    restored = unit.bind(obj, loaded=True)[0]
    assert memory[unit.BASE:unit.BASE+unit.SIZE] == restored
    memory[unit.BASE:unit.BASE+unit.SIZE] = restored
    return bytes(memory)


def exercise(code, base):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(base, code)
    visits, calls = Counter(), []
    entries = {base+pos: name for name, pos in unit.PUBLICS.items()}
    animation = -1
    result = 0

    def trace(_machine, address, _size, _data):
        if address in entries:
            visits[entries[address]] += 1

    def stub(machine, address, size, name):
        values = tuple(machine.reg_read(reg) for reg in ARGS)
        calls.append((name, *values))
        if name == 'report_game_error':
            machine.emu_stop()
        if name in ('getanimationgoal', 'setanimation'):
            value = animation if name == 'getanimationgoal' else result
            machine.reg_write(UC_X86_REG_EAX, value & 0xffffffff)

    cpu.hook_add(UC_HOOK_CODE, trace, begin=base, end=base+len(code)-1)
    for name in ('report_game_error', 'getanimationgoal', 'setanimation',
                 'play_sound', 'adjust_status_value', 'crush_sprite', 'fread', 'fwrite'):
        address = FUNCTION_ADDRESSES[name+'_']
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, stub, name, address, address)

    def put(address, fmt, *args):
        cpu.mem_write(address, pack('<'+fmt, *args))

    def read(address, length):
        return bytes(cpu.mem_read(address, length))

    def word(address):
        return unpack('<i', read(address, 4))[0]

    def call(name, eax=0, edx=0, *, error=None):
        calls.clear()
        put(STACK, 'I', STOP)
        cpu.reg_write(UC_X86_REG_ESP, STACK)
        for reg, value in zip(ARGS, (eax, edx, 0x456789ab, 0x76543210)):
            cpu.reg_write(reg, value & 0xffffffff)
        cpu.emu_start(base + unit.PUBLICS[name+'_'], STOP, count=35000)
        if error:
            assert calls[-1][:2] == ('report_game_error', data(error)), (name, calls)
        else:
            assert cpu.reg_read(UC_X86_REG_EIP) == STOP, (name, calls)
            assert cpu.reg_read(UC_X86_REG_ESP) == STACK+4, name
        return cpu.reg_read(UC_X86_REG_EAX)

    bank = data('crush_banks') + BANK*1032
    first = bank + 8
    sectors, walls = data('sector'), data('wall')
    cpu.mem_write(bank-8, b'\xa5' * 1048)
    put(data('numsectors'), 'h', 17)
    put(data('player_sector'), 'h', -1)
    expected = bytearray(pack('<ii', 1, 15))
    for i in range(17):
        entry = sectors + i*40
        shade = -50 + 7*i
        put(entry, 'hhii', i*2, 2, -400, 4600)
        put(entry+28, 'b', shade)
        put(entry+32, 'B', 100+i)
        put(entry+34, 'H', 99+i)
        put(walls+i*64, 'ii', -21, 100+i)
        put(walls+i*64+32, 'ii', 10, 105+i)
        put(data('headspritesect')+2*i, 'h', -1)
        if 1 <= i <= 15:
            shade = min(32, max(-32, shade))
            speed = SPEEDS[i-1]
            expected.extend(pack('<hiiiiBbb10i3s', i, -400, 4600, -400, -400, 100+i, shade, shade,
                                 0, 0, 5000//max(1, 32-shade), speed, speed, -5, 102+i,
                                 i > 5, 6 <= i <= 10, 0, b'\xa5'*3))
    expected.extend(bytes(61) + b'\xa5'*3)
    call('init_crush_bank', BANK)
    assert read(bank-8, 1048) == b'\xa5'*8 + expected + b'\xa5'*8
    assert word(data('crush_current_sector')) == sectors + 16*40
    assert visits['is_crush_sector_'] == 17
    call('init_crush_bank', BANK)
    assert visits['clear_crush_bank_'] == 1
    assert call('find_crush_sector', BANK, 0) == 0xffffffff
    assert call('find_crush_sector', BANK, 15) == 14

    for op in ('read', 'write'):
        assert call(op+'_crusher_state') == 0 and not calls
        assert call(op+'_crusher_state', 0x1234) == 1
        assert calls == [('f'+op, data('crush_banks'), 0x64c8, 1, 0x1234)]

    call('activate_initial_crushers', BANK)
    assert word(data('dispatch_crush_silent')) == 1
    assert [c[1:] for c in calls if c[0] == 'setanimation'] == [
        (sectors+i*40+4, 3576, SPEEDS[i-1], SPEEDS[i-1]) for i in range(6, 11)]
    assert not any(c[0] == 'play_sound' for c in calls)
    put(data('dispatch_crush_silent'), 'i', 0)
    call('trigger_crusher_on_entry', BANK, 6)
    assert not calls
    call('trigger_crusher_on_entry', BANK, 1)
    assert calls[-1] == ('play_sound', 4, 0xfffffffb, 103, 0)
    call('trigger_tagged_crushers', BANK, 6)
    assert word(first + 5*64 + 53) == 0 and not calls
    call('trigger_tagged_crushers', BANK, 6)
    assert word(first + 5*64 + 53) == 1 and calls[-1][0] == 'play_sound'

    animation = 3
    goal = data('animategoal') + 12
    velocity = data('animatevel') + 12
    for wanted in (3576, -400):
        put(velocity, 'i', 99)
        call('trigger_tagged_crushers', BANK, 1)
        assert word(goal) == wanted and word(velocity) == 0
    # Let the first pass finish six crushers. Only the five automatic
    # ones start moving again, in bank order, during the second pass.
    animation = -1
    call('update_level_effects', BANK)
    assert [c[1:] for c in calls if c[0] == 'setanimation'] == [
        (sectors+i*40+4, 0xfffffe70, SPEEDS[i-1], SPEEDS[i-1]) for i in range(6, 11)]
    assert word(first + 21) == 0
    for slot in range(5, 10):
        assert word(first + slot*64 + 25) == 1 and word(first + slot*64 + 57) == 0

    # A chain containing the player, a tall sprite and a shorter one.
    put(data('first_player_sprite'), 'h', 1)
    put(data('player_sector'), 'h', 1)
    put(data('player_horizon'), 'i', 120)
    put(data('headspritesect')+2, 'h', 1)
    put(data('nextspritesect')+2, 'hhh', 2, 3, -1)
    put(data('tilesizy')+4, 'h', 100)
    for i, repeat in ((2, 26), (3, 25)):
        put(data('sprite')+i*44+14, 'h', 2)
        put(data('sprite')+i*44+21, 'B', repeat)
    call('check_crushed_player', first, 1)
    assert word(data('player_horizon')) == 92 and calls[0][1] & 0xffff == 0xfff0
    call('check_crushed_sprites', first, 1)
    assert [(c[0], c[1]) for c in calls] == [('crush_sprite', 2)]
    call('init_crush_bank', 25, error='crush_init_invalid_text')
    call('is_crush_sector', -1, error='crush_invalid_sector_text')
    call('trigger_tagged_crushers', BANK, 0, error='trigger_bad_entry')
    call('activate_crush_sector', BANK, 17, error='activate_bad_sector')
    call('check_crushed_sprites', 0, 1, error='crushed_sprite_null_record')
    assert set(visits) == set(unit.PUBLICS)
    return visits


def check(exe, obj):
    original = image(exe)
    restored = checked_image(exe, obj)
    area = slice(unit.BASE, unit.BASE+unit.SIZE)
    expected = exercise(original[area], unit.BASE)
    assert exercise(restored[area], unit.BASE) == expected
    relocated = 0x330000
    code, _, pointers, calls = unit.bind(obj, True, relocated)
    assert sum(relocated <= address < relocated+unit.SIZE for address in calls.values()) == 17
    assert all(relocated <= address < relocated+unit.SIZE for address in pointers.values())
    assert exercise(code, relocated) == expected

    def reject(blob):
        try:
            unit.bind(blob)
        except ValueError:
            return
        raise AssertionError('Accepted a changed crusher table, return or symbol')

    original_code = unit.parsed_leaf_object(obj)[0][1]['data']
    for offset in (276, 1430, 2938):
        reject(mutate_code(obj, offset, original_code[offset] ^ 1))
    reject(mutate_external(obj, b'_crush_banks', b'_crush_bankX'))
    print(f'PASS: {unit.SIZE} bytes, 15 tag cases, 15 publics, {sum(expected.values())} calls '
          'per layout, 17 internal call sites, original and two C placements')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
