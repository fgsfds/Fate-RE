"""Replay original, placed and private mode-two algorithms with ABI-stubbed callbacks.

Callback RET instructions execute after their pinned original cleanup is checked.
Engine bodies, overlap resolution and integer square root are explicit models.
The private seed argument and frame differ from the original public ABI.
"""
from itertools import cycle
from math import isqrt
from struct import pack, pack_into
import argparse
from pathlib import Path
from hashlib import sha256

from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

import bind_actor_profile_two_mode_two as phase
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_JUMP
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations
ENTRY, SIZE, BIAS, DATA_BASE = 0x15e07, 1515, 0x25600, 0x80000
DATA = dict(phase.DATA, _mode_two_sprites=0x2040a0, _mode_two_sectors=0x27c3a0)
FUNCTIONS = phase.FUNCTIONS
RETURN_PINS = {
    'activate_sprite_at_position_': (0x13112, 8),
    'cansee_': (0x4cc87, 16),
    'get_z_range_': (0x52c85, 24),
    'updatesector_': (0x5437b, 0),
    'random_value_': (0x602f3, 0),
    'integer_square_root_': (0x4ca6d, 0),
    'move_actor_': (0x197f5, 8),
}

SP = 0x405000
STOP = 0x78000
ACTOR, TARGET_ACTOR = 2, 3
SLOT, TARGET_SLOT = 5, 6
BASE_TILE = 100
MASK = 0xffffffff
PRESERVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
CALL_REGISTERS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
REGISTER_SENTINELS = (0x91aabbcc, 0xb2ccddee, 0xf3123456)
CALL_SPECS = {
    "activate_sprite_at_position_": (4, 2, 4),
    "cansee_": (4, 4, 4),
    "get_z_range_": (4, 6, 4),
    "updatesector_": (3, 0, 3),
    "random_value_": (0, 0, 1),
    "integer_square_root_": (1, 0, 1),
    "move_actor_": (4, 2, 4),
}
CASES = [
    {"name": "dead", "kind": 3},
    {"name": "inactive actor has no sprite slot", "kind": 3, "slot": -1},
    {"name": "first reaction", "kind": 4},
    {"name": "second reaction", "kind": 5},
    {"name": "frozen attack animation", "tile": 132, "clock": 0},
    {"name": "advance attack animation", "tile": 132},
    {"name": "shot at caller coordinates", "tile": 135},
    {"name": "shot at actor eye height", "tile": 135, "target_actor": TARGET_ACTOR},
    {"name": "shot callback modifies the next frame", "tile": 135, "shot_tile": 149},
    {"name": "attack animation wraps to idle", "tile": 140},
    {"name": "idle without a clock tick", "clock": 0, "tile": 125},
    {"name": "visible idle starts attack", "tile": 125, "random": [2, 11]},
    {"name": "visible idle exceeds attack threshold", "tile": 125, "random": [2, 80]},
    {"name": "visible idle samples after prior fire", "tile": 125, "fired": 1, "random": [7, 98, 512, 0]},
    {"name": "idle without stored destination", "destination_sector": -1, "random": [5, 512, 0]},
    {"name": "active keeps ordinary floor", "kind": 2, "floor_hit": 0x4001},
    {"name": "active keeps current sprite floor", "kind": 2, "floor_hit": 0xc000 + SLOT},
    {"name": "active rejects another sprite floor", "kind": 2, "floor_hit": 0xc000 + SLOT + 1},
    {"name": "movement updates active frame twice", "kind": 2, "move_kind": 1},
    {"name": "movement updates active frame during recovery", "kind": 2, "move_kind": 1, "recovery": 3},
    {"name": "skip zero offsets and reject hitag", "kind": 2, "visible": 0, "random": [0, 0, 512, 0],
     "candidates": [(2,)], "hitag": 2},
    {"name": "rejected hint persists into retry", "kind": 2, "visible": 0, "random": [512, 0, 0, 512],
     "candidates": [(2,), (1, 2)], "hitag": 2, "seed": 1},
    {"name": "lookup finds no sector", "kind": 2, "visible": 0, "candidates": [(), ()]},
    {"name": "first candidate farther than existing location", "kind": 2, "visible": 0, "player_x": 1000},
    {"name": "reaction preserves high coordinate bits", "kind": 4, "sprite_x": 0xfffffff0},
    {"name": "reaction tile addition wraps its signed word", "kind": 5, "base_tile": 32750},
    {"name": "signed coordinate boundary wrap", "kind": 2, "visible": 0,
     "sprite_x": 0x7ffffff0, "player_x": 0x80000090},
    {"name": "negative sampled offset", "kind": 2, "visible": 0, "random": [32767, 0], "player_x": -900},
    {"name": "overlap preserves low seed 1", "kind": 2, "visible": 0, "seed": 1, "candidates": [(1, 2)]},
    {"name": "overlap preserves low seed 2", "kind": 2, "visible": 0, "seed": 2, "candidates": [(1, 2)]},
    {"name": "overlap falls back for negative seed", "kind": 2, "visible": 0, "seed": -1, "candidates": [(1, 2)]},
]


