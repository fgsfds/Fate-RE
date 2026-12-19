"""Full held-sprite context, typed callbacks and unchanged branch geometry."""
from pathlib import Path
from hashlib import sha256
import copy
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import legacy_mouse_held_sprite as held

def fixture(**kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures/mouse-held-sprite.hex').read_text())
        if mutation:mutation(raw)
    blob,model=common_fixture(held,mutate=fill,**kwargs)
    model['sha256']=held.MODEL['sha256']
    return blob,model

class HeldSpriteContext(unittest.TestCase):
    def setUp(self):held.verify_context.cache_clear()
    tearDown=setUp

    def test_complete_frame_and_all_selected_operations(self):
        blob,model=fixture();rows=[];size=fields=0
        with patch.dict(held.MODEL,model):
            raw,fixups=held.verify_context(blob)
            self.assertEqual((len(raw),len(fixups)),(1084,88))
            self.assertEqual(raw[:9],bytes.fromhex('53515256575583ec1c'))
            for symbol,a,b,address in held.SECTIONS:
                code,refs=held.bind_section(blob,symbol,address,{})
                size+=len(code);fields+=len(refs)
                rows.append(dict(symbol=symbol,bytes=len(code),raw_offset=hex(address+0x25600),
                    sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual((size,fields),(373,32))
            self.assertEqual(held.verified_context_tables(blob,rows),())

    def test_all_operands_keep_presence_target_and_frame(self):
        for site,*_ in held.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                held.verify_context.cache_clear();blob,model=fixture(**kwargs)
                with patch.dict(held.MODEL,model),self.assertRaises(ValueError):
                    held.verify_context(blob)

    def test_excluded_gates_arithmetic_and_ret_are_frozen(self):
        for at in (17,30,500,850,1013,1083):
            held.verify_context.cache_clear()
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(held.MODEL,model),self.assertRaises(ValueError):held.verify_context(blob)

    def test_every_branch_keeps_its_original_continuation(self):
        for index in range(len(held.MODEL['branches'])):
            held.verify_context.cache_clear();blob,model=fixture()
            branches=copy.deepcopy(held.MODEL['branches']);branches[index][2]+=1
            with patch.dict(held.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):
                held.verify_context(blob)

    def test_calls_keep_e8_and_zero_raw_addend(self):
        for site,_,relative,_ in held.MODEL['fixups']:
            if not relative:continue
            for at in (site-1,site):
                held.verify_context.cache_clear()
                blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(held.MODEL,model),self.assertRaises(ValueError):held.verify_context(blob)

    def test_ret_cannot_be_added_to_the_selected_epilogue(self):
        blob,model=fixture()
        sections=held.SECTIONS+(('private_return',1083,1084,0x11627),)
        with patch.dict(held.MODEL,model),patch.object(held,'SECTIONS',sections),self.assertRaises(ValueError):
            held.verify_context(blob)
