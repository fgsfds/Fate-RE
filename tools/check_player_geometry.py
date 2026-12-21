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
from bind_player_geometry_sections import DATA,FUNCTIONS
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
ENTRY,END,FRAME,PRIVATE,CALLER=0x2b49f,0x2b659,0x3fe100,0x3fe400,0x3fee00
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
def state(case,memory):
    initial,arrays,frame,expected,expected_frame,calls=horizontal_state(case,memory)
    player=case.get('player',0)
    for table in (arrays,expected):
        table['inputs'][5*player+2]=case.get('turn',0)&255
        for sprite in range(8):pack_into('<H',table['sprites'],44*sprite+12,0x8f00|((sprite*31+7)&255))
        ring=bytearray(b'\xb3'*16+pack('<h',case.get('index',0))+pack('<17h',*case.get('history',tuple(n*7-50 for n in range(17))))+b'\xd4'*16)
        table['turn_state']=ring
        table['range_state']=bytearray(b'\xc5'*16+b'\x83'*20+b'\xe6'*16)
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
    return initial,arrays,frame,expected,expected_frame,calls

def replay(memory,code,case,private=False,extra_registers=None):
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory))
    initial,arrays,frame,expected,expected_frame,wanted=state(case,memory)
    for name,data in arrays.items():uc.mem_write(ADDR[name],bytes(data))
    uc.mem_write(FRAME,bytes(frame))
    address=PRIVATE if private else ENTRY;uc.mem_write(address,code)
    if private:
        uc.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-(CALLER+5)))
        initial['esp']=FRAME+4
        start,stop=CALLER,CALLER+5
    else:start,stop=ENTRY,END
    if extra_registers:initial.update(extra_registers)
    for name,value in initial.items():uc.reg_write(REG[name],value)
    seen=[]
    def reg(name):return uc.reg_read(REG[name])
    def word(at):return unpack_from('<I',uc.mem_read(at,4))[0]
    def hook(machine,pc,size,data):
        if pc not in (0x5291f,0x1351a,0x53edd,0x562f9):return
        sp=reg('esp');resume=word(sp);player=case.get('player',0)
        if pc==0x5291f:
            args=[reg(n) for n in ('eax','edx','ebx','ecx')]
            args += [s32(word(sp+4+4*i)) for i in range(6)]
            seen.append(('clip',*args))
            for name,value in (('x',2026+player),('y',-144-player),('z',0x7ffffffe)):
                machine.mem_write(ADDR[name]+4*player,pack('<i',value))
            machine.mem_write(ADDR['sectors']+2*player,pack('<h',3))
            if case.get('mutate'):
                machine.mem_write(ADDR['mapping'],pack('<h',4))
                machine.mem_write(ADDR['angles']+2*player,pack('<h',1111))
                machine.mem_write(ADDR['inputs']+5*player,b'\xa1')
            machine.reg_write(REG['eax'],case.get('hit',0)&MASK)
            for name,val in (('ebx',0x9aaa18cb),('ecx',0x8c1532a1),('edx',0x91426532)):
                machine.reg_write(REG[name],val)
            machine.reg_write(REG['esp'],sp+28)
        elif pc==0x1351a:
            seen.append(('move',reg('eax'),s32(reg('edx')),s32(reg('ebx'))))
            for name,val in (('eax',0xa3fd9182),('ebx',0x8bdaf001),('edx',0x914aab00)):
                machine.reg_write(REG[name],val)
            machine.mem_write(ADDR['flags']+player,b'\x77')
            machine.reg_write(REG['esp'],sp+4)
        elif pc==0x53edd:
            args=[reg(n) for n in ('eax','edx','ebx','ecx')]+[s32(word(sp+4+4*i)) for i in range(4)]
            seen.append(('push',*args))
            current=unpack_from('<h',machine.mem_read(ADDR['mapping']+2*player,2))[0]
            assert not machine.mem_read(ADDR['sprites']+44*current+12,1)[0]&1
            for name,value in (('x',case.get('after_x',-2147483647+player)),('y',1500+player),('z',45000-player)):
                machine.mem_write(ADDR[name]+4*player,pack('<i',value))
            machine.mem_write(ADDR['sectors']+2*player,pack('<h',case.get('sector_after_push',3)))
            if 'push_map' in case:machine.mem_write(ADDR['mapping']+2*player,pack('<h',case['push_map']))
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
                machine.mem_write(ADDR['mapping']+2*player,pack('<h',target))
                machine.mem_write(ADDR['sprites']+44*target+12,pack('<H',0xc5e0))
            if 'after_turn' in case:machine.mem_write(ADDR['inputs']+5*player+2,pack('<b',case['after_turn']))
            if 'after_buttons' in case:machine.mem_write(ADDR['inputs']+5*player+3,pack('<H',case['after_buttons']))
            if 'after_index' in case:machine.mem_write(ADDR['turn_index'],pack('<h',case['after_index']))
            for name,val in (('eax',0xa4335a98),('ebx',0x13a42af3),('ecx',0x7814aab3),('edx',0x455a9174)):
                machine.reg_write(REG[name],val)
            machine.reg_write(REG['esp'],sp+28)
        machine.reg_write(REG['flags'],0x846)
        machine.reg_write(UC_X86_REG_EIP,resume)
    uc.hook_add(UC_HOOK_CODE,hook)
    uc.emu_start(start,stop,count=1200)
    assert reg('esp')==(FRAME+4 if private else FRAME) and reg('esi')==initial['esi'],case['name']
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    assert seen==wanted,(case['name'],seen,wanted)
    for key,value in expected.items():
        assert uc.mem_read(ADDR[key],len(value))==value,(case['name'],key)
    observed=bytes(uc.mem_read(FRAME,len(frame)))
    if not private:assert observed==expected_frame,(case['name'],observed.hex(),expected_frame.hex())
    return dict(registers={k:reg(k) for k in REG},frame=observed.hex(),calls=seen,
                tables={key:checksum(value) for key,value in expected.items()})

