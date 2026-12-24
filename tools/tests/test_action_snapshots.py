"""Validate the fixed Unicorn register batch against the public API."""
import ctypes
import unittest
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc, UcError, x86_const as x
from check_input_actions import Case, DATA, FIELDS, KEYS, Memory, prepare_snapshots


REGISTERS = tuple(getattr(x, 'UC_X86_REG_' + name) for name in
                  ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP', 'EFLAGS'))


class ActionSnapshotTests(unittest.TestCase):
    def test_key_aliases_share_writes_but_leave_the_seed_unchanged(self):
        keys = bytes(range(256))
        case = Case({'key_fifo_read': 17}, {'key_run': 87, 'key_action_11': 87}, keys)
        state = Memory(case)
        state.write(KEYS + 87, 1, 256)
        self.assertEqual((state.key('key_run'), state.key('key_action_11')), (0, 0))
        self.assertEqual(state.read(KEYS + 86, 2), 86)
        self.assertEqual(state.writes, [(DATA + KEYS + 87, 1, 0)])
        self.assertEqual(state.fifo_reads, [])
        self.assertEqual(state.get('key_fifo_read'), 17)
        self.assertEqual(state.fifo_reads, [DATA + FIELDS['key_fifo_read'][0]])
        self.assertEqual(dict(state.initial)[KEYS], keys)
        self.assertEqual(Memory(case).key('key_run'), 87)

    def test_all_registers_live_in_independent_guests(self):
        guests = [Uc(UC_ARCH_X86, UC_MODE_32) for _ in range(2)]
        readers = [prepare_snapshots(cpu) for cpu in guests]
        untouched = readers[1]()
        for seed in (0xffffffff, 0, 0x80000000, 0x3c714abcd):
            for index, register in enumerate(REGISTERS[:-1]):
                guests[0].reg_write(register, (seed ^ index * 0x1234567) & 0xffffffff)
            guests[0].reg_write(REGISTERS[-1], 0x202 | (seed & 0x8c5))
            self.assertEqual(readers[0](), guests[0].reg_read_batch(REGISTERS))
            self.assertEqual(readers[1](), untouched)

    def test_unsupported_slot_or_missing_method_uses_public_reader(self):
        class Public:
            def reg_read_batch(self, registers):
                return registers

        class DifferentSlot(Public):
            def _do_reg_read_batch(self, *args):
                raise AssertionError('Unexpected direct read')

            def _select_reg_class(self, register):
                return ctypes.c_uint32

        for cpu in (Public(), DifferentSlot()):
            self.assertEqual(prepare_snapshots(cpu)(), REGISTERS)

    def test_failed_or_inconsistent_read_does_not_pass(self):
        class Invalid:
            status = 0

            def _do_reg_read_batch(self, *args):
                return self.status

            def _select_reg_class(self, register):
                return ctypes.c_uint64

            def reg_read_batch(self, registers):
                return tuple(1 for _ in registers)

        cpu = Invalid()
        with self.assertRaisesRegex(AssertionError, 'batch layout differs'):
            prepare_snapshots(cpu)
        cpu.status = 1
        with self.assertRaises(UcError):
            prepare_snapshots(cpu)
