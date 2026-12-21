"""Independent combined movement, geometry and keyboard-turn oracle."""
from pathlib import Path
from hashlib import sha256
from struct import pack,pack_into,unpack_from
import argparse
from importlib import import_module
import json
from check_start_hook import DS,image
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from bind_player_entry_sections import DATA,FUNCTIONS
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
ENTRY,END,FRAME,PRIVATE,CALLER=0x2b49f,0x2b659,0x3fe100,0x3fc000,0x3fee00
MASK=0xffffffff
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
ADDR={k:DS+v for k,v in dict(inputs=0x5ac8c,toggle=0x203e,flags=0x630ac,angles=0x6308c,mapping=0x62f2c,x=0x5ad9c,y=0x5ad5c,z=0x5ad1c,sectors=0x5acfc,sprites=0x2040a0,sine=0x2300a0).items()}
INITIAL=dict(eax=0x12345021,ebx=0x83ab4911,ecx=0xdead1735,edx=0xa7e49355,esi=0x89420000,edi=0x90122178,ebp=0x8aa20021,flags=0x8d7)
CASES=(
 dict(name='idle first player',forward=0,strafe=0,player=0),
 dict(name='idle last player keeps untouched homes',forward=0,strafe=0,player=15,toggle=-1,raw_high=0xa5510000),
 dict(name='forward unclipped',forward=63,strafe=0,angle=123),
 dict(name='backward signed byte limit',forward=-128,strafe=0,angle=-32768,toggle=1,hit=0x8002),
 dict(name='strafe positive signed limit',forward=0,strafe=127,angle=32767,buttons=0x8100),
 dict(name='strafe negative signed limit',forward=0,strafe=-128,angle=-1,buttons=0x100,hit=0x7fff),
 dict(name='diagonal opposing input',forward=-71,strafe=103,angle=1793,player=7,hit=0x4001),
 dict(name='player fifteen reloads player-zero mapping',forward=127,strafe=-128,angle=512,player=15,raw_high=0xfeed0000,mutate=True),
 dict(name='sprite hit dispatch',forward=3,strafe=4,angle=2047,player=2,hit=0xc003,mutate=True),
 dict(name='sprite upper valid fixture mapping',forward=-7,strafe=12,angle=-2048,hit=0xc007,toggle=-32768),
 dict(name='zero AX hit with poisoned EAX upper',forward=1,strafe=1,angle=1024,hit=0xfeed0000,buttons=0xff00),
 dict(name='sprite class boundary with poisoned upper',forward=12,strafe=-13,angle=0,hit=0xa1b2c000,player=9),
)
def checksum(data):return sha256(data).hexdigest()
def s32(value):return unpack_from('<i',pack('<I',value&MASK))[0]
def s16(value):return unpack_from('<h',pack('<H',value&65535))[0]
def load(code,refs):
    out=bytearray(code)
    for at,target in refs.items():pack_into('<I',out,at,target)
    return bytes(out)

