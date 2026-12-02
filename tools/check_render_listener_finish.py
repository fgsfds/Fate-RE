"""Check merged listener guard ingress and the two exact external finish tails."""
import argparse
from pathlib import Path
from struct import pack,pack_into
from hashlib import sha256
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS
import check_render_overlay_clip as common
import check_render_listener_rank as prefix
import check_render_gameplay_finish as footer
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_render_listener_finish as phase
OWNER,END,DS,BIAS=common.OWNER,common.END,common.DS,common.BIAS
F,PRIVATE,CALLER,RETURN=common.F,common.PRIVATE,common.CALLER,common.RETURN
REGS,SEED=common.REGS,common.SEED
BEGIN,FINISH,STOP=0x2d096,0x2d133,0x2d1b4
def word(v):return pack('<I',v&0xffffffff)

def images(reference,obj):
    assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[OWNER+BIAS:END+BIAS]
    assert sha256(owner).hexdigest()=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers'];assert len(dict(pointers.between(OWNER,END)))==217
    private,_=phase.verify_context(obj);private=bytearray(private);placed=bytearray(owner)
    for name,a,b,at in phase.SECTIONS:
        body,fields=phase.bind_section(obj,name,at,{})
        assert body==owner[at-OWNER:at-OWNER+b-a]
        verify_leaf_relocations(body,fields,pointers,at,code_bindings={})
        placed[at-OWNER:at-OWNER+b-a]=body
    assert placed==owner
    original=bytearray(owner)
    for at,target in pointers.between(OWNER,END):
        pack_into('<I',original,at-OWNER,target);pack_into('<I',placed,at-OWNER,target)
    for at,name,relative,addend in phase.MODEL['fixups']:
        value=phase.FUNCTIONS[name]-(PRIVATE+at+4) if relative else DS+phase.DATA[name]+addend
        pack_into('<I',private,at,value&0xffffffff)
    for target,(name,cleanup,ret) in footer.CALLBACKS.items():
        expected=bytes.fromhex('c20800') if cleanup else b'\xc3'
        assert reference[ret+BIAS:ret+BIAS+len(expected)]==expected
    return bytes(original),bytes(placed),bytes(private)

