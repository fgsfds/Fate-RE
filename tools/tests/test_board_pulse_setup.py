"""Shared pulse guards reject hidden control flow and ambiguous multi-public spans."""
import copy
from hashlib import sha256
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from test_match_objects import record
from test_guarded_switch_sections import fixture as object_fixture
import board_pulse_context as guard
import bind_board_pulse_planes as planes
import bind_board_pulse_primitives as primitives


def fixture(module,**kwargs):
    m=module.MODEL;pubs=m['publics'];fields=[[site,name,0] for site,name,_ in m['fixups']]
    cfg=SimpleNamespace(GROUP_SIZE=m['size'],EXTERNALS=m['externals'],PUBLIC=pubs[0][2],PREFIX=0,
        FIXUPS=[[1,site,4,9,False,[1,2],[2,m['externals'].index(name)],0,name,0] for site,name,_ in fields])
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        occupied={p for site,_,_ in fields for p in range(site,site+4)}
        for off in range(len(raw)):
            if off not in occupied:raw[off]=0x90
        for end in [r[1] for r in pubs[1:]]+[len(raw)]:raw[end-1]=0xc3
        if mutate:mutate(raw)
    blob,digest=object_fixture(cfg,mutate=fill,**kwargs)
    for _,start,name in pubs[1:]:
        n=name.encode();blob+=record(0x91,b'\x00\x01'+bytes((len(n),))+n+start.to_bytes(4,'little')+b'\x00')
    return blob,dict(sha256=digest,fixups=fields)