def horizontal_state(case,memory):
    player=case.get('player',0)
    arrays=dict(inputs=bytearray(b'\x35'*80),toggle=bytearray(pack('<h',case.get('toggle',0))),
        flags=bytearray(b'\x96'*16),angles=bytearray(pack('<16h',*range(16))),
        mapping=bytearray(pack('<16h',1,2,3,4,5,6,7,0,1,2,3,4,5,6,7,6)),
        x=bytearray(pack('<16i',*range(100,116))),y=bytearray(pack('<16i',*range(-100,-84))),
        z=bytearray(pack('<16i',*range(1000,1016))),sectors=bytearray(pack('<16h',*([2]*16))),
        sprites=bytearray(b'\x71'*(44*8)),sine=bytearray(pack('<2048h',*((n*113)%32768-16384 for n in range(2048)))))
    arrays['inputs'][5*player]=case['forward']&255
    arrays['inputs'][5*player+1]=case['strafe']&255
    buttons=case.get('buttons',0);pack_into('<H',arrays['inputs'],5*player+3,buttons)
    pack_into('<h',arrays['angles'],2*player,case.get('angle',0))
    frame=bytearray(bytes((i*13+7)&255 for i in range(0x1c+16)))
    pack_into('<I',frame,0x18,0xa57c0000|buttons)
    initial=dict(INITIAL,eax=5*player,esi=case.get('raw_high',0x95ab0000)|player,edi=player,esp=FRAME)
    expected={k:bytearray(v) for k,v in arrays.items()}
    expected_frame=bytearray(frame);calls=[]
    forward,strafe=case['forward'],case['strafe']
    if not (forward or strafe):
        expected['flags'][player]=0
    else:
        scale=8 if case.get('toggle',0) else 4<<(bool(buttons&0x100))
        angle=case.get('angle',0)
        def sine(n):return unpack_from('<h',arrays['sine'],2*(n&2047))[0]
        vx=(forward*scale*sine(angle+512))>>3
        vy=(forward*scale*sine(angle))>>3
        if strafe:
            vx+=(strafe*scale*sine(angle))>>2
            vy+=(strafe*scale*sine(angle+1536))>>2
            pack_into('<I',expected_frame,0x10,player*2)
        calls.append(('clip',ADDR['x']+4*player,ADDR['y']+4*player,ADDR['z']+4*player,ADDR['sectors']+2*player,vx,vy,128,3000,5000,0))
        pack_into('<i',expected['x'],4*player,2026+player)
        pack_into('<i',expected['y'],4*player,-144-player)
        pack_into('<i',expected['z'],4*player,0x7ffffffe)
        pack_into('<h',expected['sectors'],2*player,3)
        if case.get('mutate'):
            pack_into('<h',expected['mapping'],0,4)
            pack_into('<h',expected['angles'],2*player,1111)
            expected['inputs'][5*player]=0xa1
        sprite=unpack_from('<h',expected['mapping'],0)[0]
        hit=case.get('hit',0)&65535
        if not hit:
            pack_into('<H',expected['sprites'],44*sprite+32,(vx>>12)&65535)
            pack_into('<H',expected['sprites'],44*sprite+34,(vy>>12)&65535)
        else:
            pack_into('<3h',expected['sprites'],44*sprite+32,0,0,0)
        if hit>=0xc000:calls.append(('move',hit-0xc000,vx,vy))
        expected['flags'][player]=1
    return initial,arrays,frame,expected,expected_frame,calls

# The extended fixture preserves the horizontal model and adds independent
# geometry effects and keyboard-turn arithmetic. Geometry callbacks are stubs.
END=0x2b7c8
ADDR.update(turn_state=DS+0x85258-16,turn_index=DS+0x85258,turn_history=DS+0x8525a,
            range_state=DS+0x770a4-16,ceiling=DS+0x770a4,floor=DS+0x770a8,
            floor_hit=DS+0x770b0,ceiling_hit=DS+0x770b4)
