"""Independent mathematical oracle and callback ABI replay for the original and C object."""
from copy import deepcopy
from pathlib import Path
from struct import calcsize, pack, unpack

from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32, Uc
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX,
                              UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EDX,
                              UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP)
from check_start_hook import image
from held_projection import CONTEXTS, DATA, ENTRY, FUNCTIONS, SIZE, SPANS
from dataclasses import replace
from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
import verify_c_leaf
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups
from hashlib import sha256
import argparse
DATA_BIAS = 0x80000
DATA=dict(DATA)
for _name in ('previous_x','previous_y','previous_z'):
    DATA['_'+_name]=DATA['_held_'+_name]


STACK, STOP = 0x3ffe00, 0x3fff00
FRAME = STACK - 24 - 28
BASE = DATA_BIAS + DATA['_sprite']
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
SENTINELS = (0x4cd5f607, 0x18293a4b, 0x5c6d7e8f, 0x9021a3b4,
             0xc5d6e7f8, 0x193a5b7c, 0x8d6e4f10)
TARGETS = {v:k[:-1] for k,v in FUNCTIONS.items()}
TYPES = {
    'advance_clock': 'h', 'mouse_side': 'h', 'mouse_forward': 'h', 'mouse_vertical': 'h',
    'held_sprite_type': 'h', 'held_sprite': 'h', 'holding_sprite': 'h',
    'mouse_motion_disabled': 'h', 'cursor_mode': 'B', 'release_timer': 'h',
    'player_sector': 'h', 'player_z': 'I', 'player_y': 'I', 'player_x': 'I',
    'player_angle': 'h', 'mouse_buttons': 'H', 'vertical_bias': 'I',
    'previous_x': 'I', 'previous_y': 'I', 'previous_z': 'I',
}
FIELDS = {
    'x': ('I', 0), 'y': ('I', 4), 'z': ('I', 8), 'cstat': ('H', 12),
    'tile': ('h', 14), 'yrepeat': ('B', 21), 'sector': ('h', 24),
    'xvel': ('H', 32), 'yvel': ('H', 34), 'zvel': ('h', 36),
}
SLOTS = (3, 5, 11)
GLOBALS = {
    'advance_clock': 0, 'mouse_side': -212, 'mouse_forward': 287, 'mouse_vertical': -63,
    'held_sprite_type': -17, 'held_sprite': 3, 'holding_sprite': 1,
    'mouse_motion_disabled': 0, 'cursor_mode': 0, 'release_timer': 0,
    'player_sector': -7, 'player_x': 2345, 'player_y': 65000, 'player_z': 4000,
    'player_angle': -2050, 'mouse_buttons': 0x9b01, 'vertical_bias': 44,
    'previous_x': 0x1234ff85, 'previous_y': 0x23458200, 'previous_z': 0x956e1234,
}
SPRITE = {
    'x': 0x5b1c0067, 'y': 0xadc67b00, 'z': 5000, 'cstat': 0x0180,
    'tile': 17, 'yrepeat': 127, 'sector': -3,
    'xvel': 0x9876, 'yvel': 0x4567, 'zvel': 25,
}
TILES = {17: 27, 18: -7}


def u32(n):
    return n % (1 << 32)


def signed(n, bits):
    return (n + (1 << (bits - 1))) % (1 << bits) - (1 << (bits - 1))


def sine(angle):
    # Intentionally nontrigonometric and signed. Each table index is observable.
    return signed(0x8345 + (angle % 2048) * 0x193, 16)


def setup(case):
    globals_ = dict(GLOBALS, **case.get('globals', {}))
    sprites = {slot: dict(SPRITE, z=SPRITE['z'] + (slot - 3) * 303) for slot in SLOTS}
    for slot, fields in case.get('sprites', {}).items():
        sprites[slot].update(fields)
    return globals_, sprites


def effects(case, event):
    return case.get('effects', {}).get(event, {})


def patch(case, event, get_state, set_state, set_sprite):
    change = effects(case, event)
    for key, value in change.get('globals', {}).items():
        set_state(key, value)
    for slot, values in change.get('sprites', {}).items():
        for key, value in values.items():
            set_sprite(slot, key, value)
    return change


