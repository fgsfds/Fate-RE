"""Replay hinge rotation, collision retries and interpolation removal through exact C placements."""
import json
from struct import pack, pack_into, unpack_from

from bind_board_hinge_sections import DATA,FUNCTIONS,PUBLICS
from compare_exe import TARGET_SHA256
from hashlib import sha256
from pathlib import Path
import argparse
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
ENTRY,LO,HI=0x2a56e,0x588,0x907
checksum=lambda b:sha256(b).hexdigest()
from check_start_hook import DS,image
from le_fixups import pointer_range

from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
    UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_EIP,
    UC_X86_REG_ESP,UC_X86_REG_EFLAGS,
)

FRAME,PRIVATE,CALLER=0x3fe100,0x3fe400,0x3fe900
SIZE,GUARD=0x2c,16
U32,U16=0xffffffff,0xffff
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,
         edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,
         ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
INITIAL=dict(eax=0xfedc0123,ebx=0x13578642,ecx=0x5d603616,edx=0xf5112233,
             esi=0x182af9b3,edi=0x2d10a55c,ebp=0x1877b8c9,flags=0x8d7)
ADDR={name.removeprefix('_board_hinge_'):DS+offset for name,offset in DATA.items()}
ADDR.update(seed=DS+0x287e78,sine=DS+0x2300a0,interpolation_count=DS+0x3cf2,
            interpolation_start=DS+0x3cf6,interpolation_pointer=DS+0x2cb6c,
            interpolation_previous=DS+0x1f9fc,interpolation_value=DS+0x1e7fc)
CB={address:name.removeprefix('hinge_').removesuffix('_') for name,address in FUNCTIONS.items()}
CLOBBER={
    'rng':('eax',), 'sound':(), 'rotate':('eax','ebx','ecx','edx'),
    'near_sector':('eax','edx'), 'wall_hit':('eax','ebx','ecx','edx'),
    'register_point':('eax',),
}
CLEANUP={'sound':8,'rotate':12}
CASES=(
    dict(name='negative hinge count',count=-1),
    dict(name='idle interpolation cleanup and wall link reload',speed=0,mutate_idle=True),
    dict(name='angle wrap and repeated original sound calls',angle=2046,speed=1,stop=0,limit=1420),
    dict(name='near-sector rejection and clean descending wall scan',player=0,links=(1,-1, -1),
         player_sectors=(4,3,3),near=False,wall_hit=False,point=1),
    dict(name='first collision reverses at saved angle and plays sound',angle=100,speed=2,
         stop=100,limit=1300,player=0,wall_hit=True,point=1),
    dict(name='first collision reverses into silent limit',angle=123,speed=3,
         stop=800,limit=123,player=0,wall_hit=True,point=0),
    dict(name='adjacent player accepted at a second hinge',count=2,speed=0,second=True,
         player=0,player_sectors=(4,3,3),near=True,wall_hit=False),
    dict(name='blocked hinge exhausts all 256 attempts',angle=0,speed=-1,stop=1640,
         limit=1500,player=0,wall_hit=True,point=0),
)


def load(code,refs):
    data=bytearray(code)
    for offset,target in refs.items():
        pack_into('<I',data,offset,target)
    return bytes(data)


def s32(value):
    return unpack_from('<i',pack('<I',value&U32))[0]


def s16(value):
    return unpack_from('<h',pack('<H',value&U16))[0]


def cell(data,offset,kind):
    return unpack_from('<'+kind,data,offset)[0]


def table(kind,values,size,marker=0x95):
    result=bytearray(bytes([marker])*size)
    if values:
        pack_into('<'+str(len(values))+kind,result,0,*values)
    return result