CASES=(
 dict(name='idle clears seventeen history entries, keeps index',forward=0,strafe=0,index=7,turn=0),
 dict(name='last player turns without horizontal motion',forward=0,strafe=0,player=15,raw_high=0xa5510000,index=0,turn=1),
 dict(name='negative byte turn and saved run bit',forward=0,strafe=0,player=2,index=15,turn=-128,buttons=0x100,angle=-32768),
 dict(name='toggle runs movement but does not boost keyboard turning',forward=10,strafe=20,player=3,turn=127,toggle=1,index=4),
 dict(name='all callback mapping changes and saved input carry',forward=-128,strafe=127,turn=1,index=16,hit=0xc003,
      mutate=True,push_map=4,range_map=6,after_turn=-1,after_buttons=0,buttons=0x100),
 dict(name='callback introduces turning and ring wraps',forward=0,strafe=0,turn=0,after_turn=1,index=16,history=(32767,)*17),
 dict(name='callback clears turning, preserves index and angle',forward=11,strafe=0,turn=1,after_turn=0,index=16,angle=-1),
 dict(name='negative average wraps the player angle',forward=0,strafe=-7,turn=-1,index=15,angle=1,history=(-50,)*17),
 dict(name='sum low word wraps before signed division',forward=1,strafe=0,turn=1,index=16,history=(32767,)*17),
 dict(name='minus-one ring index advances to valid zero',forward=0,strafe=0,turn=-1,index=-1),
 dict(name='poisoned clipping upper word with zero low result',forward=127,strafe=-128,player=15,raw_high=0xfeed0000,hit=0xa5aa0000,turn=1,index=5),
 dict(name='range receives sign-extended negative sector',forward=-5,strafe=6,turn=-1,sector_after_push=-1,index=6),
 dict(name='negative fractional average truncates toward zero',forward=0,strafe=0,turn=1,index=0,history=(-1,)+(-3,)*16),
 dict(name='positive fractional average truncates toward zero',forward=0,strafe=0,turn=-1,index=0,history=(1,)+(3,)*16),
 dict(name='callback changes the ring index before increment',forward=0,strafe=0,turn=1,index=7,after_index=15),
 dict(name='pushmove changes mapping before range blocking restore',forward=23,strafe=-8,turn=0,index=3,push_map=4),
)
ENTRY=0x2b3ed
ADDR.update(defer=DS+0x709bc,hit_x=DS+0x7097c,hit_y=DS+0x7093c,force=DS+0x6f87c)
BASE_CASES=CASES
CASES=BASE_CASES+(
 dict(name='deferred zero hit clears all velocities',forward=100,strafe=-70,turn=1,index=16,defer=1,player=0),
 dict(name='deferred high hit saves only AX after mapping mutation',forward=-128,strafe=127,turn=-1,index=5,defer=1,player=15,hit=0xa55ac003,mutate=True,push_map=4,range_map=6),
 dict(name='deferred negative vectors and zero AX high carry',forward=1,strafe=1,turn=0,index=3,defer=1,player=7,hit=0xfeed0000,hit_x=-2147483648,hit_y=2147483647),
 dict(name='deferred signed force word',forward=7,strafe=-5,turn=1,index=0,defer=1,player=3,hit=0x8001,buttons=0x100,after_buttons=0),
 dict(name='negative defer word is ordinary movement',forward=11,strafe=-9,turn=1,index=7,defer=-1),
 dict(name='mode two is ordinary movement',forward=13,strafe=15,turn=0,index=2,defer=2),
)

