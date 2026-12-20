"""Activation oracle with initialized inherited frame state and real RNG/sound."""
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
import argparse
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
from check_player_entry import load
import bind_player_activation_sections as binder
import bind_player_activation_fields as midpoint
import bind_player_activation_tiles as tiles
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_start_hook import DS,image
from verify_c_leaf import TARGET_SHA256
ENTRY,END,PRIVATE,FRAME,CALLER=0x2c061,0x2c27a,0x3fc000,0x3fe100,0x3fee00
PREFIX_SIZE=ENTRY-binder.OWNER_BOUNDS[0]
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
ADDR={k:DS+v for k,v in dict(latch=0x6306c,near_sector=0x7ded2,near_wall=0x7ded6,near_sprite=0x7ded4,sectors=0x27c3a0,walls=0x2310a0,sprites=0x2040a0).items()};ADDR['seed']=0x307e78
def s32(v):return (v+2**31)%2**32-2**31
def s16(v):return (v+32768)%65536-32768
def r16(t,n,at=0):return unpack_from('<h',t[n],at)[0]
def w16(t,n,at,v):pack_into('<H',t[n],at,v&65535)
def r32(t,n,at=0):return unpack_from('<i',t[n],at)[0]
def w32(t,n,at,v):pack_into('<I',t[n],at,v&0xffffffff)
def state(case):
    p=case.get('player',0);ns=case.get('near_sector',1);nw=case.get('near_wall',1);sp=case.get('near_sprite',2)
    assert 0<=p<16 and -1<=ns<1024 and -1<=nw<8192 and -1<=sp<4096
    arrays=dict(latch=bytearray(b'\x33'*32),near_sector=bytearray(pack('<h',ns)),near_wall=bytearray(pack('<h',nw)),near_sprite=bytearray(pack('<h',sp)),sectors=bytearray(b'\x79'*(1024*40)),walls=bytearray(b'\x63'*(8192*32)),sprites=bytearray(b'\x45'*(4096*44)),seed=bytearray(pack('<I',0xa5a51234)))
    w16(arrays,'latch',2*p,case.get('latch',0))
    if ns>=0:w16(arrays,'sectors',40*ns+36,case.get('sector_hitag',0x1200))
    for index in {max(0,nw),case.get('activate_wall',max(0,nw)),case.get('dispatch_wall',max(0,nw)),case.get('point2',3),3}:
        assert 0<=index<8192
        w32(arrays,'walls',32*index,case.get('x',100) if index!=3 else case.get('next_x',103))
        w32(arrays,'walls',32*index+4,case.get('y',-50) if index!=3 else case.get('next_y',-51))
        w16(arrays,'walls',32*index+8,case.get('point2',3));w16(arrays,'walls',32*index+16,0x231)
        w16(arrays,'walls',32*index+18,0x432);w16(arrays,'walls',32*index+26,case.get('wall_tag',2));w16(arrays,'walls',32*index+28,case.get('wall_hitag',0x1357))
    for index in {max(0,sp),case.get('activate_sprite',max(0,sp)),case.get('dispatch_sprite',max(0,sp)),case.get('play_sprite',max(0,sp)),3,4}:
        assert 0<=index<4096
        w32(arrays,'sprites',44*index,107+index);w32(arrays,'sprites',44*index+4,-129-index)
        w16(arrays,'sprites',44*index+14,case.get('tile',0x567));w16(arrays,'sprites',44*index+38,case.get('sprite_lotag',0xab04));w16(arrays,'sprites',44*index+40,case.get('sprite_hitag',0xcd56))
    frame=bytearray(b'\x67'*28)
    pack_into('<I',frame,16,0x89abcdef);pack_into('<I',frame,20,case.get('event',0x568));pack_into('<I',frame,24,0xa57c0410)
    initial=dict(eax=0x8a9b1035,ebx=0x9bac2461,ecx=0x7ab63957,edx=0xa5c90018,esi=0xa5510000|p,edi=0xdab10536,ebp=case.get('ebp',0x7fac1982),esp=FRAME,flags=0x8d7)
    expected,ef,calls=apply_activation(case,arrays,frame)
    return initial,arrays,expected,frame,ef,calls

