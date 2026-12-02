"""Protect HUD callbacks, reordered arguments and retained renderer exits."""
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_hud as hud

class RenderGameplayHud(unittest.TestCase):
    def setUp(self):hud.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_all_placements_bind_data_and_typed_calls(self):
        blob,model=fixture(hud);total=data=calls=0;rows=[]
        with patch.dict(hud.MODEL,model):
            hud.verify_context(blob)
            for name,a,b,address in hud.SECTIONS:
                code,refs=hud.bind_section(blob,name,address,{})
                total+=len(code);data+=len(refs)
                calls+=sum(relative for at,_,relative,_ in hud.MODEL['fixups'] if a<=at<b)
                rows.append(dict(symbol=name,bytes=len(code),raw_offset=hex(address+0x25600),sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(hud.verified_context_tables(blob,rows),())
        self.assertEqual((total,data,calls),(156,12,4))

    def test_all_call_targets_frames_and_zero_addends_are_required(self):
        for site,_,relative,_ in hud.MODEL['fixups']:
            if not relative:continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(hud,**kwargs);hud.verify_context.cache_clear()
                with patch.dict(hud.MODEL,model),self.assertRaises(ValueError):hud.verify_context(blob)

    def test_unselected_bottom_field_remains_part_of_checked_context(self):
        site=99
        self.assertFalse(any(a<=site<b for _,a,b,_ in hud.SECTIONS))
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            blob,model=fixture(hud,**kwargs)
            with patch.dict(hud.MODEL,model),self.assertRaises(ValueError):hud.verify_context(blob)

    def test_private_return_and_retained_bottom_load_are_uncredited(self):
        self.assertFalse(any(a<=165<b for _,a,b,_ in hud.SECTIONS))
        self.assertFalse(any(a<103 and b>95 for _,a,b,_ in hud.SECTIONS))
        _,model=fixture(hud)
        for at in (0,96,99,165):
            blob,_=fixture(hud,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            hud.verify_context.cache_clear()
            with patch.dict(hud.MODEL,model),self.assertRaises(ValueError):hud.verify_context(blob)

    def test_reordered_push_cannot_overlap_placed_load_or_split_pointer(self):
        blob,model=fixture(hud)
        push=next(r for r in hud.SECTIONS if r[0]=='gameplay_hud_push_right')
        for address in (0x2cec1,0x2cec3):
            sections=tuple((n,a,b,address) if n==push[0] else (n,a,b,at) for n,a,b,at in hud.SECTIONS)
            hud.verify_context.cache_clear()
            with patch.dict(hud.MODEL,model),patch.object(hud,'SECTIONS',sections),self.assertRaises(ValueError):
                hud.verify_context(blob)

    def test_selected_branches_keep_exact_owner_targets(self):
        blob,model=fixture(hud)
        branches=[list(r) for r in hud.MODEL['branches']];branches[0][2]+=1
        with patch.dict(hud.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):
            hud.verify_context(blob)

    def test_renderer_table_pointers_keep_code_class_and_group_prefix(self):
        import verify_assembly_suite as assembly
        rows=[r for r in assembly.ROUTINES if r[0].startswith('gameplay_renderer_retained_')]
        self.assertEqual(sum(r[4] for r in rows),3220)
        for site,target in ((936,0x2c43d),(1089,0x2c44d)):
            address=0x2c48d+site
            row=next(r for r in rows if r[3]<=address<r[3]+r[4])
            local=address-row[3]
            self.assertEqual(row[5][local],target)
            self.assertNotIn(local,assembly.DATA_POINTER_SITES[row[0]])
        for row in rows:
            self.assertEqual(assembly.GROUP_SLICES[row[0]],(80+row[3]-0x2c48d,3456))
        self.assertEqual(assembly.GROUP_SLICES['quadrant_view_dispatch'],(0,3456))
        self.assertEqual(assembly.GROUP_SLICES['grid_view_dispatch'],(16,3456))
