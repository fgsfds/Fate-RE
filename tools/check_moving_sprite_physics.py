"""Replay original/Watcom sprite physics against an independent integer model.

Only the absolute-value and event-table primitives run original callee code.
Clip, sector changes, z-range, angle, random, removal, sequence and blast
use recording stubs with explicit effects. No gameplay or DOSBox.
"""
from dataclasses import dataclass
from itertools import product
from struct import calcsize, pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.x86_const import (
    UC_X86_REG_EAX as AX, UC_X86_REG_EBX as BX,
    UC_X86_REG_ECX as CX, UC_X86_REG_EDX as DX, UC_X86_REG_EBP as BP,
    UC_X86_REG_ESI as SI, UC_X86_REG_EDI as DI, UC_X86_REG_ESP as SP,
    UC_X86_REG_EIP as IP, UC_X86_REG_EFLAGS as FLAGS,
)
from check_start_hook import image
from verify_c_leaf import bind_leaf_details
import argparse
from pathlib import Path
from struct import pack_into
from hashlib import sha256
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_moving_sprite_physics as physics
import bind_moving_sprite_rebound as rebound
import bind_moving_sprite_kick as kick
DATA,FUNCTIONS=physics.DATA,physics.FUNCTIONS
ENTRY,SIZE,BIAS,SYMBOL,PLACE=0x13860,1343,0x25600,physics.PUBLICS[0],0x13bfa

DS, STACK, STOP = 0x80000, 0x3fe000, 0x3fff00
SPRITES, WALLS, HEIGHT, SINE = (DS + DATA[key] for key in (
    '_moving_sprite_records', '_moving_sprite_walls', '_tile_height', '_sine_table'))
COUNT, LIST, TICKS = (DS + DATA[key] for key in (
    '_moving_sprite_count', '_moving_sprites', '_ticks_per_step'))
EVENT_COUNT, EVENT_LIST = DS + 0x3be6, DS + 0x77124
SAVED = (BX, CX, DX, SI, DI, BP)
SENTINELS = tuple(0x12345670 + i for i in range(len(SAVED)))
FORMAT = '<iiiHh8B8hHH'
assert calcsize(FORMAT) == 44

BASE = {
    'x': 100, 'y': -200, 'z': 1000, 'cstat': 1, 'tile': 42,
    'shade': 0, 'palette': 0, 'clipdist': 11, 'filler': 0,
    'xrepeat': 30, 'yrepeat': 5, 'xoffset': 0, 'yoffset': 0,
    'sector': 2, 'status': 4, 'angle': 0, 'owner': -1,
    'vx': 3, 'vy': -4, 'vz': -500, 'lotag': 0, 'hitag': 0, 'extra': 0x4017,
}

TABLE = [0] * 2048
TABLE[575], TABLE[1087], TABLE[1662] = 14400, -11008, -6208
TABLE[17], TABLE[529] = -211, 1411
WALL, POINT2 = 7, 79
WALL_START, WALL_END = (33, 40), (-99, 181)
TILE_HEIGHT = 44


@dataclass(frozen=True)
class Motion:
    hit: int = 0
    sector: int | None = None
    floor_z: int = 82000
    floor_hit: int = 0x4002


@dataclass(frozen=True)
class Case:
    name: str
    entries: tuple = ((5, {}),)
    motion: Motion = Motion()
    tick: int = 1
    wall_angle: int = 63
    roll: int = 0x7f811
    retile: int | None = None
    blast_extra: int | None = None


def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >= 1 << (bits - 1) else value


def create_state(case):
    order = [index for index, _ in case.entries]
    state = {index: {**BASE, **overrides} for index, overrides in case.entries}
    return order, state


