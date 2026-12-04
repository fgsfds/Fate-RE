"""Replay the two live sector reads and visibility decision through native C."""
import argparse
from pathlib import Path
from struct import pack,pack_into
from hashlib import sha256
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS
import check_render_overlay_clip as common
from check_render_gameplay_coordinates import add_flags
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_render_sector_visibility as visibility
OWNER,END,DS,BIAS=common.OWNER,common.END,common.DS,common.BIAS
PRIVATE,CALLER,RETURN,F=common.PRIVATE,common.CALLER,common.RETURN,common.F
REGS,SEED=common.REGS,common.SEED
BEGIN,STOP,CALLEE=0x2cf2f,0x2cf69,0x34211
RESULT,FLAGS=0xa71e5209,0x246
def word(value):return pack('<I',value&0xffffffff)
def address(name):return DS+visibility.DATA['_'+name]

def images(reference,obj):
    assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[OWNER+BIAS:END+BIAS]
    assert sha256(owner).hexdigest()=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers'];assert len(dict(pointers.between(OWNER,END)))==217
    private,_=visibility.verify_context(obj);private=bytearray(private);placed=bytearray(owner);total=0
    for name,a,b,at in visibility.SECTIONS:
        body,fields=visibility.bind_section(obj,name,at,{})
        assert body==owner[at-OWNER:at-OWNER+b-a]
        verify_leaf_relocations(body,fields,pointers,at,code_bindings={})
        placed[at-OWNER:at-OWNER+b-a]=body;total+=len(body)
    assert total==58 and placed==owner
    # The real board finalizer saves/restores every non-EAX GPR it uses.
    assert reference[CALLEE+BIAS:CALLEE+BIAS+9].hex()=='53515256575583ec10'
    assert reference[CALLEE+BIAS+713:CALLEE+BIAS+723].hex()=='83c4105d5f5e5a595bc3'
    original=bytearray(owner)
    for at,target in pointers.between(OWNER,END):
        pack_into('<I',original,at-OWNER,target);pack_into('<I',placed,at-OWNER,target)
    for at,name,relative,addend in visibility.MODEL['fixups']:
        value=visibility.FUNCTIONS[name]-(PRIVATE+at+4) if relative else DS+visibility.DATA[name]+addend
        pack_into('<I',private,at,value&0xffffffff)
    return bytes(original),bytes(placed),bytes(private)

# First sector chooses the byte; the live second read chooses its bit.
CASES=((-32768,-1,128,0),(-1,0,1,255),(0,7,128,0),(1,8,0,255),
       (32767,0,128,1),(32767,32767,255,0),(7,0,0,1),(-8,-32768,1,0),
       (8191,7,127,255),(-8192,-1,128,0),(0,0,255,0),(0,7,0,128))

