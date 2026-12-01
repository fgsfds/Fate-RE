import unittest
from unittest.mock import patch
from report_watcom_markers import placed_measurement
from verify_c_leaf import LEAF_CODE_SLICES, LEAF_ENTRY_PREFIXES


class PlacedMarkerMeasurements(unittest.TestCase):
    def test_native_slice_selects_and_rebases_only_its_branch_changes(self):
        with patch.dict(LEAF_CODE_SLICES, {'view': ('public', 2, 6, 8)}):
            result = placed_measurement('view', 4, (8, 0, [], [(1, 2, 6), (4, 2, 6)], 0))
            self.assertEqual(result, (4, 0, [], [(2, 2, 6)], 0))

    def test_slice_rejects_inline_ownership_instead_of_inventing_counts(self):
        with patch.dict(LEAF_CODE_SLICES, {'view': ('public', 2, 6, 8)}):
            for measurement in ((8, 1, [(2, 3)], [], 1), (8, 0, [], [], 1)):
                with self.subTest(measurement=measurement), self.assertRaisesRegex(
                        ValueError, 'Cannot attribute inline invocations'):
                    placed_measurement('view', 4, measurement)

    def test_slice_counts_adjacent_invocations_separately_and_rejects_a_split(self):
        from compare_watcom_markers import compare
        from test_watcom_marker_retry import object_with_code

        ordinary = object_with_code(bytes.fromhex('904048c3'))
        marked = object_with_code(bytes.fromhex('90f140cd81f148cd82c3'))
        invocations = []
        measurement = compare(ordinary, marked, 'test', invocation_ranges=invocations)
        with patch.dict(LEAF_CODE_SLICES, {'view': ('test', 2, 4, 4)}):
            self.assertEqual(placed_measurement('view', 2, measurement, invocations),
                             (2, 1, [(0, 1)], [], 1))

        ordinary = object_with_code(bytes.fromhex('904048c3'))
        marked = object_with_code(bytes.fromhex('90f14048f4c3'))
        invocations = []
        measurement = compare(ordinary, marked, 'test', invocation_ranges=invocations)
        with patch.dict(LEAF_CODE_SLICES, {'view': ('test', 2, 4, 4)}):
            with self.assertRaisesRegex(ValueError, 'crosses a selected slice boundary'):
                placed_measurement('view', 2, measurement, invocations)

    def test_slice_checks_full_public_and_inventory_extents(self):
        with patch.dict(LEAF_CODE_SLICES, {'view': ('public', 2, 6, 8)}):
            with self.assertRaisesRegex(ValueError, 'Compiler public extent'):
                placed_measurement('view', 4, (9, 0, [], [], 0))
            with self.assertRaisesRegex(ValueError, 'Inventory extent'):
                placed_measurement('view', 3, (8, 0, [], [], 0))

    def test_retained_prefix_still_rebases_and_rejects_hidden_markers(self):
        with patch.dict(LEAF_ENTRY_PREFIXES, {'view': 2}):
            self.assertEqual(placed_measurement('view', 6, (8, 1, [(3, 4)], [(5, 2, 6)], 1)),
                             (6, 1, [(1, 2)], [(3, 2, 6)], 1))
            with self.assertRaisesRegex(ValueError, 'retained prefix'):
                placed_measurement('view', 6, (8, 1, [(1, 2)], [], 1))