def initial(case,memory):
    thickness=32
    state=dict(
        walls=bytearray(b'J'*(8*32)),
        count=table('h',(case.get('count',1),),2),
        speed=table('h',(case.get('speed',2),),thickness),
        current=table('h',(case.get('angle',760),),thickness),
        stop=table('h',(case.get('stop',1910),),thickness),
        limit=table('h',(case.get('limit',1460),),thickness),
        sector=table('h',(3,),thickness),
        check_point=table('h',(case.get('point',0),),thickness),
        wall_links=table('h',(1,2,3,4,5),40),
        first_player=table('h',(case.get('player',-1),),2),
        next_player=table('h',case.get('links',(-1,-1,-1)),thickness),
        player_sector=table('h',case.get('player_sectors',(3,3,3)),thickness),
        player_x=table('i',(-410,198,200000),64),
        player_y=table('i',(150,59,30000),64),
        points_x=table('i',(320,-420,150,345,700),64),
        points_y=table('i',(85,140,-170,555,430),64),
        seed=table('I',(0x94aabb12,),4),
        interpolation_count=table('i',(0,),4),
        interpolation_start=table('i',(0,),4),
    )
    if case.get('second'):
        for name,value in (('speed',3),('current',180),('stop',1400),('limit',1500),
                           ('sector',5),('check_point',0)):
            pack_into('<h',state[name],2,value)
        pack_into('<5h',state['wall_links'],10,0,1,3,6,7)
        pack_into('<5i',state['points_x'],32,-880,43,567,-312,555)
        pack_into('<5i',state['points_y'],32,500,280,-921,837,123)
    state['sine']=bytearray(memory[ADDR['sine']:ADDR['sine']+4096])
    # Three transient interpolation entries, followed by a distinct guard.
    walls=ADDR['walls']
    state['interpolation_pointer']=table('I',(walls+64,walls+68,walls+128),20)
    state['interpolation_previous']=table('i',(17,19,27),20)
    state['interpolation_value']=table('i',(22,26,30),20)
    pack_into('<i',state['interpolation_count'],0,3)
    frame=bytearray(b'\xae'*(2*GUARD+SIZE))
    return state,frame


def oracle(case,initial_state,initial_frame):
    state={key:value.copy() for key,value in initial_state.items()}
    frame=initial_frame.copy()
    traces=[]
    frame_writes=[]

    def word(name,index=0):
        return cell(state[name],index*2,'h')

    def long(name,index=0):
        return cell(state[name],index*4,'i')

    def putword(name,value,index=0):
        pack_into('<H',state[name],index*2,value&U16)

    def save(offset,value):
        pack_into('<I',frame,GUARD+offset,value&U32)
        frame_writes.append((offset,4,value&U32))

    def rotate(index):
        last_y=None
        for point in range(1,4):
            wall=word('wall_links',5*index+point)
            dst=ADDR['walls']+wall*32
            pivot_x,pivot_y=long('points_x',8*index),long('points_y',8*index)
            x,y=long('points_x',8*index+point),long('points_y',8*index+point)
            angle=word('current',index)
            dx,dy=s32(x-pivot_x),s32(y-pivot_y)
            cos=word('sine',(angle+512)&2047)
            sin=word('sine',angle&2047)
            nx=s32(pivot_x+((dx*cos-dy*sin)>>14))
            ny=s32(pivot_y+((dy*cos+dx*sin)>>14))
            pack_into('<ii',state['walls'],32*wall,nx,ny)
            last_y=dst+4
            traces.append(('rotate',pivot_x,pivot_y,x,y,angle,dst,last_y))
        return last_y

    def sound(index):
        seed=(0x01a4e86d*cell(state['seed'],0,'I')+1)&U32
        pack_into('<I',state['seed'],0,seed)
        traces.append(('rng',))
        traces.append(('sound',ADDR['stop_sound'],0xf00+((seed>>16)&0x1ff),256,
                       ADDR['points_x']+32*index,ADDR['points_y']+32*index,0))

    def remove(address):
        traces.append(('register_point',address))
        count=long('interpolation_count')
        for i in reversed(range(count)):
            if cell(state['interpolation_pointer'],4*i,'I')==address:
                count-=1
                for key in ('interpolation_pointer','interpolation_previous','interpolation_value'):
                    state[key][4*i:4*i+4]=state[key][4*count:4*count+4]
                pack_into('<i',state['interpolation_count'],0,count)
        if case.get('mutate_idle') and address==ADDR['walls']+64:
            putword('wall_links',6,1)

    for index in range(word('count')):
        if word('speed',index)!=0:
            original_angle=word('current',index)
            save(0x20,((index*2)&0xffff0000)|(original_angle&U16))
            save(0xc,0)
            for step in range(12):
                angle=(word('current',index)+word('speed',index))&2047
                putword('current',angle,index)
                if angle==word('stop',index):
                    sound(index)
                    putword('speed',0,index)
                if word('current',index)==word('limit',index):
                    putword('speed',0,index)
                save(0xc,step+1)

            last_y=rotate(index)
            if word('speed',index)!=0:
                player=word('first_player')
                save(0x24,(last_y & 0xffff0000)|(player&U16))
                while player>=0:
                    owner,active=word('sector',index),word('player_sector',player)
                    check=owner==active
                    if not check:
                        traces.append(('near_sector',active,owner))
                        check=case.get('near',False)
                    if check:
                        retries=256
                        save(0x14,retries)
                        while retries>0:
                            save(0x10,1)
                            first=int(word('check_point',index)>0)
                            for p in range(first+3,first-1,-1):
                                wall=word('wall_links',5*index+p)
                                traces.append(('wall_hit',long('player_x',player),long('player_y',player),wall,128))
                                if case.get('wall_hit',False):
                                    save(0x10,0)
                                    break
                            else:
                                break
                            if retries==256:
                                putword('speed',-word('speed',index),index)
                                angle=original_angle
                            else:
                                angle=(word('current',index)-word('speed',index))&2047
                            putword('current',angle,index)
                            rotate(index)
                            angle=word('current',index)
                            if angle==word('stop',index):
                                sound(index)
                                putword('speed',0,index)
                                break
                            if angle==word('limit',index):
                                putword('speed',0,index)
                                break
                            retries-=1
                            save(0x14,retries)
                    player=word('next_player',player)
                    save(0x24,player&U16)
        if word('speed',index)==0:
            save(0xc,1)
            for point in range(1,4):
                wall=word('wall_links',5*index+point)
                remove(ADDR['walls']+wall*32)
                wall=word('wall_links',5*index+point)
                remove(ADDR['walls']+wall*32+4)
                save(0xc,point+1)
    return state,frame,traces,frame_writes


