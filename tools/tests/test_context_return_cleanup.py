"""Explicit private RET-n authorization never qualifies a placed return."""
from hashlib import sha256
from types import SimpleNamespace
import unittest
from test_player_motion_sections import fixture
import player_motion_context as guard

def context(raw=b"\x90\xc2\x04\x00", *, sections=None, continuations=None, branches=None):
    model=dict(size=len(raw),sha256=sha256(raw).hexdigest(),
        publics=[[1,0,"callee_"]],externals=[None],flat_groups=[2],
        data={},functions={},fixups=[],owner_bounds=[0x100,0x110],
        owner_boundaries=list(range(0x100,0x111)),continuations=continuations or {},
        branches=branches or [])
    sections=sections or (("body",0,1,0x100),)
    module=SimpleNamespace(MODEL=model,SIZE=len(raw),PUBLICS=("callee_",),
                           OWNER_BOUNDS=(0x100,0x110),guard=guard)
    blob,_=fixture(module,mutate=lambda target:target.__setitem__(slice(None),raw))
    return blob,model,sections

def verify(data,cleanups=()):
    blob,model,sections=data
    return guard.verify_context(blob,model,sections,owner_bounds=(0x100,0x110),
                                return_cleanups=cleanups)

class ContextReturnCleanup(unittest.TestCase):
    def test_only_explicit_matching_ret_four_is_accepted(self):
        data=context()
        self.assertEqual(verify(data,((0,4,4),))[0],b"\x90\xc2\x04\x00")
        with self.assertRaises(ValueError):verify(data)

    def test_cleanup_range_width_duplicate_and_public_identity_rejected(self):
        for rows in (((0,4,8),),((0,4,0),),((0,4,3),),((0,4,-4),),
                     ((0,4,65536),),((0,4,True),),((1,4,4),),((0,3,4),),
                     ((0,4,4),(0,4,4))):
            with self.subTest(rows=rows),self.assertRaises(ValueError):verify(context(),rows)

    def test_normal_ret_cannot_be_relabeled_as_callee_cleanup(self):
        with self.assertRaises(ValueError):verify(context(b"\x90\x90\x90\xc3"),((0,4,4),))

    def test_selected_return_or_its_immediate_is_rejected(self):
        for section in (("return",1,4,0x100),("immediate",2,3,0x100)):
            with self.assertRaises(ValueError):verify(context(sections=(section,)),((0,4,4),))

    def test_selected_jump_cannot_authorize_private_return_as_continuation(self):
        data=context(b"\xeb\x01\x90\xc2\x04\x00",
            sections=(("jump",0,2,0x100),),continuations={"3":0x103},
            branches=[[0,3,0x103]])
        with self.assertRaises(ValueError):verify(data,((0,6,4),))
