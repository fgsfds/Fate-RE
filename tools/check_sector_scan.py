"""Exercise complete sector scans, including sprite selection and projection."""
import argparse
from pathlib import Path
from struct import pack

from bunch_fixture import MOVED, addr, exercise, Scene
from check_start_hook import image

ENTRY, SIZE, EXIT = 0x44bd6, 1853, 0x44764
SECTOR, NEXT, WALL, FIRST = 3, 11, 37, 41
ROOM = ((8, -9), (8, 0), (8, 9), (-8, 9), (-8, -9))
CLOSE = ((4, -9), (4, 0), (4, 9), (-8, 9), (-8, -9))
SPRITES = ((4, 0, 0, 8, 8), (-4, 0, 0, 8, 8), (-5, 0, 16, 8, 8),
           (2, 1, 0x8000, 1, 1), (2, 1, 0, 0, 8), (2, 1, 0, 8, 0))


def cases():
    yield dict(start=-1)
    yield dict(points=(), sprites=())
    yield dict(expected=((0, 32), (33, 63)))
    yield dict(show=True, mapping=False)
    yield dict(limit=1023, show=True)
    yield dict(limit=1024)
    yield dict(facing=1)
    for portal, visited, masked in ((0, False, False), (0, True, False), (0, False, True),
                                    (1, False, False), (3, False, False)):
        yield dict(points=CLOSE, portal=portal, visited=visited, masked=masked)
    for points in (
            ((8, -8), (8, 8), (0, 0)),
            ((8, -3), (8, 3), (-1, 3), (-1, -3)),
            ((8, 1), (8, 7), (4, 10), (-8, -2)),
            ((8, -16), (4, -10), (-1, -8), (-4, 2)),
            ((8, -8), (4, -2), (4, -1), (8, 8), (8, -8)),
            ((-8, -2), (8, -1), (8, 3), (-8, 4)),
            ((-1, -8), (3, 4), (8, -8)),
            ((5, -7), (-2, 8), (2, 0), (-8, -1)),
            ((5, -1), (5, 0), (5, 1), (5, 2), (5, 3)),
            ((5, -1), (-5, -1), (-5, 1), (5, 1)),
            ((3, -4), (3, 5), (6, -5), (6, 5)),
            ((12, 12), (12, 18), (4, 0)),
            ((30, -1), (120, -2), (90, -6)),
            ((50000, 0), (50000, 10), (30000, 12))):
        yield dict(points=points, portal=0)


def run(s: Scene, start=SECTOR, points=ROOM, sprites=SPRITES, portal=-1,
        masked=False, visited=False, mapping=True, show=False, limit=2, facing=0, expected=None):
    cpu, put, get = s.cpu, s.put, s.get
    put('automapping', int(mapping), fmt='B')
    put('showinvisibility', int(show), fmt='B')
    put('gotsector', 8 if visited else 0, 1, 'B')
    put('show2dsector', 0x10, fmt='B')
    put('headspritesect', FIRST if sprites else -1, SECTOR)
    put('headspritesect', -1, NEXT)
    put('spritesortcnt', limit, fmt='i')
    for key, n in (('halfxdimen', 32), ('xdimen', 64), ('globalposx', 173), ('globalposy', -121),
                   ('cosglobalang', 0 if facing else 16384), ('singlobalang', 16384 if facing else 0)):
        put(key, n, fmt='i')

    chosen = []
    for i, (x, y, flags, width, height) in enumerate(sprites):
        index = FIRST + i
        put('nextspritesect', index+1 if i+1 < len(sprites) else -1, index)
        data = bytearray([i + 5] * 44)
        data[:14] = pack('<iiiH', x+173, y-121, 101, flags)
        data[20:22] = bytes([width, height])
        cpu.mem_write(addr('sprite') + index*44, bytes(data))
        if (start >= 0 and (show or not flags & 0x8000) and width and height and
                limit + len(chosen) < 1024 and (flags & 48 or (y if facing else x) > 0)):
            data[30:32] = pack('<h', index)
            chosen.append(data)

    cpu.mem_write(addr('sector') + SECTOR*40, pack('<hh', WALL, len(points)))
    for i, (x, y) in enumerate(points):
        next_wall = WALL + (i+1) % len(points)
        cpu.mem_write(addr('wall') + (WALL+i)*32, pack('<iihhhh', x+173, y-121, next_wall, -1,
                                                       NEXT if i == portal else -1, 32 if masked else 0))
    s.invoke(start, EXIT, 56)
    assert get('spritesortcnt', fmt='i') == limit + len(chosen)
    for i, data in enumerate(chosen, limit):
        assert cpu.mem_read(addr('tsprite') + i*44, 44) == data
    assert get('show2dsector', fmt='B') == (0x18 if start >= 0 and mapping else 0x10)
    assert get('gotsector', fmt='B') == (8 if start >= 0 else 0)
    assert get('scan_sector_depth') == 0
    if points == CLOSE and portal >= 0:
        entered = portal in (0, 1) and not masked and not visited
        assert get('gotsector', 1, 'B') == (8 if visited or entered else 0)
        assert get('scan_sector_stack') == (NEXT if entered else SECTOR)
    scans, bunches = get('room_scan_count'), get('room_bunch_count')
    assert 0 <= bunches <= scans <= len(points)
    links = set()
    for i in range(bunches):
        node = get('bunchfirst', i)
        while True:
            assert 0 <= node < scans and node not in links
            links.add(node)
            assert get('scan_sector', node) == SECTOR
            assert WALL <= get('thewall', node) < WALL + len(points)
            assert 0 <= get('xb1', node, 'i') <= get('xb2', node, 'i') < 64
            assert min(get(key, node, 'i') for key in ('scan_left_depth', 'scan_right_depth')) >= 256
            if get('p2', node) < 0:
                assert node == get('bunchlast', i)
                break
            node = get('p2', node)
    assert len(links) == scans
    if expected:
        assert bunches == 1
        assert tuple((get('xb1', i, 'i'), get('xb2', i, 'i')) for i in range(scans)) == expected


def check(base, code):
    digest = '367715d1743ed1d98768effa31e8d998dd1db319ad30fb08d982da54868caa45'
    exercise(base, code, cases(), run, digest, 26, (484, 486), (0x107,))


def check_generated(module, blob):
    for base in (ENTRY, MOVED):
        code, data, local, branches = module.bind(blob, base=base, loaded=True)
        assert (len(code), len(data), len(local)) == (SIZE, 112, 0)
        assert branches == {15: EXIT, SIZE-4: EXIT}
        assert code[13:15] == b'\x0f\x8c' and code[-5] == 0xe9
        check(base, code)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path, nargs='?')
    args = parser.parse_args()
    executable = args.executable.read_bytes()
    memory = image(executable)
    check(ENTRY, memory[ENTRY:ENTRY+SIZE])
    if args.object:
        from build_watcom100a import sector_scan
        module = sector_scan()
        blob = args.object.read_bytes()
        check_generated(module, blob)
        assert module.bind(blob, loaded=True)[0] == memory[ENTRY:ENTRY + SIZE]
