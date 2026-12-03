"""Independent input, owner-state and print-call oracle. All eight callees are stubbed."""
from dataclasses import dataclass
import json
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
)

import argparse
from hashlib import sha256
import verify_c_leaf
from verify_c_leaf import verify_leaf_relocations, TARGET_SHA256
import bind_apply_video as video
from le_fixups import read_le_fixups, pointer_range
from verify_assembly_suite import verify_pointer_operands
ENTRY, END, RAW_BIAS, DATA_BIAS = 0x37136, 0x374b8, 0x25600, 0x80000
from check_start_hook import image

STACK, STOP = 0x3ff000, 0x3fff00
WIDTH, HEIGHT, MODE, SELECTED, COUNT = 0x92d74, 0x92d78, 0x92d70, 0x1f3d54, 0x1f3d56
EVENTS = {
    0x6f5bd: 'cursor', 0x6f2e7: 'window', 0x6f1bf: 'background', 0x6f42c: 'clear',
    0x6f25d: 'color', 0x36b0e: 'print', 0x36f73: 'prompt', 0x62edf: 'key',
}
TEXT = {
    'switch': '\x1b TAB \x1a',
    'enter': 'Press ENTER to use the highlighted video',
    'escape': 'mode and resolution or ESC to use the default',
    'default': 'of %s @ %dx%d',
    'arrows': ' Use the UP/DOWN arrow keys ',
    'mode': '   to select a video mode   ',
    'resolution': 'to select a video resolution',
}
NAMES = ('CHAIN', 'VESA', 'SCREENBUFFER', 'TSENG', 'PARADISE', 'S3CHIPSET')
STOCK = (((320, 200), (360, 360), (400, 400)), ((320, 200), (640, 480)))
SCRAMBLED = (((-111, -222), (70, -101), (13, 27)), ((19, -300), (-31, 42)))
SCRAMBLED_TABLES = {
    0x92d48: (13, -111, 70), 0x92d4e: (-101, 27, -222), 0x92d54: (1, 2, 2, 0, 0, 1),
    0x92d60: (-31, 19), 0x92d64: (-300, 42), 0x92d68: (1, 0, 0, 1),
}
PRESERVE = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI,
            UC_X86_REG_EDI, UC_X86_REG_EBP)
PATTERN = bytes((index * 37 + 5) % 256 for index in range(16))


@dataclass(frozen=True)
class Case:
    name: str
    mode: int
    width: int
    height: int
    selected: int
    keys: tuple
    count: int = 0
    scrambled: bool = False

    @property
    def dims(self):
        return SCRAMBLED if self.scrambled else STOCK

    @property
    def state(self):
        return self.mode, self.width, self.height, self.selected, self.count


def signed(value, bits):
    value &= (1 << bits) - 1
    return value - ((value >> (bits - 1)) << bits)


def prompt_stub(mode, width, height, selected, count, dims):
    if not 0 <= mode < 6:
        return selected, count
    choices = dims[mode] if mode < 2 else ((320, 200),)
    selected = min(selected, len(choices) - 1)
    for index, pair in enumerate(choices):
        if (width, height) == pair:
            selected = index
    return selected, len(choices)


