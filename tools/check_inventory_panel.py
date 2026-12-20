"""Check whole inventory-panel draws, player actions and all compiler placements."""
import argparse
from pathlib import Path
from struct import calcsize, pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY, SIZE, REPLAY = 0x11628, 2102, 0x340000
DRAW, ABS, SOUND, SELECT = (FUNCTION_ADDRESSES[k + '_'] for k in
                            ('draw_tile', 'absolute_int', 'play_sound', 'select_item'))
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = ARGS[1:] + (reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
STACK, STOP = 0x3e0000, 0x3fff00
CLIPS = {640: (120, 29, 506, 106), 400: (75, 24, 316, 88), 360: (68, 22, 285, 79)}
DEFAULT = (60, 12, 253, 44)


def cases():
    # Width, scroll limits, empty rows, multiple occupied rows and both arrows.
    for width in (640, 400, 360, 320, 800):
        for scroll, y, step, after in ((-92, 91, 1, -90), (68, 91, 1, 68),
                                       (67, 91, 3, 68), (-91, 110, 3, -92),
                                       (20, 110, 4, 12), (0, 70, 2, 0)):
            yield dict(width=width, scroll=scroll, mouse_y=y, step=step, after=after,
                       extra=() if width == 800 else ((0, 111), (35, -1)))

    # Regular pickup, dragging, split, occupied drop, empty drop and cancellation.
    yield dict(item=33, buttons=1, end_item=0, end_held=33, event=11)
    yield dict(item=33, buttons=3, latch=1, end_item=0, end_held=33)
    yield dict(item=0, buttons=1, split=1, event=11)
    yield dict(item=22, held=11, buttons=1, end_held=11, event=11)
    yield dict(item=22, held=11, buttons=1, latch=1, end_held=11)
    yield dict(item=0, held=11, buttons=2, latch=1, end_item=11, event=13)
    yield dict(item=44, held=11, restore=True, event=14)
    yield dict(item=88, split=1, buttons=1, event=11)
    for bit in (1, 2, 4):
        yield dict(item=70, split=1, buttons=1, group=((bit, 70),), event=11)
    yield dict(item=70, split=1, buttons=1, group=((1, 20), (2, 40), (3, 70)),
               end_item=40, end_held=20, event=11)
    yield dict(item=99, split=1, buttons=1, group=((2, 22), (5, 55), (7, 99)),
               end_item=55, end_held=22, event=11)
    # Index three is present but cannot be removed from mask five.
    yield dict(item=55, split=1, buttons=1, group=((1, 11), (3, 33), (4, 44), (5, 55)),
               end_item=44, end_held=11, event=11)
    for value in (0, 72, 671):
        for index in (0, 5):
            yield dict(item=22, held=11, group_index=index,
                       group=((1, 11), (2, 22), (3, value)), combine=value,
                       end_item={0: 22, 72: 72, 671: 0}[value], restore=not value,
                       event={0: 14, 72: 12, 671: 3}[value])
    yield dict(item=22, held=11, group=((1, 11), (3, 22)), restore=True, event=14)


def exercise(start, code, seen, *, width=640, scroll=0, mouse_y=95, step=0, after=0,
             item=0, held=0, buttons=0, latch=0, split=0, extra=(), group=(), group_index=5,
             combine=0, end_item=None, end_held=0, restore=False, event=None):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(start, bytes(code))
    writable = set()

    def address(name):
        return DS + DATA_OFFSETS['_' + name]

    def put(name, fmt, *values, changes=False):
        target = address(name)
        data = pack('<' + fmt, *values)
        cpu.mem_write(target, data)
        if changes:
            writable.update(range(target, target + len(data)))

    def get(name, fmt):
        return unpack('<' + fmt, cpu.mem_read(address(name), calcsize('<' + fmt)))

    window = (17, 13, 16 + width, 260)
    for field, value in zip(('left', 'top', 'right', 'bottom'), window):
        put('window_' + field, 'i', value)
    for name, initial in (('inventory_scroll', scroll), ('button_latch', latch), ('held_item', held),
                          ('original_item', 88), ('original_row', 1), ('original_column', 2),
                          ('selection_3_stock', 32760), ('selection_3_enabled', 0)):
        put(name, 'h', initial, changes=True)
    put('selected_item', 'i', 99, changes=True)
    put('mouse_buttons', 'h', buttons)
    put('scroll_step', 'h', step)
    put('inventory_cursor_y', 'h', mouse_y)
    put('inventory_cursor_x', 'h', 177)
    put('active_player', 'B', 2)
    put('player_item_mode', '3B', 1 - split, 1 - split, split)
    put('scroll_row', 'B', 255, changes=True)
    put('occupied_rows', 'B', 255, changes=True)
    items = [0] * 36
    items[15] = item
    for slot, value in extra:
        items[slot] = value
    put('inventory_grid', '36h', *items, changes=True)
    groups = [0] * 48
    for slot, value in group:
        groups[8 * group_index + slot] = value
    put('item_groups', '48h', *groups)

    row = abs((scroll + 92) // 5 - 32) // 6
    mask = sum(1 << j for j in range(6) if any(items[6*j:6*j + 6]))
    other = mask & ~(1 << row)
    clip = CLIPS.get(width, DEFAULT)
    expected = []

    def tile(x, y, scale, pic, flags=2, bounds=clip):
        expected.append((DRAW, x << 16, y << 16, scale, 0, pic, 0, 0, flags, *bounds))

    tile(61, 4, 65536, 2093, 18, window)
    if row and (other << row) > 1:
        tile(152, 4, 65536, 381, 18, window)
    if other > (1 << row):
        tile(152, 45, 65536, 382, 18, window)
    focus = None
    for slot, pic in enumerate(items):
        x = 84 + 31 * (slot % 6)
        y = 31 + 32 * (slot // 6) + after
        over = abs(mouse_y - y) < 17 and abs(177 - x) < 16
        if over:
            focus = slot
        tile(x, y, 65536, (390 if combine else 380) if over else 400)
        if pic:
            tile(x, y, 32767, pic)
    if held or buttons & 1:
        assert focus == 15
    if event == 3:
        expected.append((SELECT, 3))
    elif event is not None:
        expected.append((SOUND, event, 0, 0, 0))
    if held and buttons & 1:
        tile(177, mouse_y, 32767, held)
    tile(177, mouse_y, 32767, 372)

    def guard(emu, access, at, size, value, user):
        if not (STACK - 192 <= at and at + size <= STACK):
            assert all(p in writable for p in range(at, at + size)), (hex(at), size)

    def hook(emu, pc, size, user):
        if start <= pc < start + len(code):
            if seen is not None:
                seen.add(pc - start)
            return
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret, = unpack('<I', emu.mem_read(sp, 4))
        assert start <= ret < start + len(code)
        args = tuple(emu.reg_read(r) for r in ARGS)
        if pc == ABS:
            signed = args[0] - (1 << 32) if args[0] >> 31 else args[0]
            emu.reg_write(ARGS[0], abs(signed))
        else:
            assert expected, hex(pc)
            if pc == DRAW:
                args += unpack('<8I', emu.mem_read(sp + 4, 32))
                sp += 32
            elif pc == SELECT:
                args = args[:1]
            wanted = tuple(v & 0xffffffff for v in expected.pop(0))
            assert (pc, *args) == wanted, ((pc, *args), wanted)
            for r in ARGS:
                emu.reg_write(r, 0xabcd000f)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4)
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_MEM_WRITE, guard)
    if seen is not None:
        cpu.hook_add(UC_HOOK_CODE, hook)
    else:
        for pc in (DRAW, ABS, SOUND, SELECT):
            cpu.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', STOP))
    sentinels = tuple(0x12340000 + j for j in range(len(SAVED)))
    for r, value in zip(SAVED, sentinels):
        cpu.reg_write(r, value)
    cpu.emu_start(start, STOP, count=25000)
    assert not expected
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 4
    assert tuple(cpu.reg_read(r) for r in SAVED) == sentinels
    assert get('inventory_scroll', 'h') == (after,)
    assert get('scroll_row', 'B') == (row,)
    assert get('occupied_rows', 'B') == (mask,)
    assert get('button_latch', 'h') == (buttons & 1,)
    assert get('held_item', 'h') == (end_held,)
    saved = (2, 3, item) if buttons & 1 and not held else (1, 2, 88)
    assert tuple(get('original_' + k, 'h')[0] for k in ('row', 'column', 'item')) == saved
    if end_item is not None:
        items[15] = end_item
    if restore:
        items[8] = 88
    assert get('inventory_grid', '36h') == tuple(items)
    assert get('selection_3_stock', 'h') == (-32726 if event == 3 else 32760,)
    assert get('selection_3_enabled', 'h') == (int(event == 3),)
    assert get('selected_item', 'i') == (3 if event == 3 else 99,)


def run(start, code, trace=True):
    seen = set() if trace else None
    for i, case in enumerate(cases(), 1):
        try:
            exercise(start, code, seen, **case)
        except Exception as error:
            raise AssertionError((i, case)) from error
    if trace:
        rows = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
        assert sum(s for _, s, _, _ in rows) == len(code)
        assert {pc for pc, *_ in rows} == seen, [hex(pc + start) for pc, *_ in rows if pc not in seen]
        print(f'PASS: {len(seen)} inventory instructions, {i} full panel cases at {start:#x}')
    return i

def check_objects(executable, build):
    import inventory_panel_layout as panel
    from check_placed_code import check_placements
    check_placements(
        executable, build, panel, replay=REPLAY,
        earlier={'invpan', 'invscrl', 'invgrid', 'invdraw', 'invdrop', 'invpick', 'actsect'},
        calls=(DRAW, ABS, SOUND, SELECT), shape=(106, 88), frame=(9, 10),
        sites_expected=211, data_sites=83, call_count=15, exercise=run,
        check_candidate=lambda entry, body: run(entry, body, trace=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    args = parser.parse_args()
    check_objects(args.exe.read_bytes(), args.build)
