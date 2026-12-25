"""Check vertical collision queries against explicit geometry and both link addresses."""
import argparse
from pathlib import Path
from struct import calcsize, pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
from verify_historical_zrange import ENTRY, SIZE

STACK, OUT, STOP = 0x3f0000, 0x3e0000, 0x3fff00
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
SAVED = (reg.UC_X86_REG_EBP, reg.UC_X86_REG_EDI, reg.UC_X86_REG_ESI)
SENTINELS = (0x12345678, 0xaaccee44, 0x12344321)
HEIGHTS, SEGMENT, RESTORE = (FUNCTION_ADDRESSES[name + '_'] for name in
                             ('getzsofslope', 'clipinsideboxline', 'clipmove_return'))
DEFAULT = (-8192, 16384, 8192, 16384)
NEIGHBOR = (-2048, 16385, 2600, 16385)
SINE = (0, 11585, 16384, 11585, 0, -11585, -16384, -11585)


def cases():
    yield dict(sector=-1, expected=(-2147483648, -1, 2147483647, -1), queue=(), calls=())
    yield dict()
    yield dict(origin=(300, -140, 1234), sprites=((300, -140, 1024, 1, 0),),
               expected=(1024, 49152, 8192, 16384))
    yield dict(origin=(300, -140, 777), sprites=((300, -140, 1024, 17, 0),),
               calls=(0, 'segment'), expected=(-8192, 16384, 896, 49152))
    yield dict(origin=(-40, 20, 77), edges=((-32, -44, -32, 84),),
               calls=(0, 1), queue=(0, 1), expected=NEIGHBOR)
    right = (8, -64, 8, 64)

    def portal(*edges, **options):
        return dict(edges=edges, expected=NEIGHBOR, queue=(0, 1),
                    calls=(0,) + (1,) * len(edges), **options)

    # Neighbor collection uses the larger box. Only the inner box narrows the range.
    for scale in (8, 32, 1100):
        for edge in ((scale, -64, scale, 64), (-scale, 64, -scale, -64),
                     (-64, -scale, 64, -scale), (64, scale, -64, scale)):
            if scale == 8:
                yield portal(edge)
                yield dict(edges=(edge[2:] + edge[:2],))
            else:
                yield dict(edges=(edge,), queue=(0, 1) if scale == 32 else (0,))
    yield portal(right, right)
    yield portal((4, -64, 12, 64))
    yield portal((12, -64, 4, 64))
    yield dict(edges=(right,), neighbor=-1)
    yield dict(edges=((17, -64, 17, 64),), queue=(0, 1))
    yield dict(edges=((1041, -64, 1041, 64),))
    for mode, mask in ((0, 1), (1, 64)):
        yield dict(edges=(right,), mode=mode, flags=mask)
        yield portal(right, mode=mode, flags=mask ^ 65)
    yield portal(right, mode=2, flags=65)
    for planes, parallax in (((-768, 4096), (1, 0)), ((-4096, 768), (0, 1))):
        yield dict(edges=(right,), planes=planes)
        yield portal(right, planes=planes, edit=1)
        yield portal(right, planes=planes, parallax=parallax)
    yield dict(edges=(right,), slopes=(-9000, 9000), calls=(0, 1), queue=(0, 1))

    def sprite(x=0, y=0, z=1024, status=1, angle=0):
        return x, y, z, status, angle

    ceiling, floor = (-1024, 49152, 8192, 16384), (-8192, 16384, 896, 49152)
    yield dict(sprites=(sprite(-25, -25, -1024),), expected=ceiling)
    yield dict(sprites=(sprite(-26),))
    yield dict(sprites=(sprite(y=26),))
    yield dict(sprites=(sprite(z=32),))
    yield dict(sprites=(sprite(z=0),))
    yield dict(sprites=(sprite(status=49),))
    yield dict(sprites=(sprite(status=256),))
    yield dict(sprites=(sprite(status=257),), mode=2)
    yield dict(sprites=(sprite(status=256),), mode=1, expected=floor)
    yield dict(sprites=(sprite(), sprite(z=-1024), sprite(z=512), sprite(z=-512)),
               expected=(-512, 49155, 384, 49154))
    yield dict(sprites=(sprite(z=-1024),), edges=(right,), sprite_sector=1,
               expected=(-1024, 49152, 2600, 16385), calls=(0, 1), queue=(0, 1))
    for alignment in (0, 16):
        calls = (0, 'segment') if alignment else (0,)
        yield dict(sprites=(sprite(status=alignment | 1),), expected=floor, calls=calls)
        yield dict(sprites=(sprite(status=alignment | 129),), animation=(0, -2),
                   expected=(-8192, 16384, 992, 49152), calls=calls)
    yield dict(sprites=(sprite(status=17),), line_hit=False, calls=(0, 'segment'))
    for angle in (0, 256, 512, 768, 1024, 1280, 1536, 1792):
        yield dict(sprites=(sprite(-4, 9, -1024, 21, angle),), animation=(2, 1),
                   expected=(-1040, 49152, 8192, 16384), calls=(0, 'segment'))
        for flip in (0, 4, 8, 12):
            yield dict(sprites=(sprite(status=33 | flip, angle=angle),),
                       expected=(-8192, 16384, 1024, 49152))
        for x, y in ((64, 0), (-64, 0), (0, -64), (0, 64)):
            yield dict(sprites=(sprite(x, y, 1024, 33, angle),))
    # At 45 degrees each long edge can straddle both axes in the margin.
    for x, y in ((-26, 10), (10, -26)):
        yield dict(sprites=(sprite(x, y, 1024, 33, 256),), expected=(-8192, 16384, 1024, 49152))
    for z, visible in ((-1024, 8), (1024, 0)):
        yield dict(sprites=(sprite(z=z, status=97 | (visible ^ 8)),))
        yield dict(sprites=(sprite(z=z, status=97 | visible),),
                   expected=ceiling if z < 0 else (-8192, 16384, 1024, 49152))


