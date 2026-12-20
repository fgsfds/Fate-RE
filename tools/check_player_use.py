"""Independent use oracle: real RNG/RET8 sound, neartag/status ABI stubs."""
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
import argparse
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
from check_player_entry import load
import check_player_entry as entry
import check_player_pose as pose
from check_player_vertical import FULL_ADDR as PREFIX_ADDR
import bind_player_use_sections as binder
import bind_player_use_fields as new_fields
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_start_hook import DS,image
from verify_c_leaf import TARGET_SHA256
ENTRY,END,NO_USE,PRIVATE,FRAME=0x2bdd8,0x2c061,0x2c27a,0x3fc000,0x3fe100
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
ADDR={k:DS+v for k,v in dict(x=0x5ad9c,y=0x5ad5c,z=0x5ad1c,sector=0x5acfc,angles=0x6308c,status=0x6319c,held=0x199e4,timer=0x1ba44,walls=0x2310a0,sine=0x2300a0,sectors=0x27c3a0,near_sector=0x7ded2,near_wall=0x7ded6,near_sprite=0x7ded4,distance=0x770a0).items()};ADDR['seed']=0x307e78
def s32(v):return (v+2**31)%2**32-2**31
def s16(v):return (v+32768)%65536-32768
def r32(t,n,p=0):return unpack_from('<i',t[n],4*p)[0]
def w32(t,n,p,v):pack_into('<I',t[n],4*p,v&0xffffffff)
def r16(t,n,p=0):return unpack_from('<h',t[n],2*p)[0]
def w16(t,n,p,v):pack_into('<H',t[n],2*p,v&65535)
def field(table,index,offset,value=None):
    assert index==-1 or 0<=index<8192
    name,at=('sine',4096-32+offset) if index==-1 else ('walls',32*index+offset)
    if value is None:return unpack_from('<h',table[name],at)[0]
    pack_into('<H',table[name],at,value&65535)
def status_value(value):return min(999,s32(value+2)) if value>0 else value
def state(case,scene=None):
    p=case.get('player',0);sector=case.get('sector',2);wall=case.get('query_wall',1)
    assert 0<=p<16 and 0<=sector<1024 and (wall==-1 or 0<=wall<8192)
    arrays={n:bytearray(pack('<16i',*range(16))) for n in ('x','y','z','status')}
    arrays.update({n:bytearray(pack('<16h',*([-1]*16))) for n in ('sector','angles','held','timer')})
    arrays.update(walls=bytearray(b'\xa3'*(8192*32)),sine=bytearray(b'\x4b'*4096),sectors=bytearray(b'\x79'*(1024*40)),near_sector=bytearray(pack('<h',5)),near_wall=bytearray(pack('<h',case.get('old_wall',0))),near_sprite=bytearray(pack('<h',3)),distance=bytearray(pack('<i',0x135791)),seed=bytearray(pack('<I',0xa5a51234)))
    if scene is not None:
        # Seed the surrounding wall geometry, sector tags, latch and sprites
        # before preparing the fields visible to this query.
        arrays.update({k:bytearray(scene[k]) for k in ('walls','sectors','latch','sprites')})
    for n,v in dict(x=10000,y=-5000,z=20000,status=100).items():w32(arrays,n,p,case.get(n,v))
    w16(arrays,'sector',p,sector);w16(arrays,'angles',p,case.get('angle',123));w16(arrays,'held',p,case.get('held',-1));w16(arrays,'timer',p,case.get('timer',3))
    for i in {-1,case.get('old_wall',0),case.get('held',-1),wall}:
        for offset,value in ((16,80),(18,80),(26,0)):field(arrays,i,offset,value)
    field(arrays,case.get('old_wall',0),26,case.get('old_tag',0))
    if case.get('held',-1)>=0:
        field(arrays,case['held'],16,case.get('held_pic',91));field(arrays,case['held'],18,case.get('held_overpic',91))
    for offset,value in ((16,case.get('pic',80)),(18,case.get('overpic',90)),(26,case.get('tag',7))):field(arrays,wall,offset,value)
    after_sector=case.get('after_sector',sector);assert 0<=after_sector<1024
    pack_into('<hH',arrays['sectors'],40*after_sector+34,case.get('sector_tag',0),case.get('sector_hitag',0))
    expected,calls=apply_use(case,arrays)
    buttons=case.get('buttons',0x400)
    frame=bytearray(b'\x67'*28);pack_into('<I',frame,24,0xa57c0000|buttons)
    initial=dict(eax=0x8a9b1035,ebx=0x9bac2461,ecx=0x7ab63957,edx=0xa5c90018,esi=0xa5510000|p,edi=0xdab10536,ebp=0x7fac1982,esp=FRAME,flags=0x8d7)
    return initial,arrays,expected,frame,calls
