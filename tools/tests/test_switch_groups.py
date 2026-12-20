import unittest

from bind_melee_group import bind_switch_group, bind_switch_groups
from compare_watcom_markers import compare
from test_match_objects import record


BASE = 0x39758
TABLES = ((0, 4, 12, 'first'), (12, 4, 30, 'second'))


def fixture(*, opcode=0xe8, call_addend=0, first_target=4):
    def offset(value):
        return value.to_bytes(4, 'little')

    dispatch = bytes.fromhex('2e ff 24 85')
    code = offset(first_target) + dispatch + offset(0)
    code += offset(16) + dispatch + offset(12)
    code += bytes([opcode]) + offset(call_addend) + b'\xc3'
    blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
    blob += record(0x99, b'\x69' + offset(len(code)) + b'\x01\x02\x00')
    blob += record(0x9a, b'\x03')
    blob += record(0x8c, b'\x05first\x00')
    blob += record(0xa1, b'\x01' + offset(0) + code)
    blob += record(0x91, b'\x00\x01\x05first' + offset(4) + b'\x00'
                   + b'\x06second' + offset(16) + b'\x00')
    return blob + record(0x9d, bytes.fromhex(
        'e4 00 14 01 01 e4 08 14 01 01 e4 0c 14 01 01 e4 14 14 01 01 a4 19 16 01 01'))


class SwitchGroupBindings(unittest.TestCase):
    def bind(self, blob):
        return bind_switch_groups(blob, base=BASE, loaded=False, tables=TABLES,
                                  data_targets={}, call_targets={})

    def test_resolves_named_call_to_public_in_group(self):
        code, data, absolute, calls = self.bind(fixture())
        self.assertEqual(calls, {25: BASE + 4})
        self.assertEqual(int.from_bytes(code[25:29], 'little', signed=True), 4 - 29)
        self.assertEqual(data, {})
        self.assertEqual(absolute, {site: BASE - 0x10000 + target
                                    for site, target in [(0, 4), (8, 0), (12, 16), (20, 12)]})

    def test_rejects_local_call_addend_and_jump(self):
        for blob in (fixture(call_addend=1), fixture(opcode=0xe9)):
            with self.subTest(blob=blob), self.assertRaisesRegex(ValueError, 'same-segment'):
                self.bind(blob)

    def test_rejects_table_target_in_next_function(self):
        with self.assertRaisesRegex(ValueError, 'inside its function'):
            self.bind(fixture(first_target=16))


class ExternalCodeLiteral(unittest.TestCase):
    @staticmethod
    def fixture(addend):
        offset = lambda n: n.to_bytes(4, 'little')
        code = offset(12) + bytes.fromhex('2e ff 24 85') + offset(0)
        code += b'\xa1' + offset(addend) + b'\xc3'
        blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
        blob += record(0x99, b'\x69' + offset(len(code)) + b'\x01\x02\x00')
        blob += record(0x9a, b'\x03')
        blob += record(0x8c, b'\x06record\x00')
        blob += record(0xa1, b'\x01' + offset(0) + code)
        blob += record(0x91, b'\x00\x01\x05first' + offset(4) + b'\x00')
        return blob + record(0x9d, bytes.fromhex('e4 00 14 01 01 e4 08 14 01 01 e4 0d 16 01 01'))

    def bind(self, addend, base=BASE, loaded=True, **kwargs):
        return bind_switch_group(self.fixture(addend), base=base, loaded=loaded,
                                 symbol='first', prefix_size=4,
                                 data_targets=kwargs.get('data', {}), call_targets=kwargs.get('calls', {}),
                                 external_code={'record': (0x3210, (0, 2, 4))})

    def test_group_moves_while_literal_stays_fixed(self):
        for base in (BASE, BASE + 0x567):
            for loaded in (True, False):
                code, data, refs, calls = self.bind(2, base, loaded)
                adjust = 0 if loaded else 0x10000
                self.assertEqual(refs, {0: base + 12 - adjust, 8: base - adjust, 13: 0x13212 - adjust})
                self.assertEqual(int.from_bytes(code[13:17], 'little'), refs[13])
                self.assertFalse(data or calls)

    def test_negative_data_addends_bind_within_the_operand_width(self):
        for delta in (-2, -4, -8, -12, 0, 12):
            for loaded in (False, True):
                with self.subTest(delta=delta, loaded=loaded):
                    code, data, refs, calls = bind_switch_group(
                        self.fixture(delta & 0xffffffff), base=BASE, loaded=loaded,
                        symbol='first', prefix_size=4, data_targets={'record': 0x3210},
                        call_targets={})
                    expected = 0x3210 + delta + (0x80000 if loaded else 0)
                    self.assertEqual(data, {13: expected})
                    self.assertEqual(int.from_bytes(code[13:17], 'little'), data[13])
                    self.assertNotIn(13, refs)
                    self.assertFalse(calls)
        with self.assertRaisesRegex(ValueError, 'literal addend'):
            self.bind(0xfffffffe)

    def test_rejects_unknown_addend_and_duplicate_binding(self):
        with self.assertRaisesRegex(ValueError, 'literal addend'):
            self.bind(1)
        for key in ('data', 'calls'):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'Ambiguous'):
                self.bind(0, **{key: {'record': 0x3210}})


