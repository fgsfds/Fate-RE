"""Compare original, placed and private renderer tails with an independent state model."""
from itertools import product
from struct import pack
from pathlib import Path
from hashlib import sha256
import argparse

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS)

from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations
from le_fixups import read_le_fixups, pointer_range
from bind_render_gameplay_finish import DATA, FUNCTIONS, MODEL, SECTIONS, verify_context, bind_section
ENTRY,SIZE,START,END,RAW_BIAS=0x2c48d,3376,0x2d133,0x2d1b4,0x25600
def checksum(blob):return sha256(blob).hexdigest()
STACK, SP, CALLER = 0x3ff000, 0x3ff200, 0x310000
GPRS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
INPUT = (0x4d3aa28e, 0xe17cd3a9, 0x8e3711a5, 0x8fb817ac,
         0xec78b9c1, 0x47efca43, 0x9d7a830c)
FLAGS = 0xed7
ARGUMENTS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
CLOBBERS = (0x98b4ea50, 0xfbf7fe32, 0x7f0807d8, 0x59a1017f)
D = {name.removeprefix('_frame_'): address for name, address in DATA.items()}
FIELDS = {'sync_error': 2, 'missed_packet': 1, 'text_message_timeout': 4,
          'totalclock': 4, 'view_scale_key': 1, 'view_scale_shift': 1}
CALLBACKS = {FUNCTIONS['draw_screen_text_']: ('text', 8, 0x4918d),
             FUNCTIONS['draw_status_banner_']: ('banner', 0, 0x39487),
             FUNCTIONS['nextpage_']: ('page', 0, 0x4abc4),
             FUNCTIONS['restoreinterpolations_']: ('restore', 0, 0x3462c)}
PAGES = ('sync_error', 'missed_packet', 'text_message_timeout', 'totalclock',
         'view_scale_key', 'view_scale_shift')


def raw(value, width):
    return value & ((1 << (8 * width)) - 1)


def signed_dword(value):
    return (value ^ 0x80000000) - 0x80000000


def fixtures():
    cases = [dict(zip(PAGES, (sync, missed, timeout, tick, key, shift)), mutations={})
             for sync, missed, (timeout, tick), key, shift in product(
                 (0, 1, 0x8000), (0, 1, 0xff),
                 ((10, 9), (10, 10), (10, 11), (0x80000000, 0x7fffffff),
                  (0x7fffffff, 0x80000000), (0xffffffff, 0)),
                 (0, 1, 0xff), (0, 1, 0xfe))]
    seed = dict(sync_error=1, missed_packet=1, text_message_timeout=33,
                totalclock=30, view_scale_key=0, view_scale_shift=0xa6)
    cases.extend(dict(seed, mutations=changes) for changes in (
        {'sync': {'missed_packet': 0, 'text_message_timeout': 0}},
        {'sync': {'missed_packet': 0x80}, 'miss': {'totalclock': 33}},
        {'miss': {'text_message_timeout': 32, 'totalclock': 31}},
        {'banner': {'view_scale_key': 1}, 'page': {'view_scale_key': 0}},
        {'page': {'view_scale_key': 0x80, 'view_scale_shift': 0xff}},
        {'page': {'view_scale_key': 1}, 'restore': {'view_scale_shift': 0x35, 'view_scale_key': 1}},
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

    def call(label, registers=(), stack=()):
        trace.append(('call', label, registers, stack))
        state.update({key: raw(value, FIELDS[key]) for key, value in case['mutations'].get(label, {}).items()})

    if read('sync_error') != 0:
        call('sync', (68, 84, 31, 0), (D['out_of_sync_text'], 0))
    if read('missed_packet') != 0:
        call('miss', (68, 92, 31, 0), (D['missed_packet_text'], 0))
    if signed_dword(read('text_message_timeout')) > signed_dword(read('totalclock')):
        call('banner')
    call('page')
    if read('view_scale_key') != 0:
        write('view_scale_key', 0)
        write('view_scale_shift', read('view_scale_shift') ^ 1)
    call('restore')
    return state, trace


def replay(program, case, exe, private):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x1000, 0x311000)
    cpu.mem_map(STACK, 0x1000)
    cpu.mem_write(START, program)
    if not private:
        cpu.mem_write(END, exe[RAW_BIAS + END:RAW_BIAS + 0x2d1bd])
    frame = bytearray((i * 31 + 29) & 255 for i in range(0x54 + 32))
    frame[0x54:0x6c] = pack('<6I', INPUT[6], INPUT[5], INPUT[4], INPUT[2], INPUT[1], CALLER)
    frame = bytes(frame)
    cpu.mem_write(SP, frame)
    cpu.reg_write(UC_X86_REG_ESP, SP)
    cpu.reg_write(UC_X86_REG_EFLAGS, FLAGS)
    for register, value in zip(GPRS, INPUT):
        cpu.reg_write(register, value)
    if private:
        assert program[:2] == b'\x53\x51' and program[-3:] == b'\x59\x5b\xc3'
        cpu.mem_write(CALLER, b'\xe8' + pack('<i', START - CALLER - 5))
    for address, (_, cleanup, ret) in CALLBACKS.items():
        size = 3 if cleanup else 1
        ret_bytes = exe[RAW_BIAS + ret:RAW_BIAS + ret + size]
        assert ret_bytes == (b'\xc2\x08\0' if cleanup else b'\xc3')
        cpu.mem_write(address, ret_bytes)

    guards = {D[name]-5: bytearray((i * 19 + n * 23 + 47) & 255 for i in range(width + 10))
              for n, (name, width) in enumerate(FIELDS.items())}

    def place(values):
        for name, value in values.items():
            width = FIELDS[name]
            guards[D[name]-5][5:5+width] = raw(value, width).to_bytes(width, 'little')

    place({name: case[name] for name in FIELDS})
    for address, memory in guards.items():
        cpu.mem_write(address, bytes(memory))
    trace = []

    def memory_hook(uc, access, address, size, value, data):
        if STACK <= address < STACK + 0x1000:
            return
        if access == UC_MEM_READ:
            trace.append(('read', address, size, int.from_bytes(uc.mem_read(address, size), 'little')))
        else:
            trace.append(('write', address, size, raw(value, size)))

    def call_hook(uc, address, size, data):
        if address not in CALLBACKS:
            return
        label, num, _ = CALLBACKS[address]
        esp = uc.reg_read(UC_X86_REG_ESP)
        assert esp == SP - (12 if private else 0) - 4 - num
        get = lambda at: int.from_bytes(uc.mem_read(at, 4), 'little')
        ret = get(esp)
        assert START + 5 <= ret <= START + len(program)
        assert bytes(uc.mem_read(ret - 5, 5)) == b'\xe8' + pack('<i', address - ret)
        registers = tuple(uc.reg_read(reg) for reg in ARGUMENTS) if num else ()
        args = tuple(get(esp + 4 + i) for i in range(0, num, 4))
        if label == 'text':
            label = {D['out_of_sync_text']: 'sync', D['missed_packet_text']: 'miss'}[args[0]]
        trace.append(('call', label, registers, args))
        for field, value in case['mutations'].get(label, {}).items():
            width = FIELDS[field]
            uc.mem_write(D[field], raw(value, width).to_bytes(width, 'little'))
        for reg, value in zip(ARGUMENTS if num else ARGUMENTS[:1], CLOBBERS):
            uc.reg_write(reg, value)
        uc.reg_write(UC_X86_REG_EFLAGS, FLAGS)

    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory_hook)
    cpu.hook_add(UC_HOOK_CODE, call_hook)
    stop = CALLER + 5 if private else END
    cpu.emu_start(CALLER if private else START, stop, count=170)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == SP
    assert bytes(cpu.mem_read(SP, len(frame))) == frame
    states, expected_trace = expected(case)
    assert trace == expected_trace, (case, trace, expected_trace, private)
    place(states)
    assert all(bytes(cpu.mem_read(at, len(data))) == data for at, data in guards.items())
    registers = tuple(cpu.reg_read(reg) for reg in GPRS)
    assert registers[4:] == INPUT[4:]
    flags = cpu.reg_read(UC_X86_REG_EFLAGS)
    if private:
        assert registers[1:3] == INPUT[1:3]
        after_return = registers
    else:
        cpu.emu_start(END, CALLER, count=10)
        assert cpu.reg_read(UC_X86_REG_EIP) == CALLER
        assert cpu.reg_read(UC_X86_REG_ESP) == SP + 0x6c
        after_return = tuple(cpu.reg_read(reg) for reg in GPRS)
        assert after_return == (registers[0], INPUT[1], INPUT[2], registers[3], *INPUT[4:])
    return registers, flags, trace, after_return