def state(case,memory):
    deferred=case.get('defer',0)==1
    setup=dict(case,forward=0,strafe=0) if deferred else case
    initial,arrays,frame,expected,expected_frame,calls=horizontal_state(setup,memory)
    player=case.get('player',0)
    for table in (arrays,expected):
        table['inputs'][5*player+2]=case.get('turn',0)&255
        for sprite in range(8):pack_into('<H',table['sprites'],44*sprite+12,0x8f00|((sprite*31+7)&255))
        ring=bytearray(b'\xb3'*16+pack('<h',case.get('index',0))+pack('<17h',*case.get('history',tuple(n*7-50 for n in range(17))))+b'\xd4'*16)
        table['turn_state']=ring
        table['range_state']=bytearray(b'\xc5'*16+b'\x83'*20+b'\xe6'*16)
    # Restore the real inputs; the deferred route ignores horizontal axes.
    for table in (arrays,expected):
        if deferred:
            table['inputs'][5*player]=case['forward']&255
            table['inputs'][5*player+1]=case['strafe']&255
        table['defer']=bytearray(pack('<16h',*([0]*16)))
        pack_into('<h',table['defer'],2*player,case.get('defer',0))
        table['hit_x']=bytearray(pack('<16i',*range(-500,-484)))
        table['hit_y']=bytearray(pack('<16i',*range(700,716)))
        pack_into('<i',table['hit_x'],4*player,case.get('hit_x',-0x1234567))
        pack_into('<i',table['hit_y'],4*player,case.get('hit_y',0x3141592))
        table['force']=bytearray(pack('<16H',*([0x7521]*16)))
    if deferred:
        calls.append(('clip',ADDR['x']+4*player,ADDR['y']+4*player,ADDR['z']+4*player,ADDR['sectors']+2*player,
                      case.get('hit_x',-0x1234567),case.get('hit_y',0x3141592),128,1024,1024,0))
        for name,value in (('x',2026+player),('y',-144-player),('z',0x7ffffffe)):
            pack_into('<i',expected[name],4*player,value)
        pack_into('<h',expected['sectors'],2*player,3)
        if case.get('mutate'):
            pack_into('<h',expected['mapping'],0,4)
            pack_into('<h',expected['angles'],2*player,1111)
            expected['inputs'][5*player]=0xa1
        pack_into('<H',expected['force'],2*player,case.get('hit',0)&65535)
        expected['flags'][player]=1
        sprite=unpack_from('<h',expected['mapping'],0)[0]
        pack_into('<3h',expected['sprites'],44*sprite+32,0,0,0)
        pack_into('<I',expected_frame,0x10,ADDR['z']+4*player)
    pack_into('<I',expected_frame,8,player)
    old_sprite=unpack_from('<h',expected['mapping'],2*player)[0]
    old_cstat=unpack_from('<H',expected['sprites'],44*old_sprite+12)[0]
    pack_into('<H',expected['sprites'],44*old_sprite+12,old_cstat&0xfffe)
    calls.append(('push',ADDR['x']+4*player,ADDR['y']+4*player,ADDR['z']+4*player,ADDR['sectors']+2*player,128,1024,1024,0))
    for name,value in (('x',case.get('after_x',-2147483647+player)),('y',1500+player),('z',45000-player)):
        pack_into('<i',expected[name],4*player,value)
    sector=case.get('sector_after_push',3)
    pack_into('<h',expected['sectors'],2*player,sector)
    if 'push_map' in case:pack_into('<h',expected['mapping'],2*player,case['push_map'])
    calls.append(('range',case.get('after_x',-2147483647+player),1500+player,45000-player,sector,
                  ADDR['ceiling'],ADDR['floor'],ADDR['ceiling_hit'],ADDR['floor_hit'],127,0))
    for field,offset,value in (('ceiling',0,-16384+player),('floor',4,8192-player),('floor_hit',12,0xc005),('ceiling_hit',16,0x4003)):
        pack_into('<i',expected['range_state'],16+offset,value)
    if 'range_map' in case:
        target=case['range_map'];pack_into('<h',expected['mapping'],2*player,target)
        pack_into('<H',expected['sprites'],44*target+12,0xc5e0)
    if 'after_turn' in case:expected['inputs'][5*player+2]=case['after_turn']&255
    if 'after_buttons' in case:pack_into('<H',expected['inputs'],5*player+3,case['after_buttons'])
    if 'after_index' in case:pack_into('<h',expected['turn_state'],16,case['after_index'])
    sprite=unpack_from('<h',expected['mapping'],2*player)[0]
    cstat=unpack_from('<H',expected['sprites'],44*sprite+12)[0]
    pack_into('<H',expected['sprites'],44*sprite+12,cstat|1)
    turn=expected['inputs'][5*player+2]
    turn=turn if turn<128 else turn-256
    if turn:
        amount=30 if turn>0 else -30
        if unpack_from('<I',frame,0x18)[0]&0x100:amount+=20 if amount>0 else -20
        index=s16(unpack_from('<h',expected['turn_state'],16)[0]+1)
        if index>16:index=0
        assert 0<=index<=16
        pack_into('<h',expected['turn_state'],16,index)
        pack_into('<h',expected['turn_state'],18+index*2,amount)
        total=sum(unpack_from('<17H',expected['turn_state'],18))
        signed=s16(total)
        average=abs(signed)//17
        if signed<0:average=-average
        old=unpack_from('<H',expected['angles'],2*player)[0]
        pack_into('<H',expected['angles'],2*player,(old+average)&2047)
    else:
        expected['turn_state'][18:18+34]=bytes(34)
    initial=dict(INITIAL,eax=player,edx=0xa57c9355,esp=FRAME+56)
    # The original six callee saves occupy the upper part of this snapshot.
    for offset,name in ((28,'ebp'),(32,'edi'),(36,'esi'),(40,'edx')):
        pack_into('<I',expected_frame,offset,initial[name])
    return initial,arrays,frame,expected,expected_frame,calls

