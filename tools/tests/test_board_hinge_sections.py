"""Challenge hinge callback classes, continuations and frame ownership."""
import copy
from hashlib import sha256
from types import SimpleNamespace
from struct import pack,unpack
import unittest
from unittest.mock import patch
from test_guarded_switch_sections import fixture as object_fixture
from test_board_pulse_setup import fixture as field_fixture
import bind_board_hinge_sections as moving
import bind_board_hinge_fields as fields


def fixture(**kwargs):
    inventory=[[site,name,relative,0] for site,name,relative,_ in moving.MODEL['fixups']]
    cfg=SimpleNamespace(GROUP_SIZE=moving.SIZE,EXTERNALS=moving.MODEL['externals'],
        PUBLIC=moving.PUBLICS[0],PREFIX=0,FIXUPS=[
            [1,site,4,9,relative,[1,2],[2,moving.MODEL['externals'].index(name)],0,name,0]
            for site,name,relative,_ in inventory])
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        occupied={p for site,_,relative,_ in inventory for p in range(site-int(relative),site+4)}
        for at in range(len(raw)):
            if at not in occupied:raw[at]=0x90
        for source,target,_ in moving.MODEL['branches']:
            delta=target-source-2
            raw[source:source+2]=bytes((0xeb,delta&255))
        raw[-1]=0xc3
        if mutate:mutate(raw)
    blob,digest=object_fixture(cfg,mutate=fill,**kwargs)
    return blob,dict(sha256=digest,fixups=inventory,
                    owner_boundaries=list(range(moving.OWNER_BOUNDS[0],moving.OWNER_BOUNDS[1]+1)))