def oracle(case):
    g, s = setup(case)
    trace = []
    bounds = case.get('bounds', (-30000, 30000))

    def effect(name):
        return patch(case, name, g.__getitem__, g.__setitem__,
                     lambda slot, key, val: s[slot].__setitem__(key, val))

    def motion(label, slot, dx, dy):
        trace.append(['set_sprite_motion', slot, u32(dx), u32(dy), 0, 1024, 1024, 0,
                      g['held_sprite']])
        effect(label)

    if g['held_sprite_type'] and not g['cursor_mode']:
        if g['mouse_buttons'] % 2:
            if g['holding_sprite'] < 1:
                g.update(mouse_side=0, mouse_forward=512, mouse_vertical=0, vertical_bias=0,
                         holding_sprite=g['holding_sprite'] + 1)
                trace.append(['find_sprite_type', g['held_sprite_type'], g['holding_sprite'],
                              g['mouse_side'], g['mouse_forward'], g['mouse_vertical'],
                              g['vertical_bias']])
                effect('find')
                trace.append(['spawn_sprite_at_position', -7, g['player_sector'],
                              g['player_x'], g['player_y'], g['player_z']])
                effect('spawn')
                slot = case.get('spawn_slot', 5)
                g['held_sprite'] = slot
                motion('first_motion', slot, 256 * sine(g['player_angle']+512),
                       256 * sine(g['player_angle']))
            before = s[g['held_sprite']]
            for axis in 'xyz':
                g['previous_'+axis] = before[axis]
            if g['mouse_buttons'] & 2:
                g['vertical_bias'] = u32(32 * g['mouse_vertical'])
            a, f, side = g['player_angle'], g['mouse_forward'], g['mouse_side']
            offset_x = signed(2 * (sine(a+512) * f - sine(a+1024) * side), 32) // 16384
            offset_y = signed(2 * (sine(a) * f - sine(a+512) * side), 32) // 16384
            motion('drag_motion', g['held_sprite'],
                   (g['player_x'] + offset_x - before['x']) * 8192,
                   (g['player_y'] + offset_y - before['y']) * 8192)
            queried = s[g['held_sprite']]
            height = 2 * TILES[queried['tile']] * queried['yrepeat'] if queried['cstat'] & 128 else 0
            trace.append(['get_z_range', queried['x'], queried['y'], queried['z'],
                          queried['sector'], 128, 0])
            effect('query')
            moved = s[g['held_sprite']]
            z, player, bias = moved['z'], g['player_z'], g['vertical_bias']
            projected = z + signed(player + bias - z, 32) // 16
            ceiling, floor = bounds
            if signed(projected + height, 32) > floor:
                moved['z'], bias = u32(floor - height), u32(z - player)
            if signed(projected - height, 32) < ceiling:
                bias = u32(moved['z'] - player)
                moved['z'] = u32(ceiling + height)
            moved['z'] = u32(moved['z'] + signed(player + bias - moved['z'], 32) // 4)
            g['vertical_bias'] = bias
        else:
            slot = g['held_sprite']
            released = s[slot]
            g.update(held_sprite_type=0, holding_sprite=0)
            for axis in 'xy':
                released[axis+'vel'] = (16 * (released[axis] - g['previous_'+axis])) % 65536
            released['zvel'] = -220
            trace.append(['add_listed_sprite', slot, g['held_sprite_type'], g['holding_sprite'],
                          released['xvel'], released['yvel'], released['zvel']])
            effect('add')
    elif g['holding_sprite'] and g['held_sprite_type']:
        slot = g['held_sprite']
        g['holding_sprite'] = 0
        if slot >= 0:
            trace.append(['deletesprite', slot, g['holding_sprite'], g['held_sprite']])
            effect('delete')
            g['held_sprite'] = -1

    if g['mouse_motion_disabled'] and not (g['holding_sprite'] or g['release_timer']):
        g['release_timer'] = 1
    timer = g['release_timer']
    if timer > 0:
        timer = signed(timer + bool(g['advance_clock']), 16)
        g['release_timer'] = timer
        if timer >= 8:
            g.update(release_timer=0, mouse_motion_disabled=0)
    else:
        g['mouse_motion_disabled'] = g['holding_sprite']
    return g, s, trace


def replay(mem, code, sites, case, joins=None):
    g, s = setup(case)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0, len(mem))
    u.mem_write(0, mem)

    def write(addr, fmt, val):
        u.mem_write(addr, pack('<'+fmt, val))

    def read(addr, fmt):
        return unpack('<'+fmt, bytes(u.mem_read(addr, calcsize(fmt))))[0]

    def state(key):
        return read(DATA_BIAS + DATA['_'+key], TYPES[key])

    def set_state(key, val):
        write(DATA_BIAS + DATA['_'+key], TYPES[key], val)

    def write_sprite(slot, key, val):
        fmt, off = FIELDS[key]
        write(BASE + slot * 44 + off, fmt, val)

    def read_sprite(slot, key):
        fmt, off = FIELDS[key]
        return read(BASE + slot * 44 + off, fmt)

    patched = bytearray(code)
    for at, target in sites.items():
        patched[int(at):int(at)+4] = pack('<I', target)
    u.mem_write(ENTRY, bytes(patched))
    for key, val in g.items():
        set_state(key, val)
    for slot, sprite in s.items():
        for key, val in sprite.items():
            write_sprite(slot, key, val)
    for idx, height in TILES.items():
        write(DATA_BIAS + DATA['_tile_height'] + 2 * idx, 'h', height)
    u.mem_write(DATA_BIAS + DATA['_sine_table'], pack('<2048h', *(sine(i) for i in range(2048))))
    for reg, val in zip(REGS, SENTINELS):
        u.reg_write(reg, val)
    u.reg_write(UC_X86_REG_ESP, STACK)
    write(STACK, 'I', STOP)
    allowed_static = {'mouse_side', 'mouse_forward', 'mouse_vertical', 'held_sprite',
                      'held_sprite_type', 'holding_sprite', 'mouse_motion_disabled', 'release_timer',
                      'vertical_bias', 'previous_x', 'previous_y', 'previous_z'}
    allow = {DATA_BIAS + DATA['_'+k]:calcsize(TYPES[k]) for k in allowed_static}
    allow.update({BASE + slot*44+off:calcsize(fmt) for slot in SLOTS
                  for key,(fmt,off) in FIELDS.items() if key in ('z','xvel','yvel','zvel')})
    writes, trace, motion_calls = [], [], 0

    def guard(_uc, _access, addr, size, _value, _data):
        if STACK - 80 <= addr and addr + size <= STACK:
            return
        assert allow.get(addr) == size, (case['name'], hex(addr), size)
        writes.append((addr, size, _value & ((1 << (size * 8)) - 1)))

    def hook(_uc, addr, _size, _data):
        nonlocal motion_calls
        if joins is not None and addr - ENTRY in joins:
            offset = addr - ENTRY
            assert joins[offset] is None
            sp = u.reg_read(UC_X86_REG_ESP)
            assert FRAME - 12 <= sp <= FRAME
            joins[offset] = (tuple(u.reg_read(r) for r in REGS), sp,
                             bytes(u.mem_read(sp, FRAME + 8 - sp)))
        if addr not in TARGETS:
            return
        name = TARGETS[addr]
        a, b, c, d = (u.reg_read(reg) for reg in REGS[:4])
        esp = u.reg_read(UC_X86_REG_ESP)
        cleanup = 0
        clobbers = [UC_X86_REG_EAX]
        if name == 'find_sprite_type':
            trace.append([name, signed(a, 32), state('holding_sprite'), state('mouse_side'),
                          state('mouse_forward'), state('mouse_vertical'), state('vertical_bias')])
            patch(case, 'find', state, set_state, write_sprite)
        elif name == 'spawn_sprite_at_position':
            assert d == FRAME and esp == FRAME - 4
            trace.append([name, signed(a, 32), signed(b, 32),
                          *(read(d + i * 4, 'I') for i in range(3))])
            patch(case, 'spawn', state, set_state, write_sprite)
            clobbers += [UC_X86_REG_EBX, UC_X86_REG_EDX]
        elif name == 'set_sprite_motion':
            assert esp == FRAME - 16
            cleanup = 12
            trace.append([name, signed(a, 32), d, b, c,
                          *(read(esp + i * 4, 'I') for i in range(1,4)), state('held_sprite')])
            motion_calls += 1
            event = 'first_motion' if case.get('spawn') and motion_calls == 1 else 'drag_motion'
            patch(case, event, state, set_state, write_sprite)
            clobbers += [UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX]
        elif name == 'get_z_range':
            assert esp == FRAME - 28
            cleanup = 24
            cz, ch, fz, fh, distance, flags = [read(esp+i*4,'I') for i in range(1,7)]
            assert (cz, ch, fz, fh) == (FRAME+20, FRAME+24, FRAME+16, FRAME+12)
            trace.append([name, a, d, b, signed(c, 32), distance, flags])
            ceiling, floor = case.get('bounds', (-30000, 30000))
            for ptr, value in ((cz, ceiling), (ch, 0x4321ac34), (fz, floor), (fh, -129113)):
                write(ptr, 'i', value)
            patch(case, 'query', state, set_state, write_sprite)
            clobbers += [UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX]
        elif name == 'add_listed_sprite':
            trace.append([name, a, state('held_sprite_type'), state('holding_sprite'),
                          *(read_sprite(a,k) for k in ('xvel','yvel','zvel'))])
            patch(case, 'add', state, set_state, write_sprite)
        elif name == 'deletesprite':
            trace.append([name, a, state('holding_sprite'), state('held_sprite')])
            patch(case, 'delete', state, set_state, write_sprite)
        for i, reg in enumerate(clobbers):
            u.reg_write(reg, 0xba5d1000 + i * 0x16017)
        if name == 'find_sprite_type':
            u.reg_write(UC_X86_REG_EAX, 0xa5bafff9)
        if name == 'spawn_sprite_at_position':
            u.reg_write(UC_X86_REG_EAX, 0xc33f0000 + case.get('spawn_slot', 5))
        ret=read(esp,'I')
        assert bytes(u.mem_read(ret-5,5))==b'\xe8'+pack('<i',addr-ret)

    for address,name in TARGETS.items():
        cleanup=12 if name=='set_sprite_motion' else 24 if name=='get_z_range' else 0
        u.mem_write(address,b'\xc3' if not cleanup else b'\xc2'+pack('<H',cleanup))
    lower=bytes((i*47+19)&255 for i in range(128));upper=bytes((i*59+13)&255 for i in range(128))
    u.mem_write(STACK-0x200,lower);u.mem_write(STACK+4,upper)
    u.hook_add(UC_HOOK_CODE, hook)
    u.hook_add(UC_HOOK_MEM_WRITE, guard)
    u.emu_start(ENTRY, STOP, count=500)
    assert u.reg_read(UC_X86_REG_EIP) == STOP and u.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(u.reg_read(reg) for reg in REGS[1:]) == SENTINELS[1:]
    assert bytes(u.mem_read(STACK-0x200,128))==lower
    assert bytes(u.mem_read(STACK+4,128))==upper
    return (({key:state(key) for key in TYPES},
             {slot:{key:read_sprite(slot,key) for key in FIELDS} for slot in SLOTS}, trace), writes)


