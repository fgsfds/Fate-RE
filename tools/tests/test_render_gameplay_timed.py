"""Protect timed copying, callback ABI, retained arms and wrapper exclusions."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_timed as timed
class TimedMessage(unittest.TestCase):
    def setUp(self):timed.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test22_sections_bind158_bytes10_data_and_one_call(self):
        blob,model=fixture(timed)
        with patch.dict(timed.MODEL,model):
            timed.verify_context(blob)
            parts=[timed.bind_section(blob,n,at,{}) for n,a,b,at in timed.SECTIONS]
        self.assertEqual((len(parts),sum(len(b) for b,_ in parts),sum(len(f) for _,f in parts)),(22,158,10))
        self.assertEqual(sum(x[2] for x in timed.MODEL['fixups']),1)
    def test_complete13_fields_keep_target_frame_and_e8(self):
        self.assertEqual(len(timed.MODEL['fixups']),13)
        for site,_,relative,_ in timed.MODEL['fixups']:
            variants=[dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)]
            if relative:variants.extend((dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),dict(mutate=lambda raw:raw.__setitem__(site,1))))
            for kwargs in variants:
                blob,model=fixture(timed,**kwargs);timed.verify_context.cache_clear()
                with patch.dict(timed.MODEL,model),self.assertRaises(ValueError):timed.verify_context(blob)
    def test_all_six_branch_destinations_are_exact(self):
        self.assertEqual(len(timed.MODEL['branches']),6)
        for i in range(6):
            blob,model=fixture(timed);branches=[list(x) for x in timed.MODEL['branches']];branches[i][2]+=1
            timed.verify_context.cache_clear()
            with patch.dict(timed.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):timed.verify_context(blob)
    def test_wrappers_are_guarded_and_unselected(self):
        _,model=fixture(timed)
        for at in (0,203,204):
            self.assertFalse(any(a<=at<b for _,a,b,_ in timed.SECTIONS))
            blob,_=fixture(timed,mutate=lambda raw:raw.__setitem__(at,raw[at]^1));timed.verify_context.cache_clear()
            with patch.dict(timed.MODEL,model),self.assertRaises(ValueError):timed.verify_context(blob)
