"""Replay the split-screen phase with an independent argument and mutation model."""
from itertools import product
from struct import pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
from pathlib import Path
from hashlib import sha256
import argparse
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups,pointer_range
from bind_render_gameplay_view import DATA,FUNCTIONS,MODEL,SECTIONS,verify_context,bind_section
ENTRY,SIZE,START,END=0x2c48d,3376,0x2c9a6,0x2ca24
def checksum(blob):return sha256(blob).hexdigest()

INGRESS=0x2c9a2
STACK, F, RETURN = 0x3ff000,0x3ff200,0x3fff00
MASK=0xffffffff
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
ARGS=(UC_X86_REG_EAX,UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ECX)
NAMES={at:name.removesuffix('_') for name,at in FUNCTIONS.items()}
D={name.removeprefix('_render_view_'):at for name,at in DATA.items()}
FRAME={'x':0x14,'y':0x10,'z':8,'horizon':0xc,'angle':0x50}
WIDTH={'x':4,'y':4,'z':4,'horizon':4,'angle':2,'sector':2}


def s16(value):
    raw=value & 0xffff
    return (raw | 0xffff0000) if raw & 0x8000 else raw


def fixtures():
    for view,local,variant,mutation in product((0,7,15),(False,True),range(3),range(4)):
        current=view if local else (view+5)%16
        local_fields=dict(x=0x11230786 ^ variant,y=0xfeb539be ^ variant,z=0x1ad2771a ^ variant,
                          horizon=0x80000000 ^ variant,angle=(0x7ff,0x8000,0xffff)[variant])
        remote_fields=dict(x=0x897312ae ^ variant,y=0x72d8a1ac ^ variant,z=0xa9bc1206 ^ variant,
                           horizon=0x7fffffff ^ variant, angle=(0x120,0x8000,0xfffe)[variant],
                           sector=(0x7fe,0xffff,0x8000)[variant])
        replacements={}
        if mutation&1:
            replacements.update({F+FRAME['x']:(0x56ad218e,4),F+FRAME['y']:(0xcc3819ad,4)})
        if mutation&2:
            replacements.update({D['x']+4*view:(0x71ee28cd,4),D['y']+4*view:(0x3ac79e12,4)})
        yield dict(current=current,view=view,frame=local_fields,live=remote_fields,changes=replacements)


def game_address(case,name):
    return D[name]+case['view']*WIDTH[name]


def world(case):
    data={game_address(case,k):(v,WIDTH[k]) for k,v in case['live'].items()}
    data.update({F+FRAME[k]:(v,WIDTH[k]) for k,v in case['frame'].items()})
    return data


def model(case,private):
    live=world(case)
    trace=[]
    if not private:
        trace.append(('read',F,2))
    def read(at):
        val,width=live[at]
        trace.append(('read',at,width))
        return s16(val) if width==2 else val
    sector=read(game_address(case,'sector'))
    local=case['current']==case['view']
    if local:
        horizon,angle,y,x,z=(read(F+FRAME[k]) for k in ('horizon','angle','y','x','z'))
        xy=[F+FRAME['y'],F+FRAME['x']]
    else:
        angle,horizon,z,x,y=(read(game_address(case,k)) for k in ('angle','horizon','z','x','y'))
        xy=[game_address(case,k) for k in ('y','x')]
    trace.append(('call','drawrooms',(x,y,z,angle),(horizon,sector)))
    live.update(case['changes'])
    y,x=map(read,xy)
    trace.append(('call','update_sprite_view',(x,y),()))
    trace.append(('call','drawmasks',(),()))
    return trace,live


