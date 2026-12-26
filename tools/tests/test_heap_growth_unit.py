"""Verify the complete heap member, retained C and inline DOS service boundaries."""
import unittest

import component_inventory as audit
import heap_growth_unit as heap
from report_watcom_markers import placed_measurement
from verify_c_leaf import (CONTROL_LEAVES, FUNCTION_ADDRESSES, GROWNEAR_NATIVE, LEAVES,
                           LEAF_CODE_SLICES, RUNTIME_OBJECTS)
from verify_c_suite import OBJECT_NAMES


class HeapGrowth(unittest.TestCase):
    def test_full_object_and_prior_transfers_partition_the_member(self):
        for name, offset in heap.LAYOUT:
            self.assertEqual(FUNCTION_ADDRESSES[name], heap.ENTRY + offset)
            self.assertEqual(RUNTIME_OBJECTS[name], heap.DIGEST)
        placed = {s for s, (raw, _) in LEAVES.items() if heap.RAW <= raw < heap.RAW + heap.SIZE}
        self.assertEqual(placed, set(GROWNEAR_NATIVE) | {s for s, *_ in heap.RETAIN})
        cursor = heap.RAW
        for raw, n in sorted(LEAVES[s] for s in placed):
            self.assertEqual(raw, cursor)
            cursor += n
        self.assertEqual(cursor, heap.RAW + heap.SIZE)
        self.assertEqual({OBJECT_NAMES[s] for s in GROWNEAR_NATIVE}, {'grownear'})
        self.assertEqual(sum(LEAVES[s][1] for s in GROWNEAR_NATIVE), 1378)
        for symbol, off, n, old in heap.RETAIN:
            self.assertEqual(LEAVES[symbol], (heap.RAW + off, n))
            raw, size = CONTROL_LEAVES[old]
            start = heap.RAW + off - raw
            self.assertEqual(LEAF_CODE_SLICES[symbol], (old, start, start + n, size))
            self.assertEqual(OBJECT_NAMES[symbol], OBJECT_NAMES[old])

    def test_resize_cuts_only_at_checked_instruction_boundaries(self):
        # DPMI resize spans 0x109..0x12b in the full object. The earlier
        # compiler owns the transfers on both sides of the seven-byte core.
        spans = [(108, 142)]
        measured = (259, 34, spans, [], 1)
        control = ('grownear_114_', 7, measured, spans)
        bounds = {108, 119, 126, 142}
        self.assertEqual(placed_measurement(*control, instruction_boundaries=bounds),
                         (7, 7, [(0, 7)], [], 1))
        for missing in bounds:
            with self.assertRaisesRegex(ValueError, 'instruction boundaries'):
                placed_measurement(*control, instruction_boundaries=bounds - {missing})
        with self.assertRaisesRegex(ValueError, 'crosses'):
            placed_measurement(*control)

    def test_only_measured_inline_parts_of_the_verified_member_are_preserved(self):
        claims = {(heap.RAW, heap.RAW + heap.SIZE): [('crt/3', 'Watcom runtime and C library', 'grownear')]}
        ranges = {}
        for s in GROWNEAR_NATIVE:
            raw, size = LEAVES[s]
            record = dict(symbol=s, object='grownear.obj', raw_offset=raw, bytes=size)
            for a, b, kind in audit.instructions(record, None):
                part = dict(record, region='CODE', implementation=kind, raw_offset=raw + a, bytes=b - a)
                row, = audit.split_regions([part], claims)
                if kind == 'inline assembly':
                    ranges[raw + a - heap.RAW, raw + b - heap.RAW] = row['historical_helper']
                else:
                    self.assertNotIn('historical_assembly', row)
        self.assertEqual(ranges, heap.SERVICES)
        self.assertEqual(sum(b - a for a, b in ranges), 82)
        service = dict(object='grownear.obj', region='CODE', implementation='inline assembly',
                       raw_offset=heap.RAW + 0x84, bytes=2)
        for change in (dict(raw_offset=heap.RAW + 0x83), dict(bytes=3),
                       dict(implementation='compiler instructions'), dict(object='wrong.obj')):
            row, = audit.split_regions([dict(service, **change)], claims)
            self.assertNotIn('historical_assembly', row)

    def test_break_member_retains_the_original_transfer_only(self):
        placements = {}
        for name in ('sbrk_prefix_', 'sbrk_dpmi_allocation_slice_', 'sbrk_suffix_', '__brk_'):
            raw, n = LEAVES[name]
            placements[raw - heap.BREAK_RAW] = (n, OBJECT_NAMES[name])
        self.assertEqual(placements, {0: (69, 'sbrk386'), 69: (29, 'heapall'),
                                      98: (93, 'sbrk386'), 191: (194, 'sbrk386')})
        self.assertEqual(FUNCTION_ADDRESSES['__brk_'], FUNCTION_ADDRESSES['sbrk_'] + 191)
        self.assertEqual(RUNTIME_OBJECTS['sbrk_'], RUNTIME_OBJECTS['__brk_'])
        self.assertEqual(LEAF_CODE_SLICES['sbrk_dpmi_allocation_slice_'],
                         ('allocate_dpmi_heap_', 20, 49, 49))

    def test_break_services_require_the_correct_assembly_owner(self):
        start, end = heap.BREAK_RAW, heap.BREAK_RAW + heap.BREAK_SIZE
        claims = {(start, end): [('crt/308', 'Watcom runtime and C library', 'sbrk386')]}
        measured = {}
        for name in ('sbrk_prefix_', 'sbrk_dpmi_allocation_slice_', 'sbrk_suffix_', '__brk_'):
            raw, n = LEAVES[name]
            part = dict(symbol=name, raw_offset=raw, bytes=n, object=OBJECT_NAMES[name] + '.obj')
            for a, b, kind in audit.instructions(part, None):
                x = dict(part, implementation=kind, raw_offset=raw + a, bytes=b - a, region='CODE')
                row, = audit.split_regions([x], claims)
                if kind == 'inline assembly':
                    measured[raw + a - start, raw + b - start] = row['historical_helper']
                    for change in (dict(object='wrong.obj'), dict(bytes=b - a + 1),
                                   dict(implementation='compiler instructions')):
                        altered, = audit.split_regions([dict(x, **change)], claims)
                        self.assertNotIn('historical_helper', altered)
                else:
                    self.assertNotIn('historical_helper', row)
        self.assertEqual(measured, heap.BREAK_SERVICES)
        self.assertEqual(sum(b - a for a, b in measured), 59)
        self.assertIsNone(heap.service_owner('sbrk386.obj', 'crt/308', 'sbrk386', start, end,
                                             start + 0x4b, start + 0x52))