def run(memory,code,case,private=False):
    machine=Uc(UC_ARCH_X86,UC_MODE_32)
    machine.mem_map(0,len(memory))
    machine.mem_write(0,memory)
    code_at=PRIVATE if private else ENTRY+LO
    machine.mem_write(code_at,code)
    start,stop=(CALLER,CALLER+5) if private else (code_at,ENTRY+HI)
    original_sp=FRAME+4 if private else FRAME
    state,frame=initial(case,memory)
    expected,frame_end,traces,writes=oracle(case,state,frame)
    for name,backing in state.items():
        machine.mem_write(ADDR[name],bytes(backing))
    machine.mem_write(FRAME-GUARD,bytes(frame))
    if private:
        assert code[:4]==b'\x55\x83\xec\x10' and code[-5:]==b'\x83\xc4\x10\x5d\xc3'
        machine.mem_write(CALLER,b'\xe8'+pack('<i',code_at-stop))
        pack_into('<I',frame_end,GUARD,stop)
    for name,value in dict(INITIAL,esp=original_sp).items():
        machine.reg_write(REG[name],value)
    pending,events,returns,frame_writes=[],[],[],[]
    counts={name:0 for name in CB.values()}

    def read(reg):
        return machine.reg_read(REG[reg])

    def word(address):
        return cell(machine.mem_read(address,4),0,'I')

    def hook(uc,address,size,data):
        sp=read('esp')
        if pending and address==pending[-1][0]:
            _,name,expected_sp,kept,expected_result=pending.pop()
            assert sp==expected_sp,(name,sp,expected_sp)
            after={reg:read(reg) for reg in kept}
            assert after==kept,(name,after,kept)
            if expected_result is not None:
                assert read('eax')==expected_result
            returns.append(dict(callback=name,esp=sp,kept=after,eax=read('eax')))
        name=CB.get(address)
        if name is None:
            return
        counts[name]+=1
        resume=word(sp)
        return_sp=sp+4+CLEANUP.get(name,0)
        saved={reg:read(reg) for reg in REG if reg not in ('esp','flags',*CLOBBER[name])}
        if name=='sound':
            saved['flags']=read('flags')
        expected_result=word(sp+12) if name=='rotate' else None
        pending.append((resume,name,return_sp,saved,expected_result))
        eax,edx,ebx,ecx=map(read,('eax','edx','ebx','ecx'))
        if name=='rotate':
            events.append((name,s32(eax),s32(edx),s32(ebx),s32(ecx),
                           s16(word(sp+4)),word(sp+8),word(sp+12)))
        elif name=='sound':
            events.append((name,eax,edx,ebx,ecx,word(sp+4),word(sp+8)))
        elif name=='rng':
            events.append((name,))
        elif name=='register_point':
            events.append((name,eax))
            if case.get('mutate_idle') and eax==ADDR['walls']+64:
                uc.mem_write(ADDR['wall_links']+2,pack('<h',6))
        elif name=='near_sector':
            events.append((name,eax,edx))
            uc.reg_write(UC_X86_REG_EAX,int(case.get('near',False)))
            uc.reg_write(UC_X86_REG_EDX,0x0faa0192)
        elif name=='wall_hit':
            events.append((name,s32(eax),s32(edx),ebx,ecx))
            uc.reg_write(UC_X86_REG_EAX,int(case.get('wall_hit',False)))
            uc.reg_write(UC_X86_REG_EBX,0xfabb0018)
            uc.reg_write(UC_X86_REG_ECX,0x6418abd2)
            uc.reg_write(UC_X86_REG_EDX,0x4cc02239)
        if name in ('near_sector','wall_hit'):
            uc.reg_write(UC_X86_REG_ESP,return_sp)
            uc.reg_write(UC_X86_REG_EIP,resume)

    def frame_write(uc,access,address,size,value,data):
        if FRAME+4<=address<FRAME+SIZE:
            frame_writes.append((address-FRAME,size,value))

    machine.hook_add(UC_HOOK_CODE,hook)
    machine.hook_add(UC_HOOK_MEM_WRITE,frame_write)
    machine.emu_start(start,stop,count=200000)
    assert machine.reg_read(UC_X86_REG_EIP)==stop
    assert not pending and read('esp')==original_sp
    if private:
        assert read('ebp')==INITIAL['ebp']
    assert len(events)==len(traces),(case['name'],len(events),len(traces),counts)
    assert events==traces,next(((i,a,b) for i,(a,b) in enumerate(zip(events,traces)) if a!=b),None)
    assert frame_writes==writes,(case['name'],frame_writes[:24],writes[:24])
    assert machine.mem_read(FRAME,SIZE+GUARD)==frame_end[GUARD:]
    for name,backing in expected.items():
        assert machine.mem_read(ADDR[name],len(backing))==backing,(case['name'],name)
    return dict(registers={reg:read(reg) for reg in REG},counts=counts,
                callback_trace_sha256=checksum(json.dumps(events).encode()),
                callback_edges=events[:16]+events[-6:],callback_returns_sha256=checksum(json.dumps(returns).encode()),
                frame_writes_sha256=checksum(json.dumps(frame_writes).encode()),frame_writes=len(frame_writes),
                frame=bytes(frame_end[GUARD+4:]).hex(),
                guards={name:checksum(value) for name,value in expected.items()})



