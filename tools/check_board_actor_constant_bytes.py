"""Typed scalar-byte, complete-context and real-return checks for startup fields."""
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

FIELDS = {'actor_sequence_initial':0x7e4e2,'actor_board':0x7eac1,
          'actor_projectile_type':0x7eeab,'actor_profile':0x7e8cc,'actor_mode':0x7f67f}
ROWS = (
    (104,0x20cd0,'actor_sequence_initial',16),
    (105,0x20de3,'actor_board',5),
    (105,0x20e21,'actor_sequence_initial',16),
    (105,0x20e38,'actor_projectile_type',2),
    (105,0x20e4f,'actor_profile',1),
    (107,0x2107f,'actor_board',5),
    (107,0x210c0,'actor_sequence_initial',16),
    (107,0x210d7,'actor_projectile_type',2),
    (107,0x210ee,'actor_profile',1),
    (108,0x21207,'actor_sequence_initial',16),
    (109,0x2131a,'actor_board',5),
    (109,0x21359,'actor_sequence_initial',16),
    (109,0x21370,'actor_projectile_type',2),
    (109,0x21387,'actor_profile',1),
    (111,0x215c5,'actor_board',5),
    (111,0x21603,'actor_sequence_initial',16),
    (111,0x2161a,'actor_projectile_type',2),
    (111,0x21631,'actor_profile',1),
    (111,0x2163b,'actor_mode',3),
    (112,0x2174e,'actor_sequence_initial',16),
    (113,0x218a8,'actor_sequence_initial',8),
    (113,0x218bf,'actor_projectile_type',1),
    (114,0x219eb,'actor_sequence_initial',8),
    (114,0x21a02,'actor_projectile_type',1),
    (115,0x21b2d,'actor_sequence_initial',8),
    (115,0x21b44,'actor_projectile_type',1),
    (117,0x21dc6,'actor_sequence_initial',8),
    (117,0x21ddd,'actor_projectile_type',1),
    (117,0x21df4,'actor_profile',2),
    (117,0x21dfe,'actor_mode',3),
    (118,0x21f08,'actor_sequence_initial',8),
    (119,0x22065,'actor_projectile_type',1),
    (127,0x22a7d,'actor_board',6),
    (147,0x232d6,'actor_board',7),
    (149,0x23571,'actor_board',7),
    (158,0x2403e,'actor_board',7),
    (164,0x2486d,'actor_board',7),
    (166,0x24b0e,'actor_board',7),
    (178,0x2532e,'actor_board',24),
    (180,0x255fa,'actor_board',24),
    (191,0x26522,'actor_projectile_type',1),
)

