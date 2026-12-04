"""Protect the complete setup context and exact clamp/callback placements."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_setup as setup

class RenderGameplaySetup(unittest.TestCase):
    def setUp(self):setup.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_six_cuts_bind48_bytes_one_data_and_two_calls(self):
        blob,model=fixture(setup)
        with patch.dict(setup.MODEL,model):
            setup.verify_context(blob)
            parts=[setup.bind_section(blob,n,at,{}) for n,a,b,at in setup.SECTIONS]
        self.assertEqual((sum(len(b) for b,_ in parts),sum(len(r) for _,r in parts)),(48,1))
        selected=lambda site:any(a<=site<b for _,a,b,_ in setup.SECTIONS)
        self.assertEqual(sum(relative and selected(site) for site,_,relative,_ in setup.MODEL['fixups']),2)
        self.assertEqual(len(setup.MODEL['fixups']),76)

    def test_complete_context_fixups_require_targets_frames_and_e8_calls(self):
        for site,_,relative,_ in setup.MODEL['fixups']:
            variants=[dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)]
            if relative:
                variants.extend((dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                                 dict(mutate=lambda raw:raw.__setitem__(site,1))))
            for kwargs in variants:
                blob,model=fixture(setup,**kwargs);setup.verify_context.cache_clear()
                with patch.dict(setup.MODEL,model),self.assertRaises(ValueError):setup.verify_context(blob)

    def test_both_initial_clamp_edges_keep_exact_destinations(self):
        self.assertEqual(setup.MODEL['branches'],[[280,286,0x2c4a2],[284,291,0x2c4a7]])
        for index in range(2):
            blob,model=fixture(setup)
            branches=[list(row) for row in setup.MODEL['branches']];branches[index][2]+=1
            setup.verify_context.cache_clear()
            with patch.dict(setup.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):
                setup.verify_context(blob)

    def test_private_helpers_index_staging_and_wrappers_stay_unplaced(self):
        selected=lambda site:any(a<=site<b for _,a,b,_ in setup.SECTIONS)
        private=[site for site,name,relative,_ in setup.MODEL['fixups'] if relative and name in ('multiply_pair_','scale16_','squared_distance12_')]
        self.assertEqual(len(private),10)
        self.assertFalse(any(selected(site) for site in private))
        self.assertFalse(any(selected(at) for at in (0,261,265,312,323,327,1173,1184,1185,1200)))
        _,model=fixture(setup)
        for at in (0,261,265,323,1184,1200):
            blob,_=fixture(setup,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            setup.verify_context.cache_clear()
            with patch.dict(setup.MODEL,model),self.assertRaises(ValueError):setup.verify_context(blob)
