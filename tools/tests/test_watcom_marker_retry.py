import unittest
from unittest.mock import patch

from compare_watcom_markers import FIXED_SHORT_BRANCHES, JumpTable, compare, decode
from mark_watcom_aux import instrument
from test_match_objects import record


def object_with_code(code, additional_public=b''):
    blob = record(0x96, b'\x05_TEXT\x04CODE')
    blob += record(0x99, b'\x69' + len(code).to_bytes(4, 'little') + b'\x01\x02\x00')
    blob += record(0xa1, b'\x01\x00\x00\x00\x00' + code)
    return blob + record(0x91, b'\x00\x01\x04test\x00\x00\x00\x00\x00' + additional_public)


def shared_call_object(marked=False, *, callee=b'callee', relocated=True, addend=0, flat=True,
                       terminal_return=True, indirect=b'', ret=b'\xc3', delta=0):
    prefix = b'\xf1\x90\xf4' if marked else b'\x90'
    body = prefix + b'\xe8' + addend.to_bytes(4, 'little') + b'\x89\xc3'
    body += indirect + (ret if terminal_return else b'\x90')
    # Wrapper tail enters the earlier CALL, not its public.
    code = body + bytes((0xeb, (len(prefix)-len(body)-2+delta)&255))
    blob = record(0x96, b'\x05_TEXT\x04CODE\x04' + (b'FLAT' if flat else b'FALT'))
    blob += record(0x99, b'\x69' + len(code).to_bytes(4, 'little') + b'\x01\x02\x00')
    blob += record(0x9a, b'\x03')
    blob += record(0x8c, bytes((len(callee),)) + callee + b'\x00')
    blob += record(0xa1, b'\x01' + bytes(4) + code)
    public = b'\x07wrapper' + len(body).to_bytes(4, 'little') + b'\x00'
    blob += record(0x91, b'\x00\x01\x04test' + bytes(5) + public)
    if relocated:
        blob += record(0x9d, bytes((0xa4, len(prefix)+1, 0x16, 1, 1)))
    return blob