def main(exe,build):
    ref=exe.read_bytes();assert checksum(ref)==TARGET_SHA256
    owner=ref[0x509ed:0x509ed+4176]
    assert checksum(owner)=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    for address,size,digest in ((0x5291f,873,'06c094eb753a7a543e45a0999c37f1afb6813a9deb56f1835c9a87671dc0a58f'),
            (0x1351a,405,'d43232fb00fb6e1dd351f8a8c2c6a6650dcef124b9d3d6063357cfc85098dd26'),
            (0x53edd,999,'c36291b145a5b1692fd6d1f23ad0e60617cab3874534230e27d06a2187ca8f54'),
            (0x562f9,2966,'4b00ebf2ef7a734849c140caa09a0c9938b67de99d36405fda2c3dad8262dd50')):
        assert checksum(ref[address+0x25600:address+0x25600+size])==digest
    for address,code in ((0x4cc84,'5d5f5ec21000'),(0x52c82,'5d5f5ec21800')):
        assert ref[address+0x25600:address+0x25600+6].hex()==code
    memory=image(ref);pointers=read_le_fixups(ref)['pointers']
    mixed=bytearray(owner);refs=pointer_range(pointers,0x2b3ed,len(owner))
    claimed=set();total=data=new=0
    for module,unit in (('bind_player_horizontal_sections','phoriz'),('bind_player_motion_fields','pmfields'),
            ('bind_player_geometry_sections','pgeom'),('bind_player_geometry_fields','pgfields'),
            ('bind_player_turn','pturn')):
        binder=import_module(module);obj=(build/(unit+'.obj')).read_bytes();binder.verify_context(obj)
        for symbol,a,b,address in binder.SECTIONS:
            if not ENTRY<=address<END:continue
            body,fields=binder.bind_section(obj,symbol,address,{})
            at=address-0x2b3ed
            assert not claimed.intersection(range(at,at+len(body)))
            claimed.update(range(at,at+len(body)))
            assert body==owner[at:at+len(body)]
            verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
            mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
            if address>=0x2b659:new+=len(body)
            refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
            refs.update({at+p:v+DS for p,v in fields.items()})
    assert (total,data,new)==(740,53,363) and mixed==owner and len(refs)==305
    assert refs==pointer_range(pointers,0x2b3ed,len(owner))
    actual=load(owner[0xb2:0x3db],pointer_range(pointers,ENTRY,END-ENTRY))
    placed=load(mixed[0xb2:0x3db],{p-0xb2:v for p,v in refs.items() if 0xb2<=p<0x3db})
    private,fields=bind_leaf_details((build/'pgeom.obj').read_bytes(),'update_player_geometry_',DATA,address=PRIVATE,functions=FUNCTIONS)
    private=load(private,{at:v+DS for at,v in fields.items()})
    assert len(private)==883
    for case in CASES:
        pin=replay(memory,actual,case);after=replay(memory,placed,case)
        compiled=replay(memory,private,case,private=True)
        assert pin==after
        assert pin['calls']==compiled['calls'] and pin['tables']==compiled['tables']
        one,two=bytes.fromhex(pin['frame']),bytes.fromhex(compiled['frame'])
        assert unpack_from('<I',two,0)[0]==CALLER+5 and one[4:]==two[4:]
        assert compiled['registers']['ebp']==INITIAL['ebp']
    candidates=[]
    bad=bytearray(actual);at=0x308-0xb2
    assert bad[at:at+2]==bytes.fromhex('8088') and bad[at+6]==1
    bad[at+6]=0;candidates.append((bad,CASES[4]))
    bad=bytearray(actual);at=0x367-0xb2;assert bad[at]==0x7e
    bad[at]=0x7c;candidates.append((bad,CASES[2]))
    bad=bytearray(actual);at=0x39a-0xb2
    assert bad[at]==0xbb and unpack_from('<I',bad,at+1)[0]==17
    pack_into('<I',bad,at+1,16);candidates.append((bad,CASES[7]))
    mutations=0
    for bad,case in candidates:
        try:replay(memory,bytes(bad),case)
        except AssertionError:mutations+=1
        else:raise AssertionError('Geometry oracle accepted mutation')
    assert mutations==3
    print('PASS:363 C bytes,28 DATA,2 calls;740 combined C bytes;16 original/placed/private oracles,3 mutations;four callbacks ABI-stubbed,valid player/sprite/ring bounds')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
