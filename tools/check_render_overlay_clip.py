"""Replay both overlay clip loops through the owner and genuine private CALLs."""
import argparse
from pathlib import Path
from struct import pack,pack_into,unpack
from hashlib import sha256
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_READ,UC_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS,UC_X86_REG_EIP
from verify_c_leaf import parsed_leaf_object,TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_render_overlay_clip as clip

OWNER,END,BIAS,DS=0x2c48d,0x2d1bd,0x25600,0x80000
PRIVATE,CALLER,F=0x310100,0x330100,0x340800
RETURN=CALLER+5
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
SEED=(0xa123dabc,0x12323456,0x23456789,0x3456789a,0x814f00dc,0x452376aa,0x98543210,F,0xed7)
MASK=0xffffffff

def signed(v):return ((v&MASK)^0x80000000)-0x80000000
def word(v):return pack('<I',v&MASK)
def address(name):return DS+clip.DATA['_'+name]

def images(reference,obj):
    assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[OWNER+BIAS:END+BIAS]
    assert sha256(owner).hexdigest()=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers'];assert len(dict(pointers.between(OWNER,END)))==217
    private,_=clip.verify_context(obj);private=bytearray(private);placed=bytearray(owner);total=0
    for name,a,b,at in clip.SECTIONS:
        body,fields=clip.bind_section(obj,name,at,{})
        assert body==owner[at-OWNER:at-OWNER+b-a]
        verify_leaf_relocations(body,fields,pointers,at,code_bindings={})
        placed[at-OWNER:at-OWNER+b-a]=body;total+=len(body)
    assert total==123 and placed==owner
    original=bytearray(owner)
    for at,target in pointers.between(OWNER,END):
        pack_into('<I',original,at-OWNER,target);pack_into('<I',placed,at-OWNER,target)
    for at,name,relative,addend in clip.MODEL['fixups']:
        assert not relative;pack_into('<I',private,at,DS+clip.DATA[name]+addend)
    return bytes(original),bytes(placed),bytes(private)

# Signed width, signed height, live bottom values, first column.
CASES=(
 ((-32768,),-32768,(0,),7),((0,),32767,(0x7fffffff,),0),
 ((1,),1,(183,),0),((3,),5,(181,190,180),2),
 ((4,3,2),0,(0x7fffffff,-2147483648),5),
 ((1,3,3,3),-32768,(-1,32767,-32768),0),
 ((320,),367,(366,),0),((2,),32767,(-2147483648,),100))

