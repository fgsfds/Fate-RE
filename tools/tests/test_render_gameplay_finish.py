"""Protect the finish calls, complete branch graph and excluded save/return wrapper."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_finish as hit

class RenderGameplayFinish(unittest.TestCase):
    def setUp(self):hit.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_whole_body_and_wrapper_exclusion(self):
        blob,model=fixture(hit)
        with patch.dict(hit.MODEL,model):
            hit.verify_context(blob)
            body,refs=hit.bind_section(blob,hit.SECTIONS[0][0],hit.SECTIONS[0][3],{})
        self.assertEqual((len(body),len(refs)),(129,9))
        self.assertEqual(sum(r[2] for r in hit.MODEL['fixups']),5)
        self.assertEqual(hit.SECTIONS,(('render_gameplay_finish_body',2,131,0x2d133),))
        self.assertEqual(hit.SIZE,134)

    def test_all_fixups_require_exact_target_and_frame(self):
        for site,_,relative,_ in hit.MODEL['fixups']:
            variants=[dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)]
            if relative:
                variants.extend((dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                                 dict(mutate=lambda raw:raw.__setitem__(site,1))))
            for kwargs in variants:
                blob,model=fixture(hit,**kwargs);hit.verify_context.cache_clear()
                with patch.dict(hit.MODEL,model),self.assertRaises(ValueError):hit.verify_context(blob)

    def test_each_internal_branch_requires_mapped_destination(self):
        self.assertEqual(len(hit.MODEL['branches']),4)
        for index in range(4):
            blob,model=fixture(hit)
            branches=[list(row) for row in hit.MODEL['branches']]
            branches[index][2]+=1
            hit.verify_context.cache_clear()
            with patch.dict(hit.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):
                hit.verify_context(blob)

    def test_complete_unselected_wrapper_remains_guarded(self):
        _,model=fixture(hit)
        for at in (0,1,131,132,133):
            blob,_=fixture(hit,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            hit.verify_context.cache_clear()
            with patch.dict(hit.MODEL,model),self.assertRaises(ValueError):hit.verify_context(blob)
