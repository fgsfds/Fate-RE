"""Check new pulse C primitives against arithmetic and frame oracles."""
import argparse
from pathlib import Path
from hashlib import sha256
from struct import pack,pack_into
from check_board_pulse import DS,FRAME,FRAME_SIZE,GUARD,REG,INITIAL,image,Uc,UC_ARCH_X86,UC_MODE_32,UC_X86_REG_EIP,SECTOR_RANGES
from compare_exe import TARGET_SHA256
from verify_c_leaf import verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_board_pulse_planes as planes
import bind_board_pulse_primitives as primitives
OWNER=0x2a56e
PRIVATE, CALLER = 0x3fe400, 0x3fe500
LIMIT = 0xffffffff
ADD_FLAGS = 0x8d5
SECTOR_BASE = DS + 0x27c3a0

PROBES = (
    dict(eax=3, edx=3, ebx=0xcafe0002, shade=0x7788990f, start=0x6, count=2),
    dict(eax=0x5fffffff, edx=0x80000005, ebx=0xffffffff,
         shade=0x4c882bee, start=0xf2348001, count=0xf234),
    dict(eax=0x80000000, edx=0x8, ebx=0x80000002,
         shade=0xffee8800, start=0x4ca17fff, count=0x7ffe),
    dict(eax=0x1fffffff, edx=4, ebx=0x7fffffff,
         shade=0x12345607, start=0x4ca18000, count=3),
    dict(eax=0, edx=0xffffffff, ebx=1, shade=0x427cad35, start=0x7e8e0000, count=1),
)


def checksum(blob):
    return sha256(blob).hexdigest()


def add(left, right, old_flags):
    total = left + right
    result = total & LIMIT
    flags = old_flags & ~ADD_FLAGS
    if total > LIMIT:
        flags |= 1
    if (result & 255).bit_count() % 2 == 0:
        flags |= 4
    if (left ^ right ^ result) & 0x10:
        flags |= 0x10
    if result == 0:
        flags |= 0x40
    if result & 0x80000000:
        flags |= 0x80
    if ~(left ^ right) & (left ^ result) & 0x80000000:
        flags |= 0x800
    return result, flags


def run(memory, name, code, address, case, private):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, len(memory))
    machine.mem_write(0, memory)
    machine.mem_write(address, code)

    frame = bytearray(b'\xca' * (FRAME_SIZE + 2 * GUARD))
    pack_into('<III', frame, GUARD, 0x10293847, 0x9aaabcde, 0x90d91add)
    pack_into('<I', frame, GUARD + 0xc, case['shade'])
    pack_into('<I', frame, GUARD + 0x28, case['start'])
    machine.mem_write(FRAME - GUARD, bytes(frame))

    sectors = bytearray(b's' * (4 * 40 + 2 * GUARD))
    for sector in range(4):
        pack_into('<H', sectors, GUARD + sector * 40 + 2, case['count'] ^ sector)
    machine.mem_write(SECTOR_BASE - GUARD, bytes(sectors))

    esp, pc, stop = FRAME, address, address + len(code)
    if private:
        assert address == PRIVATE and code[-1] == 0xc3
        esp, pc, stop = FRAME + 4, CALLER, CALLER + 5
        machine.mem_write(CALLER, b'\xe8' + pack('<i', address - stop))
        pack_into('<I', frame, GUARD, stop)
    state = dict(INITIAL, esp=esp, eax=case['eax'], edx=case['edx'], ebx=case['ebx'])
    for register, value in state.items():
        machine.reg_write(REG[register], value)
    expected = state.copy()
    if name == 'pulse_sector_group':
        expected['eax'], expected['flags'] = add((state['eax'] << 2) & LIMIT, state['edx'], state['flags'])
    elif name == 'pulse_read_shade':
        expected['edx'] = (state['edx'] & 0xffffff00) | (case['shade'] & 255)
    elif name == 'pulse_store_first_wall':
        pack_into('<I', frame, GUARD + 0x28, case['edx'])
    elif name == 'pulse_wall_end':
        expected['edx'], expected['flags'] = add(state['edx'], state['ebx'], state['flags'])
    elif name == 'pulse_read_first_wall':
        expected['esi'] = int.from_bytes(pack('<H', case['start'] & 0xffff), 'little', signed=True) & LIMIT
    elif name == 'pulse_store_wall_end':
        pack_into('<I', frame, GUARD + 0x1c, case['edx'])
    else:
        raise AssertionError(name)

    machine.emu_start(pc, stop, count=20)
    out = {register: machine.reg_read(reg) for register, reg in REG.items()}
    assert machine.reg_read(UC_X86_REG_EIP) == stop
    assert out == expected, (name, state, expected, out)
    assert machine.mem_read(FRAME - GUARD, len(frame)) == frame, (name, case)
    assert machine.mem_read(SECTOR_BASE - GUARD, len(sectors)) == sectors, (name, case)
    return dict(input=state, output=out, frame_sha256=checksum(frame))



