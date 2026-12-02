"""Guard coordinate placement, historical primitive exclusion and Z accessors."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_coordinates as coordinates
import bind_render_camera_z_fields as fields
class CameraContexts(unittest.TestCase):
    def tearDown(self):
        coordinates.verify_context.cache_clear();fields.verify_context.cache_clear()
    def test_both_contexts_and_ten_cuts_bind171_native_bytes(self):
        total=data=0
        for m in (coordinates,fields):
            blob,model=fixture(m)
            with patch.dict(m.MODEL,model):
                m.verify_context(blob)
                for n,a,b,at in m.SECTIONS:
                    body,refs=m.bind_section(blob,n,at,{})
                    total+=len(body);data+=len(refs)
        self.assertEqual((total,data),(171,20))
    def test_all_twenty_one_fields_require_target_presence_and_frame(self):
        self.assertEqual(sum(len(m.MODEL['fixups']) for m in (coordinates,fields)),21)
        for m in (coordinates,fields):
            for site,_,_,_ in m.MODEL['fixups']:
                variants=[dict(missing=site),dict(wrong_frame=site)]
                if len(m.MODEL['externals'])>2:variants.append(dict(wrong_target=site))
                for kwargs in variants:
                    blob,model=fixture(m,**kwargs);m.verify_context.cache_clear()
                    with patch.dict(m.MODEL,model),self.assertRaises(ValueError):m.verify_context(blob)
    def test_private_wrappers_and_historical_math_receive_no_credit(self):
        for lo in (25,66,107,148,189):
            self.assertFalse(any(a<=at<b for _,a,b,_ in coordinates.SECTIONS for at in range(lo,lo+6)))
        for m,positions in ((coordinates,(0,1,2,204,205)),(fields,(7,10))):
            _,model=fixture(m)
            for at in positions:
                blob,_=fixture(m,mutate=lambda raw:raw.__setitem__(at,raw[at]^1));m.verify_context.cache_clear()
                with patch.dict(m.MODEL,model),self.assertRaises(ValueError):m.verify_context(blob)
    def test_native_sources_and_placed_byte_ownership_do_not_overlap(self):
        rows=[(at,at+b-a) for m in (coordinates,fields) for _,a,b,at in m.SECTIONS]
        covered=[x for a,b in rows for x in range(a,b)]
        self.assertEqual(len(covered),len(set(covered)))
        self.assertEqual((fields.MODEL['publics'],fields.SIZE),([[1,0,'camera_prior_z_'],[1,8,'camera_z_delta_']],11))
