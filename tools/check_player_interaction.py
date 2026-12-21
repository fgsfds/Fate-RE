"""Check vertical movement through weapon handoff against two complete private calls."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP

import bind_player_activation_sections as binder
import bind_player_vertical_pose as motion
import check_player_vertical as vertical
import check_player_z as integrate
import check_player_activation as action
import check_player_pose as pose
import check_player_use as use
from check_player_activation import CALLER, END, FRAME, PRIVATE, REG
from check_player_entry import load
from check_start_hook import DS, image
from le_fixups import pointer_range, read_le_fixups
from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations

ENTRY, Z, POSE, USE, SPLIT = vertical.ENTRY, integrate.ENTRY, pose.ENTRY, use.ENTRY, action.ENTRY
MOTION, MOTION_CALLER = PRIVATE + 0x800, CALLER + 0x20
# The hit timer belongs to movement. The wall healing timer is a different array.
HIT_ADDR = {('hit_timer' if k == 'timer' else k): v for k, v in integrate.ADDR.items()}
ADDR = vertical.ADDR | HIT_ADDR | pose.ADDR | use.ADDR | action.ADDR
GUARD = b'\x93' * 48


def cases():
    for case in vertical.cases():
        yield dict(vertical=case, player=case.get('player', 0), buttons=case.get('buttons', 0))
    for case in integrate.cases():
        yield dict(z_case=case, player=case.get('player', 0), buttons=0)
    # Clip to a different sector and play a water sound, then let the pose
    # callback inflict damage. The same seed reaches healing and activation.
    for player in (0, 15):
        for event in (0x567, 0x568):
            for clock in (199, 201):
                yield dict(player=player, buttons=0x533, timer=-121, event=event,
                           query_sprite=3, dispatch_sprite=6, sector_tag=1,
                           vertical=dict(tag=4, floor_hit=0x4000, z=45000, water_timer=0,
                                         after_clock=clock, cooldown=200, after_z=40000,
                                         after_sector=7, after_floor=39000),
                           z_case=dict(hit_x=-4682, hit_y=4681, slot0_velocity=-21),
                           pose=dict(after_sector=4, after_ceiling_z=40000, after_mapping=7))
    for case in pose.cases():
        yield dict(pose=case, player=case.get('player', 0), buttons=case.get('buttons', 0))
    # Run the whole release/query/heal matrix with repeat actions suppressed.
    for case in use.cases():
        yield dict(case, latch=0x400)
    # Let the query populate exactly the indices sampled by the activation oracle.
    for case in action.cases():
        yield dict(case, query_wall=case.get('near_wall', 1),
                   query_sector=case.get('near_sector', 1),
                   query_sprite=case.get('near_sprite', 2), tag=case.get('wall_tag', 2))
    # Let damage consume RNG before healing. Query after a remapped sprite
    # with a new sector and angle. The activation callback may redirect it again.
    for status in (-1, 0, 100):
        for mode in (0, 3):
            yield dict(player=15, buttons=0x430, timer=-121, sector_tag=1,
                       query_sprite=3, dispatch_sprite=6, event=0x568,
                       pose=dict(mode=mode, view=4095, after_mapping=7, after_sector=4,
                                 after_status=status, after_angle=-32768, after_ceiling_z=40000))
    # Cross the boundary with a changed RNG seed and status, a redirected wall,
    # and a stale held index. Exercise both the sine alias and the last real wall.
    for wall in (-1, 0, 8191):
        for timer in (-121, 3):
            yield dict(player=15, held=6, old_wall=6, old_tag=2, query_wall=wall,
                       query_sprite=2, sector_tag=1, after_sector=5, after_timer=timer,
                       activate_wall=5, dispatch_sprite=6, tile=0x3aa, event=0x568)


def state(case):
    start, scene, _, frame, _, _ = action.state(case)
    _, initial, _, inputs, _ = use.state(case, scene)
    pose_case = {k: case[k] for k in ('player', 'x', 'y', 'z', 'status', 'angle', 'sector') if k in case}
    pose_case['buttons'] = case.get('buttons', 0x400)
    pose_case.update(case.get('pose', {'mutate': False}))
    player = case.get('player', 0)
    water = dict(case.get('vertical', {}), player=player)
    z_case = dict(case.get('z_case', {}), player=player)
    for params in (water, z_case):
        for key in ('velocity', 'z', 'floor', 'sector', 'ceiling_hit', 'ceiling_z', 'status'):
            if key in params:
                pose_case[key] = params[key]
    _, before, _, _, home, _ = pose.state(pose_case, initial)
    initial.update(before)
    _, wet, _, _, _, _ = vertical.state(water)
    _, hit, _, _ = integrate.state(z_case)
    initial.update({k: wet[k] for k in ('cooldown', 'water_timer', 'hit_timer', 'clock')})
    initial.update({k: hit[k] for k in ('hit_x', 'hit_y', 'defer')})
    if player and 'slot0_velocity' in z_case:
        initial['velocity'][:4] = hit['velocity'][:4]
    if 'tag' in water:
        sector = vertical.r16(initial, 'sector', player)
        pack_into('<h', initial['sectors'], 40 * sector + 34, water['tag'])
    if 'floor_hit' in water:
        initial['range'][12:16] = wet['range'][12:16]
    if water.get('tag') == 4:
        after = water.get('after_sector', 3)
        pack_into('<i', initial['sectors'], 40 * after + 8, water.get('after_floor', 50000))
        if 'z' not in water:
            initial['z'][4*player:4*player+4] = wet['z'][4*player:4*player+4]
    frame[24:28] = inputs[24:28]
    assert pose_case['buttons'] == case.get('buttons', 0x400)
    pack_into('<I', frame, 8, CALLER + 5)
    moved, suffix, wanted = vertical.apply_vertical(water, initial, frame)
    integrated, events = integrate.apply_z(player, moved, timer='hit_timer')
    wanted += events
    pose_case['sector'] = vertical.r16(integrated, 'sector', player)
    posed, events = pose.apply_pose(pose_case, integrated)
    wanted += events
    used, events = use.apply_use(case, posed)
    wanted += events
    suffix[12:16] = home[12:16]
    active = bool(pose_case['buttons'] & 0x400)
    if active:
        expected, suffix, events = action.apply_activation(case, used, suffix)
        wanted += events
    else:
        expected = used
    return start, initial, frame, expected, suffix, wanted, active, pose_case, water


def replay(memory, code, case, private):
    start, initial, frame, expected, suffix, wanted, active, pose_case, water = state(case)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0, len(memory))
    uc.mem_write(0, bytes(memory))
    if private:
        uc.mem_write(MOTION, code[0])
        uc.mem_write(PRIVATE, code[1])
    else:
        uc.mem_write(ENTRY, code)
    uc.mem_write(FRAME, bytes(frame) + GUARD)
    for name, value in initial.items():
        uc.mem_write(ADDR[name], bytes(value))
    for name, value in start.items():
        uc.reg_write(REG[name], value)
    begin, stop, first, second = ENTRY, END, ENTRY, USE
    if private:
        uc.mem_write(MOTION_CALLER, b'\xe8' + pack('<i', MOTION - (MOTION_CALLER + 5)))
        uc.mem_write(CALLER, b'\xe8' + pack('<i', PRIVATE - (CALLER + 5)) + b'\x83\xc4\x10')
        uc.reg_write(REG['esp'], FRAME + 24)
        first, second = MOTION + 3, PRIVATE + 3
    on_use, on_action = use.make_callbacks(case), action.callbacks(case)
    on_pose = pose.make_callbacks(pose_case)
    seen, at_z, at_pose, at_use, crossing, handoff = [], [], [], [], [], []

    def registers():
        return {name: uc.reg_read(r) for name, r in REG.items()}

    def hook(cpu, pc, size, data):
        if pc == first + Z - ENTRY:
            at_z.append(registers())
        if pc == first + POSE - ENTRY:
            at_pose.append(registers())
        if pc == first + USE - ENTRY:
            at_use.append(registers())
        if pc == second + SPLIT - USE:
            crossing.append(registers())
        if pc == second + END - USE:
            handoff.append(registers())
        if pc == 0x5291f:
            vertical.clip_callback(cpu, water, seen)
        elif pc == 0x602c3:
            seen.append(('abs', integrate.s32(cpu.reg_read(REG['eax']))))
        else:
            service = on_action if crossing else on_use if at_use else on_pose
            service(cpu, pc, seen)

    uc.hook_add(UC_HOOK_CODE, hook)
    if private:
        uc.emu_start(MOTION_CALLER, MOTION_CALLER + 5, count=60000)
        assert uc.reg_read(UC_X86_REG_EIP) == MOTION_CALLER + 5, case
        assert uc.reg_read(REG['esp']) == FRAME + 24 and len(at_use) == 1, case
        assert uc.mem_read(FRAME + 20, 4) == pack('<I', MOTION_CALLER + 5), case
        assert all(uc.reg_read(REG[r]) == at_use[0][r] for r in ('esi', 'ebp')), case
        # Restore the caller's event, which the first CALL temporarily used
        # as a return slot. The live game path never makes this transition.
        uc.mem_write(FRAME + 20, bytes(frame[20:24]))
        uc.mem_write(FRAME + 8, b'\xcc' * 4)
        uc.reg_write(REG['esp'], FRAME + 12)
        begin, stop = CALLER, CALLER + 8
    uc.emu_start(begin, stop, count=60000)
    assert uc.reg_read(UC_X86_REG_EIP) == stop, case
    if not private:
        handoff.append(registers())
    assert len(crossing) == int(active) and len(handoff) == 1, case
    assert len(at_use) == 1 and all(t.get('verified') for t in on_pose.sound_traces), case
    assert len(at_z) == len(at_pose) == 1, case
    for values in at_z + at_pose + at_use + crossing + handoff:
        assert values['esp'] == FRAME and values['esi'] == start['esi'], case
    assert uc.reg_read(REG['esp']) == FRAME + (28 if private else 0), case
    assert all(uc.reg_read(REG[r]) == handoff[0][r] for r in ('esi', 'ebp')), case
    assert seen == wanted, (case, seen[:12], wanted[:12])
    assert uc.mem_read(FRAME, 28 + len(GUARD)) == bytes(suffix) + GUARD, case
    for name, value in expected.items():
        assert uc.mem_read(ADDR[name], len(value)) == value, (case, name)
    return at_z, at_pose, at_use, crossing, handoff


def verified_call(exe, memory, pointers, build, module, obj_name, address, counts):
    obj = (build / obj_name).read_bytes()
    (symbol, a, b, base), = module.SECTIONS
    bound, sites = module.bind_section(obj, symbol, base, {})
    assert (b-a, len(sites), sum(f[2] for f in module.MODEL['fixups'])) == counts
    verify_leaf_relocations(bound, sites, pointers, base, code_bindings={})
    end = base + b - a
    original = load(exe[base + 0x25600:end + 0x25600], pointer_range(pointers, base, end-base))
    placed = load(bound, {i: DS + v for i, v in sites.items()})
    assert original == placed == memory[base:end]
    private, sites = bind_leaf_details(obj, module.PUBLICS[0], module.DATA,
                                       address=address, functions=module.FUNCTIONS)
    return load(private, {i: DS + v for i, v in sites.items()})


def check(exe, build):
    assert sha256(exe).hexdigest() == TARGET_SHA256
    assert (ENTRY, USE) == motion.OWNER_BOUNDS and Z == vertical.END and POSE == integrate.END
    assert (USE, END) == binder.OWNER_BOUNDS and SPLIT == use.END and END == use.NO_USE
    assert USE == pose.END and vertical.ADDR['hit_timer'] == integrate.ADDR['timer']
    for table in (vertical.ADDR, HIT_ADDR, pose.ADDR, use.ADDR, action.ADDR):
        assert all(ADDR[k] == v for k, v in table.items())
    memory = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    original = memory[ENTRY:END]
    first = verified_call(exe, memory, pointers, build, motion, 'pvpose.obj', MOTION, (1387, 101, 12))
    second = verified_call(exe, memory, pointers, build, binder, 'pactiv.obj', PRIVATE, (1186, 83, 16))
    runs = list(cases())
    for case in runs:
        assert replay(memory, original, case, False) == replay(memory, (first, second), case, True), case

    # Redirect real branches to other valid instruction boundaries. Reject
    # skipped Z integration, missing pose, damage, use and activation errors.
    mutations = ((0, 58, 900, dict(z_case=dict(hit_x=4682))),
                 (0, 341, 1390, dict(status=-1)),
                 (0, 1220, 1310, dict(status=-1, pose=dict(after_ceiling_z=40000))),
                 (1, 154, 652, dict(buttons=0)), (1, 311, 1189, dict(tag=2)))
    for index, site, target, case in mutations:
        calls = [first, second]
        bad = bytearray(calls[index])
        assert bad[site] == 0x0f
        pack_into('<i', bad, site + 2, target - site - 6)
        calls[index] = bytes(bad)
        replay(memory, (first, second), case, True)
        try:
            replay(memory, calls, case, True)
        except AssertionError:
            continue
        raise AssertionError(f'Interaction accepted changed branch {index} at {site}')
    print(f'PASS {len(runs)} complete vertical-to-weapon cases at both addresses, {len(mutations)} mutations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