def replay_finish(image,case,bypass,private=False):
    cpu=common.Uc(common.UC_ARCH_X86,common.UC_MODE_32);cpu.mem_map(0x10000,0x400000)
    cpu.mem_write(PRIVATE if private else OWNER,image)
    for target,(name,cleanup,ret) in footer.CALLBACKS.items():
        cpu.mem_write(target,bytes.fromhex('c20800') if cleanup else b'\xc3')
    stack=bytearray((i*73+43)&255 for i in range(0x200));cpu.mem_write(F-0x80,bytes(stack))
    for reg,value in zip(REGS,SEED):cpu.reg_write(reg,value)
    pages={((DS+footer.D[name])&~0xfff):bytearray((i*17+43)&255 for i in range(4096)) for name in footer.FIELDS}
    pages.setdefault((DS+phase.DATA['_player_count'])&~0xfff,bytearray((i*17+43)&255 for i in range(4096)))
    pages.setdefault((DS+phase.DATA['_listener_index'])&~0xfff,bytearray((i*17+43)&255 for i in range(4096)))
    for at,data in pages.items():cpu.mem_write(at,bytes(data))
    def put(at,value,size):
        value=footer.raw(value,size);cpu.mem_write(at,value.to_bytes(size,'little'))
        page=at&~0xfff;pages[page][at-page:at-page+size]=value.to_bytes(size,'little')
    count=1 if bypass=='count' else 2
    put(DS+phase.DATA['_player_count'],count,2)
    put(DS+phase.DATA['_listener_index'],7,2);put(DS+phase.DATA['_local_player'],7,2)
    for name,size in footer.FIELDS.items():put(DS+footer.D[name],case[name],size)
    trace=[];header=[];tails=set();last_pc=None;stack_reads=[]
    field_at={DS+footer.D[name]:(name,size) for name,size in footer.FIELDS.items()}
    header_at={DS+phase.DATA[name] for name in ('_player_count','_listener_index','_local_player')}
    def memory(uc,access,at,size,value,data):
        mode='read' if access==common.UC_MEM_READ else 'write'
        if F-0x80<=at<F+0x180:
            assert at in ({F,F-4,F-8,F-12} if private else {F-4,F-8,F-12})
            assert size==4
            if mode=='write':pack_into('<I',stack,at-(F-0x80),value&0xffffffff)
            else:stack_reads.append(at)
            return
        if at in header_at:
            assert mode=='read' and size==2;header.append(at);return
        assert at in field_at
        name,width=field_at[at];assert size==width
        if mode=='read':value=int.from_bytes(uc.mem_read(at,size),'little')
        else:
            value=footer.raw(value,size)
            page=at&~0xfff;pages[page][at-page:at-page+size]=value.to_bytes(size,'little')
        trace.append((mode,footer.D[name],size,value))
    def callback(uc,pc,size,data):
        nonlocal last_pc
        prior=last_pc;last_pc=pc
        if pc not in footer.CALLBACKS:return
        label,cleanup,ret_site=footer.CALLBACKS[pc]
        sp=uc.reg_read(UC_X86_REG_ESP)
        if private and label=='restore':
            assert prior in (PRIVATE+0x108,PRIVATE+0x11d)
            assert sp==F and bytes(uc.mem_read(sp,4))==word(RETURN)
            tails.add(prior-PRIVATE)
        else:
            assert sp==F-4-cleanup
            ret=int.from_bytes(uc.mem_read(sp,4),'little')
            assert bytes(uc.mem_read(ret-5,5))==b'\xe8'+pack('<i',pc-ret)
            assert (PRIVATE<=ret<=PRIVATE+phase.SIZE) if private else (BEGIN<=ret<=STOP)
        args=tuple(int.from_bytes(uc.mem_read(sp+4+i,4),'little') for i in range(0,cleanup,4))
        registers=tuple(uc.reg_read(r) for r in footer.ARGUMENTS) if cleanup else ()
        if label=='text':
            label={DS+footer.D['out_of_sync_text']:'sync',DS+footer.D['missed_packet_text']:'miss'}[args[0]]
            # Scalar footer oracle uses DS-relative text pointers.
            scalar_args=(args[0]-DS,args[1])
        else:scalar_args=args
        trace.append(('call',label,registers,scalar_args))
        for name,value in case['mutations'].get(label,{}).items():put(DS+footer.D[name],value,footer.FIELDS[name])
        if cleanup:
            for reg,value in zip(footer.ARGUMENTS,footer.CLOBBERS):uc.reg_write(reg,value)
        else:uc.reg_write(REGS[0],0x8800a551)
        uc.reg_write(UC_X86_REG_EFLAGS,0x246)
    cpu.hook_add(common.UC_HOOK_MEM_READ|common.UC_HOOK_MEM_WRITE,memory);cpu.hook_add(UC_HOOK_CODE,callback)
    start,stop=BEGIN,STOP
    if private:
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-RETURN)+bytes.fromhex('8d64244c'))
        cpu.reg_write(UC_X86_REG_ESP,F+4);start,stop=CALLER,RETURN
    cpu.emu_start(start,stop,count=200)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    expected_state,expected_trace=footer.expected(case)
    assert trace==expected_trace,(case,private,trace,expected_trace)
    assert header==([DS+phase.DATA['_player_count']] if bypass=='count' else [DS+phase.DATA[name] for name in ('_player_count','_listener_index','_local_player')])
    for name,value in expected_state.items():
        at=DS+footer.D[name]
        assert int.from_bytes(cpu.mem_read(at,footer.FIELDS[name]),'little')==value
    for at,values in pages.items():assert bytes(cpu.mem_read(at,len(values)))==values
    assert bytes(cpu.mem_read(F-0x80,len(stack)))==stack
    state=tuple(cpu.reg_read(r) for r in REGS)
    assert state[4:7]==SEED[4:7] and state[7]==F+(4 if private else 0)
    assert len(stack_reads)==sum(r[0]=='call' for r in expected_trace)
    if private:
        assert len(tails)==1
        cpu.emu_start(RETURN,RETURN+4,count=1)
        assert cpu.reg_read(UC_X86_REG_ESP)==F+80 and cpu.reg_read(UC_X86_REG_EFLAGS)==state[8]
    return state[:7]+state[8:],tails

def main(exe,obj):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    original,placed,private=images(exe.read_bytes(),obj.read_bytes())
    for case in prefix.CASES:
        expected=prefix.replay(original,case)
        assert prefix.replay(placed,case)==expected
        assert prefix.replay(private,case,True,stop_at_continuation=157,
                             private_returns={'format':0x69,'length':0x7d,'draw':0x9d},private_ordinal_read=0x40)==expected
    seen=set();cases=footer.fixtures()
    for bypass in ('count','equal'):
        for case in cases:
            expected,_=replay_finish(original,case,bypass)
            assert replay_finish(placed,case,bypass)[0]==expected
            actual,tails=replay_finish(private,case,bypass,True)
            assert actual==expected;seen.update(tails)
    assert seen=={0x108,0x11d}
    print(f'PASS:12 native near-guard bytes;14 prefix ingress triples and{2*len(cases)} scalar/original/placed/full-private bypass CALL cases;both real external tail returns,76-byte cleanup,all GPRs/flags,page/frame guards;callback bodies ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
