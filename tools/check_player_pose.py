"""Independent pose oracle; real RNG/RET-8 sound; setsprite/status ABI stubs."""
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
import argparse
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
from check_player_entry import load
import check_player_entry as entry
import check_player_z as zmodel
import bind_player_pose_sections as binder
import bind_player_pose_fields as new_fields
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_start_hook import DS,image
from verify_c_leaf import TARGET_SHA256
ENTRY,END,PRIVATE,FRAME=0x2bbee,0x2bdd8,0x3fc000,0x3fe100
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
ADDR={k:DS+v for k,v in dict(x=0x5ad9c,y=0x5ad5c,z=0x5ad1c,velocity=0x62f4c,sector=0x5acfc,sectors=0x27c3a0,range=0x770a4,mode=0x62f1c,view=0x5ae1c,mapping=0x62f2c,angles=0x6308c,status=0x6319c,sprites=0x2040a0,count=0x289154).items()};ADDR['seed']=0x307e78
def s32(v):return (v+2**31)%2**32-2**31
def s16(v):return (v+32768)%65536-32768
def r32(t,n,p):return unpack_from('<i',t[n],4*p)[0]
def w32(t,n,p,v):pack_into('<I',t[n],4*p,v&0xffffffff)
def w16(t,n,p,v):pack_into('<H',t[n],2*p,v&65535)
def state(case,scene=None):
    p=case.get('player',0);sector=case.get('sector',2)
    assert 0<=p<16 and 0<=sector<8
    arrays={n:bytearray(pack('<16i',*range(16))) for n in ('x','y','z','velocity','view','status')}
    arrays.update({n:bytearray(pack('<16h',*([1]*16))) for n in ('sector','mapping','angles')})
    arrays.update(mode=bytearray(b'\x11'*16),sectors=bytearray(b'\x79'*(40*8)),range=bytearray(pack('<5i',case.get('ceiling_z',0),100000,0,0xc000,case.get('ceiling_hit',40000))),sprites=bytearray(b'\x63'*(44*8)),count=bytearray(pack('<h',case.get('count',6))),seed=bytearray(pack('<I',0xa5a51234)))
    if scene is not None:
        # Keep the full interaction geometry and sector tags.
        arrays.update({k:bytearray(scene[k]) for k in ('sprites','sectors')})
    for n,v in dict(x=10000,y=-5000,z=20000,velocity=81,view=100,status=100).items():w32(arrays,n,p,case.get(n,v))
    arrays['mode'][p]=case.get('mode',0);w16(arrays,'mapping',p,case.get('initial_mapping',1));w16(arrays,'sector',p,sector);w16(arrays,'angles',p,case.get('angle',123))
    pack_into('<i',arrays['sectors'],40*sector+8,case.get('floor',50000))
    expected,calls=apply_pose(case,arrays)
    buttons=case.get('buttons',0)
    frame=bytearray(b'\x67'*28);pack_into('<I',frame,24,0xa57c0000|buttons);ef=bytearray(frame);pack_into('<I',ef,12,p)
    initial=dict(eax=0x8a9b1035,ebx=0x9bac2461,ecx=0x7ab63957,edx=0xa5c90018,esi=0xa5510000|p,edi=0xdab10536,ebp=0x7fac1982,esp=FRAME,flags=0x8d7)
    return initial,arrays,expected,frame,ef,calls

