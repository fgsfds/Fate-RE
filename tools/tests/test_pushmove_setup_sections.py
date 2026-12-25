"""Reject changes to excluded code, bindings and placements in the setup context."""
from hashlib import sha256
import unittest
from unittest.mock import patch
import bind_pushmove_setup_sections as setup
from test_guarded_switch_sections import fixture as switch_fixture
from test_match_objects import record


def fixture(*, local_shift=0, extra_segment=False, **kwargs):
    blob,digest=switch_fixture(setup,**kwargs)
    for group,segment,start,typ,name in setup.LOCAL_PUBLICS:
        encoded=name.encode()
        blob+=record(0xb7,bytes((group,segment,len(encoded)))+encoded+(start+local_shift).to_bytes(4,'little')+bytes((typ,)))
    if extra_segment:
        blob+=record(0x99,b'\x69\x01\x00\x00\x00\x01\x02\x00')
    return blob,digest


class PushmoveSetupSections(unittest.TestCase):
    def bind(self,blob,index=0):
        symbol,_,_,address=setup.SECTIONS[index]
        codes={};body,refs=setup.bind_section(blob,symbol,address,codes)
        self.assertEqual(codes,{})
        return body,refs

    def test_all_sections_are_data_only_and_exact_extent(self):
        blob,digest=fixture();total=fields=0
        with patch.object(setup,'CONTEXT_SHA256',digest):
            for index,(_,begin,end,_) in enumerate(setup.SECTIONS):
                body,refs=self.bind(blob,index);total+=len(body);fields+=len(refs)
                self.assertEqual(len(body),end-begin)
                for row in setup.FIXUPS:
                    site=row[1]
                    if begin<=site<end:
                        self.assertFalse(row[4]);value=setup.DATA[row[8]]+row[9]
                        self.assertEqual(refs[site-begin],value)
                        self.assertEqual(int.from_bytes(body[site-begin:site-begin+4],'little'),value)
        self.assertEqual((total,fields),(118,5))

    def test_excluded_helper_bytes_and_layout_are_guarded(self):
        _,original=fixture()
        blob,_=fixture(mutate=lambda raw:raw.__setitem__(0,1))
        with patch.object(setup,'CONTEXT_SHA256',original),self.assertRaisesRegex(ValueError,'complete CODE'):
            self.bind(blob)
        for kwargs in (dict(local_shift=1),dict(extra_segment=True),dict(extra_public=True)):
            blob,digest=fixture(**kwargs)
            with self.subTest(kwargs=kwargs),patch.object(setup,'CONTEXT_SHA256',digest),self.assertRaisesRegex(ValueError,'layout'):
                self.bind(blob)

    def test_unselected_fixup_target_frame_and_presence_are_guarded(self):
        site=next(r[1] for r in setup.FIXUPS if not any(a<=r[1]<b for _,a,b,_ in setup.SECTIONS))
        for kwargs in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=site)):
            blob,digest=fixture(**kwargs)
            with self.subTest(kwargs=kwargs),patch.object(setup,'CONTEXT_SHA256',digest),self.assertRaises(ValueError):
                self.bind(blob)

    def test_rehashed_inline_addend_is_still_rejected(self):
        site=setup.FIXUPS[0][1]
        blob,digest=fixture(mutate=lambda raw:raw.__setitem__(site,raw[site]^1))
        with patch.object(setup,'CONTEXT_SHA256',digest),self.assertRaisesRegex(ValueError,'fixup records'):
            self.bind(blob)

    def test_private_code_calls_and_split_fields_cannot_be_selected(self):
        blob,digest=fixture();site=setup.FIXUPS[0][1]
        call=next(r[1] for r in setup.FIXUPS if r[4])
        with patch.object(setup,'CONTEXT_SHA256',digest):
            for begin,end,reason in ((0,1,'extent'),(site+1,site+5,'boundary'),(call-1,call+4,'DATA-only')):
                with self.subTest(begin=begin),patch.object(setup,'SECTIONS',(('bad_',begin,end,0x40000),)),self.assertRaisesRegex(ValueError,reason):
                    setup.bind_section(blob,'bad_',0x40000,{})
            symbol,_,_,address=setup.SECTIONS[0]
            with self.assertRaisesRegex(ValueError,'placement'):
                setup.bind_section(blob,symbol,address+1,{})
            with self.assertRaisesRegex(ValueError,'empty CODE'):
                setup.bind_section(blob,symbol,address,{1:1})

    def test_shared_route_rejects_data_as_code_and_binding_overrides(self):
        import verify_c_leaf as leaf
        blob,digest=fixture();symbol,_,_,address=setup.SECTIONS[0]
        data=next(iter(setup.DATA));function=next(iter(setup.FUNCTIONS))
        with patch.object(setup,'CONTEXT_SHA256',digest):
            for values,functions,codes in (({data:1},{},{}),({},{function:1},{}),({},{},{data:setup.DATA[data]})):
                with self.subTest(values=values,functions=functions,codes=codes),self.assertRaisesRegex(ValueError,'fixed bindings'):
                    leaf.bind_leaf_details(blob,symbol,values,address=address,functions=functions,absolute_code=codes,code_bindings={})

    def test_attribution_excludes_the_private_helper_prefix(self):
        blob,digest=fixture();rows=[]
        with patch.object(setup,'CONTEXT_SHA256',digest):
            for symbol,a,b,address in setup.SECTIONS:
                code,refs=setup.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,raw_offset=hex(address+0x25600),bytes=b-a,sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(setup.verified_context_tables(blob,rows),())
            rows[0]['bytes']+=1
            with self.assertRaisesRegex(ValueError,'attribution section'):
                setup.verified_context_tables(blob,rows)


class WholeWallPush(unittest.TestCase):
    def test_only_the_complete_object_supplies_production_bytes(self):
        from verify_c_leaf import LEAVES, LEAF_CODE_SLICES, LEAF_CONTEXT_RECORD_SHA256
        from verify_c_suite import OBJECT_NAMES
        from report_watcom_markers import PARTIAL_INLINE_CONTEXTS
        from check_pushmove_frame import frame_controls
        self.assertEqual([(k, v) for k, v in LEAVES.items() if 0x794dd <= v[0] < 0x798c4],
                         [('pushmove_', (0x794dd, 999))])
        self.assertEqual(OBJECT_NAMES['pushmove_'], 'movegeo')
        self.assertEqual(OBJECT_NAMES['split_pushmove_'], 'pushmove')
        self.assertNotIn('pushmove_', LEAF_CODE_SLICES)
        self.assertNotIn('pushmove_', PARTIAL_INLINE_CONTEXTS)
        self.assertIn('pushmove_', LEAF_CONTEXT_RECORD_SHA256)
        self.assertFalse(set(OBJECT_NAMES.values()) & {'pusetup', 'puframe'})
        self.assertEqual(len(setup.SECTIONS), 6)
        self.assertEqual(sum(n for _, _, _, n in frame_controls()), 87)


if __name__=='__main__':unittest.main()
