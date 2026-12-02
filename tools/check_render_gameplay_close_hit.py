"""Check original, placed and real-CALL private close-hit behavior against a scalar model."""
from itertools import product
from struct import pack
from pathlib import Path
from hashlib import sha256
import argparse

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS)

from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups,pointer_range
from bind_render_gameplay_close_hit import DATA,FUNCTIONS,MODEL,SECTIONS,verify_context,bind_section
ENTRY,SIZE,START,END,RAW_BIAS=0x2c48d,3376,0x2cd2a,0x2cde6,0x25600
def checksum(blob):return sha256(blob).hexdigest()
STACK, SP, CALLER = 0x3ff000, 0x3ff200, 0x310000
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EFLAGS)
INPUT = (0x4d3aa28e, 0xe17cd3a9, 0x8e3711a5, 0x8fb817ac,
         0xec78b9c1, 0x47efca43, 0x9d7a830c, 0xed7)
ARGUMENTS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
CLOBBERS = (0x98b4ea50, 0xfbf7fe32, 0x7f0807d8, 0x59a1017f)
D = {name.removeprefix('_close_hit_'): address for name, address in DATA.items()}
FIELDS = {'tile': 2, 'frame': 2, 'last_tick': 4, 'totalclock': 4,
          'bottom': 4, 'right': 4, 'top': 4, 'left': 4}
MASK = 0xffffffff
CALLBACKS = {FUNCTIONS['play_sound_']: ('sound', 0, 0x3526b, 0x2cd5b),
             FUNCTIONS['rotatesprite_']: ('draw', 32, 0x573a9, 0x2cda9)}


def raw(value, width):
    return value & ((1 << (8 * width)) - 1)


def signed(value, width):
    pivot = 1 << (8 * width - 1)
    return (raw(value, width) ^ pivot) - pivot


def fixtures():
    seed = dict(left=13, top=29, right=311, bottom=190, mutations={})
    cases = [dict(seed, tile=tile, frame=frame, last_tick=last_tick, totalclock=now)
             for tile, frame, (last_tick, now) in product(
                 (0, 0x323, 0xffff, 0x8000, 0x7fff),
                 (-32768, -1, 0, 3, 4, 32767),
                 ((0xffffffff, 150), (100, 112), (100, 113), (0xfffffff8, 6),
                  (200, 199), (0x80000000, 0), (0, 0x7fffffff)))]
    first = dict(seed, tile=0x323, frame=0, last_tick=MASK, totalclock=100)
    cases.extend(dict(first, mutations=mutations) for mutations in (
        {'sound': {'tile': 0, 'frame': -32768, 'left': -2, 'bottom': 700, 'totalclock': 113}},
        {'sound': {'frame': 4, 'last_tick': 12, 'tile': 0x327}},
        {'sound': {'tile': 0x7fff, 'frame': 3, 'bottom': 720, 'right': 640, 'totalclock': 112}},
        {'draw': {'frame': 0x7fff, 'last_tick': 0xfffffff2, 'totalclock': 0}},
        {'draw': {'frame': 0xffff, 'last_tick': 0xfffffffe, 'totalclock': 12}},
        {'draw': {'last_tick': 0xfffffffe, 'totalclock': 10}},
        {'draw': {'last_tick': 0x80000000, 'totalclock': 0, 'tile': 0}},
        {'sound': {'frame': 1, 'tile': 0x362, 'bottom': 405, 'top': 21},
         'draw': {'frame': 17, 'last_tick': 12, 'totalclock': 25}},
    ))
    return cases


