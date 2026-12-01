"""Replay C teleport placements, real frame state and mutating callbacks."""
from copy import deepcopy
import json
from struct import pack, pack_into, unpack
import sys

from bind_board_teleport_sections import DATA,FUNCTIONS,PUBLIC,SECTIONS,verify_context,bind_section
from compare_exe import TARGET_SHA256
from pathlib import Path
from hashlib import sha256
import argparse
ADDRESS,DATA_BIAS=0x2a708,0x80000
ENTRY,LO,HI,CALLBACK=0x2a56e,0x19a,0x25b,0x2e9ec
checksum=lambda b:sha256(b).hexdigest()
from check_start_hook import DS, image
from le_fixups import pointer_range


from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EIP,
    UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
)
from verify_c_leaf import bind_leaf_details

FRAME, PRIVATE, CALLER = 0x3fe100, 0x3fe400, 0x3fe600
RESOLVER, CHANGE_SECTOR = 0x2e7f7, 0x50bc3
GUARD = 16
WORD = 0xffff
DWORD = 0xffffffff
REG = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX,
           edx=UC_X86_REG_EDX, esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI,
           ebp=UC_X86_REG_EBP, esp=UC_X86_REG_ESP, flags=UC_X86_REG_EFLAGS)
INITIAL = dict(eax=0xfedc0123, ebx=0x13578642, ecx=0x5d603616, edx=0xf5112233,
               esi=0x182af9b3, edi=0x2d10a55c, ebp=0x1877b8c9, flags=0x8d7)
TABLES = {name: DS + addr for name, addr in (
    ('sector', DATA['_board_teleport_player_sector']), ('previous', DATA['_board_teleport_previous_player_sector']),
    ('link', DATA['_board_teleport_next_player']), ('linked_sprite', DATA['_board_teleport_board_state_62f2c']),
    ('angle', DATA['_board_teleport_player_angle']), ('x', DATA['_board_teleport_player_x']),
    ('y', DATA['_board_teleport_player_y']), ('z', DATA['_board_teleport_player_z']),
    ('poses', DATA['_board_teleport_sprite']), ('sectors', DATA['_board_teleport_sectors']),
    ('head', DATA['_board_teleport_first_player']), ('old_poses', 0x20a2c),
    ('sprite_visible', 0x1ecfa0), ('sector_visible', 0x1ec6a0),
)}
POSE_FIELDS = ((0, 'I'), (4, 'I'), (8, 'I'), (28, 'H'), (24, 'H'))
POSES = (
    (0x87650123, 0x65435678, 0x20002100, 0xfa23, 0),
    (0x10245555, 0xbb00c044, 0xffe01234, 0xabdc, 1),
    (0xa53c1234, 0x331141d4, 0xffffe123, 0x9aaa, 2),
    (0xfed12334, 0x76534334, 0x8000e333, 0xb111, 3),
    (0x159b1244, 0x11b5e115, 0xfffff010, 0x8743, 1),
    (0x11223431, 0xfade2278, 0x7ffff887, 0xf909, 2),
    (0x8a55abca, 0x6a33f172, 0xfffff543, 0x92ba, 3),
    (0x6c019911, 0x6f816396, 0x20d1aaaa, 0xabab, 0),
)
TAGS = (0, 10, 9, 10)
CASES = (
    dict(name='empty signed head with nonzero EAX high half', head=-32768,
         links=(-1, -1, -1, -1), sectors=(1, 2, 3, 0), previous=(0, 0, 1, 0)),
    dict(name='unchanged tag10 and non-tag10 skip; entered tag10 copies pose', head=0,
         links=(1, 2, -1, -1), sectors=(1, 2, 3, 0), previous=(1, 0, 0, 0)),
    dict(name='callback changes linked sprite and next player', head=0,
         links=(1, -1, -1, -1), sectors=(1, 3, 3, 0), previous=(0, 0, 0, 0),
         mutations={2: (0, 4, 2)}),
    dict(name='actual teleport callback with isolated resolver and sector change', head=0,
         links=(1, 2, -1, -1), sectors=(1, 2, 3, 0), previous=(0, 0, 0, 0),
         real={2: (0xbbaaccdd, 0x9533d117, 0xfffff776, 0xcdab, 1),
               5: (0x1234ee33, 0xe9ae4a11, 0x7ffff100, 0x8b79, 3)}),
)


def arrays(case):
    result = {
        'head': bytearray(pack('<h', case['head'])),
        'link': bytearray(pack('<4h', *case['links']) + b'\xf1' * 24),
        'sector': bytearray(pack('<4h', *case['sectors']) + b'\x22' * 24),
        'previous': bytearray(pack('<4h', *case['previous']) + b'\x19' * 24),
        'linked_sprite': bytearray(pack('<4h', 2, 3, 5, 7) + b'\x04' * 24),
        'angle': bytearray(b'\xc6' * 32),
        'x': bytearray(b'\x1a' * 64), 'y': bytearray(b'\x2b' * 64), 'z': bytearray(b'\x3c' * 64),
        'poses': bytearray(b'\xb4' * (44 * len(POSES))),
        'sectors': bytearray(b'\x10' * (40 * len(TAGS))),
        'old_poses': bytearray(b'\x37' * (12 * len(POSES))),
        'sprite_visible': bytearray(b'\xff'),
        'sector_visible': bytearray(b'\x02'),
    }
    for index, pose in enumerate(POSES):
        put_pose(result['poses'], index, pose)
    for index, tag in enumerate(TAGS):
        pack_into('<h', result['sectors'], 40 * index + 0x22, tag)
    return result


