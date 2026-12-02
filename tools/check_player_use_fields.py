"""Guard every use-field public under its actual scalar register and frame ABI."""
from struct import pack_into,pack
from pathlib import Path
from hashlib import sha256
import argparse
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_use_fields as binder

from unicorn import (Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE)
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
CODE, RET, SP = 0x10000, 0x10100, 0x20080
SINE, WALLS, HELD = 0x2300a0, 0x2310a0, 0x199e4
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
        UC_X86_REG_EFLAGS)
EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, FLAGS = range(len(REGS))
WALLS_TESTED = (-1, 0, 1, 8191)
PLAYERS_TESTED = (0, 15)
VALUES = (0x8da00000, 0x5f700007, 0x9be4005b, 0x11cc7fff, 0x80de8000, 0xe9a0ffff)
INPUT_FLAGS = (0x202, 0x246, 0x8d7)
ALIAS = dict(previous_lotag=(26,2045,EAX), query_lotag=(26,2045,EDX),
             query_overpic=(18,2041,EDX), set_overpic=(18,2041,ECX),
             query_pic=(16,2040,EAX), set_pic=(16,2040,EBX))


def sign_word(value):
    return value | 0xffff0000 if value & 0x8000 else value


def replay(code, operation, entry, wall_index, player, carrier, flags,fragment=None):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    wall_blocks = {n:WALLS + n*32 for n in WALLS_TESTED}
    starts = [*wall_blocks.values(), SP-16, HELD-12]
    for page in sorted({CODE, *(addr & ~0xfff for addr in starts)}):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(CODE, code)
    guarded = {addr:bytearray((i*53 + j*11 + 13) & 255 for i in range(n))
               for j,(addr,n) in enumerate(zip(starts,(32,32,32,32,64,64)))}
    pack_into('<I', guarded[SP-16],16,RET-4 if operation=='input' else RET)
    pack_into('<I', guarded[SP-16], 16+0x18, carrier)
    initial = [carrier^0xa57c2468,carrier,carrier^0x7396c24f,0x7d36a6c2, (carrier&0xffff0000)|player,
               player, 0xeba76d20, SP, flags]
    if operation=='masked_input':initial[EAX]=carrier
    if operation=='set_overpic':initial[ECX]=carrier;initial[EBX]=carrier^0x42a5bb19
    value = carrier & 0xffff
    if operation in ALIAS:
        field, sine_index, _ = ALIAS[operation]
        block = wall_blocks[wall_index]
        address = SINE + sine_index*2 if wall_index == -1 else WALLS + wall_index*32 + field
        assert address - block == field
        initial[EAX] = (wall_index*32) & 0xffffffff
        pack_into('<H', guarded[block], field, value ^ 0xffff if operation.startswith('set_') else value)
    for addr, memory in guarded.items():
        cpu.mem_write(addr, bytes(memory))
    for register, val in zip(REGS, initial):
        cpu.reg_write(register, val)
    expected = [cpu.reg_read(register) for register in REGS]
    expected[ESP] += (28 if operation=='input' else 4) if fragment is None else 0
    accesses = []
    if operation in ALIAS:
        if operation.startswith('set_'):
            pack_into('<H', guarded[block], field, value)
            accesses.append((UC_MEM_WRITE,address,2))
        else:
            expected[ALIAS[operation][2]] = sign_word(value)
            accesses.append((UC_MEM_READ,address,2))
    elif operation == 'input':
        expected[EAX] = carrier
        accesses.append((UC_MEM_READ,SP+0x18,4))
    elif operation == 'masked_input':
        expected[EAX] = sign_word(value)
    elif operation == 'release_held':
        expected[EAX] = player
        pack_into('<H', guarded[HELD-12], 12+player*2, 0xffff)
        accesses.append((UC_MEM_WRITE,HELD+player*2,2))
    elif operation == 'heal_word_offset':
        expected[EAX] = player * 2
    elif operation == 'heal_timer_carrier':
        expected[ECX] = carrier
    elif operation == 'heal_player_offset':
        expected[EDX] = player
    elif operation == 'heal_status_player':
        expected[EAX] = player
    else:
        raise AssertionError(operation)
    if fragment is None:
        accesses.insert(0,(UC_MEM_WRITE,SP,4));accesses.append((UC_MEM_READ,SP,4))
    observed_accesses = []
    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE,
                 lambda uc, access, addr, size, val, data:
                 observed_accesses.append((access,addr,size)))
    start=CODE+entry;stop=CODE+entry+len(fragment) if fragment is not None else RET
    if fragment is not None:cpu.mem_write(start,bytes(fragment))
    else:
        caller=RET-(9 if operation=='input' else 5)
        tail=b'\x8d\x64\x24\x18' if operation=='input' else b''
        cpu.mem_write(caller,b'\xe8'+pack('<i',CODE+entry-(caller+5))+tail)
        cpu.reg_write(UC_X86_REG_ESP,SP+4);start=caller
    cpu.emu_start(start,stop,count=16)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    assert [cpu.reg_read(reg) for reg in REGS] == expected, (operation,wall_index,player,carrier)
    assert observed_accesses == accesses, (operation,observed_accesses,accesses)
    assert all(bytes(cpu.mem_read(addr,len(memory))) == memory for addr,memory in guarded.items())