def main(exe_path,obj_path):
    exe=exe_path.read_bytes();assert checksum(exe)==TARGET_SHA256
    owner=exe[ENTRY+RAW_BIAS:ENTRY+RAW_BIAS+SIZE]
    assert checksum(owner)=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(exe)['pointers'];owner_refs=pointer_range(pointers,ENTRY,SIZE)
    assert len(owner_refs)==217
    obj=obj_path.read_bytes();verify_context(obj)
    name,a,b,address=SECTIONS[0]
    body,fields=bind_section(obj,name,address,{})
    assert len(body)==129 and len(fields)==9
    verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
    at=address-ENTRY
    mixed=bytearray(owner);mixed[at:at+len(body)]=body
    refs={p:v for p,v in owner_refs.items() if not at<=p<at+len(body)}
    refs.update({at+p:v+0x80000 for p,v in fields.items()})
    assert mixed==owner and refs==owner_refs
    original=owner[START-ENTRY:END-ENTRY];placed=bytes(mixed[START-ENTRY:END-ENTRY])
    private,_=bind_leaf_details(obj,'render_gameplay_finish_',DATA,address=START,functions=FUNCTIONS)
    assert len(private)==134 and len(MODEL['branches'])==4
    cases=fixtures()
    counts={name:0 for name in ('sync','miss','banner','page','restore','toggle')}
    for case in cases:
        registers,flags,trace,owner_return=replay(original,case,exe,False)
        assert replay(placed,case,exe,False)==(registers,flags,trace,owner_return)
        assert replay(private,case,exe,True)==(owner_return,flags,trace,owner_return)
        for event in trace:
            if event[0]=='call':counts[event[1]]+=1
            if event[0:2]==('write',D['view_scale_shift']):counts['toggle']+=1
    assert len(cases)==492
    assert list(counts.values())==[330,329,166,492,492,326]
    print('PASS:129 C finish bytes,9 DATA,5 calls,4 branches;3376 owner bytes/217 LE exact;492 original/placed/private CALL cases;guarded frame and owner epilogue,RET8/plain RET callback ABI stubs')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