def apply_pose(case,arrays):
    p=case.get('player',0)
    sector=unpack_from('<h',arrays['sector'],2*p)[0]
    expected={n:bytearray(v) for n,v in arrays.items()};calls=[]
    z=r32(expected,'z',p)
    limit=s32(unpack_from('<i',arrays['range'],16)[0]-1024)
    if limit<z:z=limit;w32(expected,'velocity',p,0)
    limit=s32(unpack_from('<i',arrays['range'])[0]+1024)
    if limit>z:z=limit;w32(expected,'velocity',p,0)
    limit=s32(unpack_from('<i',arrays['sectors'],40*sector+8)[0]-1024)
    if limit<z:z=limit
    w32(expected,'z',p,z)
    view=r32(expected,'view',p);buttons=case.get('buttons',0)
    if case.get('mode',0)!=3:
        if buttons&0x20 and view>48:view=s32(view-(view>>4))
        if buttons&0x10 and view<4096:view=s32(view+(view>>4))
    w32(expected,'view',p,view)
    calls.append(('setsprite',case.get('initial_mapping',1),r32(expected,'x',p),r32(expected,'y',p),s32(z+8192)))
    mutate=case.get('mutate',True)
    if mutate:w16(expected,'mapping',p,case.get('after_mapping',3));w16(expected,'angles',p,case.get('after_angle',1777))
    w16(expected,'sector',p,case.get('after_sector',sector))
    w32(expected,'status',p,case.get('after_status',case.get('status',100)))
    pack_into('<h',expected['count'],0,case.get('after_count',case.get('count',6)))
    for at,n,default in ((0,'after_ceiling_z',case.get('ceiling_z',0)),(16,'after_ceiling_hit',case.get('ceiling_hit',40000))):pack_into('<i',expected['range'],at,case.get(n,default))
    sprite=unpack_from('<h',expected['mapping'],2*p)[0];assert 0<=sprite<8
    expected['sprites'][44*sprite+28:44*sprite+30]=expected['angles'][2*p:2*p+2]
    status=r32(expected,'status',p);after_sector=case.get('after_sector',sector);count=case.get('after_count',case.get('count',6))
    damage=status>=0 and (after_sector<0 or after_sector>=count or s32(unpack_from('<i',expected['range'])[0]+2048)>unpack_from('<i',expected['range'],16)[0])
    if damage:
        seed=(unpack_from('<I',expected['seed'])[0]*27584621+1)&0xffffffff;pack_into('<I',expected['seed'],0,seed)
        calls.extend([('rng',),('sound',DS+0x552,4032+((seed>>16)&127),64,ADDR['x']+4*p,ADDR['y']+4*p,1),('status',p,-3)])
        w32(expected,'status',p,case.get('damage_status',73))
    return expected,calls


def make_callbacks(case):
    pending=None;traces=[]
    def handler(machine,pc,seen):
        nonlocal pending
        if pending is not None and pc==pending['return']:
            current={n:machine.reg_read(r) for n,r in REG.items()}
            expected=dict(pending['registers'],esp=pending['registers']['esp']+12)
            assert current==expected,('RET8 preservation',case,current,expected)
            assert bytes(machine.mem_read(pending['registers']['esp'],12))==pending['stack']
            pending['verified']=True;pending=None
        if pc not in (0x562e5,0x34f76,0x506f6,0x29317):return False
        def reg(n):return machine.reg_read(REG[n])
        def word(at):return unpack_from("<I",machine.mem_read(at,4))[0]
        p=case.get('player',0);sp=reg('esp')
        if pc==0x562e5:seen.append(('rng',))
        elif pc==0x34f76:
            assert pending is None
            seen.append(('sound',reg('eax'),reg('edx'),reg('ebx'),reg('ecx'),word(sp+4),word(sp+8)))
            pending=dict(return_address=word(sp),registers={n:reg(n) for n in REG},stack=bytes(machine.mem_read(sp,12)))
            pending['return']=pending.pop('return_address');traces.append(pending)
        elif pc in (0x506f6,0x29317):
            resume=word(sp)
            if pc==0x506f6:
                seen.append(('setsprite',s16(reg('eax')),*[s32(reg(n)) for n in ('edx','ebx','ecx')]))
                if case.get('mutate',True):
                    machine.mem_write(ADDR['mapping']+2*p,pack('<h',case.get('after_mapping',3)));machine.mem_write(ADDR['angles']+2*p,pack('<h',case.get('after_angle',1777)))
                machine.mem_write(ADDR['sector']+2*p,pack('<h',case.get('after_sector',case.get('sector',2))))
                machine.mem_write(ADDR['status']+4*p,pack('<i',case.get('after_status',case.get('status',100))))
                machine.mem_write(ADDR['count'],pack('<h',case.get('after_count',case.get('count',6))))
                for at,n,default in ((0,'after_ceiling_z',case.get('ceiling_z',0)),(16,'after_ceiling_hit',case.get('ceiling_hit',40000))):machine.mem_write(ADDR['range']+at,pack('<i',case.get(n,default)))
                clobbers=dict(eax=0xfeedc003,ebx=0x9aaa18cb,ecx=0x8c1532a1,edx=0x91426532)
            else:
                seen.append(('status',s16(reg('eax')),s16(reg('edx'))));machine.mem_write(ADDR['status']+4*p,pack('<i',case.get('damage_status',73)))
                clobbers=dict(eax=1,edx=0x91426532)
            for n,v in dict(clobbers,esp=sp+4,flags=0x846).items():machine.reg_write(REG[n],v)
            machine.reg_write(UC_X86_REG_EIP,resume)
        return True
    handler.sound_traces=traces
    return handler

