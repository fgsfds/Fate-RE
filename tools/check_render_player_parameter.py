"""Check signed player reads and the genuine Watcom parameter-home constructor."""
import argparse
from pathlib import Path
from hashlib import sha256
from struct import pack, pack_into
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_HOOK_CODE, UC_MEM_READ, UC_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS
from check_render_gameplay_view_fields import CODE, RETURN, F, REGS, VALUES, FLAGS
from check_render_gameplay_coordinates import add_flags
from verify_c_leaf import TARGET_SHA256, verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_render_player_parameter as parameter

def replay(code, start, result_index, value, flags, private=False):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(CODE,0x1000);cpu.mem_map(F & ~0xfff,0x1000)
    cpu.mem_write(CODE,code)
    initial=bytearray((i*53+27)&255 for i in range(64))
    pack_into('<I',initial,16,value ^ (0xffffffff if private else 0))
    cpu.mem_write(F-16,bytes(initial))
    # Owner EAX is an unrelated temporary; the private function instead takes
    # the real parameter in EAX and constructs its own initialized C home.
    registers=[value if private else 0x5623abcd,0xe5c811b4,0x849a079c,
               0x79f02b19,0xa3228a11,0xb96c4e0b,0x15378ffe,
               F+8 if private else F,flags]
    for reg,val in zip(REGS,registers):cpu.reg_write(reg,val)
    expected=[cpu.reg_read(r) for r in REGS]
    signed=(value & 0xffff) | (0xffff0000 if value & 0x8000 else 0)
    expected[result_index]=signed
    events=[];read_flags=[]
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,
        lambda uc,kind,at,size,val,data:events.append((kind,at,size)))
    def at_instruction(uc,at,size,data):
        if at==CODE+start+(1 if private else 0):
            read_flags.append(uc.reg_read(UC_X86_REG_EFLAGS))
    cpu.hook_add(UC_HOOK_CODE,at_instruction)
    if private:
        cpu.mem_write(RETURN-5,b'\xe8'+pack('<i',CODE+start-RETURN))
        begin=RETURN-5;stop=RETURN
        expected[8]=add_flags(F,4,flags)
        pack_into('<I',initial,16,value)
        pack_into('<I',initial,20,RETURN)
        wanted=[(UC_MEM_WRITE,F+4,4),(UC_MEM_WRITE,F,4),
                (UC_MEM_READ,F,2),(UC_MEM_READ,F+4,4)]
    else:
        begin=CODE+start;stop=CODE+start+len(code)
        wanted=[(UC_MEM_READ,F,2)]
    cpu.emu_start(begin,stop,count=8)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    assert [cpu.reg_read(r) for r in REGS]==expected
    assert events==wanted,(events,wanted)
    assert read_flags==[flags]
    assert bytes(cpu.mem_read(F-16,len(initial)))==initial

def main(exe,obj_path):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[0x51a8d:0x51a8d+3376]
    assert sha256(owner).hexdigest()=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    assert owner[:9]==bytes.fromhex('535156575583ec5050')
    pointers=read_le_fixups(reference)['pointers']
    obj=obj_path.read_bytes();private,fixups=parameter.verify_context(obj);assert not fixups
    assert private==bytes.fromhex('500fbf342483c404c3500fbf042483c404c3500fbf142483c404c3')
    count=0
    for name,a,b,address in parameter.SECTIONS:
        original=reference[address+0x25600:address+0x25600+b-a]
        placed,fields=parameter.bind_section(obj,name,address,{})
        assert placed==original
        verify_leaf_relocations(placed,fields,pointers,address,code_bindings={})
        result_index={1:4,10:0,19:3}[a]
        for value in VALUES:
            for flags in FLAGS:
                replay(original,0,result_index,value,flags)
                replay(placed,0,result_index,value,flags)
                replay(private,a-1,result_index,value,flags,True)
                count+=1
    assert count==126
    print('PASS:24 player-read bytes;126 original/placed/private CALL triples;real EAX parameter PUSH home, signed word, distinct return, all GPRs and guarded stack;private cleanup flags checked separately')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
