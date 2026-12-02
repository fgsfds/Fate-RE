"""Replay listener guards, rank traversal and native caller-cleaned context."""
import argparse
from pathlib import Path
from dataclasses import dataclass
from struct import pack,pack_into
from hashlib import sha256
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS
import check_render_overlay_clip as common
import check_render_gameplay_middle as text_model
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_render_listener_rank as rank
OWNER,END,DS,BIAS=common.OWNER,common.END,common.DS,common.BIAS
F,PRIVATE,CALLER,RETURN=common.F,common.PRIVATE,common.CALLER,common.RETURN
REGS,SEED=common.REGS,common.SEED
BEGIN,STOP=0x2d096,0x2d133
FMT_TEXT=b"(Player %ld's view)\0"
CALLS={'format':(0x601f3,0x60222,0x2d0ff,0x63),
       'length':(0x60381,0x60399,0x2d113,0x77),
       'draw':(0x560de,0x4918d,0x2d133,0x97)}
def word(v):return pack('<I',v&0xffffffff)
def signed(v):return common.signed(v)
def address(name):return DS+rank.DATA['_'+name]

def images(reference,obj):
    assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[OWNER+BIAS:END+BIAS]
    assert sha256(owner).hexdigest()=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers'];assert len(dict(pointers.between(OWNER,END)))==217
    private,_=rank.verify_context(obj);private=bytearray(private);placed=bytearray(owner);total=0
    for name,a,b,at in rank.SECTIONS:
        body,fields=rank.bind_section(obj,name,at,{})
        assert body==owner[at-OWNER:at-OWNER+b-a]
        verify_leaf_relocations(body,fields,pointers,at,code_bindings={})
        placed[at-OWNER:at-OWNER+b-a]=body;total+=len(body)
    assert total==78 and placed==owner
    assert reference[0x9b600+rank.DATA['_listener_view_format']:0x9b600+rank.DATA['_listener_view_format']+len(FMT_TEXT)]==FMT_TEXT
    for name,(target,ret,_,_) in CALLS.items():
        instruction=bytes.fromhex('c20800') if name=='draw' else b'\xc3'
        assert reference[ret+BIAS:ret+BIAS+len(instruction)]==instruction
    # The effective text ABI preserves ESI/EDI/EBP via its shared return.
    assert reference[0x560de+BIAS:0x560e1+BIAS].hex()=='565755'
    assert reference[0x4918a+BIAS:0x49190+BIAS].hex()=='5d5f5ec20800'
    original=bytearray(owner)
    for at,target in pointers.between(OWNER,END):
        pack_into('<I',original,at-OWNER,target);pack_into('<I',placed,at-OWNER,target)
    for at,name,relative,addend in rank.MODEL['fixups']:
        value=rank.FUNCTIONS[name]-(PRIVATE+at+4) if relative else DS+rank.DATA[name]+addend
        pack_into('<I',private,at,value&0xffffffff)
    return bytes(original),bytes(placed),bytes(private)

@dataclass(frozen=True)
class Case:
    count:int=2
    guarded:int=1
    local:int=0
    head:int=3
    listener:int=7
    chain:tuple=((3,7),(7,-1))
    ordinal_override:int|None=None
    width:int=640
    length:int|None=None
    formatted:bytes|None=None
    late_width:int|None=None
    late_payload:bytes|None=None

CASES=(Case(count=-32768),Case(count=1),Case(count=32767,guarded=-32768,local=-32768),
 Case(guarded=0,local=0),Case(head=-32768,listener=15,width=-2147483648),
 Case(),Case(listener=15,chain=((3,7),(7,0),(0,-32768)),width=2147483647),
 Case(guarded=15,local=7,listener=3,width=-321),
 Case(head=15,listener=0,chain=((15,0),(0,-1)),ordinal_override=0xffffffff,
      width=-2147483648,length=0xffffffff,late_width=2147483647,late_payload=b"later"),
 Case(ordinal_override=0x7fffffff,width=-1,length=0x40000001),
 Case(ordinal_override=0x7ffffffe,width=0),
 Case(formatted=b"edited",late_width=-321,late_payload=b"post"),
 Case(head=-1,listener=-32768,width=1),
 Case(count=32767,guarded=3,local=-32768,head=0,listener=7,
      chain=((0,15),(15,7),(7,-1)),ordinal_override=0xfffffffe,width=321))

