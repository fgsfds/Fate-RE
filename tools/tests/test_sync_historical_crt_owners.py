"""Ownership synchronization preserves only previously selected assembly."""
from unittest import TestCase

from historical_crt import RAW_BIAS
from sync_historical_crt_owners import sync_owners


class SyncHistoricalOwners(TestCase):
    def test_trims_without_expanding_or_mutating(self):
        rows = [dict(name='test', address=0, size=12, slices=[[2, 8]], owners=[])]
        assembly = [dict(raw_offset=hex(RAW_BIAS), bytes=4),
                    dict(raw_offset=hex(RAW_BIAS + 7), bytes=5)]
        result = sync_owners(rows, assembly)
        self.assertEqual(result[0]['slices'], [[2, 2], [7, 3]])
        self.assertEqual(rows[0]['slices'], [[2, 8]])
        self.assertEqual(rows[0]['owners'], [])
        self.assertEqual(sync_owners(result, assembly), result)

    def test_rejects_overlaps_and_empty_selections(self):
        rows = [dict(name='test', address=0, size=4)]
        with self.assertRaises(ValueError):
            sync_owners(rows, [dict(raw_offset=hex(RAW_BIAS), bytes=3),
                               dict(raw_offset=hex(RAW_BIAS + 2), bytes=2)])
        with self.assertRaises(ValueError):
            sync_owners(rows, [])
