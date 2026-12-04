"""Use-phase callback typing, real sine aliases and retained cleanup casts."""
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_geometry_sections import fixture as common_fixture
import bind_player_use_sections as use

def fixture(module=use,**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        # Keep nonzero sine/field addends inside decoded operands in synthetic
        # OMF fixtures; their raw bytes are not independent x86 instructions.
        for site,_,relative,addend in module.MODEL['fixups']:
            if not relative and 0<addend<0x80000000:raw[site-1]=0xb8
        if mutate:mutate(raw)
    return common_fixture(module,mutate=fill,**kwargs)

class PlayerUseSections(unittest.TestCase):
    def setUp(self):use.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_forty_three_sections_bind_forty_three_data_and_eight_calls(self):
        blob,model=fixture(use);total=data=calls=0;rows=[]
        with patch.dict(use.MODEL,model):
            use.verify_context(blob)
            for symbol,a,b,address in use.SECTIONS:
                body,refs=use.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
                for site,name,relative,_ in use.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a;self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',body[at:at+4])[0],use.FUNCTIONS[name]);calls+=1
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(use.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):use.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data,calls),(532,43,8))

    def test_all_selected_calls_preserve_e8_zero_addend_target_and_frame(self):
        sites=[site for site,_,relative,_ in use.MODEL['fixups'] if relative and any(a<=site<b for _,a,b,_ in use.SECTIONS)]
        self.assertEqual(len(sites),8)
        for site in sites:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(use,**kwargs)
                with patch.dict(use.MODEL,model),self.assertRaises(ValueError):use.verify_context(blob)

    def test_complete_private_entry_frame_and_return_remain_frozen(self):
        _,model=fixture(use)
        for at in (0,8,use.SIZE-1):
            blob,_=fixture(use,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(use.MODEL,model),self.assertRaises(ValueError):use.verify_context(blob)

    def test_real_sine_alias_fields_keep_their_in_object_word_addresses(self):
        self.assertEqual(use.DATA['_horizontal_sine'],0x2300a0)
        aliases=[r for r in use.MODEL['fixups'] if r[1]=='_horizontal_sine' and r[3]>=4080]
        self.assertEqual({r[3] for r in aliases},{4080,4082,4090})
        for site,_,relative,addend in aliases:
            self.assertFalse(relative);self.assertLess(addend+1,4096)
            blob,model=fixture(use,missing=site)
            with patch.dict(use.MODEL,model),self.assertRaises(ValueError):use.verify_context(blob)

    def test_neartag_wall_and_sprite_outputs_cannot_swap(self):
        self.assertEqual(use.DATA['_use_near_wall'],0x7ded6)
        self.assertEqual(use.DATA['_use_near_sprite'],0x7ded4)
        for name in ('_use_near_wall','_use_near_sprite'):
            site=next(site for site,ext,_,_ in use.MODEL['fixups'] if ext==name and any(a<=site<b for _,a,b,_ in use.SECTIONS))
            blob,model=fixture(use,wrong_target=site)
            with patch.dict(use.MODEL,model),self.assertRaises(ValueError):use.verify_context(blob)

    def test_four_selected_branches_keep_the_retained_held_clear_cast(self):
        blob,model=fixture(use)
        self.assertEqual(len(use.MODEL['branches']),4)
        self.assertEqual(use.MODEL['continuations'],{'3109':0x2be56})
        for bad in ({},{'3109':0x2be57},{'3109':0x2c061}):
            use.verify_context.cache_clear()
            with patch.dict(use.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):use.verify_context(blob)

    def test_unselected_context_fixups_keep_presence_target_and_frame(self):
        site=next(site for site,_,_,_ in use.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in use.SECTIONS))
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            blob,model=fixture(use,**kwargs)
            with patch.dict(use.MODEL,model),self.assertRaises(ValueError):use.verify_context(blob)

    def test_phase_cannot_include_pose_or_activation(self):
        blob,model=fixture(use)
        for bounds in ([0x2bbee,0x2c061],[0x2bdd8,0x2c27a]):
            with patch.dict(use.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):use.verify_context(blob)

    def test_disjoint_destinations_remain_required(self):
        blob,model=fixture(use);one,two=use.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+use.SECTIONS[2:]
        with patch.dict(use.MODEL,model),patch.object(use,'SECTIONS',sections),self.assertRaises(ValueError):use.verify_context(blob)

    def test_private_return_and_alias_dispatch_are_not_credited_as_owner_exits(self):
        self.assertFalse(any(a<=0xec1<b for _,a,b,_ in use.SECTIONS))
        self.assertFalse(any(at<=0x2c061<at+b-a for _,a,b,at in use.SECTIONS))
