"""Check every placed field/arithmetic cut and the complete private C helpers."""
import argparse
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
from check_start_hook import DS,image
from check_board_hinge_fields import arithmetic_flags
from bind_player_motion_fields import DATA,MODEL,SECTIONS,verify_context,bind_section
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations,TARGET_SHA256
from le_fixups import read_le_fixups,pointer_range
from check_player_horizontal import REG,INITIAL,FRAME,PRIVATE,CALLER,MASK,s16,s32,load
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP

ACTIVE=DS+0x630ac
ARITHMETIC=0x8d5
VECTORS=((0,0xffffffff,1),(1,0x7fffffff,1),(0x7fff,0x80000000,0x80000000),
         (0xfedc8000,17,0xffffffff),(0x80000000,0x7ffffffe,2),(0xffffffff,1,0xffffffff),
         (0xa15ac000,0xffffffff,0xffffffff),(0x12340000,0x89ab3de7,0x71c34015))
PREDICATES={'has_forward':('eax',lambda raw:bool(raw&255)),
            'has_hit':('ebx',lambda raw:bool(raw&65535)),
            'hit_is_sprite':('ecx',lambda raw:raw>=0xc000)}

def logical_flags(value,width,initial):
    mask=(1<<width)-1;value &=mask
    return ((initial&~ARITHMETIC)
        |(4 if (value&255).bit_count()%2==0 else 0)
        |(0x40 if not value else 0)|(0x80 if value>>(width-1) else 0))

def replay(memory,name,code,address,index,private=False):
    name=name.removeprefix('player_motion_').removesuffix('_')
    raw,left,right=VECTORS[index]
    state=dict(INITIAL,eax=raw,ebx=left,ecx=raw,edx=right,esi=raw,edi=index%16,esp=FRAME)
    if name=='has_forward':state['edx']=raw
    if name=='sector_pointer':state['ecx']=2*(index%16)
    frame=bytearray(bytes((i*19+5)&255 for i in range(0x1c+16)))
    pack_into('<I',frame,0x18,raw);pack_into('<I',frame,0x10,raw^0x80000000)
    active=bytearray(b'\x56'*16+b'\x9b'*16+b'\xc7'*16)
    expected=dict(state);ignore=0
    if name=='input':expected['eax']=raw
    elif name=='save_angle_offset':pack_into('<I',frame,0x10,state['ebx'])
    elif name=='read_angle_offset':expected['eax']=raw^0x80000000
    elif name=='idle':
        expected['eax']=state['eax']&0xffff00ff
        active[16+state['edi']]=0
        expected['flags']=logical_flags(0,8,state['flags']);ignore=0x10
    elif name in ('player_ebx','player_eax'):
        expected['ebx' if name=='player_ebx' else 'eax']=s16(state['esi'])&MASK
    elif name=='sector_offset':expected['ecx']=(2*state['eax'])&MASK
    elif name=='strafe_byte':
        expected['edx']=((state['ecx']&127)-(state['ecx']&128))&MASK
    elif name in ('scale_forward','scale_strafe'):
        dest='ebx' if name=='scale_forward' else 'edx'
        a,b=state[dest],state['eax'];product=s32(a)*s32(b)
        expected[dest]=(a*b)&MASK
        expected['flags']=(state['flags']&~0x801)|(0x801 if not -0x80000000<=product<=0x7fffffff else 0)
        ignore=0xd4 # PF/AF/ZF/SF are architecturally undefined after IMUL.
    elif name=='sector_pointer':
        base=DS+0x5acfc;result=(state['ecx']+base)&MASK
        expected['ecx']=result
        expected['flags']=arithmetic_flags(state['ecx'],base,result,state['flags'],False)
    else:
        assert name in PREDICATES,name
        dest,predicate=PREDICATES[name]
        if private:
            value=state['edx'] if name=='has_forward' else state['eax']
            expected[dest]=int(predicate(value));ignore=ARITHMETIC
        elif name=='hit_is_sprite':
            expected['flags']=arithmetic_flags(state['eax'],0xc000,(state['eax']-0xc000)&MASK,state['flags'],True)
        else:
            value=state['edx'] if name=='has_forward' else state['eax']
            width=8 if name=='has_forward' else 16
            expected['flags']=logical_flags(value,width,state['flags']);ignore=0x10

    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory))
    # Preserve the original initial cells before applying the independently modeled write.
    initial_frame=bytearray(bytes((i*19+5)&255 for i in range(0x1c+16)))
    pack_into('<I',initial_frame,0x18,raw);pack_into('<I',initial_frame,0x10,raw^0x80000000)
    uc.mem_write(FRAME,bytes(initial_frame))
    uc.mem_write(ACTIVE-16,b'\x56'*16+b'\x9b'*16+b'\xc7'*16)
    uc.mem_write(address,code)
    if private:
        uc.mem_write(CALLER,b'\xe8'+pack('<i',address-(CALLER+5)))
        state['esp']=FRAME+4;expected['esp']=FRAME+4
        pack_into('<I',frame,0,CALLER+5)
        start,stop=CALLER,CALLER+5
    else:start,stop=address,address+len(code)
    for reg,value in state.items():uc.reg_write(REG[reg],value)
    uc.emu_start(start,stop,count=48)
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    actual={reg:uc.reg_read(r) for reg,r in REG.items()}
    assert all(actual[reg]==value for reg,value in expected.items() if reg!='flags'),(name,index,private,expected,actual)
    assert (expected['flags']^actual['flags'])&~ignore==0,(name,index,private,expected,actual)
    assert uc.mem_read(FRAME,len(frame))==frame,(name,index,private)
    assert uc.mem_read(ACTIVE-16,len(active))==active,(name,index,private)
    return actual,bytes(frame),bytes(active)

def main(exe,obj_path):
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    memory=image(reference);pointers=read_le_fixups(reference)['pointers']
    obj=obj_path.read_bytes();verify_context(obj);private_runs={};triples=0
    for alias,a,b,address in SECTIONS:
        public=next(name for _,start,name in reversed(MODEL['publics']) if start<=a)
        if public not in private_runs:
            private,fields=bind_leaf_details(obj,public,DATA,address=PRIVATE)
            private=load(private,{at:v+DS for at,v in fields.items()})
            private_runs[public]=[replay(memory,public,private,PRIVATE,i,True) for i in range(len(VECTORS))]
        body,fields=bind_section(obj,alias,address,{})
        original=reference[address+0x25600:address+0x25600+len(body)]
        assert body==original
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        actual=load(original,pointer_range(pointers,address,len(body)))
        placed=load(body,{at:v+DS for at,v in fields.items()})
        for i in range(len(VECTORS)):
            assert replay(memory,public,actual,address,i)==replay(memory,public,placed,address,i)
            triples+=1
    assert triples==144 and len(private_runs)*len(VECTORS)==112
    print('PASS:67 C bytes,2 DATA;144 per-site comparisons,112 complete private calls;frame guards,raw SI,partial AH,predicates and arithmetic flags checked')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
