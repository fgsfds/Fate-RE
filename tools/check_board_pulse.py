"""Check exact board pulse sections and their caller-cleaned frame contracts."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack,pack_into,unpack_from
from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP
from check_start_hook import DS,image
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups,pointer_range
from verify_c_leaf import verify_leaf_relocations
from bind_board_pulse_sections import DATA,SECTIONS,verify_context,bind_section
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
OWNER=0x2a56e

START, END = 0xfc, 0x19a
BASE = OWNER + START
FRAME, CALLER = 0x3fe100, 0x3fe500
FRAME_SIZE, GUARD = 0x2c, 16
SECTOR_RANGES = ((0,0),(1,3),(4,2),(6,2))
REG = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX,
           edx=UC_X86_REG_EDX, esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI,
           ebp=UC_X86_REG_EBP, esp=UC_X86_REG_ESP, flags=UC_X86_REG_EFLAGS)
INITIAL = dict(eax=0xa11bf2d5, ebx=0x13570071, ecx=0x6789abcd,
               edx=0x12345678, esi=0x0042ad92, edi=0x36571892,
               ebp=0xba17cd39, flags=0x8d7)
CASES = (
    ('empty',0,0,(3,1)), ('negative count',-1,0xff,(3,1)),
    ('rising peak',2,60,(3,1)), ('reflected peak',2,64,(3,1)),
    ('end of period',2,124,(3,1)), ('negative clock',2,0xffffffa0,(3,1)),
    ('zero walls',1,116,(0,1)),
)


def sha(value):
    return sha256(value).hexdigest()


def relocate(code, refs):
    relocated = bytearray(code)
    for at, target in refs.items():
        pack_into('<I',relocated,at,target)
    return bytes(relocated)


def check_behavior(memory, code, case, private=False):
    name, count, clock, table = case
    uc=Uc(UC_ARCH_X86,UC_MODE_32)
    uc.mem_map(0,len(memory))
    uc.mem_write(0,memory)
    uc.mem_write(BASE,code)
    for addr, data in (
        (0x7dece,pack('<h',count)), (0x770b8,pack('<I',clock)),
        (0x1ccac,pack('<2h',*table)),
    ):
        uc.mem_write(DS+addr,data)
    sectors = bytearray(b'\x43'*(40*4))
    for sector,(first,num) in enumerate(SECTOR_RANGES):
        pack_into('<2h',sectors,40*sector,first,num)
    walls = bytearray(b'\x64'*(32*9))
    sector_addr, wall_addr = DS+0x27c3a0, DS+0x2310a0
    uc.mem_write(sector_addr-GUARD,b'S'*GUARD+bytes(sectors)+b's'*GUARD)
    uc.mem_write(wall_addr-GUARD,b'W'*GUARD+bytes(walls)+b'w'*GUARD)
    frame = bytearray(b'\x9a'*(FRAME_SIZE+2*GUARD))
    uc.mem_write(FRAME-GUARD,bytes(frame))
    begin, stop = BASE, OWNER+END
    esp = FRAME
    if private:
        begin, stop = CALLER, CALLER+5
        esp += 4
        uc.mem_write(CALLER,b'\xe8'+pack('<i', BASE-stop))
        pack_into('<I',frame,GUARD,stop)
    for name_,value in dict(INITIAL,esp=esp).items():
        uc.reg_write(REG[name_],value)
    uc.emu_start(begin,stop,count=400)
    regs={k:uc.reg_read(v) for k,v in REG.items()}
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    assert regs['esp']==esp and regs['ebp']==INITIAL['ebp'] and regs['ecx']==INITIAL['ecx']
    assert regs['edi']==max(0,count)
    assert regs['eax']==(count & 0xffffffff)
    ramp=(clock & 127)>>2
    shade=ramp if ramp<16 else 31-ramp
    for sector in table[:max(0,count)]:
        sectors[40*sector+0x14]=shade
        sectors[40*sector+0x1c]=shade
        first,num=SECTOR_RANGES[sector]
        for wall in range(first, first+num):
            walls[32*wall+0x14]=shade
    assert uc.mem_read(sector_addr-GUARD,len(sectors)+2*GUARD)==b'S'*GUARD+sectors+b's'*GUARD
    assert uc.mem_read(wall_addr-GUARD,len(walls)+2*GUARD)==b'W'*GUARD+walls+b'w'*GUARD
    actual=bytes(uc.mem_read(FRAME-GUARD,len(frame)))
    mutable=set()
    if count>0:
        latest=table[count-1]
        first,num=SECTOR_RANGES[latest]
        for offset,value in ((0xc,shade),(0x18,latest)):
            assert unpack_from('<I',actual,GUARD+offset)[0]==value
            mutable.update(range(GUARD+offset,GUARD+offset+4))
        for offset,value in ((0x1c,first+num),(0x28,first)):
            assert unpack_from('<h',actual,GUARD+offset)[0]==value
            mutable.update(range(GUARD+offset,GUARD+offset+4))
        assert regs['esi']==first+num
    assert all(observed==expected for i,(observed,expected) in enumerate(zip(actual,frame))
               if i not in mutable)
    return dict(case=name,count=count,shade=shade,regs=regs,stop=stop,
                frame=actual.hex(),sector_sha256=sha(sectors),wall_sha256=sha(walls))


def replay_tail(memory, code, start_word, stop_word):
    """Enter from the owner's retained jump with live ESI, DL and frame."""
    tail, condition, stop = BASE+0x79, BASE+0x85, BASE+0x98
    uc=Uc(UC_ARCH_X86,UC_MODE_32)
    uc.mem_map(0,len(memory))
    uc.mem_write(0,memory)
    uc.mem_write(tail,code)
    table=DS+0x2310a0
    walls=bytearray(b'\x36'*(32*4))
    guard=b'W'*GUARD
    uc.mem_write(table-GUARD,guard+walls+guard)
    uc.mem_write(DS+0x7dece,pack('<h',2))
    frame=bytearray(b'\xc5'*(FRAME_SIZE+2*GUARD))
    pack_into('<I',frame,GUARD+0x28,start_word)
    pack_into('<I',frame,GUARD+0x1c,stop_word)
    uc.mem_write(FRAME-GUARD,bytes(frame))
    start=unpack_from('<h',pack('<I',start_word))[0]
    end=unpack_from('<h',pack('<I',stop_word))[0]
    before=dict(INITIAL,esp=FRAME,esi=start & 0xffffffff,edi=1,edx=0xabcd000b)
    for k,v in before.items():
        uc.reg_write(REG[k],v)
    if start < end:
        assert 0<=start<end<=4, 'The fixture must use valid wall indices'
        for index in range(start,end):
            walls[index*32+0x14]=0xb
    uc.emu_start(condition,stop,count=60)
    after={k:uc.reg_read(v) for k,v in REG.items()}
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    assert all(after[k]==before[k] for k in REG if k not in ('eax','esi','edi','flags'))
    assert after['edi']==2 and after['eax']==2 and after['esi']==(max(start,end)&0xffffffff)
    assert uc.mem_read(table-GUARD,len(walls)+2*GUARD)==guard+walls+guard
    assert uc.mem_read(FRAME-GUARD,len(frame))==frame
    return dict(start_word=start_word,stop_word=stop_word,start=start,end=end,
                regs=after,frame_sha256=sha(frame),walls_sha256=sha(walls))