def prediction(case):
    mode, width, height, selected, count = case.state
    saved_mode, saved_width, saved_height = (signed(n, 16) for n in case.state[:3])
    calls = [
        ('cursor', 0), ('window', 3, 1, 25, 80), ('background', 0), ('clear', 2),
        ('print', -1, 10, TEXT['switch']), ('print', -1, 19, TEXT['enter']),
        ('print', -1, 20, TEXT['escape']),
        ('print', -1, 21, TEXT['default'], NAMES[saved_mode], saved_width, saved_height),
    ]
    stores = []
    keys = iter(case.keys)
    resolution_focus = False

    def store(at, bits, value):
        stores.append((at, bits // 8, value % (1 << bits)))
        return value

    def next_key():
        value = next(keys)
        calls.append(('key', value))
        return value

    def update_dimensions():
        if 0 <= mode < 6:
            pair = case.dims[mode][selected] if mode < 2 else (320, 200)
            return store(WIDTH, 32, pair[0]), store(HEIGHT, 32, pair[1])
        return width, height

    while True:
        calls.extend([
            ('background', 0), ('color', 11), ('color', 13 if resolution_focus else 10),
            ('print', -1, 1, TEXT['arrows']),
            ('print', -1, 2, TEXT['resolution' if resolution_focus else 'mode']),
            ('prompt', int(not resolution_focus), mode, width, height, selected, count),
        ])
        selected, count = prompt_stub(mode, width, height, selected, count, case.dims)
        key = next_key()
        if key == 0:
            scan = next_key()
            if scan in (0x4b, 0x4d):
                resolution_focus = scan == 0x4d
            elif scan in (0x48, 0x50):
                step = -1 if scan == 0x48 else 1
                if resolution_focus:
                    selected = store(SELECTED, 16, signed(selected + step, 16))
                    if step == -1 and selected < 0:
                        selected = store(SELECTED, 16, 0)
                    if step == 1 and selected >= count:
                        selected = store(SELECTED, 16, signed(count - 1, 16))
                    width, height = update_dimensions()
                else:
                    mode = store(MODE, 32, signed(mode + step, 32))
                    if step == -1 and mode < 0:
                        mode = store(MODE, 32, 5)
                    if step == 1 and mode >= 6:
                        mode = store(MODE, 32, 0)
        elif key == 9:
            resolution_focus = not resolution_focus
        elif key == 13:
            width, height = update_dimensions()
            break
        elif key == 27:
            mode = store(MODE, 32, saved_mode)
            width = store(WIDTH, 32, saved_width)
            height = store(HEIGHT, 32, saved_height)
            break

    assert next(keys, None) is None
    calls.extend([('background', 0), ('color', 14), ('clear', 2)])
    return calls, stores, (mode, width, height, selected, count)


def execute(memory, code, case, table_reads=None):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0, len(memory))
    uc.mem_write(0, memory)
    uc.mem_write(ENTRY, code)
    for address in EVENTS:
        uc.mem_write(address, b'\xc3')
    uc.mem_write(STACK, pack('<I', STOP) + PATTERN)
    uc.mem_write(STACK - 128, PATTERN)

    def get(address, fmt='i'):
        size = 2 if fmt == 'h' else 4
        return unpack('<' + fmt, uc.mem_read(address, size))[0]

    def put(address, value, fmt='i'):
        uc.mem_write(address, pack('<' + fmt, value))

    def state():
        return get(MODE), get(WIDTH), get(HEIGHT), get(SELECTED, 'h'), get(COUNT, 'h')

    for address, value in zip((MODE, WIDTH, HEIGHT, SELECTED, COUNT), case.state):
        put(address, value, 'h' if address in (SELECTED, COUNT) else 'i')
    if case.scrambled:
        for address, entries in SCRAMBLED_TABLES.items():
            uc.mem_write(address, pack('<' + 'h' * len(entries), *entries))

    def string(address):
        return bytes(uc.mem_read(address, 80)).split(b'\0', 1)[0].decode('ascii')

    seed = dict(zip(PRESERVE, (0x1255bf6b, 0x9233fffe, 0x377abf6b,
                               0xefc86da7, 0x144c2323, 0xb9954e03)))
    for reg, value in seed.items():
        uc.reg_write(reg, value)
    uc.reg_write(UC_X86_REG_EAX, 0x9988ff22)
    uc.reg_write(UC_X86_REG_ESP, STACK)
    keys = iter(case.keys)
    calls, stores = [], []
    owner_trace = []

    def called(emulator, address, _size, _user):
        name = EVENTS.get(address)
        if name is None:
            assert ENTRY <= address < ENTRY + len(code), hex(address)
            owner_trace.append(address)
            return
        eax = emulator.reg_read(UC_X86_REG_EAX)
        sp = emulator.reg_read(UC_X86_REG_ESP)
        result = 0xc78e1b27
        if name == 'window':
            args = tuple(signed(emulator.reg_read(reg), 16) for reg in
                         (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
            for reg in (UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX):
                emulator.reg_write(reg, 0xb36b00ff)
        elif name in ('cursor', 'clear', 'color'):
            args = (signed(eax, 16),)
        elif name == 'background':
            args = (signed(eax, 32),)
        elif name == 'print':
            form = string(get(sp+12, 'I'))
            args = (get(sp+4), get(sp+8), form)
            if form == TEXT['default']:
                args += (string(get(sp+16, 'I')), get(sp+20), get(sp+24))
        elif name == 'prompt':
            values = state()
            args = (signed(eax, 16), *values)
            selected, count = prompt_stub(*values, case.dims)
            put(SELECTED, selected, 'h')
            put(COUNT, count, 'h')
        else:
            result = next(keys)
            args = (result,)
        calls.append((name, *args))
        emulator.reg_write(UC_X86_REG_EAX, result)
        # These callees have no arithmetic-flags preservation contract.
        # Vary all six arithmetic flags, retaining DF and control bits.
        flags = emulator.reg_read(UC_X86_REG_EFLAGS)
        poison = (0x8d5, 0, 0x881, 0x54)[len(calls) % 4]
        emulator.reg_write(UC_X86_REG_EFLAGS, (flags & ~0x8d5) | poison)
        # Execute the physical stub RET: do not emulate its stack cleanup.
        caller = get(sp, 'I')
        assert ENTRY <= caller - 5 < caller <= ENTRY + len(code)
        assert bytes(emulator.mem_read(caller - 5, 1)) == b'\xe8'
        delta = get(caller - 4)
        assert caller + delta == address
        assert bytes(emulator.mem_read(address, 1)) == b'\xc3'

    def wrote(_emulator, _access, address, size, value, _user):
        if address in (MODE, WIDTH, HEIGHT, SELECTED, COUNT):
            assert size == (2 if address in (SELECTED, COUNT) else 4)
            stores.append((address, size, value % (1 << (8 * size))))
        else:
            assert STACK - 64 <= address < address + size <= STACK, (hex(address), size)

    def read_table(_emulator, _access, address, size, _value, _user):
        base=ENTRY-video.MODEL['table_prefix']
        if base<=address<ENTRY:
            assert size==4 and (address-base)%4==0
            if table_reads is not None:table_reads.add(address-base)

    uc.hook_add(UC_HOOK_MEM_READ, read_table)
    uc.hook_add(UC_HOOK_CODE, called)
    uc.hook_add(UC_HOOK_MEM_WRITE, wrote)
    uc.emu_start(ENTRY, STOP, timeout=1_000_000, count=4000)
    assert code[-1:] == b'\xc3'
    assert owner_trace[-1] == ENTRY + len(code) - 1
    assert uc.reg_read(UC_X86_REG_EIP) == STOP
    assert uc.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(uc.reg_read(reg) == value for reg, value in seed.items())
    assert bytes(uc.mem_read(STACK + 4, len(PATTERN))) == PATTERN
    assert bytes(uc.mem_read(STACK - 128, len(PATTERN))) == PATTERN
    assert next(keys, None) is None
    return calls, stores, state()


def cases():
    up, down, left, right = (0, 0x48), (0, 0x50), (0, 0x4b), (0, 0x4d)
    for mode in range(6):
        for setup, role in (((), 'mode'), ((9,), 'resolution'), (right, 'right-focus')):
            for keys, action in ((up, 'up'), (down, 'down'), (left, 'left'), (right, 'right')):
                yield Case(f'{mode}-{role}-{action}', mode, 833, 611, 0, setup + keys + (13,))
        yield Case(f'{mode}-enter', mode, 833, 611, mode+2, (13,))
        yield Case(f'{mode}-ignored', mode, 833, 611, 2, (1, 8, 10, 12, 14, 0xe0, 255, 0, 0x49, 0, 0x4c,
                                                          0, 0x4e, 0, 0x51, 9, 9, 27))
    yield Case('upper-clamp-chain', 0, 400, 400, 0, right + down + down + (13,))
    yield Case('upper-clamp-vesa', 1, 640, 480, 0, right + down + (13,))
    yield Case('escape-signed-word-snapshots', 0x10001, 0x18001, 0x1ffff, 0,
               down + right + down + (27,))
    yield Case('invalid-mode-enter', -65531, 833, 611, 2, (13,), 3)
    yield Case('invalid-mode-resolution', 65536, 833, 611, 1, right + up + down + (13,), 3)
    yield Case('signed-dword-wrap-on-up', -2147483648, 833, 611, 1, up + (13,), 3)
    yield Case('signed-words-and-pair-stride-chain', 0, 833, 611, 0, right + down + down + up + (13,),
               scrambled=True)
    yield Case('signed-words-and-pair-stride-vesa', 1, 833, 611, 0, right + down + (13,), scrambled=True)
    yield Case('pending-negative-character', 2, 833, 611, 1, (0xffffffff, 27))
    yield Case('cancel-keeps-selected-resolution', 0, 360, 360, 1, right + down + (27,))


def assert_observation(expected, observed):
    for key, e, a in zip(('calls', 'writes', 'final state'), expected, observed):
        assert e == a, (key, e, a)


def streams(reference, build):
    memory = image(reference)
    original = reference[ENTRY+RAW_BIAS:END+RAW_BIAS]
    pointers = read_le_fixups(reference)['pointers']
    owner = pointer_range(pointers, ENTRY, END-ENTRY)
    code_sites = {0x22a:0x370ee, 0x301:0x37106, 0x333:0x3711e}
    assert len(owner) == 49
    assert {site:owner[site] for site in code_sites} == code_sites
    verify_pointer_operands(original, owner, set(owner)-set(code_sites))
    table_targets = []
    for at in (0x370ee,0x37106,0x3711e):
        raw = reference[at+RAW_BIAS:at+RAW_BIAS+24]
        sites = pointer_range(pointers, at, 24)
        assert set(sites) == set(range(0,24,4))
        assert all(ENTRY <= target < END for target in sites.values())
        verify_pointer_operands(raw, sites)
        table_targets.append([sites[site] for site in sorted(sites)])
    assert table_targets[1] == table_targets[2]
    blob = (build/'applyvid.obj').read_bytes()
    video.verify_context(blob)
    generated, private_tables = video.bind_private(blob)
    placed = bytearray(memory[ENTRY:END])
    total = data = calls = codes = 0
    for symbol,a,b,address in video.SECTIONS:
        code_bindings={}
        raw,refs = video.bind_section(blob, symbol, address, code_bindings)
        assert raw == original[address-ENTRY:address-ENTRY+len(raw)]
        verify_leaf_relocations(raw, refs, pointers, address, code_bindings=code_bindings)
        loaded = bytearray(raw)
        for site,target in refs.items():
            loaded[site:site+4] = pack('<I', target+(0x10000 if site in code_bindings else DATA_BIAS))
        placed[address-ENTRY:address-ENTRY+len(raw)] = loaded
        total += len(raw); data += len(refs)-len(code_bindings); codes += len(code_bindings)
        calls += sum(a <= site < b and relative for site,_,relative,_ in video.MODEL['fixups'])
    assert (total,data,calls,codes) == (651,35,21,3)
    assert placed == memory[ENTRY:END]
    # Compare the private table translation to every original CODE slot before
    # executing it. Production retains the original data prefix.
    prefix=video.MODEL['table_prefix'];base=ENTRY-prefix
    for offset,size,address in video.MODEL['tables']:
        for site in range(offset,offset+size,4):
            private_target=int.from_bytes(private_tables[site:site+4],'little')-base
            assert video.MODEL['code_targets'][str(private_target)]==pointers[address+site-offset]
    private_memory=bytearray(memory)
    private_memory[base:ENTRY]=private_tables
    return memory, (('original',memory[ENTRY:END],memory),
        ('private',generated,bytes(private_memory)),('placed',bytes(placed),memory)), table_targets


def main(exe, build):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    reference = exe.read_bytes()
    assert sha256(reference).hexdigest() == TARGET_SHA256
    memory, variants, table_targets = streams(reference, build)
    tested = []
    coverage={name:set() for name,_,_ in variants}
    for case in cases():
        expected = prediction(case)
        for name,code,stream_memory in variants:
            try:
                assert_observation(expected, execute(stream_memory,code,case,coverage[name]))
            except AssertionError as error:
                raise AssertionError(f'{case.name} {name}: {error}') from error
        tested.append(case.name)
    expected_slots=set(range(0,video.MODEL['table_prefix'],4))
    assert all(slots==expected_slots for slots in coverage.values()),coverage
    mutations = []
    for name,code,stream_memory in variants:
        case = Case('mutated-setup-hint',0,320,200,0,(27,))
        old = bytes.fromhex('68890a0800')
        assert code.count(old) == 1
        wrong = code.replace(old,bytes.fromhex('68910a0800'))
        assert execute(stream_memory,wrong,case)[0] != prediction(case)[0]
        mutations.append(name)
    table_mutations=[]
    case=Case('wrong-mode-table-slot',0,833,611,0,(0,0x4d,0,0x50,13),scrambled=True)
    base=ENTRY-video.MODEL['table_prefix']
    for name,code,stream_memory in variants:
        wrong=bytearray(stream_memory)
        wrong[base:base+4]=wrong[base+4:base+8]
        assert execute(bytes(wrong),code,case)!=prediction(case)
        table_mutations.append(name)
    report = dict(cases=tested,streams=[name for name,_,_ in variants],
        rejected_print_mutations=mutations,rejected_table_mutations=table_mutations,
        executed_table_slots={name:sorted(slots) for name,slots in coverage.items()},dispatch_tables=table_targets,
        placed_bytes=651,selected_data_sites=35,relative_calls=21,selected_code_sites=3,
        owner_data_sites=46,owner_code_sites=3,table_code_sites=18,
        scope='Eight callback bodies modeled; actual C3 returns, ordered owner writes, '
              'print/key trace, preserved GPRs, poisoned callback flags, owner C3 and bounded stack writes checked.')
    (build/'apply-video-behavior.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'PASS: {len(tested)} scalar/original/private/placed cases, three print and three table mutations; '
          '651 exact C bytes, 35 DATA sites, 3 CODE sites, 21 calls; real callback RET and stack guards')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args = parser.parse_args();main(args.exe,args.build)
