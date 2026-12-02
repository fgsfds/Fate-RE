"""Replay the timed-message phase against independent scalar state and native callback cleanup."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
from pathlib import Path
from struct import pack

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
from le_fixups import read_le_fixups
from bind_render_gameplay_timed import DATA, FUNCTIONS, SECTIONS, bind_section, verify_context
from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations

DATA_BASE,RAW_BIAS=0x80000,0x25600
OWNER,PHASE=(0x2c48d,0x2d1bd),(0x2cfce,0x2d096)
OWNER_SHA='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
SHA,PUBLIC=TARGET_SHA256,'render_gameplay_timed_message_'

STACK, F, CALLER, HELPER = 0x3ff000, 0x3ff400, 0x2e46f, 0x2c48d
LENGTH, SOURCE, TEXT, CLOCK, DEADLINE = (DATA[name] for name in (
    "_timed_message_length","_timed_message_source","_status_message_buffer","_totalclock","_timed_message_deadline"))
INDEX = F+0x4c
DRAW = FUNCTIONS["draw_screen_text_"]
GPRS = (UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
INPUT = (0xb1a3d7c8,0x63e76a32,0x50f9bc29,0xa49d7eb1,0x6cbc317f,0x3d86f2c7,0x72aa4d5e)
CLOBBERS = (0x870bca0d,0xbd7c8a81,0xb5cd7bc4,0xed9ef9fd)
FLAGS, MASK, ARITH, AF = 0xed7,0xffffffff,0x8d5,0x10


def signed(value):
    return ((value & MASK) ^ 0x80000000)-0x80000000


def dword(value):
    return pack("<I",value & MASK)


def parity(value):
    return 4 if (value & 255).bit_count() % 2 == 0 else 0


def compare_flags(left,right):
    result = (left-right) & MASK
    return ((FLAGS & ~ARITH) | (left < right) | parity(result) | ((left ^ right ^ result) & AF) |
            (0x40 if not result else 0) | ((result >> 24) & 0x80) |
            ((((left ^ right) & (left ^ result)) >> 20) & 0x800))


def fixtures():
    for length,(clock,deadline) in product((0,1,39,40,41,79,80,81,239,240,241,255),
            ((10,9),(10,10),(10,11),(0x80000000,0x7fffffff),(0x7fffffff,0x80000000),(0xffffffff,0))):
        yield length,clock,deadline,()
    yield from (
        (1, 4, 3, ({"length":255,"source":(40,b"changed")},)),
        (255, 4, 5, ({"length":0,"clock":9},)),
        (80, 0, 0, ({"length":40},{"length":255,"deadline":0x80000000})),
        (80, 4, 3, ({"length":40},{"length":39,"text":(2,b"again") })),
        (240, 3, 8, ({"source":(240,b"late")},{},{"length":80,"clock":0x7fffffff})),
        (45, 3, 2, ({"text":(0,b"test\0"),"length":50},{"deadline":4})),
        (40, 3, 3, ({"length":39},{"length":1})),
        (0, 4, 2, ({"length":255},)),
    )


def payloads(seed):
    return bytes((i*61+seed*23+11)&255 for i in range(280)),bytes((i*37+seed*17+3)&255 for i in range(64))


def expected(case):
    initial,clock,deadline,mutations = case
    source,text = map(bytearray,payloads(initial))
    state = {LENGTH:initial,CLOCK:clock,DEADLINE:deadline}
    out = [("read",LENGTH,1,initial)]
    lines = 0
    cleared = False
    if initial:
        offset = 0
        while True:
            out.append(("read",LENGTH,1,state[LENGTH]))
            if offset > state[LENGTH]:
                break
            out.append(("write",INDEX,4,0))
            for column in range(40):
                value = source[offset+column]
                out.extend([("read",INDEX,4,column),("read",SOURCE+offset+column,1,value),
                            ("write",INDEX,4,column+1),("write",TEXT+column,1,value)])
                text[column] = value
            out.extend([("read",INDEX,4,40),("read",LENGTH,1,state[LENGTH])])
            terminator = min(40,state[LENGTH]-offset)
            assert 0 <= terminator <= 40
            text[terminator] = 0
            out.append(("write",TEXT+terminator,1,0))
            length = state[LENGTH]
            out.append(("read",LENGTH,1,length))
            last = 0 if not length else (length-1)//40
            y = 160+8*(offset//40-last)
            out.append(("draw",(0,y,151,0xffffffff),(TEXT,0),bytes(text)))
            mutation = mutations[lines] if lines < len(mutations) else {}
            for name,address in (("length",LENGTH),("clock",CLOCK),("deadline",DEADLINE)):
                if name in mutation:
                    state[address] = mutation[name]
            for name,data in (("source",source),("text",text)):
                if name in mutation:
                    at, block = mutation[name]
                    data[at:at+len(block)] = block
            lines += 1
            offset += 40
        clock,deadline = state[CLOCK],state[DEADLINE]
        out.extend([("read",CLOCK,4,clock),("read",DEADLINE,4,deadline)])
        if signed(clock) > signed(deadline):
            state[LENGTH] = 0
            cleared = True
            out.append(("write",LENGTH,1,0))
    flags = FLAGS & ~ARITH | 0x44 if cleared or not initial else compare_flags(clock,deadline)
    return out,state,bytes(source),bytes(text),lines,cleared,flags


def programs(exe,obj):
    assert sha256(exe).hexdigest() == SHA
    owner = exe[OWNER[0]+RAW_BIAS:OWNER[1]+RAW_BIAS]
    assert sha256(owner).hexdigest() == OWNER_SHA
    pointers = read_le_fixups(exe)["pointers"]
    old_le = dict(pointers.between(*OWNER))
    assert len(old_le) == 217
    verify_context(obj)
    sections=SECTIONS
    def bind(name,dest):return bind_section(obj,name,dest,{})
    placed,references = bytearray(owner),dict(old_le)
    selected,fixups = 0,0
    for name,lo,hi,dest in sections:
        cut,refs = bind(name,dest)
        assert len(cut) == hi-lo
        verify_leaf_relocations(cut,refs,pointers,dest,code_bindings={})
        at = dest-OWNER[0]
        placed[at:at+len(cut)] = cut
        for site in tuple(references):
            if dest <= site < dest+len(cut):
                del references[site]
        references.update((dest+at,value+DATA_BASE) for at,value in refs.items())
        selected += len(cut)
        fixups += len(refs)
    assert placed == owner and references == old_le and (selected,fixups) == (158,10)
    private,_ = bind_leaf_details(obj,PUBLIC,DATA,address=HELPER,functions=FUNCTIONS)
    assert len(private) == 205 and private[:1] == b"\x56" and private[-2:] == b"\x5e\xc3"
    lo,hi = (x-OWNER[0] for x in PHASE)
    call = exe[RAW_BIAS+CALLER:RAW_BIAS+CALLER+5]
    machine = Cs(CS_ARCH_X86,CS_MODE_32)
    parsed, = machine.disasm(call,CALLER)
    assert parsed.mnemonic == "call" and parsed.op_str == hex(HELPER)
    body = exe[RAW_BIAS+0x635bb:RAW_BIAS+0x635bb+641]
    cleanup, = (i for i in machine.disasm(body,0x635bb) if i.mnemonic == "add" and i.op_str == "esp, 0x4c")
    assert cleanup.bytes.hex() == "83c44c"
    ret = exe[RAW_BIAS+0x4918d:RAW_BIAS+0x49190]
    assert ret.hex() == "c20800"
    return owner[lo:hi],bytes(placed[lo:hi]),private,call+bytes(cleanup.bytes),ret,cleanup.address


def replay(code,case,caller,ret,private):
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0x1000,0x2f0000)
    cpu.mem_map(STACK,0x1000)
    cpu.mem_write(HELPER if private else PHASE[0],code)
    cpu.mem_write(DRAW,ret)
    if private:
        cpu.mem_write(CALLER,caller)
    cpu.reg_write(UC_X86_REG_ESP,F+8 if private else F)
    cpu.reg_write(UC_X86_REG_EFLAGS,FLAGS)
    for reg,value in zip(GPRS,INPUT):
        cpu.reg_write(reg,value)
    stack = bytearray((i*49+11)&255 for i in range(0x1000))
    cpu.mem_write(STACK,bytes(stack))
    initial,clock,deadline,mutations = case
    source,text = payloads(initial)
    globals_before = {LENGTH:bytes([initial]),CLOCK:dword(clock),DEADLINE:dword(deadline),SOURCE:source,TEXT:text}
    guards = {at:bytes((i*19+17)&255 for i in range(len(value)+14))
              for at,value in globals_before.items()}
    for at,guard in guards.items():
        cpu.mem_write(at-7,guard)
        cpu.mem_write(at,globals_before[at])
    model,state,source_after,text_after,lines,cleared,expected_flags = expected(case)
    trace,shadow,args_trace,captured = [],[],[],[]
    n = 0
    return_address = HELPER+0xa7 if private else 0x2d072

    def get(at,size=4):
        return int.from_bytes(cpu.mem_read(at,size),"little")

    def state_regs():
        return tuple(cpu.reg_read(reg) for reg in GPRS)

    def on_code(uc,at,_size,_extra):
        nonlocal n
        if private and at == HELPER+0xcb:
            captured.append(state_regs())
            assert uc.reg_read(UC_X86_REG_ESP) == F
        if at != DRAW:
            return
        sp = uc.reg_read(UC_X86_REG_ESP)
        assert sp == F-12 and get(sp) == return_address
        assert bytes(uc.mem_read(return_address-5,5)) == b"\xe8"+pack("<i",DRAW-return_address)
        eax,ebx,ecx,edx,*_ = state_regs()
        trace.append(("draw",(eax,edx,ebx,ecx),(get(sp+4),get(sp+8)),bytes(uc.mem_read(TEXT,64))))
        for name,value in (mutations[n].items() if n < len(mutations) else ()):
            if name in ("text","source"):
                offset,block = value
                uc.mem_write((TEXT if name == "text" else SOURCE)+offset,block)
            else:
                target,encode = {"length":(LENGTH,lambda a:bytes([a])),
                                 "clock":(CLOCK,dword),"deadline":(DEADLINE,dword)}[name]
                uc.mem_write(target,encode(value))
        for reg,value in zip(GPRS[:4],CLOBBERS):
            uc.reg_write(reg,value)
        uc.reg_write(UC_X86_REG_EFLAGS,FLAGS)
        n += 1

    def on_mem(uc,access,address,size,value,_extra):
        read = access == UC_MEM_READ
        verb = "read" if read else "write"
        value = get(address,size) if read else value & ((1 << (8*size))-1)
        row = (verb,address,size,value)
        if private and address in (F,F+4):
            shadow.append((uc.reg_read(UC_X86_REG_EIP),*row))
        elif F-12 <= address < F:
            args_trace.append(row)
        else:
            trace.append(row)

    cpu.hook_add(UC_HOOK_CODE,on_code)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,on_mem)
    start,end = (CALLER,CALLER+5) if private else PHASE
    cpu.emu_start(start,end,count=5000)
    assert cpu.reg_read(UC_X86_REG_EIP) == end and trace == model and n == lines
    after = state_regs()
    if initial:
        eax,edx = state[CLOCK],CLOBBERS[3] & (0xffffff00 if cleared else MASK)
        tail = (eax,CLOBBERS[1],CLOBBERS[2],edx)
        owner_regs = (*tail,40,INPUT[5],40*lines)
        native_regs = (*tail,40*lines,40,INPUT[6])
    else:
        owner_regs = native_regs = INPUT
    assert (cpu.reg_read(UC_X86_REG_EFLAGS)^expected_flags) & (~AF if cleared else MASK) == 0
    if private:
        assert captured == [native_regs] and after == (*native_regs[:4],INPUT[4],*native_regs[5:])
        assert cpu.reg_read(UC_X86_REG_ESP) == F+8
        assert shadow == [(CALLER,"write",F+4,4,CALLER+5),(HELPER,"write",F,4,INPUT[4]),
                          (HELPER+0xcb,"read",F,4,INPUT[4]),(HELPER+0xcc,"read",F+4,4,CALLER+5)]
        stack[F-STACK:F-STACK+8] = dword(INPUT[4])+dword(CALLER+5)
        cpu.emu_start(CALLER+5,CALLER+len(caller),count=1)
        assert cpu.reg_read(UC_X86_REG_EIP) == CALLER+len(caller) and cpu.reg_read(UC_X86_REG_ESP) == F+0x54
    else:
        assert after == owner_regs and cpu.reg_read(UC_X86_REG_ESP) == F and not shadow
    assert args_trace == [("write",F-4,4,0),("write",F-8,4,TEXT),("write",F-12,4,return_address),
                          ("read",F-12,4,return_address)] * lines
    if lines:
        stack[F-STACK-12:F-STACK] = dword(return_address)+dword(TEXT)+dword(0)
        stack[INDEX-STACK:INDEX-STACK+4] = dword(40)
    assert bytes(cpu.mem_read(STACK,0x1000)) == stack
    final = {LENGTH:bytes([state[LENGTH]]),CLOCK:dword(state[CLOCK]),DEADLINE:dword(state[DEADLINE]),
             SOURCE:source_after,TEXT:text_after}
    for at,value in final.items():
        guard = guards[at]
        assert bytes(cpu.mem_read(at-7,len(guard))) == guard[:7]+value+guard[-7:]
    return trace,lines,cleared


def main():
    if not __debug__:
        raise RuntimeError("This verifier requires assertions; run Python without optimization")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path)
    parser.add_argument("object",type=Path)
    args = parser.parse_args()
    exe,obj = args.reference.read_bytes(),args.object.read_bytes()
    original,placed,private,caller,ret,cleanup = programs(exe,obj)
    draws = clears = count = 0
    for case in fixtures():
        baseline = replay(original,case,caller,ret,False)
        placed_result=replay(placed,case,caller,ret,False)
        private_result=replay(private,case,caller,ret,True)
        assert placed_result==private_result==baseline
        draws += baseline[1]
        clears += baseline[2]
        count += 1
    assert count == 80
    print(f"PASS: {count} timed-message scalar/original/placed/private CALL triples, {draws} callbacks and {clears} clears per kind.")
    print("Ordered reads/copy-frame stores, mutation-aware ABI stub with pinned RET8, ESI save and real 76-byte cleanup.")



if __name__ == "__main__":
    main()
