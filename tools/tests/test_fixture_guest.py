"""Isolation checks for host-side emulation in the full fixture suite."""
import gc
import unittest

from unicorn import UcError, UC_ERR_WRITE_PROT
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP, UC_X86_REG_EFLAGS

from fixture_guest import DS, FixtureGuest, initial_spans


class GuestIsolation(unittest.TestCase):
    address = 0x10050
    target = DS + 0x200
    store = b'\xa3' + target.to_bytes(4, 'little')  # mov [target],eax

    def setUp(self):
        self.seed = bytes(0x400000)
        self.guest = FixtureGuest(self.seed, (self.address, self.store))

    def test_each_side_restores_all_writable_bytes_and_registers(self):
        other = FixtureGuest(self.seed, (self.address, self.store))
        cpu = self.guest.reset()
        regs = (UC_X86_REG_EAX, UC_X86_REG_ESP, UC_X86_REG_EFLAGS)
        before = [cpu.reg_read(r) for r in regs]
        for reg, value in zip(regs, (0x12345678, 0x3ff000, 0x8d7)):
            cpu.reg_write(reg, value)
        cpu.emu_start(self.address, self.address + len(self.store), count=2)
        self.assertEqual(self.guest.memory[self.target:self.target + 4], b'\x78\x56\x34\x12')
        cpu.mem_write(DS, b'A')
        cpu.mem_write(len(self.seed) - 1, b'B')
        self.assertEqual(bytes(other.ram), self.seed[DS:])
        self.guest.reset()
        self.assertEqual(bytes(self.guest.ram), self.seed[DS:])
        self.assertEqual([cpu.reg_read(r) for r in regs], before)
        self.assertEqual(cpu.mem_read(self.address, len(self.store)), self.store)

    def test_case_data_is_copied_but_cannot_replace_program(self):
        case = bytearray(self.seed)
        case[DS + 13] = 7
        case[-1] = 9
        self.guest.reset(case)
        case[DS + 13] = 2
        self.assertEqual(self.guest.ram[13], 7)
        self.assertEqual(self.guest.ram[-1], 9)
        case[self.address] = 0x90
        with self.assertRaises(ValueError):
            self.guest.reset(case)
        with self.assertRaises(ValueError):
            self.guest.reset(b'')
        with self.assertRaisesRegex(ValueError, 'Wrong guest'):
            self.guest.reset(code=(self.address, b'X'))
        self.guest.reset(code=(self.address, self.store))
        self.assertEqual(bytes(self.guest.ram), self.seed[DS:])

    def test_initial_spans_preserve_sparse_fields_and_exclude_gaps(self):
        initial = {9: 3, 0: 10, 7: 1, 8: 2}
        packed = initial_spans(initial)
        initial.clear()
        self.assertEqual(packed, ((0, bytes([10])), (7, bytes([1, 2, 3]))))
        self.assertEqual(initial_spans({}), ())

    def test_buffer_is_pinned_for_cpu_lifetime(self):
        cpu = self.guest.cpu
        memory = self.guest.memory
        del self.guest
        gc.collect()
        with self.assertRaises(BufferError):
            memory.append(0)
        cpu.mem_write(self.target, b'Z')
        self.assertEqual(memory[self.target], ord('Z'))

    def test_out_of_bounds_images_and_self_modifying_programs_fail(self):
        with self.assertRaises(ValueError):
            FixtureGuest(self.seed[:-1])
        for patch in ((-1, b'X'), (DS - 1, b'AB'), (DS, b'X'), (0, b'')):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                FixtureGuest(self.seed, patch)
        overwrite = b'\xa3' + self.address.to_bytes(4, 'little')
        guest = FixtureGuest(self.seed, (self.address, overwrite))
        with self.assertRaises(UcError) as err:
            guest.cpu.emu_start(self.address, self.address + len(overwrite), count=2)
        self.assertEqual(err.exception.errno, UC_ERR_WRITE_PROT)
