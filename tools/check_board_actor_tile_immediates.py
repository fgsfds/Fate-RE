"""Exact startup tile literals, mode addends and complete private ABI checks."""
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
from check_ripple_control import rename_external
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from restoration_build import load_units
from unicorn.x86_const import UC_X86_REG_EDX
import verify_c_leaf as v

BASE, SLOTS, MODES = 0x7abc0, 501, 9
# Frozen from original store operands and the original constructor's live EDX.
ROWS = (
    (105, 1, 0x20e85, 2406),
    (105, 5, 0x20ecf, 2406),
    (106, 0, 0x20fc0, 2296),
    (109, 1, 0x213bd, 2406),
    (110, 0, 0x214fb, 2672),
    (111, 2, 0x21678, 2296),
    (116, 0, 0x21cc7, 2488),
    (120, 0, 0x221e5, 2488),
    (124, 0, 0x22719, 2488),
    (128, 0, 0x22c69, 2562),
    (130, 0, 0x22f3b, 2562),
    (146, 0, 0x2320e, 2406),
    (150, 0, 0x2375c, 2488),
    (154, 0, 0x23cb1, 2562),
    (157, 0, 0x23f83, 2406),
    (159, 2, 0x24240, 2296),
    (165, 0, 0x24a4b, 2406),
    (209, 2, 0x24d15, 2296),
    (177, 0, 0x25253, 2406),
    (178, 2, 0x253e5, 2296),
    (179, 0, 0x2552b, 2406),
    (180, 2, 0x256a9, 2296),
    (181, 0, 0x257df, 2406),
    (183, 0, 0x25aa5, 2672),
    (185, 0, 0x25d62, 2562),
    (187, 0, 0x26016, 2562),
    (190, 0, 0x26413, 2488),
)