def apply_activation(case,arrays,frame):
    # Also used with the tables, frame and RNG seed left by wall use.
    expected={n:bytearray(v) for n,v in arrays.items()};ef=bytearray(frame);calls=[]
    def dispatch(tag):
        calls.append(('dispatch',tag))
        for name,key in (('near_wall','dispatch_wall'),('near_sprite','dispatch_sprite')):
            if key in case:w16(expected,name,0,case[key])
        if 'dispatch_event' in case:pack_into('<I',ef,20,case['dispatch_event'])
    def sound(x,y):
        w32(expected,'seed',0,(unpack_from('<I',expected['seed'])[0]*27584621+1)&0xffffffff)
        seed=unpack_from('<I',expected['seed'])[0]
        calls.extend([('rng',),('positioned',DS+0x565,3968+((seed>>16)&255),256,FRAME+4,FRAME,0,x,y)])
        pack_into('<ii',ef,0,y,x)
    if not case.get('latch',0)&0x400:
        sector=r16(expected,'near_sector')
        if sector>=0 and r16(expected,'sectors',sector*40+36)&255==0:
            calls.append(('sector',sector))
            for name,key in (('near_wall','activate_wall'),('near_sprite','activate_sprite')):
                if key in case:w16(expected,name,0,case[key])
        wall=r16(expected,'near_wall')
        if wall>=0 and r16(expected,'walls',32*wall+26)==2:
            event=unpack_from('<I',ef,20)[0];dispatch(r16(expected,'walls',32*wall+28))
            wall=r16(expected,'near_wall');assert 0<=wall<8192
            if event==0x568:w16(expected,'walls',32*wall+18,0x567)
            if unpack_from('<I',ef,20)[0]==0x567:w16(expected,'walls',32*r16(expected,'near_wall')+18,0x568)
            wall=r16(expected,'near_wall');other=r16(expected,'walls',32*wall+8);assert 0<=other<8192
            x=s32(r32(expected,'walls',32*wall)+r32(expected,'walls',32*other))>>1
            y=s32(r32(expected,'walls',32*wall+4)+r32(expected,'walls',32*other+4))>>1
            sound(x,y)
        sprite=r16(expected,'near_sprite')
        if sprite>=0 and r16(expected,'sprites',44*sprite+38)&255==4:
            dispatch(r16(expected,'sprites',44*sprite+40)&255)
            sprite=r16(expected,'near_sprite');assert 0<=sprite<4096
            tile=r16(expected,'sprites',44*sprite+14);pack_into('<i',ef,20,tile)
            if tile==0x568:w16(expected,'sprites',44*sprite+14,0x567)
            if unpack_from('<i',ef,20)[0]==0x567:w16(expected,'sprites',44*r16(expected,'near_sprite')+14,0x568)
            if unpack_from('<i',ef,20)[0]==0x3aa:
                calls.append(('sound',160,0,0,0))
                if 'play_sprite' in case:w16(expected,'near_sprite',0,case['play_sprite'])
                sprite=r16(expected,'near_sprite');assert 0<=sprite<4096
                w16(expected,'sprites',44*sprite+14,0x3ab)
                expected['sprites'][44*sprite+38]=0;expected['sprites'][44*sprite+40]=0
            sprite=r16(expected,'near_sprite');sound(r32(expected,'sprites',44*sprite),r32(expected,'sprites',44*sprite+4))
    return expected,ef,calls
