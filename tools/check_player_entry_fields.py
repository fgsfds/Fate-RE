"""Independent entry-field values, complete phase and custom-register CALL ABI."""
from pathlib import Path
from hashlib import sha256
from struct import pack,unpack_from
import argparse
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP
from check_player_entry import REG,FRAME,PRIVATE,CALLER,load
from check_start_hook import DS,image
from le_fixups import read_le_fixups,pointer_range
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_entry_fields as binder

def signed(v,bits):return (v+(1<<(bits-1)))%(1<<bits)-(1<<(bits-1))
def add_flags(a,b,old):
    full=a+b;r=full&0xffffffff
    return ((old&~0x8d5)|int(full>0xffffffff)|((int((r&255).bit_count()%2==0))<<2)
            |((int(bool((a^b^r)&16)))<<4)|((int(r==0))<<6)|((r>>31)<<7)
            |((int(bool((~(a^b)&(a^r))&0x80000000)))<<11))

def execute(memory,code,address,initial,slot,value,buttons,private=False,input_player=None,store_input=False):
    machine=Uc(UC_ARCH_X86,UC_MODE_32);machine.mem_map(0,len(memory));machine.mem_write(0,bytes(memory))
    machine.mem_write(address,bytes(code))
    machine.mem_write(DS+binder.DATA['_entry_setup_deferred']+slot,pack('<H',value&65535))
    player=signed(initial['eax'],16) if input_player is None else input_player
    machine.mem_write(DS+binder.DATA['_entry_setup_inputs']+5*player+3,pack('<H',buttons))
    frame=b'\x67'*28+b'\x93'*32;machine.mem_write(FRAME,frame)
    for name,v in initial.items():machine.reg_write(REG[name],v)
    if private:
        machine.mem_write(CALLER,b'\xe8'+pack('<i',address-(CALLER+5))+(b'\x8d\x64\x24\x18' if store_input else b''))
        machine.reg_write(REG['esp'],FRAME+4);start,stop=CALLER,CALLER+(9 if store_input else 5)
    else:start,stop=address,address+len(code)
    machine.emu_start(start,stop,count=64)
    assert machine.reg_read(UC_X86_REG_EIP)==stop
    result={name:machine.reg_read(reg) for name,reg in REG.items()}
    assert result['esp']==(FRAME+(28 if store_input else 4) if private else FRAME)
    if private:
        wanted=bytearray(frame)
        if store_input:wanted[24:28]=pack('<I',initial['edx'])
        assert bytes(machine.mem_read(FRAME+4,56))==bytes(wanted[4:])
    return result,bytes(machine.mem_read(FRAME,60))

def main(exe,build):
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pentfld.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(reference)['pointers'];mixed=bytearray(owner);total=data=0
    for symbol,a,b,address in binder.SECTIONS:
        body,refs=binder.bind_section(blob,symbol,address,{})
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={})
        at=address-0x2b3ed;assert body==owner[at:at+len(body)]
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(refs)
    assert (total,data)==(22,1) and mixed==owner
    memory=image(reference);phase=load(owner[9:42],pointer_range(pointers,0x2b3f6,33))
    placed=load(mixed[9:42],pointer_range(pointers,0x2b3f6,33))
    names=[row[2] for row in binder.MODEL['publics']]
    private={}
    for symbol,a,b,address in binder.SECTIONS:
        n=max(n for n,row in enumerate(binder.MODEL['publics']) if row[1]<=a)
        name=names[n];code,refs=bind_leaf_details(blob,name,binder.DATA,address=PRIVATE,functions={})
        assert len(code)==b-a+1 and code[-1:]==b'\xc3'
        private[symbol]=load(code,{at:v+DS for at,v in refs.items()})
    cases=0
    for raw in (0,15,0xffff,0x8000,0x7fff,0xa5510000,0xdead000f,0xbeefffff):
      player=signed(raw,16);slot=2*player
      for value in (-32768,-1,0,1,32767):
       for carry in (0,0xffff1357,0xa57c2468):
        buttons=(raw^value^0xf123)&65535
        initial=dict(eax=raw,ebx=0x9bac2461,ecx=0x7ab63957,edx=carry,esi=0x8a9b1035,edi=player&0xffffffff,ebp=slot&0xffffffff,esp=FRAME,flags=0x8d7)
        before,frame=execute(memory,phase,0x2b3f6,initial,slot,value,buttons)
        after,af=execute(memory,placed,0x2b3f6,initial,slot,value,buttons)
        assert before==after and frame==af
        expected=dict(initial,eax=(player*5)&0xffffffff,edi=player&0xffffffff,esi=raw,ebp=slot&0xffffffff,edx=value&0xffffffff)
        expected['flags']=add_flags((player*4)&0xffffffff,player&0xffffffff,initial['flags'])
        assert before==expected,(raw,value,carry,before,expected)
        assert unpack_from('<I',frame,24)[0]==(carry&0xffff0000)|buttons
        for symbol,a,b,address in binder.SECTIONS:
            code=load(owner[address-0x2b3ed:address-0x2b3ed+b-a],pointer_range(pointers,address,b-a))
            orig,of=execute(memory,code,address,initial,slot,value,buttons)
            actual,pf=execute(memory,private[symbol],PRIVATE,initial,slot,value,buttons,True)
            actual['esp']=FRAME
            assert actual==orig,(symbol,raw,value,actual,orig)
        cases+=1
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    ops=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(phase,0x2b3f6))
    initial.update(eax=0xffff,edi=0xffffffff,ebp=0xfffffffe,edx=0xffff1357)
    expected,ef=execute(memory,phase,0x2b3f6,initial,-2,-1,0xf123)
    variants=[]
    for mnemonic,operand,field,value in (
        ('mov','esi, eax',0,0x90),
        ('movsx','edi, ax',1,0xb7),
        ('shl','eax, 2',2,3),
        ('lea','ebp, [edi + edi]',2,0x7f),
        ('movsx',None,1,0xb7)):
        ins=next(i for i in ops if i.mnemonic==mnemonic and (i.op_str==operand if operand else i.op_str.startswith('edx,')))
        bad=bytearray(phase)
        if mnemonic=='mov':bad[ins.address-0x2b3f6:ins.address-0x2b3f6+2]=b'\x90\x90'
        else:bad[ins.address-0x2b3f6+field]=value
        variants.append(bad)
    for bad in variants:
        actual,af=execute(memory,bad,0x2b3f6,initial,-2,-1,0xf123)
        assert actual!=expected or af!=ef,'Entry oracle accepted semantic mutation'
    print(f'PASS:22 C bytes,1 DATA;{cases} original/placed complete entry cases and {cases*4} private CALL ABI comparisons;5 semantic mutations;signed indexes, wrapped offsets, upper EDX frame carry')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
