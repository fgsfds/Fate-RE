"""Protect HUD callbacks, reordered arguments and retained renderer exits."""
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture as common_fixture
import bind_render_gameplay_hud as hud

def fixture(module=hud,**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        raw[88:103]=bytes.fromhex('833d000000000074448b0d00000000');raw[120]=0x51
        for at,body in ((14,'760e'),(37,'7405'),(52,'7405')):raw[at:at+2]=bytes.fromhex(body)
        if mutate:mutate(raw)
    return common_fixture(module,mutate=fill,**kwargs)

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
        self.assertEqual((total,data,calls),(158,12,4))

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
        self.assertFalse(any(a<103 and b>97 for _,a,b,_ in hud.SECTIONS))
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
        self.assertEqual(sum(r[4] for r in rows),1215)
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

    def test_literal_bypass_and_compare_claims_are_required(self):
        blob,model=fixture()
        for sections in (tuple(r for r in hud.SECTIONS if r!=hud.BYPASS),
                         hud.SECTIONS+(hud.BYPASS,),
                         hud.SECTIONS+(('third_bypass',95,97,0x2ceba),)):
            hud.verify_context.cache_clear()
            with patch.dict(hud.MODEL,model),patch.object(hud,'SECTIONS',sections),self.assertRaises(ValueError):
                hud.verify_context(blob)

    def test_rehashed_je_cmp_return_and_extra_fallthrough_jump_are_rejected(self):
        for at,value in ((95,0x75),(96,0x43),(90,1),(165,0x90),(120,0xc3),(120,0x90),(120,0xcc)):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,value));hud.verify_context.cache_clear()
            with patch.dict(hud.MODEL,model),self.assertRaises(ValueError):hud.verify_context(blob)
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(97,99),bytes.fromhex('eb3a')))
        hud.verify_context.cache_clear()
        with patch.dict(hud.MODEL,model),self.assertRaises(ValueError):hud.verify_context(blob)

    def test_relocated_data_cannot_rewrite_unselected_bypass(self):
        inventory=sorted(hud.MODEL['fixups']+[[95,'_gameplay_hud_cachecount',False,0x0d8b4474]],key=lambda r:r[0])
        with patch.dict(hud.MODEL,dict(fixups=inventory)):
            blob,model=fixture()
            with patch.dict(hud.MODEL,model):
                canonical=tuple(r for r in hud.SECTIONS if r!=hud.BYPASS)
                hud.guard.verify_context(blob,hud.MODEL,canonical,owner_bounds=hud.OWNER_BOUNDS)
                with self.assertRaises(ValueError):hud.verify_context(blob)

    def test_cache_data_target_and_new_private_call_are_rejected(self):
        blob,model=fixture()
        data=dict(hud.MODEL['data']);data['_gameplay_hud_cachecount']+=4
        with patch.dict(hud.MODEL,dict(model,data=data)),self.assertRaises(ValueError):hud.verify_context(blob)
        from struct import pack
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(97,102),b'\xe8'+pack('<i',165-102)))
        hud.verify_context.cache_clear()
        with patch.dict(hud.MODEL,model),self.assertRaises(ValueError):hud.verify_context(blob)