def replay(memory,code,case,private=False,extra_registers=None,*,state_factory=None,end=None,expected_esi=None,addresses=None,callback_handler=None):
    if private and PRIVATE+len(code)>FRAME-256:
        raise ValueError('Private movement context reaches the replay stack')
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory))
    addresses=ADDR if addresses is None else addresses
    initial,arrays,frame,expected,expected_frame,wanted=(state_factory or state)(case,memory)
    for name,data in arrays.items():uc.mem_write(addresses[name],bytes(data))
    entry_frame=bytearray(frame)
    pack_into('<I',entry_frame,0x18,0x6b4ca591) # Must be written by the prefix.
    uc.mem_write(FRAME,bytes(entry_frame))
    address=PRIVATE if private else ENTRY;uc.mem_write(address,code)
    uc.mem_write(CALLER,b'\xe8'+pack('<i',address-(CALLER+5)))
    start,stop=CALLER,(CALLER+5 if private else (END if end is None else end))
    if extra_registers:initial.update(extra_registers)
    for name,value in initial.items():uc.reg_write(REG[name],value)
    seen=[]
    def reg(name):return uc.reg_read(REG[name])
    def word(at):return unpack_from('<I',uc.mem_read(at,4))[0]
    def hook(machine,pc,size,data):
        if callback_handler is not None and callback_handler(machine,pc,seen):return
        if pc not in (0x5291f,0x1351a,0x53edd,0x562f9):return
        sp=reg('esp');resume=word(sp);player=case.get('player',0)
        if pc==0x5291f:
            args=[reg(n) for n in ('eax','edx','ebx','ecx')]
            args += [s32(word(sp+4+4*i)) for i in range(6)]
            seen.append(('clip',*args))
            for name,value in (('x',2026+player),('y',-144-player),('z',0x7ffffffe)):
                machine.mem_write(addresses[name]+4*player,pack('<i',value))
            machine.mem_write(addresses['sectors']+2*player,pack('<h',3))
            if case.get('mutate'):
                machine.mem_write(addresses['mapping'],pack('<h',4))
                machine.mem_write(addresses['angles']+2*player,pack('<h',1111))
                machine.mem_write(addresses['inputs']+5*player,b'\xa1')
            machine.reg_write(REG['eax'],case.get('hit',0)&MASK)
            for name,val in (('ebx',0x9aaa18cb),('ecx',0x8c1532a1),('edx',0x91426532)):
                machine.reg_write(REG[name],val)
            machine.reg_write(REG['esp'],sp+28)
        elif pc==0x1351a:
            seen.append(('move',reg('eax'),s32(reg('edx')),s32(reg('ebx'))))
            for name,val in (('eax',0xa3fd9182),('ebx',0x8bdaf001),('edx',0x914aab00)):
                machine.reg_write(REG[name],val)
            machine.mem_write(addresses['flags']+player,b'\x77')
            machine.reg_write(REG['esp'],sp+4)
        elif pc==0x53edd:
            args=[reg(n) for n in ('eax','edx','ebx','ecx')]+[s32(word(sp+4+4*i)) for i in range(4)]
            seen.append(('push',*args))
            current=unpack_from('<h',machine.mem_read(addresses['mapping']+2*player,2))[0]
            assert not machine.mem_read(addresses['sprites']+44*current+12,1)[0]&1
            for name,value in (('x',case.get('after_x',-2147483647+player)),('y',1500+player),('z',45000-player)):
                machine.mem_write(addresses[name]+4*player,pack('<i',value))
            machine.mem_write(addresses['sectors']+2*player,pack('<h',case.get('sector_after_push',3)))
            if 'push_map' in case:machine.mem_write(addresses['mapping']+2*player,pack('<h',case['push_map']))
            for name,val in (('eax',0x345a9811),('ebx',0xb3a44112),('ecx',0x87aaa9f1),('edx',0x9812aaff)):
                machine.reg_write(REG[name],val)
            machine.reg_write(REG['esp'],sp+20)
        else:
            args=[s32(reg(n)) for n in ('eax','edx','ebx','ecx')]
            pointers=[word(sp+4+4*i) for i in range(4)]
            args+=pointers+[s32(word(sp+20)),s32(word(sp+24))]
            seen.append(('range',*args))
            for pointer,value in zip(pointers,(-16384+player,8192-player,0x4003,0xc005)):
                machine.mem_write(pointer,pack('<i',value))
            if 'range_map' in case:
                target=case['range_map']
                machine.mem_write(addresses['mapping']+2*player,pack('<h',target))
                machine.mem_write(addresses['sprites']+44*target+12,pack('<H',0xc5e0))
            if 'after_turn' in case:machine.mem_write(addresses['inputs']+5*player+2,pack('<b',case['after_turn']))
            if 'after_buttons' in case:machine.mem_write(addresses['inputs']+5*player+3,pack('<H',case['after_buttons']))
            if 'after_index' in case:machine.mem_write(addresses['turn_index'],pack('<h',case['after_index']))
            for name,val in (('eax',0xa4335a98),('ebx',0x13a42af3),('ecx',0x7814aab3),('edx',0x455a9174)):
                machine.reg_write(REG[name],val)
            machine.reg_write(REG['esp'],sp+28)
        machine.reg_write(REG['flags'],0x846)
        machine.reg_write(UC_X86_REG_EIP,resume)
    uc.hook_add(UC_HOOK_CODE,hook)
    uc.emu_start(start,stop,count=1200)
    assert reg('esp')==(FRAME+56 if private else FRAME),case['name']
    if private:
        for name in ('ebx','ecx','edx','esi','edi','ebp'):
            assert reg(name)==initial[name],(case['name'],name,hex(reg(name)),hex(initial[name]))
    else:assert reg('esi')==(case.get('player',0) if expected_esi is None else expected_esi),case['name']
    saved=bytes(uc.mem_read(FRAME+28,28))
    expected_saved=b''.join(pack('<I',initial[name]) for name in ('ebp','edi','esi','edx','ecx','ebx'))+pack('<I',CALLER+5)
    assert saved==expected_saved,(case['name'],'callee saves')
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    assert seen==wanted,(case['name'],seen,wanted)
    for key,value in expected.items():
        assert uc.mem_read(addresses[key],len(value))==value,(case['name'],key)
    observed=bytes(uc.mem_read(FRAME,len(frame)))
    if not private:assert observed==expected_frame,(case['name'],observed.hex(),expected_frame.hex())
    return dict(registers={k:reg(k) for k in REG},frame=observed.hex(),calls=seen,
                tables={key:checksum(value) for key,value in expected.items()})