def apply_use(case,arrays):
    # The pose callback can change the input sector, angle, status and RNG.
    p=case.get('player',0)
    sector=r16(arrays,'sector',p)
    wall=case.get('query_wall',1)
    # The query stub writes its configured result even if setsprite
    # selected another sector for the query arguments.
    after_sector=case.get('after_sector',case.get('sector',2))
    expected={n:bytearray(v) for n,v in arrays.items()};calls=[]
    def sound():
        seed=(unpack_from('<I',expected['seed'])[0]*27584621+1)&0xffffffff;pack_into('<I',expected['seed'],0,seed)
        calls.extend([('rng',),('sound',DS+0x55b,4032+((seed>>16)&127),256,ADDR['x']+4*p,ADDR['y']+4*p,1)])
    buttons=case.get('buttons',0x400)
    if r16(expected,'held',p)>=0 and r32(expected,'status',p)>=0:
        old=r16(expected,'near_wall')
        if field(expected,old,26)!=7 or not buttons&0x400:
            held=r16(expected,'held',p)
            if field(expected,held,18)==91:field(expected,held,18,90)
            elif field(expected,held,16)==91:field(expected,held,16,90)
            w16(expected,'held',p,-1)
    if buttons&0x400:
        calls.append(('query',r32(expected,'x',p),r32(expected,'y',p),r32(expected,'z',p),sector,r16(expected,'angles',p),ADDR['near_sector'],ADDR['near_wall'],ADDR['near_sprite'],ADDR['distance'],1024,3))
        w16(expected,'near_sector',0,case.get('query_sector',-1));w16(expected,'near_wall',0,wall);w16(expected,'near_sprite',0,case.get('query_sprite',5));w32(expected,'distance',0,case.get('query_distance',777))
        w16(expected,'sector',p,after_sector)
        if 'after_held' in case:w16(expected,'held',p,case['after_held'])
        if 'after_timer' in case:w16(expected,'timer',p,case['after_timer'])
        if 'after_status' in case:w32(expected,'status',p,case['after_status'])
        if r16(expected,'near_sector')==-1:
            tag,hitag=unpack_from('<hH',expected['sectors'],40*after_sector+34)
            if tag or hitag&255:w16(expected,'near_sector',0,after_sector)
        wall=r16(expected,'near_wall')
        if field(expected,wall,26)==7:
            selected=18 if field(expected,wall,18)==90 else (16 if field(expected,wall,16)==90 else None)
            if selected is not None:
                sound();w16(expected,'held',p,wall);field(expected,wall,selected,91)
            if r16(expected,'held',p)>=0:
                w16(expected,'timer',p,r16(expected,'timer',p)-3)
                while r16(expected,'timer',p)<0:
                    w16(expected,'timer',p,r16(expected,'timer',p)+120);sound();calls.append(('status',p,2))
                    w32(expected,'status',p,status_value(r32(expected,'status',p)))
    return expected,calls