def replay(memory,code,case,private=False):
    initial,arrays,expected,frame,ef,wanted=state(case)
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory));uc.mem_write(PRIVATE if private else ENTRY,code)
    if private:
        private_frame=bytearray(b'\x67'*36);pack_into('<I',private_frame,12,initial['esi']);pack_into('<I',private_frame,28,0xa57c0000|case.get('buttons',0));uc.mem_write(FRAME,bytes(private_frame)+b'\x93'*48)
    else:uc.mem_write(FRAME,bytes(frame)+b'\x93'*48)
    for n,v in arrays.items():uc.mem_write(ADDR[n],bytes(v))
    for n,v in initial.items():uc.reg_write(REG[n],v)
    seen=[]
    def reg(n):return uc.reg_read(REG[n])
    def word(at):return unpack_from('<I',uc.mem_read(at,4))[0]
    service=make_callbacks(case)
    def hook(machine,pc,size,data):service(machine,pc,seen)
    uc.hook_add(UC_HOOK_CODE,hook);start,stop=(PRIVATE+0x948,PRIVATE+0xb75) if private else (ENTRY,END)
    uc.emu_start(start,stop,count=500)
    assert uc.reg_read(UC_X86_REG_EIP)==stop and reg('esp')==FRAME,case
    assert seen==wanted,(case,seen,wanted)
    if not private:assert bytes(uc.mem_read(FRAME,76))==bytes(ef)+b'\x93'*48,(case,'frame')
    else:assert bytes(uc.mem_read(FRAME+36,48))==b'\x93'*48,(case,'private saved frame guard')
    assert all(t.get('verified') for t in service.sound_traces),case
    for n,v in expected.items():assert bytes(uc.mem_read(ADDR[n],len(v)))==bytes(v),(case,n)
    return dict(sound_returns=[t['return'] for t in service.sound_traces],registers={n:reg(n) for n in REG},calls=seen,frame=bytes(uc.mem_read(FRAME,28)).hex(),tables={n:sha256(bytes(uc.mem_read(ADDR[n],len(v)))).hexdigest() for n,v in arrays.items()})
def cases():
    out=[]
    for p in (0,15):
        for z,floor,cz,ch in ((38976,50000,0,40000),(38977,50000,0,40000),(1024,50000,0,40000),(1023,50000,0,40000),(20000,20000,0,40000),(2147483647,-2147483648,2147483647,-2147483648)):
            out.append(dict(player=p,z=z,floor=floor,ceiling_z=cz,ceiling_hit=ch))
    for mode in (0,3):
        for buttons in (0,0x10,0x20,0x30,0xffff):
            for view in (-2147483648,-1,0,48,49,4095,4096,2147483647):
                out.append(dict(player=len(out)%16,mode=mode,buttons=buttons,view=view))
    for sector in (-32768,-1,0,5,6,32767):out.append(dict(player=15,after_sector=sector))
    for more in (dict(after_status=-1,after_sector=-1),dict(after_count=0),dict(after_ceiling_z=40000),dict(after_ceiling_z=0,after_ceiling_hit=2048),dict(after_ceiling_z=0,after_ceiling_hit=2047),dict(after_ceiling_z=2147483647,after_ceiling_hit=-2147481601),dict(mutate=False),dict(after_mapping=7,after_angle=-32768)):
        out.append(dict(dict(player=15),**more))
    return out
