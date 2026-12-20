"""Verify sprite movement with angle, collision, sector, visibility and RNG stubs."""
import argparse
from dataclasses import replace
from pathlib import Path
from struct import pack, unpack, pack_into, calcsize
from differential import Machine, Contract, Region, first_difference
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EFLAGS, UC_X86_REG_EIP)
from le_fixups import read_le_fixups, pointer_range

ENTRY, SIZE, DS = 0x197f8, 1157, 0x80000
STACK, STOP, DATA_SIZE = 0x3f0000, 0x3fff00, 0x360000
A = dict(random=0x602d0, angle=0x4c94c, clip=0x5291f, change=0x50bc3,
         absolute=0x602c3, visibility=0x50d33, update=0x542c4)
CONTRACT = Contract(ENTRY, STOP, STACK, 4, instruction_limit=20000)
SPRITE, ACTOR, X, Y, Z, SECTOR = 7, 4, 1000, -800, 20000, 3
SINE = [(i * 73) % 32768 - 16384 for i in range(2048)]
s32 = lambda value: (value & 0xffffffff) - (0x100000000 if value & 0x80000000 else 0)
s16 = lambda value: (value & 0xffff) - (0x10000 if value & 0x8000 else 0)
u32 = lambda value: value & 0xffffffff

def cases():
    result = []
    def add(name, **changes):
        case = dict(name=name, ticks=1, heading=0, angle=137, scale=1,
                    target=(500000,-900000), blocked=0, offset=0, steps=0,
                    clips=[(40,0,3)], sectors=[], visible=[], random=[],
                    expected_blocked=0, expected_offset=0, expected_steps=0,
                    clip_angles=[0], commit=True, tag=0)
        case.update(changes)
        result.append(case)
    add('direct_move')
    add('clamped_close_target', target=(1001,-801), heading=512, clips=[(1,-1,3)],
        expected_blocked=1, clip_angles=[512])
    add('blocked_counter_wrap', blocked=255, clips=[(0,0,3)])
    add('blocked_counter_reset', blocked=7)
    for name, sectors, visible, random, offset in (
        ('equal_negative',[2,3],[1,1],[1,0x1234],0x534),
        ('equal_positive',[2,3],[0,0],[0,0x1ff],0x2ff),
        ('first_visible',[2,3],[0x76540001,0],[0x02a5],0x5a5),
        ('second_visible',[2,3],[0,0x56780001],[0x01a5],0x2a5),
        ('both_invalid',[-1,-1],[],[0,0x00fe],0x1fe),
    ):
        add(name, blocked=1, steps=7, clips=[(0,0,3),(20,-10,3)], sectors=sectors,
            visible=visible, random=random, expected_blocked=2,
            expected_offset=offset, expected_steps=1, clip_angles=[0,offset])
    add('existing_avoidance', offset=384, steps=2, blocked=7,
        clips=[(30,-20,3)], expected_offset=384, expected_steps=3,
        expected_blocked=7, clip_angles=[521])
    add('expired_avoidance', offset=384, steps=11, blocked=7,
        clips=[(30,-20,3)], expected_offset=0, expected_steps=12,
        expected_blocked=7, clip_angles=[137])
    for tag in (4,256):
        add(f'avoidance_tag_{tag}', offset=384, clips=[(30,-20,4)],
            expected_offset=384, expected_steps=1, clip_angles=[521], tag=tag, commit=False)
    add('direct_tag_not_filtered', clips=[(30,-20,4)], tag=4)
    add('direct_invalid_sector', clips=[(40,0,-1)], commit=False)
    add('avoidance_invalid_sector', offset=384, clips=[(30,-20,-1)], expected_offset=384,
        expected_steps=1, clip_angles=[521], commit=False)
    add('wide_velocity', scale=255, ticks=4, heading=2047, clips=[(100,-100,3)], clip_angles=[2047])
    add('zero_scale', scale=0, clips=[(0,0,3)], expected_blocked=1)
    add('just_first_sector', blocked=1, clips=[(0,0,3),(2,4,4)], sectors=[2,-1],
        visible=[0x12340001], random=[0xffff], expected_blocked=2,
        expected_offset=0x6ff, expected_steps=1, clip_angles=[0,0x6ff])
    add('just_second_sector', blocked=1, clips=[(0,0,3),(5,-7,3)], sectors=[-1,5],
        visible=[1], random=[0x0000], expected_blocked=2,
        expected_offset=0x100, expected_steps=1, clip_angles=[0,0x100])
    add('equal_low_words', blocked=1, clips=[(0,0,3),(0,0,3)], sectors=[2,5],
        visible=[0x2ffff,0x3ffff], random=[0x8000,0xff], expected_blocked=2,
        expected_offset=0x1ff, expected_steps=1, clip_angles=[0,0x1ff])
    add('first_visible_non_boolean', blocked=1, clips=[(0,0,3),(0,0,3)], sectors=[2,5],
        visible=[-1,0], random=[0x101], expected_blocked=2,
        expected_offset=0x201, expected_steps=1, clip_angles=[0,0x201])
    # Compare the incremented signed word, even when it wraps or the quotient is zero.
    for ticks, initial, expired in ((0, 22, False), (0, 23, True), (2, 6, False),
                                    (2, 7, True), (4, 32767, False), (11, 1, True),
                                    (23, 0, True), (24, -2, False), (24, -1, True)):
        offset = 0 if expired else -300
        add(f'counter_{ticks}_{initial}', ticks=ticks, offset=-300, steps=initial,
            expected_offset=offset, expected_steps=s16(initial + 1), clip_angles=[137+offset])
    for name, dx, dy, blocked in (('edge_x', 8, 0, 0), ('edge_y', 0, -8, 0),
                                  ('inside', 7, -7, 1)):
        add(name, clips=[(dx,dy,3)], expected_blocked=blocked)
    for i, target in enumerate(((X,Y), (X+1,Y+1024), (X+1024,Y-1), (X-1,Y+1))):
        add(f'limit_{i}', heading=1730, target=target, scale=64, clip_angles=[1730])
    return result