def make_callbacks(case):
    def service(machine,pc,seen):
        if pc not in (0x51fc1,0x562e5,0x34f76,0x29317):return False
        def reg(n):return machine.reg_read(REG[n])
        def word(at):return unpack_from('<I',machine.mem_read(at,4))[0]
        sp=reg('esp');p=case.get('player',0)
        if pc==0x562e5:seen.append(('rng',))
        elif pc==0x34f76:seen.append(('sound',reg('eax'),reg('edx'),reg('ebx'),reg('ecx'),word(sp+4),word(sp+8)))
        else:
            resume=word(sp)
            if pc==0x51fc1:
                seen.append(('query',*[s32(reg(n)) for n in ('eax','edx','ebx')],s16(reg('ecx')),s32(word(sp+4)),*[word(sp+4+4*i) for i in range(1,7)]))
                for name,value in dict(near_sector=case.get('query_sector',-1),near_wall=case.get('query_wall',1),near_sprite=case.get('query_sprite',5)).items():machine.mem_write(ADDR[name],pack('<h',value))
                machine.mem_write(ADDR['distance'],pack('<i',case.get('query_distance',777)))
                machine.mem_write(ADDR['sector']+2*p,pack('<h',case.get('after_sector',case.get('sector',2))))
                for name,key in (('held','after_held'),('timer','after_timer')):
                    if key in case:machine.mem_write(ADDR[name]+2*p,pack('<h',case[key]))
                if 'after_status' in case:machine.mem_write(ADDR['status']+4*p,pack('<i',case['after_status']))
                changes=dict(eax=0xfeedc003,ebx=0x9aaa18cb,ecx=0x8c1532a1,edx=0x91426532,esp=sp+32)
            else:
                seen.append(('status',s16(reg('eax')),s16(reg('edx'))))
                old=unpack_from('<i',machine.mem_read(ADDR['status']+4*p,4))[0]
                new=status_value(old);machine.mem_write(ADDR['status']+4*p,pack('<i',new))
                changes=dict(eax=int(new<=0),edx=0x91426532,esp=sp+4)
            for n,v in dict(changes,flags=0x846).items():machine.reg_write(REG[n],v)
            machine.reg_write(UC_X86_REG_EIP,resume)
        return True
    return service
def replay(memory,code,case,private=False):
    initial,arrays,expected,frame,wanted=state(case)
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory));uc.mem_write(PRIVATE if private else ENTRY,code)
    if private:
        pf=bytearray(b'\x67'*36);pack_into('<I',pf,16,initial['esi']);pack_into('<I',pf,28,0xa57c0000|case.get('buttons',0x400));uc.mem_write(FRAME,bytes(pf)+b'\x93'*48)
    else:uc.mem_write(FRAME,bytes(frame)+b'\x93'*48)
    for n,v in arrays.items():uc.mem_write(ADDR[n],bytes(v))
    for n,v in initial.items():uc.reg_write(REG[n],v)
    seen=[];service=make_callbacks(case)
    def hook(machine,pc,size,data):
        if not private and pc in (END,NO_USE):machine.emu_stop();return
        service(machine,pc,seen)
    uc.hook_add(UC_HOOK_CODE,hook);start,stop=(PRIVATE+0xb79,PRIVATE+0xec1) if private else (ENTRY,END if case.get('buttons',0x400)&0x400 else NO_USE)
    uc.emu_start(start,stop,count=60000)
    assert uc.reg_read(UC_X86_REG_EIP)==stop and uc.reg_read(UC_X86_REG_ESP)==FRAME,case
    assert seen==wanted,(case,len(seen),len(wanted),seen[:8],wanted[:8])
    if not private:assert bytes(uc.mem_read(FRAME,76))==bytes(frame)+b'\x93'*48,(case,'frame')
    else:assert bytes(uc.mem_read(FRAME+36,48))==b'\x93'*48,(case,'private saved frame guard')
    for n,v in expected.items():assert bytes(uc.mem_read(ADDR[n],len(v)))==bytes(v),(case,n)
    return dict(registers={n:uc.reg_read(r) for n,r in REG.items()},calls=seen,frame=bytes(uc.mem_read(FRAME,28)).hex(),tables={n:sha256(bytes(uc.mem_read(ADDR[n],len(v)))).hexdigest() for n,v in arrays.items()})