def put_pose(backing, index, pose):
    for (offset, kind), value in zip(POSE_FIELDS, pose):
        pack_into('<'+kind, backing, 44 * index + offset, value)


def pose_at(array, index):
    return tuple(unpack('<'+kind, array[44*index+offset:44*index+offset+(2 if kind == 'H' else 4)])[0]
                 for offset, kind in POSE_FIELDS)


def word_at(array, index):
    return unpack('<h', array[index*2:index*2+2])[0]


def oracle(case, before):
    expected = deepcopy(before)
    trace = []
    player = case['head']
    home = (INITIAL['eax'] & 0xffff0000) | (player & WORD)
    homes = [home]
    while player >= 0:
        sector = word_at(expected['sector'], player)
        previous = word_at(expected['previous'], player)
        if TAGS[sector] == 10 and sector != previous:
            index = word_at(expected['linked_sprite'], player)
            trace.append(('callback', index))
            if case.get('real'):
                pose = case['real'][index]
                trace.extend((('resolver', index), ('change_sector', index, pose[4])))
                put_pose(expected['poses'], index, pose)
                pack_into('<III', expected['old_poses'], index * 12, *pose[:3])
                mask = 1 << (index & 7)
                if expected['sector_visible'][0] & (1 << pose[4]):
                    expected['sprite_visible'][0] |= mask
                else:
                    expected['sprite_visible'][0] &= ~mask
            elif index in case.get('mutations', {}):
                target, new_pose, link = case['mutations'][index]
                pack_into('<h', expected['linked_sprite'], target * 2, new_pose)
                pack_into('<h', expected['link'], target * 2, link)
            index = word_at(expected['linked_sprite'], player)
            x, y, z, angle, sector = pose_at(expected['poses'], index)
            for table, value in (('x', x), ('y', y), ('z', z)):
                pack_into('<I', expected[table], player * 4, value)
            pack_into('<H', expected['angle'], player * 2, angle)
            pack_into('<H', expected['sector'], player * 2, sector)
            pack_into('<I', expected['poses'], 44 * index + 8, (z + 0x2000) & DWORD)
        player = word_at(expected['link'], player)
        home = player & WORD
        homes.append(home)
    return expected, homes, trace


