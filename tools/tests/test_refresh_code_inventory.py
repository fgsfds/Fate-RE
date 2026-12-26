"""A regrouped unit must keep the new object digest across its placements."""
from copy import deepcopy
from unittest import TestCase

from refresh_code_inventory import preserve_object_hashes, refresh_initialized


class ObjectProvenance(TestCase):
    def test_regrouping_and_table_changes_refresh_the_whole_unit(self):
        def row(owner, site):
            return dict(object=owner, raw_offset=site, sha256='bytes', object_sha256='old')

        old = dict(spans=[row('first', '0'), row('other', '4')],
                   non_routine_code_spans=[row('first', '8')])
        for change in ('none', 'add', 'table', 'merge', 'symbol'):
            with self.subTest(change=change):
                new = deepcopy(old)
                spans = new['spans']
                if change == 'add':
                    spans.append(row('first', '12'))
                if change == 'merge':
                    spans[1]['object'] = 'first'
                if change == 'table':
                    new['non_routine_code_spans'][0]['sha256'] = 'changed'
                if change == 'symbol':
                    spans[0]['symbol'] = 'new_name'
                for item in spans + new['non_routine_code_spans']:
                    item['object_sha256'] = 'new'
                preserve_object_hashes(new, old)
                for item in spans + new['non_routine_code_spans']:
                    changed = item['object'] == 'first' and change != 'none'
                    self.assertEqual(item['object_sha256'], 'new' if changed else 'old')


class InitializedProviders(TestCase):
    def setUp(self):
        self.old = dict(initialized_data_bytes=16, target_sha256='pinned', spans=[
            dict(raw_offset='0x0', bytes=4, binary='messages.bin', le_targets=1),
            dict(raw_offset='0x4', bytes=4, binary='more.bin'),
            dict(raw_offset='0x10', bytes=8, object='same.obj', object_sha256='old',
                 object_content_sha256='stable')])
        self.new = deepcopy(self.old)
        self.new['spans'][:2] = [dict(raw_offset='0x0', bytes=8, object='merged.obj',
                                      object_sha256='new', object_content_sha256='changed', le_targets=1)]
        self.new['spans'][1]['object_sha256'] = 'new'

    def test_regrouping_keeps_only_unchanged_object_hashes(self):
        refresh_initialized(self.new, self.old)
        merged, unchanged = self.new['spans']
        self.assertEqual((merged['object_sha256'], unchanged['object_sha256']), ('new', 'old'))
        unchanged.update(object_sha256='new', object_content_sha256='changed')
        refresh_initialized(self.new, self.old)
        self.assertEqual(unchanged['object_sha256'], 'new')

    def test_changed_range_hole_overlap_size_or_relocations_fail(self):
        for field, value in (('raw_offset', '0x1'), ('raw_offset', '0x9'), ('bytes', 7),
                             ('bytes', 0), ('le_targets', 2)):
            with self.subTest(field=field, value=value):
                report = deepcopy(self.new)
                report['spans'][0][field] = value
                with self.assertRaisesRegex(ValueError, 'initialized DATA|Initialized DATA'):
                    refresh_initialized(report, self.old)
        self.new['target_sha256'] = 'other'
        with self.assertRaises(ValueError):
            refresh_initialized(self.new, self.old)