def replay(image,slot,case,initial_flags,private=False):
    first,second,visible,late=case
    cpu=common.Uc(common.UC_ARCH_X86,common.UC_MODE_32);cpu.mem_map(0x10000,0x400000)
    cpu.mem_write(PRIVATE if private else OWNER,image);cpu.mem_write(CALLEE,b'\xc3')
    stack=bytearray((i*73+43)&255 for i in range(0x200));cpu.mem_write(F-0x80,bytes(stack))
    sectors=bytearray((i*29+11)&255 for i in range(32))
    pack_into('<h',sectors,slot*2,first);cpu.mem_write(address('player_sector'),bytes(sectors))
    window=bytearray((i*29+7)&255 for i in range(8192))
    byte_index=4096+(first>>3);window[byte_index]=visible
    cpu.mem_write(address('sector_visibility_window'),bytes(window))
    initial=list(SEED);initial[0]=slot;initial[8]=initial_flags
    for reg,value in zip(REGS,initial):cpu.reg_write(reg,value)
    events=[];stack_events=[];calls=[];reads=0;core=[]
    sector_at=address('player_sector')+slot*2
    byte_at=address('sector_visibility_window')+byte_index
    def memory(uc,access,at,size,value,data):
        nonlocal reads
        mode='read' if access==common.UC_MEM_READ else 'write'
        if mode=='read' and at==sector_at:
            reads+=1
            if reads==2:
                uc.mem_write(at,pack('<h',second));uc.mem_write(byte_at,bytes((late,)))
        value=bytes(uc.mem_read(at,size)) if mode=='read' else int(value).to_bytes(size,'little')
        row=(mode,at,size,value)
        if F-0x80<=at<F+0x180:stack_events.append(row)
        else:events.append(row)
    def hook(uc,pc,size,data):
        if pc==CALLEE:
            sp=uc.reg_read(UC_X86_REG_ESP)
            calls.append(uc.reg_read(REGS[0]))
            assert sp==F-(8 if private else 4)
            assert bytes(uc.mem_read(sp,4))==word(PRIVATE+63 if private else STOP)
            uc.reg_write(REGS[0],RESULT);uc.reg_write(UC_X86_REG_EFLAGS,FLAGS)
        if private and pc==PRIVATE+63:core.append(tuple(uc.reg_read(r) for r in REGS))
    cpu.hook_add(common.UC_HOOK_MEM_READ|common.UC_HOOK_MEM_WRITE,memory)
    cpu.hook_add(UC_HOOK_CODE,hook)
    start,stop=BEGIN,STOP
    if private:
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-RETURN))
        cpu.reg_write(UC_X86_REG_ESP,F+4);start,stop=CALLER,RETURN
    cpu.emu_start(start,stop,count=80)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    registers=tuple(cpu.reg_read(r) for r in REGS)
    bit=second&7;seen=bool(visible&(1<<bit))
    expected=list(initial);expected[0]=(1<<bit) if seen else RESULT
    expected[1]=visible;expected[2]=bit;expected[3]=first&0xffffffff
    expected[7]=F+4 if private else F
    assert registers[:8]==tuple(expected[:8])
    assert calls==([] if seen else [first&0xffffffff]) and reads==2
    assert events==[('read',sector_at,2,pack('<h',first)),('read',byte_at,1,bytes((visible,))),('read',sector_at,2,pack('<h',second))]
    writes=[];stack_reads=[]
    if private:
        writes=[('write',F,4,word(RETURN)),('write',F-4,1,bytes((visible,)))]
        stack_reads=[('read',F-4,1,bytes((visible,)))]
    if not seen:
        at=F-(8 if private else 4);ret=PRIVATE+63 if private else STOP
        writes.append(('write',at,4,word(ret)));stack_reads.append(('read',at,4,word(ret)))
    if private:stack_reads.append(('read',F,4,word(RETURN)))
    assert [r for r in stack_events if r[0]=='write']==writes
    assert [r for r in stack_events if r[0]=='read']==stack_reads
    for mode,at,size,value in writes:stack[at-(F-0x80):at-(F-0x80)+size]=value
    assert bytes(cpu.mem_read(F-0x80,len(stack)))==stack
    pack_into('<h',sectors,slot*2,second);window[byte_index]=late
    assert bytes(cpu.mem_read(address('player_sector'),32))==sectors
    assert bytes(cpu.mem_read(address('sector_visibility_window'),8192))==window
    state=core[0] if private else registers
    if private:
        assert len(core)==1 and state[7]==F-4
        assert registers[8]==add_flags(F-4,4,state[8])
    return state[:7]+(state[8]&~0x10,),events,calls


def replay_mask(image,bits,flags,private=False):
    cpu=common.Uc(common.UC_ARCH_X86,common.UC_MODE_32);cpu.mem_map(0x10000,0x400000)
    cpu.mem_write(PRIVATE if private else OWNER,image)
    stack=bytearray((i*73+43)&255 for i in range(0x200));cpu.mem_write(F-0x80,bytes(stack))
    expected=list(SEED);expected[1]=bits;expected[8]=flags
    for reg,value in zip(REGS,expected):cpu.reg_write(reg,value)
    events=[]
    cpu.hook_add(common.UC_HOOK_MEM_READ|common.UC_HOOK_MEM_WRITE,
        lambda uc,access,at,size,value,data:events.append((access,at,size)))
    start,stop=0x2cf56,0x2cf5c
    if private:
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE+67-RETURN))
        start,stop=CALLER,RETURN;pack_into('<I',stack,0x7c,RETURN)
    cpu.emu_start(start,stop,count=4)
    value=bits&255;expected[1]=value
    expected[8]=(flags&~0x8d5)|(0x40 if not value else 0)|(4 if value.bit_count()%2==0 else 0)
    actual=tuple(cpu.reg_read(r) for r in REGS)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    assert actual[:8]==tuple(expected[:8]) and actual[8]&~0x10==expected[8]&~0x10
    assert bytes(cpu.mem_read(F-0x80,len(stack)))==stack
    assert events==([(common.UC_MEM_WRITE,F-4,4),(common.UC_MEM_READ,F-4,4)] if private else [])

def main(exe,obj):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    original,placed,private=images(exe.read_bytes(),obj.read_bytes());count=0
    for slot in (0,15):
        for case in CASES:
            for flags in (0x202,0xed7):
                expected=replay(original,slot,case,flags)
                assert replay(placed,slot,case,flags)==expected
                assert replay(private,slot,case,flags,True)==expected
                count+=1
    assert count==48
    mask_cases=0
    for bits in (0,0xfffff000,0xfffff0ff,0x12348080,0x80000001,0x7fffffff):
        for flags in (0x202,0xed7):
            replay_mask(original,bits,flags);replay_mask(placed,bits,flags)
            replay_mask(private,bits,flags,True);mask_cases+=1
    assert mask_cases==12
    print('PASS:12 widening-mask original/placed/private CALL triples,all GPRs and defined logical flags;AF uncredited')
    print('PASS:58 native visibility bytes;48 scalar/original/placed/private CALL triples;ordered live sector reread,full8192-byte signed index window,bit mask and caller registers,shadow byte/return guards;finalizer ABI-stubbed,private cleanup flags separate')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
