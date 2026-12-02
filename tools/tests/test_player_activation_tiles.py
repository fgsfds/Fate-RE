"""Checked activation primitives retain DATA names, phase ownership and private tails."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_activation_tiles as entry

class PlayerActivationTiles(unittest.TestCase):
    def setUp(self):entry.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_all_sections_keep_exact_selected_extent_and_data_count(self):
        blob,model=fixture(entry)
        with patch.dict(entry.MODEL,model):
            total=sites=0
            for name,a,b,address in entry.SECTIONS:
                code,refs=entry.bind_section(blob,name,address,{})
                total+=len(code);sites+=len(refs)
            self.assertEqual((len(entry.SECTIONS),total,sites),(3, 27, 3))
    def test_every_data_fixup_keeps_form_and_presence(self):
        for site,_,_,_ in entry.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site)):
                blob,model=fixture(entry,**kwargs)
                with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_only_real_data_namespace_is_accepted(self):
        blob,model=fixture(entry)
        with patch.dict(entry.MODEL,dict(model,data={'wrong_table':0})),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_complete_private_operations_and_returns_are_frozen(self):
        _,model=fixture(entry)
        for at in (0, 8, 9, 10, 18, 19, 20, 28, 29):
            blob,_=fixture(entry,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_placed_operations_cannot_overlap(self):
        blob,model=fixture(entry);one,two=entry.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+entry.SECTIONS[2:]
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_private_returns_and_expanded_owner_bounds_are_rejected(self):
        blob,model=fixture(entry)
        ret=entry.MODEL['publics'][1][1]-1
        sections=(('forged_return',ret,ret+1,entry.OWNER_BOUNDS[0]),)
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)
        with patch.dict(entry.MODEL,dict(model,owner_bounds=(0x2b3ed,0x2c43d))),self.assertRaises(ValueError):entry.verify_context(blob)
