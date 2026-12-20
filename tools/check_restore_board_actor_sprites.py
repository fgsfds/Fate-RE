"""Check the board actor scan, template restoration, and index publication."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EFLAGS
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, BASE = 0x26749, 698, 0x80000
SYMBOL = 'restore_board_actor_sprites_'
STACK, STOP = 0x3e0000, 0x3ff000
REGISTERS = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
             UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
OFFSETS = {
    '_restored_sprite': 0x2040a0, '_actor_kind': 0x7f0a0, '_saved_actor_board': 0x7eac1,
    '_saved_actor_mode': 0x7f67f, '_saved_actor_active': 0x7ecb6, '_restored_current_board': 0x7f87e,
    '_restored_actor_sprite': 0x7dab8, '_restored_sprite_actor': 0x709dc, '_saved_actor_lotag': 0x7d6ce,
    '_restored_tile_height': 0x1f4020, '_restored_actor_tiles': 0x7abc0, '_inactive_actor_tiles': 0x68080,
    '_restored_actor_tile_health_words': 0x7abc0,
    '_saved_actor_x': 0x772c4, '_saved_actor_y': 0x772c8, '_saved_actor_z': 0x772cc,
    '_restored_actor_z_offset': 0x79214, '_restored_sector_floor': 0x27c3a8,
    '_restored_sprite_position': 0x20a2c, '_restored_sprite_interpolated': 0x1ecfa0,
    '_restore_actor_error_buffer': 0x67e3c, '_restore_actor_sector_error': 0x3e0,
    '_actor_templates': 0x2a9d,
    '_restore_template_cstat': 0x2a9d, '_restore_template_angle': 0x2aa8,
    '_restore_template_status': 0x2ab2, '_restore_template_hitag': 0x2ab6,
    '_restore_template_xvel': 0x2aaa, '_restore_template_yvel': 0x2aac,
    '_restore_template_zvel': 0x2aae, '_restore_template_owner': 0x2ab0,
    '_restore_template_shade': 0x2a9f, '_restore_template_palette': 0x2aa0,
    '_restore_template_clip_distance': 0x2aa1, '_restore_template_xrepeat': 0x2aa2,
    '_restore_template_yrepeat': 0x2aa3, '_restore_template_xoffset': 0x2aa4,
    '_restore_template_yoffset': 0x2aa5,
}
DATA = {name: BASE + offset for name, offset in OFFSETS.items()}
CALLBACKS = {'updatesector_': 0x542c4, 'insertsprite_': 0x508b8,
             'sprintf_': 0x601f3, 'report_game_error_': 0x26a03}
TEMPLATE = {
    'cstat': (12, '<h', 0x301), 'angle': (28, '<h', 768),
    'status': (26, '<h', 14), 'hitag': (40, '<h', 0x451),
    'xvel': (32, '<h', 34), 'yvel': (34, '<h', -45), 'zvel': (36, '<h', 56),
    'owner': (30, '<h', -1), 'shade': (16, '<B', 0xf9), 'palette': (17, '<B', 12),
    'clip_distance': (18, '<B', 27), 'xrepeat': (20, '<B', 36), 'yrepeat': (21, '<B', 19),
    'xoffset': (22, '<B', 25), 'yoffset': (23, '<B', 26),
}
BOARD, SECTOR, SPRITE = 3, 6, 23
ORIGIN, Z_RESTORED = (140, -92, 1700), 9734
ACTOR_TILE, INACTIVE_TILE, LOTAG = 83, 93, 0x402


def signed(value):
    return value - 0x100000000 if value & 0x80000000 else value


def exercise(body, actor, kind, actor_board, sector, *, mode=2, tile=ACTOR_TILE, sector_seed=None,
             preserve_sector=False, lotag=LOTAG, template=2):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(ENTRY, body)
    cpu.mem_write(DATA['_saved_actor_active'], b'\xff' * 501)
    cpu.mem_write(DATA['_restored_sprite'] + 44 * SPRITE, b'\xa5' * 44)

    def write(field, fmt, value, offset=0):
        cpu.mem_write(DATA[field] + offset, pack(fmt, value))

    def read(field, fmt, offset=0):
        return unpack(fmt, cpu.mem_read(DATA[field] + offset, len(pack(fmt, 0))))[0]

    write('_restored_current_board', '<b', BOARD)
    write('_restored_sprite_actor', '<h', -1, 2 * SPRITE)
    write('_restored_actor_sprite', '<h', -1, 2 * actor)
    write('_restored_sprite_interpolated', '<B', 0xff, SPRITE // 8)
    write('_saved_actor_active', '<b', template, actor)
    write('_saved_actor_board', '<B', actor_board, actor)
    write('_actor_kind', '<B', kind, actor)
    write('_saved_actor_mode', '<B', mode, actor)
    write('_saved_actor_lotag', '<h', lotag, 2 * actor)
    write('_restored_actor_tiles', '<h', tile, 18 * actor + 2 * mode)
    write('_inactive_actor_tiles', '<h', INACTIVE_TILE, (lotag >> 8) * 120)
    write('_restored_tile_height', '<h', 12, 2 * tile)
    write('_restored_actor_z_offset', '<i', 190, 4 * actor)
    write('_restored_sector_floor', '<i', 10000, 40 * SECTOR)
    for axis, value in zip('xyz', ORIGIN):
        write('_saved_actor_' + axis, '<i', value, 12 * actor)
    for field, (_, fmt, value) in TEMPLATE.items():
        write('_restore_template_' + field, fmt, value, template * 29)

    # Observe the partial DI update independently of the later signed lookup.
    backing_before=bytes(cpu.mem_read(DATA['_restored_actor_tile_health_words'],5010*2))
    observed=[]
    watched_regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
                  UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
    def watch_tile(machine,address,_size,_user):
        if address in (0x26839,0x26841):
            observed.append((address,tuple(machine.reg_read(r) for r in watched_regs)))
    cpu.hook_add(UC_HOOK_CODE,watch_tile,begin=0x26839,end=0x26841)

    # The five format arguments stay on the stack until the kind reload.
    cleanup = []
    def watch_cleanup(machine, address, _size, _user):
        if address in (ENTRY + 0x8e, ENTRY + 0x91):
            cleanup.append((address - ENTRY, machine.reg_read(UC_X86_REG_ESP) - STACK,
                            machine.reg_read(UC_X86_REG_EAX)))

    cpu.hook_add(UC_HOOK_CODE, watch_cleanup, begin=ENTRY + 0x8e, end=ENTRY + 0x91)
    calls = []
    fatal = False

    def hook(machine, _address, _size, name):
        nonlocal fatal
        eax, edx, ebx = (machine.reg_read(reg) for reg in
                         (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX))
        if name == 'updatesector_':
            # Six saved registers and the 24-byte frame put sector at ESP+4.
            assert ebx == STACK - 44, 'sector pointer escaped the automatic frame'
            calls.append(('locate', signed(eax), signed(edx)))
            if sector_seed is not None:
                assert unpack('<h', machine.mem_read(ebx, 2))[0] == sector_seed
            if preserve_sector:
                assert sector_seed == sector
            else:
                machine.mem_write(ebx, pack('<h', sector))
        elif name == 'insertsprite_':
            calls.append(('insert', eax, edx))
            write('_restored_sprite', '<h', eax, 44 * SPRITE + 24)
            write('_restored_sprite', '<h', edx, 44 * SPRITE + 26)
            machine.reg_write(UC_X86_REG_EAX, SPRITE)
        elif name == 'sprintf_':
            stack = machine.reg_read(UC_X86_REG_ESP)
            assert stack == STACK - 72
            dest, fmt, index, x, y = unpack('<IIIii', machine.mem_read(stack + 4, 20))
            assert dest == DATA['_restore_actor_error_buffer'] and fmt == DATA['_restore_actor_sector_error']
            calls.append(('format', index, x, y))
        elif name == 'report_game_error_':
            assert eax == DATA['_restore_actor_error_buffer']
            calls.append(('report',))
            fatal = True
            machine.emu_stop()

    for name, address in CALLBACKS.items():
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, hook, user_data=name, begin=address, end=address)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    # Maximum depth: saves (24), locals (24), diagnostic args (20), CALL (4).
    cpu.mem_write(STACK - 256, b'\xa7' * 256)
    if sector_seed is not None:
        cpu.mem_write(STACK - 44, pack('<h', sector_seed))
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xa5' * 16)
    for i, register in enumerate(REGISTERS, 1):
        cpu.reg_write(register, 0x88880000 | i)
    cpu.emu_start(ENTRY, STOP, count=15000)
    assert cpu.mem_read(STACK - 256, 184) == b'\xa7' * 184
    if not fatal:
        assert cpu.reg_read(UC_X86_REG_EIP) == STOP
        assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
        assert cpu.mem_read(STACK + 4, 16) == b'\xa5' * 16
        for i, register in enumerate(REGISTERS, 1):
            assert cpu.reg_read(register) == 0x88880000 | i

    formatted = any(call[0] == 'format' for call in calls)
    assert cleanup == ([(0x8e, -68, kind), (0x91, -48, kind)] if formatted else [])
    saved_z = read('_saved_actor_z', '<i', 12 * actor)
    indices = read('_restored_actor_sprite', '<h', 2 * actor), read('_restored_sprite_actor', '<h', 2 * SPRITE)
    interpolation = read('_restored_sprite_interpolated', '<B', SPRITE // 8)
    sprite = bytes(cpu.mem_read(DATA['_restored_sprite'] + 44 * SPRITE, 44))
    if not any(call[0] == 'insert' for call in calls):
        assert indices == (-1, -1) and interpolation == 0xff and sprite == b'\xa5' * 44
        assert saved_z == ORIGIN[2]
    else:
        assert indices == (SPRITE, actor) and interpolation == 0x7f and not fatal
        inactive = kind == 3
        assert saved_z == (ORIGIN[2] if inactive else Z_RESTORED)
        assert unpack('<iii', sprite[:12]) == (*ORIGIN[:2], saved_z)
        assert unpack('<h', sprite[14:16])[0] == (INACTIVE_TILE if inactive else tile)
        assert unpack('<h', sprite[24:26])[0] == sector
        assert unpack('<h', sprite[38:40])[0] == lotag and sprite[42:44] == b'\0\0'
        for field, (offset, fmt, value) in TEMPLATE.items():
            if inactive and field == 'cstat':
                value = 0
            assert sprite[offset:offset + len(pack(fmt, value))] == pack(fmt, value)
        assert bytes(cpu.mem_read(DATA['_restored_sprite_position'] + 12 * SPRITE, 12)) == sprite[:12]
    assert bytes(cpu.mem_read(DATA['_restored_actor_tile_health_words'],5010*2))==backing_before
    if observed:
        assert len(observed)==2 and observed[0][0]==0x26839 and observed[1][0]==0x26841
        before=observed[0][1];after=list(before)
        assert before[1]==18*actor and before[5]==mode
        after[5]=tile & 0xffff
        assert observed[1][1]==tuple(after), 'tile load changed a non-DI register or flags'
    if kind!=3 and any(call[0]=='insert' for call in calls):assert observed
    return calls


def check(executable, obj):
    code, refs = bind_leaf_details(obj, SYMBOL, OFFSETS, address=ENTRY, functions=CALLBACKS)
    raw = ENTRY + 0x25600
    assert len(refs) == 45 and len(code) == SIZE and code == executable[raw:raw + SIZE]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    relocated, _ = bind_leaf_details(obj, SYMBOL, DATA, address=ENTRY, functions=CALLBACKS)
    original = bytes(image(executable)[ENTRY:ENTRY + SIZE])

    locate = ('locate', *ORIGIN[:2])
    insert = ('insert', SECTOR, TEMPLATE['status'][2])
    cases = (
        ((5, 1, 4, SECTOR), []),
        ((5, 1, BOARD, SECTOR), [locate, insert]),
        ((500, 3, BOARD, SECTOR), [locate, insert]),
        ((5, 3, BOARD, -1), [locate, ('format', 5, *ORIGIN[:2])]),
        ((5, 1, BOARD, -1), [locate, ('format', 5, *ORIGIN[:2]), ('report',)]),
    )
    # Two complete serialized fields, with no invented padding or tile resizing.
    assert OFFSETS['_restored_actor_tiles']+4509*2==0x7cefa
    assert OFFSETS['_restored_actor_tile_health_words']+5010*2==0x7d2e4
    assert max(9*actor+mode for actor in range(501) for mode in range(256))==4755<5010
    boundaries=[(actor,mode,tile) for actor in (0,500) for mode in (0,8,9,255)
                for tile in (0,ACTOR_TILE,32767,-1,-32768)]
    # Exercise the original unchecked DS reads with the signed high byte
    # of each lotag and with indices on both sides of the template array.
    tags = (-32768, -257, -256, -1, 0, 255, 256, 32767)
    templates = (-128, -2, 0, 10, 11, 127)
    for body in (original, relocated):
        for tag in tags:
            assert exercise(body, 5, 3, BOARD, SECTOR, lotag=tag) == [locate, insert]
        for number in templates:
            assert exercise(body, 500, 1, BOARD, SECTOR, template=number) == [locate, insert]
        assert exercise(body, 5, 1, BOARD, SECTOR, template=-1) == []
        for actor,mode,tile in boundaries:
            assert exercise(body,actor,1,BOARD,SECTOR,mode=mode,tile=tile)==[locate,insert]
        # Model updatesector's early return retaining the caller's raw slot.
        assert exercise(body, 5, 1, BOARD, SECTOR, sector_seed=SECTOR,
                        preserve_sector=True) == [locate, insert]
        # A negative incoming slot reaches normal write-back, not early return.
        assert exercise(body, 5, 3, BOARD, -1, sector_seed=-1) == [locate, ('format', 5, *ORIGIN[:2])]
        for inputs, expected in cases:
            result = exercise(body, *inputs)
            assert result == expected, (inputs, result, expected)
    total = len(cases) + len(boundaries) + len(tags) + len(templates) + 3
    print(f'PASS: {SIZE} exact bytes, {len(refs)} LE relocations, {total} board actor scenarios for original and C')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