def main(exe,obj_path,field_path,shared_path):
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+0x25600:ENTRY+0x25600+3579]
    assert checksum(owner)=='9603ca90099c9605974076a19056f6628559730d91471827db2aad2619b897e7'
    from le_fixups import read_le_fixups
    from importlib import import_module
    pointers=read_le_fixups(reference)['pointers']
    original_code=load(owner[LO:HI],pointer_range(pointers,ENTRY+LO,HI-LO))
    mixed=bytearray(owner[LO:HI]);placed_refs=pointer_range(pointers,ENTRY+LO,HI-LO);total=0
    for module,path in (('bind_board_hinge_sections',obj_path),('bind_board_hinge_fields',field_path),
                        ('bind_board_moving_fields',shared_path)):
        binder=import_module(module);obj=path.read_bytes();binder.verify_context(obj)
        for symbol,a,b,address in binder.SECTIONS:
            if not ENTRY+LO<=address<ENTRY+HI:continue
            code,refs=binder.bind_section(obj,symbol,address,{})
            assert code==owner[address-ENTRY:address-ENTRY+len(code)]
            verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
            at=address-ENTRY-LO;total+=len(code);mixed[at:at+len(code)]=code
            placed_refs={offset:value for offset,value in placed_refs.items() if not at<=offset<at+len(code)}
            placed_refs.update({at+offset:target+0x80000 for offset,target in refs.items()})
    assert total==668
    placed=load(mixed,placed_refs);assert placed==original_code
    private,refs=bind_leaf_details(obj_path.read_bytes(),PUBLICS[0],DATA,address=PRIVATE,functions=FUNCTIONS)
    private=load(private,{at:target+0x80000 for at,target in refs.items()})
    assert len(private)==997 and private[:4]==b'\x55\x83\xec\x10' and private[-5:]==b'\x83\xc4\x10\x5d\xc3'
    memory=image(reference)
    for case in CASES:
        pin=run(memory,original_code,case)
        mixed_run=run(memory,placed,case)
        new=run(memory,private,case,private=True)
        assert pin==mixed_run
        for key in ('counts','frame','frame_writes','frame_writes_sha256','guards','callback_trace_sha256'):
            assert pin[key]==new[key],(case['name'],key)
    print('PASS:668 exact C bytes,44 DATA,10relative calls;8 original/placed/private hinge oracles including256 retries;near-sector and wall-hit stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    parser.add_argument('--fields',type=Path,required=True);parser.add_argument('--shared',type=Path,required=True)
    args=parser.parse_args();main(args.exe,args.obj,args.fields,args.shared)