def s32(bits):
    return bits if bits <= 0x7fffffff else bits - (1 << 32)


def run(case, code, pointers, jumps, private, *, entry=ENTRY, dual=False):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0x8000, 0x3f8000)
    machine.mem_map(0x400000, 0x10000)
    # Keep two untouched guard bands around the complete local/outgoing frame.
    machine.mem_write(SP-0x300, bytes((i*73+31)&255 for i in range(0x500)))
    lower_guard=bytes(machine.mem_read(SP-0x300,0x100))
    upper_guard=bytes(machine.mem_read(SP+0x100,0x100))
    for name,target in FUNCTIONS.items():
        cleanup=RETURN_PINS[name][1]
        machine.mem_write(target, b'\xc2'+pack('<H',cleanup) if cleanup else b'\xc3')
    machine.mem_write(STOP, bytes.fromhex('8d642410'))
    relocated = bytearray(code)
    for site, target in pointers.items():
        pack_into("<I", relocated, site - entry, target)
    machine.mem_write(entry, bytes(relocated))

    def address(name, offset=0):
        return DATA[name] + DATA_BASE + offset

    def store(place, value, width):
        machine.mem_write(place, (value & ((1 << (width * 8)) - 1)).to_bytes(width, "little"))

    def read(place, width, signed=False):
        return int.from_bytes(machine.mem_read(place, width), "little", signed=signed)

    def actor(name, value, width, actor_id=ACTOR):
        store(address(name, actor_id * width), value, width)

    sprite = address("_mode_two_sprites", SLOT * 44)
    target = address("_mode_two_sprites", TARGET_SLOT * 44)
    actor("_actor_sprite_index", case.get("slot", SLOT), 2)
    actor("_actor_sprite_index", TARGET_SLOT, 2, TARGET_ACTOR)
    actor("_actor_kind", case.get("kind", 0), 1)
    actor("_actor_has_fired", case.get("fired", 0), 1)
    actor("_actor_recovery_counter", case.get("recovery", 0), 1)
    actor("_actor_sector", case.get("destination_sector", 1), 2)
    actor("_actor_projectile_type", 5, 1)
    actor("_actor_x", 1000, 4)
    actor("_actor_y", 2000, 4)
    store(address("_advance_clock"), case.get("clock", 1), 2)
    store(address("_player_x"), case.get("player_x", 1800), 4)
    store(address("_player_y"), 2100, 4)
    for where, tile, x, y, z in ((sprite, case.get("tile", 108), case.get("sprite_x", 1000), 2000, 8000),
                                  (target, 205, 1200, 2100, 9500)):
        machine.mem_write(where, pack("<IIIHh", x, y, z, 0x9125, tile))
        store(where + 18, 9, 1)
        store(where + 21, 64, 1)
        store(where + 24, 1, 2)
    tiles = (100, 135, 155, 175, 205) if dual else (100, 105, 125, 205)
    for tile in tiles:
        store(address("_tile_height", tile * 2), 31 if tile != 205 else -12, 2)
    for sector in range(-1 if dual else 0, 3):
        store(address("_mode_two_sectors", sector * 40 + 8), 10800, 4)
        store(address("_mode_two_sectors", sector * 40 + 36), 0x8000 if case.get("hitag") == sector else 0, 2)

    seed = 0xf3ac0000 | (case.get("seed", -1) & 0xffff)
    words = [STOP, 6700, 0x45670002, 0xcd890000 | case.get("base_tile", BASE_TILE)]
    if private:
        words.append(seed)
    else:
        # Both mode-two routines use the incoming word at entry ESP-28.
        store(SP - 28, seed, 4)
    machine.mem_write(SP, pack("<" + "I" * len(words), *words))
    argument_guard=bytes(machine.mem_read(SP,0x100))
    machine.reg_write(UC_X86_REG_ESP, SP)
    for register, value in zip(PRESERVED, REGISTER_SENTINELS):
        machine.reg_write(register, value)
    for register, value in zip(CALL_REGISTERS, (0x71000000 | ACTOR,
                                                0x99000000 | case.get("target_actor", 0), 1300, 2400)):
        machine.reg_write(register, value)

    random = cycle(case.get("random", [512, 0]))
    visibility = cycle(case.get('visibility', [case.get('visible', 1)]))
    candidate_sectors = cycle(case.get("candidates", [(1,)]))
    callbacks = {value: name for name, value in FUNCTIONS.items()}
    order = []
    branch_outcomes = set()
    last_branch = None
    callback_returns=[]
    return_reads=[]

    def code_hook(uc, place, size, _):
        nonlocal last_branch
        if last_branch is not None:
            branch_outcomes.add((last_branch, place == jumps[last_branch]))
        last_branch = place if place in jumps else None
        if place not in callbacks:
            return
        name = callbacks[place]
        reg_count, stack_count, clobbers = CALL_SPECS[name]
        assert RETURN_PINS[name][1]==stack_count*4
        sp = uc.reg_read(UC_X86_REG_ESP)
        return_at=read(sp,4)
        assert entry < return_at <= entry+len(code)
        assert bytes(uc.mem_read(return_at-5,5))==b'\xe8'+pack('<i',place-return_at)
        callback_returns.append((sp,return_at))
        register_args = [uc.reg_read(register) for register in CALL_REGISTERS[:reg_count]]
        stack_args = [read(sp + 4 + index * 4, 4) for index in range(stack_count)]
        args = register_args + stack_args
        result = None
        if name == "random_value_":
            result = next(random)
        elif name == "integer_square_root_":
            result = isqrt(abs(s32(args[0])))
        elif name == "cansee_":
            result = next(visibility)
        elif name == "updatesector_":
            if dual:
                assert args[2] == SP - 28
            seed_word = read(args[2], 2, signed=True)
            sectors = next(candidate_sectors)
            resolved = seed_word if seed_word in sectors else max(sectors, default=-1)
            if resolved != seed_word:
                store(args[2], resolved, 2)
            args[2] = seed_word
        elif name == "get_z_range_":
            if dual:
                assert read(sprite + 12, 2) == 0x9124 and args[8:] == [36, 0]
            for ptr, value in zip(args[4:8], [-30000, 0x4001, 10800, case.get("floor_hit", 0x4001)]):
                store(ptr, value, 4)
            args[4:8] = ["ceiling_z", "ceiling_hit", "floor_z", "floor_hit"]
        elif name == "move_actor_" and "move_kind" in case:
            actor("_actor_kind", case["move_kind"], 1)
        elif name == "activate_sprite_at_position_" and "shot_tile" in case:
            store(sprite + 14, case["shot_tile"], 2)
        order.append(["call", name, args, result])
        for index, register in enumerate(CALL_REGISTERS[:clobbers]):
            uc.reg_write(register, 0xbad00000 | (index * 0x12345))
        if result is not None:
            uc.reg_write(UC_X86_REG_EAX, result)
        # The actual pinned RET or RET n executes; do not simulate cleanup.

    def data_hook(uc, access, place, size, value, _):
        is_read = access == UC_MEM_READ
        byte_value = read(place, size) if is_read else value & ((1 << (size * 8)) - 1)
        order.append(["read" if is_read else "write", hex(place), size, byte_value])

    def return_read(uc,access,place,size,value,_):
        if uc.reg_read(UC_X86_REG_EIP) in callbacks:
            assert size==4
            return_reads.append((place,read(place,4)))
    machine.hook_add(UC_HOOK_MEM_READ, return_read,begin=SP-0x200,end=SP+0x100)
    machine.hook_add(UC_HOOK_CODE, code_hook)
    machine.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, data_hook,
                     begin=DATA_BASE, end=0x3fffff)
    machine.emu_start(entry, STOP, count=5000)
    assert machine.reg_read(UC_X86_REG_EIP) == STOP, "instruction cap before return"
    assert machine.reg_read(UC_X86_REG_ESP) == SP + (4 if private else 16)
    assert [machine.reg_read(register) for register in PRESERVED] == list(REGISTER_SENTINELS)
    assert callback_returns==return_reads
    assert bytes(machine.mem_read(SP-0x300,0x100))==lower_guard
    assert bytes(machine.mem_read(SP+0x100,0x100))==upper_guard
    arguments=bytes(machine.mem_read(SP,0x100))
    # A sprite target replaces the sector argument and, for the dual strips, Z.
    assert arguments[:4] == argument_guard[:4] and arguments[12:] == argument_guard[12:]
    sector_home=int.from_bytes(arguments[8:12],'little')
    assert sector_home in (0x45670002,1)
    if not private:
        retarget = case.get('target_actor', 0) and case.get('kind', 0) not in (3, 4, 5)
        if dual:
            tile = case.get('tile', 108) - case.get('base_tile', BASE_TILE)
            retarget = retarget and not (60 <= tile <= 70 or 80 <= tile <= 90)
        assert sector_home == (1 if retarget else 0x45670002)
        assert read(SP + 4, 4) == (9500 + 12*64 if dual and retarget else 6700)
    else:
        assert arguments[4:8] == argument_guard[4:8]
        machine.emu_start(STOP,STOP+4,count=1)
        assert machine.reg_read(UC_X86_REG_ESP)==SP+20
    result_data = {
        "sector": read(address("_actor_sector", 2 * ACTOR), 2, signed=True),
        "x": read(address("_actor_x", 4 * ACTOR), 4),
        "y": read(address("_actor_y", 4 * ACTOR), 4),
        "tile": read(sprite + 14, 2, signed=True),
        "z": read(sprite + 8, 4),
        "cstat": read(sprite + 12, 2),
        "kind": read(address("_actor_kind", ACTOR), 1),
        "recovery": read(address("_actor_recovery_counter", ACTOR), 1),
        "fired": read(address("_actor_has_fired", ACTOR), 1),
    }
    return {"initial_case": case, "trace": order, "result": result_data}, branch_outcomes


