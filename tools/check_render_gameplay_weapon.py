"""Check live weapon-overlay arguments and compiler/private stack staging."""
import argparse
from pathlib import Path
from struct import pack,pack_into
from hashlib import sha256
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS,UC_X86_REG_ESI
import check_render_overlay_clip as common
from check_render_gameplay_coordinates import add_flags
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_render_gameplay_weapon as weapon

OWNER,END,DS,BIAS=common.OWNER,common.END,common.DS,common.BIAS
F,PRIVATE,CALLER,RETURN=common.F,common.PRIVATE,common.CALLER,common.RETURN
REGS,SEED=common.REGS,common.SEED
BEGIN,STOP,CALLEE=0x2cde6,0x2ce59,0x37f95
RESULT=(0xa17e1301,0xb28f2402,0xc3903503,0xd4a14604)
def address(name):return DS+weapon.DATA['_'+name]
def word(v):return pack('<I',v&0xffffffff)

def images(reference,obj):
    assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[OWNER+BIAS:END+BIAS]
    assert sha256(owner).hexdigest()=='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
    pointers=read_le_fixups(reference)['pointers'];assert len(dict(pointers.between(OWNER,END)))==217
    private,_=weapon.verify_context(obj);private=bytearray(private);placed=bytearray(owner);total=0
    for name,a,b,at in weapon.SECTIONS:
        body,fields=weapon.bind_section(obj,name,at,{})
        assert body==owner[at-OWNER:at-OWNER+b-a]
        verify_leaf_relocations(body,fields,pointers,at,code_bindings={})
        placed[at-OWNER:at-OWNER+b-a]=body;total+=len(body)
    assert total==104 and placed==owner
    assert private[0x60:0x64].hex()=='09f301d0'
    # ADD EAX,EDX and OR EBX,ESI commute on disjoint GPRs. Their flags are
    # dead on entry to the actual callee: its first flag writer is SUB ESP,4.
    assert reference[CALLEE+BIAS:CALLEE+BIAS+6].hex()=='56575583ec04'
    assert reference[0x38035+BIAS:0x3803e+BIAS].hex()=='83c4045d5f5ec20800'
    original=bytearray(owner)
    for at,target in pointers.between(OWNER,END):
        pack_into('<I',original,at-OWNER,target);pack_into('<I',placed,at-OWNER,target)
    for at,name,relative,addend in weapon.MODEL['fixups']:
        value=weapon.FUNCTIONS[name]-(PRIVATE+at+4) if relative else DS+weapon.DATA[name]+addend
        pack_into('<I',private,at,value&0xffffffff)
    return bytes(original),bytes(placed),bytes(private)

# Initial/final tile, player, x/y, buttons, forward/side/turn, sector/shade.
CASES=((0,0,0,0,0,0,0,0,0,0,0),
 (1,1,0,7,-9,0,0,0,0,0,0),
 (32767,-32768,15,-32768,32767,0xffff,-128,127,-1,1023,-128),
 (-1,-1,7,32767,-32768,0xfeff,127,-128,1,3,127),
 (258,513,1,-1,-1,0x100,1,2,4,1,-1),
 (1,2,15,0,1,0x8000,-1,0,0,1023,1),
 (-32768,32767,0,15,16,0x101,0,1,-128,0,-64))