CASES = (
    {'name':'spawn and drag after callback writes', 'spawn':True, 'spawn_slot':5,
     'globals':{'holding_sprite':0, 'mouse_buttons':0xffff},
     'effects':{'find':{'globals':{'player_x':0x8ffe0812,'player_sector':-19}},
                'spawn':{'globals':{'player_angle':32767}},
                'first_motion':{'globals':{'held_sprite':11,'mouse_vertical':-1301},
                                'sprites':{11:{'x':0x7fffffff,'y':0xfffffffd}}},
                'drag_motion':{'sprites':{11:{'sector':-12,'z':1400}}}}},
    {'name':'drag without height','sprites':{3:{'cstat':0x8000}},
     'effects':{'drag_motion':{'sprites':{3:{'x':783, 'y':0xffff01fe, 'z':3200}}}}},
    {'name':'floor and ceiling both clamp','globals':{'mouse_buttons':3},
     'bounds':(4900,5100)},
    {'name':'floor only and repeat unsigned','bounds':(-20000,5100),
     'sprites':{3:{'yrepeat':255}}},
    {'name':'ceiling only and signed negative tile height','bounds':(9000,30000),
     'sprites':{3:{'tile':18}}},
    {'name':'Z-query changes slot; height remains from queried sprite',
     'bounds':(-20000,1700),
     'effects':{'query':{'globals':{'held_sprite':11,'player_z':1900},
                         'sprites':{11:{'z':2000}}}}},
    {'name':'signed wrapped motion and Z', 'globals':{'player_angle':-32768,'mouse_side':-32768,
      'mouse_forward':32767,'player_x':0x7fffffff,'player_y':0x80000001,
      'player_z':0x7ffffffe,'vertical_bias':0x80000003},
     'bounds':(-2147483648,2147483647),
     'sprites':{3:{'x':0x80000000,'y':0x7fffffff,'z':0x80000007}}},
    {'name':'release low words and start lockout',
     'globals':{'mouse_buttons':0x8002,'mouse_motion_disabled':1,'advance_clock':1}},
    {'name':'release callback updates the latch',
     'globals':{'mouse_buttons':0},
     'effects':{'add':{'globals':{'mouse_motion_disabled':1,'holding_sprite':7}}}},
    {'name':'cancel deletes nonnegative slot','globals':{'cursor_mode':4,'mouse_motion_disabled':1},
     'effects':{'delete':{'globals':{'held_sprite':11}}}},
    {'name':'cancel keeps negative slot','globals':{'cursor_mode':4,'held_sprite':-2}},
    {'name':'type zero keeps existing hold','globals':{'held_sprite_type':0,'holding_sprite':-1}},
    {'name':'already idle','globals':{'held_sprite_type':0,'holding_sprite':0}},
    {'name':'timer reaches eight','globals':{'held_sprite_type':0,'holding_sprite':0,
     'release_timer':7,'advance_clock':-1,'mouse_motion_disabled':1}},
    {'name':'timer beyond eight without ticking','globals':{'held_sprite_type':0,'holding_sprite':0,
     'release_timer':9,'advance_clock':0,'mouse_motion_disabled':2}},
    {'name':'positive timer paused','globals':{'held_sprite_type':0,'holding_sprite':0,
     'release_timer':6,'advance_clock':0,'mouse_motion_disabled':2}},
    {'name':'positive timer wraps signed word','globals':{'held_sprite_type':0,'holding_sprite':0,
     'release_timer':32767,'advance_clock':2,'mouse_motion_disabled':1}},
    {'name':'negative timer mirrors holding flag','globals':{'held_sprite_type':0,'holding_sprite':-1,
     'release_timer':-32768,'advance_clock':2,'mouse_motion_disabled':1}},
)


