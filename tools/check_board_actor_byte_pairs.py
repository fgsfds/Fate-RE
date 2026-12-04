"""Independent byte-field, relocation and real-return checks for startup pairs."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import bind_board_actor as group
import check_board_actor_groups as base
from check_start_hook import DS,image
from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
import verify_c_leaf as v

# Original slots, loaded addresses, enabled byte and board byte.
PAIRS = (
    (113,0x2185d,4,6),(115,0x21ae4,4,6),(117,0x21d7c,4,6),
    (119,0x22003,4,6),(121,0x22292,4,6),(123,0x22528,4,6),
    (125,0x227d7,4,6),(129,0x22d34,5,6),(151,0x2381a,4,7),
    (153,0x23abb,4,7),(155,0x23d7c,5,7),(160,0x242d4,5,7),
    (162,0x2459a,5,7),(210,0x24da3,2,10),(212,0x25053,5,10),
    (182,0x258a7,2,24),(184,0x25b68,2,24),(186,0x25e27,5,24),
    (188,0x260d7,4,24),(190,0x2637c,4,24),(192,0x26606,4,24))

def model(memory, rows):
    changed=bytearray(memory);writes=[]
    for slot,enabled,board in rows:
        for offset,value in ((0x7ecb6,enabled),(0x7eac1,board)):
            changed[DS+offset+slot]=value;writes.append((DS+offset+slot,1,value))
    return bytes(changed[DS:DS+base.DATA_SIZE]),writes

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','build','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();exe=args.exe.read_bytes();assert hashlib.sha256(exe).hexdigest()==TARGET_SHA256
    layout=group.BYTE_PAIRS_LAYOUT;public=layout['context']['public'];phases=layout['phases']
    assert [(p['slot'],p['address'],p['enabled'],p['board']) for p in phases]==list(PAIRS)
    blob=(args.build/'actpair.obj').read_bytes();values={k:DS+n for k,n in v.DATA_OFFSETS.items()}
    natural,bindings=v.bind_leaf_details(blob,public,values,address=0x50000)
    assert len(natural)==537 and len(bindings)==42
    original=image(exe);pointers=read_le_fixups(exe)['pointers'];cases=[]
    for phase,(slot,address,enabled,board) in zip(phases,PAIRS):
        raw,data=v.bind_leaf_details(blob,phase['symbol'],v.DATA_OFFSETS,address=address)
        assert len(raw)==20 and data=={5:0x7ecb6,15:0x7eac1}
        assert raw==exe[address+0x25600:address+0x25600+20]
        v.verify_leaf_relocations(raw,data,pointers,address)
        loaded,_=v.bind_leaf_details(blob,phase['symbol'],values,address=address)
        assert loaded==natural[phase['begin']:phase['end']]
        for upper,flags in ((0,0x202),(1,0xad7),(0x8000,0x202),(0xffff,0xad7)):
            memory,regs=base.seed(original,7);regs=(upper<<16|slot,*regs[1:])
            expected_regs=list(regs);expected_regs[3]=slot
            wanted=(*model(memory,[(slot,enabled,board)]),tuple(expected_regs),flags)
            reference=base.execute(memory,regs,flags,original[address:address+20],address)
            placed=base.execute(memory,regs,flags,loaded,address)
            assert reference[:4]==placed[:4]==wanted and reference[4]==placed[4]==0
            cases.append(dict(slot=slot,upper_eax=upper,flags=flags))
    first=phases[0];address=first['address'];loaded=natural[first['begin']:first['end']]
    memory,regs=base.seed(original,7);regs=(0x10000|113,*regs[1:])
    expected=base.execute(memory,regs,0xad7,loaded,address)
    for offset in (0,10,9,19):
        wrong=bytearray(loaded)
        if offset in (0,10):wrong[offset:offset+3]=bytes.fromhex('89c290')
        else:wrong[offset]^=1
        assert base.execute(memory,regs,0xad7,bytes(wrong),address)[:4]!=expected[:4]
    private=[]
    for slot in (0,113,192,500):
        for upper,flags in ((0,0x202),(1,0xad7),(0x8000,0x202),(0xffff,0xad7)):
            memory,regs=base.seed(original,7);regs=(upper<<16|slot,*regs[1:])
            rows=[(slot,PAIRS[0][2],PAIRS[0][3])]+[(s,e,b) for s,_,e,b in PAIRS[1:]]
            expected_regs=list(regs);expected_regs[0]=192;expected_regs[3]=192
            wanted=(*model(memory,rows),tuple(expected_regs),flags)
            result=base.execute(memory,regs,flags,natural,0x50000,function=True,full=True)
            assert result[:4]==wanted and result[4]==4
            if slot==113 and upper==1:
                wrong=bytearray(natural);assert wrong[0]==0x53;wrong[0]=0x51
                changed=base.execute(memory,regs,flags,bytes(wrong),0x50000,function=True,full=True)
                assert changed[:2]==wanted[:2] and changed[2]!=wanted[2]
            private.append(dict(first_slot=slot,upper_eax=upper,flags=flags))
    def reject(changed,message):
        try:v.bind_leaf_details(changed,first['symbol'],v.DATA_OFFSETS,address=address)
        except ValueError as error:assert message in str(error),str(error)
        else:raise AssertionError(message)
    carrier=first['end'];assert natural[carrier]==0xb8 and not any(p['begin']<=carrier<p['end'] for p in phases)
    for offset in (0,carrier+1,len(natural)-1):
        reject(mutate_public_byte(blob,public,offset,mask=1),'complete context digest')
    for offset in (first['begin']+5,first['begin']+15):
        changed,did_change=rewrite_fixup(blob,lambda f:f.segment==1 and f.offset==offset,
                                       lambda f:replace(f,target=(2,3-f.target[1])))
        assert did_change;reject(changed,'complete fixup records')
    _,body,_=base.bind_production(exe,args.build);begin=group.LAYOUT['original_address'];size=group.LAYOUT['original_size'];whole=[]
    for number in (0,7,0xdeadbeef):
        memory,regs=base.seed(original,number)
        reference=base.execute(memory,regs,0xad7,original[begin:begin+size],begin,function=True,full=True)
        placed=base.execute(memory,regs,0xad7,body,begin,function=True,full=True)
        assert reference==placed and len(placed[1])==3079
        whole.append(dict(seed=number,ordered_writes=len(placed[1])))
    report=dict(status='PASS',placed_c_bytes=420,DATA_sites=42,operation_cases=cases,
                private_real_returns=private,whole_original_placed=whole,
                controls=['AX_width','byte_values','saved_EBX','excluded_carrier_return_prologue','DATA_targets'])
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: 420 exact C bytes; 42 DATA sites; {len(cases)} operation cases; {len(private)} real-return cases')

if __name__=='__main__':main()
