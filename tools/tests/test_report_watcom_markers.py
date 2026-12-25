import unittest
from unittest.mock import patch
from report_watcom_markers import placed_measurement
from verify_c_leaf import LEAF_CODE_SLICES


class PlacedMarkerMeasurements(unittest.TestCase):
    def test_shared_context_keeps_independent_bytes_addresses_and_relocations(self):
        import map_view_layout as layout
        import report_watcom_markers as markers
        import verify_c_leaf as leaf
        raw = layout.ENTRY + 0x25600
        code = b'\x90\x40\x48\xc3'
        image = bytes(raw) + code
        calls, contexts = [], {}

        def bind(blob, symbol, values, *, address, functions, code_bindings):
            calls.append((blob, symbol, address))
            if symbol == 'map_view_':
                return code, {}
            return code[address - layout.ENTRY:address - layout.ENTRY + 2], {}

        def check(symbol, start, data=image, pointers=None, blob=b'unit'):
            return markers.checked_slice_boundaries(blob, symbol, data, raw + start, pointers or {},
                                                     public_contexts=contexts)

        with patch.dict(LEAF_CODE_SLICES, {'left': ('map_view_', 0, 2, 4), 'right': ('map_view_', 2, 4, 4)}), \
             patch.object(layout, 'placements', return_value=[('left', layout.OWNER, 0, 0, 2),
                                                              ('right', layout.OWNER, 2, 2, 2)]), \
             patch.object(leaf, 'bind_leaf_details', side_effect=bind):
            self.assertEqual(check('left', 0), check('right', 2))
            self.assertEqual([name for _, name, _ in calls], ['map_view_', 'left', 'right'])
            with self.assertRaisesRegex(ValueError, 'placement'):
                check('right', 1)
            with self.assertRaisesRegex(ValueError, 'differs'):
                check('right', 2, image[:-1] + b'X')
            with self.assertRaisesRegex(ValueError, 'relocation'):
                check('right', 2, pointers={layout.ENTRY + 2: 0x80000})
            check('left', 0, blob=b'other')
            self.assertEqual(calls[-2], (b'other', 'map_view_', layout.ENTRY))

    def test_whole_public_requires_layout_and_rebinding(self):
        from hashlib import sha256
        from compare_watcom_markers import compare, decode
        from test_watcom_marker_retry import object_with_code
        from verify_c_leaf import LEAF_CONTEXT_LITERALS, LEAF_CONTEXT_SHA256, LEAVES

        raw = bytes.fromhex('904048c3')
        blob = object_with_code(raw)
        self.addCleanup(decode.cache_clear)
        with patch.dict(LEAF_CONTEXT_LITERALS, {'test': (0, sha256(b'').hexdigest(), {})}), \
             patch.dict(LEAF_CONTEXT_SHA256, {'test': sha256(raw).hexdigest()}), \
             patch.dict(LEAVES, {'test': (0x35600, 4)}):
            decode.cache_clear()
            self.assertEqual(compare(blob, blob, 'test'), (4, 0, [], [], 0))
            with self.assertRaisesRegex(ValueError, 'context digest'):
                compare(blob, object_with_code(bytes.fromhex('904148c3')), 'test')
            decode.cache_clear()
            LEAVES['test'] = (0x35600, 3)
            with self.assertRaisesRegex(ValueError, 'lacks verified linked slices'):
                compare(blob, blob, 'test')

    def test_literal_context_has_independent_marker_guards(self):
        from hashlib import sha256
        from compare_watcom_markers import MARKED_LITERAL_CONTEXTS, compare, decode
        from test_watcom_marker_retry import object_with_code
        import verify_c_leaf as leaf

        raw = bytes.fromhex('4048c3')
        probe = bytes.fromhex('f140f448c3')
        ordinary, marked = map(object_with_code, (raw, probe))
        records = leaf.context_record_digest(leaf.context_records(*leaf.parsed_leaf_object(marked)[2:]))
        pins = sha256(probe).hexdigest(), records
        self.addCleanup(decode.cache_clear)
        with patch.dict(leaf.LEAF_CONTEXT_LITERALS, {'test': (0, sha256(b'').hexdigest(), {})}), \
             patch.dict(leaf.LEAF_CONTEXT_SHA256, {'test': sha256(raw).hexdigest()}), \
             patch.dict(leaf.LEAVES, {'test': (0x35600, len(raw))}), \
             patch.dict(MARKED_LITERAL_CONTEXTS, {'test': pins}):
            decode.cache_clear()
            self.assertEqual(compare(ordinary, marked, 'test'), (3, 1, [(0, 1)], [], 1))
            with self.assertRaisesRegex(ValueError, 'context digest'):
                compare(object_with_code(b'\x41' + raw[1:]), marked, 'test')
            with self.assertRaisesRegex(ValueError, 'Marked literal code'):
                compare(ordinary, object_with_code(probe.replace(b'\x40', b'\x41')), 'test')
            MARKED_LITERAL_CONTEXTS['test'] = pins[0], '0' * 64
            decode.cache_clear()
            with self.assertRaisesRegex(ValueError, 'fixup records'):
                compare(ordinary, marked, 'test')
            MARKED_LITERAL_CONTEXTS['test'] = pins
            for wrong, reason in (((1, '', {}), 'layout'), ((0, '', {}), 'prefix'),
                                  ((0, sha256(b'').hexdigest(), {1: 0}), 'sites')):
                leaf.LEAF_CONTEXT_LITERALS['test'] = wrong
                decode.cache_clear()
                with self.assertRaisesRegex(ValueError, reason):
                    decode(marked, 'test', True)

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

    def test_whole_public_keeps_entry_markers_at_their_real_offsets(self):
        full = (8, 1, [(0, 1)], [(5, 2, 6)], 1)
        self.assertEqual(placed_measurement('whole', 8, full), full)
        with self.assertRaisesRegex(ValueError, 'Inventory extent'):
            placed_measurement('whole', 6, full)

    def test_whole_public_rejects_markers_outside_the_object(self):
        for ranges, widths in (([(-1, 1)], []), ([(7, 9)], []), ([(4, 4)], []),
                               ([], [(-1, 2, 6)]), ([], [(8, 2, 6)])):
            with self.subTest(ranges=ranges, widths=widths), self.assertRaisesRegex(ValueError, 'outside'):
                placed_measurement('whole', 8, (8, 1, ranges, widths, 1))


