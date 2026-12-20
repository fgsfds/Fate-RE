"""Independent ordered weapon/input oracle with real inventory scans by default."""
from pathlib import Path
import argparse
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
from check_player_entry import load
import bind_player_weapon_sections as binder
from struct import pack,pack_into,unpack_from
from hashlib import sha256
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_start_hook import DS,image
from verify_c_leaf import TARGET_SHA256
ENTRY,END,PRIVATE,FRAME,CALLER=0x2c27a,0x2c433,0x3fc000,0x3fe100,0x3fee00
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,flags=UC_X86_REG_EFLAGS)
ADDR={n:DS+v for n,v in dict(keys=0x6793c,primary_key=0x13643,secondary_key=0x1364f,charge_key=0x13652,mode=0x62f1c,previous=0x6306c,selected=0x2be2,action=0x2bdc,disabled=0x2bfc,status=0x2261,primary=0x2277,alternate=0x2287,available=0x2267,charge=0x12c28,speed=0x225f,recommendation=0x770c8).items()}
def s32(v):return (v+2**31)%2**32-2**31
def s16(v):return (v+32768)%65536-32768
def word(t,n,p=0):return unpack_from('<h',t[n],2*p)[0]
def uword(t,n,p=0):return unpack_from('<H',t[n],2*p)[0]
def setword(t,n,v,p=0):pack_into('<H',t[n],2*p,v&65535)
def inventory(t):
    result=0
    for slot in range(7,-1,-1):
        if word(t,'available',slot)==1 and (word(t,'primary',slot)>0 or word(t,'alternate',slot)>0):result=slot;break
    pack_into('<i',t['recommendation'],0,result)
def mutate(t,case):
    for n,key in (('primary_key','after_primary_key'),('secondary_key','after_secondary_key'),('charge_key','after_charge_key')):
        if key in case:t[n][0]=case[key]
    if 'after_selected' in case:setword(t,'selected',case['after_selected'])
    if 'after_charge' in case:setword(t,'charge',case['after_charge'])
    if 'after_primary' in case:setword(t,'primary',case['after_primary'],max(0,word(t,'selected')))
    if 'after_alternate' in case:setword(t,'alternate',case['after_alternate'],max(0,word(t,'selected')))
    if 'after_key' in case:t['keys'][case['after_key']]=0x80
def state(case):
    p=case.get('player',0);selected=case.get('selected',1);assert 0<=p<16 and -1<=selected<8
    arrays=dict(keys=bytearray(256),primary_key=bytearray([case.get('primary_key',1)]),secondary_key=bytearray([case.get('secondary_key',2)]),charge_key=bytearray([case.get('charge_key',3)]),mode=bytearray(b'\x73'*16),previous=bytearray(b'\x69'*32),primary=bytearray(pack('<8h',*([0]*8))),alternate=bytearray(pack('<8h',*([0]*8))),available=bytearray(pack('<8h',*case.get('availability',(1,)*8))),recommendation=bytearray(pack('<I',0xa57c1395)))
    for n,v in dict(selected=selected,action=0x357,disabled=0,status=1,charge=256,speed=9).items():arrays[n]=bytearray(pack('<H',case.get(n,v)&65535))
    setword(arrays,'primary',case.get('primary_stock',0),max(0,selected));setword(arrays,'alternate',case.get('alternate_stock',0),max(0,selected))
    if 'other_stock' in case:setword(arrays,'primary',case['other_stock'],7)
    arrays['mode'][p]=case.get('mode',1);setword(arrays,'previous',case.get('previous',0),p)
    for name,flag in (('primary_key','primary_pressed'),('secondary_key','secondary_pressed'),('charge_key','charge_pressed')):
        arrays['keys'][arrays[name][0]]=case.get(flag,0)
    expected={n:bytearray(v) for n,v in arrays.items()};calls=[]
    def refresh():
        calls.append(('refresh',))
        if case.get('mutate_refresh'):mutate(expected,case)
        inventory(expected)
    key=expected['primary_key'][0]
    if expected['keys'][key]:
        if word(expected,'selected')==0:expected['keys'][key]=0
        slot=word(expected,'selected')
        if slot==1 and word(expected,'primary',slot)<=0:setword(expected,'action',2)
        if word(expected,'disabled')==0:
            slot=word(expected,'selected')
            if slot<1:setword(expected,'action',1)
            else:
                if word(expected,'primary',slot)>0:setword(expected,'action',1)
                slot=word(expected,'selected')
                if word(expected,'primary',slot)==0 and word(expected,'alternate',slot)==0:refresh()
    key=expected['secondary_key'][0]
    if expected['keys'][key]:
        expected['keys'][key]=0;slot=word(expected,'selected')
        if slot<1:setword(expected,'action',2)
        else:
            if word(expected,'alternate',slot)>0:setword(expected,'action',2)
            slot=word(expected,'selected')
            if word(expected,'primary',slot)==0 and word(expected,'alternate',slot)==0:refresh()
    key=expected['charge_key'][0]
    if expected['keys'][key]:setword(expected,'charge',uword(expected,'charge')+16)
    elif uword(expected,'charge')>256:
        setword(expected,'speed',min(uword(expected,'charge')>>8,4));setword(expected,'charge',256);setword(expected,'action',3)
    buttons=case.get('buttons',0)
    if buttons&0x1000>uword(expected,'previous',p)&0x1000 and word(expected,'status')==1:
        expected['mode'][p]=(expected['mode'][p]+1)&255
        if expected['mode'][p]>3:expected['mode'][p]=1
    setword(expected,'previous',buttons,p)
    frame=bytearray(b'\x67'*28);pack_into('<I',frame,24,(case.get('upper',0xa57c0000)&0xffff0000)|buttons)
    initial=dict(eax=0x8a9b1035,ebx=0x9bac2461,ecx=0x7ab63957,edx=0xa5c90018,esi=0xa5510000|p,edi=0xdab10536,ebp=0x7fac1982,esp=FRAME,flags=0x8d7)
    return initial,arrays,expected,frame,calls
