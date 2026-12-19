"""Three real C helpers, excluded returns and explicit source-prefix reuse."""
from pathlib import Path
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import legacy_held_buttons as fields

def fixture(**kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures/held-buttons.hex').read_text())
        if mutation:mutation(raw)
    blob,model=common_fixture(fields,mutate=fill,**kwargs)
    model['sha256']=fields.MODEL['sha256']
    return blob,model

class HeldButtons(unittest.TestCase):
    def setUp(self):fields.verify_context.cache_clear()
    tearDown=setUp

    def test_complete_context_and_all_eight_placements(self):
        blob,model=fixture();rows=[];size=le=0
        with patch.dict(fields.MODEL,model):
            raw,fixups=fields.verify_context(blob)
            self.assertEqual((len(raw),len(fixups),len(fields.PUBLICS)),(49,4,3))
            for symbol,a,b,address in fields.SECTIONS:
                body,refs=fields.bind_section(blob,symbol,address,{})
                size+=len(body);le+=len(refs)
                rows.append(dict(symbol=symbol,bytes=len(body),raw_offset=hex(address+0x25600),
                    sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual((size,le,len(rows)),(82,8,8))
            self.assertEqual(fields.verified_context_tables(blob,rows),())

    def test_all_selected_and_unselected_fields_keep_targets_and_frames(self):
        for site,*_ in fields.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site)):
                fields.verify_context.cache_clear();blob,model=fixture(**kwargs)
                with patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)

    def test_private_returns_promotions_and_excluded_mask_body_are_frozen(self):
        for at in (10,11,22,23,34,42,48):
            fields.verify_context.cache_clear()
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)

    def test_source_reuse_is_exactly_the_six_identical_prefixes(self):
        blob,model=fixture()
        for pairs in ([],fields.MODEL['source_reuse'][:-1],
                      fields.MODEL['source_reuse']+[['held_left_button_value',fields.SECTIONS[2][0]]]):
            fields.verify_context.cache_clear()
            with patch.dict(fields.MODEL,dict(model,source_reuse=pairs)),self.assertRaises(ValueError):
                fields.verify_context(blob)

    def test_reused_prefix_cannot_have_a_partial_copy(self):
        blob,model=fixture();rows=list(fields.SECTIONS)
        name,a,b,address=rows[-1];rows[-1]=(name,a+1,b,address)
        with patch.dict(fields.MODEL,model),patch.object(fields,'SECTIONS',tuple(rows)),self.assertRaises(ValueError):
            fields.verify_context(blob)