class GuardedPartialInline(unittest.TestCase):
    public = "partial_test_"
    binding = public

    def setUp(self):
        import report_watcom_markers as markers
        self.enterContext(patch.object(markers, 'PARTIAL_INLINE_CONTEXTS', frozenset({self.public})))
        from verify_c_leaf import FUNCTION_ADDRESSES
        self.enterContext(patch.dict(FUNCTION_ADDRESSES, {self.public: 0x53edd}))

    def context(self):
        from test_match_objects import record
        code=bytes.fromhex('b80100000040c3')
        name=self.public.encode('ascii')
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
            stack.enter_context(patch.dict(mapping,{self.public:value}))
        binding=self.binding
        slices={self.public:(self.public,0,6,len(code)),
                'view':(self.public,5,6,len(code))}
        slices[binding]=(self.public,0,len(code),len(code))
        stack.enter_context(patch.dict(LEAF_CODE_SLICES,slices))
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
        with self.guards(code),patch.dict(LEAF_CODE_SLICES,{'view':(self.public,1,5,len(code))}):
            with self.assertRaisesRegex(ValueError,'instruction boundaries'):
                placed_measurement('view',4,(7,6,[(0,6)],[],1),[(0,6)],instruction_boundaries={0,5,6,7})

    def test_equal_counts_cannot_mask_different_or_overlapping_owners(self):
        code,_=self.context()
        with self.guards(code),patch.dict(LEAF_CODE_SLICES,{'view':(self.public,0,5,len(code))}):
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


