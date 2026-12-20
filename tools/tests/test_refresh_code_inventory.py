"""A regrouped unit must keep the new object digest across its placements."""
from copy import deepcopy
from unittest import TestCase

from refresh_code_inventory import preserve_object_hashes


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
