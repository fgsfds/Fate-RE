"""Complete ordinary C append, its three DATA operands and excluded RET."""
from pathlib import Path
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_numbered_tag_append as append

def fixture(**kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures/numbered-tag-append.hex').read_text())
        if mutation:mutation(raw)
    blob,model=common_fixture(append,mutate=fill,**kwargs)
    model['sha256']=append.MODEL['sha256']
    return blob,model

class NumberedTagAppend(unittest.TestCase):
    def setUp(self):append.verify_context.cache_clear()
    tearDown=setUp

    def test_complete_helper_and_three_placed_data_fields(self):
        blob,model=fixture();symbol,a,b,address=append.SECTIONS[0]
        with patch.dict(append.MODEL,model):
            raw,fixups=append.verify_context(blob)
            self.assertEqual((len(raw),len(fixups),raw[-1]),(25,3,0xc3))
            body,refs=append.bind_section(blob,symbol,address,{})
            self.assertEqual((len(body),len(refs)),(24,3))
            rows=[dict(symbol=symbol,bytes=24,raw_offset=hex(address+0x25600),
                       sha256=sha256(body).hexdigest(),le_pointers=3)]
            self.assertEqual(append.verified_context_tables(blob,rows),())

    def test_all_fields_keep_target_frame_and_presence(self):
        for site,*_ in append.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                append.verify_context.cache_clear();blob,model=fixture(**kwargs)
                with patch.dict(append.MODEL,model),self.assertRaises(ValueError):
                    append.verify_context(blob)

    def test_every_instruction_and_private_return_is_frozen(self):
        for at in range(25):
            append.verify_context.cache_clear()
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(append.MODEL,model),self.assertRaises(ValueError):
                append.verify_context(blob)
