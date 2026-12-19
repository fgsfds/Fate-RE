import unittest

import historical_vendor as vendor
from research_historical_vendor import positions, generate_vendor


class HistoricalVendorTests(unittest.TestCase):
    def test_all_vendor_owners_follow_current_assembly(self):
        from build_object_images import read_inventory
        from sync_historical_crt_owners import sync_owners
        assembly = read_inventory('matching-assembly')
        for kind in vendor.PACKAGES:
            with self.subTest(kind=kind):
                rows = vendor.inventory(kind)
                self.assertEqual(sync_owners(rows, assembly), rows)

    def test_pins_and_disjoint_ownership(self):
        from historical_crt import inventory as crt_inventory
        used = positions(crt_inventory())
        for kind, expected in [('graphics', 2250), ('math', 593)]:
            rows = vendor.inventory(kind)
            selected = positions(rows)
            self.assertEqual(len(selected), expected)
            self.assertFalse(used & selected)
            self.assertEqual(vendor.report(kind)['source_credit_bytes'], 0)
            used.update(selected)

    def test_reject_unpinned_inputs(self):
        for kind in vendor.PACKAGES:
            with self.assertRaisesRegex(ValueError, 'hash'):
                vendor.bind_members(kind, b'not a library')
            with self.assertRaisesRegex(ValueError, 'Unexpected reference'):
                generate_vendor(kind, b'bad', b'bad', {})

    def test_unknown_inventory(self):
        with self.assertRaises(ValueError):
            vendor.inventory('unknown')


if __name__ == '__main__':
    unittest.main()
