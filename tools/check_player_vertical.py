"""Independent vertical phase oracle; real RNG/RET-8 sound, clipmove stub."""
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
import argparse
import check_player_entry as entry
import check_player_mouse as mouse
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
from check_player_entry import load
import bind_player_vertical_sections as binder
import bind_player_vertical_target_fields as target_fields
import bind_player_vertical_input_fields as input_fields
import bind_player_vertical_water_fields as water_fields
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_start_hook import DS,image
from verify_c_leaf import TARGET_SHA256
ENTRY,END,FRAME=0x2b86d,0x2bb06,0x3fe100
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
ADDR={k:DS+v for k,v in dict(hit_timer=0x6f89c,sector=0x5acfc,sectors=0x27c3a0,range=0x770a4,z=0x5ad1c,status=0x6319c,cooldown=0x62edc,velocity=0x62f4c,water_timer=0x1ba64,clock=0x770b8,x=0x5ad9c,y=0x5ad5c).items()}
ADDR['seed']=0x307e78
def s32(v):return (v+2**31)%2**32-2**31
def s16(v):return (v+32768)%65536-32768
def r32(t,n,p):return unpack_from('<i',t[n],4*p)[0]
def w32(t,n,p,v):pack_into('<I',t[n],4*p,v&0xffffffff)
def r16(t,n,p):return unpack_from('<h',t[n],2*p)[0]
def w16(t,n,p,v):pack_into('<H',t[n],2*p,v&65535)
def state(case):
    p=case.get('player',0)
    arrays={n:bytearray(pack('<16i',*range(16))) for n in ('z','status','cooldown','velocity','x','y')}
    arrays.update({n:bytearray(pack('<16h',*range(16))) for n in ('hit_timer','sector','water_timer')})
    arrays.update(sectors=bytearray(b'\x53'*(8*40)),range=bytearray(pack('<5i',case.get('ceiling_z',-16000),100000,0,case.get('floor_hit',0xc000),case.get('ceiling_hit',40000))),clock=bytearray(pack('<i',case.get('clock',200))),seed=bytearray(pack('<I',case.get('seed',0xa5a51234))))
    for n,v in dict(z=45000,status=0,cooldown=100,velocity=300).items():w32(arrays,n,p,case.get(n,v))
    for n,v in dict(hit_timer=0,sector=2,water_timer=3).items():w16(arrays,n,p,case.get(n,v))
    pack_into('<h',arrays['sectors'],40*r16(arrays,'sector',p)+34,case.get('tag',0))
    frame=bytearray(b'\x67'*28);pack_into('<I',frame,24,0xa57c0000|case.get('buttons',0))
    expected,ef,calls=apply_vertical(case,arrays,frame)
    initial=dict(eax=0x8a9b1035,ebx=0x9bac2461,ecx=0x7ab63957,edx=0xa5c90018,esi=0xa5510000|p,edi=0xdab10536,ebp=0x7fac1982,esp=FRAME,flags=0x8d7)
    return initial,arrays,expected,frame,ef,calls

