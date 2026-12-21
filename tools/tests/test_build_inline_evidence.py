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

    def test_early_scan_uses_old_parameter_and_nested_paths(self):
        source = """
#if (LIBVER_BUILDREV < 19960427L)
ceilscan (long x1, long x2, short sectnum)
#else
ceilscan (long x1, long x2, long sectnum)
#endif
{
#if (LIBVER_BUILDREV >= 19960320L)
    later();
#if (LIBVER_BUILDREV < 19961012L)
    later();
#endif
#else
    older();
#endif
}
"""
        self.assertFalse(helpers.calls(source, 'ceilscan'))
        calls = helpers.engine_calls(source, 'ceilscan')
        self.assertEqual((calls['older'], calls['later']), (1, 0))
        for guard in ('19970320L', '19960320', '0'):
            with self.assertRaisesRegex(ValueError, 'Unreviewed'):
                helpers.engine_calls(source.replace('19960320L', guard), 'ceilscan')

    def test_square_root_change_needs_both_operands_and_all_anchors(self):
        from verify_c_leaf import DATA_OFFSETS
        base = 0x1902c0
        table = dict(segment=1, name='_sqrtable', local=True, offset=DATA_OFFSETS['_sqrtable']-base)
        refs = [dict(site=100+offset, definition=table) for offset in (34, 57)]
        row = dict(name='nsqrtasm', fixups=[dict(target='_sqrtable', offset=x) for x in (34, 57)])
        hit = dict(offset=100, local_references=refs)
        segments = (None, dict(cls='BSS', data=range(0x100000)))
        anchors = [(1, DATA_OFFSETS[n]-base, n) for n in ('_walock', '_gotpic', '_globalpicnum', '_fpuasm')]
        helpers.check_local_table(row, hit, (segments, anchors))
        helpers.check_local_table(dict(row, name='ksqrtasm'), hit, (segments, anchors))
        with self.assertRaises(ValueError):
            helpers.check_local_table(dict(row, name='ksqrtasm'), dict(hit, local_references=refs[:1]),
                                      (segments, anchors))
        for subset in (anchors[:-1], anchors + anchors[:1], anchors[:-1]+[(1, 0, '_fpuasm')]):
            with self.assertRaisesRegex(ValueError, 'BSS base'):
                helpers.check_local_table(row, hit, (segments, subset))
        for other in (refs[:1], refs[::-1], [dict(x, definition=dict(table, local=False)) for x in refs],
                      [dict(x, definition=dict(table, offset=table['offset']+1)) for x in refs]):
            with self.assertRaises(ValueError):
                helpers.check_local_table(row, dict(hit, local_references=other), (segments, anchors))

    def test_early_root_sites_require_the_matching_clip_radius(self):
        expr = 'rad = ksqrtasm(gx*gx + gy*gy) + MAXCLIPDIST+walldist + 8;'
        source = 'void clipmove(void)\n{\n    ' + expr + '\n}\n'
        self.assertEqual(helpers.relocated_calls(source, 'getcliplines', 'ksqrtasm'), 1)
        self.assertEqual(helpers.relocated_calls(source, 'getcliplines', 'nsqrtasm'), 0)
        for invalid in (source * 2, source.replace('gx*gx', '0'),
                        source + 'void getcliplines(void)\n{\n    ksqrtasm(1);\n}\n'):
            with self.assertRaisesRegex(ValueError, 'clip radius'):
                helpers.relocated_calls(invalid, 'getcliplines', 'ksqrtasm')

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

    def test_only_the_eight_byte_sign_expansion_is_original_assembly(self):
        doc = json.loads(helpers.LEDGER.read_bytes())
        image = bytearray(helpers.SIGN_START) + bytes.fromhex('01db19c039d81400')
        hit = dict(source=helpers.MOTION_SOURCE, region='CODE', component='Fate',
                   raw_offset=hex(helpers.SIGN_START), bytes=8, object='pvpose.obj',
                   implementation='inline assembly', evidence='source role only')
        for patch_row in (dict(raw_offset=hex(helpers.SIGN_START+1)), dict(bytes=7), dict(bytes=14),
                          dict(object='pvert.obj'), dict(component='Build'), dict(region='DATA'),
                          dict(evidence='other'), dict(implementation='compiler instructions')):
            row = dict(hit, **patch_row)
            helpers.motion_evidence([row], image, doc)
            self.assertNotIn('historical_assembly', row)
        helpers.motion_evidence([hit, hit.copy()], image, doc)
        helpers.motion_evidence([hit], image[:-1], doc)
        helpers.motion_evidence([hit], image, dict(doc, pins={}))
        with patch.object(helpers, 'calls', return_value=Counter(ksgn=2)):
            helpers.motion_evidence([hit], image, doc)
        self.assertNotIn('historical_assembly', hit)
        helpers.motion_evidence([hit], image, doc)
        self.assertEqual(hit['historical_helper'], 'ksgn')
        self.assertEqual(next_step(hit), 'preserve original assembly')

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
        self.assertEqual((len(doc['helpers']), len(sites), sum(sites)), (67, 498, 8413))
        counts = {k: len(v) for k, v in doc['helpers']['krecipasm']['sites'].items()}
        self.assertEqual(counts, {'grouscan': 5, 'drawsprite': 3, 'krecip': 1})
        for name, size, count in (('setgotpic', 44, 10), ('nsqrtasm', 66, 8),
                                  ('ksqrtasm', 47, 9), ('krecipasm', 55, 9)):
            row = doc['helpers'][name]
            self.assertEqual((row['bytes'], sum(map(len, row['sites'].values()))), (size, count))
        for symbol in ('ceilscan', 'florscan'):
            sizes = [e['bytes'] for e in doc['helpers'].values() for _ in e['sites'].get(symbol, ())]
            self.assertEqual((len(sizes), sum(sizes)), (9, 188))
        for name, size, count in (('chainblit', 74, 4), ('limitrate', 14, 3), ('redblueblit', 24, 1)):
            row = doc['helpers'][name]
            self.assertEqual((row['bytes'], len(row['sites']['nextpage'])), (size, count))
        self.assertEqual(sites.count(61), 20)
