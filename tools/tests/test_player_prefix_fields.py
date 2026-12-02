"""Guard newly selected field contexts, caller suffix and source reuse."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_prefix_fields as prefix
import bind_player_horizontal_lane_fields as lane

class PlayerPrefixFields(unittest.TestCase):
    def setUp(self):
        prefix.verify_context.cache_clear();lane.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_all_placed_bytes_and_data_fields_bind(self):
        counts=[]
        for module in (prefix,lane):
            blob,model=fixture(module)
            with patch.dict(module.MODEL,model):
                module.verify_context(blob)
                rows=[module.bind_section(blob,n,at,{}) for n,a,b,at in module.SECTIONS]
            counts.append((sum(len(code) for code,_ in rows),sum(len(refs) for _,refs in rows)))
        self.assertEqual(counts,[(55,6),(32,1)])

    def test_both_real_coordinate_adds_need_exact_reuse_declaration(self):
        blob,model=fixture(prefix)
        with patch.dict(prefix.MODEL,dict(model,source_reuse=[])),self.assertRaises(ValueError):
            prefix.verify_context(blob)

    def test_frame_displacement_and_private_returns_are_frozen(self):
        for module in (prefix,lane):
            _,model=fixture(module)
            for at in (0,module.SIZE-1):
                blob,_=fixture(module,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                module.verify_context.cache_clear()
                with patch.dict(module.MODEL,model),self.assertRaises(ValueError):module.verify_context(blob)

    def test_all_data_targets_keep_omf_frame_and_presence(self):
        for module in (prefix,lane):
            for site,_,_,_ in module.MODEL['fixups']:
                for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                    if 'wrong_target' in kwargs and len(module.MODEL['externals'])<3:continue
                    blob,model=fixture(module,**kwargs)
                    module.verify_context.cache_clear()
                    with patch.dict(module.MODEL,model),self.assertRaises(ValueError):module.verify_context(blob)

    def test_phase_bounds_cannot_expand_to_neighboring_owner(self):
        for module in (prefix,lane):
            blob,model=fixture(module)
            with patch.dict(module.MODEL,dict(model,owner_bounds=[0x2b3ed,0x2c43d])),self.assertRaises(ValueError):
                module.verify_context(blob)