def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner=ref[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    obj=(build/'pusefld.obj').read_bytes();binder.verify_context(obj)
    pointers=read_le_fixups(ref)['pointers'];slices=[];total=data=0
    for name,a,b,address in binder.SECTIONS:
        body,fields=binder.bind_section(obj,name,address,{})
        original=owner[address-0x2b3ed:address-0x2b3ed+len(body)];assert body==original
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={});total+=len(body);data+=len(fields)
        n=max(n for n,r in enumerate(binder.MODEL['publics']) if r[1]<=a)
        op=binder.PUBLICS[n].removeprefix('use_fields_').removesuffix('_')
        slices.append((op,a,original,body))
    assert (len(slices),total,data)==(15,74,7)
    for wall in WALLS_TESTED:
      for field in (16,18,26):
        relative=(wall*32+0x1000+field)&0xffffffff
        assert 0<=relative<=0x41000-2
        if wall==-1:assert relative in (4080,4082,4090)
    code=bytearray(82)
    for n,(_,at,public) in enumerate(binder.MODEL['publics']):
        body,_=bind_leaf_details(obj,public,binder.DATA,address=CODE+at,functions={})
        end=binder.MODEL['publics'][n+1][1] if n+1<len(binder.PUBLICS) else 82
        assert len(body)==end-at and body[-1:]==b'\xc3';code[at:end]=body
    count=pairs=0
    def cases(operation):
        positions=((wall,0) for wall in WALLS_TESTED) if operation in ALIAS else ((0,n) for n in PLAYERS_TESTED)
        for wall,player in positions:
          for carrier in VALUES:
           for flags in INPUT_FLAGS:yield wall,player,carrier,flags
    for _,entry,public in binder.MODEL['publics']:
        op=public.removeprefix('use_fields_').removesuffix('_')
        for wall,player,carrier,flags in cases(op):
            replay(bytes(code),op,entry,wall,player,carrier,flags);count+=1
    for op,entry,before,after in slices:
        for wall,player,carrier,flags in cases(op):
            replay(bytes(code),op,entry,wall,player,carrier,flags,before)
            replay(bytes(code),op,entry,wall,player,carrier,flags,after);pairs+=1
    for op,entry,before,_ in slices:
        if op not in ('input','set_overpic','set_pic','query_lotag'):continue
        bad=bytearray(before)
        if op=='input':bad[-1]=0x14
        elif op in ('set_overpic','set_pic'):bad[2]^=8
        else:bad[1]=0xb7
        try:replay(bytes(code),op,entry,-1,0,0xe9a0ffff,0x8d7,bad)
        except AssertionError:pass
        else:raise AssertionError('Use field oracle accepted mutation')
    assert (count,pairs)==(684,756)
    print('PASS:74 C bytes,7 DATA,15 cuts;684 real CALL checks/24B suffix;756 original/placed scalar pairs;wall-1 aliases2045/2041/2040 and boundarywalls;5 mutations;exact access widths, neighbors and register/flag guards')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