def vector(angle, case, direct):
    x = s32(SINE[(angle+512)&2047] * case['ticks'] * 4 * case['scale'])
    y = s32(SINE[angle&2047] * case['ticks'] * 4 * case['scale'])
    if direct:
        dx, dy = case['target'][0]-X, case['target'][1]-Y
        if abs(x >> 14) > abs(dx):
            x = s32(dx << 14)
        if abs(y >> 14) > abs(dy):
            y = s32(dy << 14)
    return x,y

def exercise(body, case, entry=ENTRY):
    m = Machine(replace(CONTRACT, entry=entry), body, [Region('DS',DS,DATA_SIZE)])
    sprite = DS + 0x2040a0 + SPRITE * 44
    initial = bytearray([0x22]*44)
    pack_into('<iii',initial,0,X,Y,Z)
    pack_into('<h',initial,14,3)
    initial[18],initial[21] = 16,50
    pack_into('<h',initial,24,SECTOR)
    pack_into('<h',initial,28,case['angle'])
    m.write(sprite,bytes(initial))
    m.write(sprite-16,bytes([0xa5])*16)
    m.write(sprite+44,bytes([0xa5])*16)
    def put(offset, fmt, value):
        m.write(DS+offset,pack('<'+fmt,value))
    put(0x709dc+SPRITE*2,'h',ACTOR)
    put(0x822c0+ACTOR*2,'h',case['offset'])
    put(0x8289f+ACTOR*2,'h',case['steps'])
    put(0x826aa+ACTOR,'B',case['blocked'])
    put(0x7a994,'i',case['ticks'])
    put(0x79214+ACTOR*4,'i',-120)
    put(0x1f4020+3*2,'h',48)
    m.write(DS+0x2300a0,pack('<2048h',*SINE))
    for sector in range(-1,8):
        put(0x27c3a8+sector*40,'i',100000+sector*1000)
        put(0x27c3c2+sector*40,'h',case['tag'] if sector==case['clips'][-1][2] else 0)
    clips, sectors, visible, random = iter(case['clips']),iter(case['sectors']),iter(case['visible']),iter(case['random'])
    trace = []
    def angle(machine):
        args = tuple(s32(machine.register(r)) for r in ('eax','edx'))
        assert args == (case['target'][0]-X,case['target'][1]-Y)
        trace.append(('angle',))
        return {'eax':u32(case['heading'])}
    def absolute(machine):
        return {'eax':u32(abs(s32(machine.register('eax'))))}
    def clip(machine):
        pointers = tuple(machine.register(r) for r in ('eax','edx','ebx','ecx'))
        inputs = tuple(unpack('<i',machine.read(p,4))[0] for p in pointers[:3])
        sector = unpack('<h',machine.read(pointers[3],2))[0]
        stack = unpack('<6I',machine.read(machine.register('esp')+4,24))
        i = sum(event[0]=='clip' for event in trace)
        velocity = vector(case['clip_angles'][i],case,case['offset']==0 and i==0)
        assert inputs==(X,Y,Z) and sector==SECTOR
        assert stack==tuple(u32(v) for v in (*velocity,64,7296,1000,0)), (case['name'],stack,velocity)
        dx,dy,new_sector = next(clips)
        for p,value in zip(pointers[:3],(X+dx,Y+dy,Z+13)):
            machine.write(p,pack('<i',value))
        machine.write(pointers[3],pack('<h',new_sector))
        trace.append(('clip',))
        return dict(eax=0,ebx=0x12345678,ecx=0x23456789,edx=0x34567890)
    def update(machine):
        i = sum(event[0]=='update' for event in trace)
        a = case['heading'] & 2047
        ix,iy = ((a,(a+1536)&2047) if i==0 else ((a+1024)&2047,(a+512)&2047))
        divide = lambda value: (abs(value)//32) * (-1 if value<0 else 1)
        expected = (X+divide(SINE[ix]),Y+divide(SINE[iy]))
        actual = tuple(s32(machine.register(r)) for r in ('eax','edx'))
        assert actual==expected,(case['name'],actual,expected)
        machine.write(machine.register('ebx'),pack('<h',next(sectors)))
        trace.append(('update',actual))
        return dict(eax=0x12345678,ebx=0x23456789,edx=0x34567890)
    def visibility(machine):
        args = tuple(machine.register(r) for r in ('eax','edx','ebx','ecx'))
        args += unpack('<4I',machine.read(machine.register('esp')+4,16))
        probe = [e for e in trace if e[0]=='update'][-1][1]
        index = len([e for e in trace if e[0]=='update'])-1
        assert args==tuple(u32(v) for v in (X,Y,Z,SECTOR,*probe,Z,case['sectors'][index]))
        trace.append(('visibility',))
        return dict(eax=u32(next(visible)),ebx=0x12345678,ecx=0x23456789,edx=0x34567890)
    def rng(machine):
        value = next(random)
        trace.append(('random',))
        return {'eax':value}
    def change(machine):
        args = machine.register('eax'),machine.register('edx')
        assert args==(SPRITE,case['clips'][-1][2])
        machine.write(sprite+24,pack('<h',args[1]))
        trace.append(('change',))
        return dict(eax=0,ebx=0x12345678,ecx=0x23456789,edx=0x34567890)
    for address, callback in ((A['angle'],angle),(A['absolute'],absolute),(A['update'],update),(A['random'],rng),(A['change'],change)):
        m.stub(address,callback)
    for address,callback,cleanup in ((A['clip'],clip,24),(A['visibility'],visibility,16)):
        m.add_code(address,b'\xc2'+pack('<H',cleanup))
        m.stubs[address]=callback
    observation = m.run(dict(eax=0x43210000|SPRITE,edx=case['target'][0],ebx=case['target'][1],
        ecx=0xaabbcc00|case['scale'],esi=0x11223344,edi=0x55667788,ebp=0x99aabbcc,eflags=0x202))
    expected = initial[:]
    if case['offset']==0:
        pack_into('<h',expected,28,case['heading']&2047)
    if case['commit']:
        dx,dy,sector = case['clips'][-1]
        pack_into('<iii',expected,0,X+dx,Y+dy,100000+sector*1000-120-48*50*2)
        pack_into('<h',expected,24,sector)
    data = observation.memory['DS']
    read = lambda offset,fmt: unpack('<'+fmt,data[offset:offset+calcsize(fmt)])[0]
    assert data[sprite-DS:sprite-DS+44]==bytes(expected),case['name']
    assert data[sprite-DS-16:sprite-DS]==bytes([0xa5])*16
    assert data[sprite-DS+44:sprite-DS+60]==bytes([0xa5])*16
    assert read(0x826aa+ACTOR,'B')==case['expected_blocked'],case['name']
    assert read(0x822c0+ACTOR*2,'h')==case['expected_offset'],case['name']
    assert read(0x8289f+ACTOR*2,'h')==case['expected_steps'],case['name']
    assert sum(e[0]=='clip' for e in trace)==len(case['clips'])
    assert sum(e[0]=='update' for e in trace)==len(case['sectors'])
    assert sum(e[0]=='visibility' for e in trace)==len(case['visible'])
    assert sum(e[0]=='random' for e in trace)==len(case['random'])
    assert sum(e[0]=='angle' for e in trace)==int(case['offset']==0)
    assert sum(e[0]=='change' for e in trace)==int(case['commit'] and case['clips'][-1][2]!=SECTOR)
    return observation

def linked_body(executable):
    body = bytearray(executable[ENTRY+0x25600:ENTRY+0x25600+SIZE])
    assert len(body)==SIZE
    for site,target in pointer_range(read_le_fixups(executable)['pointers'],ENTRY,SIZE).items():
        body[site:site+4]=pack('<I',target)
    return bytes(body)

def check_divisions(body):
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x20000)
    cpu.mem_write(ENTRY,body)
    samples = sorted({-0x80000000,-0x7fffffff,0x7ffffffe,0x7fffffff} |
                     {q*32+delta for q in range(-32,33) for delta in (-1,0,1)})
    for address in (0x19994,0x199b7,0x19a26,0x19a49):
        for value in samples:
            cpu.reg_write(UC_X86_REG_EAX,0x55aa55aa)
            cpu.reg_write(UC_X86_REG_EDX,u32(value))
            cpu.reg_write(UC_X86_REG_EFLAGS,0x203)
            cpu.emu_start(address,address+13,count=8)
            quotient=(abs(value)//32)*(-1 if value<0 else 1)
            assert cpu.reg_read(UC_X86_REG_EIP)==address+13
            assert cpu.reg_read(UC_X86_REG_EAX)==u32(quotient),(hex(address),value)
            assert cpu.reg_read(UC_X86_REG_EDX)==(0xffffffe0 if value<0 else 0)
    return len(samples)*4

def check_velocities(body):
    """Exercise both linked velocity phases against independent modular arithmetic."""
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x20000)
    cpu.mem_map(DS,0x240000)
    cpu.mem_map(STACK,0x1000)
    cpu.mem_write(ENTRY,body)
    sine = [((i*30473+10733)%65536)-32768 for i in range(2048)]
    cpu.mem_write(DS+0x2300a0,pack('<2048h',*sine))
    stack = STACK+0x800
    preserved = {UC_X86_REG_ESI:0x92345678,UC_X86_REG_EDI:0xa5a59903,
                 UC_X86_REG_ESP:stack}
    count = 0
    for start,end,angles,direct in (
        (0x19849,0x19887,(0,511,512,1024,1535,1536,2047),True),
        (0x19b69,0x19bb3,(-32768,-1,0,511,512,1024,1535,1536,2047,32767),False),
    ):
        for angle in angles:
            for ticks in (0,1,4,0x7fffffff,0x80000000,0xffffffff):
                for scale in (0,1,2,127,128,255):
                    for register,value in preserved.items():
                        cpu.reg_write(register,value)
                    cpu.reg_write(UC_X86_REG_EAX,u32(angle))
                    cpu.reg_write(UC_X86_REG_EBX,0xa0b0c0d0)
                    cpu.reg_write(UC_X86_REG_ECX,0xdeadbeef)
                    cpu.reg_write(UC_X86_REG_EDX,0x87654321)
                    cpu.reg_write(UC_X86_REG_EBP,0x86422515)
                    cpu.reg_write(UC_X86_REG_EFLAGS,0x203)
                    cpu.mem_write(DS+0x7a994,pack('<I',ticks))
                    guards = bytes((scale,0x99,0x98,0x97))
                    cpu.mem_write(stack+0x24,guards)
                    cpu.emu_start(start,end,count=30)
                    assert cpu.reg_read(UC_X86_REG_EIP)==end
                    signed_ticks = s32(ticks)
                    x = u32(sine[(angle+512)&2047]*signed_ticks*4*scale)
                    y = u32(sine[angle&2047]*signed_ticks*4*scale)
                    assert cpu.reg_read(UC_X86_REG_EBX)==x,(hex(start),angle,ticks,scale,'x')
                    assert cpu.reg_read(UC_X86_REG_EDX)==y,(hex(start),angle,ticks,scale,'y')
                    assert cpu.reg_read(UC_X86_REG_EAX)==u32(angle)
                    assert cpu.reg_read(UC_X86_REG_ECX)==scale
                    assert cpu.reg_read(UC_X86_REG_EBP)==(0x86422515 if direct else ticks)
                    assert all(cpu.reg_read(r)==v for r,v in preserved.items())
                    assert cpu.mem_read(stack+0x24,4)==guards
                    count += 1
    return count

