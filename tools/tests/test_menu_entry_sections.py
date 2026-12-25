"""Adversarial checks for the complete excluded menu compiler context."""
import copy
from hashlib import sha256
from unittest.mock import patch
import unittest
from test_match_objects import record
import bind_menu_entries_sections as menu

def fixture(*, mutate=None, missing=None, wrong_target=None, wrong_frame=None):
    raw=bytearray(menu.GROUP_SIZE)
    raw[28:31]=bytes.fromhex("565755")
    rows=copy.deepcopy(menu.FIXUPS)
    for row in rows:
        site=row[1]
        raw[site:site+4]=row[9].to_bytes(4,'little')
        if row[4]:
            raw[site-1]=0xe8
        if wrong_target is not None and site==wrong_target[0]:
            row[6][1]=menu.EXTERNALS.index(wrong_target[1])
        if site==wrong_frame:
            row[5][1]=1
    if mutate:
        mutate(raw)
    blob=record(0x96,b'\x05_TEXT\x04CODE\x06DGROUP\x04FLAT')
    blob+=record(0x99,b'\x69'+len(raw).to_bytes(4,'little')+b'\x01\x02\x00')
    blob+=record(0x9a,b'\x03')+record(0x9a,b'\x04')
    blob+=record(0x8c,b''.join(bytes((len(n),))+n.encode()+b'\x00' for n in menu.EXTERNALS[1:]))
    public=menu.PUBLIC.encode()
    blob+=record(0x91,b'\x00\x01'+bytes((len(public),))+public+(28).to_bytes(4,'little')+b'\x00')
    start=0
    while start<len(raw):
        end=min(start+900,len(raw))
        while any(row[1]<end<row[1]+4 for row in rows):
            end-=1
        blob+=record(0xa1,b'\x01'+start.to_bytes(4,'little')+raw[start:end])
        encoded=bytearray()
        for row in rows:
            _,site,width,location,relative,frame,target,displacement,name,addend=row
            if not start<=site<end or site==missing:
                continue
            assert width==4 and location==9 and not displacement and frame[0]==1
            local=site-start
            encoded+=bytes(((0xa4 if relative else 0xe4)|(local>>8),local&255,
                            0x16 if target[0]==2 else 0x14,frame[1],target[1]))
        blob+=record(0x9d,encoded)
        start=end
    return blob,sha256(raw).hexdigest()

class MenuEntrySections(unittest.TestCase):
    def bind(self,blob,index=0):
        name,start,end,address=menu.SECTIONS[index]
        return menu.bind_section(blob,name,address=address,code_bindings={})

    def test_checks_full_context_and_links_selected_data_and_call(self):
        blob,digest=fixture()
        with patch.object(menu,'CONTEXT_SHA256',digest):
            heading,hrefs=self.bind(blob)
            title,trefs=self.bind(blob,1)
            entry,erefs=self.bind(blob,2)
        self.assertEqual((len(heading),len(hrefs)),(105,2))
        self.assertEqual((entry,erefs),(bytes.fromhex("565755"),{}))
        self.assertEqual((len(title),len(trefs)),(162,10))
        address=menu.SECTIONS[1][3]
        self.assertEqual(title[-5],0xe8)
        self.assertEqual(address+len(title)+int.from_bytes(title[-4:],'little',signed=True),0x57181)
        self.assertEqual(trefs[7],0x174010)

    def test_rejects_changed_excluded_table_and_tail_without_rehashing(self):
        _,digest=fixture()
        with patch.object(menu,'CONTEXT_SHA256',digest):
            for site in (0,menu.GROUP_SIZE-1):
                blob,_=fixture(mutate=lambda raw:raw.__setitem__(site,raw[site]^1))
                with self.subTest(site=site),self.assertRaisesRegex(ValueError,'complete CODE'):
                    self.bind(blob)

    def test_rejects_changed_fixup_addend_even_with_matching_hash(self):
        blob,digest=fixture(mutate=lambda raw:raw.__setitem__(0,raw[0]^1))
        with patch.object(menu,'CONTEXT_SHA256',digest),self.assertRaisesRegex(ValueError,'complete fixup'):
            self.bind(blob)

    def test_rejects_unlinked_external_target_frame_and_missing_fixup(self):
        site=next(r[1] for r in reversed(menu.FIXUPS) if r[4])
        for changes in (dict(wrong_target=(site,'rotatesprite_')),
                        dict(wrong_frame=site),dict(missing=0)):
            blob,digest=fixture(**changes)
            with patch.object(menu,'CONTEXT_SHA256',digest),self.subTest(changes=changes):
                with self.assertRaisesRegex(ValueError,'complete fixup'):
                    self.bind(blob)

    def test_rejects_alternate_placement_and_stale_code_output(self):
        blob,digest=fixture()
        name,start,end,address=menu.SECTIONS[0]
        with patch.object(menu,'CONTEXT_SHA256',digest):
            with self.assertRaisesRegex(ValueError,'placement'):
                menu.bind_section(blob,name,address=address+1,code_bindings={})
            with self.assertRaisesRegex(ValueError,'empty CODE'):
                menu.bind_section(blob,name,address=address,code_bindings={0:1})

    def test_shared_leaf_route_requires_fixed_bindings(self):
        from verify_c_leaf import bind_leaf_details
        blob,digest=fixture()
        with patch.object(menu,'CONTEXT_SHA256',digest):
            for values,functions,code in (({'_presentation_width':1},{},{}),
                                          ({},{'rotatesprite_':1},{}),
                                          ({},{},{'_presentation_width':0x287e90})):
                with self.subTest(),self.assertRaisesRegex(ValueError,'fixed bindings'):
                    bind_leaf_details(blob,'menu_entries_heading_',values,address=0x38ac6,
                                      functions=functions,absolute_code=code,code_bindings={})


