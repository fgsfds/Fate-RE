"""Guard the complete split-screen compiler context and call contracts."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_view as view

class RenderGameplayView(unittest.TestCase):
    def setUp(self):view.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_exact_parts_bind_all_data_and_four_calls(self):
        blob,model=fixture(view)
        with patch.dict(view.MODEL,model):
            view.verify_context(blob)
            parts=[view.bind_section(blob,n,at,{}) for n,a,b,at in view.SECTIONS]
        self.assertEqual((sum(len(body) for body,_ in parts),sum(len(refs) for _,refs in parts)),(89,9))
        self.assertEqual(sum(r[2] for r in view.MODEL['fixups']),4)

    def test_unselected_entry_frame_and_return_are_frozen(self):
        _,model=fixture(view)
        for at in (0,1,4,161,166):
            blob,_=fixture(view,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            view.verify_context.cache_clear()
            with patch.dict(view.MODEL,model),self.assertRaises(ValueError):view.verify_context(blob)
        self.assertTrue(all(a>=5 and b<=161 for _,a,b,_ in view.SECTIONS))

    def test_call_target_frame_opcode_and_addend_are_required(self):
        for site,_,relative,_ in view.MODEL['fixups']:
            if not relative:continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(view,**kwargs);view.verify_context.cache_clear()
                with patch.dict(view.MODEL,model),self.assertRaises(ValueError):view.verify_context(blob)

    def test_word_and_dword_sites_keep_distinct_typed_targets(self):
        for site,_,relative,_ in view.MODEL['fixups']:
            if relative:continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(view,**kwargs);view.verify_context.cache_clear()
                with patch.dict(view.MODEL,model),self.assertRaises(ValueError):view.verify_context(blob)