def cases():
    out=[]
    for p in (0,15):
        for held,health,buttons,oldtag,pic,overpic in ((-1,100,0,0,91,91),(2,100,0,0,91,91),(2,100,0,0,91,80),(2,-1,0,0,91,91),(2,100,0x400,7,80,80),(2,100,0x400,0,91,91)):
            out.append(dict(player=p,held=held,status=health,buttons=buttons,old_tag=oldtag,held_pic=pic,held_overpic=overpic))
    for wall in (-1,0,8191):
        for pic,overpic,tag in ((90,90,7),(90,80,7),(80,80,7),(90,90,0),(90,90,-32768)):
            out.append(dict(query_wall=wall,pic=pic,overpic=overpic,tag=tag,player=len(out)%16))
    for tag,hitag in ((0,0),(0,0x8000),(0,1),(0,0xff),(1,0),(-32768,0)):
        out.append(dict(query_wall=-1,sector_tag=tag,sector_hitag=hitag,after_sector=7,player=15))
    for timer in (-32768,-32767,-32766,-32765,-121,-120,-1,0,1,2,3,32767):
        out.append(dict(timer=timer,player=15))
    for more in (dict(after_timer=-121),dict(after_held=5,pic=80,overpic=80),dict(after_status=-1),dict(query_sector=3),dict(angle=-32768),dict(query_sprite=-1),dict(buttons=0xffff)):
        out.append(dict(dict(player=15),**more))
    return out
FULL_ADDR={**PREFIX_ADDR,**{n:pose.ADDR[n] for n in ('mode','view','count')},**{n:ADDR[n] for n in ('held','timer','walls','near_sector','near_wall','near_sprite','distance')}}
def prepare_full(case,memory):
    initial,arrays,frame,expected,expected_frame,calls=pose.prepare_full(case,memory)[0]
    p=case.get('player',0)
    phase=dict(case,x=r32(expected,'x',p),y=r32(expected,'y',p),z=r32(expected,'z',p),
        status=r32(expected,'status',p),sector=unpack_from('<h',expected['sectors'],2*p)[0],angle=unpack_from('<h',expected['angles'],2*p)[0],
        query_wall=case.get('query_wall',1),query_sector=3,
        after_sector=case.get('query_after_sector',2),after_status=case.get('query_after_status',r32(expected,'status',p)))
    assert phase['query_wall']>=0 and case.get('old_wall',0)>=0
    _,before,after,_,tail=state(phase)
    for key in ('held','timer','walls','near_sector','near_wall','near_sprite','distance'):
        arrays[key]=before[key];expected[key]=after[key]
    for key,table in ((arrays,before),(expected,after)):key['range_state'][12:16]=table['distance']
    expected['status'][4*p:4*p+4]=after['status'][4*p:4*p+4]
    expected['sectors'][2*p:2*p+2]=after['sector'][2*p:2*p+2]
    expected['seed']=after['seed']
    return (initial,arrays,frame,expected,expected_frame,calls+tail),phase
def full_state(case,memory):return prepare_full(case,memory)[0]
def full_prefix_checks(ref,memory,blob):
    m=binder.MODEL
    private,fields=bind_leaf_details(blob,'update_player_use_',m['data'],address=entry.PRIVATE,functions=m['functions'])
    assert entry.PRIVATE+len(private)<entry.FRAME-256
    private=entry.load(private,{at:v+DS for at,v in fields.items()})
    original=entry.load(ref[entry.ENTRY+0x25600:END+0x25600],pointer_range(read_le_fixups(ref)['pointers'],entry.ENTRY,END-entry.ENTRY))
    tests=[dict(c,name=c['name']+'; use caller',sector_after_push=max(0,c.get('sector_after_push',3)),mouse=-5 if n%2 else 32767,
        buttons=(c.get('buttons',0)|0x533) if n%2 else (c.get('buttons',0)|0x133),cooldown=201 if n%2 else 199,clock=200,
        after_sector=2,after_status=-1 if n%4==1 else 100,query_wall=8191 if n%3==1 else 1,timer=-121 if n%3==1 else 2)
        for n,c in enumerate(entry.CASES)]
    for case in tests:
        # Derive inherited pose-callback defaults from that independent model.
        _,pose_case=pose.prepare_full(case,memory)
        phase=prepare_full(case,memory)[1]
        def service():
            old=pose.make_callbacks(pose_case);new=make_callbacks(phase)
            def hook(machine,pc,seen):
                if pc==0x29317 and s16(machine.reg_read(entry.REG['edx']))!=2:return old(machine,pc,seen)
                return new(machine,pc,seen) or old(machine,pc,seen)
            return hook
        stop=END if case['buttons']&0x400 else NO_USE
        a=entry.replay(memory,original,case,state_factory=full_state,end=stop,addresses=FULL_ADDR,callback_handler=service())
        b=entry.replay(memory,private,case,True,state_factory=full_state,end=stop,addresses=FULL_ADDR,callback_handler=service())
        assert a['calls']==b['calls'] and a['tables']==b['tables'],case
    return len(tests)

