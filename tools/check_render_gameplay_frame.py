"""Exercise the complete gameplay renderer with bounded view, HUD and timing callbacks."""
import argparse
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import x86_const as reg

from build_watcom100a import gameplay_frame
from check_start_hook import DS
from fixture_guest import TraceGuest
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

ENTRY, PREFIX, SIZE = 0x2c48d, 80, 3376
STACK, STOP = 0x3ff000, 0x3fff00
MASK, FIX = 0xffffffff, 65536
FOCUS, CLOCK = 3, 177
ORDER = (3, 15, 7, 9, 0, 2, 5, 8, 11, 4, 13, 1, 12, 6, 10, 14)
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX, reg.UC_X86_REG_ESI,
         reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
WINDOW = (0, 0, 319, 183)
GUN, OFFSCREEN, RIPPLE = 102, 4094, 290


def signed(value):
    return ((value + 0x80000000) & MASK) - 0x80000000


def cases():
    for ratio in (-11, 0, 17777, FIX, FIX + 19):
        yield dict(ratio=ratio)
    for players in (2, 3, 4, 5, 8, 16):
        for backend in (0, 2):
            yield dict(players=players, backend=backend)
    # Exercise each motion comparison independently, including the stationary path.
    for movement in range(6):
        yield dict(players=6, backend=2, movement=movement)
    yield dict(players=2, backend=2, stale=True)
    yield dict(players=3, network=True, extras=True, ratio=0)
    yield dict(players=2, network=True, extras=True, listener=5)
    yield dict(players=4, listener=7, mode=1, length=41)
    yield dict(players=4, listener=15, network=True, overlay=True, extras=True)
    for tilt in (0, 512, 1024, 1555):
        for detail in (0, 1):
            yield dict(tilt=tilt, detail=detail, overlay=True, extras=True)
            yield dict(tilt=tilt, detail=detail, cold=True)
    for window, viewing in (((3, 1, 319, 192), FIX), ((0, 1, 318, 187), FIX), (WINDOW, 73728)):
        yield dict(overlay=True, window=window, viewing=viewing)
    for frame, tick in ((0, -1), (1, CLOCK - 12), (3, CLOCK - 13), (4, CLOCK - 2)):
        yield dict(hit=(frame, tick))
    for mode in (1, 2, 3):
        for length in (1, 40, 41, 120):
            yield dict(mode=mode, extras=True, length=length, visible=True)
    yield dict(mode=1, length=84)
    yield dict(mode=2, players=4, ripple=False, extras=True)


