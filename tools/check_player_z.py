"""Independent Z integration/hit decay oracle; actual absolute_long executes."""
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
import argparse
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
from check_player_entry import load
import check_player_entry as entry
import check_player_vertical as vertical
import bind_player_z_sections as binder
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_start_hook import DS,image
from verify_c_leaf import TARGET_SHA256
ENTRY,END,PRIVATE,FRAME=0x2bb06,0x2bbee,0x3fc000,0x3fe100
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
ADDR={k:DS+v for k,v in dict(z=0x5ad1c,velocity=0x62f4c,sector=0x5acfc,sectors=0x27c3a0,hit_x=0x7097c,hit_y=0x7093c,defer=0x709bc,timer=0x6f89c).items()}
def s32(v):return (v+2**31)%2**32-2**31
def r32(t,n,p):return unpack_from('<i',t[n],4*p)[0]
def w32(t,n,p,v):pack_into('<I',t[n],4*p,v&0xffffffff)
def absolute(v):return s32(-v) if v<0 else v
def state(case):
    p=case.get('player',0)
    arrays={n:bytearray(pack('<16i',*range(100,116))) for n in ('z','velocity','hit_x','hit_y')}
    arrays.update({n:bytearray(pack('<16H',*range(0x5310,0x5320))) for n in ('sector','defer','timer')})
    arrays['sectors']=bytearray(b'\x79'*(8*40))
    w32(arrays,'velocity',0,case.get('slot0_velocity',21))
    for n,v in dict(z=10000,velocity=100,hit_x=0,hit_y=0).items():w32(arrays,n,p if n in ('z','velocity') else 0,case.get(n,v))
    sector=case.get('sector',2);assert 0<=p<16 and 0<=sector<8
    pack_into('<h',arrays['sector'],2*p,sector);pack_into('<i',arrays['sectors'],40*sector+8,case.get('floor',20000))
    expected,calls=apply_z(p,arrays)
    initial=dict(eax=0x8a9b1035,ebx=0x9bac2461,ecx=0x7ab63957,edx=0xa5c90018,esi=0xa5510000|p,edi=0xdab10536,ebp=0x7fac1982,esp=FRAME,flags=0x8d7)
    return initial,arrays,expected,calls

def apply_z(p,arrays,timer='timer'):
    sector=unpack_from('<h',arrays['sector'],2*p)[0]
    expected={n:bytearray(v) for n,v in arrays.items()};calls=[]
    z=s32(r32(expected,'z',p)+r32(expected,'velocity',p));floor=unpack_from('<i',arrays['sectors'],40*sector+8)[0]
    w32(expected,'z',p,s32(floor-1024) if z>floor else z)
    x,y=r32(expected,'hit_x',0),r32(expected,'hit_y',0)
    if x or y:
        pack_into('<h',expected['defer'],0,1)
        x=s32(x-(x>>3));y=s32(y-(y>>3))
        w32(expected,'hit_x',0,x);w32(expected,'hit_y',0,y)
        calls.append(('abs',x))
        if absolute(x)<4096:w32(expected,'hit_x',0,0)
        calls.append(('abs',y))
        if absolute(y)<4096:w32(expected,'hit_y',0,0)
        pack_into('<h',expected[timer],0,0)
    else:
        velocity=r32(expected,'velocity',0);calls.append(('abs',velocity))
        if absolute(velocity)<20:
            pack_into('<h',expected['defer'],0,0);pack_into('<h',expected[timer],0,0)
    return expected,calls


