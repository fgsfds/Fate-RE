"""Reject changes to camera angle contexts, typed reads and private math wrappers."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_gameplay_angle as angle
import bind_render_camera_angle_sum as sum_angle
class RenderAngle(unittest.TestCase):
    def tearDown(self):
        angle.verify_context.cache_clear();sum_angle.verify_context.cache_clear()
    def test_seven_cuts_bind61_bytes_five_data(self):
        total=data=0
        for m in (angle,sum_angle):
            blob,model=fixture(m)
            with patch.dict(m.MODEL,model):
                m.verify_context(blob)
                for n,a,b,at in m.SECTIONS:
                    body,refs=m.bind_section(blob,n,at,{})
                    total+=len(body);data+=len(refs)
        self.assertEqual((total,data),(61,5))
    def test_every_data_field_requires_original_target_and_frame(self):
        for site,_,_,_ in angle.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(angle,**kwargs);angle.verify_context.cache_clear()
                with patch.dict(angle.MODEL,model),self.assertRaises(ValueError):angle.verify_context(blob)
    def test_private_wrappers_and_historical_math_are_unselected_and_guarded(self):
        selected=lambda at:any(a<=at<b for _,a,b,_ in angle.SECTIONS)
        self.assertFalse(any(selected(at) for at in list(range(3))+list(range(42,52))+list(range(82,86))))
        for m,sites in ((angle,(0,1,2,42,48,82,85)),(sum_angle,(2,))):
            _,model=fixture(m)
            for at in sites:
                blob,_=fixture(m,mutate=lambda raw:raw.__setitem__(at,raw[at]^1));m.verify_context.cache_clear()
                with patch.dict(m.MODEL,model),self.assertRaises(ValueError):m.verify_context(blob)
    def test_zoom_frame_home_is_never_claimed_and_sources_do_not_overlap(self):
        ranges=[range(at,at+b-a) for m in (angle,sum_angle) for _,a,b,at in m.SECTIONS]
        sites=[at for r in ranges for at in r]
        self.assertEqual(len(sites),len(set(sites)))
        self.assertFalse(set(range(0x2c5a1,0x2c5a5))&set(sites))
        self.assertEqual(sum_angle.SECTIONS,(('camera_angle_sum_value',0,2,0x2c5d2),))
