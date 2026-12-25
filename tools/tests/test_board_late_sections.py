"""Guard late-motion multi-public context, branch anchors and callback classes."""
from hashlib import sha256
from struct import pack,unpack
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from test_match_objects import record
from test_guarded_switch_sections import fixture as object_fixture
from test_board_pulse_setup import fixture as field_fixture
import bind_board_late_sections as motion
import bind_board_late_fields as fields


def fixture(**kwargs):
    inventory=motion.MODEL['fixups']
    cfg=SimpleNamespace(GROUP_SIZE=motion.SIZE,EXTERNALS=motion.MODEL['externals'],
        PUBLIC=motion.PUBLICS[0],PREFIX=0,FIXUPS=[
            [1,site,4,9,relative,[1,2],[2,motion.MODEL['externals'].index(name)],0,name,addend]
            for site,name,relative,addend in inventory])
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        occupied={p for site,_,relative,_ in inventory for p in range(site-int(relative),site+4)}
        for at in range(len(raw)):
            if at not in occupied:raw[at]=0x90
        for source,target,_ in motion.MODEL['branches']:
            delta=target-source-2
            if -128<=delta<=127:raw[source:source+2]=bytes((0xeb,delta&255))
            else:raw[source:source+5]=b'\xe9'+pack('<i',target-source-5)
        for end in [r[1] for r in motion.MODEL['publics'][1:]]+[len(raw)]:raw[end-1]=0xc3
        if mutate:mutate(raw)
    blob,digest=object_fixture(cfg,mutate=fill,**kwargs)
    for _,start,name in motion.MODEL['publics'][1:]:
        public=name.encode()
        blob+=record(0x91,b'\x00\x01'+bytes((len(public),))+public+start.to_bytes(4,'little')+b'\x00')
    return blob,dict(sha256=digest,owner_boundaries=list(range(*motion.OWNER_BOUNDS))+[motion.OWNER_BOUNDS[1]])