def replay(code,case,private):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0x1000,0x80000)
    cpu.mem_map(STACK,0x1000)
    begin=START if private else INGRESS
    cpu.mem_write(begin,code)
    guard_start = (D['sector']-12,D['angle']-12,D['horizon']-12,F-0)
    size = (268,56,88,96)
    guarded={at:bytearray((i*53+n*17+41)&255 for i in range(length))
             for n,(at,length) in enumerate(zip(guard_start,size))}
    raw=0x8da30000 | case['current']
    pack_into('<I',guarded[F],0,RETURN-4 if private else raw)
    def write_model(data):
        for addr,(value,width) in data.items():
            base=next(at for at,buf in guarded.items() if at<=addr<at+len(buf))
            offset=addr-base
            guarded[base][offset:offset+width]=value.to_bytes(width,'little')
    write_model(world(case))
    for addr,data in guarded.items():
        cpu.mem_write(addr,bytes(data))
    registers=(0x631cbb80,0x5ec2bed1,0x8b667308,case['current'] if private else 0x8a032576,
               0x53a121b4,0x86bbdc21,case['view'],F,0x8d7)
    for register,value in zip(REGS,registers):
        cpu.reg_write(register,value)
    trace=[];shadow=[]
    def watch(uc,kind,addr,length,value,data):
        if private and addr==F and length==4:
            shadow.append(kind)
            return
        if F<=addr<F+84 or addr<STACK:
            trace.append(('read' if kind==UC_MEM_READ else 'write',addr,length))
    def callback(uc,address,ins_size,data):
        if address not in NAMES:
            return
        name=NAMES[address]
        esp=uc.reg_read(UC_X86_REG_ESP)
        argc={'drawrooms':4,'update_sprite_view':2,'drawmasks':0}[name]
        cleanup=8 if name=='drawrooms' else 0
        assert esp==F-(12 if private else 0)-4-cleanup
        after=int.from_bytes(uc.mem_read(esp,4),'little')
        room_local=case['current']==case['view']
        expected_ip=({'drawrooms':START+(0x3f if room_local else 0x89),
                      'update_sprite_view':START+0x9c,'drawmasks':START+0xa1} if private else
                     {'drawrooms':0x2c9d1 if room_local else 0x2ca0c,
                      'update_sprite_view':0x2ca1f,'drawmasks':0x2ca24})
        assert after==expected_ip[name]
        args=tuple(uc.reg_read(reg) for reg in ARGS[:argc])
        stack=tuple(int.from_bytes(uc.mem_read(esp+4+at,4),'little') for at in range(0,cleanup,4))
        trace.append(('call',name,args,stack))
        if name=='drawrooms':
            for at,(value,width) in case['changes'].items():
                uc.mem_write(at,value.to_bytes(width,'little'))
        clobbers={'drawrooms':4,'update_sprite_view':2,'drawmasks':1}[name]
        for reg,value in zip(ARGS[:clobbers],(0xaf06114b,0xab3e794a,0x60e9aa9e,0x71a1c997)):
            uc.reg_write(reg,value)
        uc.reg_write(UC_X86_REG_ESP,esp+4+cleanup)
        uc.reg_write(UC_X86_REG_EIP,after)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,watch)
    cpu.hook_add(UC_HOOK_CODE,callback)
    stop=RETURN if private else END
    if private:
        from struct import pack
        cpu.mem_write(RETURN-9,b'\xe8'+pack('<i',START-(RETURN-4))+b'\x8d\x64\x24\x50')
        cpu.reg_write(UC_X86_REG_ESP,F+4)
    cpu.emu_start(RETURN-9 if private else begin,stop,count=140)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    out=tuple(cpu.reg_read(reg) for reg in REGS)
    assert out[4:7]==registers[4:7]
    assert out[7]==F+(84 if private else 0)
    assert shadow==([UC_MEM_WRITE,UC_MEM_READ] if private else [])
    expected_trace,expected_world=model(case,private)
    assert trace==expected_trace,(case,trace,expected_trace)
    write_model(expected_world)
    assert all(bytes(cpu.mem_read(at,len(mem)))==mem for at,mem in guarded.items())
    return out,trace



def main(exe,obj_path):
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+0x25600:ENTRY+0x25600+SIZE]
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
    import bind_render_gameplay_view_fields as fields_binder
    fields_obj=(obj_path.parent/'rviewfld.obj').read_bytes()
    fields_binder.verify_context(fields_obj)
    for name,a,b,address in fields_binder.SECTIONS:
        if not INGRESS<=address<END:continue
        body,fields=fields_binder.bind_section(fields_obj,name,address,{})
        at=address-ENTRY
        assert body==owner[at:at+len(body)] and not claimed.intersection(range(at,at+len(body)))
        claimed.update(range(at,at+len(body)))
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
    assert (total,data)==(118,9) and mixed==owner and refs==owner_refs
    original=owner[INGRESS-ENTRY:END-ENTRY]
    placed=bytes(mixed[INGRESS-ENTRY:END-ENTRY])
    private,_=bind_leaf_details(obj,'render_gameplay_view_',DATA,address=START,functions=FUNCTIONS)
    assert len(private)==167
    tests=list(fixtures());assert len(tests)==72
    for case in tests:
        org,org_trace=replay(original,case,False)
        patched,patched_trace=replay(placed,case,False)
        candidate,candidate_trace=replay(private,case,True)
        assert patched==org and patched_trace==org_trace
        assert candidate[:7]==org[:7] and candidate_trace==org_trace[1:]
    print('PASS:118 C bytes,9 DATA,4 calls;3376 owner bytes/217LE exact;72 model/original/placed/private CALL cases;80-byte caller suffix cleanup,private12-byte frame bias,live callback reloads;drawing ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
