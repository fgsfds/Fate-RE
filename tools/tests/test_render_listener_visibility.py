"""Protect listener traversal, inherited homes and visibility CODE/DATA typing."""
import unittest
from struct import pack_into,unpack
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_listener_rank as rank
import bind_render_sector_visibility as visibility
import bind_render_overlay_clip as clip

class ListenerVisibilityContexts(unittest.TestCase):
    def tearDown(self):
        for module in (rank,visibility,clip):module.verify_context.cache_clear()

    def test_contexts_bind136_bytes_nine_data_sites_and_one_code_call(self):
        total=data=calls=0
        for module in (rank,visibility):
            blob,model=fixture(module)
            with patch.dict(module.MODEL,model):
                for name,a,b,at in module.SECTIONS:
                    body,fields=module.bind_section(blob,name,at,{})
                    total+=len(body);data+=len(fields)
                    for site,external,relative,addend in module.MODEL['fixups']:
                        if relative and a<=site<b:
                            offset=site-a
                            self.assertNotIn(offset,fields)
                            self.assertEqual(at+offset+4+unpack('<i',body[offset:offset+4])[0],0x34211)
                            calls+=1
        self.assertEqual((total,data,calls),(136,9,1))

    def test_all_private_code_and_unlinked_wrappers_are_frozen(self):
        for module in (rank,visibility):
            _,model=fixture(module)
            for at in range(module.SIZE):
                module.verify_context.cache_clear()
                blob,_=fixture(module,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(module.MODEL,model),self.assertRaises(ValueError):
                    module.verify_context(blob)

    def test_unplaced_format_call_keeps_target_frame_and_presence(self):
        site=next(at for at,name,relative,addend in rank.MODEL['fixups'] if relative)
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            rank.verify_context.cache_clear();blob,model=fixture(rank,**kwargs)
            with patch.dict(rank.MODEL,model),self.assertRaises(ValueError):
                rank.verify_context(blob)

    def test_signed_visibility_window_bias_is_a_checked_data_addend(self):
        site=next(at for at,name,relative,addend in visibility.MODEL['fixups'] if addend==4096)
        blob,model=fixture(visibility,mutate=lambda raw:pack_into('<I',raw,site,0))
        with patch.dict(visibility.MODEL,model),self.assertRaises(ValueError):
            visibility.verify_context(blob)

    def test_visibility_skip_keeps_the_real_map_player_continuation(self):
        blob,model=fixture(visibility)
        model['continuations']={'63':0x2cf64}
        with patch.dict(visibility.MODEL,model),self.assertRaises(ValueError):
            visibility.verify_context(blob)

    def test_listener_guard_cannot_place_a_private_early_return(self):
        blob,model=fixture(rank,mutate=lambda raw:raw.__setitem__(12,0xc3));name,a,b,at=rank.SECTIONS[0]
        with patch.dict(rank.MODEL,model),patch.object(rank,'SECTIONS',((name,a,13,at),)+rank.SECTIONS[1:]),self.assertRaises(ValueError):
            rank.verify_context(blob)

    def test_both_clip_stores_require_explicit_source_reuse(self):
        blob,model=fixture(clip);model['source_reuse']=[]
        with patch.dict(clip.MODEL,model),self.assertRaises(ValueError):
            clip.verify_context(blob)
