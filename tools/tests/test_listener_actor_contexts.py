"""Selected restoration spans and excluded external-tail guards."""
from pathlib import Path
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_render_listener_finish as listener
import actor_profile_two_ranged as actor
import verify_c_leaf as leaf
from test_guarded_switch_sections import fixture as object_fixture
from types import SimpleNamespace

def fixture(module, **kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures'/'render-listener-finish.hex').read_text())
        if mutation:mutation(raw)
    return common_fixture(module,mutate=fill,**kwargs)

class ListenerActorContexts(unittest.TestCase):
    def setUp(self):
        listener.verify_context.cache_clear()
    tearDown=setUp

    def test_selected_bytes_data_and_calls_bind(self):
        module = listener
        blob,model=fixture(module);totals=[0,0,0];rows=[]
        with patch.dict(module.MODEL,model):
            module.verify_context(blob)
            for symbol,a,b,address in module.SECTIONS:
                body,refs=module.bind_section(blob,symbol,address,{})
                totals[0]+=len(body);totals[1]+=len(refs)
                totals[2]+=sum(relative for site,_,relative,_ in module.MODEL['fixups'] if a<=site<b)
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),
                                 sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(module.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):module.verified_context_tables(blob,rows[:-1])
        self.assertEqual(tuple(totals),(12,0,0))

    def test_every_tail_keeps_target_frame_presence_and_zero_addend(self):
        for site in listener.TAILS:
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                listener.verify_context.cache_clear()
                blob,model=fixture(listener,**kwargs)
                with patch.dict(listener.MODEL,model),self.assertRaises(ValueError):
                    listener.verify_context(blob)

    def test_rehashed_tail_or_guard_opcode_cannot_change(self):
        for at in (10,29,264,285):
            listener.verify_context.cache_clear()
            blob,model=fixture(listener,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(listener.MODEL,model),self.assertRaises(ValueError):
                listener.verify_context(blob)

    def test_external_tail_cannot_be_selected(self):
        blob,model=fixture(listener)
        with patch.dict(listener.MODEL,model),patch.object(listener,'SECTIONS',
              listener.SECTIONS+(('forbidden_tail',285,290,0x2d1af),)),self.assertRaises(ValueError):
            listener.verify_context(blob)

    def test_tail_relative_mode_cannot_become_absolute(self):
        import copy
        model=copy.deepcopy(listener.MODEL)
        row=next(r for r in model['fixups'] if r[0]==286);row[2]=False
        with patch.dict(listener.MODEL,model):
            blob,overrides=fixture(listener)
            with patch.dict(listener.MODEL,overrides),self.assertRaises(ValueError):
                listener.verify_context(blob)


class ActorContexts(unittest.TestCase):
    """Exercise the real binder using a synthetic context, with no game bytes."""

    def setUp(self):
        self.symbol, size, _ = actor.PUBLICS["act2m2"]
        records = [
            [1, 1, 4, 9, False, [1, 2], [2, 1], 0, "_sprite"],
            [1, size - 7, 4, 9, True, [1, 2], [2, 2], 0, "rand_"],
        ]
        self.config = SimpleNamespace(GROUP_SIZE=size, PREFIX=0, PUBLIC=self.symbol,
                                      EXTERNALS=[None, "_sprite", "rand_"],
                                      FIXUPS=[record + [0] for record in records])
        digest = leaf.context_record_digest(dict(fixups=records, flat_groups=[2]))
        _, code_digest = object_fixture(self.config)
        self.code_digest = code_digest
        self.records_digest = digest

    def bind(self, **options):
        blob, _ = object_fixture(self.config, **options)
        with patch.dict(leaf.LEAF_CONTEXT_SHA256, {self.symbol: self.code_digest}), \
             patch.dict(leaf.LEAF_CONTEXT_RECORD_SHA256, {self.symbol: self.records_digest}):
            return leaf.bind_leaf_details(blob, self.symbol, leaf.DATA_OFFSETS, address=actor.ENTRY,
                                          functions=leaf.FUNCTION_ADDRESSES)

    def test_all_symbolic_fields_are_guarded(self):
        code, refs = self.bind()
        self.assertEqual(len(code), actor.LENGTH)
        self.assertEqual(refs, {1: leaf.DATA_OFFSETS['_sprite']})
        for at in (1, len(code) - 7):
            for issue in ('missing', 'wrong_target', 'wrong_frame'):
                with self.subTest(at=at, issue=issue), self.assertRaisesRegex(ValueError, 'fixup records'):
                    self.bind(**{issue: at})

    def test_complete_context_including_entry_exit_and_branch_is_guarded(self):
        for at in (0, 874, actor.LENGTH - 1):
            with self.subTest(at=at), self.assertRaisesRegex(ValueError, 'context digest'):
                self.bind(mutate=lambda raw: raw.__setitem__(at, raw[at] ^ 1))

    def test_placement_bounds_and_context_guards(self):
        covered = 0
        for symbol, unit, start, offset, size in actor.placements():
            public, length, digest = actor.PUBLICS[unit]
            self.assertEqual(start, covered)
            self.assertGreater(size, 0)
            self.assertGreaterEqual(offset, 0)
            self.assertLessEqual(offset + size, length)
            self.assertEqual(leaf.LEAVES[symbol], (actor.ENTRY + 0x25600 + start, size))
            self.assertEqual(leaf.LEAF_CODE_SLICES[symbol], (public, offset, offset + size, length))
            self.assertEqual(leaf.LEAF_CONTEXT_SHA256[public], digest)
            self.assertEqual(leaf.LEAF_CONTEXT_RECORD_SHA256[public], actor.RECORDS[public])
            covered += size
        self.assertEqual(covered, actor.LENGTH)