def plane_oracle(memory,code,address,sector,shade,carry):
    machine=Uc(UC_ARCH_X86,UC_MODE_32);machine.mem_map(0,len(memory));machine.mem_write(0,memory)
    machine.mem_write(address,code)
    sectors=bytearray(b's'*(40*4));guard=b'S'*GUARD
    for i,(first,num) in enumerate(SECTOR_RANGES):pack_into('<hh',sectors,i*40,first,num)
    machine.mem_write(SECTOR_BASE-GUARD,guard+sectors+guard)
    frame=b'F'*(FRAME_SIZE+2*GUARD);machine.mem_write(FRAME-GUARD,frame)
    state=dict(INITIAL,esp=FRAME,eax=sector*5,edx=shade,ebx=carry)
    for k,v in state.items():machine.reg_write(REG[k],v)
    expected=state.copy()
    if len(code)==22:
        expected['edx']=(shade&0xffff0000)|(SECTOR_RANGES[sector][0]&0xffff)
        sectors[sector*40+20]=sectors[sector*40+28]=shade&255
    else:
        assert len(code)==8
        if code[:4]==b'\x66\x8b\x14\xc5':
            expected['edx']=(shade&0xffff0000)|(SECTOR_RANGES[sector][0]&0xffff)
        else:
            expected['ebx']=(carry&0xffff0000)|(SECTOR_RANGES[sector][1]&0xffff)
    machine.emu_start(address,address+len(code),count=8)
    assert machine.reg_read(UC_X86_REG_EIP)==address+len(code)
    assert {k:machine.reg_read(r) for k,r in REG.items()}==expected
    assert machine.mem_read(SECTOR_BASE-GUARD,len(sectors)+2*GUARD)==guard+sectors+guard
    assert machine.mem_read(FRAME-GUARD,len(frame))==frame


def check(executable,plane_obj,primitive_obj):
    assert checksum(executable)==TARGET_SHA256
    memory=bytes(image(executable));pointers=read_le_fixups(executable)['pointers'];triples=0
    raw,_=primitives.verify_context(primitive_obj)
    for symbol,begin,end,address in primitives.SECTIONS:
        name=next(public[:-1] for _,offset,public in reversed(primitives.MODEL['publics']) if offset<=begin)
        code,refs=primitives.bind_section(primitive_obj,symbol,address,{})
        original=executable[address+0x25600:address+0x25600+len(code)]
        assert code==original and not refs
        verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
        # The guarded RET is adjacent to each selected primitive, never placed.
        private=raw[begin:end+1];assert private[-1:]==b'\xc3'
        for case in PROBES:
            before=run(memory,name,original,address,case,False)
            after=run(memory,name,code,address,case,False)
            assert before==after
            run(memory,name,private,PRIVATE,case,True);triples+=1
    plane_cases=0
    for symbol,begin,end,address in planes.SECTIONS:
        code,refs=planes.bind_section(plane_obj,symbol,address,{})
        assert len(refs)==(3 if end-begin==22 else 1) and code==executable[address+0x25600:address+0x25600+len(code)]
        verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
        loaded=bytearray(code)
        for site,target in refs.items():pack_into('<I',loaded,site,DS+target)
        original=memory[address:address+len(code)];assert original==loaded
        for sector,shade,carry in ((0,0,0),(3,0x8123000f,0xcafe0002),(1,7,0xffffffff),(2,1,0x12340003)):
            plane_oracle(memory,original,address,sector,shade,carry)
            plane_oracle(memory,bytes(loaded),address,sector,shade,carry);plane_cases+=1
    assert triples==95 and plane_cases==24
    print(f'PASS: 76 C primitive bytes, {triples} private/original/placed oracle triples; 62 plane bytes, {plane_cases} state pairs; 8 DATA LE sites')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('planes',type=Path)
    parser.add_argument('primitives',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.planes.read_bytes(),args.primitives.read_bytes())
