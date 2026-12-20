"""Prepare against frozen inputs for one synchronous batch and revalidate every fresh batch."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import bind_board_actor as actor
import bind_setgamemode_display as display
from check_board_actor_groups import DS, _actor_slice_binder
from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
import verify_c_leaf as leaf
from leaf_batch import production_binder


# actbytes.obj with its header and compiler comments stripped. The 21-byte
# public contains two absolute DATA fields and a private final RET.
OBJECT = bytes.fromhex("""
9622000004434f444504444154410342535304464c4154064447524f5550055f54455854
7599090029150000000702011696070005434f4e5354d7990900a900000000080301a996
080006434f4e535432a3990900a900000000090301a8960700055f44415441e5990900a9
000000000a0301a7960600045f42535319990900a9000000000b0401a59a0a0006ff02ff
03ff04ff054c9a0200055f8c1f000e5f6163746f725f656e61626c6564000c5f6163746f
725f626f61726400baa11b0001000000000fbfd0c68200000000050fbfd0c68200000000
06c3a99d0b00e405160201e40f160202499121000201186163746f725f3133315f737461
727475705f62797465735f0000000000cf8a02000074
""")
CONTEXT = actor.SCALAR_LAYOUT['context']
DATA = actor.SCALAR_LAYOUT['DATA']
PHASE, = actor.SCALAR_LAYOUT['phases']
PUBLIC, SYMBOL, ADDRESS, SIZE = CONTEXT['public'], PHASE['symbol'], PHASE['address'], CONTEXT['size']
TAIL = 'board_actor_batch_test_tail_'


class BoardActorBatch(unittest.TestCase):
    def test_marker_decode_validates_each_object_once_and_every_slice(self):
        from compare_watcom_markers import compare, decode

        decode.cache_clear()
        self.addCleanup(decode.cache_clear)
        with patch.dict(leaf.LEAF_CODE_SLICES, {TAIL: (PUBLIC, 10, 20, SIZE)}), \
             patch.dict(leaf.LEAVES, {SYMBOL: (ADDRESS + 0x25600, PHASE['end'] - PHASE['begin']),
                                      TAIL: (ADDRESS + 0x25600 + 10, 10)}), \
             patch.object(actor, 'verify_context', wraps=actor.verify_context) as guard:
            self.assertEqual(compare(OBJECT, OBJECT, PUBLIC), (SIZE, 0, [], [], 0))
            self.assertEqual(guard.call_count, 2)  # ordinary and instrumented
            with self.assertRaisesRegex(ValueError, 'complete context digest'):
                compare(OBJECT, mutate_public_byte(OBJECT, PUBLIC, SIZE - 1), PUBLIC)
            decode.cache_clear()
            leaf.LEAF_CODE_SLICES[TAIL] = (PUBLIC, 16, 20, SIZE)
            with self.assertRaisesRegex(ValueError, 'crosses selected leaf boundary'):
                compare(OBJECT, OBJECT, PUBLIC)

    def test_production_reuse_is_local_to_a_single_pass_and_object(self):
        values = dict(DATA)
        expected = leaf.bind_leaf_details(OBJECT, SYMBOL, values, address=ADDRESS, code_bindings={})
        altered = mutate_public_byte(OBJECT, PUBLIC, SIZE - 1)
        with patch.object(actor, 'verify_context', wraps=actor.verify_context) as guard:
            bind = production_binder(values, {}, {})
            output = bind(OBJECT, SYMBOL, ADDRESS, {})
            self.assertEqual(output, expected)
            output[1].clear()
            values['_actor_board'] += 1
            self.assertEqual(bind(OBJECT, SYMBOL, ADDRESS + 4096, {}), expected)
            guard.assert_called_once_with(OBJECT, PUBLIC)
            with self.assertRaisesRegex(ValueError, 'complete context digest'):
                bind(altered, SYMBOL, ADDRESS, {})
            later = production_binder(values, {}, {})
            self.assertNotEqual(later(OBJECT, SYMBOL, ADDRESS, {}), expected)
            self.assertEqual(guard.call_count, 3)
            with patch.dict(CONTEXT['addends'], {'5': 1}), self.assertRaisesRegex(ValueError, 'addends'):
                production_binder(DATA, {}, {})(OBJECT, SYMBOL, ADDRESS, {})

    def test_production_rejects_stale_fields_and_conflicting_classes(self):
        bind = production_binder(DATA, {}, {})
        bind(OBJECT, SYMBOL, ADDRESS, {})
        with self.assertRaisesRegex(ValueError, 'stale metadata'):
            bind(OBJECT, SYMBOL, ADDRESS, {5: 1})
        with self.assertRaisesRegex(ValueError, 'Ambiguous absolute DATA/CODE'):
            production_binder(DATA, {}, {'_actor_enabled': 1})(OBJECT, SYMBOL, ADDRESS, {})

    def test_production_fallback_preserves_address_and_symbol_tables(self):
        functions = {'callee_': 0x12345}
        code = {'table_': 0x2000}
        fields = {}
        bind = production_binder(DATA, functions, code)
        with patch.object(leaf, 'bind_leaf_details', return_value=(b'ordinary', {})) as full:
            self.assertEqual(bind(OBJECT, 'other_', ADDRESS, fields), full.return_value)
            full.assert_called_once_with(OBJECT, 'other_', DATA, address=ADDRESS,
                                         functions=functions, absolute_code=code, code_bindings=fields)

    def test_raw_and_loaded_slices_use_one_full_validation_each(self):
        slices = ((SYMBOL, ADDRESS), (TAIL, ADDRESS + 10))
        with patch.dict(leaf.LEAF_CODE_SLICES, {TAIL: (PUBLIC, 10, 20, SIZE)}):
            for base in (0, DS):
                with self.subTest(base=base):
                    values = {name: base + offset for name, offset in DATA.items()}
                    expected = [leaf.bind_leaf_details(OBJECT, symbol, values, address=address, code_bindings={})
                                for symbol, address in slices]
                    with (patch.object(actor, 'verify_context', wraps=actor.verify_context) as guard,
                          patch.object(leaf, 'bind_leaf_details', wraps=leaf.bind_leaf_details) as full_bind):
                        extract = _actor_slice_binder(OBJECT, PUBLIC, values)
                        for (symbol, address), result in zip(slices, expected):
                            fields = {}
                            actual = extract(symbol, address, fields)
                            self.assertEqual(actual, result)
                            self.assertEqual(fields, {})
                            actual[1].clear()
                            self.assertEqual(extract(symbol, address, {}), result)
                        guard.assert_called_once_with(OBJECT, PUBLIC)
                        full_bind.assert_called_once_with(OBJECT, PUBLIC, values, code_bindings={})

    def test_fixup_cannot_straddle_either_slice_edge(self):
        # The first four-byte operand begins at offset five.
        for start, end in ((6, 20), (0, 6)):
            with (self.subTest(start=start, end=end),
                  patch.dict(leaf.LEAF_CODE_SLICES, {SYMBOL: (PUBLIC, start, end, SIZE)})):
                extract = _actor_slice_binder(OBJECT, PUBLIC, DATA)
                with self.assertRaisesRegex(ValueError, 'Relocation crosses selected leaf boundary'):
                    extract(SYMBOL, ADDRESS, {})
                with self.assertRaisesRegex(ValueError, 'Relocation crosses selected leaf boundary'):
                    leaf.bind_leaf_details(OBJECT, SYMBOL, DATA, address=ADDRESS, code_bindings={})

    def test_fresh_batch_rechecks_mutated_expected_metadata_for_same_blob(self):
        # The first batch succeeds. The nested edits preserve the context identity
        # and must invalidate preparation of a new batch using the same object.
        _actor_slice_binder(OBJECT, PUBLIC, DATA)(SYMBOL, ADDRESS, {})
        records = CONTEXT['records']
        first, *rest = records['fixups']
        wrong_offset = [first[0], first[1] + 1, *first[2:]]
        with (patch.dict(records, fixups=[wrong_offset, *rest]),
              self.assertRaisesRegex(ValueError, 'complete fixup records')):
            _actor_slice_binder(OBJECT, PUBLIC, DATA)
        with (patch.dict(CONTEXT['addends'], {'5': 1}),
              self.assertRaisesRegex(ValueError, 'complete fixup addends')):
            _actor_slice_binder(OBJECT, PUBLIC, DATA)

    def test_complete_guards_reject_excluded_return_and_wrong_target(self):
        wrong_return = mutate_public_byte(OBJECT, PUBLIC, SIZE - 1)
        wrong_target, changed = rewrite_fixup(
            OBJECT, lambda fixup: fixup.offset == 5, lambda fixup: replace(fixup, target=(2, 2)))
        self.assertTrue(changed)
        with patch.dict(leaf.LEAF_CODE_SLICES, {TAIL: (PUBLIC, 10, 20, SIZE)}):
            for blob, error in ((wrong_return, 'complete context digest'), (wrong_target, 'complete fixup records')):
                with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                    _actor_slice_binder(blob, PUBLIC, DATA)(TAIL, ADDRESS + 10, {})

    def test_section_branch_metadata_delegates_to_ordinary_slice_binding(self):
        fields = {}
        with (patch.dict(leaf.LEAF_SECTION_BRANCHES, {PUBLIC: (SIZE, PHASE['end'], {})}),
              patch.object(leaf, 'bind_leaf_details', wraps=leaf.bind_leaf_details) as bind):
            extract = _actor_slice_binder(OBJECT, PUBLIC, DATA)
            bind.assert_not_called()
            with self.assertRaisesRegex(ValueError, 'Section branch public extent/address differs'):
                extract(SYMBOL, ADDRESS, fields)
            bind.assert_called_once_with(OBJECT, SYMBOL, DATA, address=ADDRESS, code_bindings=fields)


    def test_non_actor_slice_alias_uses_ordinary_symbol_dispatch(self):
        symbol = 'setgamemode_backend_geometry_'
        with (patch.dict(leaf.LEAF_CODE_SLICES, {symbol: (PUBLIC, 10, 20, SIZE)}),
              patch.object(display, 'bind_backend_geometry', return_value=(b'geometry', {})) as dispatch):
            extract = _actor_slice_binder(OBJECT, PUBLIC, DATA)
            self.assertEqual(extract(symbol, ADDRESS, {}), dispatch.return_value)
            dispatch.assert_called_once_with(OBJECT, ADDRESS)
