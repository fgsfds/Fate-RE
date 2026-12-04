"""Complete 33-byte entry setup and DX carry / genuine suffix CALL contracts."""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
import argparse
from check_player_entry_fields import execute,signed,add_flags
from check_player_entry import FRAME,PRIVATE,load
from check_start_hook import DS,image
from le_fixups import read_le_fixups,pointer_range
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_entry_fields as fields
import bind_player_entry_input as binder

def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner=ref[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    pointers=read_le_fixups(ref)['pointers'];mixed=bytearray(owner);claimed=set();total=data=0
    for module,unit in ((fields,'pentfld'),(binder,'pentinp')):
        obj=(build/(unit+'.obj')).read_bytes();module.verify_context(obj)
        for symbol,a,b,address in module.SECTIONS:
            code,refs=module.bind_section(obj,symbol,address,{})
            at=address-0x2b3ed;assert not claimed.intersection(range(at,at+len(code)))
            claimed.update(range(at,at+len(code)));assert code==owner[at:at+len(code)]
            mixed[at:at+len(code)]=code;total+=len(code);data+=len(refs)
            verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
    assert (total,data)==(33,2) and mixed==owner and claimed==set(range(9,42))
    blob=(build/'pentinp.obj').read_bytes();private={}
    for name in binder.PUBLICS:
        code,refs=bind_leaf_details(blob,name,binder.DATA,address=PRIVATE,functions={})
        private[name]=load(code,{at:v+DS for at,v in refs.items()})
    assert len(private['entry_input_word_'])==8 and len(private['entry_store_input_'])==5
    memory=image(ref);original=load(owner[9:42],pointer_range(pointers,0x2b3f6,33))
    placed=load(mixed[9:42],pointer_range(pointers,0x2b3f6,33));count=0
    for raw in (0,15,0xffff,0x8000,0x7fff,0xa5510000,0xdead000f,0xbeefffff):
      player=signed(raw,16);slot=2*player
      for buttons in (0,1,0x1000,0x8000,0xffff,0xf123):
       for carry in (0,0x1234,0xffff0000,0xa57c1357):
        value=signed(buttons,16)
        initial=dict(eax=raw,ebx=0x9bac2461,ecx=0x7ab63957,edx=carry,esi=0x8a9b1035,edi=0xb6551038,ebp=0xface5317,esp=FRAME,flags=0x8d7)
        expected=dict(initial,eax=(player*5)&0xffffffff,edi=player&0xffffffff,esi=raw,ebp=slot&0xffffffff,edx=value&0xffffffff)
        expected['flags']=add_flags((player*4)&0xffffffff,player&0xffffffff,initial['flags'])
        before,bf=execute(memory,original,0x2b3f6,initial,slot,value,buttons)
        after,af=execute(memory,placed,0x2b3f6,initial,slot,value,buttons)
        assert before==after==expected and bf==af
        word=(carry&0xffff0000)|buttons;assert unpack_from('<I',af,24)[0]==word
        for name,a,b,address in binder.SECTIONS:
            store=address==0x2b40c;public='entry_store_input_' if store else 'entry_input_word_'
            args=dict(initial,eax=(player*5)&0xffffffff,edx=word if store else carry)
            code=load(owner[address-0x2b3ed:address-0x2b3ed+b-a],pointer_range(pointers,address,b-a))
            orig,of=execute(memory,code,address,args,slot,value,buttons,input_player=player)
            got,gf=execute(memory,private[public],PRIVATE,args,slot,value,buttons,True,input_player=player,store_input=store)
            got['esp']=FRAME;assert orig==got and gf[4:]==of[4:]
            wanted=dict(args,edx=word);assert orig==wanted
            assert unpack_from('<I',of,24)[0]==(word if store else 0x67676767)
        count+=1
    variants=[]
    for offset,changed in ((12,0x90),(25,0x14),(22,0x88)):
        bad=bytearray(original);bad[offset]=changed;variants.append(bad)
    for bad in variants:
        got,gf=execute(memory,bad,0x2b3f6,initial,slot,value,buttons)
        assert got!=expected or gf!=bf,'Input oracle accepted semantic mutation'
    print(f'PASS:11 input C bytes,1 DATA;33/33 combined entry bytes,2 DATA;{count} original/placed complete entry cases;{count*2} DX-result/24B-suffix private CALL comparisons;3 semantic mutations;full EDX carry and frame guards')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
