"""Guard physical byte ownership when adding historical helper evidence."""
from collections import Counter
import json
import re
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

    def test_square_root_prefix_cannot_be_a_second_absolute_value(self):
        absolute = bytes.fromhex('85c07902f7d8')
        code = absolute + b'\x0f\xbd\xc8' + absolute
        longer = {'ksqrtasm': dict(bytes=9, sites={'hitscan': ['0x0']})}
        result = helpers.match_sites({'klabs': absolute}, code, [(1, 0, 'hitscan_')], [], longer)
        self.assertEqual(result, {('hitscan', 'klabs'): [9]})
        ledger = json.loads(helpers.LEDGER.read_bytes())['helpers']
        short = ledger['klabs']['sites']['hitscan']
        roots = ledger['ksqrtasm']['sites']['hitscan']
        self.assertEqual((len(short), len(roots)), (30, 2))
        self.assertTrue(set(short).isdisjoint(roots))

    def test_shared_copy_requires_a_real_branch_and_fallthrough(self):
        entry = 0xa16
        sites = [entry + off for off in (0x114, 0x160, 0x1bc, 0x219, 0x28b, 0x2d3, 0x3e3, 0x478)]
        body = bytearray(entry + 1356)
        branch = entry + 0x3cb
        body[branch:branch+5] = b'\xe9\xa8\x00\x00\x00'
        body[sites[-1]-2:sites[-1]] = b'\x01\xc6'
        helpers.check_banked_copies(body, sites)
        for change in (branch, branch + 1, sites[-1] - 1):
            bad = body.copy()
            bad[change] ^= 1
            with self.assertRaisesRegex(ValueError, 'shared banked copy'):
                helpers.check_banked_copies(bad, sites)
        with self.assertRaisesRegex(ValueError, 'shared banked copy'):
            helpers.check_banked_copies(body, sites[1:])

    def test_presenter_expands_five_spans_and_four_direct_copies(self):
        source = (helpers.ROOT / 'src/engine/present_regions.c').read_text(encoding='ascii')
        macro, = re.findall(r'^#define COPY_SPAN\(row, end\) (.*)$', source.replace('\\\n', ' '), re.M)
        self.assertEqual(helpers.body_calls(macro).count('copy_screen_bytes'), 1)
        order = [fn for fn in helpers.call_order(source, 'present_regions')
                 if fn in ('COPY_SPAN', 'copy_screen_bytes', 'wait_horizontal_blank')]
        self.assertEqual(order, ['COPY_SPAN'] * 5 + ['copy_screen_bytes'] * 4 + ['wait_horizontal_blank'] * 2)
        doc = json.loads(helpers.LEDGER.read_bytes())['helpers']
        self.assertEqual(len(doc['copybufbyte']['sites']['setvisualpage']), 8)
        self.assertEqual(len(doc['qlimitrate']['sites']['setvisualpage']), 2)
        restore = doc['restoresegs']['sites']
        self.assertEqual({fn: len(v) for fn, v in restore.items()},
                         {'DPMI_int86': 1, 'DPMI_int86x': 2, 'VBE_callESDI': 1, 'GetPtrToLFB': 5})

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

    def test_choose_only_one_early_drawing_path(self):
        src = """
void drawsprite(void)
{
#ifdef SUPERBUILD
    special();
#elif (LIBVER_BUILDREV < 19960427L)
#if (LIBVER_BUILDREV >= 19960320L)
    later();
#else
    scale();
#endif
#elif (LIBVER_BUILDREV < 19961006L)
    later();
#else
    fallback();
#endif
}
"""
        got = helpers.engine_calls(src, 'drawsprite')
        self.assertEqual(got, {'drawsprite': 1, 'scale': 1})
        for bad in (src * 2, src.replace('19960427L', '19960321L'),
                    src.replace('#endif', '', 1), src.replace('#else', '#else\n#else', 1),
                    src.replace('SUPERBUILD', 'OTHER'), src.replace('#ifdef SUPERBUILD', '#else')):
            with self.assertRaises(ValueError):
                helpers.engine_calls(bad, 'drawsprite')

    def test_engine_helpers_need_one_complete_pragma(self):
        probe = '#pragma aux getclipmask =\\\n' + '    "adc eax, eax",\\\n' * 3
        self.assertEqual(helpers.engine_pragma(probe, 'getclipmask'), probe.rstrip('\\\n'))
        for bad in ('', probe * 2, probe.replace('adc', 'add', 1)):
            with self.assertRaises(ValueError):
                helpers.engine_pragma(bad, 'getclipmask')

    def test_early_mode_and_angle_split(self):
        source = """#if (LIBVER_BUILDREV >= 19961006L)
setgamemode(char davidoption, long daxdim, long daydim)
#else
setgamemode()
#endif
{
#if (LIBVER_BUILDREV < 19960301L)
    return;
#else
    return(0);
#endif
    getkensmessagecrc();
}
"""
        self.assertEqual(helpers.engine_calls(source, 'setgamemode')['getkensmessagecrc'], 1)
        with self.assertRaises(ValueError):
            helpers.engine_calls(source.replace('19960301', '19960401'), 'setgamemode')
        angle = """mulscale16();
if ((xdimen != oxdimen) || (viewingrange != oviewingrange))
{
    xinc = mulscale32(viewingrange*320,xdimenrecip);
    mulscale16();
    radarang2[i] = (short)(((long)radarang[k]+j)>>6);
}
mulscale16();
"""
        self.assertEqual(helpers.engine_calls(angle, 'makeradarang')['mulscale16'], 1)
        with self.assertRaises(ValueError):
            helpers.engine_calls(angle.replace('320', '640'), 'makeradarang')

    def test_revision_witnesses_require_both_sources_and_every_public_offset(self):
        groups = helpers.DRAW_SITES
        publics = [(1, 0x4000*i, sym + '_') for i, sym in enumerate(groups)]
        counts, sites = {}, {}
        for _, start, name in publics:
            sym = name[:-1]
            counts[sym] = {}
            for key, (early, _, offsets) in groups[sym][1].items():
                counts[sym][key] = early
                sites[sym, key] = [start+i for i in offsets]
        verify = helpers.check_draw_sites
        self.assertEqual(verify(publics, counts, sites), set(sites))
        pair = ('dorotatesprite', 'scale')
        for seq in ([], sites[pair][1:], sites[pair][::-1], [v+1 for v in sites[pair]]):
            with self.assertRaisesRegex(ValueError, 'layout'):
                verify(publics, counts, {**sites, pair: seq})
        with self.assertRaisesRegex(ValueError, 'layout'):
            verify(publics[1:], counts, sites)
        with patch.object(helpers, 'calls', return_value=Counter()), self.assertRaisesRegex(ValueError, 'layout'):
            verify(publics, counts, sites)
        counts['drawsprite']['mulscale16'] -= 1
        with self.assertRaisesRegex(ValueError, 'layout'):
            verify(publics, counts, sites)

    def test_three_byte_row_helper_requires_the_argument_shift_and_count(self):
        source = 'void line(void)\n{\n p = (mul5(200 + yp1) << 7) + x;\n}\n'
        helpers.check_row_offsets(source, 'line', '200+yp1', 1)
        for text in [source.replace('200', '100'), source.replace('<< 7', '<< 6'),
                     source.replace('p =', 'mul5(x); p ='), source.replace('p =', '// p =')]:
            with self.assertRaisesRegex(ValueError, 'row calculation'):
                helpers.check_row_offsets(text, 'line', '200+yp1', 1)

    def test_short_arithmetic_needs_the_exact_witness_and_instruction_edges(self):
        scale = bytes.fromhex('f7ebf7f9')
        pair = [(1, 0, 'proc_')]
        # A byte match inside mov eax, imm32 has neither required boundary.
        body = b'\xb8' + scale + scale
        self.assertFalse(helpers.match_sites({'other': scale}, body, pair, []))
        self.assertFalse(helpers.match_sites({'scale': scale[::-1]}, body[::-1], pair, []))
        self.assertEqual(helpers.match_sites({'scale': scale}, body, pair, []),
                         {('proc', 'scale'): [1, 5]})
        def check(offset, code=body, symbols=pair):
            helpers.check_boundaries(code, symbols, {'scale': dict(bytes=4, sites={'proc': [hex(offset)]})})
        check(5)
        for pos in (0, 1, 6):
            with self.assertRaisesRegex(ValueError, 'Partial'):
                check(pos)
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            check(5, body + b'\x0f')
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            check(5, symbols=pair + [(1, 5, 'proc_')])

    def test_column_text_requires_both_local_returns_and_each_omf_field(self):
        code = bytearray(7428)
        code[3076:3082] = bytes.fromhex('5d5f5ec20800')
        for end in (6909, 7428):
            code[end-5:end] = b'\xe9' + (3076-end).to_bytes(4, 'little', signed=True)
        refs, pubs = [], []
        pos = 0
        for name, (_, size, count, _) in helpers.COLUMN_TEXT.items():
            pubs.append((1, pos, name + '_'))
            for i in range(count):
                refs.append(SimpleNamespace(segment=1, offset=pos+i*4, width=4, relative=False,
                                            location=9, frame=(1, 2), target=(2, 1), displacement=0))
            pos += size

        def verify():
            return helpers.column_signature((({}, {'data': code}), pubs, (None, '_font'), {2}, refs))

        result = verify()
        self.assertEqual(sum(len(fields) for _, fields in result.values()), 429)
        for at in (3076, 6904, 6905, 7424):
            code[at] ^= 1
            with self.assertRaisesRegex(ValueError, 'wallscan'):
                verify()
            code[at] ^= 1
        for field, bad in [('offset', 4), ('frame', (1, 1)), ('target', (1, 1)), ('width', 2)]:
            previous = getattr(refs[0], field)
            setattr(refs[0], field, bad)
            with self.assertRaisesRegex(ValueError, 'column text|Column text'):
                verify()
            setattr(refs[0], field, previous)
        refs.pop()
        with self.assertRaisesRegex(ValueError, 'reference count'):
            verify()

    def test_planar_text_requires_the_exact_hardware_sites(self):
        check = helpers.column_inline_sites
        raw = helpers.RAW + 0x12622
        sites = check('printext16', raw, 690)
        self.assertEqual(len(sites), 49)
        self.assertTrue({24, 30, 240, 241, 681} <= sites)
        for change in [('printext16', raw, 691), ('printext16', raw+1, 690), ('other', raw, 690)]:
            with self.assertRaises(ValueError):
                check(*change)
        reads = json.loads(helpers.LEDGER.read_bytes())['helpers']['readpixel']['sites']
        reads['printext16'].pop()
        with self.assertRaisesRegex(ValueError, 'VGA'):
            helpers.vga_sites('readpixel', reads)

    def test_rotation_requires_both_publics_and_all_ordered_external_fields(self):
        def verify(historical=False, *, name=None, drop=False, swap=False, frame=(1, 2)):
            start = helpers.ROTATE if historical else 0
            end = start + 8116
            publics = [(1, start, 'rotatesprite_'), (1, start + 555, 'dorotatesprite_')]
            if historical:
                publics.append((1, end, 'clippoly4_'))
            if drop:
                del publics[1]
            label = name or ('_vidoption' if historical else '_video_backend')
            fixups = [SimpleNamespace(segment=1, offset=start+4*i, width=4, location=9,
                                      displacement=0, frame=frame, target=(2, 1), relative=i < 67)
                      for i in range(360)]
            if swap:
                fixups[0], fixups[1] = fixups[1], fixups[0]
            return helpers.rotation_signature(([None, dict(data=bytes(end))], publics,
                                               [None, label], {2}, fixups), historical=historical)
        match = verify(True)
        self.assertEqual(verify(), match)
        self.assertNotEqual(verify(name='_other_backend'), match)
        self.assertNotEqual(verify(swap=True), match)
        with self.assertRaisesRegex(ValueError, 'public'):
            verify(drop=True)
        with self.assertRaisesRegex(ValueError, 'fixup'):
            verify(frame=(1, 3))

    def test_sprite_shared_helper_requires_paths_operands_and_le_targets(self):
        raw = helpers.RAW + helpers.SPRITE
        base = raw - 0x25600
        fields = [(0x4b8, False, '_uplc'), (0x4e5, False, '_dplc')]
        data = {'_uplc': 42, '_dplc': 64}
        image = bytearray(raw + 0x532)
        targets = []
        for off, _, key in fields:
            image[raw+off:raw+off+4] = data[key].to_bytes(4, 'little')
            targets.append((base + off, 0x80000 + data[key]))
        ins = {i: (1, 'nop', '') for i in (0x484, 0x4be, 0x4eb, 0x532)}
        ins.update({0x492: (2, 'jle', '0x4be'), 0x4bc: (2, 'jmp', '0x4eb'),
                    0x4e9: (2, 'mov', 'ecx, edi'), 0x4ed: (2, 'je', '0x532')})

        def verify(changes=None, refs=fields, le=targets, body=bytes(0x532)):
            pointers = SimpleNamespace(between=lambda lo, hi: [(a, v) for a, v in le if lo <= a < hi])
            helpers.check_sprite_paths({**ins, **(changes or {})}, refs, body, image, pointers, data)
        verify()
        for edit in [{0x492: (2, 'jle', '0x4bf')}, {0x4bc: (2, 'jmp', '0x4ed')},
                     {0x4e9: (2, 'mov', 'edi, ecx')}, {0x4ed: (2, 'je', '0x530')},
                     {0x340: (2, 'jmp', '0x4ed')}]:
            with self.assertRaisesRegex(ValueError, 'branch'):
                verify(edit)
        with self.assertRaisesRegex(ValueError, 'operands'):
            verify(refs=[(0x4b8, False, '_dplc'), fields[1]])
        with self.assertRaisesRegex(ValueError, 'LE'):
            verify(le=[targets[0], (targets[1][0], targets[0][1])])
        with self.assertRaisesRegex(ValueError, 'addend'):
            verify(body=bytes(0x4b8) + b'\1' + bytes(0x79))
        sites = json.loads(helpers.LEDGER.read_bytes())['helpers']['koutpw']['sites']
        helpers.vga_sites('koutpw', sites)
        sites['dorotatesprite'][0] = '0x157cd'
        with self.assertRaisesRegex(ValueError, 'VGA'):
            helpers.vga_sites('koutpw', sites)

    def test_mode_x_requires_six_flat_external_operands(self):
        code = bytes(helpers.MODE_X_SIZE)
        slots = (54, 412, 435, 451, 467, 1368)
        def verify(**changes):
            refs = [dict(segment=1, offset=p, width=4, relative=False, location=9, frame=(1, 2),
                         target=(2, 1 if i < 4 else 2), displacement=0) for i, p in enumerate(slots)]
            refs[0].update(changes)
            return helpers.mode_x_code((({}, {'data': code}), [(1, 0, 'setxmode_')],
                                        (None, '_xdim', '_ydim'), {2}, [SimpleNamespace(**r) for r in refs]))
        self.assertEqual(verify(), (0, code))
        for change in (dict(relative=True), dict(offset=53), dict(width=2), dict(location=1),
                       dict(frame=(1, 1)), dict(target=(2, 2)), dict(target=(0, 1)), dict(displacement=1)):
            with self.assertRaisesRegex(ValueError, 'Mode X'):
                verify(**change)

    def test_mode_x_witness_includes_the_restored_port_header(self):
        def staged(directory, units, dosbox):
            self.assertEqual((directory / 'vgaport.h').read_bytes(), header.read_bytes())
            self.assertIn('#include "vgaport.h"', (directory / units[1].filename).read_text())
            for unit in units:
                (directory / (unit.name + '.obj')).write_bytes(b'object')

        header = helpers.ROOT / 'src/engine/vgaport.h'
        with patch('restoration_build.tool_identity'), patch('restoration_build.run_compiler_batch', staged):
            self.assertEqual(helpers.compile_mode_x_pair('probe'), [b'object'] * 2)

    def test_early_clip_helpers_stop_before_the_collision_response(self):
        source = """
void clipmove(void)
{
    clipnum = 0;
    do {
#if (LIBVER_BUILDREV < 19960427L)
        mulscale16();
#else
        mulscale14();
#endif
    } while (clipsectcnt < clipsectnum);
    klabs();
}
"""
        calls = helpers.engine_calls(source, 'getcliplines')
        self.assertEqual((calls['mulscale16'], calls['mulscale14'], calls['klabs']), (1, 0, 0))
        with self.assertRaises(ValueError):
            helpers.engine_calls(source.replace('clipsectnum', 'new_bound'), 'getcliplines')

    def test_translucent_column_stops_at_verified_switch(self):
        destinations = [36, 37, 38, 39, 39, 39, 40, 41]
        code = b'\x90' * 4 + b''.join(x.to_bytes(4, 'little') for x in destinations) + b'\x90' * 6
        refs = [SimpleNamespace(segment=1, offset=off, width=4, relative=False, location=9,
                                frame=(1, 2), target=(0, 1), displacement=0) for off in range(4, 36, 4)]
        publics = [(1, 0, 'transmaskvline2_'), (1, 36, 'initengine_')]
        def check(pos=2, fixups=refs, blob=code):
            table = {'probe': dict(bytes=2, sites={'transmaskvline2': [hex(pos)]})}
            helpers.check_boundaries(blob, publics, table, fixups)
        check()
        with self.assertRaisesRegex(ValueError, 'Partial'):
            check(3)
        with self.assertRaisesRegex(ValueError, 'switch targets'):
            check(blob=code[:4] + b'\x2a' + code[5:])
        with self.assertRaisesRegex(ValueError, 'switch fixups'):
            check(fixups=refs[:-1])
        refs[3].relative = True
        with self.assertRaisesRegex(ValueError, 'switch fixups'):
            check()

    def test_short_ledger_entries_are_scoped_to_reviewed_evidence(self):
        image = bytearray(helpers.SIZE)
        start = helpers.MODE_X
        member = dict(member='engine.obj', package='engine', member_sha256=helpers.ENGINE,
                      status='candidate', address=hex(-0x25600), size=len(image))
        entry = json.loads(helpers.LEDGER.read_bytes())['helpers']['kinp']
        offsets = entry['sites']['setxmode']
        for group in entry['sites'].values():
            for off in group:
                image[int(off, 0)] = 0xec
        def ranges(name, row):
            return helpers.ranges(image, dict(members=[member]), dict(pins=helpers.PINS, helpers={name: row}))
        with patch.object(helpers, 'RAW', 0):
            self.assertEqual(len(ranges('kinp', entry)), 15)
            for name, change in [('kinp', dict(sites={'other': offsets})),
                                 ('kinp', dict(sites=dict(entry['sites'], setxmode=offsets[1:]))),
                                 ('kinp', dict(sites=dict(entry['sites'], setxmode=[hex(start-1)]+offsets[1:]))),
                                 ('kinp', dict(sha256='0' * 64)), ('other', {}), ('scale', {})]:
                with self.assertRaisesRegex(ValueError, 'VGA|signature|helper size'):
                    ranges(name, dict(entry, **change))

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
        source = ('void clipmove(void)\n{\n    clipnum = 0;\n    ' + expr +
                  '\n    do { next(); } while (clipsectcnt < clipsectnum);\n}\n')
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

    def test_mixed_absolute_value_checks_each_compiler_negation_without_relabeling_it(self):
        doc = json.loads(helpers.LEDGER.read_bytes())
        image = bytearray(0x66000)
        for starts, source, obj, tail_source, tail_obj in (
                ((0x65af9, 0x65b0b), 'crushers', 'crushers', 'crushers', 'crushers'),
                ((0x50882,), 'tagcode', 'tagcode', 'board_environment_late', 'blatemov')):
            rows = []
            for start in starts:
                image[start:start+6] = bytes.fromhex('85c07902f7d8')
                head = dict(source=f'src/fate/{source}.c', object=obj+'.obj', region='CODE', component='Fate',
                            raw_offset=hex(start), bytes=4, implementation='inline assembly', evidence='source role only')
                rows += [head, dict(head, raw_offset=hex(start+4), bytes=2, implementation='compiler instructions',
                                    source=f'src/fate/{tail_source}.c', object=tail_obj+'.obj')]
            for change in (dict(object='other.obj'), dict(implementation='inline assembly'),
                           dict(bytes=1), dict(raw_offset=hex(starts[-1]+5))):
                bad = rows[:-1] + [dict(rows[-1], **change)]
                helpers.game_evidence(bad, image, doc)
                self.assertFalse(any('historical_helper' in r for r in bad))
            image[starts[-1]+5] ^= 1
            helpers.game_evidence(rows, image, doc)
            self.assertFalse(any('historical_helper' in r for r in rows))
            image[starts[-1]+5] ^= 1
            helpers.game_evidence(rows, image, doc)
            self.assertTrue(all(r['historical_helper'] == 'klabs' for r in rows[::2]))
            self.assertFalse(any('historical_helper' in r for r in rows[1::2]))

    def test_game_helpers_require_the_entire_group_for_one_profile(self):
        doc = json.loads(helpers.LEDGER.read_bytes())
        image = bytearray(0x66000)
        self.assertEqual(sum(len(g[2]) for g in helpers.GAME_GROUPS), 30)
        total = 0
        for unit, function, offsets, names, profiles in helpers.GAME_GROUPS:
            raw = []
            for off, name in zip(offsets, names, strict=True):
                entry = doc['helpers'][name]
                n = entry['bytes']
                total += n
                body = b'\xf7\xeb\xf7\xf9' if name == 'scale' else (name.encode() * 3)[:n]
                image[off:off+n] = body
                entry['sha256'] = helpers.digest(body)
                raw.append(dict(source=f'src/fate/{unit}.c', region='CODE', component='Fate',
                                implementation='inline assembly', evidence='source role only',
                                raw_offset=hex(off), bytes=n))
            for profile in profiles:
                group = [dict(r, object=obj) for r, obj in zip(raw, profile, strict=True)]
                for change in (dict(raw_offset=hex(offsets[-1]+1)), dict(object='wrong.obj'),
                               dict(implementation='compiler instructions'), dict(region='DATA'),
                               dict(evidence='other'), dict(bytes=1)):
                    bad = group[:-1] + [dict(group[-1], **change)]
                    helpers.game_evidence(bad, image, doc)
                    self.assertFalse(any('historical_assembly' in r for r in bad))
                helpers.game_evidence(group, image, dict(doc, pins={}))
                helpers.game_evidence(group, image[:offsets[-1]], doc)
                helpers.game_evidence(group + group[-1:], image, doc)
                with patch.object(helpers, 'game_calls', return_value=names[:-1]):
                    helpers.game_evidence(group, image, doc)
                self.assertFalse(any('historical_assembly' in r for r in group))
                helpers.game_evidence(group, image, doc)
                self.assertEqual(tuple(r['historical_helper'] for r in group), names)
                self.assertTrue(all(r['historical_function'] == function and
                                    next_step(r) == 'preserve original assembly' for r in group))
        self.assertEqual(total, 205)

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
        self.assertEqual((len(doc['helpers']), len(sites), sum(sites)), (85, 930, 10551))
        self.assertEqual(doc['helpers'][helpers.INTERPOLATE]['sites']['dorotatesprite'], ['0x1408d'])
        for name, total in [('mul5', 7), ('scale', 76), ('mulscale', 12), ('divscale32', 4), ('koutpw', 94),
                            ('koutp', 37), ('kinp', 15), ('drawpixel', 8), ('readpixel', 8)]:
            row = doc['helpers'][name]
            self.assertEqual(sum(map(len, row['sites'].values())), total)
            if name in helpers.SHORT:
                self.assertEqual((row['bytes'], row['sha256']), helpers.SHORT[name])
            else:
                self.assertEqual(helpers.vga_sites(name, row['sites']), (row['bytes'], row['sha256']))
        for name, size, counts in (
                ('getclipmask', 24, {'drawmapview': 5}),
                ('getkensmessagecrc', 19, {'drawrooms': 1, 'setgamemode': 1}),
                ('setupmouse', 11, {'initmouse': 1}),
                ('readmousebstatus', 9, {'getmousevalues': 1})):
            entry = doc['helpers'][name]
            self.assertEqual((entry['bytes'], {s: len(g) for s, g in entry['sites'].items()}), (size, counts))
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
