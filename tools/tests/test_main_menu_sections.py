"""Exercise whole-menu CODE, switch relocations and the shared tail transfer."""
import unittest

from bind_main_menu import BASE, DATA, FUNCTIONS, SHARED_RETURN, SIZE, verify_dispatch
from bind_melee_group import bind_switch_group
from test_match_objects import record


def object_fixture(*, mutate=None, missing=None, public_offset=32, size=SIZE):
    """Use synthetic case offsets and fields, independent of the real instruction stream."""
    names = ('_game_in_progress', 'nextpage_')
    code = bytearray(size)
    fields = bytearray()

    def field(site, relative, external, value=0):
        code[site:site+4] = value.to_bytes(4, 'little')
        if site != missing:
            fields.extend(((0xa4 if relative else 0xe4) | (site >> 8), site & 255,
                           0x16 if external else 0x14, 1, names.index(external) + 1 if external else 1))

    for i, case in enumerate((0, 1, 2, 3, 4, 5, 5, 6)):
        field(i*4, False, None, 96 + 8*case)
    field(40, False, None)
    for i in range(29):
        field(160 + 4*i, False, names[0])
    for i in range(17):
        site = 300 + 5*i
        code[site-1] = 0xe8
        field(site, True, names[1])
    code[-5] = 0xe9
    code[-4:] = (SHARED_RETURN - BASE - size).to_bytes(4, 'little', signed=True)
    if mutate:
        mutate(code)
    blob = record(0x96, b'\x05_TEXT\x04CODE\x04FLAT')
    blob += record(0x99, b'\x69' + len(code).to_bytes(4, 'little') + b'\x01\x02\x00')
    blob += record(0x9a, b'\x03')
    blob += record(0x8c, b''.join(bytes([len(n)]) + n.encode() + b'\x00' for n in names))
    blob += record(0xa1, b'\x01' + bytes(4) + code)
    name = b'dispatch_main_menu_'
    blob += record(0x91, b'\x00\x01' + bytes([len(name)]) + name + public_offset.to_bytes(4, 'little') + b'\0')
    return blob + record(0x9d, fields)


def bind(blob, loaded=False, base=BASE):
    # A minimal dispatch public isolates table and branch mutations. Its
    # shared tail carries a resolved displacement, without an external.
    result = bind_switch_group(blob, base=base, loaded=loaded, symbol='dispatch_main_menu_',
                               prefix_size=32, data_targets=DATA, call_targets=FUNCTIONS)
    verify_dispatch(*result, base)
    return result


class MainMenu(unittest.TestCase):
    def test_whole_group_and_shared_return(self):
        code, data, refs, calls = bind(object_fixture())
        self.assertEqual((len(code), len(data), len(refs), len(calls)), (541, 29, 9, 17))
        self.assertEqual(refs[20], refs[24])
        self.assertEqual(refs[40], BASE - 0x10000)
        self.assertEqual(data[160], DATA['_game_in_progress'])
        self.assertNotIn(SIZE-4, calls)
        self.assertEqual(int.from_bytes(code[-4:], 'little', signed=True), SHARED_RETURN - BASE - SIZE)

    def test_loaded_object_bases(self):
        obj = object_fixture()
        code, data, refs, calls = bind(obj)
        loaded, ld, lr, lc = bind(obj, loaded=True)
        self.assertEqual(ld, {k: v+0x80000 for k, v in data.items()})
        self.assertEqual(lr, {k: v+0x10000 for k, v in refs.items()})
        self.assertEqual(lc, calls)
        for site in calls:
            self.assertEqual(loaded[site:site+4], code[site:site+4])

    def test_rebased_table_keeps_relative_case_labels(self):
        _, data, refs, calls = bind(object_fixture(), base=BASE + 128)
        self.assertEqual(refs[0], BASE - 0x10000 + 128 + 96)
        self.assertEqual(refs[40], BASE - 0x10000 + 128)
        self.assertEqual(data[160], DATA['_game_in_progress'])
        self.assertEqual(calls[300], FUNCTIONS['nextpage_'])

    def test_rejects_removed_fixups(self):
        for site in (0, 24, 40, 160, 300):
            with self.subTest(site=site), self.assertRaises(ValueError):
                bind(object_fixture(missing=site))

    def test_rejects_entry_or_extent_change(self):
        for kwargs in ({'public_offset': 33}, {'size': SIZE-1}, {'size': SIZE+1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                bind(object_fixture(**kwargs))

    def test_rejects_split_resume_case_or_merged_actions(self):
        for site, value in ((24, 201), (0, 104)):
            with self.subTest(site=site), self.assertRaisesRegex(ValueError, 'resume'):
                bind(object_fixture(mutate=lambda code: code.__setitem__(site, value)))

    def test_rejects_dispatch_into_the_table(self):
        with self.assertRaisesRegex(ValueError, 'inside'):
            bind(object_fixture(mutate=lambda code: code.__setitem__(0, 20)))

    def test_rejects_wrong_dispatch_base(self):
        with self.assertRaisesRegex(ValueError, 'table start'):
            bind(object_fixture(mutate=lambda code: code.__setitem__(40, 4)))

    def test_rejects_call_instead_of_shared_return(self):
        with self.assertRaisesRegex(ValueError, 'shared return'):
            bind(object_fixture(mutate=lambda code: code.__setitem__(-5, 0xe8)))

    def test_rejects_branches_into_the_middle_of_a_function(self):
        with self.assertRaisesRegex(ValueError, 'function entry'):
            bind(object_fixture(mutate=lambda code: code.__setitem__(300, 1)))
        with self.assertRaisesRegex(ValueError, 'shared return destination'):
            bind(object_fixture(mutate=lambda code: code.__setitem__(-4, 1)))

    def test_rejects_jump_instead_of_call(self):
        with self.assertRaisesRegex(ValueError, 'call'):
            bind(object_fixture(mutate=lambda code: code.__setitem__(299, 0xe9)))
