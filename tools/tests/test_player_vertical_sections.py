"""Vertical callback typing, sector bounds and retained clamp continuation."""
from hashlib import sha256
from struct import pack,unpack
import unittest
from unittest.mock import patch
from test_player_geometry_sections import fixture
import bind_player_vertical_sections as vertical

class PlayerVerticalSections(unittest.TestCase):
    def setUp(self):vertical.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_fifty_placements_bind_data_and_three_actual_callbacks(self):
        blob,model=fixture(vertical);total=data=calls=0;rows=[]
        with patch.dict(vertical.MODEL,model):
            vertical.verify_context(blob)
            for symbol,a,b,address in vertical.SECTIONS:
                body,refs=vertical.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
                for site,name,relative,_ in vertical.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a;self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',body[at:at+4])[0],vertical.FUNCTIONS[name]);calls+=1
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(vertical.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):vertical.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data,calls),(436,28,3))

    def test_true_sector_array_base_and_lotag_addend_bind_original_field(self):
        site,name,relative,addend=next(r for r in vertical.MODEL['fixups'] if r[1]=='_vertical_sectors')
        self.assertEqual((vertical.DATA[name],addend,relative),(0x27c3a0,34,False))
        blob,model=fixture(vertical)
        symbol,a,b,address=next(r for r in vertical.SECTIONS if r[1]<=site<r[2])
        with patch.dict(vertical.MODEL,model):
            body,refs=vertical.bind_section(blob,symbol,address,{})
            self.assertEqual(refs[site-a],0x27c3c2)
            self.assertEqual(body[site-a:site-a+4],pack('<I',0x27c3c2))

    def test_all_selected_calls_keep_e8_and_zero_addends(self):
        sites=[site for site,_,rel,_ in vertical.MODEL['fixups'] if rel and any(a<=site<b for _,a,b,_ in vertical.SECTIONS)]
        self.assertEqual(len(sites),3)
        for site in sites:
            for at,value in ((site-1,0xe9),(site,1)):
                blob,model=fixture(vertical,mutate=lambda raw:raw.__setitem__(at,value))
                with patch.dict(vertical.MODEL,model),self.assertRaises(ValueError):vertical.verify_context(blob)

    def test_selected_callbacks_preserve_target_frame_and_presence(self):
        for site,_,relative,_ in vertical.MODEL['fixups']:
            if not relative or not any(a<=site<b for _,a,b,_ in vertical.SECTIONS):continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(vertical,**kwargs)
                with patch.dict(vertical.MODEL,model),self.assertRaises(ValueError):vertical.verify_context(blob)

    def test_unselected_context_fields_are_still_guarded(self):
        site=next(site for site,_,_,_ in vertical.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in vertical.SECTIONS))
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            blob,model=fixture(vertical,**kwargs)
            with patch.dict(vertical.MODEL,model),self.assertRaises(ValueError):vertical.verify_context(blob)

    def test_selected_clamp_jge_reaches_retained_player_reload(self):
        blob,model=fixture(vertical);anchors=vertical.MODEL['continuations']
        self.assertEqual(anchors,{'1669':0x2b9b2})
        self.assertEqual(vertical.MODEL['branches'],[[1652,1669,0x2b9b2]])
        for bad in ({},{'1669':0x2b9b3},{'1669':0x2bb06}):
            vertical.verify_context.cache_clear()
            with patch.dict(vertical.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):vertical.verify_context(blob)

    def test_private_wrapper_and_return_are_complete_context(self):
        _,model=fixture(vertical)
        for at in (0,8,vertical.SIZE-1):
            blob,_=fixture(vertical,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(vertical.MODEL,model),self.assertRaises(ValueError):vertical.verify_context(blob)

    def test_phase_cannot_expand_to_earlier_owner_or_epilogue(self):
        blob,model=fixture(vertical)
        with patch.dict(vertical.MODEL,dict(model,owner_bounds=[0x2b3ed,0x2c43d])),self.assertRaises(ValueError):vertical.verify_context(blob)

    def test_overlapping_destination_or_private_epilogue_is_rejected(self):
        blob,model=fixture(vertical);one,two=vertical.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+vertical.SECTIONS[2:]
        with patch.dict(vertical.MODEL,model),patch.object(vertical,'SECTIONS',sections),self.assertRaises(ValueError):vertical.verify_context(blob)
        self.assertFalse(any(a<=0x860<b for _,a,b,_ in vertical.SECTIONS))
