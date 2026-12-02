"""Guard the fresh scalar calls and the reused full input-frame reader."""
from struct import pack_into

from unicorn import (Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE)
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
import bind_player_motion_fields as prior

CODE, RET, SP, HORIZON = 0x10000, 0x10100, 0x20080, 0x62f8c
MASK = 0xffffffff
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
        UC_X86_REG_EFLAGS)
EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, FLAGS = range(len(REGS))
MOUSE = (-32768,-1025,-7,-1,0,1,7,32767)
SCALARS = (0,1,4,200,0x88e70400,0x7fffffff,0x80000000,0xffffffff)
INITIAL_FLAGS = (0x202,0x246,0x8d7)


def sub_flags(left,right,flags):
    result = (left-right) & MASK
    return ((flags & ~0x8d5) | int(left<right) |
            (4 if (result&255).bit_count()%2==0 else 0) |
            ((left^right^result)&0x10) | (0x40 if result==0 else 0) |
            (0x80 if result>>31 else 0) |
            (0x800 if (left^right)&(left^result)&0x80000000 else 0))


def replay(code,op,entry,slot,value,flags):
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    for page in (CODE,SP & ~0xfff,HORIZON & ~0xfff):
        cpu.mem_map(page,0x1000)
    cpu.mem_write(CODE,code)
    frame = bytearray((i*37+17)&255 for i in range(80))
    horizon = bytearray((i*53+19)&255 for i in range(88))
    pack_into('<III',frame,16,RET-4 if op in ('geometry_player','input') else RET,1024,0)
    pack_into('<II',frame,16+0x14,slot,value & MASK)
    guards = ((SP-16,frame),(HORIZON-12,horizon))
    for addr,memory in guards:
        cpu.mem_write(addr,bytes(memory))
    initial = [0xcaf93418,0x1238e30a,0x6f3643ac,0x7c48f192,0xd0390000|slot,
               value & MASK,value & MASK,SP,flags]
    if op == 'mouse_delta':
        initial[EDX] = value & MASK
        initial[ECX] = (value >> 2) & MASK
    if op == 'store_horizon':
        initial[EAX] = slot*4
    for register, v in zip(REGS,initial):
        cpu.reg_write(register,v)
    expected = [cpu.reg_read(r) for r in REGS]
    cleanup=20 if op=='geometry_player' else 24 if op=='input' else 0
    expected[ESP] += 4+cleanup
    accesses = []
    if op == 'geometry_player':
        expected[EDI] = slot
        accesses.append((UC_MEM_READ,SP+0x14,4))
    elif op == 'mouse_delta':
        expected[EDX] = (value-(value>>2)) & MASK
        expected[FLAGS] = sub_flags(initial[EDX],initial[ECX],flags)
    elif op == 'lower_horizon':
        expected[EBP] = (value-4) & MASK
    elif op == 'store_horizon':
        pack_into('<I',horizon,12+slot*4,value)
        accesses.append((UC_MEM_WRITE,HORIZON+slot*4,4))
    elif op == 'input':
        expected[EAX] = value
        accesses.append((UC_MEM_READ,SP+0x18,4))
    else:
        raise AssertionError(op)
    accesses.insert(0,(UC_MEM_WRITE,SP,4))
    accesses.append((UC_MEM_READ,SP,4))
    observed = []
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,
                 lambda uc, kind, addr, size, val, data: observed.append((kind,addr,size)))
    from struct import pack
    caller=RET-9 if cleanup else RET-5
    cpu.mem_write(caller,b'\xe8'+pack('<i',CODE+entry-(caller+5))+(b'\x8d\x64\x24'+bytes((cleanup,)) if cleanup else b''))
    cpu.reg_write(UC_X86_REG_ESP,SP+4)
    cpu.emu_start(caller,RET,count=8)
    assert cpu.reg_read(UC_X86_REG_EIP) == RET
    assert [cpu.reg_read(register) for register in REGS] == expected,(op,slot,value,flags)
    assert observed == accesses
    assert all(bytes(cpu.mem_read(addr,len(memory))) == memory for addr,memory in guards)



from pathlib import Path
import argparse
from check_player_prefix_fields import checked_program
import bind_player_prefix_tail_fields as binder

def main(exe,build):
    code=checked_program(exe,build,binder,'pptail')
    prior_code=checked_program(exe,build,prior,'pmfields')
    programs=[(name.removeprefix('prefix_tail_').removesuffix('_'),code,at)
              for _,at,name in binder.MODEL['publics']]
    programs += [('input',prior_code,0)]
    count=0
    for op,program,entry in programs:
        for slot in (0,15):
            for value in MOUSE if op=='mouse_delta' else SCALARS:
                for flags in INITIAL_FLAGS:
                    replay(program,op,entry,slot,value,flags);count+=1
    assert count==240
    print('PASS:19 exact placed bytes,1 DATA;240 guarded actual CALLs;20/24-byte caller suffix cleanup,all registers/flags,frame and horizon dword accesses;no gameplay callbacks')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
