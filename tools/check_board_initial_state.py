"""Exercise board input/table resets with ordered accesses and the viewport ABI."""
from struct import pack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE
from unicorn.x86_const import *

BASE=0x27d05;END=0x27e3d;DATA=0x80000;STACK=0x3ff000;VIEWPORT=0x2e52b
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
GLOBALS=(0x770cc,0x770c4,0x3cdc,0x3ce0,0x3ce4,0x3cf2)
COUNTERS=(0x7dece,0x7dec4,0x7dec2,0x7dec6,0x7debe,0x7dec0,0x7debc,0x2bea)


def exercise(code,seed,initial,callee_result,flags=0xad7,cleanup=0,clobber_zero=False):
    memory=bytearray(bytes(((i+seed)%255)+1 for i in range(255))*((0x290000+254)//255));memory=memory[:0x290000]
    before=bytes(memory);events=[]
    def write(offset,size,value):
        memory[offset:offset+size]=value.to_bytes(size,'little');events.append(('w',DATA+offset,size,value))
    def index_write(value):events.append(('w',STACK+4,4,value))
    def index_read(value):events.append(('r',STACK+4,4,value))
    for offset in GLOBALS:write(offset,4,0)
    events.append(('call',VIEWPORT))
    index_write(0)
    for offset,size in ((0x7def7,2),(0x7def6,1),(0x7def4,1),(0x7def5,1)):write(offset,size,0)
    for i in range(16):
        index_read(i);index_read(i)
        for base in (0x55b6c,0x5ac8c,0x5ac3c):write(base+i*5,1,0)
        index_write(i+1)
        for member,size in ((1,1),(2,1),(3,2)):
            for base in (0x55b6c,0x5ac8c,0x5ac3c):write(base+i*5+member,size,0)
    index_read(16);index_write(0)
    for i in range(16):
        index_read(i);index_read(i);write(0x199e4+2*i,2,0xffff);index_write(i+1);write(0x1ba44+2*i,2,0)
    index_read(16);index_read(16)
    for offset in COUNTERS:write(offset,2,0)
    index_write(0);write(0x1ba84,2,0)
    assert sum(e[0]=='w' and DATA<=e[1]<DATA+len(memory) for e in events)==243
    assert sum(e[0]=='w' and e[1]==STACK+4 for e in events)==35
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(BASE,code);cpu.mem_write(DATA,before)
    cpu.mem_write(STACK-64,b'\x93'*128);cpu.mem_write(STACK+4,pack('<I',16))
    for reg,value in zip(REGS,initial):cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_ESP,STACK);cpu.reg_write(UC_X86_REG_EFLAGS,flags)
    cpu.mem_write(VIEWPORT,b'\xc3' if cleanup==0 else b'\xc2'+pack('<H',cleanup));actual=[];calls=[]
    def access(machine,kind,at,n,value,_data):
        if DATA<=at<DATA+len(memory) or at==STACK+4:
            if kind!=UC_MEM_WRITE:value=int.from_bytes(machine.mem_read(at,n),'little')
            actual.append(('w' if kind==UC_MEM_WRITE else 'r',at,n,value))
    def viewport(machine,_address,_size,_data):
        assert machine.reg_read(UC_X86_REG_ESP)==STACK-4
        assert machine.mem_read(STACK-4,4)==pack('<I',BASE+0x2f)
        assert tuple(machine.reg_read(r) for r in (UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX))==(0,0,0)
        assert tuple(machine.reg_read(r) for r in (UC_X86_REG_EAX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP))==(initial[0],initial[4],initial[5],initial[6])
        assert actual==events[:6]
        actual.append(('call',VIEWPORT));calls.append(1)
        machine.reg_write(UC_X86_REG_EAX,callee_result);machine.reg_write(UC_X86_REG_EFLAGS,0xad7)
        if clobber_zero:machine.reg_write(UC_X86_REG_EDX,1)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access);cpu.hook_add(UC_HOOK_CODE,viewport,begin=VIEWPORT,end=VIEWPORT)
    cpu.emu_start(BASE,END,count=2000)
    assert cpu.reg_read(UC_X86_REG_EIP)==END and calls==[1]
    assert actual==events,'Ordered input/table accesses differ'
    assert cpu.mem_read(DATA,len(memory))==memory,'Input/table DATA or canaries differ'
    assert tuple(cpu.reg_read(r) for r in REGS)==(32,0,16,0,16,0,16)
    assert cpu.reg_read(UC_X86_REG_ESP)==STACK
    assert cpu.mem_read(STACK,28)==b'\x93'*4+pack('<I',0)+b'\x93'*20
    assert cpu.mem_read(STACK-64,64)==b'\x93'*60+pack('<I',BASE+0x2f)
    assert cpu.mem_read(STACK+28,36)==b'\x93'*36
    # XOR leaves AF undefined; only the architecturally defined flags are checked.
    assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8c5==0x44


def projections(code):
    regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    cases=0
    for index in (0,1,15):
        for value in (0,1,0x12345678,0xffffffff,0x80000000):
            cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(0x10000,bytes(code));memory=bytearray(b'\xa5'*0x290000);cpu.mem_write(DATA,bytes(memory))
            for base in (0x55b6c,0x5ac8c,0x5ac3c):memory[base+index*5:base+index*5+5]=bytes([value&255])*3+pack('<H',value&0xffff)
            state=(index*5,0x11223344,0x22334455,value,0x44556677,0x55667788,0x66778899,STACK)
            for reg,initial in zip(regs,state):cpu.reg_write(reg,initial)
            cpu.reg_write(UC_X86_REG_EFLAGS,0xad7);cpu.emu_start(0x10000,0x10000+75,count=12)
            assert tuple(cpu.reg_read(r) for r in regs)==state
            assert cpu.reg_read(UC_X86_REG_EFLAGS)==0xad7
            assert cpu.mem_read(DATA,len(memory))==memory,'Packed-field memory or canaries differ'
            cases+=1
    return cases


def check(memory, reject):
    native = memory[BASE:END]
    starts = ((16, 768, 0, 15, 1000, 0xffffffff, 0),
              (0x12345678, 0xdead1111, 0xdead2222, 0xdead3333, 0x44556677, 0x55667788, 0x66778899),
              (0xffffffff,) * 7)
    for seed in (17, 165, 254):
        for values, result in zip(starts, (0xdeadbeef, 0, 0x80000000)):
            exercise(native, seed, values, result)
    for kwargs in (dict(cleanup=4), dict(clobber_zero=True)):
        reject(exercise, native, 17, starts[0], 0xdeadbeef, **kwargs)
    reject(exercise, native[:-4] + pack('<I', DATA + 0x1ba66), 17, starts[0], 0xdeadbeef)

    # Isolate the two field-store groups around the loop's index write.
    stores = native[0x64:0x76] + native[0x7c:0xb5]
    assert projections(stores) == 15
    for offset, value in ((1, 0xb0), (18 + 38, 0x98)):
        reject(projections, stores[:offset] + bytes([value]) + stores[offset + 1:])
