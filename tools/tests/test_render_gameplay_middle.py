"""Protect ripple continuation, listener calls and excluded compiler context."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_middle as middle

class RenderGameplayMiddle(unittest.TestCase):
    def setUp(self):middle.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_five_sections_bind112_bytes_nine_data_and_four_calls(self):
        blob,model=fixture(middle)
        with patch.dict(middle.MODEL,model):
            middle.verify_context(blob)
            parts=[middle.bind_section(blob,n,at,{}) for n,a,b,at in middle.SECTIONS]
        self.assertEqual((sum(len(b) for b,_ in parts),sum(len(r) for _,r in parts)),(112,9))
        selected=lambda site:any(a<=site<b for _,a,b,_ in middle.SECTIONS)
        self.assertEqual(sum(relative and selected(site) for site,_,relative,_ in middle.MODEL['fixups']),4)
        self.assertEqual(len(middle.MODEL['fixups']),41)

    def test_all_context_fixups_keep_exact_target_frame_and_calls(self):
        for site,_,relative,_ in middle.MODEL['fixups']:
            variants=[dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)]
            if relative:
                variants.extend((dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                                 dict(mutate=lambda raw:raw.__setitem__(site,1))))
            for kwargs in variants:
                blob,model=fixture(middle,**kwargs);middle.verify_context.cache_clear()
                with patch.dict(middle.MODEL,model),self.assertRaises(ValueError):middle.verify_context(blob)

    def test_both_ripple_exits_require_retained_continuation(self):
        self.assertEqual(middle.MODEL['branches'],[[15,46,0x2cf2b],[37,46,0x2cf2b]])
        blob,model=fixture(middle)
        for anchors in ({},{'46':0x2cf2c},{'46':0x2d133}):
            middle.verify_context.cache_clear()
            with patch.dict(middle.MODEL,dict(model,continuations=anchors)),self.assertRaises(ValueError):
                middle.verify_context(blob)

    def test_wrapper_and_unselected_middle_are_frozen(self):
        _,model=fixture(middle)
        for at in (0,46,100,514,582,583):
            blob,_=fixture(middle,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            middle.verify_context.cache_clear()
            with patch.dict(middle.MODEL,model),self.assertRaises(ValueError):middle.verify_context(blob)

    def test_reordered_shifts_have_distinct_source_and_destination_ownership(self):
        shifts=[r for r in middle.SECTIONS if r[0] in ('render_listener_length_scale','render_listener_screen_half')]
        self.assertEqual(shifts,[('render_listener_length_scale',558,561,0x2d119),('render_listener_screen_half',556,558,0x2d11c)])
        self.assertFalse(any(a<=at<b for _,a,b,_ in middle.SECTIONS for at in (0,582,583)))