def apply_vertical(case,arrays,frame):
    p=case.get('player',0)
    tag=unpack_from('<h',arrays['sectors'],40*r16(arrays,'sector',p)+34)[0]
    expected={k:bytearray(v) for k,v in arrays.items()};ef=bytearray(frame);calls=[]
    ceiling=unpack_from('<i',expected['range'],16)[0]
    floor_hit=unpack_from('<I',expected['range'],12)[0]
    target=s32(ceiling-0x2400+(r16(expected,'hit_timer',p)<<8))
    if tag==4 and floor_hit&0xc000!=0xc000:
        target=s32(ceiling-0x800)
        if s32(ceiling-0xa00)<=r32(expected,'z',p):
            calls.append(('clip',ADDR['x']+4*p,ADDR['y']+4*p,ADDR['z']+4*p,ADDR['sector']+2*p,-49152,-49152,128,1024,1024,0))
            pack_into('<I',ef,16,ADDR['sector']+2*p)
            w32(expected,'z',p,case.get('after_z',46000))
            w16(expected,'sector',p,case.get('after_sector',3))
            if 'after_timer' in case:w16(expected,'water_timer',p,case['after_timer'])
            if 'after_clock' in case:pack_into('<i',expected['clock'],0,case['after_clock'])
            timer=r16(expected,'water_timer',p)
            if timer>=0:
                w16(expected,'water_timer',p,timer-3)
                while r16(expected,'water_timer',p)<0:
                    w16(expected,'water_timer',p,r16(expected,'water_timer',p)+120)
                    seed=(unpack_from('<I',expected['seed'])[0]*27584621+1)&0xffffffff
                    pack_into('<I',expected['seed'],0,seed)
                    calls.append(('rng',))
                    calls.append(('sound',DS+0x548,4032+((seed>>16)&127),256,ADDR['x']+4*p,ADDR['y']+4*p,1))
    ceil_z=unpack_from('<i',expected['range'])[0]
    if target<s32(ceil_z+4096):target=s32(ceil_z+ceiling)>>1
    buttons=unpack_from('<H',frame,24)[0];clock=unpack_from('<i',expected['clock'])[0]
    if r32(expected,'status',p)>=0:
        if buttons&1:
            if r32(expected,'cooldown',p)<=clock:
                if s32(ceiling-0x2400)<=r32(expected,'z',p):
                    target=s32(target-0x2000)
                    if buttons&256:target=s32(target-0x2000)
            else:
                w32(expected,'velocity',p,r32(expected,'velocity',p)-192)
                if buttons&256:w32(expected,'velocity',p,r32(expected,'velocity',p)-192)
        if buttons&2:
            if r32(expected,'cooldown',p)<=clock:
                target=s32(target+3072)
                if buttons&256:target=s32(target+3072)
            else:
                w32(expected,'velocity',p,r32(expected,'velocity',p)+192)
                if buttons&256:w32(expected,'velocity',p,r32(expected,'velocity',p)+192)
    if clock>=r32(expected,'cooldown',p):
        if target>r32(expected,'z',p):w32(expected,'velocity',p,r32(expected,'velocity',p)+96)
        else:w32(expected,'velocity',p,s32((target-r32(expected,'z',p))*3)>>5)
    else:
        velocity=r32(expected,'velocity',p)
        velocity=s32(velocity-(velocity>>2))
        w32(expected,'velocity',p,velocity-int(velocity>0)+int(velocity<0))
    return expected,ef,calls


def clip_callback(machine,case,seen):
    def reg(n):return machine.reg_read(REG[n])
    def word(at):return unpack_from('<I',machine.mem_read(at,4))[0]
    sp=reg('esp');p=case.get('player',0);resume=word(sp)
    seen.append(('clip',*[reg(n) for n in ('eax','edx','ebx','ecx')],*[s32(word(sp+4+4*i)) for i in range(6)]))
    machine.mem_write(ADDR['z']+4*p,pack('<i',case.get('after_z',46000)))
    machine.mem_write(ADDR['sector']+2*p,pack('<h',case.get('after_sector',3)))
    if 'after_timer' in case:machine.mem_write(ADDR['water_timer']+2*p,pack('<h',case['after_timer']))
    if 'after_clock' in case:machine.mem_write(ADDR['clock'],pack('<i',case['after_clock']))
    for n,v in dict(eax=0xfeedc003,ebx=0x9aaa18cb,ecx=0x8c1532a1,edx=0x91426532,flags=0x846,esp=sp+28).items():machine.reg_write(REG[n],v)
    machine.reg_write(UC_X86_REG_EIP,resume)