class GuardedPartialInline(unittest.TestCase):
    def context(self):
        from test_match_objects import record
        code=bytes.fromhex('b80100000040c3')
        name=b'pushmove_'
        blob=record(0x96,b'\x05_TEXT\x04CODE')
        blob+=record(0x99,b'\x69'+len(code).to_bytes(4,'little')+b'\x01\x02\x00')
        blob+=record(0x91,b'\x00\x01'+bytes((len(name),))+name+b'\x00'*5)
        blob+=record(0xa1,b'\x01'+b'\x00'*4+code)
        return code,blob

    def guards(self,code):
        from contextlib import ExitStack
        from hashlib import sha256
        import verify_c_leaf as leaf
        stack=ExitStack()
        for mapping,value in ((leaf.LEAF_CONTEXT_SHA256,sha256(code).hexdigest()),
                              (leaf.LEAF_CONTEXT_FIXUPS,{}),
                              (leaf.LEAF_CONTEXT_RECORDS,{'flat_groups':[],'fixups':[]})):
            stack.enter_context(patch.dict(mapping,{'pushmove_':value}))
        stack.enter_context(patch.dict(LEAF_CODE_SLICES,{'view':('pushmove_',5,6,len(code))}))
        return stack

    def test_clips_only_after_full_context_and_image_checks(self):
        from report_watcom_markers import checked_slice_boundaries
        code,blob=self.context();image=b'\x00'*100+code
        with self.guards(code):
            boundaries=checked_slice_boundaries(blob,'view',image,105,{})
            self.assertEqual(boundaries,{0,5,6,7})
            result=placed_measurement('view',1,(7,6,[(0,6)],[],1),[(0,6)],instruction_boundaries=boundaries)
            self.assertEqual(result,(1,1,[(0,1)],[],1))

    def test_rejects_a_cut_inside_an_instruction(self):
        code,_=self.context()
        with self.guards(code),patch.dict(LEAF_CODE_SLICES,{'view':('pushmove_',1,5,len(code))}):
            with self.assertRaisesRegex(ValueError,'instruction boundaries'):
                placed_measurement('view',4,(7,6,[(0,6)],[],1),[(0,6)],instruction_boundaries={0,5,6,7})

    def test_equal_counts_cannot_mask_different_or_overlapping_owners(self):
        code,_=self.context()
        with self.guards(code),patch.dict(LEAF_CODE_SLICES,{'view':('pushmove_',0,5,len(code))}):
            for ranges,invocations,count in (([(0,5),(6,7)],[(0,6)],1),
                                             ([(0,6),(0,1)],[(0,6)],1),
                                             ([(0,6)],[(0,5),(4,5)],2)):
                with self.subTest(ranges=ranges,invocations=invocations),self.assertRaisesRegex(ValueError,'marker ownership'):
                    placed_measurement('view',5,(7,6,ranges,[],count),invocations,instruction_boundaries={0,5,6,7})

    def test_missing_guard_and_changed_image_cannot_enable_clipping(self):
        from report_watcom_markers import checked_slice_boundaries
        import verify_c_leaf as leaf
        code,blob=self.context();image=bytearray(b'\x00'*100+code)
        with self.guards(code):
            image[-1]^=1
            with self.assertRaisesRegex(ValueError,'context differs from image'):
                checked_slice_boundaries(blob,'view',image,105,{})
            with patch.dict(leaf.LEAF_CONTEXT_RECORDS,{},clear=True),self.assertRaisesRegex(ValueError,'Complete context guards'):
                checked_slice_boundaries(blob,'view',bytes(image),105,{})


class UnlinkedTableContext(unittest.TestCase):
    def inventory(self, obj):
        from hashlib import sha256
        from bind_main_menu_sections import SECTIONS, bind_section
        rows=[]
        for symbol,start,end,address in SECTIONS:
            code,refs=bind_section(obj,symbol,address=address,code_bindings={})
            rows.append(dict(symbol=symbol,object='mainmenu.obj',raw_offset=hex(address+0x25600),
                             bytes=end-start,sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
        return dict(spans=rows,non_routine_code_spans=[])

    def test_checks_private_table_without_adding_credited_table_bytes(self):
        from test_main_menu_sections import object_fixture
        from report_watcom_markers import verified_switch_tables
        obj=object_fixture(); inventory=self.inventory(obj)
        self.assertEqual(verified_switch_tables(inventory,'mainmenu.obj',obj),((1,0,32),))
        self.assertEqual(inventory['non_routine_code_spans'],[])
        self.assertEqual(sum(r['bytes'] for r in inventory['spans']),444)

    def test_rejects_incomplete_inventory_or_changed_linked_section(self):
        from test_main_menu_sections import object_fixture
        from report_watcom_markers import verified_switch_tables
        obj=object_fixture()
        inventory=self.inventory(obj);inventory['spans'].pop()
        with self.assertRaisesRegex(ValueError,'inventory differs'):
            verified_switch_tables(inventory,'mainmenu.obj',obj)
        inventory=self.inventory(obj);inventory['spans'][0]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'linked section differs'):
            verified_switch_tables(inventory,'mainmenu.obj',obj)


class SharedContextAttribution(unittest.TestCase):
    def test_multiple_publics_require_one_verifier_and_complete_context_set(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        from report_watcom_markers import verified_switch_tables
        rows=[dict(object='pcm.obj',symbol=name) for name in ('first','second')]
        inventory=dict(spans=rows,non_routine_code_spans=[])
        verify=Mock(return_value=())
        with patch('restoration_registry.section_binders',return_value={'first':'shared','second':'shared'}),patch('importlib.import_module',return_value=SimpleNamespace(verified_context_tables=verify)):
            self.assertEqual(verified_switch_tables(inventory,'pcm.obj',b'object'),())
            verify.assert_called_once_with(b'object',rows)
            verify.side_effect=ValueError('Incomplete ownership')
            with self.assertRaisesRegex(ValueError,'Incomplete ownership'):
                verified_switch_tables(inventory,'pcm.obj',b'object')
        for registered in ({'first':'one','second':'two'},{'first':'one'}):
            with patch('restoration_registry.section_binders',return_value=registered),self.assertRaisesRegex(ValueError,'Mixed selected'):
                verified_switch_tables(inventory,'pcm.obj',b'object')