class MarkerRetryTests(unittest.TestCase):
    def test_separate_segment_override_is_one_inline_byte(self):
        for code in ('3e 66 09 5d 04 c3', '2e 66 8b 9f 00 00 00 00 c3',
                     '26 8b 06 c3', '26 66 89 06 c3', '26 8b 56 04 c3'):
            body = bytes.fromhex(code)
            for end in (b'\xf4', b'\xcd\x81'):
                invocations = []
                marked = b'\xf1' + body[:1] + end + body[1:]
                self.assertEqual(compare(object_with_code(body), object_with_code(marked),
                                         'test', invocation_ranges=invocations),
                                 (len(body), 1, [(0, 1)], [], 1))
                self.assertEqual(invocations, [(0, 1)])

    def test_segment_prefix_requires_an_actual_memory_operand(self):
        for data in ('0f 1f 00', '66 90', '8d 06', '2e 8b 06'):
            base = object_with_code(bytes.fromhex(f'26 {data} c3'))
            probe = object_with_code(bytes.fromhex(f'f1 26 f4 {data} c3'))
            with self.subTest(data=data), self.assertRaises(ValueError):
                compare(base, probe, 'test')

    def test_split_prefix_with_terminal_frame_dispatch(self):
        def check(tail, alternate=None):
            a = object_with_code(bytes.fromhex('26 8b 06 ' + tail))
            b = object_with_code(bytes.fromhex('f1 26 f4 8b 06 f1 ' + (alternate or tail) + ' f4'))
            return compare(a, b, 'test')

        self.assertEqual(check('3e ff 65 76'), (7, 5, [(0, 1), (3, 7)], [], 2))
        for tail in ('3e ff 65 76 90', '3e ff 55 76', 'ff 65 76', '3e ff 20', 'ff e0'):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                check(tail)
        with self.assertRaises(ValueError):
            check('3e ff 65 76', '3e ff 65 72')

    def test_branch_inside_pragma_can_reach_its_own_closing_marker(self):
        ordinary = object_with_code(bytes.fromhex('74 01 90 26 8b 06 c3'))
        probe = object_with_code(bytes.fromhex('f1 74 01 90 f4 f1 26 f4 8b 06 c3'))
        self.assertEqual(compare(ordinary, probe, 'test'), (7, 4, [(0, 4)], [], 2))
        for stream in ('f1 74 02 90 f4 f1 26 f4 8b 06 c3',
                       'f1 74 03 90 f4 f1 26 f4 8b 06 c3',
                       'f1 74 01 f4 90 f1 26 f4 8b 06 c3'):
            with self.subTest(stream=stream), self.assertRaises(ValueError):
                compare(ordinary, object_with_code(bytes.fromhex(stream)), 'test')

    def test_prefix_keeps_absolute_fixup_checks(self):
        def make(prefix, *, name=b'table', site=None):
            body = prefix + bytes.fromhex('66 8b 9f 00 00 00 00 c3')
            blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
            blob += record(0x99, b'\x69' + len(body).to_bytes(4, 'little') + b'\x01\x02\x00')
            blob += record(0x9a, b'\x03')
            blob += record(0x8c, bytes([len(name)]) + name + b'\x00')
            blob += record(0xa1, b'\x01' + bytes(4) + body)
            blob += record(0x9d, bytes((0xe4, len(prefix) + 3 if site is None else site,
                                       0x16, 1, 1)))
            return blob + record(0x91, b'\x00\x01\x04test' + bytes(5))

        base, prefix = make(b'\x2e'), b'\xf1\x2e\xcd\x81'
        self.assertEqual(compare(base, make(prefix), 'test'), (9, 1, [(0, 1)], [], 1))
        for bad in (make(prefix, name=b'other'), make(prefix, site=3), make(prefix, site=6)):
            with self.assertRaises(ValueError):
                compare(base, bad, 'test')

    def test_prefix_requires_exact_memory_operation_and_no_other_edges(self):
        base = object_with_code(bytes.fromhex('3e 66 09 5d 04 c3'))
        for candidate in ('f1 2e f4 66 09 5d 04 c3', 'f1 3e f4 66 09 5d 08 c3',
                          'f1 3e f4 66 09 5d 04 f1 90 f4 c3', 'f1 3e f4 90 c3',
                          'f1 3e f4 8d 45 04 c3', 'f1 3e f4 66 09 5d 04 eb 00 c3'):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                compare(base, object_with_code(bytes.fromhex(candidate)), 'test')

    def test_multiple_split_overrides_and_full_inline_operations(self):
        body = object_with_code(bytes.fromhex('90 2e 0f b7 3f 3e 66 21 5d 08 c3'))
        for close in ('f4', 'cd 81'):
            stream = f'f1 90 f4 f1 2e {close} 0f b7 3f f1 3e {close} 66 21 5d 08 c3'
            invocations = []
            self.assertEqual(compare(body, object_with_code(bytes.fromhex(stream)), 'test',
                                     invocation_ranges=invocations),
                             (11, 3, [(0, 2), (5, 6)], [], 3))
            self.assertEqual(invocations, [(0, 1), (1, 2), (5, 6)])
            for change in (stream.replace('3e', '2e'), stream.replace('08', '04'),
                           stream.replace('0f b7', '2e 0f b7'), stream.replace('0f b7', 'f1 0f b7'),
                           stream.replace('90 f4 f1', '90'), stream[:stream.rfind('66')]):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    compare(body, object_with_code(bytes.fromhex(change)), 'test')

    def test_split_prefix_requires_verified_flat_external_transfers(self):
        def make(marked, opcode, target=b'callee', *, relocated=True, flat=True, delta=0):
            head = bytes.fromhex('f1 3e f4' if marked else '3e') + bytes.fromhex('66 09 5d 04')
            body = head + opcode + bytes(4) + b'\xc3'
            blob = record(0x96, b'\x05_TEXT\x04CODE\x04' + (b'FLAT' if flat else b'FALT'))
            blob += record(0x99, b'\x69' + len(body).to_bytes(4, 'little') + b'\x01\x02\x00')
            blob += record(0x9a, b'\x03')
            blob += record(0x8c, bytes((len(target),)) + target + b'\x00')
            blob += record(0xa1, b'\x01' + bytes(4) + body)
            if relocated:
                blob += record(0x9d, bytes((0xa4, len(head) + 1 + delta, 0x16, 1, 1)))
            return blob + record(0x91, b'\x00\x01\x04test' + bytes(5))

        for opcode in (b'\xe8', b'\xe9'):
            base, probe = make(False, opcode), make(True, opcode)
            self.assertEqual(compare(base, probe, 'test'), (11, 1, [(0, 1)], [], 1))
            with self.assertRaises(ValueError):
                compare(base, make(True, opcode, b'other'), 'test')
            for options in (dict(flat=False), dict(relocated=False), dict(delta=-1)):
                with self.subTest(options=options), self.assertRaises(ValueError):
                    compare(make(False, opcode, **options), make(True, opcode, **options), 'test')
            with self.assertRaises(ValueError):
                compare(make(False, opcode, flat=False), probe, 'test')

    def test_split_segment_markers_do_not_match_inside_immediates(self):
        body = object_with_code(bytes.fromhex('b8 f1 2e f4 90 c3'))
        self.assertEqual(compare(body, body, 'test'), (6, 0, [], [], 0))
        for tail in ('eb 00 c3', 'ff d2 c3', 'ff 20', 'e2 00 c3', '75 00 c3'):
            base = object_with_code(bytes.fromhex('3e 66 09 5d 04 ' + tail))
            probe = object_with_code(bytes.fromhex('f1 3e f4 66 09 5d 04 ' + tail))
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                compare(base, probe, 'test')

    def test_linked_end_requires_two_exact_jump_targets(self):
        ordinary = object_with_code(b'\x75\x01\x90')
        marked = object_with_code(b'\x75\x03\xf1\x90\xf4')
        self.assertEqual(compare(ordinary, marked, 'test', linked_end=3)[:2], (3, 1))
        for end in (None, 4):
            with self.assertRaises(KeyError):
                compare(ordinary, marked, 'test', linked_end=end)
        for delta in (2, 4):
            with self.assertRaises(ValueError):
                compare(ordinary, object_with_code(bytes([0x75, delta, 0xf1, 0x90, 0xf4])),
                        'test', linked_end=3)

    def test_compiler_memchr_requires_both_entries_and_the_exact_contiguous_scan(self):
        scan = bytes.fromhex('06 e3 0b 8c da 8e c2 f2 ae 75 03 4f 66 a9 89 cf 07')
        def pair(code):
            return (object_with_code(b'\x90' + code + b'\xc3'),
                    object_with_code(b'\xf1\x90\xf4' + code + b'\xc3'))
        plain, tagged = pair(scan * 2)
        self.assertEqual(compare(plain, tagged, 'test')[:3], (36, 1, [(0, 1)]))
        for pos in (0, 2, 4, 8, 10, 11, 15, 16):
            changed = bytearray(scan)
            changed[pos] ^= 1
            with self.subTest(offset=pos), self.assertRaises((KeyError, ValueError)):
                compare(*pair(changed), 'test')
        # This unrelated jump also enters the immediate, outside the scan.
        with self.assertRaises((KeyError, ValueError)):
            compare(*pair(b'\xeb\x0e' + scan), 'test')

    def test_branch_to_mov_inside_test_immediate(self):
        body = bytes.fromhex('75 02 66 a9 89 cf 07 c3')
        def tagged(code):
            return object_with_code(b'\xf1' + code[:-1] + b'\xf4\xc3')

        plain = object_with_code(body)
        self.assertEqual(compare(plain, tagged(body), 'test')[:2], (8, 7))
        for changed in ('75 03 66 a9 89 cf 07 c3', '75 02 66 a9 89 ce 07 c3',
                        '75 00 66 a9 89 cf 07 c3'):
            with self.assertRaises((ValueError, KeyError)):
                compare(plain, tagged(bytes.fromhex(changed)), 'test')
        other = bytes.fromhex('75 02 66 a9 89 ce 07 c3')
        with self.assertRaises((ValueError, KeyError)):
            compare(object_with_code(other), tagged(other), 'test')


    def test_duplicate_cleanup_only_split_in_retry(self):
        source = ('extern void leave(void);\n#pragma aux leave = "pop ebp" modify exact [];\n'
                  'void f(void) {\n    leave();\n    leave();\n}\n')
        plain, count = instrument(source)
        self.assertEqual(count, 1)
        self.assertNotIn('_marker_', plain)
        marked, count = instrument(source, unique_ends=True)
        self.assertEqual(count, 2)
        self.assertIn('    leave();\n    leave_marker_1();', marked)
        self.assertIn('"pop ebp" 0xcd 0x81', marked)
        self.assertIn('"pop ebp" 0xcd 0x82', marked)
        with self.assertRaises(ValueError):
            instrument(source + 'int leave_marker_1;', unique_ends=True)
        self.assertEqual(instrument(source.replace('pop ebp', 'push ebp'), unique_ends=True)[1], 1)

    def test_instruction_bodies_get_distinct_end_markers(self):
        source = (
            '#pragma aux one = "inc eax" modify exact [eax];\n'
            '#pragma aux abi = "" parm [eax] modify exact [];\n'
            '#pragma aux two = "dec eax" modify exact [eax];\n'
        )
        marked, count = instrument(source, unique_ends=True)
        self.assertEqual(count, 2)
        self.assertIn('0xf1 "inc eax" 0xcd 0x81', marked)
        self.assertIn('0xf1 "dec eax" 0xcd 0x82', marked)
        self.assertIn('#pragma aux abi = "" parm [eax] modify exact [];', marked)

    def test_retry_counts_only_original_instruction_bytes(self):
        ordinary = object_with_code(b'\x90\x40\x48\xc3')
        merged = object_with_code(b'\x90\xf1\x40\xf1\x48\xf4\xc3')
        separate = object_with_code(b'\x90\xf1\x40\xcd\x81\xf1\x48\xcd\x82\xc3')
        with self.assertRaisesRegex(ValueError, 'Conflicting marker'):
            compare(ordinary, merged, 'test')
        self.assertEqual(compare(ordinary, separate, 'test'), (4, 2, [(1, 3)], [], 2))

    def test_tail_branch_to_public_entry_with_internal_control_flow(self):
        code = b'\x31\xc0\x74\x01\x40\xc3'
        public = b'\x07wrapper\x06\x00\x00\x00\x00'
        ordinary = object_with_code(code + b'\xeb\xf8', public)
        wrong_target = object_with_code(code + b'\xeb\xfa', public)
        self.assertEqual(compare(ordinary, ordinary, 'wrapper'), (2, 0, [], [], 0))
        with self.assertRaisesRegex(ValueError, 'Instruction changed'):
            compare(ordinary, wrong_target, 'wrapper')

    def test_shared_loop_requires_a_complete_unchanged_group(self):
        # Each public jumps into the other public's body. One exit is a RET.
        public = b'\x07wrapper\x06\x00\x00\x00\x00'
        code = bytes.fromhex('c3 85 c0 75 02 c3 90 eb f8')
        target = object_with_code(code, public)
        for symbol, size in (('wrapper', 3), ('test', 6)):
            self.assertEqual(compare(target, target, symbol), (size, 0, [], [], 0))
        for changed in ('c3 85 d2 75 02 c3 90 eb f8',  # altered peer body
                        'c3 85 c0 75 02 c3 40 eb f8',  # altered group prefix
                        'c3 85 c0 75 03 c3 90 eb f8'):  # target in an operand
            with self.subTest(changed=changed), self.assertRaises((ValueError, KeyError)):
                compare(target, object_with_code(bytes.fromhex(changed), public), 'wrapper')

    def test_shared_loop_rejects_bad_edges_even_in_identical_objects(self):
        public = b'\x07wrapper\x06\x00\x00\x00\x00'
        for bad in ('c3 85 c0 75 03 c3 90 eb f8',  # mid-instruction
                    'c3 85 c0 75 04 c3 90 eb f8',  # off end
                    'c3 85 c0 75 02 c3 90 eb f8 90',  # unchecked fallthrough
                    'c3 85 c0 75 02 c3 90 eb f8 ff e0',  # indirect transfer
                    'c3 85 c0 75 02 c3 90 eb f8 e8 00 00 00 00 c3'):  # unbound call
            target = object_with_code(bytes.fromhex(bad), public)
            with self.subTest(bad=bad), self.assertRaises((ValueError, KeyError)):
                compare(target, target, 'wrapper')

    def test_shared_tail_external_call_survives_marker_shift_before_target(self):
        ordinary = shared_call_object()
        self.assertEqual(compare(ordinary, ordinary, 'wrapper'), (2, 0, [], [], 0))
        self.assertEqual(compare(ordinary, shared_call_object(True), 'wrapper'), (2, 0, [], [], 0))

    def test_shared_tail_accepts_exact_stack_cleanup(self):
        pop_args = bytes.fromhex('c2 08 00')
        ordinary = shared_call_object(ret=pop_args)
        self.assertEqual(compare(ordinary, shared_call_object(True, ret=pop_args), 'wrapper'),
                         (2, 0, [], [], 0))
        for changed in (dict(ret=bytes.fromhex('c2 04 00')), dict(ret=bytes.fromhex('c2 08 01')),
                        dict(ret=pop_args, callee=b'other'), dict(ret=pop_args, delta=5),
                        dict(ret=pop_args, delta=1)):
            with self.subTest(changed=changed), self.assertRaises((ValueError, KeyError)):
                compare(ordinary, shared_call_object(True, **changed), 'wrapper')

    def test_shared_tail_rejects_far_and_prefixed_returns(self):
        for opcode in ('cb', 'ca 08 00', '66 c2 08 00'):
            ret = bytes.fromhex(opcode)
            with self.subTest(opcode=opcode), self.assertRaisesRegex(ValueError, 'Instruction changed'):
                compare(shared_call_object(ret=ret), shared_call_object(True, ret=ret), 'wrapper')

    def test_shared_tail_rejects_changed_external_callee(self):
        with self.assertRaisesRegex(ValueError, 'Instruction changed'):
            compare(shared_call_object(), shared_call_object(True, callee=b'other'), 'wrapper')

    def test_shared_tail_rejects_changed_external_addend(self):
        with self.assertRaisesRegex(ValueError, 'Instruction changed'):
            compare(shared_call_object(), shared_call_object(True, addend=1), 'wrapper')

    def test_shared_tail_rejects_unrelocated_call_even_when_bytes_match(self):
        ordinary = shared_call_object(relocated=False)
        with self.assertRaisesRegex(ValueError, 'Instruction changed'):
            compare(ordinary, ordinary, 'wrapper')

    def test_shared_tail_rejects_call_without_verified_flat_frame(self):
        ordinary = shared_call_object(flat=False)
        with self.assertRaisesRegex(ValueError, 'Instruction changed'):
            compare(ordinary, ordinary, 'wrapper')

    def test_shared_tail_external_call_rejects_unchecked_fallthrough(self):
        ordinary = shared_call_object(terminal_return=False)
        with self.assertRaisesRegex(ValueError, 'Instruction changed'):
            compare(ordinary, shared_call_object(True, terminal_return=False), 'wrapper')

    def test_shared_tail_external_call_rejects_indirect_transfers(self):
        for transfer in (b'\xff\xe0', b'\xff\xd0'):
            with self.subTest(transfer=transfer.hex()), self.assertRaisesRegex(ValueError, 'Instruction changed'):
                ordinary = shared_call_object(indirect=transfer)
                compare(ordinary, shared_call_object(True, indirect=transfer), 'wrapper')

    def test_shared_tail_external_call_rejects_unverified_relative_loops(self):
        # Identical LOOP displacement reaches offset 0 in the ordinary owner,
        # but offset 2 (the end marker) after marker insertion in the other.
        for opcode in (0xe0, 0xe1, 0xe2):  # LOOPNE, LOOPE, LOOP
            transfer = bytes((opcode, 0xf6))
            ordinary = shared_call_object(indirect=transfer)
            marked = shared_call_object(True, indirect=transfer)
            with self.subTest(opcode=opcode), self.assertRaisesRegex(ValueError, 'Instruction changed'):
                compare(ordinary, marked, 'wrapper')

    def test_fixed_external_short_branch_must_keep_the_original_encoding(self):
        ordinary = object_with_code(b'\xeb\x7f')
        marked = object_with_code(b'\xf1\xeb\x7f\xf4')
        wrong = object_with_code(b'\xf1\xeb\x7e\xf4')
        with patch.dict(FIXED_SHORT_BRANCHES, {'test': {0: b'\xeb\x7f'}}):
            self.assertEqual(compare(ordinary, marked, 'test'), (2, 2, [(0, 2)], [], 1))
            with self.assertRaisesRegex(ValueError, 'Instruction changed'):
                compare(ordinary, wrong, 'test')

    def test_markers_adjust_only_annotated_branches(self):
        source = '#pragma aux test = "db 7dh, 3eh" /* marker-rel8 +3 */ "db 7ch, 92h" modify exact [];'
        standard, _ = instrument(source)
        retry, _ = instrument(source, unique_ends=True)
        self.assertIn('"db 7dh, 44h" "db 7ch, 92h"', standard)
        self.assertIn('"db 7dh, 47h" "db 7ch, 92h"', retry)

    def test_marker_branch_accepts_optional_space_after_comma(self):
        source = '#pragma aux test = "db 75h,0e6h" /* marker-rel8 -4,-3 */ modify exact [];'
        spaced = source.replace(',0e6h', ', 0e6h')
        for unique_ends in (False, True):
            self.assertEqual(instrument(source, unique_ends=unique_ends),
                             instrument(spaced, unique_ends=unique_ends))

    def test_marker_adjustment_rejects_out_of_range_jump(self):
        source = '#pragma aux test = "db 7dh, 7fh" /* marker-rel8 +1 */ modify exact [];'
        with self.assertRaisesRegex(ValueError, 'exceeds signed byte range'):
            instrument(source)

    def test_near_branch_marker_adjustment(self):
        forward = '#pragma aux test = 0x0f 0x84 0x0c 0x00 0x00 0x00 /* marker-rel32 +1,+1 */ modify exact [];'
        backward = '#pragma aux test = 0x0f 0x85 0xf0 0xff 0xff 0xff /* marker-rel32 -2,-1 */ modify exact [];'
        self.assertIn('0x0f 0x84 0x0e 0x00 0x00 0x00', instrument(forward)[0])
        self.assertIn('0x0f 0x84 0x0f 0x00 0x00 0x00', instrument(forward, unique_ends=True)[0])
        self.assertIn('0x0f 0x85 0xec 0xff 0xff 0xff', instrument(backward, unique_ends=True)[0])
        with self.assertRaisesRegex(ValueError, 'Unsupported marker-rel32'):
            instrument(forward.replace('0x84', '0x74'))

    def test_annotation_covers_short_jump_and_distinct_marker_counts(self):
        source = (
            '#pragma aux forward = "db 0ebh, 6eh" /* marker-rel8 +4 */ modify exact [];\n'
            '#pragma aux backward = "db 7dh, 8ah" /* marker-rel8 -4,-3 */ modify exact [];\n'
        )
        standard, count = instrument(source)
        retry, retry_count = instrument(source, unique_ends=True)
        self.assertEqual((count, retry_count), (2, 2))
        self.assertIn('"db 0ebh, 76h"', standard)
        self.assertIn('"db 7dh, 83h"', standard)
        self.assertIn('"db 0ebh, 7ah"', retry)
        self.assertIn('"db 7dh, 80h"', retry)

    def test_forward_unconditional_marker_jump_can_opt_in_to_widening(self):
        source = ('#pragma aux test = "db 0ebh, 72h" '
                  '/* marker-rel8 +9,+10 widen */ modify exact [];')
        standard, _ = instrument(source)
        retry, _ = instrument(source, unique_ends=True)
        self.assertIn('"db 0e9h, 085h, 000h, 000h, 000h"', standard)
        self.assertIn('"db 0e9h, 08fh, 000h, 000h, 000h"', retry)
        with self.assertRaisesRegex(ValueError, 'unconditional jump'):
            instrument(source.replace('0ebh', '74h'))
        with self.assertRaisesRegex(ValueError, 'exceeds signed byte range'):
            instrument(source.replace(' widen', ''))

    def test_backward_marker_jump_accounts_for_near_instruction_size(self):
        source = ('#pragma aux test = "db 0ebh, 8eh" '
                  '/* marker-rel8 -10,-9 widen */ modify exact [];')
        standard, _ = instrument(source)
        retry, _ = instrument(source, unique_ends=True)
        self.assertIn('"db 0e9h, 078h, 0ffh, 0ffh, 0ffh"', standard)
        self.assertIn('"db 0e9h, 06fh, 0ffh, 0ffh, 0ffh"', retry)

    def test_conditional_marker_jump_widens_only_when_requested(self):
        forward = '#pragma aux test = "db 77h, 6eh" /* marker-rel8 +9,+10 widen-jcc */ modify exact [];'
        backward = '#pragma aux test = "db 75h, 8eh" /* marker-rel8 -10,-9 widen-jcc */ modify exact [];'
        self.assertIn('"db 0fh, 087h, 081h, 000h, 000h, 000h"', instrument(forward)[0])
        self.assertIn('"db 0fh, 085h, 077h, 0ffh, 0ffh, 0ffh"', instrument(backward)[0])
        with self.assertRaisesRegex(ValueError, 'conditional jump'):
            instrument(forward.replace('77h', '0ebh'))