def model(memory, rows):
    changed=bytearray(memory);writes=[]
    for slot,field,value in rows:
        where=DS+FIELDS[field]+slot;changed[where]=value;writes.append((where,1,value))
    return bytes(changed[DS:DS+base.DATA_SIZE]),writes

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','build','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();exe=args.exe.read_bytes();assert hashlib.sha256(exe).hexdigest()==TARGET_SHA256
    layout=group.CONSTANT_BYTES_LAYOUT;public=layout['context']['public'];phases=layout['phases']
    assert [(p['slot'],p['address'],p['field'],p['value']) for p in phases]==list(ROWS)
    assert all(p['offset']==FIELDS[p['field']] for p in phases)
    blob=(args.build/'actconst.obj').read_bytes();values={k:DS+n for k,n in v.DATA_OFFSETS.items()}
    natural,bindings=v.bind_leaf_details(blob,public,values,address=0x50000)
    assert len(natural)==534 and len(bindings)==41
    original=image(exe);pointers=read_le_fixups(exe)['pointers'];cases=[]
    for phase,(slot,address,field,value) in zip(phases,ROWS):
        raw,data=v.bind_leaf_details(blob,phase['symbol'],v.DATA_OFFSETS,address=address)
        assert len(raw)==10 and data=={5:FIELDS[field]}
        assert raw==exe[address+0x25600:address+0x25600+10]
        v.verify_leaf_relocations(raw,data,pointers,address)
        loaded,_=v.bind_leaf_details(blob,phase['symbol'],values,address=address)
        assert loaded==natural[phase['begin']:phase['end']]
        for upper,flags in ((0,0x202),(1,0xad7),(0x8000,0x202),(0xffff,0xad7)):
            memory,regs=base.seed(original,7);regs=(upper<<16|slot,*regs[1:])
            expected_regs=list(regs);expected_regs[3]=slot
            wanted=(*model(memory,[(slot,field,value)]),tuple(expected_regs),flags)
            reference=base.execute(memory,regs,flags,original[address:address+10],address)
            placed=base.execute(memory,regs,flags,loaded,address)
            assert reference[:4]==placed[:4]==wanted and reference[4]==placed[4]==0
            cases.append(dict(slot=slot,field=field,upper_eax=upper,flags=flags))
    first=phases[0];address=first['address'];loaded=natural[first['begin']:first['end']]
    memory,regs=base.seed(original,7);regs=(0x10000|104,*regs[1:])
    expected=base.execute(memory,regs,0xad7,loaded,address)
    for kind in ('AX_width','byte_value'):
        wrong=bytearray(loaded)
        if kind=='AX_width':wrong[:3]=bytes.fromhex('89c290')
        else:wrong[9]^=1
        assert base.execute(memory,regs,0xad7,bytes(wrong),address)[:4]!=expected[:4]
    private=[]
    for slot in (0,104,105,191,500):
        for upper,flags in ((0,0x202),(1,0xad7),(0x8000,0x202),(0xffff,0xad7)):
            memory,regs=base.seed(original,7);regs=(upper<<16|slot,*regs[1:])
            rows=[(slot,ROWS[0][2],ROWS[0][3])]+[(s,f,x) for s,_,f,x in ROWS[1:]]
            expected_regs=list(regs);expected_regs[0]=191;expected_regs[3]=191
            wanted=(*model(memory,rows),tuple(expected_regs),flags)
            result=base.execute(memory,regs,flags,natural,0x50000,function=True,full=True)
            assert result[:4]==wanted and result[4]==4
            if slot==104 and upper==1:
                wrong=bytearray(natural);assert wrong[0]==0x53;wrong[0]=0x51
                changed=base.execute(memory,regs,flags,bytes(wrong),0x50000,function=True,full=True)
                assert changed[:2]==wanted[:2] and changed[2]!=wanted[2]
            private.append(dict(first_slot=slot,upper_eax=upper,flags=flags))
    def reject(changed,message):
        try:v.bind_leaf_details(changed,first['symbol'],v.DATA_OFFSETS,address=address)
        except ValueError as error:assert message in str(error),str(error)
        else:raise AssertionError(message)
    carrier=first['end'];assert natural[carrier]==0xb8 and not any(p['begin']<=carrier<p['end'] for p in phases)
    for offset in (0,carrier+1,len(natural)-1):reject(mutate_public_byte(blob,public,offset,mask=1),'complete context digest')
    for offset in (first['begin']+5,phases[-1]['begin']+5):
        changed,did_change=rewrite_fixup(blob,lambda f:f.segment==1 and f.offset==offset,
                                       lambda f:replace(f,target=(2,2 if f.target[1]==1 else 1)))
        assert did_change;reject(changed,'complete fixup records')
    _,body,_=base.bind_production(exe,args.build);begin=group.LAYOUT['original_address'];size=group.LAYOUT['original_size'];whole=[]
    for number in (0,7,0xdeadbeef):
        memory,regs=base.seed(original,number)
        reference=base.execute(memory,regs,0xad7,original[begin:begin+size],begin,function=True,full=True)
        placed=base.execute(memory,regs,0xad7,body,begin,function=True,full=True)
        assert reference==placed and len(placed[1])==3079
        whole.append(dict(seed=number,ordered_writes=len(placed[1])))
    report=dict(status='PASS',placed_c_bytes=410,DATA_sites=41,operation_cases=cases,
                private_real_returns=private,whole_original_placed=whole,
                controls=['AX_width','byte_values','saved_EBX','excluded_carrier_return_prologue','DATA_targets'])
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: 410 exact C bytes; 41 DATA sites; {len(cases)} operation cases; {len(private)} real-return cases')

if __name__=='__main__':main()