def expected(case):
    state = {name: raw(case[name], width) for name, width in FIELDS.items()}
    trace = []

    def read(name):
        value, width = state[name], FIELDS[name]
        trace.append(('read', D[name], width, value))
        return value

    def write(name, value):
        width = FIELDS[name]
        state[name] = raw(value, width)
        trace.append(('write', D[name], width, state[name]))

    def call(label, registers, stack=()):
        trace.append(('call', label, registers, stack))
        state.update({key: raw(value, FIELDS[key]) for key, value in case['mutations'].get(label, {}).items()})

    if read('tile') == 0:
        return state, trace, False, False
    if read('last_tick') == MASK:
        write('last_tick', read('totalclock'))
        call('sound', (0x5e, 0, 0, 0))
    frame = signed(read('frame'), 2)
    if frame > 3:
        write('tile', 0)
        write('frame', 0)
        write('last_tick', MASK)
        return state, trace, False, True
    bottom, right, top, left = (read(name) for name in ('bottom', 'right', 'top', 'left'))
    tile = (frame + signed(read('tile'), 2)) & MASK
    call('draw', (160 << 16, 100 << 16, 0x40000, 0), (tile, 0, 0, 2, left, top, right, bottom))
    elapsed = signed(read('totalclock') - read('last_tick'), 4)
    if elapsed > 12:
        write('frame', read('frame') + 1)
        write('last_tick', read('totalclock'))
    return state, trace, True, False


def replay(program, case, exe, private):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x1000, 0x311000)
    cpu.mem_map(STACK, 0x1000)
    cpu.mem_write(START, program)
    frame = bytes((i * 31 + 29) & 255 for i in range(0x54 + 24))
    cpu.mem_write(SP, frame)
    cpu.reg_write(UC_X86_REG_ESP, SP)
    for register, value in zip(REGS, INPUT):
        cpu.reg_write(register, value)
    if private:
        cpu.mem_write(CALLER, b'\xe8' + pack('<i', START - CALLER - 5))
    for address, (_, cleanup, ret, _) in CALLBACKS.items():
        size = 1 if not cleanup else 3
        ret_bytes = exe[RAW_BIAS + ret:RAW_BIAS + ret + size]
        assert ret_bytes == (b'\xc3' if not cleanup else b'\xc2\x20\0')
        cpu.mem_write(address, ret_bytes)

    blocks = ((D['tile'] - 5, 12), (D['last_tick'] - 9, 24),
              (D['bottom'] - 7, 28), (D['totalclock'] - 5, 15))
    guards = {base: bytearray((i * 19 + n * 23 + 47) & 255 for i in range(size))
              for n, (base, size) in enumerate(blocks)}

    def place(values):
        for name, value in values.items():
            address, width = D[name], FIELDS[name]
            base = next(block for block, data in guards.items() if block <= address < block + len(data))
            at = address - base
            guards[base][at:at + width] = raw(value, width).to_bytes(width, 'little')

    place({name: case[name] for name in FIELDS})
    for address, memory in guards.items():
        cpu.mem_write(address, bytes(memory))
    trace = []; returns = []

    def memory_hook(uc, access, address, size, value, data):
        if private and address==SP-4 and size==4:
            returns.append((uc.reg_read(UC_X86_REG_EIP),access))
        if STACK <= address < STACK + 0x1000:
            return
        if access == UC_MEM_READ:
            trace.append(('read', address, size, int.from_bytes(uc.mem_read(address, size), 'little')))
        else:
            trace.append(('write', address, size, raw(value, size)))

    def call_hook(uc, address, size, data):
        if address not in CALLBACKS:
            return
        label, num, ret, caller = CALLBACKS[address]
        esp = uc.reg_read(UC_X86_REG_ESP)
        assert esp == SP - (4 if private else 0) - 4 - num
        get = lambda at: int.from_bytes(uc.mem_read(at, 4), 'little')
        assert get(esp) == caller
        registers = tuple(uc.reg_read(reg) for reg in ARGUMENTS)
        args = tuple(get(esp + 4 + i) for i in range(0, num, 4))
        trace.append(('call', label, registers, args))
        for field, value in case['mutations'].get(label, {}).items():
            width = FIELDS[field]
            uc.mem_write(D[field], raw(value, width).to_bytes(width, 'little'))
        for reg, value in zip(ARGUMENTS, CLOBBERS):
            uc.reg_write(reg, value)

    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory_hook)
    cpu.hook_add(UC_HOOK_CODE, call_hook)
    stop = CALLER + 5 if private else END
    cpu.emu_start(CALLER if private else START, stop, count=170)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == SP
    assert bytes(cpu.mem_read(SP, len(frame))) == frame
    states, expected_trace, drawn, cleared = expected(case)
    if private:
        advanced=drawn and any(e[0:3]==('write',D['frame'],2) for e in expected_trace)
        assert returns==[(CALLER,UC_MEM_WRITE),(START+(160 if advanced else 187),UC_MEM_READ)]
    assert trace == expected_trace, (case, trace, expected_trace, private)
    place(states)
    assert all(bytes(cpu.mem_read(at, len(data))) == data for at, data in guards.items())
    regs = tuple(cpu.reg_read(reg) for reg in REGS)
    assert regs[4] == INPUT[4] and regs[5] == (0 if cleared else INPUT[5])
    assert regs[6] == (INPUT[6] if private or not drawn else
                       raw(case['mutations'].get('sound', {}).get('bottom', case['bottom']), 4))
    return regs, trace



