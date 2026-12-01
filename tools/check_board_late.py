"""Replay actual late-motion placements against original code and a C oracle."""
import argparse
from hashlib import sha256
from pathlib import Path
from importlib import import_module
import json
from struct import pack,pack_into,unpack_from
import sys

from bind_board_late_sections import DATA,FUNCTIONS,MODEL
DATA_BIAS=0x80000
from check_start_hook import DS,image
from le_fixups import pointer_range
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
ENTRY=0x2a56e
PHASES={'update_board_rotation':(0x907,0x9be),'update_board_group_motion':(0x9be,0xdf1)}
def checksum(data):return sha256(data).hexdigest()
def load(code,refs):
    body=bytearray(code)
    for at,target in refs.items():pack_into('<I',body,at,target)
    return bytes(body)
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
    UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_EIP,
    UC_X86_REG_ESP,UC_X86_REG_EFLAGS,
)
from verify_c_leaf import bind_leaf_details

FRAME,PRIVATE,CALLER=0x3fe100,0x3fe400,0x3fee00
FRAME_SIZE,GUARD=0x2c,16
MASK=0xffffffff
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,
         esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,
         flags=UC_X86_REG_EFLAGS)
INITIAL=dict(eax=0xfedc0123,ebx=0xd3578642,ecx=0xfabc1234,edx=0xf5112233,
             esi=0x182af9b3,edi=0x2d10a55c,ebp=0x1877b8c9,flags=0x8d7)
ADDR={name.removeprefix('_board_late_'):DS+offset for name,offset in DATA.items()}
ADDR.update(sine=DS+0x2300a0,event_sector_count=DS+0x289154,
            event_sprite_head=DS+0x28811c,current_board=DS+0x7f87e)
CB={address:name.removeprefix('late_').removesuffix('_') for name,address in FUNCTIONS.items()}
NESTED={0x542c4:'updatesector',0x50bc3:'changespritesect',0x3fccb:'classify',0x405b8:'board_event'}
CLOBBER={
    'rotate':('eax','ebx','ecx','edx'), 'dragpoint':('eax','ebx','edx'),
    'setsprite':('eax','ebx','ecx','edx'), 'dispatch':('eax',),
}
ROTATION,GROUP=PHASES
MOTION_CASES={
    ROTATION:(
        dict(name='negative rotation count',rotate_count=-1),
        dict(name='rotation wraps angle and follows two sector wall bounds',rotate_count=2),
    ),
    GROUP:(
        dict(name='negative grouped-controller count',group_count=-1),
        dict(name='moving walls, linked sprites and callback relinking',speed=3,origin=100,
             pause=720,targets=(100,220),groups=2,player=0,mutate_sprite=True,mutate_event=True),
        dict(name='negative speed sign held at 120 threshold',speed=-1,pause=120,targets=(20,40)),
        dict(name='negative speed sign held at 122 threshold',speed=-1,pause=122,targets=(20,40)),
        dict(name='123 does not cross the event threshold',speed=-1,pause=123,targets=(20,40)),
        dict(name='exact magnitude 2048 suppresses pause update',speed=-1,pause=720,targets=(2048,40)),
        dict(name='INT_MIN signed negation wraps before threshold',speed=0,pause=720,targets=(-2147483648,40)),
        dict(name='upper endpoint reverses to prior target',speed=1,pause=1,targets=(0,1),waypoint=1),
        dict(name='lower endpoint reverses to next target',speed=-1,pause=1,targets=(0,1)),
        dict(name='inactive negative endpoint does not move waypoint',speed=0,pause=-1,targets=(0,1)),
        dict(name='far targets preserve speed caps across two controllers',group_count=2,speed=256,
             speed2=-256,targets=(100000,1),target2=-100000,origin=0),
    ),
}


def s32(number):
    return int.from_bytes(pack('<I',number&MASK),'little',signed=True)


def s16(number):
    return int.from_bytes(pack('<H',number&0xffff),'little',signed=True)


def table(kind,data,size,fill=0xc7):
    output=bytearray(bytes((fill,))*size)
    if data:
        pack_into('<'+str(len(data))+kind,output,0,*data)
    return output


