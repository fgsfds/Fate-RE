"""Verify literal short branches against their final instruction boundaries."""
from hashlib import sha256
import unittest
from unittest.mock import patch

from compare_watcom_markers import compare
from report_watcom_markers import CODE_RAW, checked_destination, linked_branches
from test_watcom_marker_retry import object_with_code
from verify_c_leaf import LEAVES
from verify_c_suite import OBJECT_NAMES

RAW = CODE_RAW + 64
JUMP = b'\xeb\x02'
PLAIN = object_with_code(JUMP)
DIAGNOSTIC = object_with_code(b'\xf1' + JUMP + b'\xf4')


def row(name, raw, body):
    return dict(symbol=name, raw_offset=hex(raw), loaded_address=hex(raw - 0x25600),
                bytes=len(body), sha256=sha256(body).hexdigest(), object='edge.obj',
                object_sha256=sha256(PLAIN).hexdigest())


class LinkedBranches(unittest.TestCase):
    def setUp(self):
        self.source = row('test', RAW, JUMP)
        self.body = b'\x31\xc0\xc3'
        self.tail = row('tail', RAW + 2, self.body)
        self.image = bytes(RAW) + JUMP + self.body
        self.inventory = dict(spans=[self.source, self.tail])
        self.assembly = dict(spans=[])
        for mapping, changes in ((LEAVES, {'test': (RAW, 2), 'tail': (RAW + 2, 3)}),
                                 (OBJECT_NAMES, {'test': 'edge', 'tail': 'edge'})):
            context = patch.dict(mapping, changes)
            context.start()
            self.addCleanup(context.stop)

    def verify(self):
        return linked_branches(PLAIN, DIAGNOSTIC, 'test', 'edge.obj', self.inventory,
                               self.assembly, self.image, {})

    def test_inner_instruction_is_verified_and_remains_inline(self):
        handoff = self.verify()
        self.assertEqual(handoff, {'linked_literals': {0: JUMP}})
        self.assertEqual(compare(PLAIN, DIAGNOSTIC, 'test', **handoff), (2, 2, [(0, 2)], [], 1))
        with self.assertRaises((ValueError, KeyError)):
            compare(PLAIN, DIAGNOSTIC, 'test')

    def test_wrong_displacement_or_missing_marker_is_rejected(self):
        for body in (b'\xf1\xeb\x01\xf4', JUMP):
            with self.subTest(code=body), self.assertRaises(ValueError):
                compare(PLAIN, object_with_code(body), 'test', **self.verify())
        with self.assertRaises(ValueError):
            compare(PLAIN, DIAGNOSTIC, 'test', linked_literals={0: b'\xeb\x03'})

    def test_non_branch_cannot_claim_the_exception(self):
        with self.assertRaisesRegex(ValueError, 'literal short jump'):
            compare(object_with_code(b'\x31\xc0'), object_with_code(b'\xf1\x31\xc0\xf4'),
                    'test', linked_literals={0: b'\x31\xc0'})

    def test_reject_missing_duplicate_or_stale_source(self):
        for rows in ([self.tail], [self.source] * 2 + [self.tail],
                     [dict(self.source, object_sha256='stale'), self.tail],
                     [dict(self.source, raw_offset=hex(RAW + 1)), self.tail]):
            self.inventory['spans'] = rows
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.verify()

    def test_reject_interior_operand_or_stale_destination(self):
        for target, rows in ((RAW + 3, [self.tail]), (RAW + 4, []),
                             (RAW + 4, [self.tail, self.tail]),
                             (RAW + 4, [dict(self.tail, sha256='stale')]),
                             (RAW + 4, [dict(self.tail, symbol='missing')])):
            with self.subTest(target=target, rows=rows), self.assertRaises(ValueError):
                checked_destination(target, rows, self.image)

    def test_assembly_destination_requires_registered_extent(self):
        del self.tail['object']
        self.inventory['spans'] = [self.source]
        self.assembly['spans'] = [self.tail]
        with patch('verify_assembly_suite.ROUTINES', [('tail', '', '', RAW + 2 - 0x25600, 3, {})]):
            self.assertEqual(self.verify()['linked_literals'], {0: JUMP})
        with patch('verify_assembly_suite.ROUTINES', []), self.assertRaises(ValueError):
            self.verify()

    def test_unverified_runtime_body_does_not_enable_partial_measurement(self):
        import report_watcom_markers as audit
        from verify_c_leaf import LEAF_CONTEXT_SHA256, LEAF_CONTEXT_RECORD_SHA256
        with patch.object(audit, 'RUNTIME_PARTIALS', frozenset({'test'})):
            with self.assertRaisesRegex(ValueError, 'Missing complete runtime'):
                audit.runtime_boundaries(PLAIN, 'test', 'edge.obj', self.inventory, self.image, {})
            with patch.dict(LEAF_CONTEXT_SHA256, {'test': sha256(JUMP).hexdigest()}), \
                    patch.dict(LEAF_CONTEXT_RECORD_SHA256, {'test': 'wrong'}):
                with self.assertRaisesRegex(ValueError, 'fixup records differ'):
                    audit.runtime_boundaries(PLAIN, 'test', 'edge.obj', self.inventory, self.image, {})