def branches(code, entry=ENTRY):
    md=Cs(CS_ARCH_X86,CS_MODE_32);md.detail=True
    ins=list(md.disasm(code,entry));assert sum(i.size for i in ins)==len(code)
    return {i.address:i.operands[0].imm for i in ins if i.group(CS_GRP_JUMP)}

def images(exe,obj):
    reference=exe.read_bytes();blob=obj.read_bytes()
    assert sha256(reference).hexdigest()==TARGET_SHA256
    original=reference[ENTRY+BIAS:ENTRY+BIAS+SIZE]
    assert sha256(original).hexdigest()=='f98c48ae7cfc1744fe029f69b4ff2d0c01dd438d1d7b679df1b65299dceac381'
    phase.verify_context(blob)
    pointers=read_le_fixups(reference)['pointers']
    original_pointers=dict(pointers.between(ENTRY,ENTRY+SIZE));assert len(original_pointers)==83
    placed=bytearray(original)
    for symbol,a,b,address in phase.SECTIONS:
        body,fields=phase.bind_section(blob,symbol,address,{})
        assert body==original[address-ENTRY:address-ENTRY+len(body)]
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        placed[address-ENTRY:address-ENTRY+len(body)]=body
    assert placed==original
    private,fields=bind_leaf_details(blob,phase.PUBLICS[0],phase.DATA,
                                    address=ENTRY,functions=FUNCTIONS)
    for name,(ret,cleanup) in RETURN_PINS.items():
        instruction=b'\xc2'+pack('<H',cleanup) if cleanup else b'\xc3'
        assert reference[ret+BIAS:ret+BIAS+len(instruction)]==instruction
    return original,bytes(placed),private,original_pointers,{ENTRY+k:DATA_BASE+v for k,v in fields.items()}

