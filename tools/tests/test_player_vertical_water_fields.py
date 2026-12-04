"""Water contexts preserve pushed arguments, partial words and ordinary returns."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_vertical_water_fields as water

class PlayerVerticalWaterFields(unittest.TestCase):
    def setUp(self):water.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_fifteen_sections_bind67_bytes_and8_data_sites(self):
        blob,model=fixture(water)
        with patch.dict(water.MODEL,model):
            total=data=0
            for name,a,b,address in water.SECTIONS:
                body,refs=water.bind_section(blob,name,address,{})
                total+=len(body);data+=len(refs)
        self.assertEqual((len(water.SECTIONS),total,data),(15,67,8))
    def test_every_fixup_preserves_data_target_frame_and_presence(self):
        for site,_,_,_ in water.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(water,**kwargs)
                with patch.dict(water.MODEL,model),self.assertRaises(ValueError):water.verify_context(blob)
    def test_frame_displacements_partial_word_ops_and_returns_frozen(self):
        _,model=fixture(water)
        for at in (0x26,0x29,0x31,0x34,0x3f,0x47,0x4e,0x51):
            blob,_=fixture(water,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(water.MODEL,model),self.assertRaises(ValueError):water.verify_context(blob)
    def test_rehashed_stack_cleaning_return_cannot_replace_ordinary_ret(self):
        blob,model=fixture(water,mutate=lambda raw:raw.__setitem__(0x4e,0xc2))
        with patch.dict(water.MODEL,model),self.assertRaises(ValueError):water.verify_context(blob)
    def test_private_return_never_becomes_water_field_coverage(self):
        blob,model=fixture(water)
        sections=(('forged_return',3,4,water.OWNER_BOUNDS[0]),)
        with patch.dict(water.MODEL,model),patch.object(water,'SECTIONS',sections),self.assertRaises(ValueError):water.verify_context(blob)
    def test_overlapping_pushed_home_placements_rejected(self):
        blob,model=fixture(water);one,two=water.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+water.SECTIONS[2:]
        with patch.dict(water.MODEL,model),patch.object(water,'SECTIONS',sections),self.assertRaises(ValueError):water.verify_context(blob)
    def test_owner_bounds_cannot_expand_to_full_player_or_control_phase(self):
        blob,model=fixture(water)
        for bounds in ((0x2b3ed,0x2c43d),(0x2b86d,0x2baa4)):
            with patch.dict(water.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):water.verify_context(blob)
    def test_model_cannot_opt_into_private_shared_exit(self):
        blob,model=fixture(water)
        with patch.dict(water.MODEL,dict(model,shared_private_return={'jump':0,'target':1})),self.assertRaises(ValueError):water.verify_context(blob)
