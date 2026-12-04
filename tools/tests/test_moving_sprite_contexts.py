"""Typed physics fields, real event branches and private rebound ownership."""
from pathlib import Path
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_moving_sprite_physics as physics
import bind_moving_sprite_rebound as rebound
import bind_moving_sprite_kick as kick

def fixture(module,**kwargs):
    mutation=kwargs.pop('mutate',None)
    name={physics:'moving-sprite-physics',rebound:'moving-sprite-rebound',kick:'moving-sprite-kick'}[module]
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures'/f'{name}.hex').read_text())
        if mutation:mutation(raw)
    return common_fixture(module,mutate=fill,**kwargs)

class MovingSpriteContexts(unittest.TestCase):
    def setUp(self):
        physics.verify_context.cache_clear();rebound.verify_context.cache_clear();kick.verify_context.cache_clear()
    tearDown=setUp

    def test_complete_contexts_and_all_placements(self):
        for module,expected in ((physics,(53,2,1)),(rebound,(23,2,0)),(kick,(16,1,0))):
            blob,model=fixture(module);counts=[0,0,0];rows=[]
            with patch.dict(module.MODEL,model):
                module.verify_context(blob)
                for symbol,a,b,address in module.SECTIONS:
                    code,refs=module.bind_section(blob,symbol,address,{})
                    counts[0]+=len(code);counts[1]+=len(refs)
                    counts[2]+=sum(relative for site,_,relative,_ in module.MODEL['fixups'] if a<=site<b)
                    rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                     sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
                self.assertEqual(module.verified_context_tables(blob,rows),())
                with self.assertRaises(ValueError):module.verified_context_tables(blob,rows[:-1])
            self.assertEqual(tuple(counts),expected)

    def test_unselected_fixups_keep_presence_frame_and_target(self):
        for module in (physics,rebound):
            site=next(site for site,_,_,_ in module.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in module.SECTIONS))
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                module.verify_context.cache_clear();blob,model=fixture(module,**kwargs)
                with patch.dict(module.MODEL,model),self.assertRaises(ValueError):module.verify_context(blob)

    def test_selected_call_keeps_e8_zero_addend_and_target(self):
        site=next(site for site,_,rel,_ in physics.MODEL['fixups'] if rel and any(a<=site<b for _,a,b,_ in physics.SECTIONS))
        for kwargs in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=site),
                       dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                       dict(mutate=lambda raw:raw.__setitem__(site,1))):
            physics.verify_context.cache_clear();blob,model=fixture(physics,**kwargs)
            with patch.dict(physics.MODEL,model),self.assertRaises(ValueError):physics.verify_context(blob)

    def test_all_private_wrappers_and_returns_are_frozen(self):
        for module in (physics,rebound,kick):
            _,model=fixture(module)
            for at in (0,module.SIZE-1):
                blob,_=fixture(module,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(module.MODEL,model),self.assertRaises(ValueError):module.verify_context(blob)

    def test_retained_event_and_impact_successors_are_exact(self):
        blob,model=fixture(physics)
        self.assertEqual(physics.MODEL['continuations'],{'1073':0x13cf3,'1107':0x13d17})
        for anchors in ({},{'1073':0x13cf4,'1107':0x13d17}):
            physics.verify_context.cache_clear()
            with patch.dict(physics.MODEL,dict(model,continuations=anchors)),self.assertRaises(ValueError):
                physics.verify_context(blob)

    def test_private_entry_and_ret_cannot_be_credited(self):
        blob,model=fixture(rebound)
        self.assertEqual(rebound.SECTIONS[0][1:3],(13,36))
        with patch.dict(rebound.MODEL,model),patch.object(rebound,'SECTIONS',
             rebound.SECTIONS+(('return',36,37,0x13c11),)),self.assertRaises(ValueError):rebound.verify_context(blob)

    def test_kick_sine_field_keeps_frame_presence_and_addend(self):
        self.assertEqual(kick.DATA['_sine_table'],0x2300a0)
        for kwargs in (dict(missing=9),dict(wrong_frame=9),dict(mutate=lambda raw:raw.__setitem__(9,1))):
            kick.verify_context.cache_clear();blob,model=fixture(kick,**kwargs)
            with patch.dict(kick.MODEL,model),self.assertRaises(ValueError):kick.verify_context(blob)

    def test_kick_native_body_excludes_the_private_ret(self):
        self.assertEqual(kick.SECTIONS[0][1:3],(0,16))
        blob,model=fixture(kick)
        section=(*kick.SECTIONS[0][:2],17,kick.SECTIONS[0][3])
        with patch.dict(kick.MODEL,model),patch.object(kick,'SECTIONS',(section,)),self.assertRaises(ValueError):
            kick.verify_context(blob)
