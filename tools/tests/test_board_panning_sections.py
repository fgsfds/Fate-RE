"""Adversarial tests for multi-public panning maps and retained continuations."""
import copy
from hashlib import sha256
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from test_match_objects import record
from test_guarded_switch_sections import fixture as object_fixture
import bind_board_panning_sections as pan


def fixture(**kwargs):
    fields=[[site,name,0] for site,name,_ in pan.MODEL['fixups']]
    cfg=SimpleNamespace(GROUP_SIZE=pan.SIZE,EXTERNALS=pan.MODEL['externals'],PUBLIC=pan.PUBLICS[0],PREFIX=0,
        FIXUPS=[[1,site,4,9,False,[1,2],[2,pan.MODEL['externals'].index(name)],0,name,0] for site,name,_ in fields])
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        occupied={p for site,_,_ in fields for p in range(site,site+4)}
        for at in range(len(raw)):
            if at not in occupied:raw[at]=0x90
        for source,target,_ in pan.MODEL['branches']:
            delta=target-source-2
            assert -128<=delta<=127
            raw[source:source+2]=bytes((0xeb,delta&255))
        for end in [r[1] for r in pan.MODEL['publics'][1:]]+[pan.SIZE]:raw[end-1]=0xc3
        if mutate:mutate(raw)
    blob,digest=object_fixture(cfg,mutate=fill,**kwargs)
    for _,offset,name in pan.MODEL['publics'][1:]:
        n=name.encode();blob+=record(0x91,b'\x00\x01'+bytes((len(n),))+n+offset.to_bytes(4,'little')+b'\x00')
    return blob,dict(sha256=digest,fixups=fields,owner_boundaries=list(range(pan.OWNER_BOUNDS[0],pan.OWNER_BOUNDS[1]+1)))


class BoardPanningSections(unittest.TestCase):
    def setUp(self):pan.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def bind(self,blob,index=0):
        symbol,_,_,address=pan.SECTIONS[index]
        return pan.bind_section(blob,symbol,address,{})

    def test_all_sections_and_nonmonotone_y_source_order_bind(self):
        blob,model=fixture();total=refs=0
        with patch.dict(pan.MODEL,model):
            for index,(_,a,b,_) in enumerate(pan.SECTIONS):
                code,fields=self.bind(blob,index)
                self.assertEqual(len(code),b-a);total+=len(code);refs+=len(fields)
        self.assertEqual((total,refs),(212,18))
        source=[a for _,a,_,_ in pan.SECTIONS]
        self.assertNotEqual(source,sorted(source))

    def test_unselected_fields_targets_frames_and_presence_frozen(self):
        site=next(site for site,_,_ in pan.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in pan.SECTIONS))
        for kwargs in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=site)):
            blob,model=fixture(**kwargs)
            with self.subTest(kwargs=kwargs),patch.dict(pan.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_unselected_wrapper_and_each_return_frozen(self):
        _,model=fixture()
        for offset in (0,130,172,223,284):
            blob,_=fixture(mutate=lambda raw:raw.__setitem__(offset,raw[offset]^1))
            with self.subTest(offset=offset),patch.dict(pan.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_extra_public_and_decoded_return_rejected(self):
        blob,model=fixture(extra_public=True)
        with patch.dict(pan.MODEL,model),self.assertRaises(ValueError):self.bind(blob)
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(283,0xb0))
        with patch.dict(pan.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_rehashed_field_addend_and_branch_target_rejected(self):
        site=pan.MODEL['fixups'][0][0]
        for offset in (site,80):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(offset,raw[offset]+1))
            with self.subTest(offset=offset),patch.dict(pan.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_unmodeled_call_loop_and_return_rejected(self):
        for payload in (b'\xe8\x00\x00\x00\x00',b'\xe2\xfe',b'\xc3'):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(22,22+len(payload)),payload))
            with self.subTest(payload=payload),patch.dict(pan.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_retained_anchor_target_missing_and_unused_rejected(self):
        blob,model=fixture()
        for anchors in ({},{'108':174112},{'108':174111,'109':174112}):
            with self.subTest(anchors=anchors),patch.dict(pan.MODEL,dict(model,continuations=anchors)),self.assertRaises(ValueError):self.bind(blob)

    def test_branch_cannot_change_c_public_or_metadata_target(self):
        blob,model=fixture()
        for target in (130,131,285):
            changed=copy.deepcopy(pan.MODEL['branches']);changed[0][1]=target
            with patch.dict(pan.MODEL,dict(model,branches=changed)),self.assertRaises(ValueError):self.bind(blob)

    def test_duplicate_source_or_destination_and_mid_instruction_rejected(self):
        blob,model=fixture();one=pan.SECTIONS[0];two=pan.SECTIONS[1]
        layouts=(pan.SECTIONS+(('duplicate',*one[1:]),),
                 (one,(two[0],two[1],two[2],one[3]))+pan.SECTIONS[2:],
                 (('middle',12,18,two[3]+5),)+pan.SECTIONS[2:])
        for sections in layouts:
            with self.subTest(sections=sections),patch.dict(pan.MODEL,model),patch.object(pan,'SECTIONS',sections),self.assertRaises(ValueError):self.bind(blob)

    def test_fixed_placement_code_metadata_and_data_namespace(self):
        from verify_c_leaf import bind_leaf_details
        blob,model=fixture();symbol,_,_,address=pan.SECTIONS[0];name,value=next(iter(pan.DATA.items()))
        with patch.dict(pan.MODEL,model):
            for addr,code in ((address+1,{}),(address,{0:1})):
                with self.assertRaises(ValueError):pan.bind_section(blob,symbol,addr,code)
            for values,extra in (({name:value+1},{}),({},dict(absolute_code={name:value}))):
                with self.assertRaises(ValueError):bind_leaf_details(blob,symbol,values,address=address,**extra)
            with patch.dict(pan.DATA,{pan.MODEL['fixups'][0][1]:0x100000000}),self.assertRaises(ValueError):self.bind(blob,1)

    def test_attribution_requires_all_rows_exact_hash_and_le_counts(self):
        blob,model=fixture();rows=[]
        with patch.dict(pan.MODEL,model):
            for index,(symbol,a,b,address) in enumerate(pan.SECTIONS):
                code,refs=self.bind(blob,index)
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                 sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(pan.verified_context_tables(blob,rows),())
            for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[dict(rows[0],sha256='bad')]):
                with self.assertRaises(ValueError):pan.verified_context_tables(blob,bad)