def main(exe_path,obj_path):
    exe=exe_path.read_bytes();assert checksum(exe)==TARGET_SHA256
    owner=exe[ENTRY+RAW_BIAS:ENTRY+RAW_BIAS+SIZE]
    assert checksum(owner)=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(exe)['pointers'];owner_refs=pointer_range(pointers,ENTRY,SIZE)
    assert len(owner_refs)==217
    obj=obj_path.read_bytes();verify_context(obj)
    mixed=bytearray(owner);refs=dict(owner_refs);claimed=set();total=data=calls=0
    for name,a,b,address in SECTIONS:
        body,fields=bind_section(obj,name,address,{})
        at=address-ENTRY
        assert body==owner[at:at+len(body)] and not claimed.intersection(range(at,at+len(body)))
        claimed.update(range(at,at+len(body)))
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
        calls+=sum(relative for site,_,relative,_ in MODEL['fixups'] if a<=site<b)
        refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
        refs.update({at+p:v+0x80000 for p,v in fields.items()})
    assert (total,data,calls)==(169,17,2) and mixed==owner and refs==owner_refs
    assert FUNCTIONS['play_sound_']==0x34f79 and exe[0x34f76+RAW_BIAS:0x34f79+RAW_BIAS]==bytes.fromhex('c20800')
    for address,code in ((0x35265,'83c4085d5f5ec3'),(0x573a3,'83c4045d5f5ec22000')):
        body=bytes.fromhex(code);assert exe[address+RAW_BIAS:address+RAW_BIAS+len(body)]==body
    original=owner[START-ENTRY:END-ENTRY];placed=bytes(mixed[START-ENTRY:END-ENTRY])
    private,_=bind_leaf_details(obj,'render_gameplay_close_hit_',DATA,address=START,functions=FUNCTIONS)
    assert len(private)==188
    counts={'sound':0,'draw':0,'reset':0,'advance':0,'inactive':0}
    cases=fixtures()
    for case in cases:
        first,ordered=replay(original,case,exe,False)
        placed_regs,placed_trace=replay(placed,case,exe,False)
        private_regs,private_trace=replay(private,case,exe,True)
        assert placed_trace==private_trace==ordered and placed_regs==first
        assert private_regs[:6]==first[:6] and private_regs[7:]==first[7:]
        for event in ordered:
            if event[0]=='call':counts[event[1]]+=1
        if any(e[0:3]==('write',D['tile'],2) for e in ordered):counts['reset']+=1
        elif any(e[0:3]==('write',D['frame'],2) for e in ordered):counts['advance']+=1
        if len(ordered)==1:counts['inactive']+=1
    assert len(cases)==218 and [counts[k] for k in ('sound','draw','reset','advance')]==[32,119,57,52]
    print('PASS:169 C close-hit bytes,17 DATA,2 calls,1 branch;3376 owner bytes/217LE exact;218 original/placed/private CALL cases,32 sounds/119 draws/57 resets/52 advances;actual RET/RET32 cleanup and guarded frame;callback bodies ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
