"""Entry field contexts keep signed offsets, excluded input and owner limits."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_entry_fields as entry

class PlayerEntryFields(unittest.TestCase):
    def setUp(self):entry.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_four_selected_operations_bind_twenty_two_bytes_and_one_data_site(self):
        blob,model=fixture(entry)
        with patch.dict(entry.MODEL,model):
            total=sites=0
            for name,a,b,address in entry.SECTIONS:
                code,refs=entry.bind_section(blob,name,address,{})
                total+=len(code);sites+=len(refs)
            self.assertEqual((len(entry.SECTIONS),total,sites),(4,22,1))
    def test_selected_and_excluded_input_fixups_keep_full_omf_contract(self):
        self.assertEqual(len(entry.MODEL['fixups']),2)
        for site,_,_,_ in entry.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(entry,**kwargs)
                with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_excluded_capture_and_all_private_returns_remain_frozen(self):
        _,model=fixture(entry)
        for at in (14,24,35,39,2,13,43,51):
            blob,_=fixture(entry,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_phase_cannot_expand_into_owner_prologue_or_following_comparison(self):
        blob,model=fixture(entry)
        for bounds in ((0x2b3ed,0x2b417),(0x2b3f6,0x2b41a)):
            with patch.dict(entry.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_placed_operations_cannot_overlap(self):
        blob,model=fixture(entry);one,two=entry.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+entry.SECTIONS[2:]
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_private_return_is_never_entry_field_coverage(self):
        blob,model=fixture(entry)
        sections=(('forged_return',2,3,0x2b3f6),)
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)