def check_offset_math(body):
    """Check byte updates, counter stores and timer division without helper stubs."""
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x20000)
    cpu.mem_map(DS,0x90000)
    cpu.mem_write(ENTRY,body)
    preserved = {UC_X86_REG_EBX:0x10203040,UC_X86_REG_ECX:0xdeadbeef,
                 UC_X86_REG_EDX:0x87654321,UC_X86_REG_ESI:0x92345678,
                 UC_X86_REG_EDI:0xa5a59903,UC_X86_REG_EBP:0x86422515,
                 UC_X86_REG_ESP:STACK}
    count = 0
    for address,size,bias in ((0x19ab4,6,5),(0x19ac1,5,1),
                              (0x19ad5,5,1),(0x19ada,3,None)):
        for upper in (0,0x12340000,0xffff0000):
            for high in range(256):
                for low in (0,1,127,255):
                    value=upper|(high<<8)|low
                    for r,v in preserved.items():
                        cpu.reg_write(r,v)
                    cpu.reg_write(UC_X86_REG_EAX,value)
                    cpu.emu_start(address,address+size,count=4)
                    expected_high=(high&7) if bias is None else (high&1)+bias
                    assert cpu.reg_read(UC_X86_REG_EAX)==upper|(expected_high<<8)|low
                    assert cpu.reg_read(UC_X86_REG_EIP)==address+size
                    assert all(cpu.reg_read(r)==v for r,v in preserved.items())
                    count += 1
    for actor in (0,1,4):
        for address,end,base,reset in (
            (0x19aea,0x19af7,0x8289f,True),
            (0x19b33,0x19b3c,0x822c0,False),
        ):
            expected=dict(preserved)
            expected[UC_X86_REG_EDI]=0xa5a50000|actor
            expected[UC_X86_REG_EBX]=actor*2
            expected[UC_X86_REG_EAX]=actor if reset else 0x77665544
            expected[UC_X86_REG_ECX]=0
            for r,v in expected.items():
                cpu.reg_write(r,v)
            cpu.reg_write(UC_X86_REG_EAX,0x77665544)
            cpu.reg_write(UC_X86_REG_ECX,0xdeadbeef)
            cpu.reg_write(UC_X86_REG_EFLAGS,0xa93)
            target=DS+base+actor*2
            cpu.mem_write(target-2,b'\xa5\x5a\xff\xff\xc3\x3c')
            cpu.emu_start(address,end,count=4)
            assert cpu.reg_read(UC_X86_REG_EIP)==end
            assert cpu.mem_read(target-2,6)==b'\xa5\x5a\x00\x00\xc3\x3c'
            assert all(cpu.reg_read(r)==v for r,v in expected.items())
            assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8c5==0x44
            count += 1
    for divisor in (-0x80000000,-0x7fffffff,-32,-3,-2,-1,1,2,3,7,12,24,25,32,0x7fffffff):
        for r,v in preserved.items():
            cpu.reg_write(r,v)
        cpu.reg_write(UC_X86_REG_EAX,24)
        cpu.reg_write(UC_X86_REG_EBP,u32(divisor-1))
        cpu.emu_start(0x19b27,0x19b2f,count=8)
        quotient=(24//abs(divisor))*(-1 if divisor<0 else 1)
        assert cpu.reg_read(UC_X86_REG_EIP)==0x19b2f
        assert cpu.reg_read(UC_X86_REG_EAX)==u32(quotient)
        assert cpu.reg_read(UC_X86_REG_EDX)==u32(24-quotient*divisor)
        assert cpu.reg_read(UC_X86_REG_EBP)==u32(divisor)
        assert all(cpu.reg_read(r)==v for r,v in preserved.items()
                   if r not in (UC_X86_REG_EDX,UC_X86_REG_EBP))
        count += 1
    return count

def check_objects(executable, build):
    """Reassemble the placed routine and run every complete, uncut C pass."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from sprite_motion_layout import PUBLICS
    from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, LEAF_CODE_SLICES,
                               bind_leaf_details, parsed_leaf_object, verify_leaf_relocations)
    from verify_c_suite import OBJECT_NAMES

    original = linked_body(executable)
    moved = ENTRY + 0x18000
    values = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    pointers = read_le_fixups(executable)['pointers']
    blobs = {unit: (build / (unit + '.obj')).read_bytes() for unit in (*PUBLICS, 'pathmove', 'movrej', 'movsec', 'movcmp', 'movcwde', 'mvoff')}
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)

    def boundaries(code):
        decoded = list(decoder.disasm_lite(code, 0))
        assert sum(size for _, size, _, _ in decoded) == len(code)
        return {pc for pc, _, _, _ in decoded} | {len(code)}

    limits = boundaries(original)
    edges, used, full = {}, {}, {}
    contexts = dict(PUBLICS, pathmove=('move_sprite_toward_target_', 1138, None))
    for name, (symbol, size, _) in contexts.items():
        blob = blobs[name]
        whole, data = bind_leaf_details(blob, symbol, values, address=moved,
                                        functions=FUNCTION_ADDRESSES)
        fixes = [f for f in parsed_leaf_object(blob)[4] if f.segment == 1]
        assert len(whole) == size and len(data) == 32
        assert sum(f.relative for f in fixes) == (18 if name in ('mvturn', 'mvprobe') else 17)
        assert whole[:9] == original[:9] and whole[-7:] == original[-7:]
        if name == 'mvturn':
            # Include all four RNG calls, both jumps to the common exit
            # and the backwards branch for first-side visibility.
            aligned, _ = bind_leaf_details(blob, symbol, values, address=ENTRY - 12,
                                           functions=FUNCTION_ADDRESSES)
            assert aligned[0x2b1:0x2ee] == original[0x2a5:0x2e2]
        full[name] = whole
        edges[name] = boundaries(whole)
        if name in PUBLICS:
            used[name] = set()

    placed = bytearray()
    shifted = bytearray()
    count = 0
    for symbol, (raw, size) in sorted(LEAVES.items(), key=lambda item: item[1][0]):
        start = raw - 0x25600 - ENTRY
        if not 0 <= start < SIZE:
            continue
        unit = OBJECT_NAMES[symbol]
        assert start == len(placed) and start in limits and start + size in limits
        if unit in PUBLICS:
            public, lo, hi, total = LEAF_CODE_SLICES[symbol]
            assert (public, total) == PUBLICS[unit][:2] and hi - lo == size
            assert lo in edges[unit] and hi in edges[unit]
            assert used[unit].isdisjoint(range(lo, hi)), 'repeated compiler bytes'
            used[unit].update(range(lo, hi))
        blob = blobs[unit]

        def bind(base, offsets):
            return bind_leaf_details(blob, symbol, offsets, address=base + start,
                                     functions=FUNCTION_ADDRESSES)

        raw_code, refs = bind(ENTRY, DATA_OFFSETS)
        assert raw_code == executable[raw:raw + size]
        verify_leaf_relocations(raw_code, refs, pointers, ENTRY + start)
        linked, loaded_refs = bind(ENTRY, values)
        relocated, other_refs = bind(moved, values)
        assert loaded_refs == other_refs
        count += len(refs)
        placed.extend(linked)
        shifted.extend(relocated)

    assert bytes(placed) == original and count == 32
    assert len(shifted) == SIZE
    assert {unit: len(sites) for unit, sites in used.items()} == {
        'mvprobe': 128, 'mvlimit': 83, 'mvturn': 26}
    return moved, {'placed': bytes(shifted), **full}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,required=True)
    parser.add_argument('--build', type=Path, help='Verify each complete compiler pass and the placed routine')
    args = parser.parse_args()
    executable = args.exe.read_bytes()
    body = linked_body(executable)
    moved, objects = check_objects(executable, args.build) if args.build else (None, {})
    division_checks=check_divisions(body)
    velocity_checks=check_velocities(body)
    offset_checks=check_offset_math(body)
    for case in cases():
        expected = exercise(body, case)
        for label, code in objects.items():
            difference = first_difference(expected, exercise(code, case, moved))
            assert difference is None, (label, case['name'], difference)
    named = {case['name']:case for case in cases()}
    for address,before,after,name in (
        (0x1999c,0x1b,0x03,'equal_negative'),
        (0x19b12,0x18,0x1a,'expired_avoidance'),
        (0x19bf5,4,5,'avoidance_tag_4'),
    ):
        offset=address-ENTRY
        assert body[offset]==before,hex(address)
        altered=body[:offset]+bytes([after])+body[offset+1:]
        try:
            exercise(altered,named[name])
        except AssertionError:
            continue
        raise AssertionError(f'mutation survived at {address:#x}')
    for address in (0x1986e,0x19baf):
        offset=address-ENTRY
        assert body[offset]==2
        altered=body[:offset]+b'\x03'+body[offset+1:]
        try:
            check_velocities(altered)
        except AssertionError:
            continue
        raise AssertionError(f'velocity shift mutation survived at {address:#x}')
    for address,before,after in ((0x19ab6,1,3),(0x19aee,0xc9,0xd2),(0x19b2e,0xfd,0xfb)):
        offset=address-ENTRY
        assert body[offset]==before
        altered=body[:offset]+bytes([after])+body[offset+1:]
        try:
            check_offset_math(altered)
        except AssertionError:
            continue
        raise AssertionError(f'offset mutation survived at {address:#x}')
    print(f'PASS: {len(cases())} movement/avoidance cases, {len(objects)} moved bodies, {division_checks} signed-division checks, {velocity_checks} velocity checks, {offset_checks} offset/counter/division checks and eight mutation controls')

if __name__=='__main__':
    main()