class SwitchAlignmentTests(unittest.TestCase):
    @staticmethod
    def packed_switch(*, case=15, jump=0xfd, frame=0x54):
        # RET | JMP back to RET | one target dword | CS-indirect JMP | RET.
        code = bytes((0xc3, 0xeb, jump)) + case.to_bytes(4, 'little')
        code += bytes.fromhex('2e ff 24 85 03 00 00 00 c3')
        blob = record(0x96, b'\x05_TEXT\x04CODE')
        blob += record(0x99, b'\x69' + len(code).to_bytes(4, 'little') + b'\x01\x02\x00')
        blob += record(0xa1, b'\x01' + bytes(4) + code)
        blob += record(0x9d, bytes((0xe4, 3, frame, 1, 0xe4, 11, 0x54, 1)))
        publics = b'\x04test' + bytes(5) + b'\x04prev\x01' + bytes(4) + b'\x04jump\x07' + bytes(4)
        return blob + record(0x91, b'\x00\x01' + publics)

    def test_packed_target_frame_requires_verified_extent_and_shared_jump(self):
        obj = self.packed_switch()
        table = ((1, 3, 4),)
        for name, size in (('prev', 2), ('jump', 9)):
            self.assertEqual(compare(obj, obj, name, table, target_frame=True),
                             (size, 0, [], [], 0))
        with self.assertRaises(ValueError):
            compare(obj, obj, 'jump', table)
        with self.assertRaises(ValueError):
            compare(obj, obj, 'jump', ((1, 4, 4),), target_frame=True)
        for symbol, changed in (('jump', self.packed_switch(frame=0x44)),
                                ('jump', self.packed_switch(case=14)),
                                ('prev', self.packed_switch(jump=0xff))):
            with self.subTest(symbol=symbol), self.assertRaises(ValueError):
                compare(obj, changed, symbol, table, target_frame=True)

    def decode_before_table(self, body):
        offset = len(body)
        public = b'\x04next' + (offset + 4).to_bytes(4, 'little') + b'\x00'
        blob = object_with_code(body + bytes(4) + b'\xc3', public)
        return decode(blob, 'test', False, (JumpTable(1, offset, 0, (offset + 4,)),))

    def test_observed_two_byte_watcom_alignment_is_not_tail_code(self):
        span = self.decode_before_table(b'\xc3\x90\x8b\xc0')
        self.assertEqual([bytes(ins.bytes) for ins in span.instructions], [b'\xc3'])
        self.assertEqual(span.positions, {0: 0, 1: 1})

    def test_external_tail_before_table_requires_the_whole_flat_relative_field(self):
        def before_table(*, prefix=b'', field=0xa4, flat=b'FLAT', opcode=0xe9,
                         pad=b'\x8b\xc0', addend=0):
            body = prefix + bytes([opcode]) + addend.to_bytes(4, 'little') + pad
            table = JumpTable(1, len(body), 0, (len(body) + 4,))
            code = body + bytes(4) + b'\xc3'
            blob = record(0x96, b'\x05_TEXT\x04CODE\x04' + flat)
            blob += record(0x99, b'\x69' + len(code).to_bytes(4, 'little') + b'\x01\x02\x00')
            blob += record(0x9a, b'\x03') + record(0x8c, b'\x04tail\0')
            blob += record(0xa1, b'\x01' + bytes(4) + code)
            if field:
                blob += record(0x9d, bytes((field, len(prefix) + 1, 0x16, 1, 1)))
            blob += record(0x91, b'\x00\x01\x04test' + bytes(5))
            return decode(blob, 'test', bool(prefix), (table,))

        for pad in (b'', b'\x90', b'\x8b\xc0', b'\x90\x8b\xc0'):
            span = before_table(pad=pad)
            self.assertEqual(len(span.instructions), 1)
            self.assertEqual(span.references[0][0][5], 'tail')
        marked = before_table(prefix=b'\xf1\x83\xc4\x08\xf4')
        self.assertEqual(marked.inline, [True, False])
        for options in (dict(field=None), dict(field=0xe4), dict(flat=b'FALT'),
                        dict(opcode=0xe8), dict(pad=b'\x90' * 4), dict(addend=1)):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, 'alignment'):
                before_table(**options)

    def test_loop_before_alignment_must_jump_to_an_earlier_instruction(self):
        for jump in (b'\xeb\xfc', b'\xe9\xf9\xff\xff\xff'):
            span = self.decode_before_table(b'\x31\xc0' + jump + b'\x90')
            self.assertEqual([ins.mnemonic for ins in span.instructions], ['xor', 'jmp'])
            self.assertEqual(span.instructions[-1].operands[0].imm, 0)
        # Middle of XOR, self, padding, next table, prior public, conditional, indirect.
        for jump in (b'\xeb\xfd', b'\xeb\xfe', b'\xeb\0', b'\xeb\1',
                     b'\xeb\xfb', b'\x75\xfc', b'\xff\xe0'):
            with self.subTest(jump=jump), self.assertRaisesRegex(ValueError, 'alignment'):
                self.decode_before_table(b'\x31\xc0' + jump + b'\x90')

    def test_alignment_requires_checked_transfer_and_at_most_three_bytes(self):
        for body in (b'\x40\x90\x8b\xc0', b'\xc3\x8b\xc0\x8b\xc0',
                     b'\xc3\x90\x31\xc0'):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, 'alignment'):
                self.decode_before_table(body)
