"""Frozen seed reuse cannot share mutable input or emulator state."""
import unittest
from check_board_actor_indexed import _immutable_seeds
import check_board_actor_groups as actor

class ImmutableActorSeeds(unittest.TestCase):
    def test_inputs_are_immutable_and_scoped_to_the_frozen_original(self):
        original=bytearray(0x400000);first=_immutable_seeds(original)
        memory,regs=first(0)
        self.assertIs(first(0)[0],memory)
        with self.assertRaises(TypeError):memory[0]=99
        original[0]=17
        self.assertEqual(first(7)[0][0],0)
        self.assertEqual(_immutable_seeds(original)(0)[0][0],17)
        self.assertNotEqual(first(0)[0][actor.DS],first(7)[0][actor.DS])

    def test_repeated_execution_starts_from_unchanged_data_and_stack(self):
        memory,regs=_immutable_seeds(bytes(0x400000))(7)
        before=memory
        # A real DATA write, with the standard stack and outer canaries intact.
        body=b'\x50\xc6\x05'+(actor.DS+0x100).to_bytes(4,'little')+b'\x7f\x58\xc3'
        first=actor.execute(memory,regs,0x202,body,0x1000,function=True)
        second=actor.execute(memory,regs,0x202,body,0x1000,function=True)
        self.assertEqual(first,second)
        self.assertEqual(first[4],4)
        # Read the word overwritten by PUSH in the prior execution.
        probe=actor.execute(memory,regs,0x202,bytes.fromhex('8b5424fcc3'),0x1000,function=True)
        self.assertEqual(probe[2][3],0xa7a7a7a7)
        self.assertEqual(probe[1],[])
        self.assertEqual(first[1],[(actor.DS+0x100,1,127)])
        self.assertEqual(memory,before)
        self.assertNotEqual(memory[actor.DS+0x100],127)