def callbacks(case):
    def service(machine,pc,seen):
        if pc not in (0x28710,0x2b369,0x34f79,0x562e5,0x34f76):return
        def reg(n):return machine.reg_read(REG[n])
        def word(at):return unpack_from('<I',machine.mem_read(at,4))[0]
        sp=reg('esp')
        if pc==0x562e5:seen.append(('rng',))
        elif pc==0x34f76:
            xptr,yptr=reg('ecx'),word(sp+4)
            seen.append(('positioned',reg('eax'),reg('edx'),reg('ebx'),xptr,yptr,word(sp+8),s32(word(xptr)),s32(word(yptr))))
        else:
            resume=word(sp)
            if pc==0x28710:
                seen.append(('sector',s32(reg('eax'))));changes=dict(eax=0xfeed1982)
                for name,key in (('near_wall','activate_wall'),('near_sprite','activate_sprite')):
                    if key in case:machine.mem_write(ADDR[name],pack('<h',case[key]))
            elif pc==0x2b369:
                seen.append(('dispatch',s16(reg('eax'))));changes=dict(eax=0xfeedc003)
                for name,key in (('near_wall','dispatch_wall'),('near_sprite','dispatch_sprite')):
                    if key in case:machine.mem_write(ADDR[name],pack('<h',case[key]))
                # Deliberate synthetic ABI stress: memory changes while ECX is
                # preserved. This does not claim the real dispatcher writes it.
                if 'dispatch_event' in case:machine.mem_write(FRAME+20,pack('<I',case['dispatch_event']))
            else:
                seen.append(('sound',reg('eax'),s32(reg('edx')),s32(reg('ebx')),reg('ecx')))
                changes=dict(eax=0xa5a52b19,ebx=0xcafe0103,ecx=0xabc35179,edx=0x97123525)
                if 'play_sprite' in case:machine.mem_write(ADDR['near_sprite'],pack('<h',case['play_sprite']))
            for n,v in dict(changes,flags=0x846,esp=sp+4).items():machine.reg_write(REG[n],v)
            machine.reg_write(UC_X86_REG_EIP,resume)
    return service
def replay(memory,code,case,private=False):
    initial,arrays,expected,frame,ef,wanted=state(case)
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory));uc.mem_write(PRIVATE if private else ENTRY,code)
    uc.mem_write(FRAME,bytes(frame)+b'\x93'*48)
    for n,v in arrays.items():uc.mem_write(ADDR[n],bytes(v))
    for n,v in initial.items():uc.reg_write(REG[n],v)
    start,stop=ENTRY,END
    if private:
        uc.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-(CALLER+5))+b'\x83\xc4\x10')
        uc.reg_write(REG['esp'],FRAME+12)
        # This isolated suffix oracle supplies the post-query tables.
        # Exercise the real prologue, then enter the activation suffix.
        # check_player_interaction executes the whole call without a skip.
        uc.emu_start(CALLER,PRIVATE+3,count=3)
        assert uc.reg_read(UC_X86_REG_EIP)==PRIVATE+3 and uc.reg_read(REG['esp'])==FRAME
        start,stop=PRIVATE+3+PREFIX_SIZE,CALLER+8
    seen=[];service=callbacks(case)
    handoff=[]
    def hook(machine,pc,size,data):
        if private and pc==PRIVATE+3+PREFIX_SIZE+(END-ENTRY):
            handoff.append({n:machine.reg_read(r) for n,r in REG.items()})
        service(machine,pc,seen)
    uc.hook_add(UC_HOOK_CODE,hook);uc.emu_start(start,stop,count=1200)
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    assert uc.reg_read(REG['esp'])==(FRAME+28 if private else FRAME),case
    assert seen==wanted,(case,seen,wanted)
    if private:
        assert len(handoff)==1 and handoff[0]['esp']==FRAME,(case,'activation exit')
        assert uc.reg_read(REG['esi'])==initial['esi'],(case,'player')
        assert uc.reg_read(REG['ebp'])==handoff[0]['ebp'],(case,'live EBP')
        assert bytes(uc.mem_read(FRAME,8))==bytes(ef[:8]),(case,'coordinates')
        assert bytes(uc.mem_read(FRAME+8,4))==pack('<I',CALLER+5),(case,'return slot')
        assert bytes(uc.mem_read(FRAME+12,16))==bytes(ef[12:28]),(case,'formal frame suffix')
        assert bytes(uc.mem_read(FRAME+28,48))==b'\x93'*48,(case,'caller guard')
    else:assert bytes(uc.mem_read(FRAME,76))==bytes(ef)+b'\x93'*48,(case,'frame')
    for n,v in expected.items():assert bytes(uc.mem_read(ADDR[n],len(v)))==bytes(v),(case,n)
    return dict(registers=handoff[0] if private else {n:uc.reg_read(r) for n,r in REG.items()},calls=seen,frame=bytes(uc.mem_read(FRAME,28)).hex(),tables={n:sha256(bytes(uc.mem_read(ADDR[n],len(v)))).hexdigest() for n,v in arrays.items()})
