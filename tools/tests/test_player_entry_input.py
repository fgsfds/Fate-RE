"""Input contexts keep DX carry and genuine inherited frame ownership."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_entry_input as entry

class PlayerEntryInput(unittest.TestCase):
    def setUp(self):entry.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_two_selected_operations_bind_eleven_bytes_and_one_data_site(self):
        blob,model=fixture(entry)
        with patch.dict(entry.MODEL,model):
            total=sites=0
            for name,a,b,address in entry.SECTIONS:
                code,refs=entry.bind_section(blob,name,address,{})
                total+=len(code);sites+=len(refs)
            self.assertEqual((len(entry.SECTIONS),total,sites),(2,11,1))
    def test_packed_input_fixup_keep_full_omf_contract(self):
        self.assertEqual(len(entry.MODEL['fixups']),1)
        for site,_,_,_ in entry.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site)):
                blob,model=fixture(entry,**kwargs)
                with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_input_load_and_both_private_returns_remain_frozen(self):
        _,model=fixture(entry)
        for at in (0,1,7,8,11,12):
            blob,_=fixture(entry,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_phase_cannot_expand_into_owner_prologue_or_following_comparison(self):
        blob,model=fixture(entry)
        for bounds in ((0x2b3f6,0x2b410),(0x2b402,0x2b417)):
            with patch.dict(entry.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_placed_operations_cannot_overlap(self):
        blob,model=fixture(entry);one,two=entry.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+entry.SECTIONS[2:]
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)
    def test_private_return_is_never_entry_field_coverage(self):
        blob,model=fixture(entry)
        sections=(('forged_return',7,8,0x2b402),)
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_only_real_input_data_namespace_is_accepted(self):
        blob,model=fixture(entry)
        with patch.dict(entry.MODEL,dict(model,data={'wrong_input_table':0x5ac8c})),self.assertRaises(ValueError):entry.verify_context(blob)