class HingeSections(unittest.TestCase):
    def setUp(self):
        moving.verify_context.cache_clear();fields.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_all_c_sections_bind_code_calls_separately_from_data(self):
        blob,model=fixture();total=data=calls=0
        with patch.dict(moving.MODEL,model):
            for symbol,a,b,address in moving.SECTIONS:
                code,refs=moving.bind_section(blob,symbol,address,{})
                total+=len(code);data+=len(refs)
                for site,name,relative,_ in model['fixups']:
                    if relative and a<=site<b:
                        at=site-a
                        self.assertNotIn(at,refs)
                        self.assertEqual(code[at-1],0xe8)
                        self.assertEqual(address+at+4+unpack('<i',code[at:at+4])[0],moving.FUNCTIONS[name])
                        calls+=1
        self.assertEqual((total,data,calls),(579,44,10))

    def test_complete_private_prologue_and_return_are_frozen(self):
        _,model=fixture()
        for at in (0,2,moving.SIZE-5,moving.SIZE-1):
            blob,_=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with self.subTest(at=at),patch.dict(moving.MODEL,model),self.assertRaises(ValueError):
                moving.verify_context(blob)

    def test_all_data_and_call_field_targets_frames_and_presence_frozen(self):
        sites=[next(r[0] for r in moving.MODEL['fixups'] if r[2]),
               next(r[0] for r in moving.MODEL['fixups'] if not any(a<=r[0]<b for _,a,b,_ in moving.SECTIONS))]
        for site in sites:
            for kwargs in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=site)):
                blob,model=fixture(**kwargs)
                with self.subTest(site=site,kwargs=kwargs),patch.dict(moving.MODEL,model),self.assertRaises(ValueError):
                    moving.verify_context(blob)

    def test_rehashed_nonzero_call_addend_and_e9_are_rejected(self):
        site=next(r[0] for r in moving.MODEL['fixups'] if r[2])
        for at,value in ((site,1),(site-1,0xe9)):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,value))
            with patch.dict(moving.MODEL,model),self.assertRaises(ValueError):moving.verify_context(blob)

    def test_unrelocated_call_loop_and_return_in_selection_rejected(self):
        for payload in (b'\xe8\x00\x00\x00\x00',b'\xe2\xfe',b'\xc3'):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(210,210+len(payload)),payload))
            with self.subTest(payload=payload),patch.dict(moving.MODEL,model),self.assertRaises(ValueError):
                moving.verify_context(blob)

    def test_external_continuations_are_exact_and_all_used(self):
        blob,model=fixture();original=moving.MODEL['continuations']
        bad=[{},dict(original,**{next(iter(original)):next(iter(original.values()))+1}),
             dict(original,**{'1':moving.OWNER_BOUNDS[0]+1})]
        for anchors in bad:
            with patch.dict(moving.MODEL,dict(model,continuations=anchors)),self.assertRaises(ValueError):
                moving.verify_context(blob)

    def test_owner_destination_overlap_mid_instruction_and_public_rejected(self):
        blob,model=fixture();one,two=moving.SECTIONS[:2]
        layouts=(moving.SECTIONS+(('duplicate',*one[1:]),),
                 (one,(two[0],two[1],two[2],one[3]))+moving.SECTIONS[2:])
        for sections in layouts:
            with patch.dict(moving.MODEL,model),patch.object(moving,'SECTIONS',sections),self.assertRaises(ValueError):
                moving.verify_context(blob)
        blob,model=fixture(extra_public=True)
        with patch.dict(moving.MODEL,model),self.assertRaises(ValueError):moving.verify_context(blob)
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(moving.SIZE-2,0xb0))
        with patch.dict(moving.MODEL,model),self.assertRaises(ValueError):moving.verify_context(blob)

    def test_code_data_override_and_stale_output_rejected(self):
        from verify_c_leaf import bind_leaf_details
        blob,model=fixture();symbol,_,_,address=moving.SECTIONS[0]
        name,value=next(iter(moving.DATA.items()));call,target=next(iter(moving.FUNCTIONS.items()))
        with patch.dict(moving.MODEL,model):
            for values,extra in (({name:value+1},{}),({},dict(absolute_code={name:value})),
                                 ({},dict(functions={call:target+1}))):
                with self.assertRaises(ValueError):bind_leaf_details(blob,symbol,values,address=address,**extra)
            for addr,code in ((address+1,{}),(address,{0:1})):
                with self.assertRaises(ValueError):moving.bind_section(blob,symbol,addr,code)

    def test_relative_target_overflow_and_call_split_rejected(self):
        blob,model=fixture();site,name,_,_=next(r for r in model['fixups'] if r[2])
        symbol,a,b,address=next(r for r in moving.SECTIONS if r[1]<=site<r[2])
        with patch.dict(moving.MODEL,model),patch.dict(moving.FUNCTIONS,{name:0xffffffff}),self.assertRaises(ValueError):
            moving.bind_section(blob,symbol,address,{})
        with patch.dict(moving.MODEL,model),patch.object(moving,'SECTIONS',((symbol,site+1,b,address+site+1-a),)),self.assertRaises(ValueError):
            moving.bind_section(blob,symbol,address+site+1-a,{})

    def test_complete_attribution_rows_hashes_and_le_counts_required(self):
        blob,model=fixture();rows=[]
        with patch.dict(moving.MODEL,model):
            for symbol,a,b,address in moving.SECTIONS:
                code,refs=moving.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                 sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(moving.verified_context_tables(blob,rows),())
            for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[dict(rows[0],le_pointers=1)]):
                with self.assertRaises(ValueError):moving.verified_context_tables(blob,bad)

    def test_frame_helpers_bind_exact_sites_and_return_contexts(self):
        blob,model=field_fixture(fields);total=0
        with patch.dict(fields.MODEL,model):
            for symbol,a,b,address in fields.SECTIONS:
                code,refs=fields.bind_section(blob,symbol,address,{})
                self.assertFalse(refs);total+=len(code)
        self.assertEqual(total,75)
        blob,model=field_fixture(fields,mutate=lambda raw:raw.__setitem__(4,0x90))
        with patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)

    def test_third_same_field_helper_source_needs_named_reuse(self):
        blob,model=field_fixture(fields)
        source=next(row for row in fields.SECTIONS if row[2]-row[1]==5)
        with patch.dict(fields.MODEL,model),patch.object(fields,'SECTIONS',fields.SECTIONS+(('extra',source[1],source[2],moving.OWNER_BOUNDS[0]),)),self.assertRaises(ValueError):
            fields.verify_context(blob)
