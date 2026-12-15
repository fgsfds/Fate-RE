"""Freeze video-menu context, typed operands and original-address placements."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from test_guarded_switch_sections import fixture as object_fixture
import video_context_fixture as video

def fixture(**kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text())
        if mutation:mutation(raw)
    rows=[[1,site,4,9,relative,[1,2],[2,video.MODEL['externals'].index(name)],0,name,addend]
          for site,name,relative,addend in video.MODEL['fixups']]
    rows += [[1,site,4,9,False,[1,2],[0,1],0,None,addend] for site,addend in video.MODEL['code_fixups']]
    cfg=SimpleNamespace(GROUP_SIZE=video.SIZE,EXTERNALS=video.MODEL['externals'],
        PUBLIC=video.PUBLICS[0],PREFIX=video.MODEL['table_prefix'],FIXUPS=sorted(rows,key=lambda row:row[1]))
    blob,_=object_fixture(cfg,mutate=fill,**kwargs)
    return blob,dict(sha256=video.MODEL['sha256'])

class ApplyVideoContext(unittest.TestCase):
    def setUp(self):video.verify_context.cache_clear()
    tearDown=setUp

    def test_complete_context_and_typed_placements(self):
        blob,model=fixture();total=data=calls=codes=0
        with patch.dict(video.MODEL,model):
            raw,fixups=video.verify_context(blob)
            self.assertEqual((len(raw),len(fixups),len(video.SECTIONS)),(969,88,43))
            for symbol,a,b,address in video.SECTIONS:
                code_refs={}
                code,refs=video.bind_section(blob,symbol,address,code_refs)
                total+=len(code);data+=len(refs)-len(code_refs);codes+=len(code_refs)
                for site,name,relative,_ in video.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a
                        self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',code[at:at+4])[0],video.FUNCTIONS[name])
                        calls+=1
            self.assertEqual((total,data,calls,codes),(665,35,21,3))

    def test_every_operand_requires_its_target_frame_and_presence(self):
        for site,*_ in video.MODEL['fixups']+video.MODEL['code_fixups']:
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                video.verify_context.cache_clear();blob,model=fixture(**kwargs)
                with self.subTest(site=site,kwargs=kwargs),patch.dict(video.MODEL,model),self.assertRaises(ValueError):
                    video.verify_context(blob)

    def test_unplaced_snapshot_dispatch_and_return_are_frozen(self):
        chosen={i for _,a,b,_ in video.SECTIONS for i in range(a,b)}
        raw=bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text())
        occupied={i for site,_,relative,_ in video.MODEL['fixups'] for i in range(site-int(relative),site+4)}
        for at in [i for i in range(len(raw)) if i not in chosen and i not in occupied]:
            video.verify_context.cache_clear()
            blob,model=fixture(mutate=lambda data:data.__setitem__(at,data[at]^1))
            with self.subTest(at=at),patch.dict(video.MODEL,model),self.assertRaisesRegex(ValueError,'complete CODE'):
                video.verify_context(blob)

    def test_owner_mapping_and_instruction_boundaries_are_required(self):
        blob,model=fixture();symbol,a,b,at=video.SECTIONS[0]
        for row in ((symbol,a,video.SIZE,at),(symbol,a,b,video.OWNER_BOUNDS[0]-1),(symbol,a,b,video.OWNER_BOUNDS[1])):
            video.verify_context.cache_clear()
            with patch.dict(video.MODEL,model),patch.object(video,'SECTIONS',(row,)+video.SECTIONS[1:]),self.assertRaises(ValueError):
                video.verify_context(blob)

    def test_raw_jump_geometry_is_preserved(self):
        blob,model=fixture()
        branches=video.MODEL['branches']
        self.assertTrue(branches)
        for index in range(len(branches)):
            video.verify_context.cache_clear()
            changed=[list(row) for row in branches];changed[index][2]+=1
            with self.subTest(branch=index),patch.dict(video.MODEL,dict(model,branches=changed)),self.assertRaises(ValueError):
                video.verify_context(blob)


    def test_tables_cannot_be_enabled_by_incomplete_metadata(self):
        blob,_=fixture()
        for key in ('table_prefix','tables','code_fixups','code_targets'):
            video.verify_context.cache_clear()
            model=deepcopy(video.MODEL);del model[key]
            with patch.object(video,'MODEL',model),self.assertRaisesRegex(ValueError,'Incomplete context table'):
                video.verify_context(blob)

    def test_table_ranges_and_slot_translations_require_exact_ownership(self):
        blob,_=fixture()
        for kind in ('range','placement','translation','continuation'):
            video.verify_context.cache_clear();model=deepcopy(video.MODEL)
            if kind=='range':model['tables'][0][1]-=4
            elif kind=='placement':model['tables'][0][2]+=4
            elif kind=='translation':
                key=next(key for key in model['code_targets'] if int(key)>=model['table_prefix'])
                model['code_targets'][key]+=1
            else:
                key=next(iter(model['continuations']));model['continuations'][key]+=1
            with self.subTest(kind=kind),patch.object(video,'MODEL',model),self.assertRaises(ValueError):
                video.verify_context(blob)

    def test_table_addend_is_checked_even_after_code_hash_refresh(self):
        raw=bytearray(bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text()))
        raw[0]^=1
        blob,_=fixture(mutate=lambda code:code.__setitem__(slice(None),raw))
        with patch.dict(video.MODEL,sha256=sha256(raw).hexdigest()),self.assertRaisesRegex(ValueError,'CODE fixup inventory'):
            video.verify_context(blob)

    def test_indirect_switch_rejects_a_different_index_register(self):
        raw=bytearray(bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text()))
        site=next(site for site,_ in video.MODEL['code_fixups'] if site>=video.MODEL['table_prefix'])
        raw[site-1]^=8  # EAX to ECX in the SIB index, without changing the displacement.
        blob,_=fixture(mutate=lambda code:code.__setitem__(slice(None),raw))
        with patch.dict(video.MODEL,sha256=sha256(raw).hexdigest()),self.assertRaisesRegex(ValueError,'switch address form'):
            video.verify_context(blob)

    def test_table_target_must_be_an_instruction_entry(self):
        raw=bytearray(bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text()))
        model=deepcopy(video.MODEL)
        site,target=model['code_fixups'][0]
        raw[site:site+4]=(target+1).to_bytes(4,'little')
        model['code_fixups'][0][1]+=1
        model['code_targets'][str(target+1)]=model['code_targets'][str(target)]
        model['sha256']=sha256(raw).hexdigest()
        blob,_=fixture(mutate=lambda code:code.__setitem__(slice(None),raw))
        with patch.object(video,'MODEL',model),self.assertRaisesRegex(ValueError,'instruction entry'):
            video.verify_context(blob)

    def test_code_output_and_all_dispatches_are_required(self):
        blob,_=fixture()
        row=next(row for row in video.SECTIONS
                 if any(row[1]<=site<row[2] for site,_ in video.MODEL['code_fixups']))
        symbol,a,b,address=row
        with self.assertRaisesRegex(ValueError,'explicit CODE output'):
            video.bind_section(blob,symbol,address)
        video.verify_context.cache_clear()
        selected=tuple(r for r in video.SECTIONS if r!=row)
        with patch.object(video,'SECTIONS',selected),self.assertRaisesRegex(ValueError,'switch dispatch inventory'):
            video.verify_context(blob)


    def test_rehashed_code_cannot_weaken_or_bypass_the_bounds_check(self):
        from capstone import Cs,CS_ARCH_X86,CS_MODE_32
        raw=bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text())
        machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
        rows=list(machine.disasm(raw[video.MODEL['table_prefix']:],video.MODEL['table_prefix']))
        field=next(site for site,_ in video.MODEL['code_fixups'] if site>=video.MODEL['table_prefix'])
        jump=next(row for row in rows if row.address+row.disp_offset==field and row.disp_size==4)
        at=rows.index(jump);compare,branch=rows[at-2:at]
        ordinary=next(row for row in rows if row.mnemonic=='jmp' and row.size==5 and row.imm_size==4)
        for kind in ('bounds','bypass','call','loop'):
            video.verify_context.cache_clear();bad=bytearray(raw)
            if kind=='bounds':bad[compare.address+compare.imm_offset]=6
            elif kind=='loop':
                near=min((row for row in rows if row.mnemonic=='jmp' and row.size==5 and row.imm_size==4),
                         key=lambda row:abs(branch.address-row.address))
                delta=branch.address-(near.address+2)
                self.assertTrue(-128<=delta<=127)
                bad[near.address:near.address+5]=bytes((0xe2,delta&255,0x90,0x90,0x90))
            else:
                delta=branch.address-(ordinary.address+ordinary.size)
                start=ordinary.address+ordinary.imm_offset
                bad[start:start+4]=delta.to_bytes(4,'little',signed=True)
                if kind=='call':bad[ordinary.address]=0xe8
            blob,_=fixture(mutate=lambda code:code.__setitem__(slice(None),bad))
            with patch.dict(video.MODEL,sha256=sha256(bad).hexdigest()),self.assertRaisesRegex(ValueError,'bounds guard'):
                video.verify_context(blob)


    def test_attribution_reports_each_table_as_its_own_data_range(self):
        blob,_=fixture();rows=[]
        for symbol,a,b,address in video.SECTIONS:
            body,refs=video.bind_section(blob,symbol,address,{})
            rows.append(dict(symbol=symbol,raw_offset=hex(address+0x25600),
                bytes=len(body),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
        self.assertEqual(video.verified_context_tables(blob,rows),((1,0,24),(1,24,24),(1,48,24)))


    def test_marker_layout_accepts_contiguous_tables_but_rejects_gaps_and_missing_fields(self):
        from compare_watcom_markers import switch_layout
        blob,_=fixture();sizes={(1,0):24,(1,24):24,(1,48):24}
        tables=switch_layout(blob,sizes,tuple(sizes))
        self.assertEqual([(row.offset,len(row.targets)) for row in tables],[(0,6),(24,6),(48,6)])
        for first_size in (20,28):
            wrong=dict(sizes);wrong[(1,0)]=first_size
            with self.assertRaisesRegex(ValueError,'does not end'):
                switch_layout(blob,wrong,tuple(wrong))
        for invalid_size in (0,-4):
            wrong=dict(sizes);wrong[(1,24)]=invalid_size
            with self.assertRaisesRegex(ValueError,'Invalid switch table extent'):
                switch_layout(blob,wrong,tuple(wrong))
        missing,_=fixture(missing=4)
        with self.assertRaisesRegex(ValueError,'relocation fields'):
            switch_layout(missing,sizes,tuple(sizes))


    def test_focus_zero_anchors_cannot_exchange_up_and_down_handlers(self):
        blob,_=fixture();model=deepcopy(video.MODEL)
        keys=[key for key,value in model['continuations'].items() if value in (0x37308,0x373e8)]
        self.assertEqual(len(keys),2)
        left,right=keys
        model['continuations'][left],model['continuations'][right]=model['continuations'][right],model['continuations'][left]
        with patch.object(video,'MODEL',model),self.assertRaisesRegex(ValueError,'branch continuation'):
            video.verify_context(blob)
