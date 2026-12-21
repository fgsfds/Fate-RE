"""Run the full tagged-object search through the linked segment-intersection code."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE

from check_start_hook import DS, image
from differential import Contract, Machine, Region
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

BASE = FUNCTION_ADDRESSES['neartag_']
CROSS = FUNCTION_ADDRESSES['lintersect_']
TRACE = FUNCTION_ADDRESSES['hitscan_']
EXIT = BASE - 6
END = FUNCTION_ADDRESSES['rintersect_']
OUT, STACK, STOP = 0x3e0000, 0x3f0000, 0x3fff00
X, Y, Z = 320, -777, -200
NONE = (-1, -1, -1, 0)


@dataclass(frozen=True)
class Wall:
    x: int = 64
    portal: int = -1
    low: int = 0
    high: int = 0
    y1: int = -32
    y2: int = 32
    sector: int = 0


@dataclass(frozen=True)
class Sprite:
    x: int = 32
    y: int = 0
    z: int = 0
    low: int = 1
    high: int = 0
    sector: int = 0
    centered: bool = False
    offset: int = 0
    width: int = 8
    height: int = 8
    xr: int = 4
    yr: int = 4


def cases():
    for overrides in (dict(sector=-1), dict(mode=0), dict(mode=4), dict(mode=255)):
        yield dict(walls=[Wall(low=1)], sprites=[Sprite()], queue=(), **overrides)
    yield {}
    yield dict(walls=[Wall(), Wall(high=1)], sprites=[Sprite(low=0, high=1)])
    yield dict(mode=2, walls=[Wall(low=1)], sprites=[Sprite()])
    yield dict(walls=[Wall(y1=32, y2=-32, low=1)])
    yield dict(walls=[Wall(x=144, low=1), Wall(y1=10, low=1)], calls=2)
    yield dict(walls=[Wall(low=-1)], expected=(-1, 0, -1, 64), calls=1)
    yield dict(mode=2, walls=[Wall(high=-1)], expected=(-1, 0, -1, 64), calls=1)
    yield dict(walls=[Wall(portal=1)], tags=(1, 0), queue=(0, 1),
               expected=(1, -1, -1, 64), calls=1)
    yield dict(mode=3, walls=[Wall(portal=1, low=1)], tags=(0, -5), queue=(0, 1),
               expected=(1, 0, -1, 64), calls=1)
    yield dict(mode=2, walls=[Wall(portal=1, low=1)], tags=(1, 0), queue=(0, 1), calls=1)
    # Enter a portal twice, then encounter a return portal and a tagged wall.
    yield dict(walls=[Wall(16, 1), Wall(32, 1), Wall(48, 0, sector=1),
                      Wall(64, low=1, sector=1)], queue=(0, 1), calls=4,
               expected=(-1, 3, -1, 64))
    # The second cut uses a truncated 24-bit fraction of the shortened ray.
    third = ((1 << 24) // 3) * 96 >> 24
    yield dict(walls=[Wall(96, low=1), Wall(32, low=1), Wall(64, low=1)],
               expected=(-1, 1, -1, third), calls=3)
    yield dict(walls=[Wall(64, 1, low=1)], tags=(1, 1), queue=(0, 1),
               sprites=[Sprite(16, sector=1)], expected=(1, 0, 0, 16), calls=1)
    yield dict(walls=[Wall(low=1)], sprites=[Sprite(64), Sprite(96)],
               expected=(-1, 0, -1, 64), calls=1)
    yield dict(sprites=[Sprite()], expected=(-1, -1, 0, 32))
    yield dict(mode=2, sprites=[Sprite(low=0, high=-2)], expected=(-1, -1, 0, 32))
    yield dict(mode=3, sprites=[Sprite(80), Sprite(20, high=1), Sprite(32)],
               expected=(-1, -1, 1, 20))
    yield dict(sprites=[Sprite(0), Sprite(-16), Sprite(128), Sprite(130)])
    yield dict(sprites=[Sprite(z=-1), Sprite(z=129), Sprite(y=3)])
    yield dict(sprites=[Sprite(z=128, y=-2)], expected=(-1, -1, 0, 32))
    yield dict(sprites=[Sprite(z=-64, centered=True)], expected=(-1, -1, 0, 32))
    yield dict(sprites=[Sprite(z=-16, offset=-1)], expected=(-1, -1, 0, 32))
    yield dict(sprites=[Sprite(offset=1), Sprite(y=4, width=16, z=144, height=9)],
               expected=(-1, -1, 1, 32))
    yield dict(angle=1024, sprites=[Sprite(-30)], expected=(-1, -1, 0, 30))
    yield dict(angle=-512, sprites=[Sprite(0, -31)], expected=(-1, -1, 0, 31))
    yield dict(angle=2560, sprites=[Sprite(0, 40)], expected=(-1, -1, 0, 40))
    yield dict(distance=0, sprites=[Sprite()])
    # 65536 squared wraps to zero, despite a positive dot product.
    yield dict(distance=65536, sprites=[Sprite()])


def at(name):
    return DS + DATA_OFFSETS['_' + name]


def scenario(group, start, body, seen, *, sector=0, mode=1, angle=0, distance=128,
             walls=(), tags=(0, 0), sprites=(), expected=NONE, queue=(0,), calls=0):
    writable = (Region('out', OUT, 16), Region('queue', at('clipsectorlist'), 8))
    machine = Machine(Contract(start, STOP, STACK, 32, results=('eax',),
                               instruction_limit=10000), body, writable)
    # Relocate the compiled callee and its shared exit with the caller.
    shift = start - BASE
    machine.add_code(CROSS + shift, group[CROSS - TRACE:END - TRACE])
    machine.add_code(EXIT + shift, group[EXIT - TRACE:BASE - TRACE])
    machine.write(OUT, b'\xa5' * 16)
    machine.write(at('clipsectorlist'), b'\xff' * 8)
    for index, value in enumerate((0, 16384, 0, -16384)):
        machine.write(at('sintable') + 1024 * index, pack('<h', value))
    for index in (0, 1):
        sec = at('sector') + 40 * index
        group = [j for j, wall in enumerate(walls) if wall.sector == index]
        if group:
            assert group == list(range(group[0], group[0] + len(group)))
            machine.write(sec, pack('<hh', group[0], len(group)))
        if index:
            machine.write(sec + 34, pack('<hh', *tags))
        chain = [j for j, sprite in enumerate(sprites) if sprite.sector == index]
        machine.write(at('headspritesect') + index * 2, pack('<h', chain[0] if chain else -1))
        for j, link in zip(chain, chain[1:] + [-1]):
            machine.write(at('nextspritesect') + j * 2, pack('<h', link))
    for j, wall in enumerate(walls):
        address = at('wall') + 32 * j
        other = j + len(walls)
        machine.write(address, pack('<iihhh', X + wall.x, Y + wall.y1, other, -1, wall.portal))
        machine.write(address + 26, pack('<hh', wall.low, wall.high))
        machine.write(at('wall') + 32 * other, pack('<ii', X + wall.x, Y + wall.y2))
    for j, sprite in enumerate(sprites):
        address = at('sprite') + 44 * j
        tile = 99 + j
        machine.write(address, pack('<iiihh', X + sprite.x, Y + sprite.y, Z + sprite.z,
                                    128 if sprite.centered else 0, tile))
        machine.write(address + 20, pack('<BB', sprite.xr, sprite.yr))
        machine.write(address + 38, pack('<hh', sprite.low, sprite.high))
        machine.write(at('tilesizx') + 2 * tile, pack('<h', sprite.width))
        machine.write(at('tilesizy') + 2 * tile, pack('<h', sprite.height))
        machine.write(at('picanm') + 4 * tile, pack('<xxbx', sprite.offset))

    def trace(cpu, pc, size, _):
        if start <= pc < start + len(body):
            seen.add(pc - start)
        if pc == CROSS + shift:
            machine.record('cross')

    machine.cpu.hook_add(UC_HOOK_CODE, trace)
    registers = dict(eax=X, edx=Y, ebx=Z, ecx=sector, esi=0x1234, edi=0x5678, ebp=0x4321)
    result = machine.run(registers, (angle, OUT, OUT + 4, OUT + 8, OUT + 12, distance, mode))
    assert result.registers['eax'] == 0
    assert len(result.calls) == calls, result.calls
    assert unpack('<4h', result.memory['queue']) == queue + (-1,) * (4 - len(queue))
    sector_id, wall_id, sprite_id, hit = expected
    assert result.memory['out'] == pack('<hHhHhHi', sector_id, 0xa5a5, wall_id, 0xa5a5,
                                         sprite_id, 0xa5a5, hit), unpack('<hxxhxxhxxi', result.memory['out'])


def exercise(base, group):
    start = base + BASE - TRACE
    body = group[BASE - TRACE:CROSS - TRACE]
    seen = set()
    for count, case in enumerate(cases(), 1):
        try:
            scenario(group, start, body, seen, **case)
        except Exception as exc:
            raise AssertionError((count, case, exc)) from exc
    offsets = {pc for pc, _, _, _ in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(body, 0)}
    assert len(offsets) == 463 and seen == offsets, sorted(map(hex, seen ^ offsets))
    print(f'PASS: neartag at {start:#x}, {count} cases, all {len(seen)} instructions')


def check_linked(module, blob, executable):
    memory = image(executable)
    for start in (TRACE, 0x330000):
        group, data, pointers, calls = module.bind(blob, base=start, loaded=True)
        assert sum(BASE - TRACE <= site < CROSS - TRACE for site in data) == 23 and not pointers
        assert calls[BASE - TRACE + 0x263] == start + CROSS - TRACE
        if start == TRACE:
            assert group[EXIT - TRACE:] == memory[EXIT:TRACE + len(group)]
        exercise(start, group)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path, nargs='?')
    args = parser.parse_args()
    executable = args.executable.read_bytes()
    exercise(TRACE, image(executable)[TRACE:END])
    if args.object:
        from build_watcom100a import hitscan
        check_linked(hitscan(), args.object.read_bytes(), executable)