def initial(case,memory):
    state=dict(
        sectors=bytearray(b's'*(40*4)),walls=bytearray(b'w'*(32*8)),sprites=bytearray(b'p'*(44*8)),
        rotation_count=table('h',(case.get('rotate_count',0),),2),
        group_count=table('h',(case.get('group_count',1),),2),
        rotation_sector=table('h',(1,2),8),
        angle=table('h',(0,2051),8),
        pivot_x=table('i',(212,-95),16),pivot_y=table('i',(-470,604),16),
        point_x=table('i',(81,-109),128),point_y=table('i',(310,28),128),
        group_sectors=table('h',(1,2),512),group_length=table('h',(case.get('groups',1),1),8),
        sector_sprite_head=table('h',(-1,-1,5,-1),8),next_sprite=table('h',(-1,-1,-1,-1,-1,6,-1,-1),16),
        speed=table('i',(case.get('speed',0),case.get('speed2',0)),16),
        min_x=table('i',(-60,-60),16),min_y=table('i',(-70,-70),16),
        max_x=table('i',(60,60),16),max_y=table('i',(70,70),16),
        origin=table('i',(case.get('origin',0),0),16),
        target_index=table('i',(case.get('waypoint',0),0),16),target_count=table('i',(2,2),16),
        target_position=table('i',case.get('targets',(0,0)),64),
        pause=table('i',(case.get('pause',720),720),16),
        first_player=table('h',(case.get('player',-1),),2),next_player=table('h',(1,-1,-1,-1),32),
        player_sector=table('h',(2,2,3,1),32),player_sprite=table('h',(1,2,3,4),32),
        player_angle=table('H',(0xfe55,0x8219,0xbad,5),32),
        player_x=table('i',(7,16,13,90),64),player_y=table('i',(15,30,18,15),64),
        player_z=table('I',(0xffffe100,0x7ffff800,37,55),64),
        sine=bytearray(memory[ADDR['sine']:ADDR['sine']+4096]),
        event_sector_count=table('h',(4,),2),event_sprite_head=table('h',(-1,),2),
        current_board=table('b',(-7,),1),
    )
    pack_into('<2i',state['point_x'],64,300,-455)
    pack_into('<2i',state['point_y'],64,-510, 73)
    pack_into('<h',state['group_sectors'],256,3)
    pack_into('<i',state['target_position'],32,case.get('target2',0))
    for index,(first,count,floor,hit) in enumerate(((0,0,3400,0),(0,2,893,0xbb59),
                                                   (2,2,-1728,0),(4,2,710,0x59))):
        pack_into('<hh',state['sectors'],index*40,first,count)
        pack_into('<i',state['sectors'],index*40+8,floor)
        pack_into('<H',state['sectors'],index*40+34+2,hit)
    for index,(x,y) in enumerate(((5,3),(120,10),(21,7),(19,-6),(31,42),(91,-8),(5,4),(22,12))):
        pack_into('<iihh',state['walls'],32*index,x,y,index^1,-1)
    for index in range(8):
        pack_into('<i',state['sprites'],44*index,0x7ffffffd if index==5 else index*16)
        pack_into('<h',state['sprites'],44*index+24,1)
    return state,bytearray(b'\xa9'*(FRAME_SIZE+2*GUARD))


