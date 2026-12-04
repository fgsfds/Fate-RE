"""Replay the HUD control flow with mutation-aware ABI-faithful callback stubs."""
from itertools import product
from pathlib import Path
from struct import pack_into
import argparse
from hashlib import sha256
import json

from unicorn import (Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE,
                     UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE)
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import pointer_range,read_le_fixups
from bind_render_gameplay_hud import DATA,FUNCTIONS,MODEL,SECTIONS,verify_context,bind_section
ENTRY,SIZE,START,END=0x2c48d,3376,0x2ce59,0x2cefe
def checksum(blob):return sha256(blob).hexdigest()
STACK,SP,RETURN=0x3ff000,0x3ff200,0x3fff00
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
INPUT=(0x4d3aa28e,0xe17cd3a9,0x8e3711a5,0x8fb817ac,0xec78b9c1,0x47efca43,0x9d7a830c,SP,0x8d7)
ARGUMENT_REGS=(UC_X86_REG_EAX,UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ECX)
NAMES={address:symbol.removesuffix('_') for symbol,address in FUNCTIONS.items()}
CLEANUP={'draw_inventory_panel':0,'draw_status_panel':0,'draw_screen_text':8,'rotatesprite':32}
RETURN_IPS={'draw_inventory_panel':0x2ce85,'draw_status_panel':0x2ce94,
            'draw_screen_text':0x2ceb1,'rotatesprite':0x2cef6}
D={name.removeprefix('_gameplay_hud_'):offset for name,offset in DATA.items()}
WIDTH={'key':1,'cursor_mode':1,'status_mode':2,'cachecount':4,
       'window_bottom':4,'window_right':4,'window_top':4,'window_left':4}
ORDER=('window_bottom','window_right','window_top','window_left')
MASK=0xffffffff


def fixtures():
    result=[]
    for key,held,cursor,status,count in product((0,88,255),(0,1,255),(0,255,127),(0,0x8000),(0,9)):
        result.append(dict(key=key,held=held,cursor_mode=cursor,status_mode=status,cachecount=count,
                           window_left=13,window_top=27,window_right=308,window_bottom=185,
                           mutations={}))
    template=result[0]
    mutations=(
        dict(cursor_mode=0xff,status_mode=0,mutations={'draw_inventory_panel':{'status_mode':0xffff}}),
        dict(cursor_mode=0xff,status_mode=7,mutations={'draw_inventory_panel':{'status_mode':0}}),
        dict(cachecount=0,mutations={'draw_screen_text':{'cachecount':-1,'window_left':9,'window_top':7,
                                                         'window_right':638,'window_bottom':478}}),
        dict(cachecount=1,mutations={'draw_screen_text':{'cachecount':0,'window_top':111}}),
        dict(cachecount=0x80000000,mutations={'rotatesprite':{'cachecount':0x76543210}}),
        dict(cursor_mode=0xff,status_mode=0xffff,cachecount=-1,
             mutations={'draw_inventory_panel':{'status_mode':1},
                        'draw_status_panel':{'window_top':7,'cachecount':3},
                        'draw_screen_text':{'window_left':-7,'window_bottom':719},
                        'rotatesprite':{'cachecount':0x12345678}}),
    )
    result.extend(dict(template,**values) for values in mutations)
    return result


def initial_world(case):
    world={D[name]:(case[name] & ((1<<(8*size))-1),size) for name,size in WIDTH.items()}
    world[D['keys']+case['key']]=(case['held'],1)
    return world


def mutation(case,name):
    return {D[field]:(value & ((1<<(8*WIDTH[field]))-1),WIDTH[field])
            for field,value in case['mutations'].get(name,{}).items()}


def expected(case):
    world=initial_world(case)
    timeline=[]
    def read(address):
        value,width=world[address]
        timeline.append(('read',address,width))
        return value
    def write(address,value):
        _,width=world[address]
        world[address]=(value,width)
        timeline.append(('write',address,width))
    def call(name,args=(),stack=()):
        timeline.append(('call',name,args,stack))
        world.update(mutation(case,name))

    key=read(D['key'])
    address=D['keys']+key
    if read(address)>0:
        write(address,0)
        write(D['cursor_mode'],read(D['cursor_mode']) ^ 255)
    if read(D['cursor_mode']):
        call('draw_inventory_panel')
    if read(D['status_mode']):
        call('draw_status_panel')
    call('draw_screen_text',(0,100,31,MASK),(D['error_buffer'],1))
    rendered=bool(read(D['cachecount']))
    if rendered:
        bottom,right,top,left=(read(D[name]) for name in ORDER)
        call('rotatesprite',(304<<16,16<<16,0x8000,0),(0x35d,0,0,2,left,top,right,bottom))
        write(D['cachecount'],0)
    return world,timeline,rendered