def replay(memory,code,case,private=False):
    initial,arrays,expected,wanted=state(case)
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory));uc.mem_write(PRIVATE if private else ENTRY,code)
    frame=bytearray(b'\x67'*28)
    if private:pack_into('<I',frame,8,initial['esi'])
    uc.mem_write(FRAME,bytes(frame)+b'\x93'*48)
    for n,v in arrays.items():uc.mem_write(ADDR[n],bytes(v))
    for n,v in initial.items():uc.reg_write(REG[n],v)
    seen=[]
    def hook(machine,pc,size,data):
        if pc==0x602c3:seen.append(('abs',s32(machine.reg_read(UC_X86_REG_EAX))))
    uc.hook_add(UC_HOOK_CODE,hook)
    start,stop=(PRIVATE+0x860,PRIVATE+0x94c) if private else (ENTRY,END)
    uc.emu_start(start,stop,count=300)
    assert uc.reg_read(UC_X86_REG_EIP)==stop,case
    assert uc.reg_read(UC_X86_REG_ESP)==FRAME,case
    assert bytes(uc.mem_read(FRAME,76))==bytes(frame)+b'\x93'*48,(case,'frame')
    for n,v in expected.items():assert bytes(uc.mem_read(ADDR[n],len(v)))==bytes(v),(case,n)
    assert seen==wanted,(case,seen,wanted)
    return dict(registers={n:uc.reg_read(r) for n,r in REG.items()},calls=seen,frame=bytes(uc.mem_read(FRAME,28)).hex(),tables={n:sha256(bytes(uc.mem_read(ADDR[n],len(v)))).hexdigest() for n,v in arrays.items()})
def cases():
    out=[]
    for p in (0,1,15):
        for z,velocity,floor in ((100,0,100),(100,1,100),(2147483647,1,0),(-2147483648,-1,0),(0,1,-2147483648),(0,-1,2147483647)):
            out.append(dict(player=p,z=z,velocity=velocity,floor=floor,sector=len(out)%8))
        for x,y in ((1,0),(0,-1),(4681,0),(4682,0),(-4681,0),(-4682,0),(2147483647,-2147483648),(-7,-8),(100000,-100000)):
            out.append(dict(player=p,hit_x=x,hit_y=y))
    for v in (-2147483648,-21,-20,-19,-1,0,1,19,20,21,2147483647):
        out.append(dict(player=15,slot0_velocity=v,velocity=-9191))
        out.append(dict(player=0,velocity=v,slot0_velocity=9191))
    return out
def full_state(case,memory):
    initial,arrays,frame,expected,expected_frame,calls=vertical.full_state(case,memory)
    p=case.get('player',0);sector=unpack_from('<h',expected['sectors'],2*p)[0]
    z=unpack_from('<i',expected['z'],4*p)[0];velocity=unpack_from('<i',expected['velocity'],4*p)[0]
    floor=unpack_from('<i',expected['sector_records'],40*sector+8)[0]
    z=s32(z+velocity);pack_into('<i',expected['z'],4*p,s32(floor-1024) if z>floor else z)
    x=unpack_from('<i',expected['hit_x'])[0];y=unpack_from('<i',expected['hit_y'])[0]
    if x or y:
        pack_into('<h',expected['defer'],0,1)
        x=s32(x-(x>>3));y=s32(y-(y>>3))
        pack_into('<i',expected['hit_x'],0,0 if absolute(x)<4096 else x)
        pack_into('<i',expected['hit_y'],0,0 if absolute(y)<4096 else y)
        pack_into('<h',expected['hit_timer'],0,0)
    elif absolute(unpack_from('<i',expected['velocity'])[0])<20:
        pack_into('<h',expected['defer'],0,0);pack_into('<h',expected['hit_timer'],0,0)
    return initial,arrays,frame,expected,expected_frame,calls
