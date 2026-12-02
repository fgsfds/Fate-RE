"""Adversarial controls for the video replay's stack, return and flags contracts."""
from struct import pack
import unittest
import check_apply_video as replay

class ApplyVideoReplay(unittest.TestCase):
    def setUp(self):
        self.memory=bytes(0x400000)
        self.case=replay.Case('guard-control',0,320,200,0,())

    def test_rejects_an_owner_return_substitute(self):
        self.assertEqual(replay.execute(self.memory,b'\xc3',self.case)[2],self.case.state)
        # POP EAX; JMP EAX reaches the caller with correct ESP, but is not RET.
        with self.assertRaises(AssertionError):
            replay.execute(self.memory,bytes.fromhex('58ffe0c3'),self.case)

    def test_rejects_stack_writes_below_the_frame_and_outgoing_arguments(self):
        code=bytes.fromhex('c74424bc01000000c3')  # mov [esp-68],1; ret
        with self.assertRaises(AssertionError):
            replay.execute(self.memory,code,self.case)

    def test_callback_arithmetic_flags_are_not_preserved(self):
        case=replay.Case('callback-carry',0,320,200,0,(13,))
        target=next(at for at,name in replay.EVENTS.items() if name=='key')
        # STC; CALL key; JNC past an invalid state write; RET.
        code=b'\xf9\xe8'+pack('<i',target-(replay.ENTRY+6))
        code+=b'\x73\x0a\xc7\x05'+pack('<II',replay.MODE,99)+b'\xc3'
        calls,stores,state=replay.execute(self.memory,code,case)
        self.assertEqual(calls,[('key',13)])
        self.assertEqual(stores,[])
        self.assertEqual(state,case.state)