def run(start, code, seen, tail, *, restore=RESTORE, origin=(0, 0, 0), sector=0, mode=0, edges=(), neighbor=1, flags=0,
        planes=(-4096, 4096), parallax=(0, 0), edit=0, slopes=(-2048, 2600),
        sprites=(), animation=(0, 0), sprite_sector=0, line_hit=True, calls=(0,),
        expected=DEFAULT, queue=(0,)):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, bytes(code))
    if tail:
        cpu.mem_write(restore, tail)

    def at(name):
        return DS + DATA_OFFSETS['_' + name]

    def write(addr, fmt, *values):
        cpu.mem_write(addr, pack('<' + fmt, *values))

    def read(addr, fmt):
        return unpack('<' + fmt, cpu.mem_read(addr, calcsize('<' + fmt)))

    write(OUT - 4, '6i', *([-777] * 6))
    write(STACK, '7I', STOP, OUT, OUT + 4, OUT + 8, OUT + 12, 16, 0x12345600 | mode)
    write(at('clipsectorlist'), '4h', -1, -1, -1, -1)
    write(at('clipsectnum'), 'h', -7)
    write(at('editstatus'), 'h', edit)
    write(at('sector'), 'hh', 0, len(edges))
    write(at('sector') + 40, 'hhiihh', 0, 0, *planes, *parallax)
    for i, (x1, y1, x2, y2) in enumerate(edges):
        end = i + len(edges)
        write(at('wall') + i * 32, 'iihhhh', x1, y1, end, -1, neighbor, flags)
        write(at('wall') + end * 32, 'ii', x2, y2)

    write(at('headspritesect'), 'hh', -1, -1)
    if sprites:
        write(at('headspritesect') + 2 * sprite_sector, 'h', 0)
    write(at('tilesizx') + 2, 'h', 16)
    write(at('tilesizy') + 2, 'h', 8)
    write(at('picanm') + 5, 'bb', *animation)
    for i, value in enumerate(SINE):
        write(at('sintable') + 512 * i, 'h', value)
    for i, (x, y, z, status, angle) in enumerate(sprites):
        slot = at('sprite') + 44 * i
        write(slot, 'iiihh', x, y, z, status, 1)
        write(slot + 18, 'BxBB', 2, 8, 4)
        write(slot + 28, 'h', angle)
        write(at('nextspritesect') + 2 * i, 'h', i + 1 if i + 1 < len(sprites) else -1)

    ox, oy = (v & 0xffffffff for v in origin[:2])
    log = []

    def step(emu, pc, size, _):
        if tail and restore <= pc < restore + len(tail):
            return
        if start <= pc < start + len(code):
            seen.add(pc - start)
            return
        sp = emu.reg_read(reg.UC_X86_REG_ESP)
        ret, = read(sp, 'I')
        assert start <= ret < start + len(code)
        a, d, b, c = (emu.reg_read(r) for r in ARGS)
        if pc == HEIGHTS:
            assert a in (0, 1) and (d, b) == (ox, oy)
            fp, = read(sp + 4, 'I')
            assert (c, fp) == ((STACK - 104, STACK - 108) if a else (OUT, OUT + 8))
            cz, fz = slopes if a else (DEFAULT[0], DEFAULT[2])
            write(c, 'i', cz)
            write(fp, 'i', fz)
            log.append(a)
            result, cleanup = 0, 4
        elif pc == SEGMENT:
            x, y, _, status, angle = sprites[0]
            sx = SINE[angle // 256] * 8
            sy = SINE[(angle // 256 + 6) % 8] * 8
            center = 8 + (-animation[0] if status & 4 else animation[0])
            x1, y1 = x - (sx * center >> 16), y - (sy * center >> 16)
            assert (a, d, b, c) == (ox, oy, x1 & 0xffffffff, y1 & 0xffffffff)
            assert read(sp + 4, '3i') == (x1 + (sx * 16 >> 16), y1 + (sy * 16 >> 16), 17)
            log.append('segment')
            result, cleanup = int(line_hit), 12
        else:
            raise AssertionError(f'Unexpected call to {pc:#x}')
        emu.reg_write(reg.UC_X86_REG_EAX, result)
        emu.reg_write(reg.UC_X86_REG_ESP, sp + 4 + cleanup)
        emu.reg_write(reg.UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, step)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    for r, value in zip(ARGS, (*origin, 0x13570000 | (sector & 0xffff))):
        cpu.reg_write(r, value & 0xffffffff)
    for r, value in zip(SAVED, SENTINELS):
        cpu.reg_write(r, value)
    cpu.emu_start(start, restore, count=12000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == restore
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK - 12
    assert read(STACK - 12, '4I') == SENTINELS + (STOP,)
    assert tuple(log) == calls, (log, calls)
    assert read(OUT - 4, '6i') == (-777, *expected, -777), (read(OUT, '4i'), expected)
    assert read(at('clipsectnum'), 'h') == (len(queue) if sector >= 0 else -7,)
    assert read(at('clipsectorlist'), '4h') == queue + (-1,) * (4 - len(queue))
    if tail:
        cpu.emu_start(restore, STOP, count=4)
        assert cpu.reg_read(reg.UC_X86_REG_EIP) == STOP
        assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK + 28
        assert tuple(cpu.reg_read(r) for r in SAVED) == SENTINELS


def exercise(start, code, tail=None, *, restore=RESTORE):
    seen = set()
    for i, options in enumerate(cases(), 1):
        try:
            run(start, code, seen, tail, restore=restore, **options)
        except Exception as exc:
            raise AssertionError((i, options, exc)) from exc
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    missing = [hex(pc) for pc, _, _, _ in instructions if pc not in seen]
    assert not missing, missing
    print(f'PASS: getzrange at {start:#x}, {i} cases, {len(seen)} instructions')


def check_generated(module, blob):
    assert module.raw - 0x25600 == ENTRY and module.instructions == SIZE
    for start in (ENTRY, 0x330000):
        code, data, local, calls = module.bind(blob, base=start, loaded=True)
        assert len(data) == 37 and not local
        assert calls == {162: HEIGHTS, 937: HEIGHTS, 1677: SEGMENT, 2962: RESTORE}
        exercise(start, code)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path, nargs='?')
    args = parser.parse_args()
    executable = args.executable.read_bytes()
    memory = image(executable)
    exercise(ENTRY, memory[ENTRY:ENTRY + SIZE], memory[RESTORE:RESTORE + 6])
    if args.object:
        from build_watcom100a import vertical_range
        module = vertical_range()
        blob = args.object.read_bytes()
        check_generated(module, blob)
        assert module.bind(blob, loaded=True)[0] == memory[ENTRY:ENTRY + SIZE]