def full_prefix_checks(ref,memory,blob):
    model=binder.MODEL
    private,fields=bind_leaf_details(blob,'update_player_z_',model['data'],address=entry.PRIVATE,functions=model['functions'])
    assert len(private)==2390 and entry.PRIVATE+len(private)<entry.CALLER
    private=entry.load(private,{at:v+DS for at,v in fields.items()})
    original=entry.load(ref[entry.ENTRY+0x25600:0x2bbee+0x25600],pointer_range(read_le_fixups(ref)['pointers'],entry.ENTRY,0x2bbee-entry.ENTRY))
    cases=[dict(c,name=c['name']+'; valid vertical sector',sector_after_push=max(0,c.get('sector_after_push',3)),mouse=-5 if n%2 else 32767,buttons=(c.get('buttons',0)|0x103),cooldown=201 if n%2 else 199,clock=200) for n,c in enumerate(entry.CASES)]
    for case in cases:
        a=entry.replay(memory,original,case,state_factory=full_state,end=0x2bbee,addresses=vertical.FULL_ADDR)
        b=entry.replay(memory,private,case,True,state_factory=full_state,end=0x2bbee,addresses=vertical.FULL_ADDR)
        assert a['tables']==b['tables'] and a['calls']==b['calls'],case
    return len(cases)

def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner_start,owner_size=0x2b3ed,4176
    owner=ref[owner_start+0x25600:owner_start+0x25600+owner_size]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pzmove.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(ref)['pointers'];refs=pointer_range(pointers,owner_start,owner_size)
    mixed=bytearray(owner);claimed=set();total=data=calls=0
    for symbol,a,b,address in binder.SECTIONS:
        body,fields=binder.bind_section(blob,symbol,address,{})
        at=address-owner_start
        assert not claimed.intersection(range(at,at+len(body)))
        claimed.update(range(at,at+len(body)));assert body==owner[at:at+len(body)]
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
        calls+=sum(relative for site,_,relative,_ in binder.MODEL['fixups'] if a<=site<b)
        refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
        refs.update({at+p:v+DS for p,v in fields.items()})
    assert (total,data,calls)==(213,20,3) and mixed==owner
    assert refs==pointer_range(pointers,owner_start,owner_size) and len(refs)==305
    memory=image(ref)
    original=load(owner[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    placed=load(mixed[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    private,fields=bind_leaf_details(blob,'update_player_z_',binder.DATA,address=PRIVATE,functions=binder.FUNCTIONS)
    assert len(private)==2390
    assert private[:9]==bytes.fromhex('53515256575583ec20')
    assert private[-10:]==bytes.fromhex('83c4205d5f5e5a595bc3')
    private=load(private,{at:v+DS for at,v in fields.items()})
    for case in cases():
        a=replay(memory,original,case);b=replay(memory,placed,case);c=replay(memory,private,case,True)
        assert a==b
        assert a['tables']==c['tables'] and a['calls']==c['calls']
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    ops=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(original,ENTRY))
    variants=[]
    ins=next(i for i in ops if i.mnemonic=='lea' and i.op_str=='edx, [edi - 0x400]')
    bad=bytearray(original);bad[ins.address-ENTRY+2]=1
    variants.append((bad,dict(z=100,velocity=1,floor=100,player=15)))
    ins=next(i for i in ops if i.mnemonic=='sar' and i.op_str=='eax, 3')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=2
    variants.append((bad,dict(hit_x=4681,player=15)))
    ins=next(i for i in ops if i.mnemonic=='cmp' and i.op_str=='eax, 0x14')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=21
    variants.append((bad,dict(player=15,slot0_velocity=20)))
    ins=next(i for i in ops if i.mnemonic=='mov' and i.op_str.startswith('word ptr [') and i.op_str.endswith(', dx'))
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-4:ins.address-ENTRY+ins.size]=pack('<I',ADDR['defer']+2)
    variants.append((bad,dict(player=15,hit_x=100000)))
    for bad,case in variants:
        try:replay(memory,bytes(bad),case)
        except AssertionError:pass
        else:raise AssertionError('Z oracle accepted mutation')
    assert full_prefix_checks(ref,memory,blob)==22
    print('PASS:213 C bytes,20 DATA,3 calls;67 original/placed/private phase triples;22 whole-private CALL/RET pairs;4 mutations;original absolute_long executes')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
