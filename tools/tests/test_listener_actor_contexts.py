"""Selected restoration spans and excluded external-tail guards."""
from pathlib import Path
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_render_listener_finish as listener
import bind_actor_profile_two_mode_two as actor

def fixture(module, **kwargs):
    mutation=kwargs.pop('mutate',None)
    filename='render-listener-finish' if module is listener else 'actor-profile-two-mode-two'
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures'/f'{filename}.hex').read_text())
        if mutation:mutation(raw)
    return common_fixture(module,mutate=fill,**kwargs)

class ListenerActorContexts(unittest.TestCase):
    def setUp(self):
        listener.verify_context.cache_clear();actor.verify_context.cache_clear()
    tearDown=setUp

    def test_selected_bytes_data_and_calls_bind(self):
        for module,expected in ((listener,(12,0,0)),(actor,(76,4,1))):
            blob,model=fixture(module);totals=[0,0,0];rows=[]
            with patch.dict(module.MODEL,model):
                module.verify_context(blob)
                for symbol,a,b,address in module.SECTIONS:
                    body,refs=module.bind_section(blob,symbol,address,{})
                    totals[0]+=len(body);totals[1]+=len(refs)
                    totals[2]+=sum(relative for site,_,relative,_ in module.MODEL['fixups'] if a<=site<b)
                    rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                     sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
                self.assertEqual(module.verified_context_tables(blob,rows),())
                with self.assertRaises(ValueError):module.verified_context_tables(blob,rows[:-1])
            self.assertEqual(tuple(totals),expected)

    def test_every_tail_keeps_target_frame_presence_and_zero_addend(self):
        for site in listener.TAILS:
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                listener.verify_context.cache_clear()
                blob,model=fixture(listener,**kwargs)
                with patch.dict(listener.MODEL,model),self.assertRaises(ValueError):
                    listener.verify_context(blob)

    def test_rehashed_tail_or_guard_opcode_cannot_change(self):
        for at in (10,29,264,285):
            listener.verify_context.cache_clear()
            blob,model=fixture(listener,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(listener.MODEL,model),self.assertRaises(ValueError):
                listener.verify_context(blob)

    def test_external_tail_cannot_be_selected(self):
        blob,model=fixture(listener)
        with patch.dict(listener.MODEL,model),patch.object(listener,'SECTIONS',
              listener.SECTIONS+(('forbidden_tail',285,290,0x2d1af),)),self.assertRaises(ValueError):
            listener.verify_context(blob)

    def test_tail_relative_mode_cannot_become_absolute(self):
        import copy
        model=copy.deepcopy(listener.MODEL)
        row=next(r for r in model['fixups'] if r[0]==286);row[2]=False
        with patch.dict(listener.MODEL,model):
            blob,overrides=fixture(listener)
            with patch.dict(listener.MODEL,overrides),self.assertRaises(ValueError):
                listener.verify_context(blob)

    def test_actor_complete_context_fixups_are_guarded(self):
        for site in (actor.MODEL['fixups'][0][0],actor.MODEL['fixups'][-1][0]):
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                actor.verify_context.cache_clear();blob,model=fixture(actor,**kwargs)
                with patch.dict(actor.MODEL,model),self.assertRaises(ValueError):actor.verify_context(blob)

    def test_actor_private_wrapper_and_return_remain_frozen(self):
        _,model=fixture(actor)
        for at in (0,actor.SIZE-1):
            blob,_=fixture(actor,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(actor.MODEL,model),self.assertRaises(ValueError):actor.verify_context(blob)

    def test_actor_retained_branch_anchor_cannot_move(self):
        blob,model=fixture(actor)
        with patch.dict(actor.MODEL,dict(model,continuations={'76':0x15e49})),self.assertRaises(ValueError):
            actor.verify_context(blob)