def replay(image,case,private=False):
    tile,final_tile,player,x,y,buttons,forward,side,turn,sector,shade=case
    cpu=common.Uc(common.UC_ARCH_X86,common.UC_MODE_32);cpu.mem_map(0x10000,0x400000)
    cpu.mem_write(PRIVATE if private else OWNER,image)
    # Pinned real save/restore and RET 8; rendering body is an ABI stub.
    cpu.mem_write(CALLEE,bytes.fromhex('56575583ec0483c4045d5f5ec20800'))
    stack=bytearray((i*73+43)&255 for i in range(0x200));cpu.mem_write(F-0x80,bytes(stack))
    for reg,value in zip(REGS,SEED):cpu.reg_write(reg,value)
    cpu.mem_write(address('weapon_tile'),pack('<h',tile))
    cpu.mem_write(address('weapon_x_offset'),pack('<h',x))
    cpu.mem_write(address('weapon_y_offset'),pack('<h',y))
    cpu.mem_write(address('listener_index'),pack('<h',player))
    inputs=bytes((i*11+67)&255 for i in range(80))
    cpu.mem_write(address('weapon_input'),inputs)
    cpu.mem_write(address('weapon_input')+player*5,pack('<bbbH',forward,side,turn,buttons))
    cpu.mem_write(address('player_sector')+player*2,pack('<h',sector))
    cpu.mem_write(address('weapon_sectors')+sector*40+28,pack('<b',shade))
    input_before=bytes(cpu.mem_read(address('weapon_input'),80))
    sector_before=bytes(cpu.mem_read(address('player_sector'),32))
    trace=[];stack_events=[];calls=[];tile_reads=0
    def read(uc,access,at,size,value,data):
        nonlocal tile_reads
        if at==address('weapon_tile'):
            tile_reads+=1
            if tile_reads==2:uc.mem_write(at,pack('<h',final_tile))
        value=bytes(uc.mem_read(at,size))
        if F-0x80<=at<F+0x180:stack_events.append(('read',at,size,value))
        else:trace.append((at,size,value))
    def write(uc,access,at,size,value,data):
        assert F-0x80<=at<F+0x180
        stack_events.append(('write',at,size,int(value).to_bytes(size,'little')))
    def callback(uc,pc,size,data):
        if pc!=CALLEE:return
        sp=uc.reg_read(UC_X86_REG_ESP)
        args=tuple(uc.reg_read(r) for r in REGS[:4])
        args=(args[0],args[3],args[1],args[2],
              int.from_bytes(uc.mem_read(sp+4,4),'little'),
              int.from_bytes(uc.mem_read(sp+8,4),'little'))
        calls.append(args)
        for reg,value in zip(REGS[:4],RESULT):uc.reg_write(reg,value)
    cpu.hook_add(common.UC_HOOK_MEM_READ,read);cpu.hook_add(common.UC_HOOK_MEM_WRITE,write)
    cpu.hook_add(UC_HOOK_CODE,callback)
    start,stop=BEGIN,STOP
    if private:
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',PRIVATE-RETURN));start,stop=CALLER,RETURN
    cpu.emu_start(start,stop,count=100)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    regs=tuple(cpu.reg_read(r) for r in REGS)
    enabled=tile!=0;expected_trace=[(address('weapon_tile'),2,pack('<h',tile))]
    writes=[];reads=[]
    if private:writes=[(F-4,RETURN),(F-8,SEED[5])]
    if enabled:
        input_at=address('weapon_input')+player*5
        expected_trace += [(address('weapon_y_offset'),2,pack('<h',y)),
          (address('weapon_x_offset'),2,pack('<h',x)),
          (address('listener_index'),2,pack('<h',player)),
          (input_at+3,2,pack('<H',buttons)),(input_at,1,pack('<b',forward)),
          (input_at+2,1,pack('<b',turn)),
          (address('player_sector')+player*2,2,pack('<h',sector)),
          (input_at+1,1,pack('<b',side)),
          (address('weapon_sectors')+sector*40+28,1,pack('<b',shade)),
          (address('weapon_tile'),2,pack('<h',final_tile))]
        movement=(forward|side|turn)&0xffffffff
        expected_call=(final_tile&0xffffffff,shade&0xffffffff,movement,buttons&256,x&0xffffffff,y&0xffffffff)
        assert calls==[expected_call]
        if private:
            writes += [(F-12,x),(F-16,y),(F-20,x),(F-24,PRIVATE+0x81),(F-28,x),(F-32,y),(F-36,SEED[6])]
            reads += [(F-12,x),(F-36,SEED[6]),(F-32,y),(F-28,x),(F-24,PRIVATE+0x81)]
        else:
            writes=[(F-4,y),(F-8,x),(F-12,STOP),(F-16,forward|turn),(F-20,SEED[5]),(F-24,SEED[6])]
            reads=[(F-24,SEED[6]),(F-20,SEED[5]),(F-16,forward|turn),(F-12,STOP)]
    else:assert calls==[]
    if private:reads += [(F-8,SEED[5]),(F-4,RETURN)]
    assert trace==expected_trace
    assert [r for r in stack_events if r[0]=='write']==[('write',at,4,word(value)) for at,value in writes]
    assert [r for r in stack_events if r[0]=='read']==[('read',at,4,word(value)) for at,value in reads]
    for at,value in writes:pack_into('<I',stack,at-(F-0x80),value&0xffffffff)
    assert bytes(cpu.mem_read(F-0x80,len(stack)))==stack
    assert bytes(cpu.mem_read(address('weapon_input'),80))==input_before
    assert bytes(cpu.mem_read(address('player_sector'),32))==sector_before
    expected=list(SEED)
    if enabled:
        expected[:4]=RESULT
        expected[4]=(x if private else forward|turn)&0xffffffff
    assert regs[:8]==tuple(expected[:8])
    if private:assert regs[8]==add_flags(F-12,4,SEED[8])
    return regs,trace,calls

def main(exe,obj):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    original,placed,private=images(exe.read_bytes(),obj.read_bytes())
    for case in CASES:
        expected=replay(original,case)
        assert replay(placed,case)==expected
        candidate=replay(private,case,True)
        assert candidate[1:]==expected[1:]
    print('PASS:104 native weapon bytes;7 scalar/original/placed/private CALL cases;ordered live reads, signed inputs/shade, masked running bit, all six callback arguments, exact private stack guards and RET 8;rendering body ABI-stubbed, cleanup flags checked separately')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
