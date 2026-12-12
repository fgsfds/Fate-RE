"""Test the actor sprite setup and case table with recorded engine callbacks."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, pack_into, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX as AX, UC_X86_REG_EDX as DX, UC_X86_REG_EBX as BX, UC_X86_REG_ECX as CX,
    UC_X86_REG_ESI as SI, UC_X86_REG_EDI as DI, UC_X86_REG_EBP as BP, UC_X86_REG_ESP as SP,
    UC_X86_REG_EIP as IP, UC_X86_REG_FPCW as FPCW, UC_X86_REG_FPSW as FPSW,
)
import actor_projectile as layout
from bind_melee_group import bind_switch_group
from check_compiled_runs import check_runs, instructions, reject_corruption
from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, verify_leaf_relocations

ENTRY, PREFIX, LENGTH = 0x129fc, 24, 1817
STACK, STOP = 0x3fe000, 0x3fff00
SPRITES, POSITIONS, VISIBLE = 0x2840a0, 0xa0a2c, 0x26cfa0
TILES, PLAYER = 0x274020, (0xdad9c, 0xdad5c, 0xdad1c)
ACTION, MODE, CONTACT = 0x82297, 0xe2f1c, 0x82be6
COUNT, LIST, BUFFER, MESSAGE = 0x82bee, 0xf053c, 0xe7e3c, 0x801f8
ROOT, TRUNCATE, ADJUST, SECTOR, SOUND, INSERT, FORMAT, ERROR = (
    0x4ca38, 0x60304, 0x1092e, 0x542c4, 0x34f79, 0x508b8, 0x601f3, 0x26a03)
SAVED = (SI, DI, BP)
SENTINELS = (0x12349876, 0xdea51234, 0xba11d00d)
SOUNDS = (64, 46, 27, 79, 155, 162)
CONTACT_TILES = (0x327, 0x323, 0x327, 0x362, 0x303)
TILE, ANGLE, HEIGHT, REPEAT = 47, 1711, 17, 7


@dataclass(frozen=True)
class Case:
    kind: int
    distance: int = 512
    mode: int = 1
    sector: int = 6
    player: int = 3
    count: int = 2
    speed: int = 389
    actor: int = 19
    slot: int = 11
    origin: tuple = (111, -222, 999)
    delta: tuple = (-305, 409, -888)


def cases():
    for kind in range(6):
        yield Case(kind, distance=511)
        yield Case(kind, slot=(0, 1, 7, 8, 17, 4095)[kind])
        yield Case(kind, count=510, actor=4095, speed=-1063, sector=0, player=0)
    yield Case(3, distance=343, mode=2)
    yield Case(0, distance=135, sector=-1, player=2)
    yield Case(4, distance=135, player=1)
    yield Case(5, distance=135, player=2)
    yield Case(1, distance=135, player=0)
    yield Case(2, count=511)
    yield Case(3, delta=(0, 0, 0), distance=0)
    yield Case(4, delta=(0, 0, 8192), distance=0, player=0)
    yield Case(5, origin=(0x7ffffff0, -0x7ffffff0, -0x7fffffff),
               delta=(814, -691, 80000), distance=1024, speed=0x7fff)
    yield Case(1, delta=(55, -19, 1), distance=57, speed=-32768, player=1)


def signed(v, bits=32):
    sign = 1 << (bits - 1)
    return ((v + sign) % (2 * sign)) - sign


def velocity(delta, speed, length):
    # Masked invalid FISTP stores the integer indefinite value with low word zero.
    if not length:
        return 0
    n = delta * speed
    value = abs(n) // length
    return signed(-value if n < 0 else value, 16)


def scenario(memory, code, case, visited):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(ENTRY - PREFIX, code)
    cpu.mem_write(TRUNCATE, memory[TRUNCATE:TRUNCATE + 29])
    actor, slot = SPRITES + 44 * case.actor, SPRITES + 44 * case.slot
    original = bytearray((i * 131 + 17) & 255 for i in range(44))
    pack_into('<iii', original, 0, *case.origin)
    pack_into('<h', original, 14, TILE)
    original[21] = REPEAT
    pack_into('<h', original, 28, ANGLE)
    cpu.mem_write(actor, bytes(original))
    cpu.mem_write(TILES + 2 * TILE, pack('<h', HEIGHT))
    target = bytearray(range(44))
    cpu.mem_write(slot, bytes(target))
    old = POSITIONS + 12 * case.slot
    previous = bytes(range(90, 102))
    cpu.mem_write(old, previous)
    flag = VISIBLE + (case.slot >> 3)
    cpu.mem_write(flag - 1, bytes((0x18, 0xff, 0x6e)))
    cpu.mem_write(ACTION, pack('<h', -1))
    cpu.mem_write(CONTACT, pack('<h', 0x32))
    cpu.mem_write(MODE, bytes([case.mode]))
    cpu.mem_write(COUNT, pack('<h', case.count))
    append = LIST + 2 * (case.count + 1)
    cpu.mem_write(append - 2, b'abcdef')
    source = (*case.origin[:2], signed(case.origin[2] - HEIGHT * REPEAT))
    dx, dy, dz = case.delta
    x, y, z = (signed(a + b) for a, b in zip(source, case.delta))
    for i, (addr, value) in enumerate(zip(PLAYER, (x, y, z))):
        cpu.mem_write(addr, pack('<i', signed(value + int(i >= case.player))))
    vx, vy, vz = (velocity(d, case.speed, case.distance) for d in case.delta)
    nx, ny, nz = (signed(a + (b >> 1)) for a, b in zip(source, (vx, vy, vz)))
    calls = []

    def record(_cpu, pc, _size, _user):
        eax, edx, ebx, ecx = [cpu.reg_read(r) for r in (AX, DX, BX, CX)]
        if pc == ROOT:
            calls.append((pc, eax))
            cpu.reg_write(AX, case.distance)
        elif pc == TRUNCATE:
            calls.append((pc,))
        elif pc == ADJUST:
            calls.append((pc, signed(eax)))
            cpu.reg_write(AX, 0xdecafbad)
        elif pc == SECTOR:
            calls.append((pc, signed(eax), signed(edx)))
            assert STACK - 88 <= ebx < STACK - 12
            cpu.mem_write(ebx, pack('<h', case.sector))
        elif pc == SOUND:
            calls.append((pc, eax, signed(edx), signed(ebx), ecx))
            for r in (AX, DX, BX, CX):
                cpu.reg_write(r, 0xa5a50000 + r)
        elif pc == INSERT:
            calls.append((pc, signed(eax), signed(edx)))
            cpu.reg_write(AX, 0xbeef0000 | case.slot)
        elif pc == FORMAT:
            calls.append((pc, *unpack('<II', cpu.mem_read(cpu.reg_read(SP) + 4, 8))))
            cpu.reg_write(AX, 14)
        elif pc == ERROR:
            calls.append((pc, eax))
        else:
            raise AssertionError(hex(pc))

    for addr in (ROOT, TRUNCATE, ADJUST, SECTOR, SOUND, INSERT, FORMAT, ERROR):
        if addr != TRUNCATE:
            cpu.mem_write(addr, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, record, begin=addr, end=addr)
    cpu.hook_add(UC_HOOK_CODE, lambda _c, pc, _n, _u: visited.add(pc),
                 begin=ENTRY, end=ENTRY + len(code) - PREFIX - 1)
    frame = pack('<III', STOP, 0xcccc0000 | (case.speed & 65535), 0xa5b60000 | case.kind)
    cpu.mem_write(STACK - 128, b'\x5a' * 128 + frame + b'\x3c' * 32)
    for r, v in zip(SAVED, SENTINELS):
        cpu.reg_write(r, v)
    for r, v in zip((AX, DX, BX, CX), (0x9abc0000 | case.actor, x, y, z)):
        cpu.reg_write(r, v & 0xffffffff)
    cpu.reg_write(SP, STACK)
    cpu.reg_write(FPCW, 0x37f)
    cpu.emu_start(ENTRY, STOP, count=600)
    assert (cpu.reg_read(IP), cpu.reg_read(SP)) == (STOP, STACK + 12)
    assert cpu.mem_read(STACK, 44) == frame + b'\x3c' * 32
    assert tuple(cpu.reg_read(r) for r in SAVED) == SENTINELS
    assert cpu.reg_read(FPCW) == 0x37f and (cpu.reg_read(FPSW) & 0x3800) == 0
    expected = [(ROOT, (dx * dx + dy * dy) & 0xffffffff)] + [(TRUNCATE,)] * 3
    close = case.distance < 512 and case.player == 3
    spawn = not close and case.sector >= 0
    if close:
        expected.append((ADJUST, -50))
    else:
        expected.append((SECTOR, nx, ny))
    contact = CONTACT_TILES[case.kind] if close and case.kind < 5 and case.mode != 2 else 0x32
    assert cpu.mem_read(ACTION, 2) == pack('<h', 2 if case.player >= 2 else -1)
    assert cpu.mem_read(CONTACT, 2) == pack('<h', contact)
    mask = 0xff
    if spawn:
        expected += [(SOUND, SOUNDS[case.kind], *case.origin[:2], 0), (INSERT, case.sector, 0)]
        if case.count >= 511:
            expected += [(FORMAT, BUFFER, MESSAGE), (ERROR, BUFFER)]
        kind = case.kind
        tile = (0x2fe, 0x30b, 0x311, 0x366, 0x30e, 0x366)[kind]
        repeat = (8, 6, 8, 8, 8, 18)[kind]
        lotag = (0x100, 0xa00, 0x100, 0x3000, 0x100, 0x4200)[kind]
        angle = ANGLE if kind in (0, 2, 3) else 0
        pack_into('<iiiHHbBB', target, 0, nx, ny, nz, 128, tile, -64, 0, 0)
        pack_into('<4B', target, 20, repeat, repeat, 0, 0)
        pack_into('<8h', target, 28, angle, case.actor if kind == 5 else 2, vx, vy, vz, lotag, 0, 0)
        previous = target[:12]
        mask ^= 1 << (case.slot & 7)
    assert calls == expected, (case, calls, expected)
    assert cpu.mem_read(actor, 44) == original
    assert cpu.mem_read(slot, 44) == target, (case, cpu.mem_read(slot, 44).hex(), target.hex())
    assert cpu.mem_read(old, 12) == previous
    assert cpu.mem_read(flag - 1, 3) == bytes((0x18, mask, 0x6e))
    assert cpu.mem_read(COUNT, 2) == pack('<h', case.count + spawn)
    assert cpu.mem_read(append - 2, 6) == (b'ab' + pack('<h', case.slot) + b'ef' if spawn else b'abcdef')


def check(executable, build):
    memory = image(executable)
    assert (layout.ENTRY, layout.SIZE, layout.LENGTH) == (ENTRY, PREFIX, LENGTH)
    placed, candidates, objects = check_runs(executable, memory, build, layout, (449, 56, 20))
    reject_corruption(layout, objects, (b'_tilesizy', b'_tilesizq'), (b'ksqrt_', b'ksqrx_'), PREFIX)
    table, data, refs, calls = layout.bind(objects[layout.OWNER])
    assert not data and not calls and len(refs) == 6
    assert table == executable[0x25600 + layout.BASE:0x25600 + ENTRY]
    fields = read_le_fixups(executable)['pointers']
    verify_leaf_relocations(table, refs, fields, layout.BASE, code_bindings=refs)
    linked = bytearray(table)
    for site, offset in refs.items():
        pack_into('<I', linked, site, 0x10000 + offset)
    assert linked == memory[layout.BASE:ENTRY]
    images = {'original': memory[layout.BASE:ENTRY + LENGTH],
              'placed': bytes(linked) + placed[ENTRY:ENTRY + LENGTH]}
    for unit, body in candidates.items():
        public, size, _ = layout.PUBLICS[unit]
        whole, data, pointers, calls = bind_switch_group(
            objects[unit], base=layout.BASE, loaded=True, symbol=public, prefix_size=PREFIX,
            data_targets=DATA_OFFSETS, call_targets=FUNCTION_ADDRESSES)
        assert whole[PREFIX:] == body and len(body) == size
        assert (len(data), len(pointers), len(calls)) == (55, 7, 20)
        images[unit] = whole
    trials = tuple(cases())
    for name, code in images.items():
        boundaries = {pc for pc, *_ in instructions(code[PREFIX:], ENTRY)}
        dispatch = set(unpack('<6I', code[:PREFIX]))
        assert len(dispatch) == 6 and dispatch <= boundaries
        visited = set()
        for case in trials:
            scenario(memory, code, case, visited)
        assert visited == boundaries, (name, boundaries ^ visited)
    print(f'PASS: {len(trials)} cases on {len(images)} images, all instructions, native x87 truncation, '
          'six compiler switch destinations, 62 LE references and 20 calls.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