class LateMotionSections(unittest.TestCase):
    def setUp(self):
        motion.verify_context.cache_clear();fields.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_complete_two_public_context_and_separate_callback_fixups(self):
        blob,model=fixture();total=data=calls=0
        with patch.dict(motion.MODEL,model):
            for symbol,a,b,address in motion.SECTIONS:
                code,refs=motion.bind_section(blob,symbol,address,{})
                total+=len(code);data+=len(refs)
                for site,name,relative,_ in motion.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a
                        self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',code[at:at+4])[0],motion.FUNCTIONS[name])
                        calls+=1
        self.assertEqual((total,data,calls),(870,79,4))

    def test_private_wrappers_and_both_returns_are_frozen(self):
        _,model=fixture()
        for at in (0,3,243,244,motion.SIZE-5,motion.SIZE-1):
            blob,_=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with self.subTest(at=at),patch.dict(motion.MODEL,model),self.assertRaises(ValueError):
                motion.verify_context(blob)

    def test_unselected_data_and_selected_call_forms_are_guarded(self):
        sites=[next(site for site,_,relative,_ in motion.MODEL['fixups'] if relative),
               next(site for site,_,_,_ in motion.MODEL['fixups'] if not any(a<=site<b for _,a,b,_ in motion.SECTIONS))]
        for site in sites:
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                blob,model=fixture(**kwargs)
                with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_rehashed_nonzero_call_addend_and_jump_opcode_rejected(self):
        site=next(site for site,_,relative,_ in motion.MODEL['fixups'] if relative)
        for at,value in ((site,1),(site-1,0xe9)):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,value))
            with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_all_five_retained_continuations_have_exact_unique_ownership(self):
        blob,model=fixture();anchors=motion.MODEL['continuations']
        for bad in ({},dict(anchors,**{next(iter(anchors)):next(iter(anchors.values()))+1}),
                    dict(anchors,**{'0':motion.OWNER_BOUNDS[0]})):
            with patch.dict(motion.MODEL,dict(model,continuations=bad)),self.assertRaises(ValueError):
                motion.verify_context(blob)

    def test_source_destination_overlap_and_unknown_public_rejected(self):
        blob,model=fixture();one,two=motion.SECTIONS[:2]
        for sections in (motion.SECTIONS+(('duplicate',*one[1:]),),
                (one,(two[0],two[1],two[2],one[3]))+motion.SECTIONS[2:]):
            with patch.dict(motion.MODEL,model),patch.object(motion,'SECTIONS',sections),self.assertRaises(ValueError):
                motion.verify_context(blob)
        blob,model=fixture(extra_public=True)
        with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_selected_return_loop_or_unrelocated_call_rejected(self):
        occupied={p for site,_,relative,_ in motion.MODEL['fixups'] for p in range(site-int(relative),site+4)}
        occupied.update(p for site,_,_ in motion.MODEL['branches'] for p in range(site,site+6))
        a=next(at for _,begin,end,_ in motion.SECTIONS for at in range(begin,end-4) if not occupied.intersection(range(at,at+5)))
        for payload in (b'\xc3',b'\xe2\xfe',b'\xe8\x00\x00\x00\x00'):
            blob,model=fixture(mutate=lambda raw:raw.__setitem__(slice(a,a+len(payload)),payload))
            with patch.dict(motion.MODEL,model),self.assertRaises(ValueError):motion.verify_context(blob)

    def test_attribution_requires_all_rows_hashes_and_le_counts(self):
        blob,model=fixture();rows=[]
        with patch.dict(motion.MODEL,model):
            for symbol,a,b,address in motion.SECTIONS:
                code,refs=motion.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                 sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            selected, = (row for row in rows if row['symbol'] == 'board_late_d18_')
            self.assertEqual(motion.verified_context_tables(blob, [selected]), ())
            for bad in ([], rows, [rows[0]], [selected, selected],
                        [dict(selected, le_pointers=100)], [dict(selected, bytes=3)],
                        [dict(selected, raw_offset='0x0')], [dict(selected, sha256='0'*64)]):
                with self.assertRaises(ValueError):motion.verified_context_tables(blob,bad)

    def test_wrong_placement_code_metadata_and_split_call_rejected(self):
        blob,model=fixture();symbol,a,b,address=motion.SECTIONS[0]
        with patch.dict(motion.MODEL,model):
            for addr,code in ((address+1,{}),(address,{0:1})):
                with self.assertRaises(ValueError):motion.bind_section(blob,symbol,addr,code)
        site,name,_,_=next(r for r in motion.MODEL['fixups'] if r[2])
        symbol,a,b,address=next(r for r in motion.SECTIONS if r[1]<=site<r[2])
        with patch.dict(motion.MODEL,model),patch.dict(motion.FUNCTIONS,{name:0xffffffff}),self.assertRaises(ValueError):
            motion.bind_section(blob,symbol,address,{})
        with patch.dict(motion.MODEL,model),patch.object(motion,'SECTIONS',((symbol,site+1,b,address+site+1-a),)),self.assertRaises(ValueError):
            motion.bind_section(blob,symbol,address+site+1-a,{})

    def test_helper_fixup_return_and_named_source_reuse(self):
        blob,model=field_fixture(fields);total=data=0
        with patch.dict(fields.MODEL,model):
            for symbol,a,b,address in fields.SECTIONS:
                body,refs=fields.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
        self.assertEqual((total,data),(48,1))
        blob,model=field_fixture(fields,mutate=lambda raw:raw.__setitem__(fields.SIZE-1,0x90))
        with patch.dict(fields.MODEL,model),self.assertRaises(ValueError):fields.verify_context(blob)
        blob,model=field_fixture(fields)
        fields.verify_context.cache_clear()
        with patch.dict(fields.MODEL,dict(model,source_reuse=[])),self.assertRaises(ValueError):fields.verify_context(blob)