def model(memory, slot, mode, value):
    assert 0 <= slot < SLOTS and 0 <= mode < MODES
    changed=bytearray(memory);where=DS+BASE+(slot*MODES+mode)*2
    changed[where:where+2]=value.to_bytes(2,'little')
    return bytes(changed[DS:DS+base.DATA_SIZE]),[(where,2,value)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','build','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();exe=args.exe.read_bytes()
    assert hashlib.sha256(exe).hexdigest()==TARGET_SHA256
    layouts=group.TILE_IMMEDIATE_LAYOUTS;assert len(layouts)==len(ROWS)==27
    assert len({l['context']['object'] for l in layouts})==27
    assert len({l['context']['public'] for l in layouts})==27
    units={u.name:u for u in load_units()};values={k:DS+n for k,n in v.DATA_OFFSETS.items()}
    original=image(exe);pointers=read_le_fixups(exe)['pointers'];cases=[];private=[];controls=[]
    for i,(layout,(slot,mode,address,value)) in enumerate(zip(layouts,ROWS)):
        context=layout['context'];phase,=layout['phases'];public=context['public']
        assert context['object']==f'ati{i:03}' and public==f'board_actor_tile_immediate_{slot}_{mode}_'
        assert layout['DATA']=={'_actor_tiles':BASE}
        assert (phase['address'],phase['slot'],phase['mode'],phase['value'],phase['begin'],phase['end'])==(address,slot,mode,value,6,16)
        unit=units[context['object']]
        assert unit.source=='fate/board_actor_tile_immediates'
        assert unit.flags==f'/3r /s /bt=dos /dS=_{slot}_{mode} /dN={slot} /dM={mode} /dV={value}'
        assert len(unit.command)<=126
        blob=(args.build/(context['object']+'.obj')).read_bytes()
        raw,data=v.bind_leaf_details(blob,phase['symbol'],v.DATA_OFFSETS,address=address)
        assert len(raw)==10 and raw==exe[address+0x25600:address+0x25600+10]
        assert data=={4:BASE+mode*2}
        v.verify_leaf_relocations(raw,data,pointers,address)
        natural,bindings=v.bind_leaf_details(blob,public,values,address=0x50000)
        assert len(natural)==18 and bindings=={10:DS+BASE+mode*2}
        loaded,_=v.bind_leaf_details(blob,phase['symbol'],values,address=address)
        assert loaded==natural[6:16]
        for test_slot in (slot,0,500):
            for flags in (0x202,0xad7):
                memory,regs=base.seed(original,7);regs=list(regs);regs[3]=test_slot*MODES
                wanted=(*model(memory,test_slot,mode,value),tuple(regs),flags)
                reference=base.execute(memory,tuple(regs),flags,original[address:address+10],address)
                placed=base.execute(memory,tuple(regs),flags,loaded,address)
                assert reference[:4]==placed[:4]==wanted and reference[4]==placed[4]==0
                cases.append(dict(site=address,slot=test_slot,mode=mode,flags=flags))
        for seed in (0,7,0xdeadbeef):
            for flags in (0x202,0xad7):
                memory,regs=base.seed(original,seed)
                wanted=(*model(memory,slot,mode,value),regs,flags)
                result=base.execute(memory,regs,flags,natural,0x50000,function=True)
                assert result[:4]==wanted and result[4]==4
                private.append(dict(public=public,seed=seed,flags=flags))
        def reject(changed,message):
            try:v.bind_leaf_details(changed,phase['symbol'],v.DATA_OFFSETS,address=address)
            except ValueError as error:assert message in str(error),str(error)
            else:raise AssertionError(message)
        for offset in (0,2,16,17):reject(mutate_public_byte(blob,public,offset),'complete context digest')
        for label,change in [('frame',lambda f:replace(f,frame=(1,1))),
                             ('relative',lambda f:replace(f,relative=True)),
                             ('displacement',lambda f:replace(f,displacement=1))]:
            changed,did_change=rewrite_fixup(blob,lambda f:f.offset==10,change)
            assert did_change;reject(changed,'complete fixup records')
        reject(rename_external(blob,b'_actor_tiles',b'_actor_tilex'),'structural OMF metadata')
        attr=group.CONTEXT_DIGEST_ATTRIBUTES[public];saved=getattr(group,attr)
        leaf_digest=v.LEAF_CONTEXT_SHA256.pop(public);setattr(group,attr,None)
        try:reject(mutate_public_byte(blob,public,10),'fixup addends')
        finally:setattr(group,attr,saved);v.LEAF_CONTEXT_SHA256[public]=leaf_digest
        memory,regs=base.seed(original,7);regs=list(regs);regs[3]=slot*MODES
        baseline=base.execute(memory,tuple(regs),0xad7,loaded,address)
        for offset,mask in ((3,0x40),(4,2),(8,1)):
            wrong=bytearray(loaded);wrong[offset]^=mask
            assert base.execute(memory,tuple(regs),0xad7,bytes(wrong),address)[:4]!=baseline[:4]
        memory,regs=base.seed(original,7);wrong=bytearray(natural);assert wrong[0]==0x52;wrong[0]=0x51
        changed=base.execute(memory,regs,0xad7,bytes(wrong),0x50000,function=True)
        expected=base.execute(memory,regs,0xad7,natural,0x50000,function=True)
        assert changed[:2]==expected[:2] and changed[2]!=expected[2]
        controls.append(public)
    _,body,_=base.bind_production(exe,args.build)
    begin=group.LAYOUT['original_address'];size=group.LAYOUT['original_size'];whole=[]
    rows_by_address={address:(slot,mode,value) for slot,mode,address,value in ROWS}
    for number in (0,7,0xdeadbeef):
        memory,regs=base.seed(original,number);seen=set()
        def watch(cpu,address):
            if address in rows_by_address:
                assert cpu.reg_read(UC_X86_REG_EDX)==rows_by_address[address][0]*MODES
                seen.add(address)
        reference=base.execute(memory,regs,0xad7,original[begin:begin+size],begin,function=True,full=True,watch=watch)
        assert seen==set(rows_by_address);seen.clear()
        placed=base.execute(memory,regs,0xad7,body,begin,function=True,full=True,watch=watch)
        assert seen==set(rows_by_address) and reference==placed and len(placed[1])==3079
        whole.append(dict(seed=number,ordered_writes=len(placed[1])))
    report=dict(status='PASS',placed_c_bytes=270,DATA_sites=27,operation_cases=cases,
        private_real_returns=private,whole_original_placed=whole,guarded_contexts=controls)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: 270 exact C bytes; 27 mode addends; {len(cases)} fragment cases; {len(private)} real returns')


if __name__=='__main__':main()