class DenseTableBindings(unittest.TestCase):
    @staticmethod
    def fixture(*, slot=8, second=4, sites=(0, 4, 12, 20)):
        # Two single-slot tables with one target function, two dispatches.
        offset = lambda n: n.to_bytes(4, 'little')
        code = offset(slot) + offset(24)
        code += bytes.fromhex('2e ff 24 85') + offset(0)
        code += bytes.fromhex('2e ff 24 85') + offset(second) + b'\xc3'
        blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
        blob += record(0x99, b'\x69' + offset(len(code)) + b'\x01\x02\x00')
        blob += record(0x9a, b'\x03')
        blob += record(0xa1, b'\x01' + offset(0) + code)
        blob += record(0x91, b'\x00\x01\x05first' + offset(8) + b'\x00')
        return blob + record(0x9d, b''.join(bytes((0xe4, site, 0x14, 1, 1)) for site in sites))

    def bind(self, blob, counts=(1, 1), **kwargs):
        return bind_switch_groups(blob, base=BASE, loaded=True,
                                  tables=((0, 8, None, 'first'),),
                                  data_targets={}, call_targets={}, dense_counts={0: counts}, **kwargs)

    def test_distinct_dispatches_at_one_public(self):
        _, data, refs, calls = self.bind(self.fixture())
        self.assertEqual(refs, {0: BASE + 8, 4: BASE + 24, 12: BASE, 20: BASE + 4})
        self.assertEqual((data, calls), ({}, {}))

    def test_rejects_bad_partitions(self):
        for counts in ((), (1,), (0, 2), (1, True), (3, -1), (2, 1)):
            with self.subTest(counts=counts), self.assertRaisesRegex(ValueError, 'table sizes'):
                self.bind(self.fixture(), counts)
        with self.assertRaisesRegex(ValueError, 'key count|table sizes'):
            self.bind(self.fixture(), word_keys={0: 1})

    def test_rejects_missing_duplicate_and_interior_pointers(self):
        for change in (dict(sites=(0, 12, 20)), dict(sites=(0, 4, 12)),
                       dict(second=0), dict(second=1), dict(slot=4)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.bind(self.fixture(**change))


class SparseSwitchBindings(unittest.TestCase):
    @staticmethod
    def fixture(*, first_target=16, table=4, sites=(4, 8, 12, 22, 37),
                marked=False, keys=2, count=3, key_offset=0):
        # Two 16-bit keys, a default, two cases, then the scan and jump references.
        offset = lambda n: n.to_bytes(4, 'little')
        code = offset(keys) + offset(first_target) + offset(41) * 2
        code += b'\xb9' + offset(count) + b'\xbf' + offset(key_offset)
        code += bytes.fromhex('66 8b 46 0e f2 66 af 2e ff 24 8d') + offset(table)
        code += b'\xf1\xc3\xf4' if marked else b'\xc3'
        blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
        blob += record(0x99, b'\x69' + offset(len(code)) + b'\x01\x02\x00')
        blob += record(0x9a, b'\x03')
        blob += record(0xa1, b'\x01' + offset(0) + code)
        blob += record(0x91, b'\x00\x01\x05first' + offset(16) + b'\x00')
        return blob + record(0x9d, b''.join(bytes((0xe4, site, 0x14, 1, 1)) for site in sites))

    def bind(self, blob, *, keys=2, loaded=False):
        return bind_switch_group(blob, base=BASE, loaded=loaded, symbol='first',
                                 prefix_size=16, word_keys=keys, data_targets={}, call_targets={})

    def test_keys_stay_literal_and_both_addresses_relocate(self):
        for loaded in (True, False):
            code, data, refs, calls = self.bind(self.fixture(), loaded=loaded)
            base = BASE if loaded else BASE - 0x10000
            self.assertEqual(code[:4], bytes.fromhex('02 00 00 00'))
            self.assertEqual(refs, {4: base + 16, 8: base + 41, 12: base + 41, 22: base, 37: base + 4})
            self.assertEqual((data, calls), ({}, {}))

    def test_markers_preserve_scan_keys_and_case_targets(self):
        verified = ((1, 4, 12, 4),)
        result = compare(self.fixture(), self.fixture(marked=True), 'first', verified)
        self.assertEqual(result, (26, 1, [(25, 26)], [], 1))
        for change in (dict(keys=3), dict(first_target=41), dict(key_offset=4),
                       dict(count=4), dict(sites=(4, 8, 12, 37))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare(self.fixture(), self.fixture(marked=True, **change), 'first', verified)
        with self.assertRaises(ValueError):
            compare(self.fixture(), self.fixture(marked=True), 'first', ((1, 4, 12),))

    def test_rejects_malformed_key_or_dispatch_layout(self):
        with self.assertRaisesRegex(ValueError, 'key count'):
            self.bind(self.fixture(), keys=1)
        with self.assertRaisesRegex(ValueError, 'fixup in switch keys'):
            self.bind(self.fixture(sites=(0, 4, 8, 12, 22, 37)))
        with self.assertRaisesRegex(ValueError, 'table slots'):
            self.bind(self.fixture(sites=(4, 8, 22, 37)))
        with self.assertRaisesRegex(ValueError, 'table start'):
            self.bind(self.fixture(table=0))
        with self.assertRaisesRegex(ValueError, 'Swapped'):
            self.bind(self.fixture(table=0, key_offset=4))
        with self.assertRaisesRegex(ValueError, 'inside its function'):
            self.bind(self.fixture(first_target=12))


class CompanionBindings(unittest.TestCase):
    def fixture(self):
        offset = lambda n: n.to_bytes(4, 'little')
        code = b'\xc3\x90\x90\x90' + offset(8)
        code += bytes.fromhex('2e ff 24 85') + offset(4) + b'\xc3'
        blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
        blob += record(0x99, b'\x69' + offset(len(code)) + b'\x01\x02\x00')
        blob += record(0x9a, b'\x03')
        blob += record(0xa1, b'\x01' + offset(0) + code)
        blob += record(0x91, b'\x00\x01\x05first' + offset(0) + b'\x00'
                       + b'\x06second' + offset(8) + b'\x00')
        return blob + record(0x9d, bytes.fromhex('e4 04 14 01 01 e4 0c 14 01 01'))

    def test_zero_prefix_companion_needs_no_dispatch(self):
        code, data, refs, calls = bind_switch_groups(
            self.fixture(), base=BASE, loaded=False,
            tables=((0, 0, 4, 'first'), (4, 4, None, 'second')),
            data_targets={}, call_targets={})
        self.assertEqual(code[:4], b'\xc3\x90\x90\x90')
        self.assertEqual(refs, {4: BASE - 0x10000 + 8, 12: BASE - 0x10000 + 4})
        self.assertEqual((data, calls), ({}, {}))

    def test_rejects_empty_companion_extent(self):
        with self.assertRaisesRegex(ValueError, 'extent'):
            bind_switch_groups(self.fixture(), base=BASE, loaded=False,
                tables=((0, 0, 0, 'first'), (4, 4, None, 'second')),
                data_targets={}, call_targets={})
