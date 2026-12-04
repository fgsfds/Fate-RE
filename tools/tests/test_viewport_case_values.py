"""Guard the true coordinate-value pool and its five source aliases."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_viewport_case_values as pool

class ViewportCaseValues(unittest.TestCase):
    def setUp(self):pool.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_six_placements_bind12_bytes_without_fields_or_private_returns(self):
        blob,model=fixture(pool)
        with patch.dict(pool.MODEL,model):
            pool.verify_context(blob)
            parts=[pool.bind_section(blob,n,at,{}) for n,a,b,at in pool.SECTIONS]
        self.assertEqual(sum(len(code) for code,_ in parts),12)
        self.assertTrue(all(not fields for _,fields in parts))

    def test_all_ten_bottom_reuse_pairs_are_required(self):
        blob,model=fixture(pool)
        self.assertEqual(len(pool.MODEL['source_reuse']),10)
        for pairs in ([],pool.MODEL['source_reuse'][:-1],pool.MODEL['source_reuse']*2):
            pool.verify_context.cache_clear()
            with patch.dict(pool.MODEL,dict(model,source_reuse=pairs)),self.assertRaises(ValueError):
                pool.verify_context(blob)

    def test_complete_scalar_contexts_and_returns_are_frozen(self):
        _,model=fixture(pool)
        for at in range(pool.SIZE):
            blob,_=fixture(pool,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            pool.verify_context.cache_clear()
            with patch.dict(pool.MODEL,model),self.assertRaises(ValueError):pool.verify_context(blob)
