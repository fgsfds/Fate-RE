"""Adversarial checks for player motion contexts, reuse and LE/CODE typing."""
from hashlib import sha256
from struct import pack,unpack
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from test_match_objects import record
from test_guarded_switch_sections import fixture as object_fixture
import bind_player_horizontal_sections as motion
import bind_player_motion_fields as fields

def fixture(module=motion,**kwargs):
    inventory=module.MODEL['fixups']
    cfg=SimpleNamespace(GROUP_SIZE=module.SIZE,EXTERNALS=module.MODEL['externals'],
        PUBLIC=module.PUBLICS[0],PREFIX=module.MODEL['publics'][0][1],FIXUPS=[
            [1,site,4,9,relative,[1,2],[2,module.MODEL['externals'].index(name)],0,name,addend]
            for site,name,relative,addend in inventory])
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        occupied={p for site,_,relative,_ in inventory for p in range(site-int(relative),site+4)}
        for at in range(len(raw)):
            if at not in occupied:raw[at]=0x90
        for source,target,_ in module.MODEL['branches']:
            delta=target-source-2
            if -128<=delta<=127:raw[source:source+2]=bytes((0xeb,delta&255))
            else:raw[source:source+5]=b'\xe9'+pack('<i',target-source-5)
        for end in [r[1] for r in module.MODEL['publics'][1:]]+[len(raw)]:raw[end-1]=0xc3
        if module is fields:raw[:4]=bytes.fromhex("8b442418")
        if mutate:mutate(raw)
    blob,digest=object_fixture(cfg,mutate=fill,**kwargs)
    for _,start,name in module.MODEL['publics'][1:]:
        public=name.encode()
        blob+=record(0x91,b'\x00\x01'+bytes((len(public),))+public+start.to_bytes(4,'little')+b'\x00')
    bounds=getattr(module,'MOTION_BOUNDS',getattr(module,'OWNER_BOUNDS',module.guard.PHASE_BOUNDS))
    boundaries=list(range(*bounds))+[bounds[1]]
    if module is fields:boundaries += [0x2b843,0x2b847]
    return blob,dict(sha256=digest,owner_boundaries=boundaries)


