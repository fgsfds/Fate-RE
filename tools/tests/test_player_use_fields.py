"""Water contexts preserve pushed arguments, partial words and ordinary returns."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_use_fields as water

class PlayerUseFields(unittest.TestCase):
    def setUp(self):water.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_fifteen_sections_bind74_bytes_and7_data_sites(self):
        blob,model=fixture(water)
        with patch.dict(water.MODEL,model):
            total=data=0
            for name,a,b,address in water.SECTIONS:
                body,refs=water.bind_section(blob,name,address,{})
                total+=len(body);data+=len(refs)
        self.assertEqual((len(water.SECTIONS),total,data),(15,74,7))
    def test_every_fixup_preserves_data_target_frame_and_presence(self):
        for site,_,_,_ in water.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(water,**kwargs)
                with patch.dict(water.MODEL,model),self.assertRaises(ValueError):water.verify_context(blob)
    def test_frame_displacements_partial_word_ops_and_returns_frozen(self):
        _,model=fixture(water)
        for at in (8,11,12,14,28,36,44,52,60,68,72,75,78,81):
            blob,_=fixture(water,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(water.MODEL,model),self.assertRaises(ValueError):water.verify_context(blob)
    def test_rehashed_stack_cleaning_return_cannot_replace_ordinary_ret(self):
        blob,model=fixture(water,mutate=lambda raw:raw.__setitem__(12,0xc2))
        with patch.dict(water.MODEL,model),self.assertRaises(ValueError):water.verify_context(blob)
    def test_private_return_never_becomes_water_field_coverage(self):
        blob,model=fixture(water)
        sections=(('forged_return',7,8,water.OWNER_BOUNDS[0]),)
        with patch.dict(water.MODEL,model),patch.object(water,'SECTIONS',sections),self.assertRaises(ValueError):water.verify_context(blob)
    def test_overlapping_pushed_home_placements_rejected(self):
        blob,model=fixture(water);one,two=water.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+water.SECTIONS[2:]
        with patch.dict(water.MODEL,model),patch.object(water,'SECTIONS',sections),self.assertRaises(ValueError):water.verify_context(blob)
    def test_owner_bounds_cannot_expand_to_full_player_or_control_phase(self):
        blob,model=fixture(water)
        for bounds in ((0x2b3ed,0x2c43d),(0x2bdd8,0x2c27a)):
            with patch.dict(water.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):water.verify_context(blob)
    def test_model_cannot_opt_into_private_shared_exit(self):
        blob,model=fixture(water)
        with patch.dict(water.MODEL,dict(model,shared_private_return={'jump':0,'target':1})),self.assertRaises(ValueError):water.verify_context(blob)

    def test_two_real_frame_cast_reuses_are_required(self):
        blob,model=fixture(water);pairs=water.MODEL['source_reuse']
        self.assertEqual(len(pairs),2)
        with patch.dict(water.MODEL,dict(model,source_reuse=pairs[:1])),self.assertRaises(ValueError):water.verify_context(blob)
        rows=list(water.SECTIONS);r=rows[4];self.assertEqual(r[1:3],(8,12));rows[4]=(r[0],8,11,r[3])
        with patch.dict(water.MODEL,model),patch.object(water,'SECTIONS',tuple(rows)),self.assertRaises(ValueError):water.verify_context(blob)

    def test_sentinel_aliases_use_real_region_offsets_before_pointer_formation(self):
        region=next(name for name,value in water.DATA.items() if value==0x2300a0)
        addends={r[3] for r in water.MODEL['fixups'] if r[1]==region}
        self.assertEqual(addends,{0x1010,0x1012,0x101a})
        for wall in (-1,0,1,8191):
            for field in (16,18,26):
                offset=(wall*32+0x1000+field)&0xffffffff
                self.assertLessEqual(offset+2,0x41000)
                if wall==-1:self.assertIn(offset,(4080,4082,4090))
