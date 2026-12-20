"""Activation suffix fields, passthrough dispatcher and low-byte stores."""
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture as common_fixture
import bind_player_activation_sections as activation

def fixture(module,mutate=None,**kwargs):
    def frame(raw):
        raw[:3]=bytes.fromhex('83 ec 08')
        raw[-4:]=bytes.fromhex('83 c4 08 c3')
        for site,_,relative,_ in module.MODEL['fixups']:
            if not relative:raw[site-1]=0xb8
        if mutate:mutate(raw)
    return common_fixture(module,mutate=frame,**kwargs)


class PlayerActivationSections(unittest.TestCase):
    def setUp(self):activation.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_single_phase_binds_thirty_three_data_and_eight_calls(self):
        blob,model=fixture(activation);total=data=calls=0;rows=[]
        with patch.dict(activation.MODEL,model):
            activation.verify_context(blob)
            for symbol,a,b,address in activation.SECTIONS:
                body,refs=activation.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
                for site,name,relative,_ in activation.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a;self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',body[at:at+4])[0],activation.FUNCTIONS[name]);calls+=1
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(activation.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):activation.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data,calls),(537,33,8))

    def test_only_one_placement_and_no_control_or_assembly_overlap(self):
        from verify_assembly_suite import ROUTINES
        from verify_c_suite import OBJECT_NAMES
        from verify_c_leaf import LEAVES, LEAF_CODE_SLICES
        from restoration_registry import section_binders
        import bind_player_activation_fields as mid
        import bind_player_activation_tiles as tiles
        self.assertEqual(activation.SECTIONS,(('player_activation_phase',3,540,0x2c061),))
        self.assertEqual(LEAVES['player_activation_phase'],(0x51661,537))
        self.assertEqual(LEAF_CODE_SLICES['player_activation_phase'],('update_player_activation_',3,540,544))
        self.assertEqual({n for n,v in OBJECT_NAMES.items() if v=='pactiv'},{'player_activation_phase'})
        self.assertFalse(set(OBJECT_NAMES.values()) & {'pactfld','pactile'})
        self.assertFalse(set(section_binders()) & set(mid.PUBLICS+tiles.PUBLICS))
        self.assertFalse([n for n,_,_,at,size,_ in ROUTINES if at<0x2c27a and at+size>0x2c061])

    def test_five_frame_accesses_keep_their_instruction_boundaries(self):
        bounds=activation.MODEL['owner_boundaries']
        fields=[(0x2c0d0,4),(0x2c0f4,8),(0x2c1c2,4),(0x2c1d7,8),(0x2c1f4,8)]
        for at,size in fields:
            self.assertEqual(bounds[bounds.index(at)+1],at+size)

    def test_complete_private_prologue_frame_and_return_are_frozen(self):
        _,model=fixture(activation)
        for at in (0,3,0x76,0x9e,0x170,0x185,0x1a5,activation.SIZE-1):
            blob,_=fixture(activation,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(activation.MODEL,model),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_selected_calls_keep_e8_zero_addend_target_and_frame(self):
        for site,_,relative,_ in activation.MODEL['fixups']:
            if not relative or not any(a<=site<b for _,a,b,_ in activation.SECTIONS):continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(activation,**kwargs)
                with patch.dict(activation.MODEL,model),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_branches_keep_nine_internal_and_three_exact_phase_exits(self):
        blob,model=fixture(activation)
        branches=activation.MODEL['branches']
        self.assertEqual(len(branches),12)
        self.assertEqual([s for s,t,v in branches if (t,v)==(540,0x2c27a)],[22,291,318])
        self.assertEqual(activation.MODEL['continuations'],{'540':0x2c27a})
        with patch.dict(activation.MODEL,dict(model,branches=branches[:-1])),self.assertRaises(ValueError):
            activation.verify_context(blob)
        for anchors in ({},{'540':0x2c279},{'539':0x2c27a},{'541':0x2c27a},
                        {'540':0x2c27a,'0540':0x2c27a}):
            with patch.dict(activation.MODEL,dict(model,continuations=anchors)),self.assertRaises(ValueError):
                activation.verify_context(blob)
        with patch.dict(activation.MODEL,model),self.assertRaisesRegex(ValueError,'continuation ownership'):
            activation.guard.verify_context(blob,activation.MODEL,activation.SECTIONS,
                                            owner_bounds=activation.OWNER_BOUNDS)

    def test_changed_stack_adjustments_fail_even_with_new_digest(self):
        for at in (2,activation.SIZE-2):
            blob,model=fixture(activation,mutate=lambda raw:raw.__setitem__(at,12))
            with patch.dict(activation.MODEL,model),self.assertRaisesRegex(ValueError,'phase frame'):
                activation.verify_context(blob)

    def test_no_exit_can_branch_beyond_the_private_frame(self):
        blob,model=fixture(activation,mutate=lambda raw:raw.__setitem__(23,raw[23]+4))
        with patch.dict(activation.MODEL,model),self.assertRaisesRegex(ValueError,'leaves its C function'):
            activation.verify_context(blob)

    def test_midpoint_and_tile_fixups_keep_target_and_frame(self):
        fields=[(at,addend) for at,name,relative,addend in activation.MODEL['fixups']
                if name=='_activation_walls' and addend in (0,4,18)]
        self.assertEqual([v for _,v in fields],[18,18,0,4,0,4])
        for site,_ in fields:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(activation,**kwargs)
                with patch.dict(activation.MODEL,model),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_wall_and_sprite_dispatch_aliases_bind_the_same_preserving_entry(self):
        self.assertEqual(activation.FUNCTIONS['dispatch_hit_event_'],0x2b369)
        selected=[r for r in activation.MODEL['fixups'] if r[1]=='dispatch_hit_event_' and any(a<=r[0]<b for _,a,b,_ in activation.SECTIONS)]
        self.assertEqual(len(selected),2);self.assertTrue(all(r[2] and not r[3] for r in selected))

    def test_phase_cannot_expand_into_use_or_weapon_logic(self):
        blob,model=fixture(activation)
        for bounds in ([0x2bdd8,0x2c27a],[0x2c061,0x2c433]):
            with patch.dict(activation.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):activation.verify_context(blob)

    def test_no_private_or_partial_frame_placement(self):
        blob,model=fixture(activation)
        symbol,a,b,at=activation.SECTIONS[0]
        for sections in (((symbol,0,b,at),),((symbol,a,b-5,at),),((symbol,a,b,at+1),),
                         ((symbol,a,22,at),('other',22,b,at+22-a))):
            with patch.dict(activation.MODEL,model),patch.object(activation,'SECTIONS',sections),self.assertRaises(ValueError):
                activation.verify_context(blob)