class WholeEditorAttribution(unittest.TestCase):
    def test_editor_has_one_full_public(self):
        from report_watcom_markers import PARTIAL_INLINE_CONTEXTS
        from restoration_registry import switch_groups

        name = 'edit_save_slot_name_'
        _, base, _, parts, _ = switch_groups()['menuunit.obj']
        row, = (row for row in parts if row[2] == name)
        self.assertEqual((base + 0x25600 + row[0], row[1] - row[0]), (0x5ee90, 370))
        self.assertNotIn(name, PARTIAL_INLINE_CONTEXTS)
        self.assertNotIn(name, LEAF_CODE_SLICES)
        whole = (370, 0, [], [], 0)
        self.assertEqual(placed_measurement(name, 370, whole), whole)

    def test_editor_rejects_stale_partial_inventory(self):
        for size in (326, 30, 14):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, 'Inventory extent'):
                placed_measurement('edit_save_slot_name_', size, (370, 0, [], [], 0))


class UnlinkedTableContext(unittest.TestCase):
    def test_banked_graphics_checks_all_placements_without_requiring_alias_publics(self):
        from hashlib import sha256
        import bind_banked_graphics as banked
        from report_watcom_markers import verified_switch_tables

        code = bytes(518)
        pointers = dict.fromkeys(range(0, 24, 4), 0)
        table = dict(object='stdrows.obj', kind='compiler-generated jump table',
                     raw_offset=hex(banked.BASE + 0x25600), bytes=24, le_pointers=6,
                     sha256=sha256(code[:24]).hexdigest())
        rows = [dict(symbol=name, object='stdrows.obj', raw_offset=hex(address + 0x25600),
                     bytes=stop - start, le_pointers=0, sha256=sha256(code[start:stop]).hexdigest())
                for name, (start, stop, address) in banked.SECTIONS.items()]
        rows.append(dict(symbol='unrelated_alias_', object='stdrows.obj'))
        inventory = dict(spans=rows, non_routine_code_spans=[table])
        with patch.object(banked, 'bind_context', return_value=(code, {}, pointers, {})):
            self.assertEqual(verified_switch_tables(inventory, 'stdrows.obj', b''), ((1, 3007, 24),))
            for row, key, bad in ((table, 'le_pointers', 5), (rows[0], 'raw_offset', '0x1'),
                                  (rows[-2], 'sha256', '0' * 64)):
                with patch.dict(row, {key: bad}), self.assertRaisesRegex(ValueError, 'inventory'):
                    verified_switch_tables(inventory, 'stdrows.obj', b'')
            rows.pop(0)
            with self.assertRaisesRegex(ValueError, 'Incomplete'):
                verified_switch_tables(inventory, 'stdrows.obj', b'')

    def test_main_menu_table_and_whole_function_have_one_placement(self):
        from test_main_menu_sections import object_fixture
        from report_watcom_markers import verified_switch_tables
        routine = dict(symbol='dispatch_main_menu_', object='mainmenu.obj', raw_offset='0x5f748', bytes=509)
        table = dict(object='mainmenu.obj', raw_offset='0x5f728', kind='compiler-generated jump table', bytes=32)
        inventory = dict(spans=[routine], non_routine_code_spans=[table])
        self.assertEqual(verified_switch_tables(inventory, 'mainmenu.obj', object_fixture()), ((1, 0, 32),))
        self.assertEqual(routine['bytes'] + table['bytes'], 541)

    def test_main_menu_table_requires_a_matching_public(self):
        from test_main_menu_sections import object_fixture
        from report_watcom_markers import verified_switch_tables
        table = dict(object='mainmenu.obj', raw_offset='0x5f728', kind='compiler-generated jump table', bytes=32)
        with self.assertRaisesRegex(ValueError, 'single verified'):
            verified_switch_tables(dict(spans=[], non_routine_code_spans=[table]), 'mainmenu.obj', object_fixture())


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