def cases():
    out=[]
    for event in (0,0x567,0x568,0xfeed0567,0xa55a0568,0xffffffff):
        for p in (0,15):out.append(dict(event=event,player=p))
    for latch in (0x400,0xffff,0xfbff):out.append(dict(latch=latch))
    for sector,hitag in ((-1,0),(0,0),(1023,0x8000),(1,1),(1,0xff)):out.append(dict(near_sector=sector,sector_hitag=hitag))
    for wall,tag in ((-1,2),(0,2),(8191,2),(1,0x102), (1,-32768)):out.append(dict(near_wall=wall,wall_tag=tag))
    for tag in (-32768,-1,0,32767):out.append(dict(wall_hitag=tag))
    for tile in (0x567,0x568,0x3aa,-1,-32768,0):out.append(dict(tile=tile))
    for lotag in (4,0xab04,0xab05,0x8004):out.append(dict(sprite_lotag=lotag))
    for sprite in (-1,0,4095):out.append(dict(near_sprite=sprite))
    for coordinates in ((-1,-3,0,0),(2147483647,-2147483648,1,-1),(-2147483648,2147483647,-1,1)):
        x,y,nx,ny=coordinates;out.append(dict(x=x,y=y,next_x=nx,next_y=ny))
    for more in (dict(activate_wall=5,activate_sprite=6),dict(dispatch_wall=5,dispatch_sprite=6),dict(tile=0x3aa,play_sprite=4),dict(dispatch_event=0x567,event=0x568),dict(dispatch_event=0x568,event=0x567),dict(near_wall=-1,tile=0x3aa,play_sprite=4)):
        out.append(more)
    for ebp in (0,0xffffffff,0x80000000):
        out.extend((dict(ebp=ebp,latch=0x400),dict(ebp=ebp,near_wall=-1,near_sprite=-1),
                    dict(ebp=ebp,next_x=-314159,near_sprite=-1),
                    dict(ebp=ebp,next_x=2147483647,sprite_lotag=5)))
    return out
