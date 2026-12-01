"""Reject altered pulse compiler contexts, relocation forms and shifted ownership."""
from types import SimpleNamespace
from struct import pack
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_guarded_switch_sections import fixture as object_fixture
import bind_board_pulse_sections as pulse


def fixture(**kwargs):
    fields=[[site,name,0] for site,name,_ in pulse.MODEL['fixups']]
    cfg=SimpleNamespace(GROUP_SIZE=pulse.SIZE,EXTERNALS=pulse.MODEL['externals'],PUBLIC=pulse.PUBLIC,PREFIX=0,
        FIXUPS=[[1,site,4,9,False,[1,2],[2,pulse.MODEL['externals'].index(name)],0,name,0] for site,name,_ in fields])
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        occupied={p for site,_,_ in fields for p in range(site,site+4)}
        for off in range(len(raw)):
            if off not in occupied:raw[off]=0x90
        raw[-1]=0xc3
        for site,target in pulse.MODEL['branches']:
            raw[site:site+2]=bytes((0xeb,(target-site-2)&255))
        if mutate:mutate(raw)
    blob,digest=object_fixture(cfg,mutate=fill,**kwargs)
    return blob,dict(sha256=digest,fixups=fields)


class BoardPulseSections(unittest.TestCase):
    def setUp(self):pulse.verify_context.cache_clear()
    def tearDown(self):pulse.verify_context.cache_clear()

    def bind(self,blob,index=0):
        symbol,_,_,address=pulse.SECTIONS[index]
        return pulse.bind_section(blob,symbol,address,{})

    def test_shifted_sections_bind_only_four_data_fields(self):
        blob,model=fixture();total=fields=0
        with patch.dict(pulse.MODEL,model):
            for i,(_,begin,end,address) in enumerate(pulse.SECTIONS):
                code,refs=self.bind(blob,i);total+=len(code);fields+=len(refs)
                self.assertEqual(len(code),end-begin)
                for site,name,_ in model['fixups']:
                    if begin<=site<end:self.assertEqual(refs[site-begin],pulse.DATA[name])
        self.assertEqual((total,fields),(120,4))
        self.assertGreater(len({address-a for _,a,_,address in pulse.SECTIONS}),1)

    def test_excluded_setup_and_private_return_are_frozen(self):
        _,expected=fixture()
        for offset in (1,70,pulse.SIZE-1):
            blob,_=fixture(mutate=lambda raw:raw.__setitem__(offset,raw[offset]^1))
            with self.subTest(offset=offset),patch.dict(pulse.MODEL,expected),self.assertRaisesRegex(ValueError,'complete CODE'):
                self.bind(blob)
        blob,model=fixture(extra_public=True)
        with patch.dict(pulse.MODEL,model),self.assertRaisesRegex(ValueError,'layout'):self.bind(blob)

    def test_unselected_fixup_targets_frames_and_presence_are_guarded(self):
        site=next(row[0] for row in pulse.MODEL['fixups'] if not any(a<=row[0]<b for _,a,b,_ in pulse.SECTIONS))
        for kwargs in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=site)):
            blob,model=fixture(**kwargs)
            with self.subTest(kwargs=kwargs),patch.dict(pulse.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_rehashed_addend_or_escaping_branch_is_not_accepted(self):
        site=pulse.MODEL['fixups'][0][0]
        for mutate in (lambda raw:raw.__setitem__(site,1),lambda raw:raw.__setitem__(38,22)):
            blob,model=fixture(mutate=mutate)
            with patch.dict(pulse.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_ownership_private_ret_fixup_boundary_and_placement_rejected(self):
        blob,model=fixture();symbol,begin,end,address=next(row for row in pulse.SECTIONS if row[1]<=pulse.MODEL['fixups'][0][0]<row[2])
        variants=[((symbol,begin+5,end,address+5),),((symbol,begin,pulse.SIZE,address),),
                  ((symbol,begin,end,address),('other',128,159,address+10)),
                  ((symbol,begin,end,0),)]
        for sections in variants:
            pulse.verify_context.cache_clear()
            with self.subTest(sections=sections),patch.dict(pulse.MODEL,model),patch.object(pulse,'SECTIONS',sections),self.assertRaises(ValueError):
                pulse.bind_section(blob,symbol,sections[0][3],{})
        with patch.dict(pulse.MODEL,model):
            for addr,codes in ((address+1,{}),(address,{0:1})):
                with self.assertRaises(ValueError):pulse.bind_section(blob,symbol,addr,codes)

    def test_shared_route_rejects_code_and_target_overrides(self):
        from verify_c_leaf import bind_leaf_details
        blob,model=fixture();symbol,_,_,address=pulse.SECTIONS[0];name,value=next(iter(pulse.DATA.items()))
        with patch.dict(pulse.MODEL,model):
            for values,extra in (({name:value+1},{}),({},dict(absolute_code={name:value}))):
                with self.assertRaises(ValueError):bind_leaf_details(blob,symbol,values,address=address,**extra)

    def test_attribution_requires_exact_sections_and_le_counts(self):
        blob,model=fixture();rows=[]
        with patch.dict(pulse.MODEL,model):
            for symbol,begin,end,address in pulse.SECTIONS:
                code,refs=pulse.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,bytes=end-begin,raw_offset=hex(address+0x25600),sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(pulse.verified_context_tables(blob,rows),())
            for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[dict(rows[0],le_pointers=rows[0]['le_pointers']+1)]):
                with self.assertRaises(ValueError):pulse.verified_context_tables(blob,bad)