def prepare_full(case,memory):
    initial,arrays,frame,expected,expected_frame,calls=zmodel.full_state(case,memory)
    p=case.get('player',0);sector=unpack_from('<h',expected['sectors'],2*p)[0]
    phase=dict(case,sector=sector,x=r32(expected,'x',p),y=r32(expected,'y',p),z=r32(expected,'z',p),
        velocity=r32(expected,'velocity',p),status=r32(expected,'status',p),
        angle=unpack_from('<h',expected['angles'],2*p)[0],initial_mapping=unpack_from('<h',expected['mapping'],2*p)[0],
        ceiling_z=unpack_from('<i',expected['range_state'],16)[0],
        ceiling_hit=unpack_from('<i',expected['range_state'],32)[0],
        floor=unpack_from('<i',expected['sector_records'],40*sector+8)[0])
    _,before,after,_,_,tail=state(phase)
    for key in ('mode','view','count'):
        arrays[key]=before[key];expected[key]=after[key]
    for key in ('z','velocity','status'):
        expected[key][4*p:4*p+4]=after[key][4*p:4*p+4]
    for old,key in (('sectors','sector'),('mapping','mapping'),('angles','angles')):
        expected[old][2*p:2*p+2]=after[key][2*p:2*p+2]
    target=unpack_from('<h',after['mapping'],2*p)[0]
    expected['sprites'][44*target+28:44*target+30]=after['sprites'][44*target+28:44*target+30]
    expected['range_state'][16:20]=after['range'][:4]
    expected['range_state'][32:36]=after['range'][16:20]
    expected['seed']=after['seed']
    pack_into('<I',expected_frame,12,p)
    return (initial,arrays,frame,expected,expected_frame,calls+tail),phase

def full_state(case,memory):return prepare_full(case,memory)[0]

def full_prefix_checks(ref,memory,blob):
    pointers=read_le_fixups(ref)['pointers']
    private,fields=bind_leaf_details(blob,'update_player_pose_',binder.DATA,address=entry.PRIVATE,functions=binder.FUNCTIONS)
    assert entry.PRIVATE+len(private)<entry.FRAME-256
    private=load(private,{at:v+DS for at,v in fields.items()})
    original=load(ref[entry.ENTRY+0x25600:END+0x25600],pointer_range(pointers,entry.ENTRY,END-entry.ENTRY))
    addresses={**zmodel.vertical.FULL_ADDR,'mode':ADDR['mode'],'view':ADDR['view'],'count':ADDR['count']}
    tests=[dict(c,name=c['name']+'; pose callback',sector_after_push=max(0,c.get('sector_after_push',3)),
        mouse=-5 if n%2 else 32767,buttons=c.get('buttons',0)|0x133,cooldown=201 if n%2 else 199,clock=200,
        view=4096 if n%2 else -2147483648,mode=3 if n%3==0 else 0,
        after_sector=-1 if n%3==1 else 2,after_status=-1 if n%4==1 else 100)
        for n,c in enumerate(entry.CASES)]
    for case in tests:
        phase=prepare_full(case,memory)[1]
        before=entry.replay(memory,original,case,state_factory=full_state,end=END,addresses=addresses,callback_handler=make_callbacks(phase))
        after=entry.replay(memory,private,case,True,state_factory=full_state,end=END,addresses=addresses,callback_handler=make_callbacks(phase))
        assert before['calls']==after['calls'] and before['tables']==after['tables']
    return len(tests)

