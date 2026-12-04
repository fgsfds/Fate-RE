"""Z floor branch, first-slot state and absolute helper contracts."""
from hashlib import sha256
from struct import pack,unpack
import unittest
from unittest.mock import patch
from test_player_geometry_sections import fixture
import bind_player_z_sections as z

class PlayerZSections(unittest.TestCase):
    def setUp(self):z.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_four_sections_bind_twenty_data_sites_and_three_absolute_calls(self):
        blob,model=fixture(z);total=data=calls=0;rows=[]
        with patch.dict(z.MODEL,model):
            z.verify_context(blob)
            for symbol,a,b,address in z.SECTIONS:
                body,refs=z.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
                for site,name,relative,_ in z.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a;self.assertNotIn(at,refs)
                        self.assertEqual(name,'absolute_long_')
                        self.assertEqual(address+at+4+unpack('<i',body[at:at+4])[0],0x602c3);calls+=1
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(z.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):z.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data,calls),(213,20,3))

    def test_complete_private_entry_and_return_are_frozen(self):
        _,model=fixture(z)
        for at in (0,8,z.SIZE-1):
            blob,_=fixture(z,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(z.MODEL,model),self.assertRaises(ValueError):z.verify_context(blob)

    def test_selected_absolute_calls_keep_e8_zero_addend_and_target_frame(self):
        sites=[site for site,_,relative,_ in z.MODEL['fixups'] if relative and any(a<=site<b for _,a,b,_ in z.SECTIONS)]
        self.assertEqual(len(sites),3)
        for site in sites:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(z,**kwargs)
                with patch.dict(z.MODEL,model),self.assertRaises(ValueError):z.verify_context(blob)

    def test_floor_branch_reaches_retained_global_compare(self):
        blob,model=fixture(z)
        self.assertEqual(z.MODEL['continuations'],{'2216':0x2bb4a})
        self.assertEqual(len(z.MODEL['branches']),5)
        for bad in ({},{'2216':0x2bb4b},{'2216':0x2bbee}):
            z.verify_context.cache_clear()
            with patch.dict(z.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):z.verify_context(blob)

    def test_global_hit_timer_and_defer_sites_do_not_shift_to_player_one(self):
        targets={'_entry_hit_x','_entry_hit_y','_entry_defer_mode_change','_vertical_timer'}
        selected=[(site,name,addend) for site,name,relative,addend in z.MODEL['fixups'] if name in targets and any(a<=site<b for _,a,b,_ in z.SECTIONS)]
        self.assertTrue(selected)
        for site,name,addend in selected:
            self.assertEqual(addend,0)
            blob,model=fixture(z,mutate=lambda raw:raw.__setitem__(site,2))
            with patch.dict(z.MODEL,model),self.assertRaises(ValueError):z.verify_context(blob)

    def test_unselected_context_records_keep_presence_target_and_frame(self):
        site=next(site for site,_,_,_ in z.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in z.SECTIONS))
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            blob,model=fixture(z,**kwargs)
            with patch.dict(z.MODEL,model),self.assertRaises(ValueError):z.verify_context(blob)

    def test_phase_cannot_expand_and_destinations_cannot_overlap(self):
        blob,model=fixture(z)
        with patch.dict(z.MODEL,dict(model,owner_bounds=[0x2b3ed,0x2bbee])),self.assertRaises(ValueError):z.verify_context(blob)
        one,two=z.SECTIONS[:2];sections=(one,(two[0],two[1],two[2],one[3]))+z.SECTIONS[2:]
        with patch.dict(z.MODEL,model),patch.object(z,'SECTIONS',sections),self.assertRaises(ValueError):z.verify_context(blob)

    def test_quiet_owner_di_zero_and_timer_store_remain_assembled(self):
        for address in (0x2bbdd,0x2bbe8):
            self.assertFalse(any(at<=address<at+b-a for _,a,b,at in z.SECTIONS))
        self.assertEqual(z.SECTIONS[-1][1:3],(0x93c,0x945))

    def test_owner_end_jumps_and_private_epilogue_are_not_credited(self):
        for address in (0x2bbcc,0x2bbdb):
            self.assertFalse(any(at<=address<at+b-a for _,a,b,at in z.SECTIONS))
        self.assertFalse(any(a<=0x94c<b for _,a,b,_ in z.SECTIONS))
