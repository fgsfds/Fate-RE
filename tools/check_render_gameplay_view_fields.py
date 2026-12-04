"""Check all renderer frame reads through their real owner and private layouts."""
from struct import pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
from pathlib import Path
from hashlib import sha256
import argparse
import bind_render_world_z_field as world_z
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
from bind_render_gameplay_view_fields import MODEL,SECTIONS,verify_context,bind_section
ENTRY=0x2c48d
def checksum(blob):return sha256(blob).hexdigest()

CODE, RETURN, F = 0x10000, 0x10100, 0x20080
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EFLAGS)
RESULT = dict(eax=0,ebx=1,ecx=2,edx=3,edi=5)
VALUES = (0x9ea00000,0xf7ea0001,0x311d07ff,0x77d17fff,0xb8a48000,0xb5abffff,0x7fffffff)
FLAGS = (0x202,0x246,0x8d7)


def replay(code,entry,stop,its_call,cut,slot,value,flags):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(CODE,0x1000)
    cpu.mem_map(F & ~0xfff,0x1000)
    cpu.mem_write(CODE,code)
    shape=cut['frame']
    sp=F+shape['owner_sp_from_F']
    home=shape['owner_home']
    width=shape['read_width']
    initial=bytearray((i*53+27)&255 for i in range(116))
    pack_into('<I',initial,16-8,0xef827303)
    pack_into('<I',initial,16-4,0xfffffffd)
    pack_into('<I',initial,16,0x893e0000|slot)
    pack_into('<I',initial,16+home,value)
    if its_call:
        pack_into('<I',initial,16+(sp-F),RETURN-4)
        assert sp+4+shape['caller_clean']==F+0x54
    cpu.mem_write(F-16,bytes(initial))
    registers=(0xe07b124e,0xe5c811b4,0x849a079c,0x79f02b19,0xa3228a11,
               0xb96c4e0b,slot,sp,flags)
    for reg,val in zip(REGS,registers):
        cpu.reg_write(reg,val)
    expected=[cpu.reg_read(r) for r in REGS]
    result=value if width==4 else ((value & 0xffff) | (0xffff0000 if value & 0x8000 else 0))
    expected[RESULT[cut['result']]]=result
    accesses=[(UC_MEM_READ,F+home,width)]
    if its_call:
        accesses.append((UC_MEM_READ,sp,4))
        expected[7]+=4+shape['caller_clean']
        accesses.insert(0,(UC_MEM_WRITE,sp,4))
    observed=[]
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,
                 lambda uc,kind,at,size,val,data: observed.append((kind,at,size)))
    if its_call:
        from struct import pack
        cpu.mem_write(RETURN-9,b'\xe8'+pack('<i',CODE+entry-(RETURN-4))+b'\x8d\x64\x24'+bytes((shape['caller_clean'],)))
        cpu.reg_write(UC_X86_REG_ESP,sp+4)
    cpu.emu_start(RETURN-9 if its_call else CODE+entry,stop,count=8)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    assert [cpu.reg_read(r) for r in REGS]==expected
    assert observed==accesses,(cut['symbol'],observed,accesses)
    assert bytes(cpu.mem_read(F-16,len(initial)))==initial



# Independent original frame contract: (current SP relative F,home,suffix,width,destination).
CONTRACTS={
 'read_horizon':(0,12,80,4,'ebx'),'read_angle':(-4,80,84,2,'ecx'),
 'read_y':(-4,16,84,4,'edx'),'read_x':(-8,20,88,4,'eax'),
 'read_z':(-8,8,88,4,'ebx'),'reload_y':(0,16,80,4,'edx'),
 'reload_x':(0,20,80,4,'eax'),
 'world_horizon':(0,12,80,4,'edi'),'world_angle':(-4,80,84,2,'ecx'),
 'world_y':(-8,16,88,4,'edx'),'world_x':(-8,20,88,4,'eax'),
 'world_reload_y':(0,16,80,4,'edx'),'world_reload_x':(0,20,80,4,'eax'),
 'world_z':(-4,8,84,4,'ebx'),
 'map_zoom':(0,4,80,4,'eax'),
 'map_angle_before':(0,80,80,2,'ecx'),'map_angle_overlay':(0,80,80,2,'ecx'),
 'map_y_before':(0,16,80,4,'edx'),'map_y_overlay':(0,16,80,4,'edx'),
 'map_x_before':(0,20,80,4,'eax'),'map_x_overlay':(0,20,80,4,'eax')}

def main(exe,obj_path,z_path):
    if not __debug__: raise RuntimeError('Assertions must remain enabled')
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+0x25600:ENTRY+0x25600+3376]
    assert checksum(owner)=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers']
    count=0
    for module,path in ((None,obj_path),(world_z,z_path)):
        obj=path.read_bytes()
        verify=verify_context if module is None else module.verify_context
        bind=bind_section if module is None else module.bind_section
        private,fixups=verify(obj);assert fixups==()
        for name,a,b,address in (SECTIONS if module is None else module.SECTIONS):
            operation=name.removeprefix('render_view_fields_')
            sp,home,suffix,width,dest=CONTRACTS[operation]
            cut=dict(symbol=name,result=dest,frame=dict(owner_sp_from_F=sp,owner_home=home,
                                                      caller_clean=suffix,read_width=width))
            original=reference[address+0x25600:address+0x25600+b-a]
            placed,fields=bind(obj,name,address,{})
            assert original==placed
            verify_leaf_relocations(placed,fields,pointers,address,code_bindings={})
            for slot in (0,15):
                for value in VALUES:
                    for flags in FLAGS:
                        replay(original,0,CODE+len(original),False,cut,slot,value,flags)
                        replay(placed,0,CODE+len(placed),False,cut,slot,value,flags)
                        replay(private,a,RETURN,True,cut,slot,value,flags)
                        count+=1
    assert count==882
    print('PASS:88 C frame bytes;882 guarded original/placed/private real CALL triples;80/84/88-byte caller cleanup,exact signed-word/dword reads,all registers andflags;no gameplay callbacks')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    parser.add_argument('z',type=Path)
    args=parser.parse_args();main(args.exe,args.obj,args.z)
