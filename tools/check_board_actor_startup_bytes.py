"""Check the actor131 byte leaf, excluded return and real calling ABI."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import bind_board_actor as group
import check_board_actor_groups as base
from check_start_hook import DS, image
from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
import verify_c_leaf as v

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('exe','build','output'): p.add_argument('--'+name,type=Path,required=True)
    args = p.parse_args()
    exe = args.exe.read_bytes()
    assert hashlib.sha256(exe).hexdigest() == TARGET_SHA256
    layout = group.SCALAR_LAYOUT
    phase, = layout['phases']
    symbol,public,address = phase['symbol'],layout['context']['public'],0x2300b
    blob = (args.build/'actbytes.obj').read_bytes()
    raw,data = v.bind_leaf_details(blob,symbol,v.DATA_OFFSETS,address=address)
    assert len(raw)==20 and data=={5:0x7ecb6,15:0x7eac1}
    assert raw==exe[address+0x25600:address+0x25600+20]
    v.verify_leaf_relocations(raw,data,read_le_fixups(exe)['pointers'],address)
    values = {k:DS+n for k,n in v.DATA_OFFSETS.items()}
    loaded,_ = v.bind_leaf_details(blob,symbol,values,address=address)
    natural,bindings = v.bind_leaf_details(blob,public,values,address=0x50000)
    assert natural==loaded+b'\xc3' and len(bindings)==2
    original = image(exe); cases=[]
    for slot in (0,131,500):
        for upper,flags in ((0,0x202),(1,0xad7),(0x8000,0x202),(0xffff,0xad7)):
            memory,regs = base.seed(original,7)
            regs = (upper<<16|slot,*regs[1:])
            expected_regs=list(regs); expected_regs[3]=slot
            writes=[(DS+0x7ecb6+slot,1,5),(DS+0x7eac1+slot,1,6)]
            changed=bytearray(memory)
            for where,width,value in writes: changed[where:where+width]=value.to_bytes(width,'little')
            expected=(bytes(changed[DS:DS+base.DATA_SIZE]),writes,tuple(expected_regs),flags)
            observed=base.execute(memory,regs,flags,original[address:address+20],address)
            placed=base.execute(memory,regs,flags,loaded,address)
            called=base.execute(memory,regs,flags,natural,0x50000,function=True)
            assert observed[:4]==placed[:4]==called[:4]==expected
            assert observed[4]==placed[4]==called[4]==0
            if slot==131 and upper==1:
                for offset in (0,10):
                    wrong=bytearray(loaded);wrong[offset:offset+3]=bytes.fromhex('89c290')
                    assert base.execute(memory,regs,flags,bytes(wrong),address)[:4]!=expected
                for offset in (9,19):
                    wrong=bytearray(loaded);wrong[offset]^=1
                    assert base.execute(memory,regs,flags,bytes(wrong),address)[:2]!=expected[:2]
            cases.append(dict(slot=slot,upper_eax=upper,flags=flags))
    def reject(changed,message):
        try: v.bind_leaf_details(changed,symbol,v.DATA_OFFSETS,address=address)
        except ValueError as error: assert message in str(error),str(error)
        else: raise AssertionError(message)
    reject(mutate_public_byte(blob,public,20,mask=0x53),'complete context digest')
    unchanged,count=rewrite_fixup(blob,lambda f:False,lambda f:f)
    assert count==0 and v.bind_leaf_details(unchanged,symbol,v.DATA_OFFSETS,address=address)==(raw,data)
    for site in (5,15):
        changed,did_change=rewrite_fixup(blob,lambda f:f.segment==1 and f.offset==site,
                                       lambda f:replace(f,target=(2,3-f.target[1])))
        assert did_change
        reject(changed,'complete fixup records')
    _,body,_=base.bind_production(exe,args.build)
    begin,size=group.LAYOUT['original_address'],group.LAYOUT['original_size'];whole=[]
    for seed in (0,0xdeadbeef):
        memory,regs=base.seed(original,seed)
        expected=base.execute(memory,regs,0xad7,original[begin:begin+size],begin,function=True,full=True)
        placed=base.execute(memory,regs,0xad7,body,begin,function=True,full=True)
        assert placed==expected and len(placed[1])==3079
        whole.append(dict(seed=seed,ordered_writes=len(placed[1])))
    report=dict(status='PASS',placed_c_bytes=20,DATA_sites=2,abi_cases=cases,
                controls=['excluded_return','typed_DATA_targets','full_EAX_index','byte_values'],
                whole_original_placed=whole)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS:20 exact C bytes;2 DATA sites;{len(cases)} real-return ABI cases;report:{args.output}')

if __name__=='__main__': main()