def replay(memory,code,case,private=False):
    initial,arrays,expected,frame,wanted=state(case)
    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory));uc.mem_write(PRIVATE if private else ENTRY,code)
    uc.mem_write(FRAME,bytes(frame)+b'\x93'*48)
    for n,v in arrays.items():uc.mem_write(ADDR[n],bytes(v))
    for n,v in initial.items():uc.reg_write(REG[n],v)
    start,stop=ENTRY,END
    if private:
        uc.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-(CALLER+5))+b'\x83\xc4\x18')
        uc.reg_write(REG['esp'],FRAME+4);start,stop=CALLER,CALLER+8
    seen=[]
    def hook(machine,pc,size,data):
        if pc!=0x2944b:return
        seen.append(('refresh',))
        if not case.get('mutate_refresh'):return
        table={n:bytearray(machine.mem_read(ADDR[n],len(v))) for n,v in arrays.items()}
        mutate(table,case);inventory(table)
        for n,v in table.items():machine.mem_write(ADDR[n],bytes(v))
        sp=machine.reg_read(REG['esp']);resume=unpack_from('<I',machine.mem_read(sp,4))[0]
        for n,v in dict(eax=0xfeed1982,flags=0x846,esp=sp+4).items():machine.reg_write(REG[n],v)
        machine.reg_write(UC_X86_REG_EIP,resume)
    uc.hook_add(UC_HOOK_CODE,hook);uc.emu_start(start,stop,count=1200)
    assert uc.reg_read(UC_X86_REG_EIP)==stop and uc.reg_read(REG['esp'])==(FRAME+28 if private else FRAME),case
    assert seen==wanted,(case,seen,wanted)
    if private:
        for n in ('esi','ebp'):assert uc.reg_read(REG[n])==initial[n],(case,n)
        assert bytes(uc.mem_read(FRAME+4,72))==bytes(frame[4:])+b'\x93'*48,(case,'formal suffix')
    else:assert bytes(uc.mem_read(FRAME,76))==bytes(frame)+b'\x93'*48,(case,'frame')
    for n,v in expected.items():assert bytes(uc.mem_read(ADDR[n],len(v)))==bytes(v),(case,n)
    return dict(registers={n:uc.reg_read(r) for n,r in REG.items()},calls=seen,frame=bytes(uc.mem_read(FRAME,28)).hex(),tables={n:sha256(bytes(uc.mem_read(ADDR[n],len(v)))).hexdigest() for n,v in arrays.items()})
