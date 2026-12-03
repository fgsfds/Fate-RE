"""Real-return stack bounds for the isolated private compiler context."""
import unittest
import check_board_actor_groups as actor

class ActorPrivateFrame(unittest.TestCase):
    def run_frame(self, depth, **kwargs):
        memory,registers=actor.seed(bytes(0x400000),7)
        code=bytes.fromhex('83ec')+bytes([depth])+bytes.fromhex('c704244433221183c4')+bytes([depth])+b'\xc3'
        result=actor.execute(memory,registers,0xad7,code,0x50000,function=True,**kwargs)
        self.assertEqual(result[2],registers)
        return result

    def test_original_bound_rejects_extra_local(self):
        with self.assertRaises(AssertionError): self.run_frame(28)

    def test_explicit_private_frame_preserves_return_and_canaries(self):
        self.assertEqual(self.run_frame(28,stack_bytes=28)[4],28)

    def test_private_frame_rejects_deeper_write(self):
        with self.assertRaises(AssertionError): self.run_frame(32,stack_bytes=28)

    def test_extra_frame_requires_real_function(self):
        memory,registers=actor.seed(bytes(0x400000),7)
        with self.assertRaises(AssertionError):
            actor.execute(memory,registers,0xad7,b'\x90',0x50000,stack_bytes=28)
