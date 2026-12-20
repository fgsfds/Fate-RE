"""Replay exact C board triggers with mutating callbacks and guarded frames."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack,pack_into,unpack
from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP
from check_start_hook import DS,image
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations
from bind_board_environment_sections import BASE,SECTIONS,DATA,FUNCTIONS,verify_context,bind_section
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
    UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_EIP,UC_X86_REG_ESP,
)
ENTRY,LIMIT=BASE,0xfc
SP = 0x3fe000
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
CALLBACKS = {0x2b369, 0x3fccb, 0x4052f}

# The first dispatch moves player 3 and inserts player 1 after it.
# Player 1's dispatch moves it before classification. Player 2
# remains in its previous lotag-two sector.
def moving_case(board):
    return dict(head=3, board=board, sector=(0,0,4,3), links=(-1,2,-1,1),
                tests=(0,1,2,0,2), hitag=(0xabcd,0xabf2,0xcd7f,0xbe00,0x1234),
                trace=[('dispatch',3,0xf2), ('classify',3,3),
                       ('board',board & 0xffffffff,3), ('dispatch',1,0x7f),
                       ('classify',1,0)])


CASES = {
    'empty': dict(head=-1, board=7, trace=[], sector=(0,2,4,1), links=(-1,2,-1,2),
                  tests=(0,1,2,99,2), hitag=(0xabcd,0xabf2,0xcd7f,0xbe91,0x1234)),
    'dispatch changes player sector and links': moving_case(7),
    # Only the caller's sign extension is under test. The fixture intercepts
    # the board callback before its own valid-board range check.
    'signed board argument': moving_case(-5),
}


def sha(blob):
    return sha256(blob).hexdigest()


def relocate(code, refs):
    load = bytearray(code)
    for offset, addr in refs.items():
        pack_into('<I', load, offset, addr)
    return bytes(load)


def replay(memory, code, name, test, frame):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0, len(memory))
    uc.mem_write(0, memory)
    uc.mem_write(ENTRY, code)

    def put(fmt, addr, *values):
        uc.mem_write(DS + addr, pack('<'+fmt, *values))

    def get(fmt, addr, size):
        return unpack('<'+fmt, uc.mem_read(DS + addr, size))

    put('h', 0x19028a, test['head'])
    put('4h', 0x18fd78, -1, 2, -1, 2)
    put('4h', 0x5acfc, 0, 2, 4, 1)
    put('4h', 0x5acdc, 0, 1, 4, 0)
    put('b', 0x7f87e, test['board'])
    for index, (tag, hitag) in enumerate(zip((0,1,2,99,2),
                                             (0xabcd,0xabf2,0xcd7f,0xbe91,0x1234))):
        put('hH', 0x27c3c2 + 40*index, tag, hitag)
    uc.reg_write(UC_X86_REG_ESP, SP)
    saved = [0x43210000+i for i in range(len(SAVED))]
    for reg, value in zip(SAVED, saved):
        uc.reg_write(reg, value)
    uc.mem_write(SP-112, b'G'*16)
    uc.mem_write(SP, b'G'*16)

    calls = []

    def callback(cpu, addr, _size, _):
        if addr not in CALLBACKS:
            return
        eax = cpu.reg_read(UC_X86_REG_EAX)
        edx = cpu.reg_read(UC_X86_REG_EDX)
        if addr == 0x2b369:
            player = edx // 2
            assert player*2 == edx
            calls.append(('dispatch',player,eax))
            moves = {(3,0xf2):3, (1,0x7f):0}
            assert (player,eax) in moves, "incorrect dispatch argument"
            put('h', 0x5acfc + 2*player, moves[player, eax])
            if player == 3:
                put('h', 0x18fd78 + 2*player, 1)
            cpu.reg_write(UC_X86_REG_EAX, 0x1111aaaa)
        elif addr == 0x3fccb:
            assert edx % 2 == 0
            calls.append(('classify',edx//2,eax))
            cpu.reg_write(UC_X86_REG_EAX, int(eax == 3))
        else:
            calls.append(('board',eax,edx))
            cpu.reg_write(UC_X86_REG_EAX, 0x2222bbbb)
            cpu.reg_write(UC_X86_REG_EDX, 0x3333cccc)
        sp = cpu.reg_read(UC_X86_REG_ESP)
        address, = unpack('<I', cpu.mem_read(sp, 4))
        cpu.reg_write(UC_X86_REG_ESP, sp+4)
        cpu.reg_write(UC_X86_REG_EIP, address)

    uc.hook_add(UC_HOOK_CODE, callback)
    uc.emu_start(ENTRY, ENTRY+LIMIT, count=500)
    assert uc.reg_read(UC_X86_REG_EIP) == ENTRY+LIMIT
    assert uc.reg_read(UC_X86_REG_ESP) == SP-24-frame
    assert bytes(uc.mem_read(SP-24, 24)) == pack('<6I', *reversed(saved))
    assert bytes(uc.mem_read(SP-112,16)) == bytes(uc.mem_read(SP,16)) == b'G'*16
    assert calls == test['trace'], (name, calls)
    assert get('4h', 0x5acfc, 8) == test['sector']
    assert get('4h', 0x18fd78, 8) == test['links']
    for index, wanted in enumerate(zip(test['tests'], test['hitag'])):
        assert get('hH', 0x27c3c2+40*index, 4) == wanted
    return dict(test=name, calls=calls, frame=frame, saved_registers=saved)


CASES['minimum negative head']=dict(CASES['empty'],head=-32768)
CASES['unchanged player']=dict(CASES['empty'],head=0)
CALLBACK_GUARDS={177001: (132, 'a74d70cd355eb1d8eb9ad43220b064299a2edc7a8704a314016b09d02255b8ea'), 261323: (70, '8b4e50bb250aa1608330cb29cf6fd3ecba9324df737b894eeed99646b91e31fd'), 263471: (137, '4fb94f5b35d0a9e81ae224ce38273cf9ed56b439d79614b5b592cb773c5511d0')}


def check(executable,obj,tagcode):
    from check_tagcode import bound
    assembled=bound(tagcode)[0]
    assert sha(executable)==TARGET_SHA256
    raw=ENTRY+0x25600
    assert len(assembled)==3579 and assembled==executable[raw:raw+3579]
    for entry,(length,digest) in CALLBACK_GUARDS.items():
        assert sha(executable[entry+0x25600:entry+0x25600+length])==digest
    pointers=read_le_fixups(executable)['pointers']
    mixed=bytearray(assembled[:LIMIT])
    private,fields=verify_context(obj);private=bytearray(private)
    for site,name,relative,addend in fields:
        value=FUNCTIONS[name]-(ENTRY+site+4)+addend if relative else DS+DATA[name]+addend
        pack_into('<I',private,site,value&0xffffffff)
    for symbol,begin,end,address in SECTIONS:
        body,refs=bind_section(obj,symbol,address,{})
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={})
        assert body==assembled[begin:end]
        loaded=bytearray(body)
        for site,target in refs.items():pack_into('<I',loaded,site,DS+target)
        mixed[begin:end]=loaded
    loaded_original=bytes(image(executable)[ENTRY:ENTRY+LIMIT])
    selected_bytes={p for _,a,b,_ in SECTIONS for p in range(a,b)}
    for off in range(LIMIT):
        if off not in selected_bytes:mixed[off]=loaded_original[off]
    assert bytes(mixed)==loaded_original
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    instructions=list(machine.disasm(loaded_original,ENTRY))
    boundaries={i.address for i in instructions}|{ENTRY+LIMIT}
    for i in instructions:
        if i.address-ENTRY in selected_bytes and i.group(CS_GRP_JUMP):
            assert i.operands[0].imm in boundaries
    memory=bytes(image(executable));count=0
    for label,body,frame in (('original',loaded_original,0x2c),('mixed',bytes(mixed),0x2c),('private',bytes(private[:LIMIT]),0x28)):
        for name,test in CASES.items():
            replay(memory,body,label+': '+name,test,frame);count+=1
    mutations=0
    for instruction in instructions:
        if bytes(instruction.bytes[:3])==bytes.fromhex('8814c5') or bytes(instruction.bytes)==bytes.fromhex('30e4'):
            changed=bytearray(mixed);off=instruction.address-ENTRY
            if bytes(instruction.bytes)==bytes.fromhex('30e4'):changed[off:off+2]=b'\x90\x90'
            else:changed[off]=0x89
            try:replay(memory,bytes(changed),'mutation',CASES['dispatch changes player sector and links'],0x2c)
            except AssertionError:mutations+=1
            else:raise AssertionError('Board trigger mutation was not rejected')
            if mutations==2:break
    assert count==15 and mutations==2
    print(f'PASS: {count} original/mixed/private callback and frame cases; {mutations} mutations; 220 C bytes and 17 LE sites exact')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    parser.add_argument('tagcode',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes(),args.tagcode.read_bytes())