def expected(case,name,before,initial_frame,private):
    state={key:value.copy() for key,value in before.items()}
    frame=initial_frame.copy()
    trace=[]
    def get(key,index=0,width=2,signed=True):
        return int.from_bytes(state[key][index*width:(index+1)*width],'little',signed=signed)
    def set_(key,index,value,width=2):
        state[key][index*width:(index+1)*width]=(value&((1<<(width*8))-1)).to_bytes(width,'little')
    def dword(index,value):
        pack_into('<I',frame,GUARD+index,value&MASK)
    def slot(key,index,offset,kind):
        return unpack_from('<'+kind,state[key],index+offset)[0]
    def wall_range(sector):
        return (slot('sectors',sector*40,0,'h'),slot('sectors',sector*40,2,'h'))
    def rot(pivot_x,pivot_y,x,y,angle):
        sin=get('sine',angle&2047)
        cos=get('sine',(angle+512)&2047)
        dx,dy=s32(x-pivot_x),s32(y-pivot_y)
        return (s32(pivot_x+((dx*cos-dy*sin)>>14)),s32(pivot_y+((dy*cos+dx*sin)>>14)))

    if name==ROTATION:
        ecx_carry=INITIAL['ecx']
        for index in range(get('rotation_count')):
            first,width=wall_range(get('rotation_sector',index))
            dword(0x28,first)
            ecx_carry=(ecx_carry&0xffff0000)|(width&0xffff)
            dword(0x1c,first+ecx_carry)
            angle=(get('angle',index)-12)&2047
            set_('angle',index,angle)
            for wall in range(first,first+width):
                point=index*16+wall-first
                pivot_x,pivot_y=get('pivot_x',index,4),get('pivot_y',index,4)
                x,y=get('point_x',point,4),get('point_y',point,4)
                trace.append(('rotate',pivot_x,pivot_y,x,y,angle,FRAME+4,FRAME-16 if private else FRAME))
                nx,ny=rot(pivot_x,pivot_y,x,y,angle)
                ecx_carry=ny&MASK
                if not private:
                    dword(0,ny)
                dword(4,nx)
                trace.append(('dragpoint',wall,nx,ny))
                pack_into('<ii',state['walls'],wall*32,nx,ny)
        return state,frame,trace

    def attach(index,player):
        sprite=get('player_sprite',player)
        x,y=get('player_x',player,4),get('player_y',player,4)
        z=s32(get('player_z',player,4)+0x2000)
        trace.append(('setsprite',sprite,x,y,z))
        pack_into('<iii',state['sprites'],sprite*44,x,y,z)
        new_sector=2 if sprite==1 else 1
        trace.append(('updatesector',x,y,new_sector))
        if new_sector!=1:
            trace.append(('changespritesect',sprite,new_sector))
            pack_into('<h',state['sprites'],sprite*44+24,new_sector)
        if case.get('mutate_sprite') and sprite==1:
            set_('player_sprite',0,4)
            set_('player_angle',0,0xbbee)
            set_('next_player',0,2)
            set_('speed',index,-1,4)
            set_('group_sectors',128*index,3)
        destination=get('player_sprite',player)
        pack_into('<h',state['sprites'],destination*44+28,get('player_angle',player))

    def inside(index,x,y):
        return (get('min_x',index,4)<x<get('max_x',index,4) and
                get('min_y',index,4)<y<get('max_y',index,4))

    def match_sector(index,member):
        sector=get('group_sectors',index*128+member)
        dword(0x18,(index*256&0xffff0000)|(sector&0xffff))
        first,count=wall_range(sector)
        dword(0x28,first)
        dword(0x1c,(first+count)&0xffff)
        return sector,range(first,first+count)

    for index in range(get('group_count')):
        speed=get('speed',index,4)
        if abs(speed)>2:
            sector,walls=match_sector(index,0)
            for wall in walls:
                x,y=unpack_from('<ii',state['walls'],wall*32)
                if inside(index,x,y):
                    pack_into('<i',state['walls'],wall*32,s32(x+get('speed',index,4)))
            size=get('group_length',index)
            for member in range(1,size):
                sector,walls=match_sector(index,member)
                for wall in walls:
                    x=slot('walls',wall*32,0,'i')
                    pack_into('<i',state['walls'],wall*32,s32(x+get('speed',index,4)))
                sprite=get('sector_sprite_head',sector)
                while sprite>=0:
                    x=slot('sprites',sprite*44,0,'i')
                    pack_into('<i',state['sprites'],sprite*44,s32(x+get('speed',index,4)))
                    sprite=get('next_sprite',sprite)
            player=get('first_player')
            dword(0x24,((size&MASK)&0xffff0000)|(player&0xffff))
            while player>=0:
                primary=get('group_sectors',index*128)
                sector=get('player_sector',player)
                if sector!=primary:
                    dword(8,sector)
                    if slot('sectors',sector*40,8,'i')!=slot('sectors',primary*40,8,'i'):
                        x,y=get('player_x',player,4),get('player_y',player,4)
                        if inside(index,x,y):
                            set_('player_x',player,s32(x+get('speed',index,4)),4)
                            attach(index,player)
                player=get('next_player',player)
                dword(0x24,player&0xffff)
            set_('origin',index,s32(get('origin',index,4)+get('speed',index,4)),4)

        old=get('speed',index,4)
        dword(0xc,old)
        current=get('target_index',index,4)
        delta=s32(get('target_position',index*8+current,4)-get('origin',index,4))
        velocity=old
        if delta>0:
            if delta<=4096:
                velocity=(delta>>4)+1
            elif old<256:
                velocity=old+1
        elif delta<0:
            if delta>=-4096:
                velocity=(delta>>4)-1
            elif old>-256:
                velocity=old-1
        if old<0 and velocity>=0:
            velocity=-1
        elif old>0 and velocity<=0:
            velocity=1
        set_('speed',index,velocity,4)
        if abs(velocity)>2 or (s32(-delta) if delta<0 else delta)>=2048:
            continue
        pause=get('pause',index,4)
        if pause==720 or pause in (120,121,122):
            primary=get('group_sectors',index*128)
            tag=slot('sectors',primary*40,36,'H')&255
            trace.append(('dispatch',tag))
            for sector in range(get('event_sector_count')):
                if slot('sectors',sector*40,36,'H')==tag:
                    trace.append(('classify',sector))
                    trace.append(('board_event',-7,sector))
                    if case.get('mutate_event'):
                        set_('pause',index,1,4)
                        set_('speed',index,-1,4)
                        set_('target_index',index,1,4)
        new_pause=s32(get('pause',index,4)-3)
        set_('pause',index,new_pause,4)
        if new_pause<0:
            set_('pause',index,720,4)
            velocity=get('speed',index,4)
            if velocity<0:
                target=s32(get('target_index',index,4)-1)
                set_('target_index',index,target,4)
                if target<0:
                    set_('target_index',index,1,4)
                    set_('speed',index,1,4)
            elif velocity>0:
                target=s32(get('target_index',index,4)+1)
                set_('target_index',index,target,4)
                limit=get('target_count',index,4)
                if target>=limit:
                    set_('target_index',index,s32(limit-2),4)
                    set_('speed',index,-1,4)
    return state,frame,trace