def bind_contexts(build, pointers, orig):
    blobs, contexts = {}, {}
    for unit, (public, size, _, _) in CONTEXTS.items():
        blob = blobs[unit] = (build / (unit + '.obj')).read_bytes()
        body, refs = bind_leaf_details(blob, public, DATA, address=ENTRY, functions=FUNCTIONS)
        records = verify_c_leaf.parsed_leaf_object(blob)[4]
        assert len(body) == size and len(refs) == 97 and len(records) == 104
        calls = [f.offset for f in records if f.relative]
        assert len(calls) == 7 and all(body[at - 1] == 0xe8 for at in calls)
        contexts[unit] = body, refs
        # Re-encoding alone must succeed. Corruptions in unlinked regions
        # must be rejected too, even for an otherwise exact selected slice.
        same, found = rewrite_fixup(blob, lambda f: f.relative, lambda f: f)
        assert found and bind_leaf_details(same, public, DATA, address=ENTRY,
                                         functions=FUNCTIONS) == (body, refs)
        for changed, found in (
                (mutate_public_byte(blob, public, size - 1), True),
                rewrite_fixup(blob, lambda f: f.relative, lambda f: replace(f, relative=False)),
                rewrite_fixup(blob, lambda f: not f.relative, lambda f: replace(f, displacement=1))):
            assert found
            try:
                bind_leaf_details(changed, public, DATA, address=ENTRY, functions=FUNCTIONS)
            except ValueError as exc:
                assert 'context digest' in str(exc) or 'context fixup records' in str(exc), exc
            else:
                raise AssertionError((unit, 'accepted altered context'))

    placed, fields = bytearray(), {}
    for name, unit, first, last, dest in SPANS:
        address = ENTRY + dest
        segment, refs = bind_leaf_details(blobs[unit], name, DATA, address=address, functions=FUNCTIONS)
        body, all_refs = contexts[unit]
        assert dest == len(placed) and segment == body[first:last]
        assert refs == {at - first: v for at, v in all_refs.items() if first <= at < last}
        verify_leaf_relocations(segment, refs, pointers, address, code_bindings={})
        placed.extend(segment)
        fields.update({at + dest: v for at, v in refs.items()})
    assert placed == orig and len(fields) == 97
    verify_leaf_relocations(placed, fields, pointers, ENTRY, code_bindings={})
    contexts['placed'] = bytes(placed), fields
    return contexts


