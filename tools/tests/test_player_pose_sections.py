"""Pose casts, callback classes and complete private witness ownership."""
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture as common_fixture
import bind_player_pose_sections as pose

def fixture(module=pose,**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        raw[0xb22:0xb24]=bytes.fromhex('eb3d')
        if mutate:mutate(raw)
    return common_fixture(module,mutate=fill,**kwargs)

class PlayerPoseSections(unittest.TestCase):
    def setUp(self):pose.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_thirty_two_sections_bind_thirty_data_and_six_placed_calls(self):
        blob,model=fixture(pose);total=data=calls=0;rows=[]
        with patch.dict(pose.MODEL,model):
            pose.verify_context(blob)
            for symbol,a,b,address in pose.SECTIONS:
                body,refs=pose.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
                for site,name,relative,_ in pose.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a;self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',body[at:at+4])[0],pose.FUNCTIONS[name]);calls+=1
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(pose.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):pose.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data,calls),(388,30,6))

    def test_all_five_selected_calls_keep_e8_zero_addend_and_binding(self):
        sites=[site for site,_,relative,_ in pose.MODEL['fixups'] if relative and any(a<=site<b for _,a,b,_ in pose.SECTIONS)]
        self.assertEqual(len(sites),5)
        for site in sites:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(pose,**kwargs)
                with patch.dict(pose.MODEL,model),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_five_selected_branches_require_their_retained_cast_targets(self):
        blob,model=fixture(pose);anchors=pose.MODEL['continuations']
        self.assertEqual(len(anchors),5);self.assertEqual(len(pose.MODEL['branches']),5)
        for key,value in anchors.items():
            for bad in ({k:v for k,v in anchors.items() if k!=key},dict(anchors,**{key:value+1})):
                pose.verify_context.cache_clear()
                with patch.dict(pose.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_complete_private_entry_frame_and_return_remain_frozen(self):
        _,model=fixture(pose)
        for at in (0,8,pose.SIZE-1):
            blob,_=fixture(pose,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(pose.MODEL,model),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_excluded_private_fields_are_still_guarded(self):
        site=next(site for site,_,_,_ in pose.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in pose.SECTIONS))
        for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
            blob,model=fixture(pose,**kwargs)
            with patch.dict(pose.MODEL,model),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_selected_mapping_and_count_fields_keep_original_targets(self):
        for name in ('_horizontal_player_sprite','_pose_numsectors'):
            site=next(site for site,ext,_,_ in pose.MODEL['fixups'] if ext==name and any(a<=site<b for _,a,b,_ in pose.SECTIONS))
            blob,model=fixture(pose,wrong_target=site)
            with patch.dict(pose.MODEL,model),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_phase_cannot_expand_to_earlier_prefix(self):
        blob,model=fixture(pose)
        with patch.dict(pose.MODEL,dict(model,owner_bounds=[0x2b3ed,0x2bdd8])),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_destination_overlap_is_rejected_despite_address_load_reordering(self):
        blob,model=fixture(pose);one,two=pose.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+pose.SECTIONS[2:]
        with patch.dict(pose.MODEL,model),patch.object(pose,'SECTIONS',sections),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_one_merged_private_sound_call_has_two_explicit_owner_placements(self):
        calls=[(site,name) for site,name,relative,_ in pose.MODEL['fixups'] if relative and name=='play_positioned_sound_' and any(a<=site<b for _,a,b,_ in pose.SECTIONS)]
        self.assertEqual(len(calls),1)
        self.assertTrue(any(at<=0x2bdc5<at+b-a for _,a,b,at in pose.SECTIONS))
        self.assertTrue(any(at<=0x2bd7a<at+b-a for _,a,b,at in pose.SECTIONS))

    def test_private_epilogue_is_excluded_and_replay_has_stack_capacity(self):
        self.assertFalse(any(a<=0xb75<b for _,a,b,_ in pose.SECTIONS))
        import check_player_entry as entry
        # Exercise the guard before decoding a context that would occupy the stack.
        with self.assertRaisesRegex(ValueError,'replay stack'):
            entry.replay(bytearray(0x400000),b'\x90'*(entry.FRAME-entry.PRIVATE),{},True)

    def test_only_literal_second_call_can_reuse_the_canonical_call(self):
        blob,model=fixture()
        badrows=(pose.SECTIONS[:-1],pose.SECTIONS+(pose.CALL_ALIAS,),
                 pose.SECTIONS[:-1]+(('third_alias',0xb61,0xb66,0x2bd79),),
                 pose.SECTIONS[:-1]+(('pose_invalid_sound_call',0xb61,0xb65,0x2bd7a),))
        for rows in badrows:
            pose.verify_context.cache_clear()
            with patch.dict(pose.MODEL,model),patch.object(pose,'SECTIONS',rows),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_alias_and_canonical_calls_bind_exact_targets_and_returns(self):
        blob,model=fixture()
        with patch.dict(pose.MODEL,model):
            for row,expected in ((pose.CALL_ALIAS,'e8f7910000'),(pose.CANONICAL_CALL,'e8ac910000')):
                body,refs=pose.bind_section(blob,row[0],row[3],{})
                self.assertEqual(body.hex(),expected);self.assertEqual(refs,{})
                self.assertEqual(row[3]+5+unpack('<i',body[1:])[0],0x34f76)

    def test_generic_call_reuse_is_still_forbidden(self):
        import player_motion_context as guard
        blob,model=fixture()
        with patch.dict(pose.MODEL,model),self.assertRaises(ValueError):
            guard.verify_context(blob,pose.MODEL,pose.SECTIONS,owner_bounds=pose.OWNER_BOUNDS)

    def test_predecessor_target_and_call_opcode_cannot_change_when_rehashed(self):
        for at,value in ((0xb23,0x3e),(0xb22,0x75),(0xb61,0xe9),(0xb62,1)):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,value))
            with patch.dict(pose.MODEL,model),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_alias_callee_and_metadata_optins_are_pinned(self):
        blob,model=fixture()
        with patch.dict(pose.MODEL,dict(model,functions=dict(pose.FUNCTIONS,play_positioned_sound_=0x34f77))),self.assertRaises(ValueError):pose.verify_context(blob)
        with patch.dict(pose.MODEL,dict(model,call_reuse=True)),self.assertRaises(ValueError):pose.verify_context(blob)

    def test_omf_data_field_cannot_cover_the_unselected_private_jump(self):
        fields=pose.MODEL['fixups']+[[0xb20,'_horizontal_x',False,0x3deb1824]]
        def fill(raw):raw[0xb1f:0xb24]=bytes.fromhex('902418eb3d')
        with patch.dict(pose.MODEL,fixups=fields):
            blob,model=fixture(mutate=fill)
            with patch.dict(pose.MODEL,model),self.assertRaisesRegex(ValueError,'private transfer fixup'):pose.verify_context(blob)

    def test_selected_predecessor_or_alias_ingress_is_rejected(self):
        blob,model=fixture()
        rows=pose.SECTIONS+(('selected_pred',0xb22,0xb24,0x2bd6f),)
        with patch.dict(pose.MODEL,model),patch.object(pose,'SECTIONS',rows),self.assertRaises(ValueError):pose.verify_context(blob)
        anchors=dict(pose.MODEL['continuations'],**{str(0xb61):0x2bd7a})
        with patch.dict(pose.MODEL,dict(model,continuations=anchors)),self.assertRaises(ValueError):pose.verify_context(blob)
