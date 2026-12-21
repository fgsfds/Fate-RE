"""Geometry-specific signed addends, phase bounds and repeated cursor ownership."""
from hashlib import sha256
from struct import pack
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_player_geometry_sections as motion
import bind_player_geometry_fields as fields

def fixture(module=motion,**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        # The genuine idle-store displacement is -2. Keep it inside a decoded
        # instruction rather than treating its four raw bytes as opcodes.
        for site,_,relative,addend in module.MODEL['fixups']:
            if not relative and addend>=0x80000000:
                raw[site-4:site]=bytes.fromhex('66891c45')
        if mutate:mutate(raw)
    return common_fixture(module,mutate=fill,**kwargs)

class PlayerGeometrySections(unittest.TestCase):
    def setUp(self):
        motion.verify_context.cache_clear();fields.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_complete_contexts_bind_all_fields_and_attribution_rows(self):
        counts=[]
        for module in (motion,fields):
            blob,model=fixture(module);total=data=calls=0;rows=[]
            with patch.dict(module.MODEL,model):
                _,fixups=module.verify_context(blob)
                self.assertEqual(len(fixups),len(module.MODEL['fixups']))
                for symbol,a,b,address in module.SECTIONS:
                    body,refs=module.bind_section(blob,symbol,address,{})
                    total+=len(body);data+=len(refs)
                    calls+=sum(relative for site,_,relative,_ in module.MODEL['fixups'] if a<=site<b)
                    rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                     sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
                self.assertEqual(module.verified_context_tables(blob,rows),())
                with self.assertRaises(ValueError):module.verified_context_tables(blob,rows[:-1])
            counts.append((total,data,calls))
        self.assertEqual(counts,[(62,5,2),(98,12,0)])

    def test_negative_omf_displacement_binds_real_history_base_minus_two(self):
        blob,model=fixture();site,name,relative,addend=next(r for r in motion.MODEL['fixups'] if r[3]>=0x80000000)
        self.assertFalse(relative);self.assertEqual(addend,0xfffffffe)
        symbol,a,b,address=next(r for r in motion.CONTROL_SECTIONS if r[1]<=site<r[2])
        with patch.dict(motion.MODEL,model):
            body,refs=motion.bind_section(blob,symbol,address,{})
            self.assertEqual(refs[site-a],motion.DATA[name]-2)
            self.assertEqual(body[site-a:site-a+4],pack('<I',0x85258))

    def test_negative_addend_keeps_frame_target_presence_and_raw_value_guards(self):
        site=next(r[0] for r in motion.MODEL['fixups'] if r[3]>=0x80000000)
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                       dict(mutate=lambda raw:raw.__setitem__(site,0xfd))):
            blob,model=fixture(**kwargs)
            with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_signed_addend_underflow_is_not_silently_wrapped_to_a_fake_pointer(self):
        blob,model=fixture();site,name,_,_=next(r for r in motion.MODEL['fixups'] if r[3]>=0x80000000)
        symbol,a,b,address=next(r for r in motion.CONTROL_SECTIONS if r[1]<=site<r[2])
        with patch.dict(motion.MODEL,model),patch.dict(motion.DATA,{name:1}),self.assertRaisesRegex(ValueError,'DATA target overflow'):
            motion.bind_section(blob,symbol,address,{})

    def test_model_cannot_expand_its_wrapper_owned_phase(self):
        blob,model=fixture()
        with patch.dict(motion.MODEL,dict(model,owner_bounds=[0x2b49f,0x2b7c8])),self.assertRaisesRegex(ValueError,'owner bounds'):
            motion.verify_context(blob)

    def test_unselected_store_turn_save_and_every_private_return_frozen(self):
        _,model=fixture(fields)
        start=next(at for _,at,name in fields.MODEL['publics'] if name=='player_geometry_store_turn_')
        positions=[start]+[row[1]-1 for row in fields.MODEL['publics'][1:]]+[fields.SIZE-1]
        for at in positions:
            blob,_=fixture(fields,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with self.subTest(at=at),patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)

    def test_reused_cursor_zero_cannot_receive_an_unselected_private_jump(self):
        source=next(r for r in motion.CONTROL_SECTIONS if r[0]=='player_geometry_383_')
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(0,5),b'\xe9'+pack('<i',source[1]-5)))
        with patch.dict(motion.MODEL,model),self.assertRaisesRegex(ValueError,'ambiguous source'):
            motion.verify_context(blob)

    def test_continuation_cannot_overlap_first_copy_of_reused_zero(self):
        blob,model=fixture()
        first=next(r for r in motion.CONTROL_SECTIONS if r[0]=='player_geometry_383_')
        anchors=dict(motion.MODEL['continuations']);anchors[next(iter(anchors))]=first[3]
        with patch.dict(motion.MODEL,dict(model,continuations=anchors)),self.assertRaisesRegex(ValueError,'retained continuation ownership'):
            motion.verify_context(blob)