class BoardPulseSetup(unittest.TestCase):
    def setUp(self):
        for m in (planes,primitives):m.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_both_contexts_bind_exact_selection_extents(self):
        total=fields=0
        for module in (planes,primitives):
            blob,model=fixture(module)
            with patch.dict(module.MODEL,model):
                for symbol,a,b,address in module.SECTIONS:
                    code,refs=module.bind_section(blob,symbol,address,{})
                    self.assertEqual(len(code),b-a);total+=len(code);fields+=len(refs)
        self.assertEqual((total,fields),(138,8))

    def test_private_returns_remain_frozen(self):
        _,model=fixture(primitives)
        for offset in [r[1]-1 for r in primitives.MODEL['publics'][1:]]+[primitives.SIZE-1]:
            blob,_=fixture(primitives,mutate=lambda raw:raw.__setitem__(offset,raw[offset]^1))
            with self.subTest(offset=offset),patch.dict(primitives.MODEL,model),self.assertRaises(ValueError):
                primitives.verify_context(blob)

    def test_unselected_data_fixup_forms_targets_and_addends(self):
        site=planes.MODEL['fixups'][-1][0]
        for kwargs in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=site),dict(mutate=lambda raw:raw.__setitem__(site,1))):
            blob,model=fixture(planes,**kwargs)
            with self.subTest(kwargs=kwargs),patch.dict(planes.MODEL,model),self.assertRaises(ValueError):planes.verify_context(blob)

    def test_public_layout_and_selected_code_metadata_rejected(self):
        blob,model=fixture(primitives,extra_public=True)
        with patch.dict(primitives.MODEL,model),self.assertRaises(ValueError):primitives.verify_context(blob)
        blob,model=fixture(planes);symbol,_,_,address=planes.SECTIONS[0]
        with patch.dict(planes.MODEL,model):
            for target,code in ((address+1,{}),(address,{0:1})):
                with self.assertRaises(ValueError):planes.bind_section(blob,symbol,target,code)

    def test_shared_route_rejects_data_as_code_and_target_changes(self):
        from verify_c_leaf import bind_leaf_details
        blob,model=fixture(planes);symbol,_,_,address=planes.SECTIONS[0];name,value=next(iter(planes.DATA.items()))
        with patch.dict(planes.MODEL,model):
            for values,extra in (({name:value+1},{}),({},dict(absolute_code={name:value}))):
                with self.assertRaises(ValueError):bind_leaf_details(blob,symbol,values,address=address,**extra)

    def test_reused_primitive_has_two_distinct_required_owner_rows(self):
        blob,model=fixture(primitives);rows=[]
        with patch.dict(primitives.MODEL,model):
            for symbol,a,b,address in primitives.SECTIONS:
                code,refs=primitives.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(primitives.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):primitives.verified_context_tables(blob,rows[:-1])
        self.assertLess(len({(a,b) for _,a,b,_ in primitives.SECTIONS}),len(primitives.SECTIONS))

    def verify_fake(self,raw,publics,sections):
        model=dict(publics=publics,size=len(raw),sha256=sha256(raw).hexdigest(),externals=[None],flat_groups=[2],data={},fixups=[],branches=[])
        parsed=([None,dict(cls='CODE',data=bytearray(raw))],tuple(tuple(r) for r in publics),(None,),frozenset({2}),[])
        with patch.object(guard,'parsed_leaf_object',return_value=parsed):return guard.verify_context(b'object',model,sections)

    def test_ret_immediate_and_mid_instruction_public_are_rejected(self):
        with self.assertRaises(ValueError):self.verify_fake(b'\xb8\x00\x00\x00\xc3\xc3',[(1,0,'a'),(1,5,'b')],())
        with self.assertRaises(ValueError):self.verify_fake(b'\xb8\x00\x00\x00\x00\xc3',[(1,0,'a'),(1,1,'b')],())

    def test_unrelocated_call_early_ret_and_unmodeled_loop_rejected(self):
        for raw in (b'\xe8\xfb\xff\xff\xff\x90\x90\xc3',b'\xc3\x90\x90\x90\x90\x90\x90\xc3',b'\xe2\x05\x90\x90\x90\x90\x90\xc3'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):self.verify_fake(raw,[(1,0,'a')],(('cut',0,5,0x2a671),))

    def test_all_board_c_ranges_partition_owner(self):
        from verify_c_leaf import LEAVES
        from verify_assembly_suite import ROUTINES
        base,end=0x2a56e,0x2a56e+3579
        spans=[(raw-0x25600,raw-0x25600+size) for raw,size in LEAVES.values() if base<=raw-0x25600<end]
        import board_update_layout as layout
        self.assertFalse(any(base < address+size and address < end for _,_,_,address,size,_ in ROUTINES))
        self.assertEqual(len(spans), 258+101)
        self.assertEqual(len(layout.placements()), 101)
        self.assertEqual(sum(n for _,_,_,_,n in layout.placements()), 660)
        # The earlier C negation still owns the tail of the inlined absolute value.
        self.assertEqual(LEAVES['board_late_d18_'], (base+0x25600+0xd18, 2))
        inline = {i for _,_,start,_,n in layout.placements() for i in range(start,start+n)}
        self.assertEqual(inline.intersection(range(0xd14,0xd1a)), set(range(0xd14,0xd18)))
        spans.sort();self.assertEqual(spans[0][0],base);self.assertEqual(spans[-1][1],end)
        self.assertTrue(all(a[1]==b[0] for a,b in zip(spans,spans[1:])))

    def test_partial_source_reuse_requires_exact_frozen_inventory(self):
        blob,model=fixture(planes)
        for reuse in ([],planes.MODEL['source_reuse']+[[12,34,39,47]]):
            with patch.dict(planes.MODEL,dict(model,source_reuse=reuse)),self.assertRaises(ValueError):
                planes.verify_context(blob)

    def test_expanded_placement_bounds_stay_inside_board_owner(self):
        blob,model=fixture(planes)
        with patch.dict(planes.MODEL,dict(model,placement_bounds=[0x2a66a,0x2b36a])),self.assertRaises(ValueError):
            planes.verify_context(blob)

    def test_third_identical_source_placement_requires_named_reuse(self):
        blob,model=fixture(planes)
        sections=planes.SECTIONS+(('board_planes_unlisted_',39,47,173674),)
        with patch.dict(planes.MODEL,model),patch.object(planes,'SECTIONS',sections),self.assertRaisesRegex(ValueError,'reuse'):
            planes.verify_context(blob)
