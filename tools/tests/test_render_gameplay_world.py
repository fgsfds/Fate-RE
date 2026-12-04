"""Protect typed world calls, clip/shade fixups and retained cache ingress."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_world as world
class RenderWorld(unittest.TestCase):
    def setUp(self):world.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_forty_cuts_bind347_bytes32_data_and8_calls(self):
        blob,model=fixture(world)
        with patch.dict(world.MODEL,model):
            world.verify_context(blob)
            parts=[world.bind_section(blob,n,at,{}) for n,a,b,at in world.SECTIONS]
        self.assertEqual((len(parts),sum(len(b) for b,_ in parts),sum(len(f) for _,f in parts)),(40,347,32))
        self.assertEqual(sum(row[2] for row in world.MODEL['fixups']),8)
    def test_complete57_fields_keep_target_frame_addend_and_call_form(self):
        self.assertEqual(len(world.MODEL['fixups']),57)
        for site,_,relative,_ in world.MODEL['fixups']:
            variants=[dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)]
            if relative:
                variants.extend((dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),dict(mutate=lambda raw:raw.__setitem__(site,1))))
            for kwargs in variants:
                blob,model=fixture(world,**kwargs);world.verify_context.cache_clear()
                with patch.dict(world.MODEL,model),self.assertRaises(ValueError):world.verify_context(blob)
    def test_all_three_branch_destinations_and_cache_anchor_are_exact(self):
        self.assertEqual(len(world.MODEL['branches']),3)
        self.assertEqual(world.MODEL['continuations'],{'57':0x2ca59})
        for i in range(3):
            blob,model=fixture(world);branches=[list(x) for x in world.MODEL['branches']];branches[i][2]+=1
            world.verify_context.cache_clear()
            with patch.dict(world.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):world.verify_context(blob)
        blob,model=fixture(world);world.verify_context.cache_clear()
        with patch.dict(world.MODEL,dict(model,continuations={'57':0x2ca5a})),self.assertRaises(ValueError):world.verify_context(blob)
    def test_excluded_startdmost_and_selected_floor_shade_addends_are_pinned(self):
        self.assertIn(2,[a for _,n,_,a in world.MODEL['fixups'] if n=='_startdmost'])
        self.assertIn(28,[a for _,n,_,a in world.MODEL['fixups'] if n=='_world_sectors'])
        for site,_,_,addend in world.MODEL['fixups']:
            if not addend:continue
            blob,model=fixture(world,mutate=lambda raw:raw.__setitem__(site,raw[site]^1));world.verify_context.cache_clear()
            with patch.dict(world.MODEL,model),self.assertRaises(ValueError):world.verify_context(blob)
    def test_private_entries_and_returns_remain_guarded(self):
        positions={0,29,world.SIZE-1}|{r[1]-1 for r in world.MODEL['publics'][1:]}
        _,model=fixture(world)
        for at in positions:
            blob,_=fixture(world,mutate=lambda raw:raw.__setitem__(at,raw[at]^1));world.verify_context.cache_clear()
            with patch.dict(world.MODEL,model),self.assertRaises(ValueError):world.verify_context(blob)