def cases():
    out=[]
    for selected in (-1,0,1,7):
        for primary,alternate in ((0,0),(1,0),(0,1),(-1,0),(0,-1),(32767,-32768)):
            for pressed in ('primary_pressed','secondary_pressed'):
                out.append(dict(selected=selected,primary_stock=primary,alternate_stock=alternate,**{pressed:0x80}))
    for charge in (0,256,257,0x400,0x500,0xfff0,0xffff):
        for pressed in (0,0x80):out.append(dict(charge=charge,charge_pressed=pressed))
    for mode in (0,1,2,3,255):
        for previous,buttons,status in ((0,0x1000,1),(0x1000,0x1000,1),(0x1000,0,1),(0,0x1000,0),(0,0xf123,1)):
            out.append(dict(mode=mode,previous=previous,buttons=buttons,status=status,player=15))
    for more in (dict(primary_key=2,secondary_key=2,charge_key=2,primary_pressed=1,secondary_pressed=1,charge_pressed=1,selected=0),dict(primary_pressed=1,secondary_pressed=1),dict(primary_pressed=1,disabled=1),dict(primary_pressed=1,other_stock=5),dict(primary_pressed=1,other_stock=5,availability=(1,1,1,1,1,1,1,2)),dict(primary_pressed=1,mutate_refresh=True,after_selected=7,after_alternate=3,secondary_pressed=1),dict(primary_pressed=1,mutate_refresh=True,after_secondary_key=9,after_charge_key=9,after_key=9,after_charge=0x500),dict(primary_pressed=1,mutate_refresh=True,after_selected=0,after_primary_key=2,after_charge=257)):
        out.append(more)
    return out
def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner_start,owner_size=0x2b3ed,4176
    owner=ref[owner_start+0x25600:owner_start+0x25600+owner_size]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pweap.obj').read_bytes();binder.verify_context(blob)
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
    assert (total,data,calls)==(441,40,2) and mixed==owner
    assert refs==pointer_range(pointers,owner_start,owner_size) and len(refs)==305
    memory=image(ref)
    original=load(owner[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    placed=load(mixed[ENTRY-owner_start:END-owner_start],pointer_range(pointers,ENTRY,END-ENTRY))
    private,fields=bind_leaf_details(blob,'update_player_weapon_tail_',binder.DATA,address=PRIVATE,functions=binder.FUNCTIONS)
    assert len(private)==442 and private[:2]==bytes.fromhex('31c0') and private[-1:]==b'\xc3'
    assert sha256(ref[0x2944b+0x25600:0x2944b+0x25600+81]).hexdigest()=='72ed1dd14670fd9a1a1d0e98fca176a1e946ad6283f7e150d74d7b36c8c15db2'
    private=load(private,{at:v+DS for at,v in fields.items()})
    assert len(placed) == 441
    scenarios = cases()
    for case in scenarios:
        before=replay(memory,original,case);after=replay(memory,placed,case);proposal=replay(memory,private,case,True)
        assert before==after
        assert before['tables']==proposal['tables'] and before['calls']==proposal['calls']

    mutation_checks(memory,original)
    print(f'PASS: 441 C bytes, 40 LE sites, two calls, {len(scenarios)} original/placed/private '
          'weapon cases, real and stubbed inventory, six semantic mutations')

def mutation_checks(memory,original):
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    ops=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(original,ENTRY))
    variants=[]
    # Unsigned charge wrap, strict release threshold and cap, rising mode edge,
    # byte wrap and full input word are separate observable contracts.
    predicates=[
      (lambda i:i.mnemonic=='add' and i.op_str.endswith(', 0x10'),-1,0x20,dict(charge=0xfff0,charge_pressed=0x80)),
      (lambda i:i.mnemonic=='cmp' and i.op_str=='eax, 0x100',-2,2,dict(charge=257)),
      (lambda i:i.mnemonic=='cmp' and i.op_str=='eax, 4',-1,5,dict(charge=0x500)),
      (lambda i:i.mnemonic=='cmp' and i.op_str=='edx, 3',-1,4,dict(mode=3,buttons=0x1000)),
    ]
    for predicate,offset,value,case in predicates:
        ins=next(i for i in ops if predicate(i))
        bad=bytearray(original);bad[ins.address-ENTRY+ins.size+offset]=value
        variants.append((bad,case))
    # Saving only the mode bit, or using the wrong inherited frame word,
    # must be detected even when the mode update itself is unchanged.
    ins=next(i for i in reversed(ops) if i.mnemonic=='mov' and i.op_str=='edx, dword ptr [esp + 0x18]')
    for offset in (0x14,0x10):
        bad=bytearray(original);bad[ins.address-ENTRY+ins.size-1]=offset
        variants.append((bad,dict(buttons=0xf123,mode=2)))
    for n,(bad,case) in enumerate(variants):
        try:replay(memory,bytes(bad),case)
        except AssertionError:pass
        else:raise AssertionError('Weapon oracle accepted mutation '+str(n))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