class PlayerMotionSections(unittest.TestCase):
    def setUp(self):
        motion.verify_context.cache_clear();fields.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_all_fixup_fields_survive_context_guard_and_typed_binding(self):
        counts=[]
        for module in (motion,fields):
            blob,model=fixture(module);total=data=calls=0
            with patch.dict(module.MODEL,model):
                raw,fixups=module.verify_context(blob)
                self.assertEqual(len(fixups),len(module.MODEL['fixups']))
                for symbol,a,b,address in module.SECTIONS:
                    code,refs=module.bind_section(blob,symbol,address,{})
                    total+=len(code);data+=len(refs)
                    for site,name,relative,_ in module.MODEL['fixups']:
                        if relative and a<=site<b:
                            at=site-a
                            self.assertNotIn(at,refs)
                            self.assertEqual(address+at+4+unpack('<i',code[at:at+4])[0],module.FUNCTIONS[name])
                            calls+=1
            counts.append((total,data,calls))
        self.assertEqual(counts,[(317,23,2),(67,2,0)])

    def test_complete_wrappers_and_all_private_returns_frozen(self):
        for module in (motion,fields):
            _,model=fixture(module)
            sites=[0,module.SIZE-1]+[r[1]-1 for r in module.MODEL['publics'][1:]]
            for at in sites:
                blob,_=fixture(module,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with self.subTest(module=module.__name__,at=at),patch.dict(module.MODEL,model),self.assertRaises(ValueError):
                    module.verify_context(blob)

    def test_unselected_fields_and_relative_calls_guard_target_frame_presence(self):
        sites=[next(site for site,_,relative,_ in motion.MODEL['fixups'] if relative),
               next(site for site,_,_,_ in motion.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in motion.SECTIONS))]
        for site in sites:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(**kwargs)
                with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_call_must_remain_e8_with_zero_addend(self):
        site=next(site for site,_,relative,_ in motion.MODEL['fixups'] if relative)
        for at,value in ((site,1),(site-1,0xe9)):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,value))
            with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_continuations_are_explicit_and_exact(self):
        blob,model=fixture();anchors=motion.MODEL['continuations']
        for bad in ({},dict(anchors,**{next(iter(anchors)):next(iter(anchors.values()))+1})):
            motion.verify_context.cache_clear()
            with patch.dict(motion.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_only_exact_named_nonbranching_source_reuse_is_allowed(self):
        blob,model=fixture(fields)
        for declared in ([],[['unknown','other']],fields.MODEL['source_reuse']*2,
                         [[fields.SECTIONS[0][0],fields.SECTIONS[0][0]]],[[[],{}]]):
            fields.verify_context.cache_clear()
            with patch.dict(fields.MODEL,dict(model,source_reuse=declared)),self.assertRaises(ValueError):fields.verify_context(blob)
        one=next(r for r in fields.SECTIONS if r[2]-r[1]==3)
        extra=('partial',one[1]+1,one[2],motion.guard.PHASE_BOUNDS[0])
        fields.verify_context.cache_clear()
        with patch.dict(fields.MODEL,model),patch.object(fields,'SECTIONS',fields.SECTIONS+(extra,)),self.assertRaises(ValueError):
            fields.verify_context(blob)

    def test_source_destination_overlap_and_new_public_rejected(self):
        blob,model=fixture();one,two=motion.SECTIONS[:2]
        for sections in (motion.SECTIONS+(('duplicate',*one[1:]),),
                         (one,(two[0],two[1],two[2],one[3]))+motion.SECTIONS[2:]):
            motion.verify_context.cache_clear()
            with patch.dict(motion.MODEL,model),patch.object(motion,'SECTIONS',sections),self.assertRaises(ValueError):motion.verify_context(blob)
        blob,model=fixture(extra_public=True)
        with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_unmodeled_transfer_in_a_selection_rejected(self):
        occupied={p for site,_,relative,_ in motion.MODEL['fixups'] for p in range(site-int(relative),site+4)}
        occupied.update(p for site,_,_ in motion.MODEL['branches'] for p in range(site,site+6))
        at=next(at for _,a,b,_ in motion.SECTIONS for at in range(a,b-4) if not occupied.intersection(range(at,at+5)))
        for payload in (b'\xc3',b'\xe2\xfe',b'\xe8\x00\x00\x00\x00'):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(at,at+len(payload)),payload))
            with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_all_attribution_rows_and_placement_metadata_required(self):
        blob,model=fixture();rows=[]
        with patch.dict(motion.MODEL,model):
            for symbol,a,b,address in motion.SECTIONS:
                code,refs=motion.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                 sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(motion.verified_context_tables(blob,rows),())
            for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[dict(rows[0],bytes=100)]):
                with self.assertRaises(ValueError):motion.verified_context_tables(blob,bad)
            symbol,a,b,address=motion.SECTIONS[0]
            for addr,code in ((address+1,{}),(address,{0:1})):
                with self.assertRaises(ValueError):motion.bind_section(blob,symbol,addr,code)

    def test_fixup_boundary_split_and_call_overflow_rejected(self):
        blob,model=fixture();site,name,_,_=next(r for r in motion.MODEL['fixups'] if r[2])
        symbol,a,b,address=next(r for r in motion.SECTIONS if r[1]<=site<r[2])
        with patch.dict(motion.MODEL,model),patch.dict(motion.FUNCTIONS,{name:0xffffffff}),self.assertRaises(ValueError):motion.bind_section(blob,symbol,address,{})
        motion.verify_context.cache_clear()
        with patch.dict(motion.MODEL,model),patch.object(motion,'SECTIONS',((symbol,site+1,b,address+site+1-a),)),self.assertRaises(ValueError):
            motion.bind_section(blob,symbol,address+site+1-a,{})


    def test_reused_read_cannot_receive_private_jump_even_with_new_digest(self):
        source=next(r for r in motion.SECTIONS if r[0]=='player_horizontal_1fe_')
        # This excluded wrapper jump would introduce an ambiguous entry into
        # two placed copies of one private instruction.
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(0,5),b'\xe9'+pack('<i',source[1]-5)))
        with patch.dict(motion.MODEL,model),self.assertRaisesRegex(ValueError,'ambiguous source'):
            motion.verify_context(blob)

    def test_transfer_in_reused_source_is_rejected_before_branch_inventory(self):
        source=next(r for r in motion.SECTIONS if r[0]=='player_horizontal_1fe_')
        blob,model=fixture(mutate=lambda raw:raw.__setitem__(source[1],0xc3))
        with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)


    def test_anchor_cannot_overlap_either_copy_of_reused_read(self):
        blob,model=fixture()
        original_copy=next(r for r in motion.SECTIONS if r[0]=='player_horizontal_1fe_')
        anchors=dict(motion.MODEL['continuations'])
        anchors[next(iter(anchors))]=original_copy[3]
        with patch.dict(motion.MODEL,dict(model,continuations=anchors)),self.assertRaisesRegex(ValueError,'retained continuation ownership'):
            motion.verify_context(blob)

    def test_mouse_input_alias_cannot_expand_other_motion_ownership(self):
        blob,model=fixture(fields)
        variants=[dict(owner_boundaries=model['owner_boundaries']+[0x2b800]),
                  dict(continuations={'0':0x2b843}),
                  dict(branches=[[38,0,0x2b843]])]
        for change in variants:
            fields.verify_context.cache_clear()
            with patch.dict(fields.MODEL,dict(model,**change)),self.assertRaises(ValueError):
                fields.verify_context(blob)
        for sections in (fields.SECTIONS+(('extra',5,9,0x2b830),),
                         tuple((n,a,b,at+1) if n==fields.MOUSE_ALIAS[0] else (n,a,b,at) for n,a,b,at in fields.SECTIONS)):
            fields.verify_context.cache_clear()
            with patch.dict(fields.MODEL,model),patch.object(fields,'SECTIONS',sections),self.assertRaises(ValueError):
                fields.verify_context(blob)

    def test_rehashed_full_frame_input_read_is_literal(self):
        for at in range(4):
            blob,model=fixture(fields,mutate=lambda raw:raw.__setitem__(at,0x90))
            fields.verify_context.cache_clear()
            with patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)

    def test_unrelocated_private_call_or_indirect_jump_cannot_enter_input_alias(self):
        for opcode in (b'\xe8'+pack('<i',-0x2b),b'\xff\xe0'):
            blob,model=fixture(fields,mutate=lambda raw:raw.__setitem__(slice(0x26,0x26+len(opcode)),opcode))
            fields.verify_context.cache_clear()
            with patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)

    def test_frame_read_cannot_gain_a_third_declared_copy(self):
        blob,model=fixture(fields)
        extra=('third_frame_read',0,4,0x2b683)
        pairs=fields.MODEL['source_reuse']+[[fields.INPUT_WITNESS[0],extra[0]],[fields.MOUSE_ALIAS[0],extra[0]]]
        with patch.dict(fields.MODEL,dict(model,source_reuse=pairs)),patch.object(fields,'SECTIONS',fields.SECTIONS+(extra,)),self.assertRaises(ValueError):
            fields.verify_context(blob)