def check(executable,obj,planes=None,primitives=None):
    assert sha(executable)==TARGET_SHA256
    memory=bytes(image(executable));original=memory[BASE:OWNER+END]
    pointers=read_le_fixups(executable)['pointers'];mixed=bytearray(original)
    private,fields=verify_context(obj);private=bytearray(private)
    for site,name,addend in fields:pack_into('<I',private,site,DS+DATA[name]+addend)
    phase_sections=tuple(r for r in SECTIONS if BASE<=r[3]<OWNER+END)
    data_fields=0
    for symbol,begin,end,address in phase_sections:
        code,refs=bind_section(obj,symbol,address,{})
        assert code==executable[address+0x25600:address+0x25600+end-begin]
        verify_leaf_relocations(code,refs,pointers,address,code_bindings={});data_fields+=len(refs)
        loaded=bytearray(code)
        for site,target in refs.items():pack_into('<I',loaded,site,DS+target)
        mixed[address-BASE:address-BASE+len(loaded)]=loaded
    assert data_fields==4
    for extra,module in ((planes,'bind_board_pulse_planes'),(primitives,'bind_board_pulse_primitives')):
        if extra is None:continue
        from importlib import import_module
        binder=import_module(module)
        for symbol,begin,end,address in binder.SECTIONS:
            if not BASE<=address<OWNER+END:continue
            code,refs=binder.bind_section(extra,symbol,address,{})
            assert code==executable[address+0x25600:address+0x25600+end-begin]
            verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
            loaded=bytearray(code)
            for site,target in refs.items():pack_into('<I',loaded,site,DS+target)
            mixed[address-BASE:address-BASE+len(loaded)]=loaded
    assert bytes(mixed)==original
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    for _,begin,end,address in phase_sections:
        for i in machine.disasm(bytes(mixed[address-BASE:address-BASE+end-begin]),address):
            if i.group(CS_GRP_JUMP):assert address<=i.operands[0].imm<address+end-begin
    count=0
    for case in CASES:
        before=check_behavior(memory,original,case)
        after=check_behavior(memory,bytes(mixed),case)
        assert before==after
        check_behavior(memory,bytes(private),case,True);count+=3
    for start,end in ((0xbeef0001,0x8ace0003),(0x12340002,0xabcdffff),(0xfedc0001,0x45670001)):
        before=replay_tail(memory,original[0x79:0x98],start,end)
        after=replay_tail(memory,bytes(mixed[0x79:0x98]),start,end)
        assert before==after;count+=2
    mutations=0
    changed=bytearray(mixed)
    mask=next(i.address-BASE for i in machine.disasm(original,BASE) if bytes(i.bytes)==b'\x83\xe0\x7f')
    changed[mask+2]=0x3f
    try:check_behavior(memory,bytes(changed),CASES[3])
    except AssertionError:mutations+=1
    else:raise AssertionError('Wrong shade period was not rejected')
    changed=bytearray(mixed)
    wall_site=next(site for site,target in pointer_range(pointers,BASE,len(original)).items() if target==DS+0x2310b4)
    pack_into('<I',changed,wall_site,DS+0x2310b5)
    try:check_behavior(memory,bytes(changed),CASES[2])
    except AssertionError:mutations+=1
    else:raise AssertionError('Wrong wall field was not rejected')
    assert count==27 and mutations==2
    print(f'PASS: {sum(b-a for _,a,b,_ in phase_sections)} exact bytes/4 DATA LE sites; {count} original/placed/private frame and shade cases, {mutations} mutations')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    parser.add_argument('--planes',type=Path)
    parser.add_argument('--primitives',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes(),
          args.planes.read_bytes() if args.planes else None,
          args.primitives.read_bytes() if args.primitives else None)
