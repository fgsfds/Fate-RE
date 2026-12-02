"""Verify both viewport layouts and their live ordered frame/global accesses."""
from itertools import product
from struct import pack_into
from pathlib import Path
from hashlib import sha256
import argparse
import json

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups,pointer_range
from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_OP_MEM,CS_GRP_CALL
from capstone.x86_const import X86_REG_ESP
from bind_render_gameplay_viewport import DATA,FUNCTIONS,MODEL,SECTIONS,verify_context,bind_section
ENTRY,SIZE,START,END,RAW_BIAS=0x2c48d,3376,0x2c7e6,0x2c9a2,0x25600
MACHINE=Cs(CS_ARCH_X86,CS_MODE_32);MACHINE.detail=True
def checksum(blob):return sha256(blob).hexdigest()

SETVIEW=0x56f0a
MASK=0xffffffff
F,STACK,STOP=0x3ff200,0x3ff000,0x3fff00
W,H,COUNT=0x287e90,0x287e8c,0x13ce0
TABLE=0x1c43d
PRIVATE,TEST_CALL,TEST_RETURN=0x44796,0x2c9cc,0x2c9d1
ARGS=(UC_X86_REG_EAX,UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ECX)
REGS=ARGS+(UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
REG_NAMES=('eax','edx','ebx','ecx','esi','edi','ebp','esp','eflags')
RAW_PLAYER=0xc9350007
INITIAL=(0x2ea7bf91,0x91ad2c73,0xa69b7ec4,0xf731c04a,0x1312795b,0xe1a7369b,7,F,0x246)
CASE_READS_QUADRANT=((),(0x34,),(),(0x34,))
CASE_READS_GRID=(
    (0x20,0x1c),(0x20,0x3c),(0x20,0x24),(0x20,0x34,0x30),
    (0x1c,0x38),(0x38,0x3c),(0x24,0x38),(0x34,0x38,0x30),
    (0x28,0x1c),(0x28,0x3c),(0x28,0x24),(0x28,0x34,0x30),
    (0x2c,0x1c),(0x2c,0x3c),(0x2c,0x24),(0x2c,0x30,0x34),
)


def tables(exe):
    assert checksum(exe)==TARGET_SHA256
    raw=exe[RAW_BIAS+0x2c43d:RAW_BIAS+0x2c48d]
    targets=[0x10000+int.from_bytes(raw[at:at+4],'little') for at in range(0,len(raw),4)]
    assert len(targets)==20
    assert tuple(targets[:4])==(0x2c839,0x2c841,0x2c849,0x2c852)
    assert tuple(targets[4:])==(0x2c8d2,0x2c8df,0x2c8ee,0x2c8fb,0x2c90c,0x2c919,0x2c928,
                               0x2c935,0x2c946,0x2c953,0x2c959,0x2c966,0x2c970,0x2c981,
                               0x2c98d,0x2c995)
    return b''.join(v.to_bytes(4,'little') for v in targets)


def cases():
    visible=[(count,slot) for count,size in ((4,4),(16,16)) for slot in range(size)]
    other=[(1,4),(4,-1),(5,16),(16,-1),(-32768,0),(-1,3),(5,0),(16,0x80000000)]
    widths=(640,642,643,645)
    heights=(481,483,485,487)
    for (count,slot),dims in product(visible+other,range(3)):
        if dims==0:
            w,h=(640,)*4,(480,)*4
        elif dims==1:
            w,h=widths,heights
        else:
            w,h=(1,-1,-20,717),(3,-13,721,-9)
        yield count,slot&MASK,w,h


def model(case):
    count,slot,w,h=case
    trace=[]
    frame={0x4c:slot}
    samples={W:iter(w),H:iter(h),COUNT:iter((count,))}
    def global_read(address,width=4):
        trace.append(('read',address,width))
        return next(samples[address])
    def read(offset):
        trace.append(('read',F+offset,4))
        return frame[offset]
    def write(offset,value):
        frame[offset]=value&MASK
        trace.append(('write',F+offset,4))
    number=read(0x4c)
    count=global_read(COUNT,2)
    width=global_read(W)
    max_bottom=global_read(H)-1
    half_y=global_read(H)>>1
    write(0x34,width-1)
    half_x=global_read(W)>>1
    write(0x18,number*4)
    number=read(0x4c)
    grid=count>4
    if number>(15 if grid else 3):
        return frame,trace,None
    if grid:
        write(0x3c,global_read(W)>>2)
        write(0x38,global_read(H)>>2)
        write(0x1c,read(0x3c)-1)
        write(0x20,read(0x38)-1)
        write(0x30,global_read(W)-read(0x3c))
        write(0x2c,global_read(H)-read(0x38))
        write(0x24,read(0x30)-1)
        write(0x28,read(0x2c)-1)
    assert read(0x18)==number*4
    for offset in (CASE_READS_GRID if grid else CASE_READS_QUADRANT)[number]:
        read(offset)
    if grid:
        col,row=number%4,number//4
        left=(0,frame[0x3c],half_x,frame[0x30])[col]
        right=(frame[0x1c],half_x-1,frame[0x24],frame[0x34])[col]
        top=(0,frame[0x38],half_y,frame[0x2c])[row]
        bottom=(frame[0x20],half_y-1,frame[0x28],max_bottom)[row]
    else:
        col,row=number%2,number//2
        left=(0,half_x)[col]
        right=(half_x-1,frame[0x34])[col]
        top=(0,half_y)[row]
        bottom=(half_y-1,max_bottom)[row]
    callback=tuple(v&MASK for v in (left,top,right,bottom))
    trace.append(('setview',callback))
    return frame,trace,callback


def native_caller(exe):
    room_call=exe[RAW_BIAS+TEST_CALL:RAW_BIAS+TEST_RETURN]
    call,=MACHINE.disasm(room_call,TEST_CALL)
    assert call.mnemonic=='call' and call.operands[0].imm==PRIVATE
    format_code=exe[RAW_BIAS+0x635bb:RAW_BIAS+0x635bb+641]
    cleanup,=[i for i in MACHINE.disasm(format_code,0x635bb)
              if i.mnemonic=='add' and i.op_str=='esp, 0x4c']
    assert bytes(cleanup.bytes)==bytes.fromhex('83c44c')
    return room_call,bytes(cleanup.bytes),cleanup.address


def replay(program,case,table,private,caller,witnesses):
    count,slot,widths,heights=case
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0x1000,0x288000)
    cpu.mem_map(STACK,0x1000)
    launch=TEST_CALL if private else START
    cpu.mem_write(PRIVATE if private else START,program)
    if private:
        cpu.mem_write(TEST_CALL,caller[0]+caller[1])
    # Flatten the original selector-relative CS table for this synthetic CPU.
    cpu.mem_write(TABLE,table)
    data=bytearray((i*29+47)&255 for i in range(112))
    pack_into('<I',data,12,RAW_PLAYER)
    pack_into('<I',data,12+0x4c,slot)
    cpu.mem_write(F-12,bytes(data))
    cpu.mem_write(COUNT,(count&0xffff).to_bytes(2,'little'))
    for reg,value in zip(REGS,INITIAL):
        cpu.reg_write(reg,F+8 if private and reg==UC_X86_REG_ESP else value)
    trace=[]
    wrapper=[]
    return_sp=[]
    samples={W:iter(widths),H:iter(heights)}
    def watch(uc,kind,address,size,val,extra):
        if private and address in (F,F+4):
            wrapper.append((uc.reg_read(UC_X86_REG_EIP),kind,address,size))
            return
        if not (F<=address<F+0x54 or address in (W,H,COUNT)):
            return
        if kind==UC_MEM_READ and address in samples:
            value=next(samples[address])&MASK
            uc.mem_write(address,value.to_bytes(4,'little'))
        trace.append(('read' if kind==UC_MEM_READ else 'write',address,size))
    observed={}
    pending=None
    def finish_witness(uc):
        nonlocal pending
        if pending is None:
            return
        pc,atom,before,value=pending
        after=tuple(uc.reg_read(reg) for reg in REGS)
        dest=REG_NAMES.index(atom['register'])
        assert after[dest]==value
        unaffected=set(range(len(REGS)))-{dest,8}
        assert all(after[index]==before[index] for index in unaffected)
        if atom['flags_written']:
            # XOR defines CF, PF, ZF, SF and OF and leaves AF undefined.
            assert after[8]&0x8c5==0x44
            assert (after[8]&~0x8d5)==(before[8]&~0x8d5)
            observed[pc]=(value,after[8]&0x8c5)
        else:
            assert after[8]==before[8]
            observed[pc]=(value,None)
        pending=None
    def call(uc,at,n,extra):
        nonlocal pending
        finish_witness(uc)
        if at in witnesses:
            atom=witnesses[at]
            before=tuple(uc.reg_read(reg) for reg in REGS)
            if 'frame_home' in atom:
                home=F+atom['frame_home']
                value=int.from_bytes(uc.mem_read(home,4),'little')
            elif atom['flags_written']:
                value=0
            else:
                assert atom['register'] in ('ebx','ecx')
                value=before[REG_NAMES.index(atom.get('source','esi'))]
            pending=(at,atom,before,value)
        if private and at==TEST_RETURN:
            return_sp.append(uc.reg_read(UC_X86_REG_ESP))
            assert uc.reg_read(UC_X86_REG_EBP)==7
        if at!=SETVIEW:
            return
        sp=uc.reg_read(UC_X86_REG_ESP)
        assert sp==F-4
        ret=int.from_bytes(uc.mem_read(sp,4),'little')
        assert ret==(PRIVATE+0x1fa if private else 0x2c85d)
        trace.append(('setview',tuple(uc.reg_read(r) for r in ARGS)))
        for reg,value in zip(ARGS,(0x1a1ef77d,0x195a3e6f,0xcba932c2,0xff80fa6e)):
            uc.reg_write(reg,value)
        uc.reg_write(UC_X86_REG_ESP,sp+4)
        uc.reg_write(UC_X86_REG_EIP,ret)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,watch)
    cpu.hook_add(UC_HOOK_CODE,call)
    end=TEST_RETURN+len(caller[1]) if private else END
    cpu.emu_start(launch,end,count=300)
    assert cpu.reg_read(UC_X86_REG_EIP)==end
    result=tuple(cpu.reg_read(r) for r in REGS)
    assert result[6]==7 and result[7]==F+(0x54 if private else 0)
    if private:
        assert return_sp==[F+8]
        assert wrapper==[(TEST_CALL,UC_MEM_WRITE,F+4,4),(PRIVATE,UC_MEM_WRITE,F,4),
                         (PRIVATE+0x1fa,UC_MEM_READ,F,4),(PRIVATE+0x1fb,UC_MEM_READ,F+4,4)]
    frame,expected_trace,callback=model(case)
    assert trace==expected_trace,(case,trace,expected_trace)
    for offset,value in frame.items():
        pack_into('<I',data,12+offset,value)
    if private:
        pack_into('<II',data,12,7,TEST_RETURN)
        if callback is not None:
            pack_into('<I',data,8,PRIVATE+0x1fa)
    elif callback is not None:
        pack_into('<I',data,8,0x2c85d)
    assert bytes(cpu.mem_read(F-12,len(data)))==data
    assert pending is None
    return result,trace,callback,observed


