"""Protect the active sound ABI, close-hit fields and private exits."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_close_hit as hit

class RenderGameplayCloseHit(unittest.TestCase):
    def setUp(self):hit.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_all_twelve_parts_bind169_bytes_seventeen_data_and_two_calls(self):
        blob,model=fixture(hit)
        with patch.dict(hit.MODEL,model):
            hit.verify_context(blob)
            parts=[hit.bind_section(blob,n,at,{}) for n,a,b,at in hit.SECTIONS]
        self.assertEqual((sum(len(body) for body,_ in parts),sum(len(refs) for _,refs in parts)),(169,17))
        self.assertEqual(sum(r[2] for r in hit.MODEL['fixups']),2)
        self.assertEqual(hit.FUNCTIONS['play_sound_'],0x34f79)

    def test_calls_keep_e8_zero_addend_frame_and_exact_target(self):
        for site,_,relative,_ in hit.MODEL['fixups']:
            if not relative:continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(hit,**kwargs);hit.verify_context.cache_clear()
                with patch.dict(hit.MODEL,model),self.assertRaises(ValueError):hit.verify_context(blob)

    def test_complete_data_fixups_include_unselected_bottom_read(self):
        unselected=[]
        for site,_,relative,_ in hit.MODEL['fixups']:
            if relative:continue
            if not any(a<=site<b for _,a,b,_ in hit.SECTIONS):unselected.append(site)
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(hit,**kwargs);hit.verify_context.cache_clear()
                with patch.dict(hit.MODEL,model),self.assertRaises(ValueError):hit.verify_context(blob)
        self.assertEqual(len(unselected),1)

    def test_internal_jne_requires_original_mapped_target(self):
        blob,model=fixture(hit);branches=hit.MODEL['branches']
        self.assertEqual(branches,[[21,49,0x2cd5b]])
        with patch.dict(hit.MODEL,dict(model,branches=[[21,49,0x2cd5c]])),self.assertRaises(ValueError):
            hit.verify_context(blob)

    def test_both_private_returns_and_owner_continuation_stay_unselected(self):
        self.assertFalse(any(a<=at<b for _,a,b,_ in hit.SECTIONS for at in (160,187)))
        _,model=fixture(hit)
        for at in (0,160,187):
            blob,_=fixture(hit,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            hit.verify_context.cache_clear()
            with patch.dict(hit.MODEL,model),self.assertRaises(ValueError):hit.verify_context(blob)
        blob,model=fixture(hit)
        with patch.dict(hit.MODEL,dict(model,owner_bounds=[0x2cd2a,0x2ce59])),self.assertRaises(ValueError):
            hit.verify_context(blob)