def oracle(case):
    order, sprites = create_state(case)
    events, calls = [], []
    count = len(order)
    floor, reported = case.motion.floor_z, case.motion.floor_hit
    position = 0
    while position < count:
        index = order[position]
        s = sprites[index]
        height = 2 * s['yrepeat'] * TILE_HEIGHT if s['cstat'] & 128 else 0
        s['z'] = signed(s['z'] + s['vz'] * case.tick)
        s['vz'] = signed(s['vz'] + case.tick * 100, 16)
        calls.append(('clip', index, s['x'], s['y'], s['z'], s['sector'],
                      signed(s['vx'] * case.tick * 512), signed(s['vy'] * case.tick * 512),
                      2 * s['clipdist'], height, height, 0))
        s['x'], s['y'] = signed(s['x'] + 7), signed(s['y'] - 9)
        hit = case.motion.hit
        if hit and signed(s['vx'] ** 2 + s['vy'] ** 2) >= 512:
            assert hit & 4095 == WALL
            calls.append(('angle', WALL_END[0] - WALL_START[0], WALL_END[1] - WALL_START[1]))
            normal = case.wall_angle + 512
            sin2 = TABLE[normal % 2048] * TABLE[(normal + 512) % 2048] // 8192
            cos2 = TABLE[(2 * normal + 512) % 2048]
            vx, vy = s['vx'], s['vy']
            s['vx'] = signed((-vx * cos2 - vy * sin2) // 65536, 16)
            s['vy'] = signed((vy * cos2 - vx * sin2) // 65536, 16)
        sector = case.motion.sector
        if sector is not None and 0 <= sector != s['sector']:
            calls.append(('sector', index, sector))
            s['sector'] = sector
        if s['vz'] >= 0:
            calls.append(('range', s['x'], s['y'], s['z'], s['sector'],
                          s['cstat'] & ~1, 2 * s['clipdist'], 0))
            if signed(s['vz'] * case.tick) > signed(floor - height - s['z']):
                hit = hit or reported
                if s['tile'] not in (0x23e, 0x262, 0x353):
                    s['z'] = signed(floor - height)
                    if reported >= 0xc000:
                        calls.append(('random',))
                        ang = case.roll % 2048
                        s['vx'], s['vy'] = TABLE[(ang + 512) % 2048] // 16, TABLE[ang] // 16
                        s['vz'] = -300
                    else:
                        s['vz'] = -(s['vz'] // 2)
                        if s['lotag'] & 0xff00:
                            settle = True
                        else:
                            calls.append(('abs', s['vz']))
                            settle = abs(s['vz']) <= signed(65 * case.tick)
                        if settle:
                            if s['extra'] & 0x8000:
                                calls.append(('remove', index))
                                s['status'] = -1
                            else:
                                s['vx'] = s['vy'] = s['vz'] = 0
                                s['extra'] &= ~0x4000
                            order[position] = order[count - 1]
                            count -= 1
                            if not s['extra'] & 0x8000:
                                calls.append(('sequence', index, s['extra'], count))
                                if case.retile is not None:
                                    s['tile'] = case.retile
        if hit:
            if s['hitag'] & 0x200:
                calls.append(('event', index, hit & 0xffff))
                events.append((index, hit & 0xffff))
            if s['tile'] in (0x23e, 0x262, 0x353):
                if hit < 0x8000:
                    s['extra'] |= 0x2000
                calls.append(('sequence', index, s['extra'], count))
                if case.retile is not None:
                    s['tile'] = case.retile
                calls.append(('blast', index, s['extra'], count))
                if case.blast_extra is not None:
                    s['extra'] = case.blast_extra
                order[position] = order[count - 1]
                count -= 1
                s['extra'] &= ~0x4000
        position += 1
    return count, order, sprites, events, calls


def exercise(mapped, body, case, check_owner=False):
    order, sprites = create_state(case)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(ENTRY, body)
    events, calls = [], []

    def put(address, fmt, *values):
        cpu.mem_write(address, pack('<' + fmt, *values))

    def read(address, fmt):
        result = unpack('<' + fmt, cpu.mem_read(address, calcsize('<' + fmt)))
        return result[0] if len(result) == 1 else result

    def sprite_address(index):
        return SPRITES + 44 * index

    put(COUNT, 'h', len(order))
    put(TICKS, 'i', signed(case.tick))
    put(HEIGHT, '4096h', *([TILE_HEIGHT] * 4096))
    put(SINE, '2048h', *TABLE)
    put(WALLS + 32 * WALL, 'iih', *WALL_START, POINT2)
    put(WALLS + 32 * POINT2, 'ii', *WALL_END)
    for position, index in enumerate(order, 1):
        put(LIST + 2 * position, 'h', index)
        put(sprite_address(index), FORMAT[1:], *sprites[index].values())

    def clobber(*registers):
        for reg in registers:
            cpu.reg_write(reg, 0x992a0000 + reg)

    def primitive(_cpu, address, _size, name):
        eax, edx, ebx, ecx = (cpu.reg_read(reg) for reg in (AX, DX, BX, CX))
        index = signed(eax, 16)
        pointer = sprite_address(index)
        if name == 'clipmove_':
            stack = cpu.reg_read(SP)
            assert edx == eax + 4 and ebx == eax + 8
            index = (eax - SPRITES) // 44
            assert eax == sprite_address(index) and index in sprites
            calls.append(('clip', index, read(eax, 'i'), read(edx, 'i'),
                          read(ebx, 'i'), read(ecx, 'h'), *read(stack + 4, '6i')))
            put(eax, 'i', signed(read(eax, 'i') + 7))
            put(edx, 'i', signed(read(edx, 'i') - 9))
            if case.motion.sector is not None:
                put(ecx, 'h', case.motion.sector)
            clobber(BX, CX, DX)
            cpu.reg_write(AX, 0x9abc0000 | case.motion.hit)
        elif name == 'get_z_range_':
            stack = cpu.reg_read(SP)
            ceil_z, ceil_hit, floor_z, floor_hit, radius, mask = read(stack + 4, '6I')
            matches = [n for n in sprites if read(sprite_address(n), 'iii') ==
                       tuple(map(signed, (eax, edx, ebx)))]
            assert len(matches) == 1
            cstat = read(sprite_address(matches[0]) + 12, 'H')
            calls.append(('range', signed(eax), signed(edx), signed(ebx), signed(ecx, 16),
                          cstat, radius, mask))
            assert read(ceil_hit, 'I') == read(floor_hit, 'I') == 0
            put(ceil_z, 'i', -3000)
            put(ceil_hit, 'I', 0x4001)
            put(floor_z, 'i', case.motion.floor_z)
            put(floor_hit, 'I', case.motion.floor_hit)
            clobber(AX, BX, CX, DX)
        elif name == 'getangle_':
            calls.append(('angle', signed(eax), signed(edx)))
            cpu.reg_write(AX, case.wall_angle)
            clobber(DX)
        elif name == 'change_sprite_sector_':
            calls.append(('sector', index, signed(edx, 16)))
            put(pointer + 24, 'h', signed(edx, 16))
            clobber(AX, BX, CX, DX)
        elif name == 'random_value_':
            calls.append(('random',))
            cpu.reg_write(AX, case.roll)
        elif name == 'absolute_int_':
            calls.append(('abs', signed(eax)))
        elif name == 'remove_sprite_':
            calls.append(('remove', index))
            put(pointer + 26, 'h', -1)
            count = read(COUNT, 'h')
            position = next(pos for pos in range(1, count + 1) if read(LIST + 2 * pos, 'h') == index)
            put(LIST + 2 * position, 'h', read(LIST + 2 * count, 'h'))
            put(COUNT, 'h', count - 1)
            clobber(AX)
        elif name == 'start_sequence_':
            calls.append(('sequence', index, read(pointer + 42, 'H'), read(COUNT, 'h')))
            if case.retile is not None:
                put(pointer + 14, 'h', case.retile)
            clobber(AX)
        elif name == 'append_sprite_event_':
            calls.append(('event', index, edx & 0xffff))
        elif name == 'apply_sprite_blast_':
            calls.append(('blast', index, read(pointer + 42, 'H'), read(COUNT, 'h')))
            if case.blast_extra is not None:
                put(pointer + 42, 'H', case.blast_extra)
            clobber(AX)
        else:
            raise AssertionError((address, name))

    def rebound_ingress(_cpu,address,size,_):
        offset=cpu.reg_read(BP);index=offset//44
        assert offset%44==0 and 0<=index<4096 and index in sprites
        assert signed(cpu.reg_read(AX))==-(read(SPRITES+offset+36,'h')>>1)
        frame=cpu.reg_read(SP)
        assert frame==STACK-72
        assert read(frame+12,'i')==case.motion.floor_z
        initial=sprites[index]
        height=TILE_HEIGHT*initial['yrepeat']*2 if initial['cstat']&128 else 0
        assert read(frame+28,'i')==height
    if check_owner:cpu.hook_add(UC_HOOK_CODE,rebound_ingress,begin=PLACE,end=PLACE)

    for name, address in FUNCTIONS.items():
        if name == 'absolute_int_':
            cpu.mem_write(address, mapped[address:address + 7])
        elif name == 'append_sprite_event_':
            cpu.mem_write(address, mapped[address:address + 81])
        elif name in ('clipmove_', 'get_z_range_'):
            cpu.mem_write(address, bytes.fromhex('c21800'))
        else:
            cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, primitive, user_data=name, begin=address, end=address)

    for reg, sentinel in zip(SAVED, SENTINELS):
        cpu.reg_write(reg, sentinel)
    guard = b'\xa5' * 32
    cpu.mem_write(STACK, pack('<I', STOP) + guard)
    cpu.reg_write(SP, STACK)
    cpu.emu_start(ENTRY, STOP, count=5000)
    assert cpu.reg_read(IP) == STOP and cpu.reg_read(SP) == STACK + 4
    assert tuple(cpu.reg_read(reg) for reg in SAVED) == SENTINELS
    assert cpu.mem_read(STACK + 4, len(guard)) == guard

    for index in sprites:
        values = read(sprite_address(index), FORMAT[1:])
        sprites[index] = dict(zip(BASE, values))
    for pos in range(1, read(EVENT_COUNT, 'h') + 1):
        events.append(read(EVENT_LIST + pos * 4, 'hH'))
    return read(COUNT, 'h'), [read(LIST + 2 * i, 'h') for i in range(1, len(order) + 1)], sprites, events, calls


def replay_slice(mapped, placed):
    original = mapped[PLACE:PLACE + len(placed)]
    assert original == placed
    for code in (original, placed):
        for index, vz, floor, height in product((0, 5, 4095), (0, 1, 2, 251, 32767),
                                               (1000, -2000000000, 0x7fffffff),
                                               (0, 440, -220000000)):
            cpu = Uc(UC_ARCH_X86, UC_MODE_32)
            cpu.mem_map(0, 0x400000)
            cpu.mem_write(PLACE, code)
            frame = bytearray(b'\x8b' * 48)
            frame[0x0c:0x10] = pack('<i', floor)
            frame[0x1c:0x20] = pack('<i', height)
            cpu.mem_write(STACK, bytes(frame))
            rebound = -(vz // 2)
            cpu.reg_write(AX, rebound & 0xffffffff)
            cpu.reg_write(SP, STACK)
            cpu.reg_write(BP, index * 44)
            cpu.reg_write(DX, 0xabcd1234)
            for reg,value in zip((BX,CX,SI,DI),(0x91234567,0xa1234567,0xb1234567,0xc1234567)):
                cpu.reg_write(reg,value)
            cpu.reg_write(FLAGS,0xad7)
            sprite = SPRITES + index * 44
            cpu.mem_write(sprite, bytes(range(44)))
            cpu.emu_start(PLACE, PLACE + len(placed), count=10)
            expected_z = signed(floor - height)
            expected_sprite = bytearray(range(44))
            expected_sprite[36:38] = pack('<h', rebound)
            expected_sprite[8:12] = pack('<i', expected_z)
            assert cpu.mem_read(sprite, 44) == expected_sprite
            assert cpu.mem_read(STACK, len(frame)) == frame
            assert cpu.reg_read(IP) == PLACE + len(placed)
            assert cpu.reg_read(SP) == STACK and cpu.reg_read(BP) == index * 44
            assert signed(cpu.reg_read(AX)) == expected_z and signed(cpu.reg_read(DX)) == height
            assert tuple(cpu.reg_read(r) for r in (BX,CX,SI,DI))==(0x91234567,0xa1234567,0xb1234567,0xc1234567)
            left,right,result=floor&0xffffffff,height&0xffffffff,expected_z&0xffffffff
            flags=(int(left<right)|int((result&255).bit_count()%2==0)<<2|
                   int(bool((left^right^result)&16))<<4|int(result==0)<<6|
                   (result>>31)<<7|int(bool((left^right)&(left^result)&0x80000000))<<11)
            assert cpu.reg_read(FLAGS)&0x8d5==flags
    print('PASS: 135 slice cases per original/placed stream, with register and frame guards')


IMPACT_PARTS = {
    # Placed address, private context start, size, absolute placements.
    'dispatch_tagged_moving_sprite_event_probe': (0x13ce5, 0x13c83 - ENTRY, 14, {}),
    'classify_moving_sprite_impact_tile_probe': (0x13cf8, 0x13c94 - ENTRY, 29, {6: 0x2840ae}),
    'flag_moving_sprite_impact_probe': (0x13d26, 0x13cc0 - ENTRY, 10, {5: 0x2840cb}),
}
STACK, SPRITES, EVENT_COUNT, EVENT_LIST = 0x3fe000, 0x2840a0, 0x83be6, 0xf7124
APPEND = FUNCTIONS['append_sprite_event_']
IMPACT_SAVED = {BX: 0xb2048033, CX: 0xc1234567, SI: 0xdeadbeef, DI: 0x348772ce, BP: 0x19993330}
ZERO_FLAG = 1 << 6



def impact_machine(address, code, index, stack):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(address, code)
    cpu.mem_write(STACK, stack)
    cpu.reg_write(SP, STACK)
    cpu.reg_write(AX, index)
    cpu.reg_write(DX, 0xfaab3400)
    for reg, sentinel in IMPACT_SAVED.items():
        cpu.reg_write(reg, sentinel)
    return cpu


def impact_guard(cpu, frame, target):
    assert cpu.reg_read(IP) == target
    assert cpu.reg_read(SP) == STACK
    assert cpu.mem_read(STACK, len(frame)) == frame
    assert all(cpu.reg_read(reg) == value for reg, value in IMPACT_SAVED.items())


def replay_impact(mapped, candidates):
    count = 0
    for name, placed in candidates.items():
        address, _, size, _ = IMPACT_PARTS[name]
        original = mapped[address:address + size]
        assert placed == original
        for code in (original, placed):
            if name.startswith('dispatch'):
                for index, collision, ignore in product((17, 4095), (0xdeadbeef, 0x00008000, 0x400c), (False, True)):
                    frame = b'\xa5' * 32 + pack('<I', collision) + b'\xf3' * 12
                    cpu = impact_machine(address, code, index, frame)
                    cpu.mem_write(APPEND, mapped[APPEND:APPEND + 81])
                    cpu.reg_write(FLAGS, 0x202 | (ZERO_FLAG if ignore else 0))
                    seen = []
                    def hook(_cpu, _a, _s, _u):
                        seen.append((cpu.reg_read(AX), cpu.reg_read(DX)))
                    cpu.hook_add(UC_HOOK_CODE, hook, begin=APPEND, end=APPEND)
                    cpu.emu_start(address, address + size, count=40)
                    impact_guard(cpu, frame, address + size)
                    assert seen == ([] if ignore else [(index, collision & 65535)])
                    assert unpack('<h', cpu.mem_read(EVENT_COUNT, 2)) == (0 if ignore else 1,)
                    if not ignore:
                        assert unpack('<hH', cpu.mem_read(EVENT_LIST + 4, 4)) == (index, collision & 65535)
                    count += 1
            elif name.startswith('classify'):
                for index, tile in product((5, 4095), (0x23e, 0x262, 0x353, 0x352, 0x23f, -1, -32768)):
                    frame = b'\xa5' * 48
                    cpu = impact_machine(address, code, index, frame)
                    cpu.mem_write(SPRITES + index * 44 + 14, pack('<h', tile))
                    # Include the original JNE to check the live flags at the
                    # end of the compiler slice. The take/skip destinations are
                    # original reference addresses outside the slice.
                    cpu.mem_write(address + size, mapped[address + size:address + size + 2])
                    def stop_at_successor(_cpu, _a, _s, _u):
                        cpu.emu_stop()
                    for target in (0x13d17, 0x13d80):
                        cpu.hook_add(UC_HOOK_CODE, stop_at_successor, begin=target, end=target)
                    cpu.emu_start(address, 0, count=12)
                    impact = tile in (0x23e, 0x262, 0x353)
                    impact_guard(cpu, frame, 0x13d17 if impact else 0x13d80)
                    assert cpu.reg_read(AX) == tile & 0xffffffff
                    assert bool(cpu.reg_read(FLAGS) & ZERO_FLAG) == impact
                    count += 1
            else:
                for index, extra in product((0, 5, 4095), (0x400f, 0xa012, 0x0012, 0x8012)):
                    frame = b'\xa5' * 48
                    cpu = impact_machine(address, code, index, frame)
                    sprite_address = SPRITES + index * 44
                    s = bytes(range(42)) + pack('<H', extra)
                    cpu.mem_write(sprite_address, s)
                    cpu.emu_start(address, address + size, count=6)
                    impact_guard(cpu, frame, address + size)
                    assert cpu.mem_read(sprite_address, 44) == s[:42] + pack('<H', extra | 0x2000)
                    assert cpu.reg_read(AX) == index * 44
                    count += 1
    assert count == 76
    print(f'PASS: {count // 2} per-stream section cases with original branches, '
          'real event append, and preserved frame/registers')



def replay_kick(original,private):
    assert len(original)==16 and private[:16]==original and private[-1:]==b'\xc3'
    place,entry,caller,return_at=0x13b9f,0x70000,0x71000,0x71005
    preserved={BX:0x11223344,CX:0x22334455,DX:0x33445566,BP:0x44556677,
               SI:0x55667788,DI:0x66778899,SP:STACK}
    phases=(0,1,17,511,512,1024,1536,2047,2048,2560)
    high=(0,0x4ff0000,0x80000000,0xfff00000)
    amplitudes=(0,-1,1,-15,15,-32768,32767,14400)
    for is_private in (False,True):
        for phase,upper,amplitude in product(phases,high,amplitudes):
            cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
            cpu.mem_write(entry if is_private else place,private if is_private else original)
            cpu.mem_write(caller,b'\xe8'+pack('<i',entry-return_at))
            sample=SINE+2*(phase&2047);page=sample&~0xfff
            guard=bytearray((i*29+43)&255 for i in range(4096))
            guard[sample-page:sample-page+2]=pack('<h',amplitude);cpu.mem_write(page,bytes(guard))
            frame=bytearray((i*37+13)&255 for i in range(128));cpu.mem_write(STACK-64,bytes(frame))
            for reg,value in preserved.items():cpu.reg_write(reg,value)
            cpu.reg_write(AX,upper|phase);cpu.reg_write(FLAGS,0xad7)
            trace=[]
            def memory(uc,access,address,width,value,_):
                reading=access==UC_MEM_READ
                if address==sample:
                    assert reading and width==2;trace.append('sample');return
                assert is_private and address==STACK-4 and width==4
                if reading:
                    assert int.from_bytes(uc.mem_read(address,4),'little')==return_at
                    trace.append('return')
                else:
                    assert value==return_at;frame[60:64]=pack('<I',return_at);trace.append('call')
            cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,memory)
            cpu.emu_start(caller if is_private else place,return_at if is_private else place+16,count=8)
            quotient=amplitude//16;flags=cpu.reg_read(FLAGS)
            assert cpu.reg_read(IP)==(return_at if is_private else place+16)
            assert cpu.reg_read(AX)==quotient&0xffffffff
            expected=((amplitude>>3)&1)|int((quotient&255).bit_count()%2==0)<<2|int(quotient==0)<<6|int(quotient<0)<<7
            assert flags&0xc5==expected # SAR count four leaves AF/OF undefined.
            assert all(cpu.reg_read(reg)==value for reg,value in preserved.items())
            assert trace==(['call','sample','return'] if is_private else ['sample'])
            assert bytes(cpu.mem_read(STACK-64,128))==frame and bytes(cpu.mem_read(page,4096))==guard
    print('PASS: 320 scalar/original/private kick cases; placed bytes exact; full phase mask, signed sample, defined SAR flags, exact read width, all other registers, page/frame guards and native CALL/RET')

def main(exe,build):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    original=reference[ENTRY+BIAS:ENTRY+BIAS+SIZE]
    assert sha256(original).hexdigest()=='e365731a3c062930b3a6490acd6ff37dc83bc2fd68e222b35fe6b4fa55637a40'
    pointers=read_le_fixups(reference)['pointers'];assert len(dict(pointers.between(ENTRY,ENTRY+SIZE)))==80
    mapped=image(reference);placed=bytearray(mapped);bounce=None;impacts={}
    for module,obj in ((physics,'movphys'),(rebound,'movreb'),(kick,'movkick')):
        blob=(build/(obj+'.obj')).read_bytes();module.verify_context(blob)
        for name,a,b,address in module.SECTIONS:
            body,fields=module.bind_section(blob,name,address,{})
            assert body==reference[address+BIAS:address+BIAS+b-a]
            verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
            runtime=bytearray(body)
            for offset,target in fields.items():pack_into('<I',runtime,offset,DS+target)
            placed[address:address+b-a]=runtime
            if module is rebound:bounce=bytes(runtime)
            elif module is physics:
                key={'moving_sprite_tagged_event':'dispatch_tagged_moving_sprite_event_probe',
                     'moving_sprite_impact_tile':'classify_moving_sprite_impact_tile_probe',
                     'moving_sprite_impact_flag':'flag_moving_sprite_impact_probe'}[name]
                impacts[key]=bytes(runtime)
    assert bytes(placed)==mapped
    private,_=bind_leaf_details((build/'movphys.obj').read_bytes(),SYMBOL,
                               {k:DS+v for k,v in DATA.items()},address=ENTRY,functions=FUNCTIONS)
    # The original clipmove/getzrange shared RET consumes six stack arguments.
    assert reference[0x52c85+BIAS:0x52c88+BIAS]==bytes.fromhex('c21800')
    candidates={'original':mapped[ENTRY:ENTRY+SIZE],'placed':bytes(placed[ENTRY:ENTRY+SIZE]),'private':private}
    cases = (
        Case('empty', entries=()),
        Case('upward+sector', motion=Motion(sector=4)),
        Case('upward+invalid-sector', motion=Motion(sector=-1)),
        Case('wrapped-motion', entries=((5, {'z': 0x7fffffff, 'vz': -1025, 'vx': -32768}),), tick=0x50001),
        Case('word-gravity-wrap', entries=((5, {'vz': 32760}),)),
        Case('floor-clearance-equality', entries=((5, {'vz': 1, 'cstat': 0x181}),),
             motion=Motion(floor_z=1542)),
        Case('floor-clearance-exceeds-travel', entries=((5, {'vz': 1, 'cstat': 0x181}),),
             motion=Motion(floor_z=1543)),
        Case('running-bounce', entries=((5, {'vz': 201, 'cstat': 0x881, 'hitag': 0x200}),),
             motion=Motion(floor_z=1600)),
        Case('settled-and-skip-tail', entries=((5, {'vz': 30}), (6, {'x': 12345})),
             motion=Motion(floor_z=1100)),
        Case('lotag-forces-settle', entries=((5, {'vz': 1000, 'lotag': 0x100}),),
             motion=Motion(floor_z=1450), retile=77),
        Case('remove-on-settle', entries=((5, {'vz': 500, 'extra': 0xc017, 'lotag': 0x100}),),
             motion=Motion(floor_z=1200)),
        Case('floor-sprite-kick', entries=((5, {'vz': 500, 'cstat': 128, 'hitag': 0x200}),),
             motion=Motion(floor_z=1200, floor_hit=0xc000)),
        Case('floor-hit-low-part-only-in-event', entries=((5, {'vz': 500, 'hitag': 0x200}),),
             motion=Motion(floor_z=1200, floor_hit=0x10007)),
        Case('wall-collision-event-wins', entries=((5, {'vz': 500, 'hitag': 0x201}),),
             motion=Motion(hit=0x8007, floor_z=1200, floor_hit=0xc001)),
        Case('wall-speed-below-threshold', entries=((5, {'vx': 15, 'vy': 16, 'hitag': 0x200}),),
             motion=Motion(hit=0x8007)),
        Case('wall-speed-at-threshold', entries=((5, {'vx': 16, 'vy': 16, 'hitag': 0x200}),),
             motion=Motion(hit=0x8007)),
        Case('wall-reflection-negative', entries=((5, {'vx': -300, 'vy': 311}),),
             motion=Motion(hit=0x8007)),
        Case('wall-norm-wrap', entries=((5, {'vx': -32768, 'vy': -32768}),),
             motion=Motion(hit=0x8007)),
        Case('impact-from-floor', entries=((5, {'tile': 0x23e, 'vz': 300, 'hitag': 0x200}),),
             motion=Motion(floor_z=1100, floor_hit=0x7fff), blast_extra=0xf015),
        Case('impact-at-8000', entries=((5, {'tile': 0x262, 'hitag': 0x200}),),
             motion=Motion(hit=0x8000), retile=33),
        Case('impact-also-on-ascent', entries=((5, {'tile': 0x353, 'hitag': 0x200}),),
             motion=Motion(hit=0x7fff)),
        Case('live-count-traversal', entries=((5, {'x': 12}), (6, {'x': 99}), (10, {'x': -859}))),
    )
    for label,code in candidates.items():
        for case in cases:
            assert exercise(mapped,code,case,label in ('original','placed'))==oracle(case),(label,case.name)
    replay_slice(mapped,bounce)
    replay_impact(mapped,impacts)
    helper,_=bind_leaf_details((build/'movkick.obj').read_bytes(),kick.PUBLICS[0],
                              {k:DS+v for k,v in DATA.items()},address=0x70000)
    replay_kick(mapped[0x13b9f:0x13baf],helper)
    print(f'PASS: {len(cases)} scalar/original/placed/private physics scenarios; '
          '92 native bytes, five DATA LE sites, one call and three branches; '
          'whole 1343-byte owner/80 LE targets; callee saves, argument guards, '
          'actual primitive RET/RET-24; collision, RNG, deletion, animation and blast bodies modeled')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