class GraphicsMarkers(unittest.TestCase):
    def step(self, code, marked, entry=1, name='rol'):
        import report_watcom_markers as audit
        with patch.dict(LEAVES, {'test': (RAW, 7)}), \
                patch.dict(audit.PLANAR_STEPS, {'test': (name, 'sbb', 0x81)}):
            pointers = {0x80008: RAW - 0x25600 + entry}
            return audit.measure_planar_step(object_with_code(code), object_with_code(marked),
                                             'test', bytes(RAW) + code, RAW, pointers)

    def test_length_is_inline_but_not_the_entry(self):
        code = bytes.fromhex('05 d0 c5 83 df 00 c3')
        for end in (b'\xf4', b'\xcd\x81'):
            self.assertEqual(self.step(code, b'\xf1' + code[:-1] + end + b'\xc3'),
                             (7, 6, [(0, 6)], [], 1))

    def test_reject_corrupt_length_entry_operation_end_and_return(self):
        code = bytes.fromhex('05 d0 c5 83 df 00 c3')
        marked = b'\xf1' + code[:-1] + b'\xf4\xc3'
        for sample in ((b'\x04' + code[1:], marked), (code, marked, 0), (code, marked, 1, 'ror'),
                       (code, marked[:-2] + b'\xcd\x82\xc3'), (code[:-1] + b'\x90', marked),
                       (code, b'\x05\xf1' + code[1:-1] + b'\xf4\xc3')):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                self.step(*sample)

    def test_retry_changes_only_the_diagnostic_helper_identity(self):
        from mark_watcom_aux import instrument
        source = ('extern void restore_bank(void);\n'
                  '#pragma aux restore_bank = 0x66 0x0b 0xfb modify exact [edi];\n'
                  'void up(void) { restore_bank(); }\n'
                  'void step_cga_up_alternate(void) { restore_bank(); }\n')
        plain, n = instrument(source)
        self.assertEqual(n, 1)
        self.assertNotIn('_marker_tail', plain)
        retry, n = instrument(source, unique_ends=True)
        self.assertEqual(n, 2)
        self.assertIn('0x66 0x0b 0xfb 0xcd 0x81', retry)
        self.assertIn('0x66 0x0b 0xfb 0xcd 0x82', retry)
        self.assertIn('void up(void) { restore_bank(); }', retry)
        self.assertIn('step_cga_up_alternate(void) { restore_bank_marker_tail(); }', retry)
        with self.assertRaisesRegex(ValueError, 'Unexpected graphics helper layout'):
            instrument(source + 'void extra(void) { restore_bank(); }\n', unique_ends=True)
