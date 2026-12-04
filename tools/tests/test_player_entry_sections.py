"""Guard real entry preservation, deferred callbacks and the retained idle edge."""
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_geometry_sections import fixture as common_fixture
import bind_player_entry_sections as entry
import bind_player_strafe_sections as predicate

def fixture(module,**kwargs):
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        if module is entry:
            raw[:9]=entry.PROLOGUE;raw[0x430:]=entry.EPILOGUE
        if mutate:mutate(raw)
    return common_fixture(module,mutate=fill,**kwargs)

class PlayerEntrySections(unittest.TestCase):
    def setUp(self):
        entry.verify_context.cache_clear();predicate.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_complete_objects_preserve_fixup_counts_and_typed_binding(self):
        counts=[]
        for module in (entry,predicate):
            blob,model=fixture(module);total=data=calls=0;rows=[]
            with patch.dict(module.MODEL,model):
                _,fields=module.verify_context(blob)
                self.assertEqual(len(fields),len(module.MODEL['fixups']))
                for symbol,a,b,address in module.SECTIONS:
                    code,refs=module.bind_section(blob,symbol,address,{})
                    total+=len(code);data+=len(refs)
                    for site,name,relative,_ in module.MODEL['fixups']:
                        if relative and a<=site<b:
                            at=site-a
                            self.assertNotIn(at,refs)
                            self.assertEqual(address+at+4+unpack('<i',code[at:at+4])[0],module.FUNCTIONS[name])
                            calls+=1
                    rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                     sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
                self.assertEqual(module.verified_context_tables(blob,rows),())
                with self.assertRaises(ValueError):module.verified_context_tables(blob,rows[:-1])
            counts.append((total,data,calls))
        self.assertEqual(counts,[(98,7,1),(2,0,0)])

    def test_nine_byte_entry_and_private_return_are_complete_context(self):
        _,model=fixture(entry)
        for at in (0,5,6,8,entry.SIZE-1):
            blob,_=fixture(entry,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with self.subTest(at=at),patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)
        self.assertEqual(next(row[1:3] for row in entry.SECTIONS if row[3]==entry.OWNER_BOUNDS[0]),(0,9))

    def test_unselected_fields_and_selected_call_keep_targets_and_frames(self):
        sites=[next(site for site,_,relative,_ in entry.MODEL['fixups'] if relative and any(a<=site<b for _,a,b,_ in entry.SECTIONS)),
               next(site for site,_,_,_ in entry.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in entry.SECTIONS))]
        for site in sites:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(entry,**kwargs)
                with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_rehashed_call_jump_opcode_and_nonzero_addend_rejected(self):
        site=next(site for site,_,relative,_ in entry.MODEL['fixups'] if relative and any(a<=site<b for _,a,b,_ in entry.SECTIONS))
        for at,value in ((site-1,0xe9),(site,1)):
            blob,model=fixture(entry,mutate=lambda raw:raw.__setitem__(at,value))
            with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_idle_branch_keeps_its_real_private_and_owner_target(self):
        blob,model=fixture(entry);anchors=entry.MODEL['continuations']
        self.assertEqual(len(anchors),1)
        self.assertEqual(next(iter(anchors.values())),0x2b3ed+0x3cb)
        for bad in ({},dict(anchors,**{next(iter(anchors)):next(iter(anchors.values()))+1})):
            entry.verify_context.cache_clear()
            with patch.dict(entry.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_overlapping_placement_and_wrong_phase_rejected(self):
        blob,model=fixture(entry);one,two=entry.SECTIONS[:2]
        sections=(one,(two[0],two[1],two[2],one[3]))+entry.SECTIONS[2:]
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)
        with patch.dict(entry.MODEL,dict(model,owner_bounds=[0x2b49f,0x2b7c8])),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_unqualified_input_home_store_stays_out_of_this_witness(self):
        address=0x2b3ed+0x1f
        self.assertFalse(any(at<=address<at+b-a for _,a,b,at in entry.SECTIONS))

    def test_predicate_wrapper_and_original_flag_only_extent_frozen(self):
        blob,model=fixture(predicate)
        self.assertEqual(predicate.SECTIONS[0][1:3],(0,2))
        with patch.dict(predicate.MODEL,model):
            code,refs=predicate.bind_section(blob,predicate.SECTIONS[0][0],0x2b551,{})
            self.assertEqual(len(code),2);self.assertFalse(refs)
        bad,_=fixture(predicate,mutate=lambda raw:raw.__setitem__(predicate.SIZE-1,0x90))
        predicate.verify_context.cache_clear()
        with patch.dict(predicate.MODEL,model),self.assertRaises(ValueError):predicate.verify_context(bad)

    def test_outer_return_requires_the_same_real_entry_claim_and_literal_extent(self):
        blob,model=fixture(entry)
        for sections in (entry.SECTIONS[1:],tuple(r for r in entry.SECTIONS if r!=entry.EXIT_SECTION),entry.SECTIONS+(entry.EXIT_SECTION,),
                         entry.SECTIONS[:-1]+(('player_entry_return_',0x430,0x439,0x2c433),),
                         entry.SECTIONS[:-1]+(('player_entry_return_',0x430,0x43a,0x2c432),)):
            entry.verify_context.cache_clear()
            with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_rehashed_wrong_frame_or_save_order_cannot_claim_real_owner_return(self):
        for at,value in ((6,0x90),(8,0x20),(0x432,0x20),(0x433,0x5b),(0x439,0x90)):
            blob,model=fixture(entry,mutate=lambda raw:raw.__setitem__(at,value))
            with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_unselected_early_ret_is_rejected_even_with_updated_context_digest(self):
        blob,model=fixture(entry,mutate=lambda raw:raw.__setitem__(10,0xc3))
        with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_unselected_jump_cannot_enter_restore_sequence_interior(self):
        from struct import pack
        blob,model=fixture(entry,mutate=lambda raw:raw.__setitem__(slice(10,15),b'\xe9'+pack('<i',0x431-15)))
        with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_return_immediate_or_prologue_epilogue_fixups_are_rejected(self):
        raw=bytearray(b'\x90'*entry.SIZE);raw[:9]=entry.PROLOGUE;raw[0x430:]=entry.EPILOGUE
        for site in (0,6,0x42f,0x431,0x436):
            with self.assertRaises(ValueError):entry.verify_outer_return(bytes(raw),((site,'fake',False,0),))
        raw[-1]=0xc2
        with self.assertRaises(ValueError):entry.verify_outer_return(bytes(raw),())

    def test_generic_guard_retains_selected_return_ban(self):
        import player_motion_context as guard
        blob,model=fixture(entry)
        with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):
            guard.verify_context(blob,entry.MODEL,entry.SECTIONS,owner_bounds=entry.OWNER_BOUNDS)

    def test_unrelocated_call_or_indirect_transfer_cannot_bypass_return_ownership(self):
        from struct import pack
        for opcode in (b'\xe8'+pack('<i',0x431-15),b'\xff\xd0',b'\xff\xe0'):
            blob,model=fixture(entry,mutate=lambda raw:raw.__setitem__(slice(10,10+len(opcode)),opcode))
            with patch.dict(entry.MODEL,model),self.assertRaises(ValueError):entry.verify_context(blob)

    def test_outer_return_source_cannot_be_reused_as_an_ordinary_field_cut(self):
        blob,model=fixture(entry)
        sections=entry.SECTIONS+(('forged_exit_prefix_',0x430,0x433,0x2b3f8),)
        with patch.dict(entry.MODEL,model),patch.object(entry,'SECTIONS',sections),self.assertRaises(ValueError):entry.verify_context(blob)
