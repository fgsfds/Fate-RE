"""Replay original, placed and full private angle interpolation against a scalar oracle."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from struct import pack

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EIP, UC_X86_REG_EFLAGS)

from le_fixups import read_le_fixups
from bind_render_gameplay_angle import DATA, SECTIONS, bind_section, verify_context
import bind_render_camera_angle_sum as angle_sum
from check_render_gameplay_coordinates import add_flags
from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations

DATA_BASE,RAW_BIAS=0x80000,0x25600
OWNER,PHASE,MUL=(0x2c48d,0x2d1bd),(0x2c599,0x2c5e0),(0x2c5c4,0x2c5ca)
OWNER_SHA='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
SHA,PUBLIC=TARGET_SHA256,'render_gameplay_angle_'

STACK, F, CALLER, PRIVATE = 0x3ff000, 0x3ff400, 0x2e46f, 0x2c48d
GPRS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
INPUT = (0xac79d162, 0x7d24183a, 0xd853e096, 0, 0, 0x455bcdd7, 0xe1b1f30a)
FLAGS, ARITH, MASK = 0xed7, 0x8d5, 0xffffffff
CURRENT, PRIOR, RATIO, MODE = (DATA[name] for name in
                              ("_player_angle", "_previous_angle", "_smoothratio", "_player_mode"))


def signed(value, width):
    sign = 1 << (width - 1)
    return ((value & (sign * 2 - 1)) ^ sign) - sign


def dword(value):
    return pack("<I", value & MASK)


def cases():
    edges = ((0,0), (1023,0), (1024,0), (1025,0), (0,1023), (0,1024), (0,1025), (2047,0),
             (0,2047), (0x8000,0x7fff), (0x7fff,0x8000), (0xffff,0), (0,0xffff), (0x8000,0),
             (0,0x8000), (0x204,0x800))
    fractions = (0, 1, 32768, 65535, 65536, 0x80000000, 0x7fffffff, MASK)
    modes = (0, 1, 2, 3, 0x80, 0xff)
    fresh = (0, 1, 0x7fff, 0x8000, 0xfffe, 0xffff)
    for row, (now, prior) in enumerate(edges):
        for column, ratio in enumerate(fractions):
            i = row * len(fractions) + column
            yield (i % 16, now, prior, fresh[(row + column) % len(fresh)], ratio,
                   modes[i % len(modes)], (0x1020304 * i + 0x8354308a) & MASK)
    rng = Random(PHASE[0])
    for _ in range(64):
        yield (rng.randrange(16), rng.getrandbits(16), rng.getrandbits(16), rng.getrandbits(16),
               rng.getrandbits(32), rng.getrandbits(8), rng.getrandbits(32))


def oracle(case, private):
    index, current, previous, fresh, fraction, mode, zoom = case
    delta = (signed(current,16) + 1024 - signed(previous,16)) % 2048 - 1024
    product = delta * signed(fraction,32)
    scaled, high = (product >> 16) & MASK, (product >> 32) & MASK
    low_word_replacement = (high & 0xffff0000) | fresh
    angle = (low_word_replacement + scaled) & MASK
    trace = [("read", CURRENT + index*2, 2, current)]
    if not private:
        trace.append(("write", F+4, 4, zoom))
    trace.extend([("read", PRIOR + index*2, 2, previous), ("read", RATIO, 4, fraction),
                  ("read", PRIOR + index*2, 2, fresh), ("read", MODE + index, 1, mode),
                  ("write", F+0x50, 4, angle)])
    return trace, angle, scaled, high, low_word_replacement


def fixture_programs(exe, obj, sum_obj):
    assert sha256(exe).hexdigest() == SHA
    owner = exe[RAW_BIAS+OWNER[0]:RAW_BIAS+OWNER[1]]
    assert sha256(owner).hexdigest() == OWNER_SHA
    pointers = read_le_fixups(exe)["pointers"]
    original_refs = dict(pointers.between(*OWNER))
    assert len(original_refs) == 217
    verify_context(obj)
    cuts=SECTIONS
    def bind(name,dest):return bind_section(obj,name,dest,{})
    placed, placed_refs = bytearray(owner), dict(original_refs)
    count, fixups = 0, 0
    for name, lo, hi, dest in cuts:
        section, refs = bind(name, dest)
        assert len(section) == hi - lo
        offset = dest - OWNER[0]
        placed[offset:offset+len(section)] = section
        verify_leaf_relocations(section, refs, pointers, dest, code_bindings={})
        for site in tuple(placed_refs):
            if dest <= site < dest + len(section):
                del placed_refs[site]
        placed_refs.update((dest + site, DATA_BASE + value) for site,value in refs.items())
        count += len(section)
        fixups += len(refs)
    angle_sum.verify_context(sum_obj)
    name,lo,hi,dest=angle_sum.SECTIONS[0]
    body,refs=angle_sum.bind_section(sum_obj,name,dest,{})
    verify_leaf_relocations(body,refs,pointers,dest,code_bindings={})
    assert body==bytes.fromhex('01c2') and not refs
    placed[dest-OWNER[0]:dest-OWNER[0]+len(body)]=body
    count+=len(body)
    assert placed == owner and placed_refs == original_refs and (count, fixups) == (61,5)
    private, _ = bind_leaf_details(obj, PUBLIC, DATA, address=PRIVATE, functions={})
    assert len(private) == 86 and private[:3].hex() == "5389f1" and private[-2:].hex() == "5bc3"
    start, stop = (at - OWNER[0] for at in PHASE)
    call = exe[RAW_BIAS+CALLER:RAW_BIAS+CALLER+5]
    machine = Cs(CS_ARCH_X86, CS_MODE_32)
    i, = machine.disasm(call, CALLER)
    assert i.mnemonic == "call" and i.op_str == hex(PRIVATE)
    fmt = exe[RAW_BIAS+0x635bb:RAW_BIAS+0x635bb+641]
    cleanup, = (i for i in machine.disasm(fmt,0x635bb) if i.mnemonic == "add" and i.op_str == "esp, 0x4c")
    assert cleanup.bytes.hex() == "83c44c"
    return owner[start:stop], bytes(placed[start:stop]), private, call + bytes(cleanup.bytes), cleanup.address


def replay(program, case, caller, private):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x1000, 0x2f0000)
    cpu.mem_map(STACK, 0x1000)
    player, _, _, _, ratio, mode, zoom = case
    initial = (*INPUT[:3], zoom, player, *INPUT[5:])
    for reg,value in zip(GPRS,initial):
        cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_EFLAGS, FLAGS)
    cpu.reg_write(UC_X86_REG_ESP, F+8 if private else F)
    stack = bytearray((i * 57 + 29) & 255 for i in range(0x1000))
    cpu.mem_write(STACK,bytes(stack))
    trace, angle, scaled, high, partial = oracle(case,private)
    read_instructions = (0x03,0x10,0x1f,0x34,0x46) if private else (0x2c599,0x2c5aa,0x2c5b9,0x2c5ca,0x2c5d6)
    read_events = [row for row in trace if row[0] == "read"]
    inject = {at+(PRIVATE if private else 0): event for at,event in zip(read_instructions,read_events)}
    primitive = PRIVATE+0x2a if private else MUL[0]
    product_state = PRIVATE+0x32 if private else 0x2c5ca
    partial_state = PRIVATE+0x3c if private else 0x2c5d2
    end_body = PRIVATE+0x52
    cpu.mem_write(PRIVATE if private else PHASE[0],program)
    if private:
        cpu.mem_write(CALLER,caller)
    begin, end = (CALLER,CALLER+5) if private else PHASE

    patterns = {address: bytearray((i*11 + n*67 + 3) & 255 for i in range(12))
                for n,address in enumerate(sorted({row[1] for row in read_events}))}
    for address,pattern in patterns.items():
        cpu.mem_write(address-4,bytes(pattern))
    observed, shadow, witnesses, captured_body = [], [], [], []

    def snapshot():
        return tuple(cpu.reg_read(r) for r in GPRS), cpu.reg_read(UC_X86_REG_EFLAGS)

    def hook_code(uc, address, size, extra):
        if address in inject:
            _, addr, width, value = inject[address]
            binary = value.to_bytes(width,"little")
            uc.mem_write(addr,binary)
            patterns[addr][4:4+width] = binary
        if address == primitive:
            witnesses.append("historical primitive")
        if address == product_state:
            assert uc.reg_read(UC_X86_REG_EDX) == high and uc.reg_read(UC_X86_REG_EAX) == scaled
            witnesses.append("product high and scaled")
        if address == partial_state:
            assert uc.reg_read(UC_X86_REG_EDX) == partial
            witnesses.append("partial DX replacement")
        if private and address == end_body:
            assert uc.reg_read(UC_X86_REG_ESP) == F
            captured_body.append(snapshot())

    def hook_mem(uc, access, address, size, value, extra):
        is_read = access == UC_MEM_READ
        verb = "read" if is_read else "write"
        value = int.from_bytes(uc.mem_read(address,size),"little") if is_read else value & MASK
        row = (verb,address,size,value)
        if private and address in (F,F+4):
            shadow.append((uc.reg_read(UC_X86_REG_EIP),*row))
        else:
            observed.append(row)

    cpu.hook_add(UC_HOOK_CODE,hook_code)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,hook_mem)
    cpu.emu_start(begin,end,count=35)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert observed == trace
    assert witnesses == ["historical primitive","product high and scaled","partial DX replacement"]
    expected_flags = FLAGS & ~ARITH | 0x44
    initial_regs = (mode, mode if private else ratio, player if private else INPUT[2], angle, player, *INPUT[5:])
    after, tail_flags = snapshot()
    if private:
        assert len(captured_body) == 1 and captured_body[0][0] == initial_regs
        assert (captured_body[0][1] ^ expected_flags) & ~0x10 == 0
        assert after == (mode, INPUT[1], *initial_regs[2:])
        assert cpu.reg_read(UC_X86_REG_ESP) == F+8
        assert shadow == [(CALLER,"write",F+4,4,CALLER+5),(PRIVATE,"write",F,4,INPUT[1]),
                          (PRIVATE+0x54,"read",F,4,INPUT[1]),(PRIVATE+0x55,"read",F+4,4,CALLER+5)]
        stack[F-STACK:F-STACK+8] = dword(INPUT[1]) + dword(CALLER+5)
        cpu.emu_start(CALLER+5,CALLER+len(caller),count=1)
        assert cpu.reg_read(UC_X86_REG_EIP) == CALLER+len(caller)
        assert cpu.reg_read(UC_X86_REG_ESP) == F+0x54
    else:
        assert after == initial_regs and cpu.reg_read(UC_X86_REG_ESP) == F and not shadow
    assert (tail_flags ^ expected_flags) & ~0x10 == 0
    for verb, address, width, value in trace:
        if verb == "write":
            assert width == 4
            stack[address-STACK:address-STACK+4] = dword(value)
    assert bytes(cpu.mem_read(STACK,0x1000)) == stack
    assert all(bytes(cpu.mem_read(address-4,len(data))) == data for address,data in patterns.items())
    return observed, after, tail_flags & ~0x10


def replay_sum(obj,case):
    _,angle,scaled,_,partial=oracle(case,False)
    helper,refs=bind_leaf_details(obj,'camera_angle_sum_',{},address=0x310000,functions={})
    assert helper==bytes.fromhex('01c2c3') and not refs
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0x310000,0x1000);cpu.mem_map(STACK,0x1000)
    cpu.mem_write(0x310000,helper);cpu.mem_write(0x310100,b'\xe8'+pack('<i',0x310000-0x310100-5))
    inputs=(scaled,INPUT[1],INPUT[2],partial,case[0],INPUT[5],INPUT[6])
    for reg,value in zip(GPRS,inputs):cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_ESP,F+8);cpu.reg_write(UC_X86_REG_EFLAGS,FLAGS)
    stack=bytearray((i*19+31)&255 for i in range(0x1000));cpu.mem_write(STACK,bytes(stack))
    cpu.emu_start(0x310100,0x310105,count=10)
    expected=list(inputs);expected[3]=angle
    assert tuple(cpu.reg_read(r) for r in GPRS)==tuple(expected)
    assert cpu.reg_read(UC_X86_REG_EFLAGS)==add_flags(partial,scaled,FLAGS)
    assert cpu.reg_read(UC_X86_REG_ESP)==F+8
    stack[F+4-STACK:F+8-STACK]=dword(0x310105)
    assert bytes(cpu.mem_read(STACK,0x1000))==stack

def main():
    if not __debug__:
        raise RuntimeError('This verifier requires assertions; run Python without optimization')
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('reference',type=Path);parser.add_argument('object',type=Path);parser.add_argument('sum_object',type=Path)
    args=parser.parse_args()
    exe,obj,sum_obj=args.reference.read_bytes(),args.object.read_bytes(),args.sum_object.read_bytes()
    original,placed,private,caller,cleanup=fixture_programs(exe,obj,sum_obj)
    n=0
    for case in cases():
        result=replay(original,case,caller,False)
        placed_result=replay(placed,case,caller,False)
        private_result=replay(private,case,caller,True)
        assert placed_result==result
        assert private_result[0]==[row for row in result[0] if row[1]!=F+4]
        replay_sum(sum_obj,case)
        n+=1
    assert n==192
    print('PASS:61 C angle bytes/5 DATA;192 scalar/original/placed/full private CALL triples plus192 sum-helper CALLs.')
    print('True product high/DX replacement, full angle word, live mode, retained zoom/math, EBX/RET/76-byte cleanup;sum flags and stack exact.')



if __name__ == "__main__":
    main()
