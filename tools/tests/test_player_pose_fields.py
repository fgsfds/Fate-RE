"""Wrapper-only shared Boolean returns never become placement credit."""
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture as common_fixture
import bind_player_pose_fields as target
import player_motion_context as guard

def fixture(**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        for lo,hi,expected in target.PRIVATE_SUFFIXES:raw[lo:hi]=expected
        if mutate:mutate(raw)
    return common_fixture(target,mutate=fill,**kwargs)

class PlayerPoseFields(unittest.TestCase):
    def setUp(self):target.verify_context.cache_clear()
    def tearDown(self):self.setUp()
    def test_twenty_three_sections_bind82_bytes5_data_sites_and_checked_inventory(self):
        blob,model=fixture();rows=[];total=data=0
        with patch.dict(target.MODEL,model):
            for name,a,b,address in target.SECTIONS:
                code,refs=target.bind_section(blob,name,address,{})
                total+=len(code);data+=len(refs)
                rows.append(dict(symbol=name,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(target.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):target.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data),(82,5))
    def test_all_data_fixups_keep_names_frames_and_presence(self):
        for site,_,_,_ in target.MODEL['fixups']:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(**kwargs)
                with patch.dict(target.MODEL,model),self.assertRaises(ValueError):target.verify_context(blob)
    def test_rehashed_jumps_cannot_target_setcc_and_interior_or_ret(self):
        for address in (0x26,0x2a,0x2e):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(0x61,(address-0x62)&255))
            with patch.dict(target.MODEL,model),self.assertRaises(ValueError):target.verify_context(blob)
    def test_rehashed_setcc_normalizer_and_return_changes_rejected(self):
        for at in (0x27,0x5e,0x29,0x2a,0x2e,0x60):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(target.MODEL,model),self.assertRaises(ValueError):target.verify_context(blob)
    def test_normalizers_setcc_jump_and_return_cannot_be_selected(self):
        blob,model=fixture()
        for a,b in ((0x26,0x29),(0x29,0x2e),(0x2e,0x2f),(0x5d,0x60),(0x60,0x62),(0x23,0x29)):
            sections=(('forged_suffix',a,b,target.OWNER_BOUNDS[0]),)
            with patch.dict(target.MODEL,model),patch.object(target,'SECTIONS',sections),self.assertRaises(ValueError):target.verify_context(blob)
    def test_unmodeled_call_or_indirect_or_extra_jump_predecessors_rejected(self):
        from struct import pack
        raw=bytearray(b'\x90'*109)
        for at in (3,7,0xb,0x10,0x15,0x19,0x1b,0x22,0x31,0x34,0x37,0x3c,0x40,0x47,0x4e,0x55,0x64,0x67,0x6c):raw[at]=0xc3
        for a,b,code in target.PRIVATE_SUFFIXES:raw[a:b]=code
        for extra in (b'\xe8'+pack('<i',0x29-5),b'\xeb\x27',b'\xff\xd0',b'\xff\xe0'):
            bad=bytearray(raw);bad[:len(extra)]=extra
            with self.assertRaises(ValueError):target.verify_private_tail(bytes(bad),())
    def test_fixup_cannot_overlap_any_byte_of_private_suffix(self):
        raw=bytearray(b'\x90'*109)
        for a,b,code in target.PRIVATE_SUFFIXES:raw[a:b]=code
        for site in (0x25,0x26,0x2b,0x2e,0x5a,0x5e):
            with self.assertRaises(ValueError):target.verify_private_tail(bytes(raw),((site,'fake',False,0),))
    def test_extra_public_entry_or_changed_public_name_rejected(self):
        blob,model=fixture()
        for publics in (list(target.MODEL['publics'])+[[1,0x29,'forged_entry_']],[[1,a,'fake_' if a==0x56 else n] for _,a,n in target.MODEL['publics']]):
            with patch.dict(target.MODEL,dict(model,publics=publics)),self.assertRaises(ValueError):target.verify_context(blob)
    def test_model_metadata_cannot_authorize_shared_exits(self):
        blob,model=fixture()
        with patch.dict(target.MODEL,dict(model,shared_private_return={'jump':0x60,'target':0x29})),self.assertRaises(ValueError):target.verify_context(blob)
    def test_generic_guard_still_requires_plain_private_return_by_default(self):
        blob,model=fixture()
        with patch.dict(target.MODEL,model),self.assertRaises(ValueError):
            guard.verify_context(blob,target.MODEL,target.SECTIONS,owner_bounds=target.OWNER_BOUNDS)
    def test_wrong_explicit_terminal_jump_authorization_rejected(self):
        blob,model=fixture()
        for row in ((0x56,0x62,0x60,0x2e),(0x56,0x62,0x5f,0x29),(0x4f,0x62,0x60,0x29)):
            with patch.dict(target.MODEL,model),self.assertRaises(ValueError):
                guard.verify_context(blob,target.MODEL,target.SECTIONS,owner_bounds=target.OWNER_BOUNDS,terminal_jumps=(row,))
    def test_placement_overlap_and_phase_expansion_rejected(self):
        blob,model=fixture();one,two=target.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+target.SECTIONS[2:]
        with patch.dict(target.MODEL,model),patch.object(target,'SECTIONS',sections),self.assertRaises(ValueError):target.verify_context(blob)
        with patch.dict(target.MODEL,dict(model,owner_bounds=(0x2b3ed,0x2c43d))),self.assertRaises(ValueError):target.verify_context(blob)

    def test_all_three_reuse_pairs_are_required_and_no_undeclared_pair_allowed(self):
        blob,model=fixture();pairs=target.MODEL['source_reuse']
        self.assertEqual(len(pairs),3)
        for wrong in (pairs[:-1],pairs+[[target.SECTIONS[0][0],target.SECTIONS[-1][0]]]):
            with patch.dict(target.MODEL,dict(model,source_reuse=wrong)),self.assertRaises(ValueError):target.verify_context(blob)

    def test_partial_source_overlap_cannot_replace_identical_reuse(self):
        blob,model=fixture();rows=list(target.SECTIONS);r=rows[2]
        self.assertEqual(r[1:3],(0,3))
        rows[2]=(r[0],0,2,r[3])
        with patch.dict(target.MODEL,model),patch.object(target,'SECTIONS',tuple(rows)),self.assertRaises(ValueError):target.verify_context(blob)

    def test_private_jump_cannot_target_reused_cast_source(self):
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(0x26,0x29),b'\xeb\xd8\x90'))
        with patch.dict(target.MODEL,model),self.assertRaisesRegex(ValueError,'ambiguous source ownership'):target.verify_context(blob)

    def test_frame_input_and_every_private_return_remain_frozen(self):
        _,model=fixture()
        for at in (0xc,0xf,0x38,0x3b,0x68,0x6b,3,7,0xb,0x10,0x15,0x19,0x1b,0x22,0x2e,0x31,0x34,0x37,0x3c,0x40,0x47,0x4e,0x55,0x64,0x67,0x6c):
            blob,_=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(target.MODEL,model),self.assertRaises(ValueError):target.verify_context(blob)
