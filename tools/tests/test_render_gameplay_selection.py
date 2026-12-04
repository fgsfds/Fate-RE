"""Protect the full split-selection compiler graph and retained continuations."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_selection as selection
class SplitSelection(unittest.TestCase):
    def setUp(self):selection.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_twenty_cuts_bind356_bytes_35_data_and_15_branches(self):
        blob,model=fixture(selection)
        with patch.dict(selection.MODEL,model):
            selection.verify_context(blob)
            parts=[selection.bind_section(blob,n,at,{}) for n,a,b,at in selection.SECTIONS]
        self.assertEqual((len(parts),sum(len(b) for b,_ in parts),sum(len(f) for _,f in parts)),(20,356,35))
        self.assertEqual(len(selection.MODEL['branches']),15)
    def test_all_39_fixups_require_exact_target_frame_and_call_form(self):
        self.assertEqual(len(selection.MODEL['fixups']),39)
        for site,_,relative,_ in selection.MODEL['fixups']:
            variants=[dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)]
            if relative:
                variants.extend((dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),dict(mutate=lambda raw:raw.__setitem__(site,1))))
            for kwargs in variants:
                blob,model=fixture(selection,**kwargs);selection.verify_context.cache_clear()
                with patch.dict(selection.MODEL,model),self.assertRaises(ValueError):selection.verify_context(blob)
    def test_both_retained_continuations_keep_their_owner_destinations(self):
        self.assertEqual(len(selection.MODEL['continuations']),2)
        for key in selection.MODEL['continuations']:
            blob,model=fixture(selection)
            anchors=dict(selection.MODEL['continuations']);anchors[key]+=1
            selection.verify_context.cache_clear()
            with patch.dict(selection.MODEL,dict(model,continuations=anchors)),self.assertRaises(ValueError):selection.verify_context(blob)
    def test_private_distance_call_and_returns_cannot_receive_credit(self):
        calls=[site for site,_,relative,_ in selection.MODEL['fixups'] if relative]
        self.assertEqual(len(calls),1)
        self.assertFalse(any(a<=at<b for _,a,b,_ in selection.SECTIONS for at in calls))
        _,model=fixture(selection)
        for at in (0,3,calls[0]-1,512,520,528):
            blob,_=fixture(selection,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            selection.verify_context.cache_clear()
            with patch.dict(selection.MODEL,model),self.assertRaises(ValueError):selection.verify_context(blob)
    def test_every_branch_requires_the_exact_mapped_target(self):
        for index in range(15):
            blob,model=fixture(selection)
            branches=[list(row) for row in selection.MODEL['branches']];branches[index][2]+=1
            selection.verify_context.cache_clear()
            with patch.dict(selection.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):selection.verify_context(blob)