class ReportContextCache(unittest.TestCase):
    def fixture(self,root,*,short_second=False,two_objects=False):
        import json
        from hashlib import sha256
        from pathlib import Path
        build=root/'build';primary=root/'primary';retry=root/'retry'
        for directory in (build,primary,retry):directory.mkdir()
        image=b'\x90\x40\x48\xc3';digest=sha256(image).hexdigest()
        (build/'FATE.EXE').write_bytes(image)
        objects=['unit.obj','second.obj'] if two_objects else ['unit.obj']
        for name in objects:
            (build/name).write_bytes(b'ordinary-'+name.encode())
            for directory in (primary,retry):
                (directory/name).write_bytes(directory.name.encode()+name.encode())
                (directory/(Path(name).stem+'.log')).write_text('compiled, 0 errors')
        for directory in (primary,retry):(directory/'done.txt').write_text('DONE')
        rows=[]
        for index,offset in enumerate((0,2)):
            length=1 if short_second and index else 2
            name=objects[index] if two_objects else objects[0]
            rows.append(dict(symbol='cache_view_'+str(index),raw_offset=hex(offset),bytes=length,
                             sha256=sha256(image[offset:offset+length]).hexdigest(),object=name,
                             object_sha256=sha256((build/name).read_bytes()).hexdigest()))
        inventory=dict(target_sha256=digest,unique_code_bytes=sum(r['bytes'] for r in rows),
                       routines=2,spans=rows,non_routine_code_spans=[])
        (build/'c.json').write_text(json.dumps(inventory))
        spans=[dict(raw_offset='0x3',bytes=1)] if short_second else []
        (build/'assembly.json').write_text(json.dumps(dict(target_sha256=digest,
            unique_code_bytes=int(short_second),spans=spans,non_routine_code_spans=[])))
        return build,primary,retry,digest

    def mocks(self,digest,compare=None):
        from contextlib import ExitStack
        import report_watcom_markers as audit
        stack=ExitStack()
        for key,value in (('TARGET_SHA256',digest),('CODE_RAW',0),('CODE_SIZE',4)):
            stack.enter_context(patch.object(audit,key,value))
        stack.enter_context(patch.dict(LEAF_CODE_SLICES,{
            'cache_view_0':('cache_public_',0,2,4),'cache_view_1':('cache_public_',2,4,4)}))
        tables=stack.enter_context(patch.object(audit,'verified_switch_tables',return_value=()))
        measured=stack.enter_context(patch.object(audit,'compare',side_effect=compare,
            return_value=(4,0,[],[],0)))
        return stack,tables,measured

    def test_same_public_caches_complete_checks_but_classifies_each_slice(self):
        import tempfile
        from pathlib import Path
        import report_watcom_markers as audit
        with tempfile.TemporaryDirectory() as temp:
            build,primary,retry,digest=self.fixture(Path(temp))
            stack,tables,compared=self.mocks(digest)
            with stack:result=audit.report(build,primary)
            self.assertEqual((tables.call_count,compared.call_count),(1,1))
            self.assertEqual(result['totals']['measured_routines'],2)
            self.assertEqual(result['code_segment']['compiler_generated']['bytes'],4)

    def test_cached_public_does_not_hide_bad_placement_extent(self):
        import tempfile
        from pathlib import Path
        import report_watcom_markers as audit
        with tempfile.TemporaryDirectory() as temp:
            build,primary,retry,digest=self.fixture(Path(temp),short_second=True)
            stack,tables,compared=self.mocks(digest)
            with stack:result=audit.report(build,primary)
            self.assertEqual(compared.call_count,1)
            self.assertEqual([r['status'] for r in result['routines']],['measured','unknown'])
            self.assertIn('Inventory extent',result['routines'][1]['detail'])

    def test_retry_marker_public_has_its_own_cached_result(self):
        import tempfile
        from pathlib import Path
        import report_watcom_markers as audit
        def compare(ordinary,marked,*args,**kwargs):
            if marked.startswith(b'primary'):raise ValueError('primary instructions differ')
            return (4,0,[],[],0)
        with tempfile.TemporaryDirectory() as temp:
            build,primary,retry,digest=self.fixture(Path(temp))
            stack,tables,compared=self.mocks(digest,compare)
            with stack:result=audit.report(build,primary,retry)
            self.assertEqual((tables.call_count,compared.call_count),(1,3))
            self.assertEqual(result['totals']['unknown_routines'],0)

    def test_same_public_in_distinct_objects_is_not_shared(self):
        import tempfile
        from pathlib import Path
        import report_watcom_markers as audit
        with tempfile.TemporaryDirectory() as temp:
            build,primary,retry,digest=self.fixture(Path(temp),two_objects=True)
            stack,tables,compared=self.mocks(digest)
            with stack:result=audit.report(build,primary)
            self.assertEqual((tables.call_count,compared.call_count),(2,2))
            self.assertEqual([[r['object'] for r in args[0]['spans']]
                              for args, _ in tables.call_args_list], [['unit.obj'], ['second.obj']])
            self.assertEqual(result['totals']['unknown_routines'],0)

    def test_new_report_rechecks_changed_context_instead_of_reusing_success(self):
        import tempfile
        from pathlib import Path
        import report_watcom_markers as audit
        with tempfile.TemporaryDirectory() as temp:
            build,primary,retry,digest=self.fixture(Path(temp))
            stack,tables,compared=self.mocks(digest)
            with stack:
                first=audit.report(build,primary)
                tables.side_effect=ValueError('context ownership changed')
                second=audit.report(build,primary)
            self.assertEqual(first['totals']['unknown_routines'],0)
            self.assertEqual(second['totals']['unknown_routines'],2)
            self.assertEqual((tables.call_count,compared.call_count),(3,1))

    def test_diagnostic_log_is_rechecked_even_after_public_cache_hit(self):
        import tempfile
        from pathlib import Path
        import report_watcom_markers as audit
        with tempfile.TemporaryDirectory() as temp:
            build,primary,retry,digest=self.fixture(Path(temp))
            def compare(*args,**kwargs):
                (primary/'unit.log').write_text('Error! diagnostic failure')
                return (4,0,[],[],0)
            stack,tables,compared=self.mocks(digest,compare)
            with stack:result=audit.report(build,primary)
            self.assertEqual(compared.call_count,1)
            self.assertEqual(result['totals']['unknown_routines'],1)
            self.assertIn('Diagnostic compile failed',result['routines'][1]['detail'])

    def test_filename_aliases_with_different_table_contexts_are_not_shared(self):
        import json,tempfile
        from pathlib import Path
        import report_watcom_markers as audit
        def compare(ordinary,marked,public,tables,**kwargs):
            if tables:raise ValueError('invalid jump-table extent')
            return (4,0,[],[],0)
        with tempfile.TemporaryDirectory() as temp:
            build,primary,retry,digest=self.fixture(Path(temp))
            inventory=json.loads((build/'c.json').read_text())
            inventory['spans'][1]['object']='./unit.obj'
            (build/'c.json').write_text(json.dumps(inventory))
            stack,tables,compared=self.mocks(digest,compare)
            tables.side_effect=lambda inventory,name,obj: ('invalid',) if name.startswith('./') else ()
            with stack:result=audit.report(build,primary)
            self.assertEqual((tables.call_count,compared.call_count),(2,2))
            self.assertEqual([r['status'] for r in result['routines']],['measured','unknown'])
            self.assertIn('invalid jump-table extent',result['routines'][1]['detail'])
