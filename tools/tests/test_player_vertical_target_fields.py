"""Wrapper-only shared Boolean returns never become placement credit."""
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture as common_fixture
import bind_player_vertical_target_fields as target
import player_motion_context as guard

def fixture(**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        for lo,hi,expected in target.PRIVATE_SUFFIXES:raw[lo:hi]=expected
        if mutate:mutate(raw)
    return common_fixture(target,mutate=fill,**kwargs)

class PlayerVerticalTargetFields(unittest.TestCase):
    def setUp(self):target.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_six_sections_bind_29_bytes_four_data_sites_and_checked_inventory(self):
        blob,model=fixture();rows=[];total=data=0
        with patch.dict(target.MODEL,model):
            for name,a,b,address in target.SECTIONS:
                code,refs=target.bind_section(blob,name,address,{})
                total+=len(code);data+=len(refs)
                rows.append(dict(symbol=name,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(target.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):target.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data),(29,4))
    def test_all_data_fixups_keep_names_frames_and_presence(self):
        for site,_,_,_ in target.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(**kwargs)
                with patch.dict(target.MODEL,model),self.assertRaises(ValueError):target.verify_context(blob)
    def test_rehashed_jumps_cannot_target_setcc_and_interior_or_ret(self):
        for address in (0xd,0x11,0x15):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(0x23,(address-0x24)&255))
            with patch.dict(target.MODEL,model),self.assertRaises(ValueError):target.verify_context(blob)
    def test_rehashed_setcc_normalizer_and_return_changes_rejected(self):
        for at in (0xe,0x20,0x10,0x11,0x15,0x22):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(target.MODEL,model),self.assertRaises(ValueError):target.verify_context(blob)
    def test_normalizers_setcc_jump_and_return_cannot_be_selected(self):
        blob,model=fixture()
        for a,b in ((0xd,0x10),(0x10,0x15),(0x15,0x16),(0x1f,0x22),(0x22,0x24),(7,0x10)):
            sections=(('forged_suffix',a,b,target.OWNER_BOUNDS[0]),)
            with patch.dict(target.MODEL,model),patch.object(target,'SECTIONS',sections),self.assertRaises(ValueError):target.verify_context(blob)
    def test_unmodeled_call_or_indirect_or_extra_jump_predecessors_rejected(self):
        from struct import pack
        raw=bytearray(b'\x90'*47)
        for at in (6,0x1c,0x2b,0x2e):raw[at]=0xc3
        for a,b,code in target.PRIVATE_SUFFIXES:raw[a:b]=code
        for extra in (b'\xe8'+pack('<i',0x10-5),b'\xeb\x0e',b'\xff\xd0',b'\xff\xe0'):
            bad=bytearray(raw);bad[:len(extra)]=extra
            with self.assertRaises(ValueError):target.verify_private_tail(bytes(bad),())
    def test_fixup_cannot_overlap_any_byte_of_private_suffix(self):
        raw=bytearray(b'\x90'*47)
        for a,b,code in target.PRIVATE_SUFFIXES:raw[a:b]=code
        for site in (0xc,0xd,0x12,0x15,0x1c,0x20):
            with self.assertRaises(ValueError):target.verify_private_tail(bytes(raw),((site,'fake',False,0),))
    def test_extra_public_entry_or_changed_public_name_rejected(self):
        blob,model=fixture()
        for publics in (list(target.MODEL['publics'])+[[1,0x10,'forged_entry_']],[[1,a,'fake_' if a==0x1d else n] for _,a,n in target.MODEL['publics']]):
            with patch.dict(target.MODEL,dict(model,publics=publics)),self.assertRaises(ValueError):target.verify_context(blob)
    def test_model_metadata_cannot_authorize_shared_exits(self):
        blob,model=fixture()
        with patch.dict(target.MODEL,dict(model,shared_private_return={'jump':0x22,'target':0x10})),self.assertRaises(ValueError):target.verify_context(blob)
    def test_generic_guard_still_requires_plain_private_return_by_default(self):
        blob,model=fixture()
        with patch.dict(target.MODEL,model),self.assertRaises(ValueError):
            guard.verify_context(blob,target.MODEL,target.SECTIONS,owner_bounds=target.OWNER_BOUNDS)
    def test_wrong_explicit_terminal_jump_authorization_rejected(self):
        blob,model=fixture()
        for row in ((0x1d,0x24,0x22,0x15),(0x1d,0x24,0x21,0x10),(0x16,0x24,0x22,0x10)):
            with patch.dict(target.MODEL,model),self.assertRaises(ValueError):
                guard.verify_context(blob,target.MODEL,target.SECTIONS,owner_bounds=target.OWNER_BOUNDS,terminal_jumps=(row,))
    def test_placement_overlap_and_phase_expansion_rejected(self):
        blob,model=fixture();one,two=target.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+target.SECTIONS[2:]
        with patch.dict(target.MODEL,model),patch.object(target,'SECTIONS',sections),self.assertRaises(ValueError):target.verify_context(blob)
        with patch.dict(target.MODEL,dict(model,owner_bounds=(0x2b3ed,0x2c43d))),self.assertRaises(ValueError):target.verify_context(blob)
