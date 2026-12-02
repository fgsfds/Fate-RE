"""Protect viewport geometry, private frame ownership and typed setview."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_viewport as viewport

class RenderGameplayViewport(unittest.TestCase):
    def setUp(self):viewport.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_selected_geometry_and_case_parts_bind322_bytes_and_nine_data_sites(self):
        blob,model=fixture(viewport)
        with patch.dict(viewport.MODEL,model):
            viewport.verify_context(blob)
            parts=[viewport.bind_section(blob,n,at,{}) for n,a,b,at in viewport.SECTIONS]
        self.assertEqual((sum(len(body) for body,_ in parts),sum(len(refs) for _,refs in parts)),(322,9))

    def test_setview_keeps_relative_e8_target_frame_and_zero_addend(self):
        site=next(at for at,_,relative,_ in viewport.MODEL['fixups'] if relative)
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                       dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                       dict(mutate=lambda raw:raw.__setitem__(site,1))):
            blob,model=fixture(viewport,**kwargs);viewport.verify_context.cache_clear()
            with patch.dict(viewport.MODEL,model),self.assertRaises(ValueError):viewport.verify_context(blob)

    def test_signed_player_count_and_dimension_data_keep_their_targets(self):
        for site,_,relative,_ in viewport.MODEL['fixups']:
            if relative:continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(viewport,**kwargs);viewport.verify_context.cache_clear()
                with patch.dict(viewport.MODEL,model),self.assertRaises(ValueError):viewport.verify_context(blob)

    def test_private_save_pop_and_ret_remain_complete_but_unselected(self):
        self.assertTrue(all(a>0 and b<=506 for _,a,b,_ in viewport.SECTIONS))
        _,model=fixture(viewport)
        for at in (0,506,507):
            blob,_=fixture(viewport,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            viewport.verify_context.cache_clear()
            with patch.dict(viewport.MODEL,model),self.assertRaises(ValueError):viewport.verify_context(blob)
        blob,model=fixture(viewport)
        with patch.dict(viewport.MODEL,model),patch.object(viewport,'SECTIONS',viewport.SECTIONS+(('private_return',507,508,0x2c9a1),)),self.assertRaises(ValueError):
            viewport.verify_context(blob)

    def test_phase_cannot_expand_into_following_room_context(self):
        blob,model=fixture(viewport)
        with patch.dict(viewport.MODEL,dict(model,owner_bounds=[0x2c7e6,0x2ca24])),self.assertRaises(ValueError):
            viewport.verify_context(blob)

    def test_half_right_reuse_requires_exact_declared_pairs(self):
        blob,model=fixture(viewport)
        for pairs in ([],viewport.MODEL['source_reuse']*2):
            viewport.verify_context.cache_clear()
            with patch.dict(viewport.MODEL,dict(model,source_reuse=pairs)),self.assertRaises(ValueError):
                viewport.verify_context(blob)

    def test_unselected_jump_cannot_enter_reused_half_right_copy(self):
        blob,model=fixture(viewport,mutate=lambda raw:raw.__setitem__(slice(36,38),bytes.fromhex('eb15')))
        with patch.dict(viewport.MODEL,model),self.assertRaises(ValueError):viewport.verify_context(blob)
