"""Shared setup for independent Unicorn fixture executions."""
import ctypes

from check_start_hook import DS


class FixtureGuest:
    """Own one CPU and one 4 MiB image. Only DATA and the stack can change.

    The pinned Unicorn binding copies every mem_read into a new native buffer
    and then a Python bytearray. Map a private bytearray instead. The buffer
    export prevents resizing and stays alive as long as the CPU does.
    """

    def __init__(self, initial, *patches):
        from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_PROT_ALL, UC_PROT_READ, UC_PROT_EXEC
        if len(initial) != 0x400000:
            raise ValueError('Expected one full fixture image')
        self.seed = bytes(initial)
        self.prefix = self.seed[:DS]
        self.memory = bytearray(self.seed)
        for address, body in patches:
            if not body or not 0 <= address < address + len(body) <= DS:
                raise ValueError('Invalid fixture code range')
            self.memory[address:address + len(body)] = body
        self.cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        pin = ctypes.c_ubyte.from_buffer(self.memory)
        self.cpu._fixture_pin = pin
        self.cpu.mem_map_ptr(0, len(self.memory), UC_PROT_ALL, ctypes.addressof(pin))
        self.cpu.mem_protect(0, DS, UC_PROT_READ | UC_PROT_EXEC)
        self.context = self.cpu.context_save()
        self.ram = memoryview(self.memory)[DS:]

    def reset(self, initial=None, *, code=None):
        """Restore registers, DATA and the complete stack before each execution."""
        if code is not None:
            address, body = code
            if not body or address < 0 or not self.memory.startswith(body, address, DS):
                raise ValueError('Wrong guest program for fixture case')
        if initial is None:
            initial = self.seed
        elif initial is not self.seed and (len(initial) != len(self.seed)
                                            or not initial.startswith(self.prefix)):
            raise ValueError('Fixture case changed the code image')
        self.ram[:] = memoryview(initial)[DS:]
        self.cpu.context_restore(self.context)
        return self.cpu


class TraceGuest(FixtureGuest):
    """Keep translated instructions for one immutable program and load address."""

    def __init__(self, address, body, calls, *, memory=None, prefix=0, seen=None):
        from unicorn import UC_HOOK_CODE, UC_PROT_EXEC, UC_PROT_READ
        seed = bytearray(0x400000 if memory is None else memory)
        end = address + len(body)
        if not 0 <= address < end <= len(seed) or not 0 <= prefix < len(body):
            raise ValueError('Invalid trace program')
        if any(address <= pc < end for pc in calls):
            raise ValueError('Call stub overlaps trace program')
        seed[address:end] = body
        super().__init__(seed)
        if end > DS:
            # An alternate load address may be in the normal writable area.
            page = max(DS, address & ~4095)
            self.cpu.mem_protect(page, ((end + 4095) & ~4095) - page, UC_PROT_READ | UC_PROT_EXEC)
        self.entry = address + prefix
        self.end = end
        self.calls = dict(calls)
        self.seen = seen
        self.callback = None
        if seen is None:
            for pc in calls:
                self.cpu.hook_add(UC_HOOK_CODE, self._step, begin=pc, end=pc)
        else:
            self.cpu.hook_add(UC_HOOK_CODE, self._step)

    def _step(self, cpu, pc, size, _):
        if self.entry <= pc < self.end:
            self.seen.add(pc - self.entry)
        else:
            self.callback(cpu, pc, size, self.calls[pc])

    def execute(self, stop, count, callback):
        # Every case gets new modeled calls. Never retain a prior case's
        # trace, expected arguments or guest references through a hook.
        self.callback = callback
        try:
            self.cpu.emu_start(self.entry, stop, count=count)
        finally:
            self.callback = None


def initial_spans(initial):
    """Pack ordered writes once for every guest given the same model input."""
    runs = []
    for address in sorted(initial):
        if not runs or address != runs[-1][0] + len(runs[-1][1]):
            runs.append((address, bytearray()))
        runs[-1][1].append(initial[address])
    return tuple((address, bytes(content)) for address, content in runs)


def prepare_snapshots(cpu):
    """Read a fixed set of 32-bit GPRs and flags from one guest per call.

    The pinned Unicorn wrapper builds nine ctypes slots, pointers and register
    IDs for every batch. Keep only the buffers, never the observed values.
    Use the public reader if the binding no longer uses these scalar slots.
    """
    from unicorn import UcError, x86_const as x
    registers = (x.UC_X86_REG_EAX, x.UC_X86_REG_EBX, x.UC_X86_REG_ECX,
                 x.UC_X86_REG_EDX, x.UC_X86_REG_ESI, x.UC_X86_REG_EDI,
                 x.UC_X86_REG_EBP, x.UC_X86_REG_ESP, x.UC_X86_REG_EFLAGS)
    read = getattr(cpu, '_do_reg_read_batch', None)
    scalar = getattr(cpu, '_select_reg_class', None)
    if not read or not scalar or any(scalar(r) is not ctypes.c_uint64 for r in registers):
        return lambda: cpu.reg_read_batch(registers)

    count = len(registers)
    ids = (ctypes.c_int * count)(*registers)
    values = (ctypes.c_uint64 * count)()
    pointers = (ctypes.c_void_p * count)(*(
        ctypes.addressof(values) + i * ctypes.sizeof(ctypes.c_uint64) for i in range(count)))
    length = ctypes.c_int(count)

    def snapshot():
        status = read(ids, pointers, length)
        if status:
            raise UcError(status)
        return tuple(values[:])

    if snapshot() != cpu.reg_read_batch(registers):
        raise AssertionError('Unicorn GPR batch layout differs')
    return snapshot