class GroupedMenuRenderer(unittest.TestCase):
    @staticmethod
    def grouped(*, first=0xc3, case=16, tail=b'\xc3'):
        # A previous return, alignment, one dense table slot and a dispatch
        # that reaches the last byte. Both CODE fixups are segment relative.
        code = (bytes([first]) + bytes.fromhex('90 8b c0') + case.to_bytes(4, 'little') +
                bytes.fromhex('2e ff 24 85 04 00 00 00') + tail)
        blob = record(0x96, b'\x05_TEXT\x04CODE\x06DGROUP\x04FLAT')
        blob += record(0x99, b'\x69' + len(code).to_bytes(4, 'little') + b'\1\2\0')
        blob += record(0x9a, b'\3') + record(0x9a, b'\4')
        blob += record(0x91, b'\0\1\x04old_\0\0\0\0\0\x04new_\x08\0\0\0\0')
        blob += record(0xa1, b'\1\0\0\0\0' + code)
        blob += record(0x9d, bytes.fromhex('e4 04 14 02 01 e4 0c 14 02 01'))
        return blob, sha256(code[:8]).hexdigest()

    def test_shared_prefix_and_native_dispatch_are_both_required(self):
        from switch_context import bind_slice
        blob, digest = self.grouped()

        def check(data, *, at=0x21008, previous=(('old_', 0),), pin=digest):
            refs = {}
            code, bound = bind_slice(data, 'new_', (0, 8), at, {}, {}, refs,
                                     0x21004, 4, pin, previous, 4)
            self.assertEqual(refs, bound)
            return code, refs

        self.assertEqual(check(blob), (bytes.fromhex('2e ff 24 85 04 10 01 00'), {4: 0x11004}))
        with self.assertRaisesRegex(ValueError, 'prefix'):
            check(self.grouped(first=0x90)[0])
        with self.assertRaisesRegex(ValueError, 'prefix'):
            check(blob, previous=(('different_', 0),))
        with self.assertRaisesRegex(ValueError, 'native'):
            check(blob, at=0x21009)
        malformed, new_pin = self.grouped(case=0)
        with self.assertRaisesRegex(ValueError, 'Switch table'):
            check(malformed, pin=new_pin)

    def test_grouped_switch_rebinds_only_the_verified_final_jump(self):
        from switch_context import bind_slice

        def check(*, displacement=-21, tail=b'\xc3', bounds=(8, 13), target=0x12480):
            blob, pin = self.grouped(tail=b'\xe9' + displacement.to_bytes(4, 'little', signed=True))
            refs = {}
            body, fields = bind_slice(blob, 'new_', bounds, 0x21008+bounds[0], {}, {'old_': target}, refs,
                                      0x21004, 4, pin, (('old_', 0),), 4,
                                      shared_return=('old_', 0, tail))
            self.assertEqual(fields, {})
            return body

        for address in (0x12480, 0x330000):
            code = check(target=address)
            self.assertEqual(code[0], 0xe9)
            self.assertEqual(0x21015 + int.from_bytes(code[1:], 'little', signed=True), address)
        for options in (dict(displacement=-20), dict(tail=b'\x90'),
                        dict(bounds=(9, 13)), dict(bounds=(8, 12))):
            with self.assertRaisesRegex(ValueError, 'shared switch return'):
                check(**options)

    def test_menu_table_is_one_complete_pass_and_all_runs_are_distinct(self):
        import menu_renderer as layout
        from restoration_registry import switch_groups
        from verify_c_leaf import LEAF_CODE_SLICES

        groups = switch_groups()
        self.assertEqual(groups['mnreturn.obj'][1:3], (layout.BASE - 2, 2))
        self.assertEqual(groups[layout.OWNER + '.obj'][1:],
                         (layout.BASE, 28, [(0, 28, None, 'compiler-generated jump table', 7)], (0, 7, 0)))
        covered = set()
        for name, unit, dest, offset, size in layout.placements():
            public, length, _ = layout.PUBLICS[unit]
            self.assertEqual(LEAF_CODE_SLICES[name], (public, offset, offset + size, length))
            self.assertLessEqual(offset + size, length)
            self.assertLessEqual(dest + size, layout.LENGTH)
            sites = set(range(dest, dest + size))
            self.assertTrue(covered.isdisjoint(sites))
            covered.update(sites)
        self.assertEqual(len(covered), 349)


if __name__=='__main__':
    unittest.main()
