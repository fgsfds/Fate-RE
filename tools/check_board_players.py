"""Check native player-loop spans against ordered state access and owner registers."""
import argparse
from pathlib import Path
from struct import pack,unpack
from unittest.mock import patch
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE
from unicorn.x86_const import *
from check_fwrite_advance import subtraction_flags
from check_runtime_copy_interiors import mutate_code,mutate_external
from le_fixups import read_le_fixups
from verify_c_leaf import BOARD_PLAYER_PARTS,DATA_OFFSETS,FUNCTION_ADDRESSES,LEAF_SECTION_BRANCHES,bind_leaf_details,verify_leaf_relocations

BASE=0x27bdc;END=0x27d05;DATA=0x80000;STACK=0x3ff000
FIELDS={'x':0x5ad9c,'y':0x5ad5c,'z':0x5ad1c,'angle':0x6308c,'sector':0x5acfc,
        'status':0x6319c,'height':0x5ae1c,'state_a':0x630bc,'state_b':0x62edc,
        'previous_sector':0x5acdc,'mode':0x62f1c,'horizon':0x62f8c,'sprite':0x62f2c,
        'old_x':0x2caac,'old_y':0x2caec,'old_z':0x2ca6c,'short_a':0x6304c,
        'short_b':0x6317c,'old_horizon':0x2ca2c,'old_height':0x2cb2c,'old_angle':0x209fc,
        'presentation':0x287e90,'minimum':0x7ded8}
SHORT={'angle','sector','previous_sector','sprite','short_a','short_b','old_angle','presentation','minimum'}

def compose(image,obj):
    result=bytearray(image[BASE+0x25600:END+0x25600]);seen=set();pointers=read_le_fixups(image)['pointers'];sites=0
    for symbol,(a,b,at) in BOARD_PLAYER_PARTS.items():
        address=0x27b5e+at
        code,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=address,functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,address)
        offset=address-BASE;covered=set(range(offset,offset+len(code)))
        assert not seen&covered;seen|=covered;sites+=len(refs)
        result[offset:offset+len(code)]=code
    assert len(seen)==248 and sites==28,(len(seen),sites)
    assert result==image[BASE+0x25600:END+0x25600],'Placed player-loop differs'
    return bytes(result)


def mapped(image,code):
    result=bytearray(code)
    for at,value in read_le_fixups(image)['pointers'].items():
        if BASE<=at<END:result[at-BASE:at-BASE+4]=pack('<I',value)
    return bytes(result)