def replay(memory,name,code,case,private=False):
    uc=Uc(UC_ARCH_X86,UC_MODE_32)
    uc.mem_map(0,len(memory))
    uc.mem_write(0,memory)
    lo,hi=PHASES[name]
    address=PRIVATE if private else ENTRY+lo
    uc.mem_write(address,code)
    start,stop=(CALLER,CALLER+5) if private else (address,ENTRY+hi)
    sp=FRAME+4 if private else FRAME
    init,frame=initial(case,memory)
    outcome,expected_frame,want=expected(case,name,init,frame,private)
    for key,value in init.items():
        uc.mem_write(ADDR[key],bytes(value))
    uc.mem_write(FRAME-GUARD,bytes(frame))
    if private:
        uc.mem_write(CALLER,b'\xe8'+pack('<i',address-stop))
        pack_into('<I',expected_frame,GUARD,stop)
    for name_,value in dict(INITIAL,esp=sp).items():
        uc.reg_write(REG[name_],value)
    seen,pending,returns=[],[],[]

    def reg(name_):
        return uc.reg_read(REG[name_])

    def mem(at,kind):
        return unpack_from('<'+kind,uc.mem_read(at,2 if kind=='h' else 4))[0]

    def hook(machine,pc,size,data):
        own_sp=reg('esp')
        if pending and pending[-1][0]==pc:
            _,origin,expected_sp,stays,y_out=pending.pop()
            assert own_sp==expected_sp
            actual={key:reg(key) for key in stays}
            assert actual==stays,(origin,actual,stays)
            if origin=='rotate':
                assert reg('eax')==y_out
                assert s32(reg('ecx'))==mem(y_out,'i')
            returns.append(dict(name=origin,esp=own_sp,gpr=actual))
        eax,ebx,ecx,edx=map(reg,('eax','ebx','ecx','edx'))
        if pc in CB:
            origin=CB[pc]
            y_out=None
            if origin=='rotate':
                y_out=mem(own_sp+12,'I')
                seen.append((origin,s32(eax),s32(edx),s32(ebx),s32(ecx),
                             mem(own_sp+4,'h'),mem(own_sp+8,'I'),y_out))
            elif origin=='dragpoint':
                seen.append((origin,eax,s32(edx),s32(ebx)))
            elif origin=='setsprite':
                seen.append((origin,eax,s32(edx),s32(ebx),s32(ecx)))
            elif origin=='dispatch':
                seen.append((origin,eax))
            keeps={key:reg(key) for key in REG if key not in ('esp','flags',*CLOBBER[origin])}
            pending.append((mem(own_sp,'I'),origin,own_sp+(16 if origin=='rotate' else 4),keeps,y_out))
        elif pc in NESTED:
            kind=NESTED[pc]
            if kind=='updatesector':
                sprite=reg('edi')
                sector=2 if sprite==1 else 1
                seen.append((kind,s32(eax),s32(edx),sector))
                machine.mem_write(ebx,pack('<h',sector))
                if case.get('mutate_sprite') and sprite==1:
                    machine.mem_write(ADDR['player_sprite'],pack('<h',4))
                    machine.mem_write(ADDR['player_angle'],pack('<H',0xbbee))
                    machine.mem_write(ADDR['next_player'],pack('<h',2))
                    machine.mem_write(ADDR['speed'],pack('<i',-1))
                    machine.mem_write(ADDR['group_sectors'],pack('<h',3))
            elif kind=='changespritesect':
                seen.append((kind,eax,edx))
                machine.mem_write(ADDR['sprites']+44*eax+24,pack('<h',edx))
                machine.reg_write(REG['eax'],0)
            elif kind=='classify':
                seen.append((kind,eax))
                machine.reg_write(REG['eax'],1)
            else:
                seen.append((kind,s32(eax),edx))
                if case.get('mutate_event'):
                    machine.mem_write(ADDR['pause'],pack('<i',1))
                    machine.mem_write(ADDR['speed'],pack('<i',-1))
                    machine.mem_write(ADDR['target_index'],pack('<i',1))
                machine.reg_write(REG['eax'],0xa55b1242)
            machine.reg_write(UC_X86_REG_EIP,mem(own_sp,'I'))
            machine.reg_write(REG['esp'],own_sp+4)

    uc.hook_add(UC_HOOK_CODE,hook)
    uc.emu_start(start,stop,count=30000)
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    assert not pending and reg('esp')==sp
    if private:
        assert reg('ebp')==INITIAL['ebp']
    assert seen==want,(case['name'],seen,want)
    actual=bytearray(uc.mem_read(FRAME,FRAME_SIZE+GUARD))
    original_frame=bytes(actual)
    target=expected_frame[GUARD:]
    if name==GROUP:
        # Only the low end-wall word is live in the original grouped phase.
        target[0x1e:0x20]=actual[0x1e:0x20]
    assert actual==target,(case['name'],actual.hex(),target.hex())
    for key,backing in outcome.items():
        assert uc.mem_read(ADDR[key],len(backing))==backing,(case['name'],key)
    if name==GROUP:
        actual[0x1e:0x20]=b'\x00\x00'
    return dict(registers={key:reg(key) for key in REG},callbacks=seen,
                preserved_callbacks=returns,frame=original_frame.hex(),
                effective_frame=actual[4:].hex(),guards={key:checksum(data) for key,data in outcome.items()})


