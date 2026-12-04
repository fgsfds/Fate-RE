"""Protect complete renderer loop/weapon contexts and excluded private code."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_overlay_clip as clip
import bind_render_gameplay_weapon as weapon

class RenderClipWeaponContexts(unittest.TestCase):
    def tearDown(self):
        clip.verify_context.cache_clear();weapon.verify_context.cache_clear()

    def test_complete_contexts_bind227_bytes_with16_data_sites(self):
        total=data=0
        for module in (clip,weapon):
            blob,model=fixture(module)
            with patch.dict(module.MODEL,model):
                for name,a,b,at in module.SECTIONS:
                    body,fields=module.bind_section(blob,name,at,{})
                    total+=len(body);data+=len(fields)
        self.assertEqual((total,data),(227,18))

    def test_every_complete_context_byte_is_guarded(self):
        for module in (clip,weapon):
            _,model=fixture(module)
            for at in range(module.SIZE):
                module.verify_context.cache_clear()
                blob,_=fixture(module,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(module.MODEL,model),self.assertRaises(ValueError):
                    module.verify_context(blob)

    def test_unplaced_store_fields_keep_their_target_and_frame(self):
        site=next(at for at,name,relative,addend in clip.MODEL['fixups'] if name=='_startdmost')
        for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
            clip.verify_context.cache_clear()
            blob,model=fixture(clip,**kwargs)
            with patch.dict(clip.MODEL,model),self.assertRaises(ValueError):
                clip.verify_context(blob)

    def test_clip_branches_keep_retained_join_and_reload(self):
        blob,model=fixture(clip)
        for continuations in ({'58':0x2cb9e},{'58':0x2cb9f,'117':0x2ccba}):
            clip.verify_context.cache_clear()
            model['continuations']=continuations
            with patch.dict(clip.MODEL,model),self.assertRaises(ValueError):
                clip.verify_context(blob)

    def test_weapon_draw_is_code_and_private_return_is_excluded(self):
        site=next(at for at,name,relative,addend in weapon.MODEL['fixups'] if relative)
        blob,model=fixture(weapon,wrong_target=site)
        with patch.dict(weapon.MODEL,model),self.assertRaises(ValueError):
            weapon.verify_context(blob)
        weapon.verify_context.cache_clear()
        blob,model=fixture(weapon);name,a,b,at=weapon.SECTIONS[-1]
        with patch.dict(weapon.MODEL,model),patch.object(weapon,'SECTIONS',weapon.SECTIONS[:-1]+((name,a,weapon.SIZE,at),)),self.assertRaises(ValueError):
            weapon.verify_context(blob)
