"""Run whole board loaders with modeled file, engine and game callbacks."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import calcsize, pack, pack_into, unpack, unpack_from

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_BLOCK
from unicorn import x86_const as reg

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations
from board_loader import ENTRY, LENGTH, PUBLICS, placements

STACK, STOP = 0x3ff000, 0x3fff00
DOORS = (6, 7, 8, 16, 61, 62, 63, 71, 72, 73, 81, 82, 83, 161, 162, 163)
TAGS = (0, 4, 5, 9, 10, 11, 12, 13, 14, 15, 17, 18, 24, 29, 30, 64,
        70, 74, 80, 84, 160, 164, -1) + DOORS
SAVED = (reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)


def cases():
    yield {}
    yield dict(number=7, start=(0x80400040, 83), angle=-1025, held=True, marker=1)
    yield dict(start=(4, 0), modified=1, held=True, marker=2)
    yield dict(start=(0, 7), number=99, modified=255, marker=3)
    yield dict(number=0, start=(1, 2), modified=1, held=True, marker=0)
    yield dict(tags=(0,), chain=())
    yield dict(tags=(6,) * 31, number=3)
    yield dict(tags=(6,) * 32, error='door')
    yield dict(tags=(6,) * 32, modified=1)
    yield dict(number=8, error='default')
    yield dict(start=(5, 6), error='custom')


def d(name):
    return DS + DATA_OFFSETS['_' + name]


def instructions(code):
    return list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, ENTRY))


def targets(code):
    return [int(op, 0) for _, _, m, op in instructions(code) if m == 'call']


def scenario(memory, code, names, blocks, number=-1, start=(0, 0), angle=1023, modified=0,
             held=False, marker=0, error=None, tags=TAGS, chain=(1, 4, 0)):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(ENTRY, code)
    board = 1
    custom = all(start)
    calls = []
    for address, name in names.items():
        pop = {'load_map': 8, 'set_sprite_motion': 12}.get(name)
        cpu.mem_write(address, pack('<BH', 0xc2, pop) if pop else b'\xc3')

    def put(address, fmt, *values):
        cpu.mem_write(address, pack('<' + fmt, *values))

    def get(address, fmt):
        return unpack('<' + fmt, cpu.mem_read(address, calcsize('<' + fmt)))[0]

    def string(address):
        return bytes(cpu.mem_read(address, 80)).split(b'\0', 1)[0]

    put(STACK, 'II', STOP, 0xa5bbcc00 | modified)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for i, r in enumerate(SAVED):
        cpu.reg_write(r, 0x87654320 + i)
    for r, value in zip(ARGS, (number, *start, 0x5a5a0000 | (angle & 0xffff))):
        cpu.reg_write(r, value & 0xffffffff)
    put(d('current_board'), 'b', board)
    put(d('map_mode'), 'h', int(held))
    put(d('button_latch_disabled'), 'h', -8)
    put(d('level_sector_count') + 2 * board, 'h', 17)
    put(d('player_horizon'), 'I', 0x87655432)
    put(d('board_state_5ae1c'), 'I', 0x1234abcd)
    put(d('connecthead'), 'h', chain[0] if chain else -1)
    for i, j in zip(chain, chain[1:] + (-1,)):
        put(d('connectpoint2') + 2 * i, 'h', j)
    for name, size in (('current_input', 80), ('previous_input', 80), ('frame_current_input', 80),
                       ('previous_local_input', 5), ('fountain_wall', 32), ('fountain_count', 32),
                       ('slime_sound_count', 34), ('activation_counter', 16), ('sprite', 4096 * 44)):
        cpu.mem_write(d(name), b'\x5a' * size)
    for name in ('input_frame', 'event_write_index', 'received_write_index', 'event_read_index',
                 'numinterpolations', 'input_read_index', 'animatecnt', 'randomseed'):
        put(d(name), 'I', 0xbad0cafe)
    cpu.mem_write(d('sintable'), pack('<2048h', *(
        (i * 853 + 160) % 32768 - 16384 for i in range(2048))))

    def load_board():
        # All sprite tags are cleared before load. The default board also
        # clears extra after the file populates the sprite table.
        sprites = cpu.mem_read(d('sprite'), 4096 * 44)
        for offset in range(38, 44):
            assert not any(sprites[offset::44])
        put(d('numsectors'), 'h', len(tags))
        put(d('numwalls'), 'h', len(tags) * 4)
        for i, tag in enumerate(tags):
            s = d('sector') + 40 * i
            put(s, 'hhii', 4 * i, 4, -8192, 9000 - i * 888)
            put(s + 34, 'h', tag)
            span = 10000 if i == 0 else 200
            for j, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
                w = d('wall') + 32 * (4 * i + j)
                put(w, 'iihhh', -300 + x * span, 1100 + y * span,
                    4 * i + (j + 1) % 4, (j + 2) % 4, 0)
                put(w + 26, 'h', 3 if tag == 12 and j == marker else int(i == j))
        cpu.mem_write(d('sprite'), bytes(4096 * 44))
        for index, pic, lo, hi in ((1, 933, 3, 16), (3, 934, 100, 1), (6, 935, 0x103, 0x10f),
                                   (8, 936, -156, 0), (15, 937, 4, 5), (4095, 938, 0, 0)):
            s = d('sprite') + 44 * index
            put(s + 8, 'ihh', -16384, 4, pic)
            put(s + 21, 'B', 255 if index == 3 else 19)
            put(s + 38, 'hhh', lo, hi, -1)
            put(d('tilesizy') + pic * 2, 'h', 77 if pic == 934 else -16)

    def hook(uc, pc, size, _):
        if ENTRY <= pc < ENTRY + len(code):
            blocks.add((pc, pc + size))
            return
        name = names[pc]
        a, b, c, e = (uc.reg_read(r) for r in ARGS)
        args = uc.mem_read(uc.reg_read(reg.UC_X86_REG_ESP) + 4, 12)
        info = ()
        if name in ('strcpy', 'strcat'):
            assert a == d('board_filename')
            info = string(b)
            uc.mem_write(a, (string(a) if name == 'strcat' else b'') + info + b'\0')
        elif name == 'sprintf':
            buf, fmt, value = unpack('<III', args)
            info = (fmt, value)
            if fmt == d('numbered_board_extension'):
                assert value == number and STACK - 96 < buf < STACK
            else:
                assert (fmt, value, buf) == (d('door_limit_message'), board, d('error_buffer'))
            text = string(fmt) % value
            uc.mem_write(buf, text + b'\0')
            uc.reg_write(ARGS[0], len(text))
        elif name == 'load_map':
            assert a == d('board_filename')
            ext = b'.G%02d' % number if number != -1 else (b'.mod' if modified else b'.map')
            info = string(a)
            assert info == string(d('level_names') + 20 * board) + ext
            outputs = (b, c, e, *unpack_from('<II', args))
            if custom:
                assert len(set(outputs)) == 1 and STACK - 96 < b < STACK
            else:
                assert outputs == tuple(d('player_' + k) for k in ('x', 'y', 'z', 'angle', 'sector'))
            if error in ('default', 'custom'):
                uc.reg_write(ARGS[0], 0xffffffff)
            else:
                for p, kind, value in zip(outputs, 'iiihh', (-1025, 2345, 2222, 1030, 0)):
                    put(p, kind, value)
                load_board()
                uc.reg_write(ARGS[0], 0)
        elif name == 'report_game_error':
            assert error is not None
            assert a == d('error_buffer' if error == 'door' else error + '_start_missing_board')
            info = (a, string(a))
            uc.emu_stop()
        elif name == 'updatesector':
            info = (a, b, c)
            assert c == d('player_sector')
            assert (a, b) == (start if custom else (0xfffffbff, 2345))
            assert get(d('sprite') + 44 + 42, 'h') == (0 if number == -1 else -1)
            put(c, 'h', min(1, len(tags) - 1))
        elif name == 'restore_board_actor_sprites':
            assert uc.mem_read(d('actor_sprite_index'), 1002) == b'\xff' * 1002
            assert uc.mem_read(d('sprite_actor_index'), 8192) == b'\xff' * 8192
        elif name == 'lookup_type_index':
            assert a == 0xfffffff8
            uc.reg_write(ARGS[0], 0x12340007)
        elif name == 'spawn_sprite_at_position':
            info = (a, bytes(uc.mem_read(b, 12)), c)
            assert info == (7, b''.join(uc.mem_read(d('player_' + ax), 4) for ax in 'xyz'), 1)
            uc.reg_write(ARGS[0], 0xcafe007b)
        elif name == 'set_sprite_motion':
            info = (a, b, c, e, *unpack('<iii', args))
            assert (a, e, *info[4:]) == (123, 0, 1024, 1024, 0)
        else:
            assert name in ('setinterpolation', 'register_pan_sector', 'init_crush_bank',
                            'activate_initial_crushers', 'main_initialize_player')
            info = a
        calls.append((name, info))

    cpu.hook_add(UC_HOOK_BLOCK, hook)
    cpu.emu_start(ENTRY, STOP, count=500000)
    if error:
        assert calls[-1][0] == 'report_game_error'
    else:
        assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
        assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 8
        assert [cpu.reg_read(r) for r in SAVED] == [0x87654320 + i for i in range(3)]
        assert [v for n, v in calls if n == 'main_initialize_player'] == list(chain)
        assert [v for n, v in calls if n == 'register_pan_sector'] == [
            i for i, t in enumerate(tags) if 18 <= t <= 29]
        assert get(d('level_sector_count') + 2 * board, 'h') == (
            17 if modified else sum(t in DOORS for t in tags))
        assert get(d('player_angle'), 'h') == (angle if custom else 1030)
        assert get(d('player_z'), 'i') == 9000 - min(1, len(tags) - 1) * 888 - 8192
        assert get(d('randomseed'), 'i') == 17
        for name, reference in (('board_state_5ad98', 'player_x'), ('board_state_5ad58', 'player_y'),
                                ('board_state_5ad18', 'player_z'), ('board_state_2ca28', 'player_horizon')):
            assert cpu.mem_read(d(name) + 4, 64) == cpu.mem_read(d(reference), 4) * 16
        assert get(d('activation_sprite_count'), 'h') == 4
        assert unpack('<4h', cpu.mem_read(d('activation_sprite_index') + 2, 8)) == (3, 6, 8, 15)
        assert get(d('sprite') + 44 * 3 + 8, 'i') == -16384 - (0 if modified else 255 * 77 * 2)
        assert get(d('sprite') + 44 * 3 + 12, 'h') == (4 if modified else 0x185)
        assert get(d('slime_sound_count') + 32, 'h') == 0
        if 12 in tags:
            assert get(d('drag_dx'), 'h') == (-16, 16, 16, -16)[marker]
            assert get(d('drag_dy'), 'h') == (-16, -16, 16, 16)[marker]
            assert get(d('rotating_x'), 'i') == -300
            assert get(d('rotating_y'), 'i') == 1100
    return calls, sha256(cpu.mem_read(DS, 0x300000)).hexdigest()


def trace(memory, code):
    names = {FUNCTION_ADDRESSES[name + '_']: name for name in (
        'strcpy', 'strcat', 'sprintf', 'load_map', 'report_game_error', 'updatesector',
        'restore_board_actor_sprites', 'lookup_type_index', 'spawn_sprite_at_position',
        'set_sprite_motion', 'setinterpolation', 'register_pan_sector', 'init_crush_bank',
        'activate_initial_crushers', 'main_initialize_player')}
    assert set(names) == set(targets(code))
    blocks = set()
    out = [scenario(memory, code, names, blocks, **case) for case in cases()]
    missed = [(hex(pc), m) for pc, _, m, _ in instructions(code)
              if not any(lo <= pc < hi for lo, hi in blocks)]
    assert not missed, missed
    return out


def check(executable, build):
    memory = image(executable)
    original = executable[ENTRY + 0x25600:ENTRY + 0x25600 + LENGTH]
    expected = trace(memory, memory[ENTRY:ENTRY + LENGTH])
    fields = read_le_fixups(executable)['pointers']
    required = dict(fields.between(ENTRY, ENTRY + LENGTH))
    assert (len(expected), len(instructions(original)), len(required), len(targets(original))) == (11, 775, 259, 27)
    objects = {unit: (build / (unit + '.obj')).read_bytes() for unit in PUBLICS}
    for unit, (public, size, _) in PUBLICS.items():
        code, refs = bind_leaf_details(objects[unit], public, DATA_OFFSETS, address=ENTRY,
                                       functions=FUNCTION_ADDRESSES)
        assert len(code) == size and targets(code) == targets(original)
        # Some complete contexts reload the revolving sector count. Only
        # the selected runs contribute references to the exact link.
        more = len(refs) - len(required)
        assert 0 <= more <= 2
        assert Counter(DS + v for v in refs.values()) == (
            Counter(required.values()) + Counter({d('rotating_sector_count'): more}))
        candidate = bytearray(code)
        for site, target in refs.items():
            pack_into('<I', candidate, site, DS + target)
        actual = trace(memory, bytes(candidate))
        for i, (left, right) in enumerate(zip(expected, actual, strict=True)):
            assert left == right, (unit, i, left, right)

    part_code = bytearray()
    bound = {}
    for symbol, unit, start, offset, size in placements():
        assert start == len(part_code)
        address = ENTRY + start
        part, refs = bind_leaf_details(objects[unit], symbol, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES)
        assert part == original[start:start + size], symbol
        verify_leaf_relocations(part, refs, fields, address)
        bound.update({address + k: DS + v for k, v in refs.items()})
        part_code.extend(part)
    assert part_code == original and bound == required
    print(f'PASS: {len(expected)} cases per image, all instructions, modeled calls and final data, '
          f'{len(part_code)} C bytes, {len(bound)} LE references and 27 calls.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