def main(exe,build):
    ref=exe.read_bytes();assert checksum(ref)==TARGET_SHA256
    owner=ref[ENTRY+0x25600:ENTRY+0x25600+3579]
    assert checksum(owner)=='9603ca90099c9605974076a19056f6628559730d91471827db2aad2619b897e7'
    pointers=read_le_fixups(ref)['pointers'];memory=image(ref)
    mixed=bytearray(owner);refs=pointer_range(pointers,ENTRY,len(owner));claimed=set()
    total=data=calls=0
    for module,unit in (('late_sections','blatemov'),('late_fields','blatefld'),
            ('pulse_sections','benvpuls'),('pulse_planes','bplanes'),('pulse_primitives','bpprims'),
            ('moving_fields','bmfields'),('hinge_fields','bhgfield')):
        binder=import_module('bind_board_'+module);obj=(build/(unit+'.obj')).read_bytes()
        binder.verify_context(obj)
        for symbol,a,b,address in binder.SECTIONS:
            if not ENTRY+0x907<=address<ENTRY+0xdf1:continue
            body,fields=binder.bind_section(obj,symbol,address,{})
            at=address-ENTRY
            assert not claimed.intersection(range(at,at+len(body)))
            claimed.update(range(at,at+len(body)))
            assert body==owner[at:at+len(body)]
            verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
            mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
            refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
            refs.update({at+p:v+DATA_BIAS for p,v in fields.items()})
    assert total==1023 and data==82 and mixed==owner and len(refs)==253
    assert refs==pointer_range(pointers,ENTRY,len(owner))
    obj=(build/'blatemov.obj').read_bytes()
    triples=0
    for name,(lo,hi) in PHASES.items():
        actual=load(owner[lo:hi],pointer_range(pointers,ENTRY+lo,hi-lo))
        placed=load(mixed[lo:hi],{p-lo:v for p,v in refs.items() if lo<=p<hi})
        private,fields=bind_leaf_details(obj,name+'_',DATA,address=PRIVATE,functions=FUNCTIONS)
        private=load(private,{at:v+DATA_BIAS for at,v in fields.items()})
        for case in MOTION_CASES[name]:
            pin=replay(memory,name,actual,case)
            after=replay(memory,name,placed,case)
            proposal=replay(memory,name,private,case,private=True)
            assert pin==after
            assert pin['guards']==proposal['guards']
            assert pin['effective_frame']==proposal['effective_frame']
            triples+=1
    assert triples==13
    print('PASS:1023 exact C bytes,82 DATA,4 relative calls;13 original/placed/private phase oracles;real rotation,dragpoint,setsprite,event dispatch with nested stubs')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