def expected_writes(unit, case, writes):
    # Only the two straight-line projection ranges are taken from the
    # alternate contexts. In the unused outer code of helddx, Watcom
    # schedules independent writes differently on these paths. Pin those
    # specific permutations. Placed code must preserve the original order.
    result = list(writes)
    if unit == 'helddx':
        if case['name'] == 'spawn and drag after callback writes':
            result.insert(1, result.pop(3))
        elif case['name'] in ('release low words and start lockout', 'release callback updates the latch'):
            result[2], result[4] = result[4], result[2]
    return result


def main(exe, build):
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    reference = exe.read_bytes()
    assert sha256(reference).hexdigest() == TARGET_SHA256
    memory = image(reference)
    orig = reference[ENTRY + 0x25600:ENTRY + 0x25600 + SIZE]
    pointers = read_le_fixups(reference)['pointers']
    sites = dict(pointers.between(ENTRY, ENTRY + SIZE))
    assert len(sites) == 97
    original_le = {j: int.from_bytes(orig[j:j + 4], 'little') + DATA_BIAS
                   for j in (site - ENTRY for site in sites)}
    contexts = bind_contexts(build, pointers, orig)
    # Projection stack traffic, coordinates and the saved top-level
    # arguments must agree at every selected entry and exit.
    joins = {'heldspr': {0x1d8: 0x1d8, 0x222: 0x222},
             'heldproj': {0x1d8: 0x1d8, 0x204: 0x204},
             'helddx': {0x203: 0x204, 0x221: 0x222},
             'placed': {k: k for k in (0x1d8, 0x204, 0x222)}}
    active = 0
    for case in CASES:
        baseline = dict.fromkeys(joins['placed'])
        expected, writes = replay(memory, orig, original_le, case, baseline)
        assert expected == oracle(case), case['name']
        assert all(baseline.values()) or not any(baseline.values())
        active += int(all(baseline.values()))
        for unit, (code, refs) in contexts.items():
            state = dict.fromkeys(joins[unit])
            observed, actual = replay(memory, code, {i: v + DATA_BIAS for i, v in refs.items()}, case, state)
            assert observed == expected, (unit, case['name'])
            assert actual == expected_writes(unit, case, writes), (unit, case['name'], 'write order')
            assert state == {k: baseline[v] for k, v in joins[unit].items()}, (unit, case['name'], 'join')
    assert 0 < active < len(CASES)
    release = next(case for case in CASES if case['name'].startswith('release low'))
    changed = bytearray(orig)
    at = orig.index(bytes.fromhex('c1e204'), 0x36e)
    changed[at + 2] = 3
    observed, _ = replay(memory, changed, original_le, release)
    assert observed != oracle(release)
    print(f'PASS: {SIZE} C bytes, 97 DATA LE sites, seven calls, {len(CASES)} oracle cases, '
          f'{active} projections, three complete compiler contexts and placed code, '
          'GPR and live stack joins, ordered writes, modeled callbacks, RET/RET12/RET24 and negative controls')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
