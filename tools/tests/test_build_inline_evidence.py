"""Guard physical byte ownership when adding historical helper evidence."""
from collections import Counter
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build_inline_evidence as helpers
from component_inventory import check_cover, next_step


class HistoricalHelpers(unittest.TestCase):
    def test_longest_match_wins_without_crossing_symbols_or_fixups(self):
        signatures = {'prefix': b'abcdef', 'long': b'abcdefgh', 'tiny': b'abc'}
        code = b'abcdefgh' * 3 + b'abcdef'
        publics = [(1, 0, 'first_'), (1, 12, 'second_'), (1, 24, 'last_')]
        fixup = SimpleNamespace(segment=1, offset=18, width=4)
        self.assertEqual(helpers.match_sites(signatures, code, publics, [fixup]),
                         {('first', 'long'): [0], ('last', 'prefix'): [24]})

    def test_count_calls_in_one_definition_and_ignore_comments(self):
        source = ('void draw(int n);\nvoid redraw(int n)\n{\n   fill();\n}\n'
                  'void draw(int n)\n{\n    fill(); /* fill(); */\n    fill(); // fill();\n}\n')
        self.assertEqual(helpers.calls(source, 'draw')['fill'], 2)
        self.assertFalse(helpers.calls(source * 2, 'draw'))
        self.assertFalse(helpers.calls(source, 'absent'))

    def test_measure_only_assembly_inside_helper(self):
        def span(off, n, kind='inline assembly'):
            return dict(raw_offset=hex(off), bytes=n, region='CODE', component='Build engine',
                        implementation=kind, evidence='OMF comparison', source='engine.c',
                        alternatives=['engine/engine.obj'])

        rows = [span(0, 7), span(7, 3, 'compiler instructions'), span(10, 5, 'standalone assembly')]
        sites = [(3, 5, 'a', 'proc'), (5, 13, 'b', 'proc')]
        output = list(helpers.partition(rows, sites))
        check_cover(output, 0, 15)
        self.assertEqual([(row['bytes'], row.get('historical_helper')) for row in output],
                         [(3, None), (2, 'a'), (2, 'b'), (3, None), (3, 'b'), (2, None)])
        self.assertEqual([next_step(r) for r in output].count('preserve original assembly'), 3)
        self.assertEqual(output[3], rows[1])
        for group in (rows, output):
            total = Counter()
            for row in group:
                total[row['implementation']] += row['bytes']
            self.assertEqual(total, {'inline assembly': 7, 'compiler instructions': 3, 'standalone assembly': 5})
        for change in (dict(alternatives=[]), dict(evidence='source role only'), dict(region='DATA'),
                       dict(alternatives=['engine/engine.obj', 'other/engine.obj'])):
            with self.assertRaisesRegex(ValueError, 'provider'):
                list(helpers.partition([dict(rows[0], **change)], sites))

    def test_reject_stale_ledger_bytes_and_wrong_member(self):
        image = b'12345678'
        member = dict(member='engine.obj', package='engine', member_sha256=helpers.ENGINE,
                      status='candidate', address=hex(-0x25600), size=len(image))
        evidence = dict(members=[member])
        entry = dict(bytes=6, sha256=helpers.digest(image[1:7]), sites={'proc': ['0x1']})
        doc = dict(pins=helpers.PINS, helpers={'fill': entry})
        with patch.multiple(helpers, RAW=0, SIZE=len(image)):
            self.assertEqual(helpers.ranges(image, evidence, doc), [(1, 7, 'fill', 'proc')])
            for bad in (dict(pins={}), dict(helpers={'fill': entry, 'copy': entry}),
                        dict(helpers={'fill': dict(entry, sites={'proc': ['0x3']})})):
                with self.assertRaises(ValueError):
                    helpers.ranges(image, evidence, dict(doc, **bad))
            with self.assertRaisesRegex(ValueError, 'Unverified'):
                helpers.ranges(image[::-1], evidence, doc)
            with self.assertRaisesRegex(ValueError, 'provenance'):
                helpers.ranges(image, dict(members=[dict(member, member_sha256='0' * 64)]), doc)

    def test_map_calls_need_the_complete_source_order_and_expansions(self):
        self.assertEqual(Counter(helpers.OVERLAY), {'mulscale16': 15, 'dmulscale16': 26})
        source = (helpers.ROOT / helpers.OVERLAY_SOURCE).read_text(encoding='ascii')
        self.assertEqual(helpers.overlay_calls(source, 'draw_map_overlays'), helpers.OVERLAY)
        bodies = {helpers.SINGLE: b'a' * 6, helpers.DOUBLE: b'b' * 15}
        doc = dict(pins=helpers.PINS, helpers={name: dict(bytes=len(b), sha256=helpers.digest(b))
                                              for name, b in bodies.items()})
        image = bytearray(helpers.OVERLAY_START)
        raw = []
        for name in helpers.OVERLAY:
            raw.append(dict(source=helpers.OVERLAY_SOURCE, region='CODE', component='Fate',
                            implementation='inline assembly', evidence='source role only',
                            bytes=len(bodies[name]), raw_offset=hex(len(image))))
            image.extend(bodies[name])
        for change in (raw[:-1], raw[:1] + raw[2:3] + raw[1:2] + raw[3:],
                       [dict(raw[0], component='Build engine'), *raw[1:]],
                       [dict(raw[0], implementation='compiler instructions'), *raw[1:]]):
            helpers.overlay_evidence(change, image, doc)
            self.assertFalse(any('historical_helper' in row for row in change))
        image[-1] ^= 1
        helpers.overlay_evidence(raw, image, doc)
        self.assertFalse(any('historical_helper' in row for row in raw))
        image[-1] ^= 1
        helpers.overlay_evidence(raw, image, doc)
        self.assertEqual(sum(r['bytes'] for r in raw), 480)
        self.assertTrue(all(next_step(r) == 'preserve original assembly' and
                            r['implementation'] == 'inline assembly' for r in raw))

    def test_editor_helpers_require_complete_implementations(self):
        doc = json.loads(helpers.LEDGER.read_bytes())
        sites = doc['helpers']
        self.assertEqual(len(sites['drawpixel16']['sites']['draw2dscreen']), 32)
        self.assertEqual(len(sites['drawpixel16']['sites']['drawline16']), 2)
        self.assertEqual(len(sites['vlin16first']['sites']['draw2dgrid']), 2)
        self.assertEqual(len(sites['fillscreen16']['sites']['clear2dscreen']), 1)
        for (name, function), (_, count) in helpers.REVIEWED_COUNTS.items():
            self.assertEqual(len(sites[name]['sites'][function]), count)
        self.assertNotIn('swapshort', sites)
        self.assertNotIn('swaplong', sites)

    def test_reviewed_expansions(self):
        doc = json.loads(helpers.LEDGER.read_bytes())
        self.assertEqual(doc['pins'], helpers.PINS)
        sites = [e['bytes'] for e in doc['helpers'].values() for group in e['sites'].values() for _ in group]
        self.assertEqual((len(doc['helpers']), len(sites), sum(sites)), (54, 404, 5604))
        self.assertEqual(sites.count(61), 20)