def replay(image,kind,case,private=False):
    widths,height,bottoms,left=case
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0x10000,0x400000)
    cpu.mem_write(PRIVATE if private else OWNER,image)
    stack=bytearray((i*73+43)&255 for i in range(0x200))
    pack_into('<I',stack,0x80,0x893e000f)
    cpu.mem_write(F-0x80,bytes(stack))
    initial=list(SEED);initial[3]=left
    for reg,value in zip(REGS,initial):cpu.reg_write(reg,value)
    table=bytearray((i*37+9)&255 for i in range(1024))
    delta=bytes((i*109+1)&255 for i in range(320))
    cpu.mem_write(address('startdmost'),bytes(table))
    cpu.mem_write(address('overlay_column_delta'),delta)
    cpu.mem_write(address('overlay_height'),pack('<h',height))
    width_reads=bottom_reads=0;events=[];abi=[]
    def read(uc,access,at,size,value,data):
        nonlocal width_reads,bottom_reads
        if at==address('overlay_width'):
            value=widths[min(width_reads,len(widths)-1)];width_reads+=1;uc.mem_write(at,pack('<h',value))
        if at==address('window_bottom'):
            value=bottoms[min(bottom_reads,len(bottoms)-1)];bottom_reads+=1;uc.mem_write(at,word(value))
        row=('read',at,size,bytes(uc.mem_read(at,size)))
        if private and at in (F,F+4):abi.append(row)
        else:events.append(row)
    def write(uc,access,at,size,value,data):
        row=('write',at,size,int(value).to_bytes(size,'little'))
        if private and at in (F,F+4):abi.append(row)
        else:events.append(row)
    cpu.hook_add(UC_HOOK_MEM_READ,read);cpu.hook_add(UC_HOOK_MEM_WRITE,write)
    start,stop=(0x2cb68,0x2cbbb) if kind=='before' else (0x2cca4,0x2ccd4)
    if private:
        offset=0 if kind=='before' else 90
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE+offset-RETURN)+bytes.fromhex('8d64244c'))
        cpu.reg_write(UC_X86_REG_ESP,F+8)
        start=CALLER;stop=RETURN
    cpu.emu_start(start,stop,count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    regs=tuple(cpu.reg_read(r) for r in REGS)
    # Independent scalar loop, with live width and bottom rereads.
    column=0;expected_table=bytearray(table);expected_bottom_reads=0
    row=184-(height>>1)
    limit=signed(bottoms[0]+1) if kind=='after' else None
    if kind=='after':expected_bottom_reads=1
    while column<widths[min(column,len(widths)-1)]:
        if kind=='before':
            limit=signed(bottoms[min(column,len(bottoms)-1)]+1)
            expected_bottom_reads+=1
            edge=min(limit,signed(row+delta[column]))
        else:edge=limit
        pack_into('<H',expected_table,(left+column)*2,edge&0xffff)
        column+=1
    assert width_reads==column+1 and bottom_reads==expected_bottom_reads
    assert regs[6]==column
    assert bytes(cpu.mem_read(address('startdmost'),len(table)))==expected_table
    assert bytes(cpu.mem_read(address('overlay_column_delta'),len(delta)))==delta
    expected_stack=bytearray(stack)
    pack_into('<I',expected_stack,0x80+0x44,(row if kind=='before' else limit)&MASK)
    pack_into('<I',expected_stack,0x80+0x48,left)
    if private:
        pack_into('<I',expected_stack,0x84,RETURN)
        pack_into('<I',expected_stack,0x80,SEED[1])
        assert [(x[0],x[1],x[2]) for x in abi]==[('write',F+4,4),('write',F,4),('read',F,4),('read',F+4,4)]
        assert abi[0][3]==word(RETURN) and abi[1][3]==word(SEED[1])
        assert regs[7]==F+8
        before_flags=regs[8]
        cpu.emu_start(RETURN,RETURN+4,count=1)
        assert cpu.reg_read(UC_X86_REG_ESP)==F+84
        assert cpu.reg_read(UC_X86_REG_EFLAGS)==before_flags
    else:assert regs[7]==F
    assert bytes(cpu.mem_read(F-0x80,len(stack)))==expected_stack
    return regs[:7]+regs[8:],events


def replay_store(image,kind,column,edge,flags,private=False):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0x10000,0x400000)
    cpu.mem_write(PRIVATE if private else OWNER,image)
    stack=bytearray((i*73+43)&255 for i in range(0x200))
    cpu.mem_write(F-0x80,bytes(stack))
    table=bytearray((i*37+9)&255 for i in range(1024))
    cpu.mem_write(address('startdmost'),bytes(table))
    registers=list(SEED);registers[0]=column;registers[3]=edge;registers[8]=flags
    for reg,value in zip(REGS,registers):cpu.reg_write(reg,value)
    events=[]
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,
        lambda uc,access,at,size,value,data:events.append((access,at,size)))
    start=0x2cba8 if kind=='before' else 0x2ccc1
    stop=start+8
    if private:
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE+145-RETURN))
        start,stop=CALLER,RETURN
        pack_into('<I',stack,0x7c,RETURN)
    cpu.emu_start(start,stop,count=4)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    assert tuple(cpu.reg_read(r) for r in REGS)==tuple(registers)
    pack_into('<H',table,column*2,edge&0xffff)
    assert bytes(cpu.mem_read(address('startdmost'),len(table)))==table
    assert bytes(cpu.mem_read(F-0x80,len(stack)))==stack
    expected=[(UC_MEM_WRITE,address('startdmost')+column*2,2)]
    if private:expected=[(UC_MEM_WRITE,F-4,4)]+expected+[(UC_MEM_READ,F-4,4)]
    assert events==expected

def main(exe,obj):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    original,placed,private=images(exe.read_bytes(),obj.read_bytes())
    for kind in ('before','after'):
        for case in CASES:
            expected=replay(original,kind,case)
            assert replay(placed,kind,case)==expected
            assert replay(private,kind,case,True)==expected
    store_cases=0
    for kind in ('before','after'):
        for column in (0,319):
            for edge in (0xdead8000,0xabc7ffff,0xfff00001,0x7fff7fff):
                for flags in (0x202,0x246,0xed7):
                    replay_store(original,kind,column,edge,flags)
                    replay_store(placed,kind,column,edge,flags)
                    replay_store(private,kind,column,edge,flags,True)
                    store_cases+=1
    assert store_cases==48
    print('PASS:48 isolated store original/placed/private CALL triples;full EDX carrier,word truncation,all GPRs/flags,table and return guards')
    print('PASS:123 native clip bytes;16 scalar/original/placed/private CALL cases;live signed width and bottom, wrap and clamp, full GPRs/flags, frame/table guards, real EBP result and 76-byte cleanup;no callbacks')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