def scalar(case):
    trace=[('read',address('player_count'),2,pack('<h',case.count))]
    if case.count<2:return trace,None,None,0
    trace += [('read',address('listener_index'),2,pack('<h',case.guarded)),
              ('read',address('local_player'),2,pack('<h',case.local))]
    if case.guarded==case.local:return trace,None,None,0
    player=case.head;ordinal=1;steps=0;links=dict(case.chain)
    trace += [('read',address('first_player'),2,pack('<h',player)),
              ('read',address('listener_index'),2,pack('<h',case.listener)),
              ('write',F+0x4c,4,word(ordinal))]
    while player>=0 and player!=case.listener:
        if steps==0 and case.ordinal_override is not None:ordinal=case.ordinal_override
        trace.append(('read',F+0x4c,4,word(ordinal)))
        next_player=links.get(player,-1)
        trace.append(('read',address('next_player')+player*2,2,pack('<h',next_player)))
        ordinal=(ordinal+1)&0xffffffff;player=next_player;steps+=1
        trace.append(('write',F+0x4c,4,word(ordinal)))
        assert steps<=16
    trace.append(('read',F+0x4c,4,word(ordinal)))
    return trace,player,ordinal,steps

def replay(image,case,private=False,*,stop_at_continuation=None,private_returns=None,private_ordinal_read=0x3a):
    cpu=common.Uc(common.UC_ARCH_X86,common.UC_MODE_32);cpu.mem_map(0x10000,0x400000)
    cpu.mem_write(PRIVATE if private else OWNER,image)
    for name,(target,ret,_,_) in CALLS.items():
        cpu.mem_write(target,bytes.fromhex('c20800') if name=='draw' else b'\xc3')
    stack=bytearray((i*73+43)&255 for i in range(0x200))
    cpu.mem_write(F-0x80,bytes(stack))
    for reg,value in zip(REGS,SEED):cpu.reg_write(reg,value)
    for name,value in (('player_count',case.count),('listener_index',case.guarded),('local_player',case.local),('first_player',case.head)):
        cpu.mem_write(address(name),pack('<h',value))
    links=bytearray(pack('<16h',*([ -1 ]*16)))
    for slot,value in case.chain:pack_into('<h',links,slot*2,value)
    cpu.mem_write(address('next_player'),bytes(links))
    cpu.mem_write(address('presentation_width'),word(case.width))
    cpu.mem_write(address('listener_view_format'),FMT_TEXT)
    buffer=bytearray([0xa7]*128);cpu.mem_write(address('status_message_buffer'),bytes(buffer))
    expected_prefix,terminal,ordinal,steps=scalar(case)
    active=ordinal is not None
    formatted=(f"(Player {signed(ordinal)}'s view)".encode() if case.formatted is None else case.formatted) if active else b''
    measured=len(formatted.split(b'\0',1)[0]) if case.length is None else case.length
    visible=formatted if case.late_payload is None else case.late_payload
    width=case.width if case.late_width is None else case.late_width
    x=((width>>1)-measured*4)&0xffffffff
    trace=[];stack_events=[];listener_reads=0;override_done=False
    targets={value[0]:name for name,value in CALLS.items()}
    def memory(uc,access,at,size,value,data):
        nonlocal listener_reads,override_done
        mode='read' if access==common.UC_MEM_READ else 'write'
        if mode=='read' and at==address('listener_index'):
            listener_reads+=1
            if listener_reads==2:uc.mem_write(at,pack('<h',case.listener))
        if (mode=='read' and at==F+0x4c and not override_done
              and uc.reg_read(UC_X86_REG_EIP)==(PRIVATE+private_ordinal_read if private else 0x2d0d6)
              and case.ordinal_override is not None):
            uc.mem_write(at,word(case.ordinal_override));override_done=True
        value=bytes(uc.mem_read(at,size)) if mode=='read' else int(value).to_bytes(size,'little')
        row=(mode,at,size,value)
        if F-0x80<=at<F+0x180 and at!=F+0x4c:stack_events.append(row)
        else:trace.append(row)
    def callback(uc,pc,size,data):
        if pc not in targets:return
        name=targets[pc];sp=uc.reg_read(UC_X86_REG_ESP)
        owner_ret=CALLS[name][2];private_ret=PRIVATE+(private_returns or {}).get(name,CALLS[name][3])
        assert bytes(uc.mem_read(sp,4))==word(private_ret if private else owner_ret)
        status=address('status_message_buffer')
        if name=='format':
            args=tuple(int.from_bytes(uc.mem_read(sp+offset,4),'little') for offset in (4,8,12))
            assert args==(status,address('listener_view_format'),ordinal)
            trace.append(('call',name,args))
            uc.mem_write(status,formatted+b'\0');uc.reg_write(REGS[0],len(formatted));uc.reg_write(UC_X86_REG_EFLAGS,0x8d7)
        elif name=='length':
            assert uc.reg_read(REGS[0])==status
            assert bytes(uc.mem_read(status,len(formatted)+1))==formatted+b'\0'
            trace.append(('call',name,(status,)))
            if case.late_width is not None:uc.mem_write(address('presentation_width'),word(width))
            if case.late_payload is not None:uc.mem_write(status,visible+b'\0')
            uc.reg_write(REGS[0],measured);uc.reg_write(UC_X86_REG_EFLAGS,0x8c7)
        else:
            args=tuple(uc.reg_read(reg) for reg in (REGS[0],REGS[3],REGS[1],REGS[2]))
            assert args==(x,0,24,0xffffffff)
            assert tuple(int.from_bytes(uc.mem_read(sp+offset,4),'little') for offset in (4,8))==(status,0)
            assert bytes(uc.mem_read(status,len(visible)+1))==visible+b'\0'
            trace.append(('call',name,args))
            for reg,value in zip((REGS[0],REGS[3],REGS[1],REGS[2]),text_model.DRAW_CLOBBERS):uc.reg_write(reg,value)
            uc.reg_write(UC_X86_REG_EFLAGS,text_model.DRAW_FLAGS)
    cpu.hook_add(common.UC_HOOK_MEM_READ|common.UC_HOOK_MEM_WRITE,memory);cpu.hook_add(UC_HOOK_CODE,callback)
    start,stop=BEGIN,STOP
    if private:
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-RETURN)+bytes.fromhex('8d64244c'))
        cpu.reg_write(UC_X86_REG_ESP,F+4);start,stop=CALLER,(RETURN if stop_at_continuation is None else PRIVATE+stop_at_continuation)
    cpu.emu_start(start,stop,count=500)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    registers=tuple(cpu.reg_read(reg) for reg in REGS)
    expected_trace=list(expected_prefix)
    expected_stack_events=[]
    if private:expected_stack_events.append(('write',F,4,word(RETURN)))
    if active:
        expected_trace += [('call','format',(address('status_message_buffer'),address('listener_view_format'),ordinal)),
          ('call','length',(address('status_message_buffer'),)),
          ('read',address('presentation_width'),4,word(width)),('call','draw',(x,0,24,0xffffffff))]
        def ret(name):return PRIVATE+(private_returns or {}).get(name,CALLS[name][3]) if private else CALLS[name][2]
        expected_stack_events += [('write',F-4,4,word(ordinal)),
          ('write',F-8,4,word(address('listener_view_format'))),('write',F-12,4,word(address('status_message_buffer'))),
          ('write',F-16,4,word(ret('format'))),('read',F-16,4,word(ret('format'))),
          ('write',F-4,4,word(0)),('write',F-8,4,word(address('status_message_buffer'))),
          ('write',F-12,4,word(ret('length'))),('read',F-12,4,word(ret('length'))),
          ('write',F-12,4,word(ret('draw'))),('read',F-12,4,word(ret('draw')))]
        assert registers[5]==ordinal and registers[6]==terminal&0xffffffff
        if steps:assert registers[4]==ordinal
        pack_into('<I',stack,0x80+0x4c,ordinal)
        buffer[:len(formatted)+1]=formatted+b'\0'
        if case.late_payload is not None:buffer[:len(visible)+1]=visible+b'\0'
    else:assert registers[6]==SEED[6]
    if private and stop_at_continuation is None:expected_stack_events.append(('read',F,4,word(RETURN)))
    assert trace==expected_trace,(case,private,trace,expected_trace)
    assert stack_events==expected_stack_events
    for mode,at,size,value in expected_stack_events:
        if mode=='write':stack[at-(F-0x80):at-(F-0x80)+size]=value
    assert bytes(cpu.mem_read(F-0x80,len(stack)))==stack
    assert bytes(cpu.mem_read(address('status_message_buffer'),len(buffer)))==buffer
    assert bytes(cpu.mem_read(address('next_player'),len(links)))==links
    assert registers[7]==F+(4 if private and stop_at_continuation is None else 0)
    if private and stop_at_continuation is None:
        cpu.emu_start(RETURN,RETURN+4,count=1)
        assert cpu.reg_read(UC_X86_REG_ESP)==F+80
        assert cpu.reg_read(UC_X86_REG_EFLAGS)==registers[8]
    return registers[:7]+registers[8:],trace

def main(exe,obj):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    original,placed,private=images(exe.read_bytes(),obj.read_bytes())
    for case in CASES:
        expected=replay(original,case)
        assert replay(placed,case)==expected
        assert replay(private,case,True)==expected
    print('PASS:78 native listener bytes;14 scalar/original/placed/private CALL cases;count/equality bypasses,negative links,listener reread,unsigned ordinal wrap,late width/text and all registers/flags;frame/return guards and76-byte cleanup;format/length/draw ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