def replay(memory,code,case,private=False):
    initial,arrays,expected,frame,ef,wanted=state(case)
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory));uc.mem_write(0x3fc000 if private else ENTRY,code)
    uc.mem_write(FRAME,bytes(frame)+b'\x93'*48)
    if private:uc.mem_write(FRAME+8,pack('<I',initial['esi']))
    for key,value in arrays.items():uc.mem_write(ADDR[key],bytes(value))
    for key,value in initial.items():uc.reg_write(REG[key],value)
    seen=[]
    def reg(n):return uc.reg_read(REG[n])
    def word(at):return unpack_from('<I',uc.mem_read(at,4))[0]
    def hook(machine,pc,size,data):
        if pc==0x562e5:seen.append(('rng',))
        elif pc==0x34f76:
            sp=reg('esp')
            seen.append(('sound',reg('eax'),reg('edx'),reg('ebx'),reg('ecx'),word(sp+4),word(sp+8)))
        elif pc==0x5291f:
            clip_callback(machine,case,seen)
    uc.hook_add(UC_HOOK_CODE,hook)
    start,stop=(0x3fc000+0x534,0x3fc000+0x860) if private else (ENTRY,END)
    uc.emu_start(start,stop,count=50000)
    assert uc.reg_read(UC_X86_REG_EIP)==stop,case
    assert seen==wanted,(case,len(seen),len(wanted),seen[:4],wanted[:4])
    if not private:assert bytes(uc.mem_read(FRAME,76))==bytes(ef)+b'\x93'*48,(case,'frame')
    assert reg('esp')==FRAME,(case,'phase stack')
    for n,v in expected.items():assert bytes(uc.mem_read(ADDR[n],len(v)))==bytes(v),(case,n)
    return dict(registers={n:reg(n) for n in REG},calls=seen,frame=bytes(uc.mem_read(FRAME,28)).hex(),tables={n:sha256(bytes(uc.mem_read(ADDR[n],len(v)))).hexdigest() for n,v in arrays.items()})
def cases():
    out=[]
    for buttons in (0,1,2,3,0x101,0x102,0x103):
        for cooldown in (199,200,201):
            for z in (-2147483648,0,30784,45000,2147483647):
                out.append(dict(buttons=buttons,cooldown=cooldown,z=z,player=len(out)%16))
    for v in (-2147483648,-1000,-4,-1,0,1,4,1000,2147483647):
        out.append(dict(cooldown=201,velocity=v,player=len(out)%16))
    for timer in (-32768,-121,-120,-1,0,1,2,3,32767):
        out.append(dict(tag=4,floor_hit=0x4000,water_timer=timer,player=len(out)%16))
    for more in (dict(after_timer=-121),dict(after_clock=300,cooldown=250),dict(after_z=-2147483648,after_sector=7),dict(floor_hit=0xc000),dict(z=37000)):
        out.append(dict(dict(tag=4,floor_hit=0x4000,buttons=0x103),**more))
    for v in (-32768,-1,0,32767):
        out.append(dict(hit_timer=v,ceiling_z=2147483640,ceiling_hit=2147483600,player=len(out)%16))
    return out
FULL_ADDR={**mouse.ADDR,**{k:v for k,v in ADDR.items() if k not in ('sector','sectors','x','y','z','status','range')},'sector_records':DS+0x27c3a0}
def full_state(case,memory):
    initial,arrays,frame,expected,expected_frame,calls=mouse.state(case,memory)
    if case.get('status',0)<0:return initial,arrays,frame,expected,expected_frame,calls
    player=case.get('player',0)
    phase=dict(case,z=unpack_from('<i',expected['z'],4*player)[0],sector=unpack_from('<h',expected['sectors'],2*player)[0],
        ceiling_z=-16384+player,ceiling_hit=0x4003,floor_hit=0xc005)
    assert 0<=phase['sector']<1024 # The original lookup is unchecked too.
    _,before,after,_,_,_=state(phase)
    for key in ('hit_timer','water_timer','cooldown','velocity','clock','seed'):
        arrays[key]=before[key];expected[key]=after[key]
    arrays['sector_records']=before['sectors'];expected['sector_records']=after['sectors']
    # The old range-state guard includes this adjacent real clock dword.
    for table in (arrays,expected):table['range_state'][36:40]=before['clock']
    return initial,arrays,frame,expected,expected_frame,calls