def frame_ownership(owner,private):
    original=[i for i in MACHINE.disasm(owner,ENTRY) if START<=i.address<END]
    assert all(i.mnemonic not in ('push','pop','ret','enter','leave') for i in original)
    assert [i.address for i in original if i.group(CS_GRP_CALL)]==[0x2c858]
    for ins in original:
        for op in ins.operands:
            if op.type==CS_OP_MEM and op.mem.base==X86_REG_ESP:
                assert op.mem.disp%4==0 and 8<=op.mem.disp<0x54 and op.size==4
    decoded=list(MACHINE.disasm(private,PRIVATE))
    assert decoded[0].mnemonic=='push' and decoded[0].op_str=='ebp'
    assert decoded[-2].address==PRIVATE+506 and decoded[-2].mnemonic=='pop' and decoded[-2].op_str=='ebp'
    assert decoded[-1].address==PRIVATE+507 and bytes(decoded[-1].bytes)==b'\xc3'
    for ins in decoded:
        for op in ins.operands:
            if op.type==CS_OP_MEM and op.mem.base==X86_REG_ESP:
                assert op.mem.disp%4==0 and 8<=op.mem.disp<0x54 and op.size==4

def main(exe,obj_path):
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+RAW_BIAS:ENTRY+RAW_BIAS+SIZE]
    assert checksum(owner)=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers'];owner_refs=pointer_range(pointers,ENTRY,SIZE)
    assert len(owner_refs)==217
    obj=obj_path.read_bytes();verify_context(obj)
    mixed=bytearray(owner);refs=dict(owner_refs);claimed=set();total=data=0
    for name,a,b,address in SECTIONS:
        body,fields=bind_section(obj,name,address,{})
        at=address-ENTRY
        assert body==owner[at:at+len(body)] and not claimed.intersection(range(at,at+len(body)))
        claimed.update(range(at,at+len(body)))
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
        refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
        refs.update({at+p:v+0x80000 for p,v in fields.items()})
    import bind_viewport_case_values as pool
    pool_obj=(obj_path.parent/'vpcase.obj').read_bytes()
    pool_raw,_=pool.verify_context(pool_obj)
    for name,a,b,address in pool.SECTIONS:
        body,fields=pool.bind_section(pool_obj,name,address,{})
        at=address-ENTRY
        assert body==owner[at:at+len(body)] and not claimed.intersection(range(at,at+len(body)))
        claimed.update(range(at,at+len(body)))
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
    assert (total,data)==(334,9) and mixed==owner and refs==owner_refs
    assert reference[END+RAW_BIAS:END+RAW_BIAS+4]==bytes.fromhex('0fbf1424')
    assert reference[0x57086+RAW_BIAS:0x57086+RAW_BIAS+4]==bytes.fromhex('5d5f5ec3')
    original=owner[START-ENTRY:END-ENTRY]
    placed=bytes(mixed[START-ENTRY:END-ENTRY])
    candidate,fields=bind_leaf_details(obj,'render_gameplay_viewport_',DATA,address=PRIVATE,functions=FUNCTIONS)
    assert len(candidate)==508 and len(fields)==9
    frame_ownership(owner,candidate)
    caller=native_caller(reference);table=tables(reference);trials=list(cases())
    metadata=json.loads((Path(__file__).parent/'data/viewport-case-witnesses.json').read_text(encoding='utf-8'))
    assert metadata['reference_sha256']==TARGET_SHA256 and metadata['viewport_owner_bounds']==[START,END]
    raw,_=verify_context(obj)
    actual_contexts={'vport':(raw,SECTIONS),'vpcase':(pool_raw,pool.SECTIONS)}
    owner_witnesses={};private_witnesses={};pool_atoms=set();cuts=[]
    for context in metadata['contexts']:
        code,sections=actual_contexts[context['unit']]
        assert len(code)==context['code_size'] and checksum(code)==context['unbound_code_sha256']
        lookup={name:(a,b,at) for name,a,b,at in sections}
        for cut in context['placements']:
            a,b,at=lookup[cut['symbol']]
            assert cut['private']==[a,b] and cut['owner']==[at,at+b-a] and code[a:b].hex()==cut['code']
            cuts.append(cut)
            for atom in cut['atoms']:
                assert a<=atom['private']<b and at<=atom['owner']<at+b-a
                owner_witnesses[atom['owner']]=atom
                if context['unit']=='vpcase':pool_atoms.add(atom['owner'])
                else:private_witnesses[PRIVATE+atom['private']]=atom
            for offset in cut['alternate_private_sources'].values():
                private_witnesses[PRIVATE+offset]=cut['atoms'][0]
    assert len(owner_witnesses)==47 and len(pool_atoms)==6
    active=skipped=observations=0;verified_atoms=set();checked_cells=set()
    for case in trials:
        st,trace,arg,events=replay(original,case,table,False,caller,owner_witnesses)
        patched,placed_trace,placed_arg,placed_events=replay(placed,case,table,False,caller,owner_witnesses)
        _,private_trace,private_arg,private_events=replay(candidate,case,table,True,caller,private_witnesses)
        assert patched==st and placed_trace==private_trace==trace and placed_arg==private_arg==arg
        assert events==placed_events
        label=('g' if case[0]>4 else 'q')+str(case[1]);expected=set()
        if arg is None:skipped+=1
        else:active+=1;checked_cells.add(label)
        for cut in cuts:
            if label not in cut['cases']:continue
            assert arg is not None
            for atom in cut['atoms']:
                address=atom['owner']
                offset=cut['alternate_private_sources'].get(label,atom['private'])
                if address in pool_atoms:
                    golden=(0,0x44) if atom['flags_written'] else ((case[3][0]-1)&MASK,None)
                    assert events[address]==golden
                else:assert events[address]==private_events[PRIVATE+offset]
                expected.add(address);verified_atoms.add(address);observations+=1
        assert set(events)==expected
    assert len(trials)==84 and (active,skipped)==(69,15)
    assert len(checked_cells)==20 and len(verified_atoms)==47 and observations==213
    print('PASS:334 C viewport bytes,9 DATA,1 rel32 call;3376 owner bytes/217LE exact;84 native CALL triples,20 cells,213 individual value/flag observations;76-byte suffix cleanup/EBP save/return accesses;setview ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