def replay(program,case,private):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0x1000,0x307000)
    cpu.mem_map(STACK,0x1000)
    cpu.mem_write(START,program)
    frame=bytearray((i*31+29)&255 for i in range(0x54+12))
    if private:
        pack_into('<I',frame,0,RETURN)
    cpu.mem_write(SP,bytes(frame))
    blocks=((D['key']-8,17),(D['keys']-8,272),(D['cursor_mode']-8,17),
            (D['status_mode']-8,18),(D['cachecount']-8,20),(D['window_bottom']-8,32))
    guarded={base:bytearray((i*19+j*23+47)&255 for i in range(size))
             for j,(base,size) in enumerate(blocks)}
    def place(world):
        for address,(value,width) in world.items():
            guard=next(start for start,array in guarded.items() if start<=address<start+len(array))
            at=address-guard
            guarded[guard][at:at+width]=value.to_bytes(width,'little')
    place(initial_world(case))
    for address,array in guarded.items():
        cpu.mem_write(address,bytes(array))
    for reg,value in zip(REGS,INPUT):
        cpu.reg_write(reg,value)
    trace=[];shadow=[]
    def memory_hook(uc,access,address,size,value,data):
        if private and address==SP and size==4:shadow.append(access)
        if not STACK<=address<STACK+0x1000:
            trace.append(('read' if access==UC_MEM_READ else 'write',address,size))
    def call_hook(uc,address,size,data):
        if address not in NAMES:
            return
        name=NAMES[address]
        num=CLEANUP[name]
        esp=uc.reg_read(UC_X86_REG_ESP)
        assert esp==SP-4-num
        caller=int.from_bytes(uc.mem_read(esp,4),'little')
        assert caller==RETURN_IPS[name]
        args=tuple(uc.reg_read(reg) for reg in ARGUMENT_REGS) if num else ()
        stack=tuple(int.from_bytes(uc.mem_read(esp+4+i,4),'little') for i in range(0,num,4))
        trace.append(('call',name,args,stack))
        for at,(value,width) in mutation(case,name).items():
            uc.mem_write(at,value.to_bytes(width,'little'))
        for reg,v in zip(ARGUMENT_REGS if num else ARGUMENT_REGS[:1],
                         (0x98b4ea50,0xfbf7fe32,0x7f0807d8,0x59a1017f)):
            uc.reg_write(reg,v)
        uc.reg_write(UC_X86_REG_ESP,esp+4+num)
        uc.reg_write(UC_X86_REG_EIP,caller)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,memory_hook)
    cpu.hook_add(UC_HOOK_CODE,call_hook)
    stop=RETURN if private else END
    if private:
        from struct import pack
        cpu.mem_write(RETURN-5,b'\xe8'+pack('<i',START-RETURN))
        cpu.reg_write(UC_X86_REG_ESP,SP+4)
    cpu.emu_start(RETURN-5 if private else START,stop,count=160)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    reads=[cpu.reg_read(reg) for reg in REGS]
    assert reads[4:6]==list(INPUT[4:6])
    assert reads[7]==SP+(4 if private else 0)
    assert shadow==([UC_MEM_WRITE,UC_MEM_READ] if private else [])
    assert bytes(cpu.mem_read(SP,len(frame)))==frame
    world,timeline,rendered=expected(case)
    assert trace==timeline,(case,trace,timeline)
    place(world)
    assert all(bytes(cpu.mem_read(at,len(memory)))==memory for at,memory in guarded.items())
    if private:
        assert reads[6]==INPUT[6]
    return reads,trace,rendered



def main(exe,obj_path):
    reference=exe.read_bytes()
    assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+0x25600:ENTRY+0x25600+SIZE]
    assert checksum(owner)=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers']
    owner_refs=pointer_range(pointers,ENTRY,SIZE)
    assert len(owner_refs)==217
    for address,expected_bytes in ((0x11e54,'83c4385d5f5e5a595bc3'),
                                  (0x10924,'83c4045d5f5e5a595bc3'),
                                  (0x4918a,'5d5f5ec20800'),
                                  (0x573a3,'83c4045d5f5ec22000')):
        code=bytes.fromhex(expected_bytes)
        assert reference[address+0x25600:address+0x25600+len(code)]==code
    assert reference[END+0x25600:END+0x25600+5]==bytes.fromhex('a0c4cd1e00')
    assert pointer_range(pointers,END,5)=={1:0x26cdc4}
    obj=obj_path.read_bytes();verify_context(obj)
    mixed=bytearray(owner);claimed=set();total=data=0
    refs=dict(owner_refs)
    for name,a,b,address in SECTIONS:
        body,fields=bind_section(obj,name,address,{})
        assert body==owner[address-ENTRY:address-ENTRY+len(body)]
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        at=address-ENTRY
        assert not claimed.intersection(range(at,at+len(body)))
        claimed.update(range(at,at+len(body)))
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
        refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
        refs.update({at+p:v+0x80000 for p,v in fields.items()})
    assert (total,data)==(158,12) and mixed==owner and refs==owner_refs
    phase=owner[START-ENTRY:END-ENTRY]
    placed=mixed[START-ENTRY:END-ENTRY]
    private,_=bind_leaf_details(obj,'render_gameplay_hud_',DATA,address=START,functions=FUNCTIONS)
    assert len(private)==166
    optional=0
    for case in fixtures():
        original,original_trace,rendered=replay(phase,case,False);optional+=int(rendered)
        existing,placed_trace,placed_rendered=replay(bytes(placed),case,False)
        corrected,private_trace,private_rendered=replay(private,case,True)
        assert existing==original and placed_trace==original_trace and placed_rendered==rendered
        assert corrected[:6]==original[:6] and corrected[8]==original[8]
        assert private_trace==original_trace and private_rendered==rendered
        if rendered:assert original[6]==expected(case)[0][D['window_bottom']][0]
        else:assert corrected[6]==original[6]
    assert len(fixtures())==114 and optional==57
    print('PASS:158 C bytes,12 DATA,4 calls,4 branches;3376 owner bytes/217 LE exact;114 original/placed/private real CALL scenarios,57 clipped tile and6 callback mutation cases;drawing ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