def full_prefix_checks(reference,memory,blob):
    private,fields=bind_leaf_details(blob,'update_player_vertical_',binder.DATA,address=entry.PRIVATE,functions=binder.FUNCTIONS)
    private=entry.load(private,{at:v+DS for at,v in fields.items()})
    original=entry.load(reference[entry.ENTRY+0x25600:0x2bb06+0x25600],pointer_range(read_le_fixups(reference)['pointers'],entry.ENTRY,0x2bb06-entry.ENTRY))
    cases=[dict(c,name=c['name']+'; valid vertical sector',sector_after_push=max(0,c.get('sector_after_push',3)),mouse=-5 if n%2 else 32767,buttons=(c.get('buttons',0)|0x103),cooldown=201 if n%2 else 199,clock=200) for n,c in enumerate(entry.CASES)]
    for case in cases:
        a=entry.replay(memory,original,case,state_factory=full_state,end=0x2bb06,addresses=FULL_ADDR)
        b=entry.replay(memory,private,case,True,state_factory=full_state,end=0x2bb06,addresses=FULL_ADDR)
        assert a['calls']==b['calls'] and a['tables']==b['tables'],case
    return len(cases)

def main(exe,build):
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    owner_start,owner_size=0x2b3ed,4176
    owner=reference[owner_start+0x25600:owner_start+0x25600+owner_size]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pvert.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(reference)['pointers'];refs=pointer_range(pointers,owner_start,owner_size)
    mixed=bytearray(owner);claimed=set();total=data=calls=0
    for module,unit in ((binder,'pvert'),(target_fields,'pvtarg'),(input_fields,'pvinput'),(water_fields,'pvwater')):
        obj=(build/(unit+'.obj')).read_bytes();module.verify_context(obj)
        for symbol,a,b,address in module.SECTIONS:
            body,fields=module.bind_section(obj,symbol,address,{})
            at=address-owner_start
            assert not claimed.intersection(range(at,at+len(body)))
            claimed.update(range(at,at+len(body)))
            assert body==owner[at:at+len(body)]
            verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
            mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
            calls+=sum(relative for site,_,relative,_ in module.MODEL['fixups'] if a<=site<b)
            refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
            refs.update({at+p:v+DS for p,v in fields.items()})
    assert (total,data,calls)==(591,43,3) and mixed==owner
    assert refs==pointer_range(pointers,owner_start,owner_size) and len(refs)==305
    memory=image(reference)
    original=load(owner[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    placed=load(mixed[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    private,fields=bind_leaf_details(blob,'update_player_vertical_',binder.DATA,address=0x3fc000,functions=binder.FUNCTIONS)
    # This fixture executes the private phase after its real raw-player spill
    # and saved-button home are explicitly initialized. The private wrapper is
    # guarded, but this is not a complete private-function CALL/RET replay.
    assert len(private)==2154
    assert private[:9]==bytes.fromhex('53515256575583ec20')
    assert private[-10:]==bytes.fromhex('83c4205d5f5e5a595bc3')
    private=load(private,{at:v+DS for at,v in fields.items()})
    for case in cases():
        a=replay(memory,original,case);b=replay(memory,placed,case);c=replay(memory,private,case,True)
        assert a==b
        assert a['tables']==c['tables'] and a['calls']==c['calls']
    # Each independent arithmetic/control expectation must reject a changed path.
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    ops=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(original,ENTRY))
    mutations=[]
    controls=[(lambda i:i.mnemonic=='add' and i.op_str.endswith(', 0x60'),
               dict(cooldown=100,z=0),1),
              (lambda i:i.mnemonic=='sar' and i.op_str=='eax, 5',
               dict(z=45000),1),
              (lambda i:i.mnemonic=='push' and i.op_str=='0',
               dict(tag=4,floor_hit=0x4000),1)]
    for select,case,delta in controls:
        ins=next(i for i in ops if select(i));bad=bytearray(original)
        bad[ins.address-ENTRY+ins.size-1]+=delta;mutations.append((bad,case))
    ins=next(i for i in ops if i.mnemonic=='jl' and i.op_str=='0x2b995')
    bad=bytearray(original);bad[ins.address-ENTRY]^=1
    mutations.append((bad,dict(tag=4,floor_hit=0x4000,water_timer=-1)))
    for bad,case in mutations:
        try:replay(memory,bytes(bad),case)
        except AssertionError:pass
        else:raise AssertionError('Vertical oracle accepted mutation')
    assert full_prefix_checks(reference,memory,blob)==22
    print('PASS:591 C bytes,43 DATA,3 calls;132 original/placed/private phase triples;22 whole-private CALL/RET pairs;4 mutations;private frame ingress projected;actual RNG/RET-8 sound;clipmove ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
