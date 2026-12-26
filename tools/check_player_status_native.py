"""Check the complete status function with modeled renderer and sound callbacks."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack, unpack
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EDI,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)
from check_runtime_copy_interiors import mutate_code, mutate_external
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, parsed_leaf_object,
    bind_leaf_details, verify_leaf_relocations,
)

ORIGIN,RAW,SIZE=0x29317,0x4e917,308
MASK=0xffffffff
STACK,END=0x310000,0x90000
SOUNDS,KPITCH=0x514,0xfffffffe
LABEL=DATA_OFFSETS['_status_message_buffer']
WIDTH,HEIGHT=DATA_OFFSETS['_presentation_width'],DATA_OFFSETS['_presentation_height']
D,P=DATA_OFFSETS,FUNCTION_ADDRESSES


def signed(word):
    word &= MASK
    return word if word <= 0x7fffffff else word - 0x100000000


def write(machine, address, value, n=4):
    machine.mem_write(address, (value & ((1 << (n * 8)) - 1)).to_bytes(n, 'little'))


def read(machine, address, n=4):
    return int.from_bytes(machine.mem_read(address, n), 'little')


def exercise(code, current, change, viewed, min_width, label_length, mutate):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x320000)
    cpu.mem_write(ORIGIN, code)
    stub_names = ('krand_', 'play_positioned_sound_', 'sprintf_', 'strlen_', 'draw_status_message_')
    for name, ret in zip(stub_names, (b'\xc3', b'\xc2\x08\x00', b'\xc3', b'\xc3', b'\xc2\x04\x00')):
        cpu.mem_write(P[name], ret)
    player, sprite = 1, 7
    old_tile = 0x593
    sprite_tile = D['_sprite'] + sprite * 44 + 14
    status = D['_status_right_tenths'] + player * 4
    base_width, original_height = 641, 481
    write(cpu, STACK, END)
    write(cpu, status, current)
    write(cpu, D['_player_status_sprite'] + player * 2, sprite, n=2)
    write(cpu, sprite_tile, old_tile, n=2)
    write(cpu, D['_viewed_player'], int(viewed), n=2)
    write(cpu, D['_status_minimum_width'], min_width, n=2)
    write(cpu, WIDTH, base_width)
    write(cpu, HEIGHT, original_height)
    saved = ((UC_X86_REG_EBX, 0x13572468), (UC_X86_REG_ECX, 0xABCDEF12),
             (UC_X86_REG_ESI, 0x24681357), (UC_X86_REG_EDI, 0xDEADBEAF))
    for reg, value in saved:
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EAX, 0xDCBA0000 | player)
    cpu.reg_write(UC_X86_REG_EDX, 0xFEDC0000 | (change & 0xffff))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    if current <= 0:
        status_after, newly_depleted = current, False
    else:
        status_after = min(signed(current + change), 999)
        newly_depleted = status_after <= 0
        if newly_depleted:
            status_after = -1
    should_draw = current > 0 and viewed and min_width <= base_width
    called = []
    label = b'x' * label_length + b'\0'
    drawn_width = (base_width - 23) if mutate else base_width

    def call(machine, address, size, _):
        eax, ebx, ecx, edx, esp = (machine.reg_read(reg) for reg in (
            UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESP,
        ))
        if address == P['krand_']:
            called.append('random')
            assert read(machine, status) == (status_after & MASK)
            machine.reg_write(UC_X86_REG_EAX, KPITCH)
        elif address == P['play_positioned_sound_']:
            called.append('sound')
            assert (eax, ebx, ecx, edx) == (SOUNDS, 256, D['_player_x'] + player * 4, 0xfc0 + (KPITCH & 127))
            assert read(machine, esp + 4) == D['_player_y'] + player * 4
            assert read(machine, esp + 8) == 1
            for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX):
                machine.reg_write(reg, 0xAAAAAAAA)
        elif address == P['sprintf_']:
            called.append('format')
            assert read(machine, esp + 4) == LABEL
            if status_after > 0:
                assert read(machine, esp + 8) == D['_active_status_format']
                assert read(machine, esp + 12) == status_after
            else:
                assert read(machine, esp + 8) == D['_depleted_status_message']
            machine.mem_write(LABEL, label)
            machine.reg_write(UC_X86_REG_EAX, label_length)
            machine.reg_write(UC_X86_REG_EDX, 0xBBBBBBBB)
        elif address == P['strlen_']:
            called.append('length')
            assert eax == ebx == LABEL and edx == original_height
            assert read(machine, esp + 4) == 0x50
            assert machine.mem_read(LABEL, len(label)) == label
            if mutate:
                write(machine, WIDTH, drawn_width)
                write(machine, HEIGHT, original_height - 12)
            machine.reg_write(UC_X86_REG_EAX, label_length)
        elif address == P['draw_status_message_']:
            called.append('draw')
            assert (eax, ebx, ecx, edx) == ((drawn_width >> 1) - 4 * label_length, LABEL, 0x49, original_height - 24)
            assert read(machine, esp + 4) == 0x50
            for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX):
                machine.reg_write(reg, 0xCCCCCCCC)

    cpu.hook_add(UC_HOOK_CODE, call)
    cpu.emu_start(ORIGIN, END, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.reg_read(UC_X86_REG_EAX) == int(status_after <= 0)
    assert all(cpu.reg_read(reg) == value for reg, value in saved)
    assert called == (['random', 'sound'] if newly_depleted else []) + (['format', 'length', 'draw'] if should_draw else [])
    assert read(cpu, status) == (status_after & MASK)
    assert read(cpu, sprite_tile, n=2) == (0x71 if newly_depleted else old_tile)



def bind_status(image, obj, data):
    symbol = 'adjust_player_status_'
    _, publics, names, _, fixups = parsed_leaf_object(obj)
    if publics != ((1, 0, symbol),):
        raise ValueError('Player status must be one whole function')
    # The two label loads at 0xec and 0xf1 use the same buffer as sprintf.
    labels = [f.offset for f in fixups if f.target[0] == 2 and
              names[f.target[1]] == '_status_message_buffer']
    calls = [(f.offset, names[f.target[1]]) for f in fixups if f.relative]
    if labels != [202, 222, 237, 242] or calls != [
            (100, 'krand_'), (124, 'play_positioned_sound_'), (207, 'sprintf_'),
            (227, 'sprintf_'), (253, 'strlen_'), (280, 'draw_status_message_')]:
        raise ValueError('Player status label or call bindings differ')
    code, refs = bind_leaf_details(obj, symbol, data, address=ORIGIN, functions=P)
    if len(code) != SIZE or len(refs) != 23:
        raise ValueError('Player status extent or fixup count differs')
    verify_leaf_relocations(code, refs, read_le_fixups(image)['pointers'], ORIGIN)
    if code != image[RAW:RAW + SIZE]:
        raise ValueError('Player status instructions differ')
    return code


def mutate_status_external(blob):
    return mutate_external(blob,b'strlen_',b'strcmp_')


def check(image,obj):
    original=image[RAW:RAW+SIZE]
    placed=bind_status(image,obj,D)
    assert placed==original
    # Require the original renderer cleanup at the modeled ABI boundary.
    assert image[0x59c2d+194:0x59c2d+197]==bytes.fromhex('c20400')
    cases=tuple(product(((-1,5),(0,-7),(700,0),(990,32767),(1,-1),(1,-32768),(0x7fffffff,1)),
                        (False,True),(640,642),(0,8),(False,True)))
    for (current,change),viewed,min_width,length,mutate in cases:
        for code in (original,placed):
            exercise(code,current,change,viewed,min_width,length,mutate)
    for corrupt in (mutate_code(obj,0,0x52),mutate_code(obj,307,0xcb),mutate_status_external(obj)):
        try:
            bind_status(image,corrupt,D)
        except ValueError as error:
            assert str(error).startswith(('Player status', 'Unresolved')), str(error)
        else:
            raise AssertionError('Player status mutation accepted')
    aliases=dict(D)
    aliases['_status_message_buffer']+=4
    try:
        bind_status(image,obj,aliases)
    except ValueError as error:
        assert str(error).startswith('Original LE relocation sites or targets differ from bound leaf:'),str(error)
    else:
        raise AssertionError('Different label buffer target accepted')
    print(f'PASS: 308 exact bytes, 23 DATA sites, 6 calls, {len(cases)} original/C cases, 4 negatives')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