def predicate_checks(reference,memory,blob):
    import bind_player_strafe_sections as binder
    from check_player_motion_fields import logical_flags
    binder.verify_context(blob)
    symbol,a,b,address=binder.SECTIONS[0]
    body,refs=binder.bind_section(blob,symbol,address,{})
    assert not refs and body==reference[address+0x25600:address+0x25600+2]
    private,fields=bind_leaf_details(blob,'player_strafe_present_',{},address=PRIVATE)
    assert not fields
    for raw in (0,1,0x7f,0x80,0xff,0xfeed0000,0x1234ffff,0xa55a8000):
        for mode in ('original','placed','private'):
            uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory))
            values=dict(INITIAL,ecx=raw,esp=FRAME+4)
            if mode=='private':
                uc.mem_write(PRIVATE,private);uc.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-(CALLER+5)))
                start,stop=CALLER,CALLER+5
            else:
                uc.mem_write(address,body);start,stop=address,address+2
            for reg,value in values.items():uc.reg_write(REG[reg],value)
            uc.emu_start(start,stop,count=24)
            actual={reg:uc.reg_read(r) for reg,r in REG.items()}
            expected=dict(values)
            if mode=='private':
                expected['eax']=int(bool(raw&255));ignore=0x8d5
            else:
                expected['flags']=logical_flags(raw,8,values['flags']);ignore=0x10
            assert all(actual[k]==v for k,v in expected.items() if k!='flags'),(raw,mode,actual,expected)
            assert (actual['flags']^expected['flags'])&~ignore==0
    return 8

def outer_return_checks(owner,mixed,memory):
    # The same public's genuine nine-byte prologue is already placed and its
    # complete EAX CALL/RET path is exercised by the 22 prefix cases below.
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_BRANCH_RELATIVE,CS_OP_IMM
    import bind_player_entry_sections as entry
    assert owner[:9]==entry.PROLOGUE
    assert owner[-10:]==mixed[-10:]==entry.EPILOGUE
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    for i in machine.disasm(owner,ENTRY):
        if any(i.group(g) for g in (CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_BRANCH_RELATIVE)):
            assert len(i.operands)==1 and i.operands[0].type==CS_OP_IMM
            assert not 0x2c433<i.operands[0].imm<0x2c43d
    saved=('ebp','edi','esi','edx','ecx','ebx')
    for salt in (0,0xffffffff,0xa57c1395):
        stack=b'\x67'*28+b''.join(pack('<I',(0x1234567*(n+1)^salt)&0xffffffff) for n in range(6))+pack('<I',CALLER)
        for code in (owner[-10:],mixed[-10:]):
            uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory))
            uc.mem_write(0x2c433,bytes(code));uc.mem_write(FRAME,stack+b'\x93'*32)
            for n,r in REG.items():uc.reg_write(r,0x846 if n=='flags' else FRAME if n=='esp' else 0xfedcba98)
            uc.emu_start(0x2c433,CALLER,count=16)
            assert uc.reg_read(UC_X86_REG_EIP)==CALLER and uc.reg_read(REG['esp'])==FRAME+56
            for n,name in enumerate(saved):assert uc.reg_read(REG[name])==(0x1234567*(n+1)^salt)&0xffffffff
            assert uc.reg_read(REG['eax'])==0xfedcba98
            assert uc.reg_read(REG['flags'])&~0x8d5==0x846&~0x8d5
            assert bytes(uc.mem_read(FRAME,88))==stack+b'\x93'*32

