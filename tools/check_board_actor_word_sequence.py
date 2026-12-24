"""Independent word-width, register-gap and full-context startup checks."""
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

FIELDS = {'actor_health': 0x7cefa, 'saved_actor_lotag': 0x7d6ce}
# Frozen from original execution: slot, index/store sites, field/value, source, gap.
ROWS = (
    (104, 0x20cda, 0x20cdd, 'actor_health', 1000, None, ''),
    (104, 0x20cf7, 0x20cfc, 'saved_actor_lotag', 5888, 'cx', 'b701'),
    (105, 0x20e2b, 0x20e2e, 'actor_health', 1000, None, ''),
    (105, 0x20e42, 0x20e45, 'saved_actor_lotag', 1280, None, ''),
    (106, 0x20f7a, 0x20f7f, 'actor_health', 1000, 'si', 'b302'),
    (106, 0x20f95, 0x20f9a, 'saved_actor_lotag', 5888, 'di', 'b701'),
    (107, 0x210ca, 0x210cd, 'actor_health', 1000, None, ''),
    (107, 0x210e1, 0x210e4, 'saved_actor_lotag', 1280, None, ''),
    (108, 0x21211, 0x21214, 'actor_health', 1000, None, ''),
    (108, 0x2122e, 0x21233, 'saved_actor_lotag', 1280, 'cx', 'b701'),
    (109, 0x21363, 0x21366, 'actor_health', 1000, None, ''),
    (109, 0x2137a, 0x2137d, 'saved_actor_lotag', 5888, None, ''),
    (110, 0x214b5, 0x214ba, 'actor_health', 4000, 'si', '30db'),
    (110, 0x214d0, 0x214d5, 'saved_actor_lotag', 6757, 'di', 'b701'),
    (111, 0x2160d, 0x21610, 'actor_health', 1000, None, ''),
    (111, 0x21624, 0x21627, 'saved_actor_lotag', 4709, None, ''),
    (112, 0x21758, 0x2175b, 'actor_health', 4000, None, ''),
    (112, 0x21775, 0x2177a, 'saved_actor_lotag', 6757, 'si', 'b701'),
    (113, 0x218b2, 0x218b5, 'actor_health', 1000, None, ''),
    (113, 0x218c9, 0x218cc, 'saved_actor_lotag', 18021, None, ''),
    (114, 0x219f5, 0x219f8, 'actor_health', 1000, None, ''),
    (114, 0x21a0c, 0x21a0f, 'saved_actor_lotag', 2149, None, ''),
    (115, 0x21b37, 0x21b3a, 'actor_health', 1000, None, ''),
    (115, 0x21b4e, 0x21b51, 'saved_actor_lotag', 18021, None, ''),
    (116, 0x21c81, 0x21c86, 'actor_health', 1000, 'si', 'b301'),
    (116, 0x21c9c, 0x21ca1, 'saved_actor_lotag', 18021, 'di', 'b702'),
    (117, 0x21dd0, 0x21dd3, 'actor_health', 1000, None, ''),
    (117, 0x21de7, 0x21dea, 'saved_actor_lotag', 18021, None, ''),
    (118, 0x21f12, 0x21f15, 'actor_health', 1000, None, ''),
    (118, 0x21f2f, 0x21f34, 'saved_actor_lotag', 1893, 'cx', 'b702'),
    (120, 0x2219f, 0x221a4, 'actor_health', 1000, 'si', 'b301'),
    (120, 0x221ba, 0x221bf, 'saved_actor_lotag', 18021, 'di', 'b702'),
    (122, 0x22448, 0x2244d, 'saved_actor_lotag', 18021, 'cx', 'b702'),
    (124, 0x226d3, 0x226d8, 'actor_health', 1000, 'si', 'b301'),
    (124, 0x226ee, 0x226f3, 'saved_actor_lotag', 18021, 'di', 'b702'),
    (128, 0x22c23, 0x22c28, 'actor_health', 1000, 'si', 'b303'),
    (128, 0x22c3e, 0x22c43, 'saved_actor_lotag', 11877, 'di', 'b701'),
    (130, 0x22ef5, 0x22efa, 'actor_health', 1000, 'si', 'b303'),
    (130, 0x22f10, 0x22f15, 'saved_actor_lotag', 11877, 'di', 'b701'),
    (146, 0x231c8, 0x231cd, 'actor_health', 1000, 'si', 'b302'),
    (146, 0x231e3, 0x231e8, 'saved_actor_lotag', 1381, 'di', 'b701'),
    (148, 0x2348a, 0x2348f, 'saved_actor_lotag', 13925, 'cx', 'b702'),
    (150, 0x23716, 0x2371b, 'actor_health', 1000, 'si', 'b301'),
    (150, 0x23731, 0x23736, 'saved_actor_lotag', 18021, 'di', 'b702'),
    (154, 0x23c6b, 0x23c70, 'actor_health', 1000, 'si', 'b303'),
    (154, 0x23c86, 0x23c8b, 'saved_actor_lotag', 11877, 'di', 'b701'),
    (157, 0x23f3d, 0x23f42, 'actor_health', 1000, 'si', 'b302'),
    (157, 0x23f58, 0x23f5d, 'saved_actor_lotag', 1381, 'di', 'b701'),
    (159, 0x241ec, 0x241f1, 'saved_actor_lotag', 6245, 'cx', 'b701'),
    (209, 0x24cc1, 0x24cc6, 'saved_actor_lotag', 1381, 'cx', 'b701'),
    (177, 0x2520d, 0x25212, 'actor_health', 1000, 'si', 'b302'),
    (177, 0x25228, 0x2522d, 'saved_actor_lotag', 1381, 'di', 'b701'),
    (179, 0x254e5, 0x254ea, 'actor_health', 1000, 'si', 'b302'),
    (179, 0x25500, 0x25505, 'saved_actor_lotag', 1381, 'di', 'b701'),
    (183, 0x25a5f, 0x25a64, 'actor_health', 1000, 'si', '30db'),
    (183, 0x25a7a, 0x25a7f, 'saved_actor_lotag', 6757, 'di', 'b701'),
    (184, 0x25bbb, 0x25bbe, 'actor_health', 1000, None, ''),
    (185, 0x25d1c, 0x25d21, 'actor_health', 1000, 'si', 'b303'),
    (185, 0x25d37, 0x25d3c, 'saved_actor_lotag', 11877, 'di', 'b701'),
    (189, 0x2627d, 0x26282, 'actor_health', 1000, 'cx', 'b301'),
    (189, 0x26298, 0x2629d, 'saved_actor_lotag', 13925, 'si', 'b702'),
)
MATCHED_STORES = frozenset((0x20cfc, 0x21233, 0x214ba, 0x214d5, 0x2177a, 0x21ca1, 0x21f34, 0x221a4, 0x221bf, 0x2244d, 0x226d8, 0x226f3, 0x22c28, 0x22c43, 0x22efa, 0x22f15, 0x231cd, 0x231e8, 0x2348f, 0x2371b, 0x23736, 0x23c70, 0x23c8b, 0x23f42, 0x23f5d, 0x241f1, 0x25212, 0x2522d, 0x254ea, 0x25505, 0x25a64, 0x25a7f, 0x25d21, 0x25d3c, 0x2629d,))


