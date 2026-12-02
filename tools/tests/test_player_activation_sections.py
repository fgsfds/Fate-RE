"""Activation suffix fields, passthrough dispatcher and low-byte stores."""
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_activation_sections as activation

class PlayerActivationSections(unittest.TestCase):
    def setUp(self):activation.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_thirty_two_sections_bind_twenty_nine_data_and_eight_calls(self):
        blob,model=fixture(activation);total=data=calls=0;rows=[]
        with patch.dict(activation.MODEL,model):
            activation.verify_context(blob)
            for symbol,a,b,address in activation.SECTIONS:
                body,refs=activation.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
                for site,name,relative,_ in activation.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a;self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',body[at:at+4])[0],activation.FUNCTIONS[name]);calls+=1
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(activation.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):activation.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data,calls),(458,29,8))

    def test_five_aligned_event_field_sections_credit_exactly_thirty_two_bytes(self):
        selected=[r for r in activation.SECTIONS if 'wall_frame_' in r[0] or 'sprite_frame_compare' in r[0] or r[0]=='activation_sprite_store_event']
        self.assertEqual(len(selected),5)
        self.assertEqual(sum(b-a for _,a,b,_ in selected),32)
        self.assertEqual({at for _,_,_,at in selected},{0x2c0d0,0x2c0f4,0x2c1c2,0x2c1d7,0x2c1f4})

    def test_complete_private_prologue_frame_and_return_are_frozen(self):
        _,model=fixture(activation)
        for at in (0,3,0x76,0x9e,0x170,0x185,0x1a5,activation.SIZE-1):
            blob,_=fixture(activation,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(activation.MODEL,model),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_selected_calls_keep_e8_zero_addend_target_and_frame(self):
        for site,_,relative,_ in activation.MODEL['fixups']:
            if not relative or not any(a<=site<b for _,a,b,_ in activation.SECTIONS):continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(activation,**kwargs)
                with patch.dict(activation.MODEL,model),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_all_four_selected_branches_stay_mapped_with_no_extra_anchors(self):
        blob,model=fixture(activation)
        self.assertEqual(len(activation.MODEL['branches']),4);self.assertEqual(activation.MODEL['continuations'],{})
        with patch.dict(activation.MODEL,dict(model,branches=activation.MODEL['branches'][:-1])),self.assertRaises(ValueError):activation.verify_context(blob)
        source,target,address=activation.MODEL['branches'][0]
        with patch.dict(activation.MODEL,dict(model,continuations={str(target):address})),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_unselected_data_fixups_still_keep_target_and_frame(self):
        site=next(site for site,_,_,_ in activation.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in activation.SECTIONS))
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            blob,model=fixture(activation,**kwargs)
            with patch.dict(activation.MODEL,model),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_wall_and_sprite_dispatch_aliases_bind_the_same_preserving_entry(self):
        self.assertEqual(activation.FUNCTIONS['dispatch_hit_event_'],0x2b369)
        selected=[r for r in activation.MODEL['fixups'] if r[1]=='dispatch_hit_event_' and any(a<=r[0]<b for _,a,b,_ in activation.SECTIONS)]
        self.assertEqual(len(selected),2);self.assertTrue(all(r[2] and not r[3] for r in selected))

    def test_phase_cannot_expand_into_use_or_weapon_logic(self):
        blob,model=fixture(activation)
        for bounds in ([0x2bdd8,0x2c27a],[0x2c061,0x2c433]):
            with patch.dict(activation.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_placed_coordinate_argument_sections_cannot_overlap(self):
        blob,model=fixture(activation);one,two=activation.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+activation.SECTIONS[2:]
        with patch.dict(activation.MODEL,model),patch.object(activation,'SECTIONS',sections),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_shadow_saves_return_and_epilogue_are_not_owner_coverage(self):
        self.assertFalse(any(a<4 or a<=0x228<b for _,a,b,_ in activation.SECTIONS))
