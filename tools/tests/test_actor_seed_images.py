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


class ActorReplayTests(unittest.TestCase):
    address = 0x12340
    data = actor.DS + 0x123
    # Increment a dword twice with overlapping writes, then load it.
    body = (b'\xff\x05' + data.to_bytes(4, 'little') +
            b'\xfe\x05' + (data + 1).to_bytes(4, 'little') +
            b'\xa1' + data.to_bytes(4, 'little'))

    def setUp(self):
        original = bytearray(0x400000)
        original[self.address:self.address + len(self.body)] = self.body
        original[self.address + 32] = 0x50  # push eax
        original[self.address + 64] = 0x40  # inc eax
        self.memory, self.regs = _immutable_seeds(original)(7)
        self.replay = actor.SliceReplay(self.memory)

    def test_repeated_writes_and_register_only_match_fresh_guests(self):
        for flags in (0x202, 0xad7, 0x202):
            for code, offset in ((self.body, 0), (b'\x40', 64)):
                args = self.memory, self.regs, flags, code, self.address + offset
                actual = actor.execute(*args, replay=self.replay)
                self.assertEqual(actual, actor.execute(*args))
                self.assertEqual(len(actual[1]), 0 if offset else 2)
        self.assertEqual(self.replay.cpu.mem_read(self.data, 4),
                         self.memory[self.data:self.data + 4])

    def test_incompatible_seeds_code_and_stack_users_refused(self):
        with self.assertRaises(ValueError):
            actor.SliceReplay(bytearray(self.memory))
        with self.assertRaises(ValueError):
            self.replay.begin(bytes(0x400000), self.address, self.body)
        with self.assertRaises(ValueError):
            self.replay.begin(self.memory, self.address, b'\x90')
        for kw in (dict(function=True), dict(full=True), dict(borrowed_stack=24),
                   dict(watch=lambda *_: None)):
            with self.assertRaises(ValueError):
                actor.execute(self.memory, self.regs, 0x202, self.body,
                              self.address, replay=self.replay, **kw)
        self.assertFalse(self.replay.active)

    def test_failure_prevents_reuse(self):
        with self.assertRaises(AssertionError):
            actor.execute(self.memory, self.regs, 0x202, b'\x50',
                          self.address + 32, replay=self.replay)
        with self.assertRaises(ValueError):
            self.replay.begin(self.memory, self.address, self.body)

    def test_register_only_checks_complete_data(self):
        self.replay.cpu.mem_write(actor.DS + actor.DATA_SIZE - 1, b'\0')
        with self.assertRaisesRegex(AssertionError, 'DATA changed'):
            actor.execute(self.memory, self.regs, 0x202, b'\x40',
                          self.address + 64, replay=self.replay)
        self.assertTrue(self.replay.active)
