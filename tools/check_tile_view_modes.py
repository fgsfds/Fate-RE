"""Check tile-view mode saves against the pinned owner and a scalar oracle."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack,pack_into
from hashlib import sha256
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_READ
from unicorn.x86_const import *
from verify_c_leaf import (DATA_OFFSETS as D,FUNCTION_ADDRESSES as FUNCTIONS,TARGET_SHA256,
                           bind_leaf_details,verify_leaf_relocations)
from le_fixups import read_le_fixups

OWNER,BEGIN,END,SIZE,BIAS,DS=0x5d2f4,0x5d32e,0x5d358,377,0x25600,0x80000
PRIVATE,CALLER,RETURN,F=0x70000,0x71000,0x71005,0x3f8000
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
SEED=(0,0x91aabbcc,0x23de4567,0x32876543,0x54abc123,0x6589abcd,0x76543210,F,0xad7)
FLAGS=0xffffffff^0x10 # Logical XOR leaves AF undefined.

def images(exe,build):
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    original=reference[OWNER+BIAS:OWNER+BIAS+SIZE]
    pointers=read_le_fixups(reference)['pointers']
    obj=(build/'viewtile.obj').read_bytes()
    placed,fields=bind_leaf_details(obj,'setviewtotile_',D,address=OWNER,functions=FUNCTIONS)
    assert placed==original and len(placed)==SIZE and len(fields)==37
    verify_leaf_relocations(placed,fields,pointers,OWNER,code_bindings={})
    loaded,_=bind_leaf_details(obj,'setviewtotile_',{k:DS+v for k,v in D.items()},
                               address=OWNER,functions=FUNCTIONS)
    modes=loaded[BEGIN-OWNER:END-OWNER]
    mode_fields={pos+OWNER-BEGIN:value for pos,value in fields.items() if BEGIN<=OWNER+pos<END}
    private,fields=bind_leaf_details((build/'tvmodes.obj').read_bytes(),'tile_modes_context_',D,address=PRIVATE)
    assert len(private)==43 and private[-1:]==b'\xc3' and len(fields)==6 and fields==mode_fields
    selected=bytearray(original[BEGIN-OWNER:END-OWNER]);private=bytearray(private)
    for at,target in pointers.between(BEGIN,END):pack_into('<I',selected,at-BEGIN,target)
    for at,target in fields.items():pack_into('<I',private,at,DS+target)
    assert bytes(selected)==modes==bytes(private[:-1])
    return bytes(selected),modes,bytes(private)

def replay(code,depth,stereo,chain,private=False):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0x10000,0x3f0000)
    cpu.mem_write(PRIVATE if private else BEGIN,code)
    cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-RETURN))
    regs=list(SEED);regs[0]=depth
    for reg,value in zip(REGS,regs):cpu.reg_write(reg,value)
    at=lambda name:DS+D['_'+name]
    slots=dict(stereo=at('restored_stereo_mode'),chain=at('chainstat'),
               saved_stereo=at('saved_stereo_mode')+depth*4,
               saved_chain=at('saved_chainstat')+depth*4)
    pages={value&~0xfff:bytearray((i*47+13)&255 for i in range(4096)) for value in slots.values()}
    def put(address,value,width):
        page=address&~0xfff;pages[page][address-page:address-page+width]=value.to_bytes(width,'little')
    put(slots['stereo'],stereo,4);put(slots['chain'],chain,1)
    for address,data in pages.items():cpu.mem_write(address,bytes(data))
    stack=bytearray((i*37+11)&255 for i in range(128));cpu.mem_write(F-64,bytes(stack))
    trace=[];returns=[]
    def memory(uc,access,address,width,value,_):
        reading=access==UC_MEM_READ
        data=bytes(uc.mem_read(address,width)) if reading else (value&((1<<(width*8))-1)).to_bytes(width,'little')
        if F-64<=address<F+64:
            assert private and address==F-4 and width==4
            returns.append(('read' if reading else 'write',data))
            if not reading:stack[60:64]=data
            return
        assert address in slots.values()
        trace.append(('read' if reading else 'write',address,width,data))
        if not reading:
            page=address&~0xfff;pages[page][address-page:address-page+width]=data
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,memory)
    cpu.emu_start(CALLER if private else BEGIN,RETURN if private else END,count=30)
    assert cpu.reg_read(UC_X86_REG_EIP)==(RETURN if private else END)
    expected=[('read',slots['stereo'],4,pack('<I',stereo)),
              ('write',slots['saved_stereo'],4,pack('<I',stereo)),
              ('write',slots['stereo'],4,bytes(4)),
              ('read',slots['chain'],1,bytes((chain,))),
              ('write',slots['saved_chain'],4,pack('<I',chain)),
              ('write',slots['chain'],1,b'\0')]
    assert trace==expected
    assert returns==([('write',pack('<I',RETURN)),('read',pack('<I',RETURN))] if private else [])
    for address,data in pages.items():assert bytes(cpu.mem_read(address,len(data)))==data
    assert bytes(cpu.mem_read(F-64,len(stack)))==stack
    result=tuple(cpu.reg_read(reg) for reg in REGS)
    assert result[:8]==tuple(regs[:1]+[0]+regs[2:8])
    return result[:8]+(result[8]&FLAGS,)

def main(exe,build):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    original,modes,private=images(exe,build);count=0
    for depth,stereo,chain in product(range(4),(0,1,0xffffffff,0x80000000,0x7fffffff,0xa5f01234),(0,1,127,128,254,255)):
        assert replay(original,depth,stereo,chain)==replay(modes,depth,stereo,chain)==replay(private,depth,stereo,chain,True)
        count+=1
    print(f'PASS: {count} scalar/original/whole/private tile-mode cases; 42 native bytes and six DATA LE sites; '
          'complete 377-byte owner/37 LE targets, all registers/defined flags, ordered field accesses, page/stack guards and real CALL/RET')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
