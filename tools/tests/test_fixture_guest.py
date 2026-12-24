"""Isolation checks for host-side emulation in the full fixture suite."""
import gc
import unittest

from unicorn import UcError, UC_ERR_WRITE_PROT
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP, UC_X86_REG_EFLAGS, UC_X86_REG_EIP

from fixture_guest import DS, FixtureGuest, TraceGuest, initial_spans


class TraceIsolation(unittest.TestCase):
    def test_prefix_coverage_callbacks_and_reset_at_both_load_addresses(self):
        target = 0x1a000
        for base in (0x31000, 0x330ffc):
            with self.subTest(base=base):
                seen, calls = set(), []
                # A two-byte prefix, CALL stub, INC EAX.
                code = b'\xcc\xcc\xe8' + (target - base - 7).to_bytes(4, 'little', signed=True) + b'\x40'
                guest = TraceGuest(base, code, {target: 'stub'}, prefix=2, seen=seen)
                for value in (4, 123):
                    cpu = guest.reset()
                    self.assertEqual(cpu.reg_read(UC_X86_REG_EAX), 0)
                    self.assertEqual(cpu.mem_read(0x3efffc, 4), bytes(4))
                    cpu.reg_write(UC_X86_REG_ESP, 0x3f0000)

                    def callback(engine, pc, size, name):
                        calls.append((pc, name, value))
                        engine.reg_write(UC_X86_REG_EAX, value)
                        engine.reg_write(UC_X86_REG_EIP, base + 7)

                    guest.execute(base + len(code), 8, callback)
                    self.assertEqual(cpu.reg_read(UC_X86_REG_EAX), value + 1)
                    self.assertEqual(seen, {0, 5})
                    self.assertIsNone(guest.callback)
                self.assertEqual(calls, [(target, 'stub', 4), (target, 'stub', 123)])

    def test_protect_relocated_code_and_discard_failed_callback(self):
        address = 0x330fff
        program = b'\xa3' + address.to_bytes(4, 'little')
        guest = TraceGuest(address, program, {}, seen=set())
        guest.reset()
        with self.assertRaises(UcError) as error:
            guest.execute(address + len(program), 2, self.fail)
        self.assertEqual(error.exception.errno, UC_ERR_WRITE_PROT)
        self.assertIsNone(guest.callback)
        self.assertEqual(guest.cpu.mem_read(address, len(program)), program)

    def test_reject_invalid_programs_and_colliding_stubs(self):
        for start, prefix, calls in ((0, 1, {}), (-1, 0, {}), (0x400000, 0, {}), (150, 0, {150: 'stub'})):
            with self.subTest(start=start), self.assertRaises(ValueError):
                TraceGuest(start, b'\x90', calls, prefix=prefix)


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