def main(exe,obj):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    original,placed,private,op,pp=images(exe,obj)
    oj,pj=branches(original),branches(private)
    old_edges,new_edges=set(),set();results=[]
    for case in CASES:
        expected,edges=run(case,original,op,oj,False);old_edges.update(edges)
        assert run(case,placed,op,oj,False)[0]==expected
        actual,edges=run(case,private,pp,pj,True);new_edges.update(edges)
        assert actual==expected,case
        results.append(expected)
    assert [r['result']['sector'] for r in results[-3:]]==[1,2,2]
    assert {at for at,_ in old_edges}==set(oj)
    assert {at for at,_ in new_edges}==set(pj)
    for case,at,value in ((next(c for c in CASES if c['name']=='advance attack animation'),0x11c,6),
                          (dict(name='offset mutation',kind=2,visible=0,random=[512,0]),0x38d,0)):
        expected=run(case,original,op,oj,False)[0]
        corrupt=bytearray(private);corrupt[at]=value
        assert run(case,bytes(corrupt),pp,pj,True)[0]!=expected
    print(f'PASS: {len(CASES)} original/placed/private mode-two traces and two semantic mutations; '
          f'{len(oj)}/{len(oj)} original and {len(pj)}/{len(pj)} private branch sites visited; '
          '83 owner DATA LE sites and five placements exact; real callback RET cleanup, '
          'callee saves, argument/stack guards and private caller cleanup; engine bodies modeled')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
