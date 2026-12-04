"""Exact immediate-word stores from independently compiled actor initializers."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import bind_board_actor as group
import check_board_actor_groups as base
from check_board_actor_word_sequence import ROWS as WORD_ROWS, FIELDS, model
from check_start_hook import DS, image
from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
from check_ripple_control import rename_external
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from restoration_build import load_units
import verify_c_leaf as v

ROWS = tuple(row for row in WORD_ROWS if row[5] is None)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','build','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();exe=args.exe.read_bytes()
    assert hashlib.sha256(exe).hexdigest()==TARGET_SHA256
    layouts=group.WORD_IMMEDIATE_LAYOUTS
    assert len(layouts)==len(ROWS)==21
    assert len({l['context']['object'] for l in layouts})==21
    assert len({l['context']['public'] for l in layouts})==21
    units={u.name:u for u in load_units()}
    values={k:DS+n for k,n in v.DATA_OFFSETS.items()}
    original=image(exe);pointers=read_le_fixups(exe)['pointers'];cases=[];private=[];controls=[]
    for i,(layout,row) in enumerate(zip(layouts,ROWS)):
        slot,index,address,field,value,source,gap=row
        assert gap=='' and address==index+3
        context=layout['context'];phase,=layout['phases'];public=context['public']
        assert context['object']==f'awi{i:03}'
        suffix=f"_{slot}_{'health' if field=='actor_health' else 'lotag'}"
        assert public=='board_actor_word_immediate'+suffix+'_'
        assert (phase['address'],phase['slot'],phase['field'],phase['offset'],phase['value'])==(address,slot,field,FIELDS[field],value)
        assert (phase['begin'],phase['end'])==(9,19)
        unit=units[context['object']]
        assert unit.source=='fate/board_actor_word_immediates'
        assert unit.flags==f'/3r /s /bt=dos /dS={suffix} /dN={slot} /dF={field} /dV={value}'
        assert len(unit.command)<=126
        blob=(args.build/(context['object']+'.obj')).read_bytes()
        raw,data=v.bind_leaf_details(blob,phase['symbol'],v.DATA_OFFSETS,address=address)
        assert len(raw)==10 and raw==exe[address+0x25600:address+0x25600+10]
        assert data=={4:FIELDS[field]}
        v.verify_leaf_relocations(raw,data,pointers,address)
        natural,bindings=v.bind_leaf_details(blob,public,values,address=0x50000)
        assert len(natural)==21 and bindings=={13:DS+FIELDS[field]}
        loaded,_=v.bind_leaf_details(blob,phase['symbol'],values,address=address)
        assert loaded==natural[9:19]
        for test_slot in (slot,0,500):
            for flags in (0x202,0xad7):
                memory,regs=base.seed(original,7);regs=list(regs);regs[3]=test_slot
                wanted=(*model(memory,[(test_slot,field,value)]),tuple(regs),flags)
                reference=base.execute(memory,tuple(regs),flags,original[address:address+10],address)
                placed=base.execute(memory,tuple(regs),flags,loaded,address)
                assert reference[:4]==placed[:4]==wanted and reference[4]==placed[4]==0
                cases.append(dict(site=address,slot=test_slot,flags=flags))
        for seed in (0,7,0xdeadbeef):
            for flags in (0x202,0xad7):
                memory,regs=base.seed(original,seed);expected=list(regs);expected[0]=slot
                wanted=(*model(memory,[(slot,field,value)]),tuple(expected),flags)
                result=base.execute(memory,regs,flags,natural,0x50000,function=True)
                assert result[:4]==wanted and result[4]==4
                private.append(dict(public=public,seed=seed,flags=flags))
        def reject(changed,message):
            try:v.bind_leaf_details(changed,phase['symbol'],v.DATA_OFFSETS,address=address)
            except ValueError as error:assert message in str(error),str(error)
            else:raise AssertionError(message)
        for offset in (0,2,6,19,20):
            reject(mutate_public_byte(blob,public,offset),'complete context digest')
        for label,change in [('frame',lambda f:replace(f,frame=(1,1))),
                             ('relative',lambda f:replace(f,relative=True)),
                             ('displacement',lambda f:replace(f,displacement=1))]:
            changed,did_change=rewrite_fixup(blob,lambda f:f.offset==13,change)
            assert did_change;reject(changed,'complete fixup records')
        name=('_'+field).encode('ascii')
        reject(rename_external(blob,name,name[:-1]+b'x'),'structural OMF metadata')
        attr=group.CONTEXT_DIGEST_ATTRIBUTES[public];saved=getattr(group,attr)
        leaf_digest=v.LEAF_CONTEXT_SHA256.pop(public);setattr(group,attr,None)
        try:reject(mutate_public_byte(blob,public,13),'fixup addends')
        finally:setattr(group,attr,saved);v.LEAF_CONTEXT_SHA256[public]=leaf_digest
        memory,regs=base.seed(original,7);regs=list(regs);regs[3]=slot
        baseline=base.execute(memory,tuple(regs),0xad7,loaded,address)
        for offset,mask in ((3,0x40),(8,1)):
            wrong=bytearray(loaded);wrong[offset]^=mask
            assert base.execute(memory,tuple(regs),0xad7,bytes(wrong),address)[:4]!=baseline[:4]
        memory,regs=base.seed(original,7);wrong=bytearray(natural);assert wrong[0]==0x52;wrong[0]=0x51
        changed=base.execute(memory,regs,0xad7,bytes(wrong),0x50000,function=True)
        expected=base.execute(memory,regs,0xad7,natural,0x50000,function=True)
        assert changed[:2]==expected[:2] and changed[2]!=expected[2]
        controls.append(public)
    _,body,_=base.bind_production(exe,args.build)
    begin=group.LAYOUT['original_address'];size=group.LAYOUT['original_size'];whole=[]
    for number in (0,7,0xdeadbeef):
        memory,regs=base.seed(original,number)
        reference=base.execute(memory,regs,0xad7,original[begin:begin+size],begin,function=True,full=True)
        placed=base.execute(memory,regs,0xad7,body,begin,function=True,full=True)
        assert reference==placed and len(placed[1])==3079
        whole.append(dict(seed=number,ordered_writes=len(placed[1])))
    report=dict(status='PASS',placed_c_bytes=210,DATA_sites=21,operation_cases=cases,
        private_real_returns=private,whole_original_placed=whole,guarded_contexts=controls)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: 210 exact C bytes; 21 DATA sites; {len(cases)} operation cases; {len(private)} real returns')


if __name__=='__main__':main()