def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner_start,owner_size=0x2b3ed,4176
    owner=ref[owner_start+0x25600:owner_start+0x25600+owner_size]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'ppose.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(ref)['pointers'];refs=pointer_range(pointers,owner_start,owner_size)
    mixed=bytearray(owner);claimed=set();total=data=calls=0
    for module,unit in ((binder,'ppose'),(new_fields,'pposfld')):
        obj=(build/(unit+'.obj')).read_bytes();module.verify_context(obj)
        for symbol,a,b,address in module.SECTIONS:
            body,fields=module.bind_section(obj,symbol,address,{})
            at=address-owner_start
            assert not claimed.intersection(range(at,at+len(body)))
            claimed.update(range(at,at+len(body)));assert body==owner[at:at+len(body)]
            verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
            mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
            calls+=sum(relative for site,_,relative,_ in module.MODEL['fixups'] if a<=site<b)
            refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
            refs.update({at+p:v+DS for p,v in fields.items()})
    assert (total,data,calls)==(470,35,6) and mixed==owner
    assert refs==pointer_range(pointers,owner_start,owner_size) and len(refs)==305
    memory=image(ref)
    original=load(owner[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    placed=load(mixed[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    private,fields=bind_leaf_details(blob,'update_player_pose_',binder.DATA,address=PRIVATE,functions=binder.FUNCTIONS)
    assert len(private)==2943
    assert private[:9]==bytes.fromhex('53515256575583ec24')
    assert private[-10:]==bytes.fromhex('83c4245d5f5e5a595bc3')
    private=load(private,{at:v+DS for at,v in fields.items()})
    for case in cases():
        before=replay(memory,original,case);after=replay(memory,placed,case);proposal=replay(memory,private,case,True)
        assert before==after
        assert before['tables']==proposal['tables'] and before['calls']==proposal['calls']
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    ops=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(original,ENTRY));variants=[]
    ins=next(i for i in ops if i.mnemonic=='cmp' and i.op_str=='edx, 3')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=4
    variants.append((bad,dict(mode=3,buttons=0x30,view=100)))
    ins=next(i for i in ops if i.mnemonic=='sar' and i.op_str=='edx, 4')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=3
    variants.append((bad,dict(buttons=0x30,view=4096)))
    sprite_call=next(i.address for i in ops if i.mnemonic=='call' and i.op_str=='0x506f6')
    ins=next(i for i in ops if i.address>sprite_call and i.mnemonic=='movsx' and i.op_str=='eax, word ptr [edi + '+hex(ADDR['mapping'])+']')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-4:ins.address-ENTRY+ins.size]=pack('<I',ADDR['mapping']+2)
    variants.append((bad,dict(player=0,after_mapping=3,after_angle=1777)))
    ins=next(i for i in ops if i.mnemonic=='jl' and i.op_str==hex(END))
    bad=bytearray(original);bad[ins.address-ENTRY+1]^=1
    variants.append((bad,dict(after_status=100,after_sector=-1)))
    ins=next(i for i in ops if i.mnemonic=='sub' and i.op_str=='edx, 0x400')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-4]=1
    variants.append((bad,dict(z=38977)))
    for variant,(bad,case) in enumerate(variants):
        try:replay(memory,bytes(bad),case)
        except AssertionError:pass
        else:raise AssertionError('Pose oracle accepted mutation '+str(variant))
    # Both real sound call sites must agree with the merged private call.
    assert ref[0x34f76+0x25600:0x34f76+0x25600+3]==bytes.fromhex('c20800')
    for player in (0,15):
        for sector,address in ((-1,0x2bd7f),(2,0x2bdca)):
            case=dict(player=player,after_sector=sector,after_status=100,after_count=6,
                      after_ceiling_z=0,after_ceiling_hit=2047)
            before=replay(memory,original,case);after=replay(memory,placed,case);proposal=replay(memory,private,case,True)
            assert before==after and before['sound_returns']==[address]
            assert proposal['sound_returns']==[PRIVATE+0xb66]
            assert before['calls']==proposal['calls'] and before['tables']==proposal['tables']
    assert full_prefix_checks(ref,memory,blob)==22
    print('PASS:470 C bytes,35 DATA,6 calls;106 original/placed/private phase triples;22 whole-private CALL/RET pairs;4 original/placed/private sound-arm triples with exact RET8 returns/GPR/flags/stack;5 mutations;actual RNG/RET8 sound;setsprite/status ABI stubs')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
