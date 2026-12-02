"""Preserve renderer frame contexts and exclude their synthetic returns."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_view_fields as fields

class RenderGameplayViewFields(unittest.TestCase):
    def setUp(self):fields.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_thirteen_ordinary_contexts_bind54_nonreturn_bytes(self):
        blob,model=fixture(fields)
        with patch.dict(fields.MODEL,model):
            fields.verify_context(blob)
            parts=[fields.bind_section(blob,n,at,{}) for n,a,b,at in fields.SECTIONS]
        self.assertEqual(sum(len(body) for body,_ in parts),54)
        self.assertTrue(all(not refs for _,refs in parts))

    def test_complete_frame_displacements_and_returns_are_frozen(self):
        _,model=fixture(fields)
        for at in range(fields.SIZE):
            blob,_=fixture(fields,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            fields.verify_context.cache_clear()
            with patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)

    def test_no_frame_extent_may_claim_private_return(self):
        blob,model=fixture(fields);name,a,b,address=fields.SECTIONS[0]
        with patch.dict(fields.MODEL,model),patch.object(fields,'SECTIONS',((name,a,b+1,address),)+fields.SECTIONS[1:]),self.assertRaises(ValueError):
            fields.verify_context(blob)