def run(guest, *, players=1, ratio=31876, mode=3, network=False, backend=0,
        movement=0, stale=False, listener=FOCUS, tilt=0, detail=0, cold=False,
        viewing=FIX, window=WINDOW, overlay=False, extras=False, visible=False,
        hit=None, ripple=True, length=0):
    cpu = guest.reset()

    def loc(name):
        return DS + DATA_OFFSETS['_' + name]

    def put(name, fmt, value, index=0):
        data = pack('<' + fmt, value)
        cpu.mem_write(loc(name) + index * len(data), data)

    def read(name, fmt='i', index=0):
        size = dict(i=4, h=2, B=1)[fmt]
        return unpack('<' + fmt, cpu.mem_read(loc(name) + index * size, size))[0]

    def text(name):
        return bytes(cpu.mem_read(loc(name), 128)).split(b'\0', 1)[0]

    order = ORDER[:players]
    first = order[0]
    focus_sector = FOCUS * 2 + 3
    old, now, ages = {}, {}, {}
    for slot, p in enumerate(ORDER):
        put('connectpoint2', 'h', ORDER[slot + 1] if slot + 1 < players else -1, p)
        put('cursectnum', 'h', p * 2 + 3, p)
        put('frame2draw', 'B', 9, p)
        ages[p] = 0x20000 if stale else slot * 3 + 2
        put('frameskipcnt', 'i', ages[p], p)
        x = (0, 40, 3200, 19000)[slot % 4]
        current = [12000 + x, -6700 + 29 * slot, -12000 + 16 * slot, 1910 - 47 * slot, 109 + slot, 932 + slot]
        prior = list(current)
        if p == FOCUS:
            prior = [11002, -5300, -22800, 23, 83, 1493]
        elif movement:
            prior[movement - 1] -= 4
        old[p], now[p] = prior, current
        for j, field in enumerate(('posx', 'posy', 'posz', 'ang', 'horiz', 'zoom')):
            fmt = 'h' if field == 'ang' else 'i'
            put(field, fmt, current[j], p)
            put('o' + field, fmt, prior[j], p)

    for name, value in dict(numplayers=players, connecthead=first, screenpeek=listener, myconnectindex=FOCUS,
                            toggled_mode=extras, overhead_map_width=303, close_hit_tile=111 if hit else 0,
                            close_hit_frame=hit[0] if hit else 0, weapon_tile=742 if extras else 0,
                            weapon_x_offset=-23, weapon_y_offset=19, frame_sync_error=extras).items():
        put(name, 'h', value)
    for name, value in dict(network_enabled=network, video_backend=backend, detailmode=detail,
                            gameplay_hud_key=32, frame_missed_packet=extras, timed_message_length=length).items():
        put(name, 'B', value)
    for name, value in dict(totalclock=CLOCK, xdim=333, ydim=199, world_tilt=tilt, viewingrange=viewing,
                            cachecount=extras, close_hit_last_tick=hit[1] if hit else -1,
                            timed_message_deadline=CLOCK - int(extras),
                            frame_text_message_timeout=CLOCK + int(extras)).items():
        put(name, 'i', value)
    for name, value in zip(('windowx1', 'windowy1', 'windowx2', 'windowy2'), window):
        put(name, 'i', value)
    put('dimensionmode', 'B', mode, FOCUS)
    put('overlay_enabled', 'h', int(overlay), listener)
    put('tilesizx', 'h', 8, GUN)
    put('tilesizy', 'h', 20, GUN)
    put('waloff', 'i', 0 if cold else 0x311000, OFFSCREEN)
    put('waloff', 'i', 0x322000 if ripple else 0, RIPPLE)
    put('gotpic', 'B', 0x85 if extras else 0x81, RIPPLE >> 3)
    put('show2dsector', 'B', 1 << (focus_sector & 7) if visible else 0, focus_sector >> 3)
    put('key_state', 'B', int(extras), 32)
    put('key_state', 'B', int(extras), 63)
    cpu.mem_write(loc('sector') + (listener * 2 + 3) * 40 + 28, b'\xf5')
    cpu.mem_write(loc('weapon_input') + 5 * listener, pack('<bbbh', -8, 2, 1, 0x177))
    tops = (5, 2, 17, 11, 3, 18, 7, 12)
    cpu.mem_write(loc('overlay_column_top'), bytes(tops))
    message = bytes(65 + i % 26 for i in range(200))
    cpu.mem_write(loc('timed_message_source'), message)

    expected, lines = [], []

    def emit(name, *args):
        expected.append((name, tuple(v & MASK for v in args)))

    emit('dointerpolations')
    emit('apply_crush_view_kick')
    frac = min(max(0, ratio), FIX)
    camera = []
    for j, (a, b) in enumerate(zip(old[FOCUS], now[FOCUS])):
        delta = b - a
        if j == 3:
            delta = ((delta + 1024) & 2047) - 1024
        camera.append(a + ((delta * frac) >> 16))
    x, y, z, angle, horizon, zoom = camera

    def rooms(p):
        view = camera if p == FOCUS else now[p]
        emit('drawrooms', *view[:5], p * 2 + 3)
        emit('update_sprite_view', *view[:2])
        emit('drawmasks')

    split = mode != 2 and players > 1 and not network
    direct = mode != 2 and not split
    clip = direct and overlay and window[0] == 0 and window[2] == 319 and viewing == FIX and tilt == 0
    tile = direct and (tilt or detail)
    masks = dict.fromkeys(ORDER, 9)
    if split:
        selected = set(order)
        if backend == 2:
            selected = {FOCUS}
            # Seed the historical stack slot. When every score ties INT_MIN,
            # no store takes place and the original code uses its prior value.
            winner = 7
            for _ in range(players // 4 + 1):
                best = -0x80000000
                for p in order:
                    if p in selected:
                        continue
                    distance = sum((now[p][j] - now[FOCUS][j]) ** 2 for j in (0, 1)) >> 12
                    weight = 1048576 // min(max(64, distance), 16384)
                    score = signed(weight * ages[p] * (2 if old[p][:5] != now[p][:5] else 1))
                    if score > best:
                        best, winner = score, p
                for p in order:
                    ages[p] = signed(ages[p] + (ages[p] >> 3) + 1)
                ages[winner] = 0
                selected.add(winner)
        for p in order:
            masks[p] = int(p in selected)
        if backend == 2:
            masks[winner] = 1

        def edges(n):
            if players <= 4:
                return (0, n // 2, n)
            return (0, n // 4, n // 2, n - n // 4, n)

        xs, ys = edges(333), edges(199)
        for slot, p in enumerate(order):
            if p in selected:
                row, col = divmod(slot, len(xs) - 1)
                emit('setview', xs[col], ys[row], xs[col + 1] - 1, ys[row + 1] - 1)
                rooms(p)
    hit_tile = 111 if hit else 0
    frame, tick = hit or (0, -1)
    if direct:
        if tile:
            if cold:
                emit('allocache', loc('waloff') + 4 * OFFSCREEN, 102400, loc('walock') + OFFSCREEN)
            emit('setviewtotile', OFFSCREEN, (320 if tilt & 1023 else 200) >> detail, 320 >> detail)
        rooms(FOCUS)
        if tile:
            emit('setviewback')
            emit('rotatesprite', 160 * FIX, 100 * FIX, (1 + detail) * FIX, tilt + 512,
                 OFFSCREEN, 0, 0, 70, *window)
        if overlay:
            emit('rotatesprite', 160 * FIX, 184 * FIX, FIX, 0, GUN, -11, 0, 2, *window)
        if hit:
            if tick == -1:
                emit('play_sound', 94, 0, 0, 0)
                tick = CLOCK
            if frame <= 3:
                emit('rotatesprite', 160 * FIX, 100 * FIX, 4 * FIX, 0, hit_tile + frame, 0, 0, 2, *window)
                if CLOCK - tick > 12:
                    frame, tick = frame + 1, CLOCK
            else:
                hit_tile, frame, tick = 0, 0, -1
        if extras:
            emit('draw_weapon_overlay', 742, -11, -8 | 2 | 1, 256, -23, 19)
            emit('draw_inventory_panel')
            emit('draw_status_panel')
        emit('draw_screen_text', 0, 100, 31, -1, loc('error_buffer'), 1)
        if extras:
            emit('rotatesprite', 304 * FIX, 16 * FIX, FIX // 2, 0, 861, 0, 0, 2, *window)
    if extras and ripple:
        emit('animate_ripple_texture', 0x322000)
    if not visible:
        emit('finalize_board_state', focus_sector)
    if mode != 3:
        scale = zoom * 303 // 320
        if mode == 2:
            emit('clearview', 0)
            emit('drawmapview', x, y, scale, angle)
        emit('draw_map_overlays', x, y, scale, angle)
    if length:
        for i in range(0, length + 1, 40):
            row = 160 + 8 * (i // 40 - (length - 1) // 40)
            emit('draw_screen_text', 0, row, 151, -1, loc('status_message_buffer'), 0)
            lines.append(message[i:min(length, i + 40)])
    if players >= 2 and listener != FOCUS:
        ordinal = order.index(listener) + 1 if listener in order else players + 1
        label = b'VIEW %d' % ordinal
        emit('format_string', loc('status_message_buffer'), loc('listener_view_format'), ordinal)
        emit('measure_message', loc('status_message_buffer'))
        emit('draw_screen_text', 333 // 2 - len(label) * 4, 0, 24, -1, loc('status_message_buffer'), 0)
        lines.append(label)
    if extras:
        emit('draw_screen_text', 68, 84, 31, 0, loc('frame_out_of_sync_text'), 0)
        emit('draw_screen_text', 68, 92, 31, 0, loc('frame_missed_packet_text'), 0)
        emit('draw_status_banner')
    emit('nextpage')
    emit('restoreinterpolations')

    actual = []
    low, high = [0] * 320, [0] * 320
    if direct and (tilt & 1023) == 512:
        for i in range(60 >> detail):
            high[i] = high[i + (260 >> detail)] = 1
    if clip:
        low[156:164] = [min(window[3] + 1, 174 + top) for top in tops]

    def check_clipping():
        assert cpu.mem_read(loc('startumost'), 640) == pack('<320h', *high)
        assert cpu.mem_read(loc('startdmost'), 640) == pack('<320h', *low)

    def callback(emu, pc, size, name):
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        want, values = expected[len(actual)]
        assert name == want, (len(actual), name, want)
        cdecl = name == 'format_string'
        nr = 0 if cdecl else min(4, len(values))
        rest = len(values) - nr
        ret, *stack = unpack('<%dI' % (rest + 1), emu.mem_read(sp, (rest + 1) * 4))
        args = tuple(emu.reg_read(r) for r in ARGS[:nr]) + tuple(stack)
        assert args == values, (name, args, values)
        actual.append((name, args))
        result = 0
        if name == 'allocache':
            assert read('walock', 'B', OFFSCREEN) == 255
            put('waloff', 'i', 0x311000, OFFSCREEN)
        if name == 'drawrooms':
            assert read('walock', 'B', OFFSCREEN) == (255 if tile else 0)
            check_clipping()
        if name == 'format_string':
            emu.mem_write(loc('status_message_buffer'), label + b'\0')
        if name == 'measure_message':
            result = len(text('status_message_buffer'))
        if name == 'draw_screen_text' and args[4] == loc('status_message_buffer'):
            assert text('status_message_buffer') == lines.pop(0)
        emu.reg_write(ARGS[0], result)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4 + (0 if cdecl else 4 * rest))
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    cpu.mem_write(STACK - 104 + 64, pack('<I', 7))
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for i, r in enumerate(SAVED):
        cpu.reg_write(r, 0xbeef0000 + i)
    cpu.reg_write(ARGS[0], FOCUS)
    cpu.reg_write(ARGS[1], ratio & MASK)
    guest.execute(STOP, 60000, callback)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(r) == 0xbeef0000 + i for i, r in enumerate(SAVED))
    assert actual == expected and not lines
    assert read('smoothratio') == frac
    assert all(read('frame2draw', 'B', p) == masks[p] for p in ORDER)
    assert all(read('frameskipcnt', 'i', p) == ages[p] for p in ORDER)
    assert read('close_hit_tile', 'h') == hit_tile and read('close_hit_frame', 'h') == frame
    assert read('close_hit_last_tick') == tick
    assert read('walock', 'B', OFFSCREEN) == int(bool(tile))
    assert read('waloff', 'i', OFFSCREEN) == (0 if cold and not tile else 0x311000)
    if clip:
        low[156:164] = [window[3] + 1] * 8
    check_clipping()
    assert read('gotpic', 'B', RIPPLE >> 3) == 0x81
    assert read('timed_message_length', 'B') == (0 if extras else length)
    assert read('key_state', 'B', 32) == int(extras and not direct)
    assert read('key_state', 'B', 63) == 0 and read('detailmode', 'B') == detail ^ extras
    assert read('cachecount') == int(extras and not direct)
    assert read('cursor_mode', 'B') == (255 if extras and direct else 0)


def exercise(base, code, unit=None):
    import frame_layout as layout
    expected = layout.INSTRUCTIONS[unit] if unit else 844
    seen = set()
    calls = {FUNCTION_ADDRESSES[symbol]: symbol[:-1] for symbol in gameplay_frame().calls}
    guest = TraceGuest(base, code, calls, prefix=PREFIX, seen=seen)
    for index, case in enumerate(cases(), 1):
        try:
            run(guest, **case)
        except Exception as exc:
            raise AssertionError((index, case, exc)) from exc
    insns = {a: (mn, ops) for a, _, mn, ops in
             Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code[PREFIX:], 0)}
    assert len(insns) == expected and set(insns) == seen, {hex(a): insns[a] for a in set(insns) - seen}
    assert index == 65
    return seen | {len(code) - PREFIX}


def check_switches(base, code, pointers, cuts, unit=None):
    import frame_layout as layout
    slots = set(range(0, PREFIX, 4))
    assert slots <= pointers.keys()
    dispatch = sorted(pointers.keys() - slots)
    assert [pointers[i] for i in dispatch] == [base, base + 16]
    # The guard control keeps the pre-scaled slot in ESI. All selected
    # dispatches, including both in the historical build, use EDI.
    opcode = bytes.fromhex('2effa6' if unit == layout.GUARD else '2effa7')
    for pos in dispatch:
        assert code[pos-3:pos] == opcode and pos - PREFIX - 3 in cuts
    for pos in slots:
        pc = pointers[pos] - base
        assert pc < len(code) and pc - PREFIX in cuts


def check_generated(module, blob):
    for base in (ENTRY - PREFIX, 0x330000):
        code, data, pointers, calls = module.bind(blob, base=base, loaded=True)
        assert len(code) == SIZE + PREFIX and len(data) == 215
        assert set(pointers) == set(range(0, PREFIX, 4)) | {0x3f8, 0x491}
        assert (pointers[0x3f8], pointers[0x491]) == (base, base + 16)
        assert all(base + PREFIX <= pointers[i] < base + len(code) for i in range(0, PREFIX, 4))
        assert len(calls) == 36 and set(calls.values()) == {FUNCTION_ADDRESSES[s] for s in module.calls}
        check_switches(base, code, pointers, exercise(base, code))


def check_bundled(executable, build):
    import frame_layout as layout
    from renderer_placements import check_passes
    module = gameplay_frame()
    repeats = dict(drawrooms_=3, update_sprite_view_=2, drawmasks_=2, rotatesprite_=4, draw_screen_text_=5)
    calls = {FUNCTION_ADDRESSES[s]: repeats.get(s, 1) for s in module.calls}
    assert sum(calls.values()) == 36
    assert module.switch_tables == layout.TABLES
    check_passes(executable, build, module, layout, exercise, references=dict.fromkeys(layout.PUBLICS, 215),
                 calls=calls, totals=(119, 757, 22), switch_check=check_switches)
    from le_fixups import read_le_fixups
    from verify_c_leaf import verify_leaf_relocations
    table, _, fields, _ = layout.bind((build / (layout.OWNER + '.obj')).read_bytes())
    assert table == executable[module.raw:module.raw + PREFIX] and len(fields) == 20
    verify_leaf_relocations(table, fields, read_le_fixups(executable)['pointers'],
                            layout.BASE, code_bindings=fields)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check_bundled(args.executable.read_bytes(), args.build)