def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner_start,owner_size=0x2b3ed,4176
    owner=ref[owner_start+0x25600:owner_start+0x25600+owner_size]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pactiv.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(ref)['pointers'];refs=pointer_range(pointers,owner_start,owner_size)
    (symbol,a,b,address),=binder.SECTIONS
    body,fields=binder.bind_section(blob,symbol,address,{})
    assert (address,b-a,len(fields))==(ENTRY-PREFIX_SIZE,END-ENTRY+PREFIX_SIZE,118)
    assert sum(f[2] for f in binder.MODEL['fixups'])==22
    verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
    at=address-owner_start
    mixed=bytearray(owner)
    mixed[at:at+len(body)]=body
    assert mixed==owner
    refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
    refs.update({at+p:v+DS for p,v in fields.items()})
    # The former split sources are independent checks, with no placement.
    for module,unit in ((midpoint,'pactfld'),(tiles,'pactile')):
        obj=(build/(unit+'.obj')).read_bytes()
        for symbol,a,b,address in module.SECTIONS:
            control,old=module.bind_section(obj,symbol,address,{})
            start=address-ENTRY+PREFIX_SIZE
            assert control==body[start:start+b-a]
            assert old=={p-start:v for p,v in fields.items() if start<=p<start+b-a}
    assert refs==pointer_range(pointers,owner_start,owner_size) and len(refs)==305
    memory=image(ref)
    original=load(owner[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    placed=load(mixed[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    private,fields=bind_leaf_details(blob,'update_player_activation_',binder.DATA,address=PRIVATE,functions=binder.FUNCTIONS)
    assert len(private)==1683
    assert private[:3]==bytes.fromhex('83ec08')
    assert private[-4:]==bytes.fromhex('83c408c3')
    private=load(private,{at:v+DS for at,v in fields.items()})
    for case in cases():
        before=replay(memory,original,case);after=replay(memory,placed,case);proposal=replay(memory,private,case,True)
        assert before==after
        assert before['registers']==proposal['registers'],case
        assert before['tables']==proposal['tables'] and before['calls']==proposal['calls']
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    ops=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(original,ENTRY));variants=[]
    ins=next(i for i in ops if i.mnemonic=='cmp' and i.op_str=='ecx, 0x568')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-4:ins.address-ENTRY+ins.size]=pack('<I',0xfeed0568)
    variants.append((bad,dict(event=0xfeed0568)))
    ins=next(i for i in ops if i.mnemonic=='sar' and i.op_str=='ecx, 1')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]^=0x10
    variants.append((bad,dict(x=-1,y=-3,next_x=0,next_y=0)))
    ins=next(i for i in ops if i.mnemonic=='mov' and i.op_str=='byte ptr [eax + '+hex(ADDR['sprites']+40)+'], dl')
    bad=bytearray(original);bad[ins.address-ENTRY+ins.size-4:ins.address-ENTRY+ins.size]=pack('<I',ADDR['sprites']+41)
    variants.append((bad,dict(tile=0x3aa)))
    ins=next(i for i in ops if i.mnemonic=='cmp' and i.op_str=='dword ptr [esp + 0x14], 0x567')
    bad=bytearray(original);assert bad[ins.address-ENTRY+3]==0x14
    bad[ins.address-ENTRY+3]=0x10
    variants.append((bad,dict(event=0x568,dispatch_event=0x567)))
    ins=next(i for i in ops if i.mnemonic=='mov' and i.op_str=='ecx, dword ptr [esp + 0x14]')
    bad=bytearray(original);assert bad[ins.address-ENTRY+1]==0x4c
    bad[ins.address-ENTRY+1]=0x54
    variants.append((bad,dict(event=0x568)))
    ins=next(i for i in ops if i.mnemonic=='xor' and i.op_str=='dh, dh')
    bad=bytearray(original);bad[ins.address-ENTRY:ins.address-ENTRY+2]=b'\x90\x90'
    variants.append((bad,dict(sprite_lotag=0xab04)))
    # A latched player must skip the entire phase, including sprite use.
    latch=next(i for i in ops if i.mnemonic=='jne' and i.op_str==hex(END))
    sprite=next(i for i in ops if i.mnemonic=='mov' and i.op_str.startswith('cx, word ptr ['))
    bad=bytearray(original)
    pack_into('<i',bad,latch.address-ENTRY+latch.size-4,sprite.address-latch.address-latch.size)
    variants.append((bad,dict(latch=0x400)))
    for n,(bad,case) in enumerate(variants):
        try:replay(memory,bytes(bad),case)
        except AssertionError:pass
        else:raise AssertionError('Activation oracle accepted mutation '+str(n))
    print('PASS:537 C bytes,33 DATA,8 calls;63 original/placed/private register handoffs,16B suffix;7 mutations;defined inherited event,wrapped coordinates,low-byte clears;RNG/RET8 sound execute;sector/dispatch/play_sound ABI stubs')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
