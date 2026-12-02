"""Freeze video-menu context, typed operands and original-address placements."""
from pathlib import Path
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_apply_video as video

def fixture(**kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text())
        if mutation:mutation(raw)
    blob,model=common_fixture(video,mutate=fill,**kwargs)
    model['sha256']=video.MODEL['sha256']
    return blob,model

class ApplyVideoContext(unittest.TestCase):
    def setUp(self):video.verify_context.cache_clear()
    tearDown=setUp

    def test_complete_context_and_typed_placements(self):
        blob,model=fixture();total=data=calls=0
        with patch.dict(video.MODEL,model):
            raw,fixups=video.verify_context(blob)
            self.assertEqual((len(raw),len(fixups),len(video.SECTIONS)),(866,66,20))
            for symbol,a,b,address in video.SECTIONS:
                code,refs=video.bind_section(blob,symbol,address,{})
                total+=len(code);data+=len(refs)
                for site,name,relative,_ in video.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a
                        self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',code[at:at+4])[0],video.FUNCTIONS[name])
                        calls+=1
            self.assertEqual((total,data,calls),(434,31,17))

    def test_every_operand_requires_its_target_frame_and_presence(self):
        for site,*_ in video.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                video.verify_context.cache_clear();blob,model=fixture(**kwargs)
                with self.subTest(site=site,kwargs=kwargs),patch.dict(video.MODEL,model),self.assertRaises(ValueError):
                    video.verify_context(blob)

    def test_unplaced_snapshot_dispatch_and_return_are_frozen(self):
        chosen={i for _,a,b,_ in video.SECTIONS for i in range(a,b)}
        raw=bytes.fromhex((Path(__file__).parent/'fixtures/apply-video.hex').read_text())
        occupied={i for site,_,relative,_ in video.MODEL['fixups'] for i in range(site-int(relative),site+4)}
        for at in [i for i in range(len(raw)) if i not in chosen and i not in occupied]:
            video.verify_context.cache_clear()
            blob,model=fixture(mutate=lambda data:data.__setitem__(at,data[at]^1))
            with self.subTest(at=at),patch.dict(video.MODEL,model),self.assertRaisesRegex(ValueError,'complete CODE'):
                video.verify_context(blob)

    def test_owner_mapping_and_instruction_boundaries_are_required(self):
        blob,model=fixture();symbol,a,b,at=video.SECTIONS[0]
        for row in ((symbol,a,video.SIZE,at),(symbol,a,b,video.OWNER_BOUNDS[0]-1),(symbol,a,b,video.OWNER_BOUNDS[1])):
            video.verify_context.cache_clear()
            with patch.dict(video.MODEL,model),patch.object(video,'SECTIONS',(row,)+video.SECTIONS[1:]),self.assertRaises(ValueError):
                video.verify_context(blob)

    def test_raw_jump_geometry_is_preserved(self):
        blob,model=fixture()
        branches=video.MODEL['branches']
        self.assertTrue(branches)
        changed=[list(row) for row in branches];changed[0][2]+=1
        with patch.dict(video.MODEL,dict(model,branches=changed)),self.assertRaises(ValueError):
            video.verify_context(blob)