def main(exe,build):
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    owner=reference[0x509ed:0x509ed+4176]
    assert checksum(owner)=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    memory=image(reference);pointers=read_le_fixups(reference)['pointers']
    mixed=bytearray(owner);refs=pointer_range(pointers,ENTRY,len(owner));claimed=set()
    total=data=0
    for module,unit in (('bind_player_horizontal_sections','phoriz'),('bind_player_motion_fields','pmfields'),
            ('bind_player_geometry_sections','pgeom'),('bind_player_geometry_fields','pgfields'),
            ('bind_player_turn','pturn'),
            ('bind_player_prefix_tail_fields','pptail'),('bind_player_prefix_fields','pprefix'),('bind_player_horizontal_lane_fields','phlane'),
            ('bind_player_entry_sections','pentry'),('bind_player_strafe_sections','pstrafe')):
        binder=import_module(module);blob=(build/(unit+'.obj')).read_bytes();binder.verify_context(blob)
        for symbol,a,b,address in binder.SECTIONS:
            body,fields=binder.bind_section(blob,symbol,address,{})
            at=address-ENTRY
            assert not claimed.intersection(range(at,at+len(body)))
            claimed.update(range(at,at+len(body)))
            assert body==owner[at:at+len(body)]
            verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
            mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
            refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
            refs.update({at+p:v+DS for p,v in fields.items()})
    assert (total,data)==(944,68) and mixed==owner
    assert refs==pointer_range(pointers,ENTRY,len(owner)) and len(refs)==305
    original=load(owner[:987],pointer_range(pointers,ENTRY,987))
    placed=load(mixed[:987],{p:v for p,v in refs.items() if p<987})
    private,fields=bind_leaf_details((build/'pentry.obj').read_bytes(),'player_motion_entry_',DATA,address=PRIVATE,functions=FUNCTIONS)
    private=load(private,{at:v+DS for at,v in fields.items()})
    assert len(private)==1082
    for case in CASES:
        pin=replay(memory,original,case);after=replay(memory,placed,case)
        proposal=replay(memory,private,case,private=True)
        assert pin==after
        assert pin['calls']==proposal['calls'] and pin['tables']==proposal['tables']
    assert len(CASES)==22
    outer_return_checks(owner,mixed,memory)
    count=predicate_checks(reference,memory,(build/'pstrafe.obj').read_bytes())
    mutations=0
    # Use direct behavioral controls on opcode/immediate fields.
    variants=[]
    bad=bytearray(original);at=0x2a;assert bad[at:at+2]==bytes.fromhex('83fa')
    bad[at+2]=2;variants.append((bad,CASES[-6]))
    bad=bytearray(original);at=0x33;assert bad[at:at+2]==bytes.fromhex('6a00')
    bad[at+1]=1;variants.append((bad,CASES[-6]))
    bad=bytearray(original);at=0x8c;assert bad[at:at+3]==bytes.fromhex('0fbf05')
    pack_into('<I',bad,at+3,ADDR['mapping']+2);variants.append((bad,CASES[-6]))
    for bad,case in variants:
        try:replay(memory,bytes(bad),case)
        except AssertionError:mutations+=1
        else:raise AssertionError('Prefix oracle accepted mutation')
    assert mutations==3
    print('PASS:98 entry/predicate C bytes including10 genuine return bytes,7 DATA,1 call;944 combined C bytes;22 original/placed/private prefix oracles,3 mutations;8 predicate ABI/flag triples;6 salted original/placed outer-return ABI cases;private locals projected')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
