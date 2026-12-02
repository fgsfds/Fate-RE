"""Guard exact horizontal CALL behavior and the two reused scalar slices."""
from struct import pack_into

from unicorn import (Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE)
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
import bind_player_entry_sections as entry_prior
import bind_player_mouse_sections as mouse_prior

CODE, RET, SP, ANGLE = 0x10000, 0x11000, 0x20080, 0x6308c
MASK = 0xffffffff
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
        UC_X86_REG_EFLAGS)
EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, FLAGS = range(len(REGS))
VALUES = (0, 1, 7, 0x7fffffff, 0x80000000, 0xffffefff, 0xfffefff9, 0xffffffff)
INITIAL_FLAGS = (0x202, 0x246, 0x8d7)


def signed(value,bits=32):
    return value if value < (1 << (bits-1)) else value-(1 << bits)


def parity_zero_sign(value):
    return ((4 if (value & 255).bit_count() % 2 == 0 else 0) |
            (0x40 if value == 0 else 0) | (0x80 if value >> 31 else 0))


def sar(value,count,flags):
    result = (signed(value) >> count) & MASK
    return result, ((flags & ~0x8d5) | parity_zero_sign(result) |
                    ((value >> (count-1)) & 1))


def add_flags(left,right,flags):
    result = (left+right) & MASK
    return ((flags & ~0x8d5) | parity_zero_sign(result) | int(left+right > MASK) |
            ((left ^ right ^ result) & 0x10) |
            (0x800 if ~(left ^ right) & (left ^ result) & 0x80000000 else 0))


def replay(code,operation,entry,ending,slot,value,operand,flags):
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    for page in (CODE,SP & ~0xfff,ANGLE & ~0xfff):
        cpu.mem_map(page,0x1000)
    cpu.mem_write(CODE,code)
    angle_guard = bytearray((i*47+19) & 255 for i in range(64))
    pack_into('<H',angle_guard,12+slot*2,value & 0xffff)
    frame_guard = bytearray((i*37+41) & 255 for i in range(72))
    pack_into('<I',frame_guard,16,RET)
    guarded = ((ANGLE-12,angle_guard),(SP-16,frame_guard))
    for addr,memory in guarded:
        cpu.mem_write(addr,bytes(memory))
    initial = [value,operand,0xfe83162d,0x4ac28952,0x827c0000|slot,operand,value,SP,flags]
    if operation == 'input_index':
        initial[EBX] = slot
        initial[EDX] = slot*4
    if operation == 'cosine_product':
        initial[EBX] = value
    if operation == 'angle_word':
        initial[EDX] = slot
    if operation == 'prior_valid_player_copy':
        initial[EBX] = slot
    for register,val in zip(REGS,initial):
        cpu.reg_write(register,val)
    expected = [cpu.reg_read(register) for register in REGS]
    seen=[]
    accesses=[]
    undefined=0
    if operation == 'input_index':
        expected[ECX] = slot*5
    elif operation == 'zero_x':
        expected[EBP] = 0
        expected[FLAGS] = (flags & ~0x8d5) | parity_zero_sign(0)
        undefined = 0x10
    elif operation == 'cosine_product':
        product=signed(value)*signed(operand)
        expected[EBP] = product & MASK
        expected[FLAGS] = (flags & ~0x801) | (0x801 if not -0x80000000 <= product <= 0x7fffffff else 0)
        undefined = 0xd4  # IMUL defines CF and OF.
    elif operation == 'angle_word':
        expected[EDX] = value & 0xffff
        accesses.append((UC_MEM_READ,ANGLE+slot*2,2))
    elif operation in ('project_x','velocity_x'):
        count = 3 if operation == 'project_x' else 12
        dest = EBP if operation == 'project_x' else EAX
        expected[dest],expected[FLAGS] = sar(value,count,flags)
        undefined = 0x810  # SAR count greater than one leaves AF and OF undefined.
    elif operation == 'add_strafe':
        expected[EBP] = (value+operand) & MASK
        expected[FLAGS] = add_flags(value,operand,flags)
    elif operation in ('velocity_store_value','tagged_x'):
        expected[EDX] = value
    elif operation == 'prior_valid_player_copy':
        expected[EDX] = slot
    elif operation == 'prior_masked_input_test':
        expected[EAX] = signed(value & 0xffff,16) & MASK
        expected[FLAGS] = (flags & ~0x8d5) | parity_zero_sign(expected[EAX])
        undefined = 0x10
    else:
        raise AssertionError(operation)

    if ending is None:
        stop = RET
        expected[ESP] += 4
        accesses.insert(0,(UC_MEM_WRITE,SP,4))
        accesses.append((UC_MEM_READ,SP,4))
    else:
        stop = CODE+ending
    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE,
                 lambda uc, kind, addr, size, val, data: seen.append((kind,addr,size)))
    if ending is None:
        from struct import pack
        cpu.mem_write(RET-5,b'\xe8'+pack('<i',CODE+entry-RET))
        cpu.reg_write(UC_X86_REG_ESP,SP+4)
    cpu.emu_start(RET-5 if ending is None else CODE+entry,stop,count=8)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    got = [cpu.reg_read(register) for register in REGS]
    assert got[:8] == expected[:8], (operation,value,operand)
    assert (got[FLAGS] & ~undefined) == (expected[FLAGS] & ~undefined), (operation,value,operand)
    assert seen == accesses
    assert all(bytes(cpu.mem_read(addr,len(memory))) == memory for addr,memory in guarded)


from pathlib import Path
from hashlib import sha256
import argparse
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups

def checked_program(exe,build,binder,unit):
    reference=exe.read_bytes()
    assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[0x509ed:0x509ed+4176]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    pointers=read_le_fixups(reference)['pointers']
    blob=(build/(unit+'.obj')).read_bytes()
    raw,_=binder.verify_context(blob)
    private=bytearray(raw)
    starts=[row[1] for row in binder.MODEL['publics']]+[len(raw)]
    for (_,at,name),end in zip(binder.MODEL['publics'],starts[1:]):
        code,_=bind_leaf_details(blob,name,binder.DATA,address=CODE+at,functions=binder.FUNCTIONS)
        assert len(code)==end-at
        private[at:end]=code
    for name,a,b,address in binder.SECTIONS:
        code,fields=binder.bind_section(blob,name,address,{})
        assert code==reference[address+0x25600:address+0x25600+len(code)]
        verify_leaf_relocations(code,fields,pointers,address,code_bindings={})
    return bytes(private)

import bind_player_horizontal_lane_fields as binder

def main(exe,build):
    code=checked_program(exe,build,binder,'phlane')
    programs=[(name.removeprefix('horizontal_lane_').removesuffix('_'),code,at,None)
              for _,at,name in binder.MODEL['publics']]
    entry_code=checked_program(exe,build,entry_prior,'pentry')
    mouse_code=checked_program(exe,build,mouse_prior,'pmouse')
    programs += [('prior_valid_player_copy',entry_code,0x116,0x118),
                 ('prior_masked_input_test',mouse_code,0x4c7,0x4ca)]
    count=0
    for op,program,entry,end in programs:
        for slot in (0,15):
            for value in VALUES:
                for operand in VALUES if op in ('cosine_product','add_strafe') else (0xfffdef21,):
                    for flags in INITIAL_FLAGS:
                        replay(program,op,entry,end,slot,value,operand,flags);count+=1
    assert count==1200
    print('PASS:32 fresh and5 prior exact placed bytes,1 DATA;1200 guarded CALL/slice cases;all registers,defined flags,signed rounding,word loads and memory neighbors')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
