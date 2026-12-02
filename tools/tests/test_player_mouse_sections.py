"""Mouse phase ownership, retained branch and complete context guards."""
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_geometry_sections import fixture
import bind_player_mouse_sections as mouse

class PlayerMouseSections(unittest.TestCase):
    def setUp(self):mouse.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_ten_sections_bind_eleven_data_sites_and_attribution_rows(self):
        blob,model=fixture(mouse);total=data=0;rows=[]
        with patch.dict(mouse.MODEL,model):
            mouse.verify_context(blob)
            for symbol,a,b,address in mouse.SECTIONS:
                code,refs=mouse.bind_section(blob,symbol,address,{})
                total+=len(code);data+=len(refs)
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                 sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(mouse.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):mouse.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data),(139,11))

    def test_complete_private_entry_and_return_remain_frozen(self):
        _,model=fixture(mouse)
        for at in (0,8,mouse.SIZE-1):
            blob,_=fixture(mouse,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(mouse.MODEL,model),self.assertRaises(ValueError):mouse.verify_context(blob)

    def test_unselected_callback_and_data_records_are_not_ignored(self):
        sites=[next(site for site,_,relative,_ in mouse.MODEL['fixups'] if relative),
               next(site for site,_,relative,_ in mouse.MODEL['fixups'] if not relative and not any(a<=site<b for _,a,b,_ in mouse.SECTIONS))]
        for site in sites:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(mouse,**kwargs)
                with patch.dict(mouse.MODEL,model),self.assertRaises(ValueError):mouse.verify_context(blob)

    def test_selected_data_cannot_be_retargeted_or_lose_its_frame(self):
        site=next(site for site,_,_,_ in mouse.MODEL['fixups'] if any(a<=site<b for _,a,b,_ in mouse.SECTIONS))
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            blob,model=fixture(mouse,**kwargs)
            with patch.dict(mouse.MODEL,model),self.assertRaises(ValueError):mouse.verify_context(blob)

    def test_two_jles_require_retained_home_reload_continuation(self):
        blob,model=fixture(mouse);anchors=mouse.MODEL['continuations']
        self.assertEqual(anchors,{'1212':0x2b843})
        self.assertEqual(len(mouse.MODEL['branches']),2)
        for bad in ({},{'1212':0x2b843+1},{'1212':0x2b86d}):
            mouse.verify_context.cache_clear()
            with patch.dict(mouse.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):mouse.verify_context(blob)

    def test_model_cannot_expand_the_phase_to_private_wrappers(self):
        blob,model=fixture(mouse)
        with patch.dict(mouse.MODEL,dict(model,owner_bounds=[0x2b3ed,0x2c43d])),self.assertRaises(ValueError):mouse.verify_context(blob)

    def test_disjoint_destinations_remain_required_after_register_only_reorder(self):
        blob,model=fixture(mouse);one,two=mouse.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+mouse.SECTIONS[2:]
        with patch.dict(mouse.MODEL,model),patch.object(mouse,'SECTIONS',sections),self.assertRaises(ValueError):mouse.verify_context(blob)

    def test_private_epilogue_and_unmatched_owner_transfers_are_not_placed(self):
        self.assertFalse(any(a<=0x4ed<b for _,a,b,_ in mouse.SECTIONS))
        for address in (0x2b7d4,0x2b80a,0x2b81b,0x2b83a,0x2b843,0x2b84e,0x2b862):
            self.assertFalse(any(at<=address<at+b-a for _,a,b,at in mouse.SECTIONS))
