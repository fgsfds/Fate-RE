"""Compare the complete interaction call with the in-frame path, through weapon handoff."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP

import bind_player_activation_sections as binder
import check_player_activation as action
import check_player_pose as pose
import check_player_use as use
from check_player_activation import CALLER, END, FRAME, PRIVATE, REG
from check_player_entry import load
from check_start_hook import DS, image
from le_fixups import pointer_range, read_le_fixups
from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations

ENTRY, USE, SPLIT = pose.ENTRY, use.ENTRY, action.ENTRY
ADDR = pose.ADDR | use.ADDR | action.ADDR
GUARD = b'\x93' * 48


def cases():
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
    _, before, posed, _, home, wanted = pose.state(pose_case, initial)
    initial.update(before)
    used, events = use.apply_use(case, initial | posed)
    wanted += events
    frame[24:28] = inputs[24:28]
    pack_into('<I', frame, 8, CALLER + 5)
    suffix = bytearray(frame)
    suffix[12:16] = home[12:16]
    active = bool(pose_case['buttons'] & 0x400)
    if active:
        expected, suffix, events = action.apply_activation(case, used, suffix)
        wanted += events
    else:
        expected = used
    return start, initial, frame, expected, suffix, wanted, active, pose_case


def replay(memory, code, case, private):
    start, initial, frame, expected, suffix, wanted, active, pose_case = state(case)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0, len(memory))
    uc.mem_write(0, bytes(memory))
    uc.mem_write(PRIVATE if private else ENTRY, code)
    uc.mem_write(FRAME, bytes(frame) + GUARD)
    for name, value in initial.items():
        uc.mem_write(ADDR[name], bytes(value))
    for name, value in start.items():
        uc.reg_write(REG[name], value)
    begin, stop, body = ENTRY, END, ENTRY
    if private:
        uc.mem_write(CALLER, b'\xe8' + pack('<i', PRIVATE - (CALLER + 5)) + b'\x83\xc4\x10')
        uc.mem_write(FRAME + 8, b'\xcc' * 4)
        uc.reg_write(REG['esp'], FRAME + 12)
        begin, stop, body = CALLER, CALLER + 8, PRIVATE + 3
    on_use, on_action = use.make_callbacks(case), action.callbacks(case)
    on_pose = pose.make_callbacks(pose_case)
    seen, at_use, crossing, handoff = [], [], [], []

    def registers():
        return {name: uc.reg_read(r) for name, r in REG.items()}

    def hook(cpu, pc, size, data):
        if pc == body + USE - ENTRY:
            at_use.append(registers())
        if pc == body + SPLIT - ENTRY:
            crossing.append(registers())
        if pc == body + END - ENTRY:
            handoff.append(registers())
        service = on_action if crossing else on_use if at_use else on_pose
        service(cpu, pc, seen)

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(begin, stop, count=60000)
    assert uc.reg_read(UC_X86_REG_EIP) == stop, case
    if not private:
        handoff.append(registers())
    assert len(crossing) == int(active) and len(handoff) == 1, case
    assert len(at_use) == 1 and all(t.get('verified') for t in on_pose.sound_traces), case
    for values in at_use + crossing + handoff:
        assert values['esp'] == FRAME and values['esi'] == start['esi'], case
    assert uc.reg_read(REG['esp']) == FRAME + (28 if private else 0), case
    assert all(uc.reg_read(REG[r]) == handoff[0][r] for r in ('esi', 'ebp')), case
    assert seen == wanted, (case, seen[:12], wanted[:12])
    assert uc.mem_read(FRAME, 28 + len(GUARD)) == bytes(suffix) + GUARD, case
    for name, value in expected.items():
        assert uc.mem_read(ADDR[name], len(value)) == value, (case, name)
    return at_use, crossing, handoff


def check(exe, build):
    assert sha256(exe).hexdigest() == TARGET_SHA256
    assert (ENTRY, END) == binder.OWNER_BOUNDS and SPLIT == use.END and END == use.NO_USE
    assert USE == pose.END
    for table in (pose.ADDR, use.ADDR, action.ADDR):
        assert all(ADDR[k] == v for k, v in table.items())
    memory = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    obj = (build / 'pactiv.obj').read_bytes()
    (symbol, a, b, base), = binder.SECTIONS
    bound, sites = binder.bind_section(obj, symbol, base, {})
    assert base == ENTRY and b - a == END - ENTRY and len(sites) == 118
    verify_leaf_relocations(bound, sites, pointers, base, code_bindings={})
    original = load(exe[ENTRY + 0x25600:END + 0x25600], pointer_range(pointers, ENTRY, END - ENTRY))
    placed = load(bound, {i: DS + v for i, v in sites.items()})
    assert original == placed == memory[ENTRY:END]
    private, sites = bind_leaf_details(obj, 'update_player_activation_', binder.DATA,
                                       address=PRIVATE, functions=binder.FUNCTIONS)
    private = load(private, {i: DS + v for i, v in sites.items()})
    runs = list(cases())
    for case in runs:
        assert replay(memory, original, case, False) == replay(memory, private, case, True), case

    # Keep valid targets but bypass wall use after a negative status, run
    # activation without a button, or skip it for a non-healing wall.
    for site, target, case in ((323, 1142, dict(status=-1)), (644, 1142, dict(buttons=0)),
                               (801, 1679, dict(tag=2))):
        bad = bytearray(private)
        assert bad[site] == 0x0f
        pack_into('<i', bad, site + 2, target - site - 6)
        try:
            replay(memory, bytes(bad), case, True)
        except AssertionError:
            continue
        raise AssertionError(f'Interaction accepted changed branch at {site}')
    print(f'PASS {len(runs)} complete player interaction cases, both addresses, three branch mutations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