def check_private_order(phases):
    assert all(p['begin'] < p['end'] for p in phases)
    assert all(a['end'] <= b['begin'] for a,b in zip(phases,phases[1:]))


def model(memory, rows):
    changed = bytearray(memoryview(memory)[DS:DS+base.DATA_SIZE])
    writes = []
    for slot, field, value in rows:
        where = FIELDS[field] + slot*2
        changed[where:where+2] = (value & 65535).to_bytes(2, 'little')
        writes.append((DS + where, 2, value & 65535))
    return changed, writes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('exe', 'build', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); exe = args.exe.read_bytes()
    assert hashlib.sha256(exe).hexdigest() == TARGET_SHA256
    layout = group.WORD_SEQUENCE_LAYOUT; public = layout['context']['public']
    phases = layout['phases']; operations = layout['operations']
    expected = []
    for slot, index, store, field, value, source, gap in ROWS:
        expected.append((slot, index, '_'+field, value, 'index', 3))
        if store in MATCHED_STORES:
            assert source in ('cx','si','di')
            expected.append((slot, store, '_'+field, value, 'store', 8))
    assert [(o['slot'],o['address'],o['field'],o['value'],o['piece'],o['size'])
            for o in operations] == expected
    assert [(p['symbol'],p['begin'],p['end'],p['address']) for p in phases] == [
        (o['symbol'],o['begin'],o['end'],o['address']) for o in operations]
    assert len(phases) == 96 and sum(p['end']-p['begin'] for p in phases) == 463
    check_private_order(phases)
    # Identical fixupless MOVSX bytes must still belong to their own C statement.
    swapped = [dict(p) for p in phases]
    first,second = [i for i,o in enumerate(operations) if o['piece']=='index'][:2]
    for key in ('begin','end'):
        swapped[first][key],swapped[second][key] = swapped[second][key],swapped[first][key]
    swapped_operations = [dict(o,begin=p['begin'],end=p['end']) for o,p in zip(operations,swapped)]
    assert all(p['begin']==o['begin'] and p['end']==o['end'] for p,o in zip(swapped,swapped_operations))
    try: check_private_order(swapped)
    except AssertionError: pass
    else: raise AssertionError('Swapped private statement ownership was accepted')
    for left,right in (('begin','end'),('address',None)):
        occupied = set()
        for p in phases:
            selected = set(range(p[left], p[right] if right else p[left]+p['end']-p['begin']))
            assert not selected & occupied; occupied.update(selected)
    blob = (args.build/'actwseq.obj').read_bytes()
    values = {k: DS+n for k,n in v.DATA_OFFSETS.items()}
    natural, bindings = v.bind_leaf_details(blob,public,values,address=0x50000)
    assert len(natural) == 990 and len(bindings) == 61
    original = image(exe); pointers = read_le_fixups(exe)['pointers']; cases = []
    by_site = {index: row for row in ROWS for index in row[1:3]}
    # All 576 positive cases share only their immutable initial image.
    initial, registers = base.seed(original, 7)
    seed = bytes(initial)
    before, after = base.SliceReplay(seed), base.SliceReplay(seed)
    for o in operations:
        slot,index,store,field,value,source,gap = by_site[o['address']]
        address = o['address']; size = o['size']
        raw,data = v.bind_leaf_details(blob,o['symbol'],v.DATA_OFFSETS,address=address)
        assert raw == exe[address+0x25600:address+0x25600+size]
        assert data == ({} if o['piece']=='index' else {4:FIELDS[field]})
        v.verify_leaf_relocations(raw,data,pointers,address)
        loaded,_ = v.bind_leaf_details(blob,o['symbol'],values,address=address)
        assert loaded == natural[o['begin']:o['end']]
        for test_slot in ((slot,0x8000,0xffff) if o['piece']=='index' else (slot,0,500)):
            for upper,flags in ((0,0x202),(0xabcd,0xad7)):
                regs = list(registers)
                regs[0] = upper<<16 | test_slot
                wanted_regs = regs.copy()
                if o['piece']=='index':
                    wanted_regs[3] = (test_slot if test_slot<32768 else test_slot-65536)&0xffffffff
                    wanted = (before.data,[],tuple(wanted_regs),flags)
                else:
                    regs[3] = test_slot; wanted_regs[3] = test_slot
                    r = {'cx':2,'si':4,'di':5}[source]
                    regs[r] = wanted_regs[r] = upper<<16 | value
                    wanted = (*model(seed,[(test_slot,field,value)]),tuple(wanted_regs),flags)
                reference = base.execute(seed,tuple(regs),flags,original[address:address+size],address,replay=before)
                placed = base.execute(seed,tuple(regs),flags,loaded,address,replay=after)
                assert reference[:4] == placed[:4] == wanted
                assert reference[4] == placed[4] == 0
                cases.append(dict(site=address,slot=test_slot,upper=upper,flags=flags))
    # Exact whole function additionally preserves each original BL/BH gap and flags.
    for slot,index,store,field,value,source,gap in ROWS:
        if gap:
            assert bytes(original[index+3:store]).hex() == gap
    private = []
    for number in (0,7,0xdeadbeef):
        for flags in (0x202,0xad7):
            memory,regs = base.seed(original,number); expected_regs = list(regs)
            expected_regs[0] = expected_regs[3] = 189
            wanted = (*model(memory,[(s,f,x) for s,_,_,f,x,_,_ in ROWS]),tuple(expected_regs),flags)
            result = base.execute(memory,regs,flags,natural,0x50000,function=True,full=True)
            assert result[:4] == wanted and result[4] == 16
            private.append(dict(seed=number,flags=flags,ordered_writes=len(result[1]),stack_bytes=result[4]))
    def reject(changed,message):
        try: v.bind_leaf_details(changed,phases[0]['symbol'],v.DATA_OFFSETS,address=phases[0]['address'])
        except ValueError as error: assert message in str(error),str(error)
        else: raise AssertionError(message)
    occupied = {i for p in phases for i in range(p['begin'],p['end'])}
    excluded_store = next(i for i in bindings if i not in occupied)
    for offset in (0,5,excluded_store,len(natural)-1):
        assert offset not in occupied
        reject(mutate_public_byte(blob,public,offset,mask=1),'complete context digest')
    for offset in (next(iter(bindings)), excluded_store):
        changed,did_change = rewrite_fixup(blob,lambda f:f.segment==1 and f.offset==offset,
            lambda f:replace(f,target=(2,3-f.target[1])))
        assert did_change; reject(changed,'complete fixup records')
    # Semantic negative controls exercise width, source register and scaled index.
    for piece in ('index','store'):
        o = next(o for o in operations if o['piece']==piece)
        slot,index,store,field,value,source,gap = by_site[o['address']]
        loaded = natural[o['begin']:o['end']]; memory,regs = base.seed(original,7);regs=list(regs)
        regs[0]=0x10000|slot;regs[3]=slot
        if piece=='store': regs[{'cx':2,'si':4,'di':5}[source]]=0xabcd0000|value
        baseline=base.execute(memory,tuple(regs),0xad7,loaded,o['address'])
        offsets = (None,) if piece=='index' else (2,3)
        for offset in offsets:
            wrong=bytearray(loaded)
            if offset is None: wrong[:]=bytes.fromhex('89c290')
            else: wrong[offset] ^= 8 if offset==2 else 0x40
            changed=base.execute(memory,tuple(regs),0xad7,bytes(wrong),o['address'])
            assert changed[:4]!=baseline[:4]
    _,body,_ = base.bind_production(exe,args.build)
    begin = group.LAYOUT['original_address']; size = group.LAYOUT['original_size']; whole=[]
    for number in (0,7,0xdeadbeef):
        memory,regs = base.seed(original,number)
        reference=base.execute(memory,regs,0xad7,original[begin:begin+size],begin,function=True,full=True)
        placed=base.execute(memory,regs,0xad7,body,begin,function=True,full=True)
        assert reference==placed and len(placed[1])==3079
        whole.append(dict(seed=number,ordered_writes=len(placed[1])))
    report=dict(status='PASS',placed_c_bytes=463,DATA_sites=35,operation_cases=cases,
        private_real_returns=private,whole_original_placed=whole,
        controls=['AX_width','word_source','index_scale','unplaced_CODE','DATA_target','original_BL_BH_gaps','private_statement_order'])
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: 463 exact C bytes; 35 DATA sites; {len(cases)} operation cases; {len(private)} real-return cases')


if __name__=='__main__': main()