def run(memory, code, case, private=False):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, len(memory))
    machine.mem_write(0, memory)
    code_address = PRIVATE if private else ADDRESS
    machine.mem_write(code_address, code)
    frame = bytearray(b'D' * (0x2c + GUARD))
    for at in range(0, 0x2c, 4):
        pack_into('<I', frame, at, (0x12a3b4c5 + at * 0x4f07121) & DWORD)
    machine.mem_write(FRAME, bytes(frame))
    esp = FRAME + 4 if private else FRAME
    start, stop = (CALLER, CALLER + 5) if private else (ADDRESS, ENTRY + HI)
    if private:
        assert code[-1] == 0xc3
        machine.mem_write(CALLER, b'\xe8' + pack('<i', PRIVATE - stop))
        pack_into('<I', frame, 0, stop)
    for name, value in dict(INITIAL, esp=esp).items():
        machine.reg_write(REG[name], value)
    initial_arrays = arrays(case)
    oracle_arrays, homes, expected_trace = oracle(case, initial_arrays)
    for name, backing in initial_arrays.items():
        machine.mem_write(TABLES[name], bytes(backing))

    trace = []
    saved_callbacks = []
    returns = []
    frame_writes = []
    checked_home = PRIVATE + 0xb9 if private else ENTRY + 0x24e
    callback_saves = tuple(name for name in REG if name not in ('eax', 'esp', 'flags'))

    def stack_word(at):
        return unpack('<I', machine.mem_read(at, 4))[0]

    def return_from(address, sp, cleanup):
        machine.reg_write(UC_X86_REG_ESP, sp + 4 + cleanup)
        machine.reg_write(UC_X86_REG_EIP, address)

    def hook(uc, address, size, userdata):
        sp = uc.reg_read(UC_X86_REG_ESP)
        if address == checked_home:
            frame_writes.append(stack_word(FRAME + 0x24))
        if saved_callbacks and address == saved_callbacks[-1][0]:
            _, entry, values = saved_callbacks.pop()
            observed = {name: uc.reg_read(REG[name]) for name in callback_saves}
            assert observed == values
            assert sp == entry + 4 == FRAME
            returns.append(dict(registers=observed, eax=uc.reg_read(UC_X86_REG_EAX)))
        if address == CALLBACK:
            index = uc.reg_read(UC_X86_REG_EAX)
            trace.append(('callback', index))
            saved_callbacks.append((stack_word(sp), sp,
                                    {name: uc.reg_read(REG[name]) for name in callback_saves}))
            if not case.get('real'):
                if index in case.get('mutations', {}):
                    player, new_pose, link = case['mutations'][index]
                    uc.mem_write(TABLES['linked_sprite'] + 2 * player, pack('<h', new_pose))
                    uc.mem_write(TABLES['link'] + 2 * player, pack('<h', link))
                uc.reg_write(UC_X86_REG_EAX, 0xbcd42389)
                return_from(stack_word(sp), sp, 0)
        elif address == RESOLVER:
            sprite = uc.reg_read(UC_X86_REG_EBP)
            trace.append(('resolver', sprite))
            x, y, z, angle, sector = case['real'][sprite]
            pose = TABLES['poses'] + 44 * sprite
            dest = stack_word(sp + 4)
            for reg, at, value in (
                ('eax', pose, pack('<I', x)), ('edx', pose+4, pack('<I', y)),
                ('ebx', pose+8, pack('<I', z)), ('ecx', pose+28, pack('<H', angle)),
            ):
                assert uc.reg_read(REG[reg]) == at
                uc.mem_write(at, value)
            assert dest == FRAME - 32
            uc.mem_write(dest, pack('<H', sector))
            return_from(stack_word(sp), sp, 4)
        elif address == CHANGE_SECTOR:
            sprite = uc.reg_read(UC_X86_REG_EAX)
            sector = uc.reg_read(UC_X86_REG_EDX)
            assert sector == case['real'][sprite][4]
            trace.append(('change_sector', sprite, sector))
            uc.mem_write(TABLES['poses'] + 44 * sprite + 24, pack('<H', sector))
            uc.reg_write(UC_X86_REG_EAX, 0)
            return_from(stack_word(sp), sp, 0)
    machine.hook_add(UC_HOOK_CODE, hook)
    machine.emu_start(start, stop, count=1500)
    assert machine.reg_read(UC_X86_REG_EIP) == stop, case['name']
    assert not saved_callbacks and trace == expected_trace
    observed = {name: machine.reg_read(reg) for name, reg in REG.items()}
    assert all(observed[name] == INITIAL[name] for name in ('esi', 'edi', 'ebp'))
    assert observed['esp'] == esp
    assert frame_writes == homes
    home = homes[-1]
    assert observed['eax'] == observed['ecx'] == home
    pack_into('<I', frame, 0x24, home)
    assert machine.mem_read(FRAME, len(frame)) == frame
    for name, expected in oracle_arrays.items():
        assert machine.mem_read(TABLES[name], len(expected)) == expected, (case['name'], name)
    return dict(registers=observed, home=home, frame_writes=frame_writes, frame=frame[4:].hex(), trace=trace,
                checked_callback_returns=returns,
                guarded_arrays={name: checksum(value) for name, value in oracle_arrays.items()})



def load(code,refs):
    result=bytearray(code)
    for at,target in refs.items():pack_into('<I',result,at,target)
    return bytes(result)

def main(exe,obj_path):
    reference=exe.read_bytes()
    assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+0x25600:ENTRY+0x25600+3579]
    assert checksum(owner)=='9603ca90099c9605974076a19056f6628559730d91471827db2aad2619b897e7'
    callback=reference[CALLBACK+0x25600:CALLBACK+0x25600+182]
    assert checksum(callback)=='a92e892717dc5c7a8626a5893a8dca1e0abd7ed5b115d70a1af20344828f8535'
    from le_fixups import read_le_fixups
    from verify_c_leaf import verify_leaf_relocations
    pointers=read_le_fixups(reference)['pointers']
    memory=image(reference)
    original_code=load(owner[LO:HI],pointer_range(pointers,ADDRESS,HI-LO))
    obj=obj_path.read_bytes()
    verify_context(obj)
    mixed=bytearray(owner[LO:HI]);placed_refs=pointer_range(pointers,ADDRESS,HI-LO)
    for symbol,a,b,address in SECTIONS:
        code,refs=bind_section(obj,symbol,address,{})
        assert code==owner[address-ENTRY:address-ENTRY+len(code)]
        verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
        offset=address-ADDRESS
        mixed[offset:offset+len(code)]=code
        placed_refs={at:value for at,value in placed_refs.items() if not offset<=at<offset+len(code)}
        placed_refs.update({offset+at:target+DATA_BIAS for at,target in refs.items()})
    placed_code=load(mixed,placed_refs)
    assert placed_code==original_code
    private,refs=bind_leaf_details(obj,PUBLIC,DATA,address=PRIVATE,functions=FUNCTIONS)
    assert len(private)==201
    private=load(private,{at:target+DATA_BIAS for at,target in refs.items()})
    for case in CASES:
        pin=run(memory,original_code,case)
        placed=run(memory,placed_code,case)
        new=run(memory,private,case,private=True)
        assert placed==pin
        for key in ('home','frame','frame_writes','trace','guarded_arrays'):
            assert new[key]==pin[key],(case['name'],key)
    print('PASS: 146 exact C bytes,16 DATA sites,1 relative call;4 original/placed/private triples; actual callback with two nested stubs')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args()
    main(args.exe,args.obj)