def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner_start,owner_size=0x2b3ed,4176
    owner=ref[owner_start+0x25600:owner_start+0x25600+owner_size]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'puse.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(ref)['pointers'];refs=pointer_range(pointers,owner_start,owner_size)
    mixed=bytearray(owner);claimed=set();total=data=calls=0
    for module,unit in ((binder,'puse'),(new_fields,'pusefld')):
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
    assert (total,data,calls)==(606,50,8) and mixed==owner
    assert refs==pointer_range(pointers,owner_start,owner_size) and len(refs)==305
    memory=image(ref)
    original=load(owner[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    placed=load(mixed[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    private,fields=bind_leaf_details(blob,'update_player_use_',binder.DATA,address=PRIVATE,functions=binder.FUNCTIONS)
    assert len(private)==3787
    assert private[:9]==bytes.fromhex('53515256575583ec24')
    assert private[-10:]==bytes.fromhex('83c4245d5f5e5a595bc3')
    private=load(private,{at:v+DS for at,v in fields.items()})
    for case in cases():
        before=replay(memory,original,case);after=replay(memory,placed,case);proposal=replay(memory,private,case,True)
        assert before==after
        assert before['tables']==proposal['tables'] and before['calls']==proposal['calls']
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    ops=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(original,ENTRY));variants=[]
    ins=next(i for i in ops if i.mnemonic=='push' and i.op_str==hex(ADDR['near_wall']))
    bad=bytearray(original);bad[ins.address-ENTRY+1:ins.address-ENTRY+5]=pack('<I',ADDR['near_sprite'])
    variants.append((bad,dict()))
    ins=next(i for i in ops if i.mnemonic=='sub' and i.op_str=='edx, 3')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=4
    variants.append((bad,dict(timer=3)))
    ins=next(i for i in ops if i.mnemonic=='xor' and i.op_str=='bh, bh')
    bad=bytearray(original);bad[ins.address-ENTRY:ins.address-ENTRY+2]=b'\x90\x90'
    variants.append((bad,dict(query_wall=-1,tag=0,sector_tag=0,sector_hitag=0x8000,after_sector=7)))
    ins=next(i for i in ops if i.mnemonic=='mov' and i.op_str=='word ptr [eax + '+hex(ADDR['walls']+18)+'], cx')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-4:ins.address-ENTRY+ins.size]=pack('<I',ADDR['walls']+20)
    variants.append((bad,dict(query_wall=-1,overpic=90)))
    ins=[i for i in ops if i.mnemonic=='and' and i.op_str=='ah, 4'][-1]
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=0
    variants.append((bad,dict(buttons=0x400)))
    ins=next(i for i in ops if i.mnemonic=='cmp' and i.op_str=='edx, 0x5b')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=90
    variants.append((bad,dict(buttons=0,held=2,held_pic=91,held_overpic=91)))
    for n,(bad,case) in enumerate(variants):
        try:replay(memory,bytes(bad),case)
        except AssertionError:pass
        else:raise AssertionError('Use oracle accepted mutation '+str(n))
    assert full_prefix_checks(ref,memory,blob)==22
    print('PASS:606 C bytes,50 DATA,8 calls;52 original/placed/private phase triples;22 whole-private CALL/RET pairs;6 mutations;both exits and real sine aliases;RNG/RET8 sound execute;neartag/status ABI stubs')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