def exercise(code,width,values):
    memory=bytearray(b'\xa5'*0x290000)
    def size(name):return 1 if name=='mode' else (2 if name in SHORT else 4)
    def address(name,index=0):return FIELDS[name]+size(name)*index
    for name,value in zip(('x','y','z','angle','sector'),values):
        n=size(name);memory[address(name):address(name)+n]=(value&((1<<(8*n))-1)).to_bytes(n,'little')
    memory[FIELDS['presentation']:FIELDS['presentation']+2]=pack('<H',width)
    before=bytes(memory);events=[];index=0
    def read(name):
        at=address(name);n=size(name);v=int.from_bytes(memory[at:at+n],'little');events.append(('r',DATA+at,n,v));return v
    def write(name,i,v):
        at=address(name,i);n=size(name);v&=(1<<(8*n))-1;memory[at:at+n]=v.to_bytes(n,'little');events.append(('w',DATA+at,n,v))
    def put_index(v):events.append(('w',STACK+4,4,v))
    def get_index(v):events.append(('r',STACK+4,4,v))
    put_index(0)
    for i in range(16):
        get_index(i)
        x=read('x');angle=read('angle')
        for name,v in (('status',1000),('x',x),('angle',angle),('state_a',0),('height',768),('state_b',0)):write(name,i,v)
        y=read('y');sector=read('sector')
        for name,v in (('y',y),('sector',sector),('previous_sector',sector),('mode',3),('horizon',100)):write(name,i,v)
        w=read('presentation');write('sprite',i,0xffff);z=read('z');write('minimum',0,w+1)
        write('old_x',i,read('x'));y=read('y');write('z',i,z);write('old_y',i,y)
        z=read('z');write('short_a',i,0);write('old_z',i,z)
        horizon=read('horizon');write('short_b',i,0);write('old_horizon',i,horizon)
        height=read('height');write('old_height',i,height);write('old_angle',i,read('angle'));put_index(i+1)
    get_index(16)
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(BASE,code);cpu.mem_write(DATA,before)
    frame=b'\x93'*28;cpu.mem_write(STACK,frame)
    regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
    for reg,value in zip(regs,(0x1234aabb,0,501,0xffffffff,4096,0xffffffff,4096)):cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_ESP,STACK);cpu.reg_write(UC_X86_REG_EFLAGS,0x202)
    actual=[]
    def access(machine,kind,at,n,value,_data):
        if DATA<=at<DATA+len(memory) or at==STACK+4:
            value=value if kind==UC_MEM_WRITE else int.from_bytes(machine.mem_read(at,n),'little')
            actual.append(('w' if kind==UC_MEM_WRITE else 'r',at,n,value))
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access)
    cpu.emu_start(BASE,END,count=2000)
    assert cpu.reg_read(UC_X86_REG_EIP)==END
    assert actual==events,'Ordered player memory accesses differ'
    assert cpu.mem_read(DATA,len(memory))==memory,'Player memory/canaries differ'
    assert tuple(cpu.reg_read(r) for r in regs)==(16,768,0,15,1000,0xffffffff,0)
    assert cpu.reg_read(UC_X86_REG_ESP)==STACK
    assert cpu.mem_read(STACK,28)==frame[:4]+pack('<I',16)+frame[8:]
    assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==subtraction_flags(16,16,0)


def check(image,obj):
    code=compose(image,obj);native=mapped(image,code);original=mapped(image,image[BASE+0x25600:END+0x25600])
    cases=[(w,v) for w in (0,1,99,32767,32768,65534,65535) for v in ((-12345,67890,-8192,1536,17),(0,0,0,-32768,-1),(-2147483648,2147483647,-1,32767,0))]
    for w,v in cases:
        for version in (original,native):exercise(version,w,v)
    negatives=0
    for corrupt in (mutate_code(obj,0x98,0x88),mutate_code(obj,474,0xcb),mutate_external(obj,b'_frame_old_angle',b'_frame_old_anglf')):
        try:compose(image,corrupt)
        except ValueError as e:assert str(e) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(e)
        else:raise AssertionError('Private player context mutation accepted')
        negatives+=1
    total,placed,targets=LEAF_SECTION_BRANCHES['board_player_context_']
    for site in targets:
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'board_player_context_':(total,placed,wrong)}):
                try:compose(image,obj)
                except (AssertionError,ValueError) as e:assert str(e)==('Section branch compiler target differs' if field==1 else 'Placed player-loop differs'),str(e)
                else:raise AssertionError('Wrong player branch accepted')
            negatives+=1
    with patch.dict(DATA_OFFSETS,{'_frame_old_height':DATA_OFFSETS['_frame_old_height']+4}):
        try:compose(image,obj)
        except ValueError as e:assert str(e).startswith('Original LE relocation sites or targets differ'),str(e)
        else:raise AssertionError('Wrong old-height DATA accepted')
    negatives+=1
    wrong=bytearray(native);wrong[0x27c26-BASE+1]=0x14
    try:exercise(bytes(wrong),*cases[0])
    except AssertionError:pass
    else:raise AssertionError('Wrong zero register escaped oracle')
    negatives+=1
    print(f'PASS:248 native player bytes,28 typed LE,{len(cases)} original/C cases,16 slots,ordered reads/writes,whole DATA canaries,owner frame/registers,{negatives} negatives; 49 partial-register bytes retained ASM')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('executable',type=Path);p.add_argument('object',type=Path);a=p.parse_args();check(a.executable.read_bytes(),a.object.read_bytes())
