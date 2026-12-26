"""Build a second exact executable with complete DOS Watcom 10.0a source modules."""
import argparse
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from compare_exe import TARGET_SHA256
from mark_watcom_aux import TOKENS, instrument
from restoration_build import DEFAULT_FLAGS, ROOT, TOOLS, Unit, digest, run_compiler_batch, write_json


@lru_cache(maxsize=1)
def bundled_owners():
    from build_object_images import read_inventory
    return sorted((int(r['raw_offset'], 16), r['bytes'], r.get('object') or r['binary'])
                  for group in ('matching-assembly', 'matching-routines') for r in read_inventory(group))


@dataclass(frozen=True)
class Module:
    unit: Unit
    symbol: str
    instructions: int
    prefix: int
    data: tuple
    fixture: str
    calls: tuple = ()
    marker_name: str = ''
    inline_ranges: tuple = ()
    following: tuple = ()
    dense_counts: tuple = ()
    headers: tuple = ()

    @property
    def switch_tables(self):
        """Segment, offset and size of each dense switch before the first public."""
        if not self.dense_counts:
            return ((1, 0, self.prefix),) if self.prefix else ()
        tables = []
        offset = 0
        for count in self.dense_counts:
            if type(count) is not int or count <= 0:
                raise ValueError('Invalid dense switch count')
            tables.append((1, offset, 4 * count))
            offset += 4 * count
        if offset != self.prefix:
            raise ValueError('Dense switches must fill the complete prefix')
        return tuple(tables)

    @property
    def regions(self):
        """Instruction offsets and names of adjacent functions in a single compiler unit."""
        entries = ((0, self.symbol),) + self.following
        if len({name for _, name in entries}) != len(entries):
            raise ValueError(f'Duplicate public in {self.name}')
        ends = [start for start, _ in self.following] + [self.instructions]
        if any(start >= end for (start, _), end in zip(entries, ends)):
            raise ValueError(f'Invalid public boundary in {self.name}')
        return tuple((start, end, name) for (start, name), end in zip(entries, ends))

    @property
    def marker(self):
        return Unit(self.unit.source, self.marker_name, self.unit.flags) if self.marker_name else None

    @cached_property
    def raw(self):
        from verify_c_leaf import FUNCTION_ADDRESSES
        return FUNCTION_ADDRESSES[self.symbol] + 0x25600 - self.prefix

    @property
    def end(self):
        return self.raw + self.prefix + self.instructions

    @cached_property
    def prior(self):
        """An object may also supply other functions. Only omit complete spans here."""
        cursor = self.raw
        result = {}
        for pos, length, owner in bundled_owners():
            if pos >= self.end or pos + length <= self.raw:
                continue
            if pos != cursor or length <= 0 or pos + length > self.end:
                raise ValueError(f'Incomplete or overlapping input at {cursor:#x} in {self.name}')
            result[pos] = owner
            cursor += length
        if cursor != self.end:
            raise ValueError(f'Incomplete input for {self.name} at {cursor:#x}')
        return result

    @property
    def replaces(self):
        return tuple(sorted(set(self.prior.values())))

    @property
    def name(self):
        return self.unit.name + '.obj'

    def check_fixture(self, blob, executable):
        """Only provide the verified executable to tests that run linked helpers."""
        from importlib import import_module
        fixture = import_module(self.fixture)
        fixture.check_generated(self, blob)
        if hasattr(fixture, 'check_linked'):
            fixture.check_linked(self, blob, executable)

    def bind(self, blob, *, base=None, loaded=False):
        from bind_melee_group import bind_switch_groups
        from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES
        tables = []
        for start, end, name in self.regions:
            # A single trial symbol may exist only in the object being tested.
            # Additional entries must retain their original spacing.
            if start and FUNCTION_ADDRESSES.get(name) != FUNCTION_ADDRESSES[self.symbol] + start:
                raise ValueError(f'Unexpected entry point for {name}')
            # Only the first public can have a switch prefix in this registry.
            tables.append((start + self.prefix if start else 0, 0 if start else self.prefix,
                           end + self.prefix, name))
        counts = {0: tuple(n // 4 for _, _, n in self.switch_tables)} if self.dense_counts else None
        result = bind_switch_groups(
            blob, base=self.raw - 0x25600 if base is None else base, loaded=loaded,
            tables=tables, dense_counts=counts, data_targets={n: DATA_OFFSETS[n] for n in self.data},
            call_targets={n: FUNCTION_ADDRESSES[n] for n in self.calls})
        if len(result[0]) != self.instructions + self.prefix:
            raise ValueError(f'Wrong complete CODE size for {self.name}')
        return result


def patrol(profile, mode):
    number = ('zero', 'one', 'two', 'three', 'four', 'five', 'six')
    role = f'profile_{number[profile]}_mode_'
    flags = f'{DEFAULT_FLAGS} /dPROFILE={profile} /dMODE={mode}'
    data = ('_actor_engaged', '_actor_sprite_index', '_actor_sequence_initial', '_actor_tiles',
            '_player_sector', '_player_z', '_player_y', '_player_x', '_sprite', '_actor_visibility_timer',
            '_advance_clock', '_actor_kind', '_actor_x', '_actor_sector', '_actor_y', '_player_action')
    data += ('_actor_destinations',) if mode in (4, 5) else ('_startup_actor_waypoints', '_patrol_points')
    if mode in (3, 4):
        data += ('_actor_has_fired',)
    calls = (role + ('two_' if mode in (3, 4) else 'one_'), 'cansee_', 'updatesector_', 'move_actor_',
             'getangle_', 'abs_', 'rand_', 'play_sound_', 'labs_')
    unit = Unit('fate/actor_patrol', f'patrol{profile}{mode}', flags)
    return Module(unit, role + number[mode] + '_', {3: 1651, 4: 1641, 5: 1573, 6: 1544}[mode],
                  0, data, 'check_actor_patrol', calls)


def input_collection():
    data = (
        '_input_mode', '_key_toggle_mode', '_key_state', '_toggled_mode', '_selection',
        *(f'_selection_{n}_enabled' for n in range(1, 8)),
        *(f'_selection_{n}_stock' for n in range(2, 8)), '_selection_2_alternate_stock',
        '_key_strafe', '_key_left', '_keyboard_turn', '_key_right', '_strafe_step', '_keyboard_strafe',
        '_strafe_limit', '_key_toggle_word', '_toggled_word', '_key_reset_view', '_view_adjustment',
        '_mouse_buttons', '_mouse_dy', '_mouse_dx', '_key_forward', '_active_mouse_buttons',
        '_keyboard_forward', '_key_backward', '_key_strafe_left', '_key_strafe_right', '_local_input',
        '_cursor_mode', '_map_mode', '_cursor_x', '_cursor_y', '_map_x', '_map_scale_or_y',
        '_map_offset_y', '_mouse_motion_disabled', '_key_adjust_view', '_adjust_view_held',
        '_mouse_history_index', '_mouse_history', '_smoothed_mouse_dx',
        *(f'_key_action_{n}' for n in (0, 1, 2, 3, 4, 5, 10, 11, 12)),
        '_key_run', '_saved_mouse_buttons', '_button_latch_disabled', '_prior_action_word',
        '_button_alternate', '_primary_button_latch', '_secondary_button_latch', '_key_latched_secondary',
        '_brightness', '_brightness_palette', '_key_fifo_read', '_key_fifo_write',
    )
    return Module(Unit('fate/collect_input', 'inp100'), 'collect_input_', 3097, 0, data,
                  'check_collect_input', ('getmousevalues_', 'scale_mouse_', 'setbrightness_'),
                  headers=('syncin.h',))


def display_setup():
    from bind_setgamemode_display import DATA, CALLS
    return Module(Unit('engine/setgamemode_display', 'mode100'), 'setgamemode_', 834, 32,
                  tuple(DATA), 'check_setgamemode_init', tuple(CALLS), marker_name='modemark')


def page_presentation():
    data = ('_qsetmode', '_pageoffset', '_stereofps', '_ooption0', '_screen', '_stereopage',
            '_stereopixelwidth', '_permtail', '_permfifo', '_numpages', '_permhead', '_video_backend',
            '_page', '_chainstat', '_chainplace', '_chainsiz', '_chainnumpages', '_frameplace',
            '_xdim', '_ydim', '_origbuffermode', '_transarea', '_totalarea', '_buffermode',
            '_lastageclock', '_totalclock', '_numframes', '_beforedrawrooms')
    calls = ('stereoblit_', 'draw_rotated_sprite_', 'faketimerhandler_', 'present_regions_',
             'select_vesa_draw_page_', 'agecache_', 'finish_page_')
    return Module(Unit('engine/nextpage', 'page100'), 'nextpage_', 1655, 24, data,
                  'check_nextpage', calls, marker_name='pgmark', headers=('vgaport.h',))


def hitscan():
    from hitscan_layout import FOLLOWING, GROUP_SIZE
    data = ('_clipsectorlist', '_sector', '_wall', '_sqrtable', '_headspritesect',
            '_sprite', '_tilesizy', '_picanm', '_tilesizx', '_sintable', '_nextspritesect')
    # Calls to both intersection routines resolve to group publics.
    return Module(Unit('engine/hitscan', 'hit100'), 'hitscan_', GROUP_SIZE, 0, data,
                  'check_hitscan', ('inside_', 'getzsofslope_'), marker_name='hitmark',
                  following=FOLLOWING, headers=('bgeom.h', 'bsprite.h'))


def wall_push():
    data = ('_clipsectorlist', '_clipsectnum', '_sector', '_wall', '_sintable')
    calls = ('clipinsidebox_', 'getflorzofslope_', 'getceilzofslope_', 'getangle_',
             'updatesector_', 'finish_wall_push_')
    return Module(Unit('engine/wall_push', 'push100'), 'pushmove_', 999, 0, data,
                  'check_pushmove', calls, marker_name='pushmark', headers=('bgeom.h',))


def clip_lines():
    data = ('_clipx2', '_clipx1', '_clipy2', '_clipy1', '_hitwalls', '_clipobjectval',
            '_numsectors', '_clipnum', '_sqrtable', '_clipsectnum', '_clipsectorlist',
            '_sector', '_wall', '_editstatus', '_headspritesect', '_sprite', '_tilesizy',
            '_picanm', '_sintable', '_tilesizx', '_rxi', '_ryi', '_nextspritesect')
    calls = ('raytrace_', 'keepaway_', 'inside_', 'rintersect_', 'getflorzofslope_',
             'getceilzofslope_', 'addclipline_', 'clipinsideboxline_')
    return Module(Unit('engine/clip_lines', 'lines100'), 'clipmove_', 4814, 0, data,
                  'check_clip_lines', calls, marker_name='linemark',
                  following=((873, 'getcliplines_'),), headers=('bgeom.h', 'bsprite.h'))


def vertical_range():
    data = ('_clipsectorlist', '_clipsectnum', '_sector', '_wall', '_editstatus',
            '_headspritesect', '_sprite', '_tilesizy', '_picanm', '_sintable',
            '_tilesizx', '_nextspritesect')
    calls = ('getzsofslope_', 'clipinsideboxline_', 'clipmove_return_')
    return Module(Unit('engine/vertical_range', 'zrng100'), 'getzrange_', 2966, 0, data,
                  'check_vertical_range', calls, marker_name='zrngmark',
                  headers=('bgeom.h', 'bsprite.h'))


def drawmapview():
    data = (
        '_windowx1', '_windowy2', '_windowy1', '_beforedrawrooms', '_windowx2', '_numsectors',
        '_totalarea', '_gotsector', '_sintable', '_yxaspect', '_chainnumpages', '_sector',
        '_show2dsector', '_pow2char', '_wall', '_xdim', '_ydim', '_rx1', '_ry1', '_xb1',
        '_xyaspect', '_headspritesect', '_sprite', '_tsprite', '_nextspritesect',
        '_globalorientation', '_globalpalwritten', '_palookup', '_globalpicnum', '_walock',
        '_gotpic', '_tilesizx', '_tilesizy', '_picanm', '_waloff', '_numpalookups',
        '_globalbufplc', '_globalshade', '_globalhisibility', '_globvis', '_globalpolytype',
        '_globalposx', '_globalx1', '_globaly1', '_globalposy', '_globalx2', '_fpuasm',
        '_sqrtable', '_globaly2', '_picsiz', '_globalxshift', '_globalyshift',
        '_asm1', '_asm2', '_asm3', '_pow2long',
    )
    calls = ('clippoly_', 'setpalookupaddress_', 'animateoffs_', 'loadtile_', 'sethlinesizes_',
             'fillpolygon_', 'msethlineshift_', 'tsethlineshift_')
    return Module(Unit('engine/drawmapview', 'map100'), 'drawmapview_', 5380, 0, data,
                  'check_drawmapview', calls, marker_name='mapmark')


def draw_map_overlays():
    data = (
        '_sintable', '_yxaspect', '_sector', '_wall', '_show_2d_walls', '_viewed_player',
        '_player_mode', '_xdim', '_ydim', '_numsectors', '_player_sprite', '_headspritesect',
        '_show_2d_sprites', '_sprite', '_map_sprite_type_by_status', '_processed_frame_count',
        '_smoothratio', '_sprite_old_positions', '_gotsector', '_windowy2', '_windowx2',
        '_windowy1', '_windowx1', '_picanm', '_tilesizx', '_tilesizy', '_nextspritesect',
    )
    return Module(Unit('fate/draw_map_overlays', 'ov100'), 'draw_map_overlays_', 4638, 0, data,
                  'check_map_overlays', ('drawline256_', 'rotatesprite_'), marker_name='ovmark')


def rotated_sprite():
    data = (
        '_picanm', '_tilesizx', '_tilesizy', '_numpages', '_permhead', '_permfifo',
        '_beforedrawrooms', '_permtail', '_permanentupdate', '_sintable', '_xdimenscale',
        '_xdimen', '_yxaspect', '_xdim', '_xyaspect', '_ry1', '_rx1', '_uplc', '_dplc',
        '_waloff', '_walock', '_gotpic', '_pow2char', '_numpalookups', '_palookup',
        '_video_backend', '_origbuffermode', '_buffermode', '_page', '_chainstat',
        '_palookupoffse', '_vince', '_startumost', '_startdmost', '_bufplce', '_vplce',
        '_frameplace', '_ylookup', '_lastx', '_chainplace', '_transarea',
    )
    calls = (
        'animateoffs_', 'clippoly4_', 'loadtile_', 'setactivepage_', 'setupvlineasm_',
        'setupmvlineasm_', 'prevlineasm1_', 'vlineasm4_', 'mvlineasm1_', 'mvlineasm4_',
        'faketimerhandler_', 'setupqrhlineasm4_', 'setuprhlineasm4_', 'setuprmhlineasm4_',
        'qrhlineasm4_', 'rhlineasm4_', 'rmhlineasm4_', 'setupspritevline_', 'msetupspritevline_',
        'tsetupspritevline_', 'settransreverse_', 'settransnormal_', 'spritevline_',
        'mspritevline_', 'tspritevline_',
    )
    return Module(Unit('engine/rotated_sprite', 'rot100'), 'rotatesprite_', 8116, 0, data,
                  'check_rotation', calls, marker_name='rotmark', following=((555, 'dorotatesprite_'),))


def world_sprite():
    data = (
        '_automapping', '_cosglobalang', '_dwall', '_fpuasm', '_globalang', '_globalbufplc',
        '_globalhisibility', '_globalhoriz', '_globalorientation', '_globalpal',
        '_globalpicnum', '_globalposx', '_globalposy', '_globalposz', '_globalshade',
        '_globalshiftval', '_globalvisibility', '_globalx1', '_globalx2', '_globalxpanning',
        '_globaly1', '_globaly2', '_globalypanning', '_globalyscale', '_globalzd', '_globvis',
        '_gotpic', '_halfxdimen', '_lwall', '_picanm', '_picking_x', '_picsiz', '_pow2char',
        '_pow2long', '_reciptable', '_rx1', '_rx2', '_rxi', '_rxi2', '_ry1', '_ry2', '_ryi',
        '_ryi2', '_rzi', '_rzi2', '_scan_left_depth', '_scan_right_depth', '_searchit',
        '_searchsector', '_searchstat', '_searchwall', '_searchy', '_sector', '_show2dsprite',
        '_singlobalang', '_sintable', '_smost', '_smoststart', '_smostwall', '_smostwallcnt',
        '_smostwalltype', '_spritesx', '_spritesy', '_startdmost', '_startumost', '_swall',
        '_thewall', '_tilesizx', '_tilesizy', '_tsprite', '_uwall', '_wall', '_walock',
        '_waloff', '_windowx1', '_windowy1', '_xb1', '_xb2', '_xdimen', '_xdimenscale',
        '_xdimscale', '_xsi', '_xyaspect', '_ydimen', '_ysi', '_yxaspect',
    )
    calls = (
        'animateoffs_', 'ceilspritescan_', 'finish_drawsprite_', 'loadtile_', 'maskwallscan_',
        'msethlineshift_', 'owallmost_', 'settransnormal_', 'settransreverse_',
        'spritewallfront_', 'transmaskwallscan_', 'tsethlineshift_',
    )
    return Module(Unit('engine/world_sprite', 'spr100'), 'drawsprite_', 11175, 0, data,
                  'check_world_sprite', calls, marker_name='sprmark',
                  headers=('bgeom.h', 'bsprite.h'))


def sector_scan():
    data = (
        '_automapping', '_bunchfirst', '_bunchlast', '_cosglobalang', '_globalposx', '_globalposy',
        '_gotsector', '_halfxdimen', '_headspritesect', '_nextspritesect', '_p2', '_pow2char',
        '_room_bunch_count', '_room_scan_count', '_rx1', '_rx2', '_ry1', '_ry2', '_scan_left_depth',
        '_scan_right_depth', '_scan_sector', '_scan_sector_depth', '_scan_sector_stack', '_sector',
        '_show2dsector', '_showinvisibility', '_singlobalang', '_sprite', '_spritesortcnt', '_thewall',
        '_tsprite', '_wall', '_xb1', '_xb2', '_xdimen',
    )
    calls = (
        'finish_scansector_',
    )
    return Module(Unit('engine/sector_scan', 'scan100'), 'scansector_', 1853, 0, data,
                  'check_sector_scan', calls, marker_name='scanmark',
                  headers=('bgeom.h', 'bsprite.h'))


def wall_bunch():
    data = (
        '_bunchfirst', '_bunchlast', '_column_angles', '_dplc', '_dwall', '_globalang', '_globalhoriz',
        '_globalorientation', '_globalpal', '_globalpicnum', '_globalposz', '_globalshade',
        '_globalshiftval', '_globalvisibility', '_globalxpanning', '_globalypanning', '_globalyscale',
        '_globalzd', '_globvis', '_gotsector', '_halfxdimen', '_lwall', '_maskwall', '_maskwallcnt',
        '_p2', '_parallax_visibility', '_parallaxtype', '_parallaxyoffs', '_parallaxyscale', '_picanm',
        '_picking_x', '_picsiz', '_pow2char', '_pow2long', '_pskybits_fate', '_pskyoff',
        '_room_columns_left', '_room_lower_clip', '_room_mask_count', '_room_upper_clip',
        '_scan_sector', '_searchit', '_searchsector', '_searchstat', '_searchwall', '_searchy',
        '_sector', '_sintable', '_sky_angle_scale', '_sky_columns', '_sky_values', '_smost',
        '_smoststart', '_smostwall', '_smostwallcnt', '_smostwalltype', '_swall', '_thewall',
        '_tilesizy', '_uplc', '_uwall', '_wall', '_xb1', '_xb2', '_xdimscale', '_ydimen',
    )
    calls = (
        'animateoffs_', 'ceilscan_', 'finish_page_', 'florscan_', 'grouscan_', 'prepwall_',
        'scansector_', 'wallmost_', 'wallscan_',
    )
    return Module(Unit('engine/wall_bunch', 'wall100'), 'drawalls_', 7950, 0, data,
                  'check_wall_bunch', calls, marker_name='wallmark',
                  headers=('bgeom.h',))


def gameplay_frame():
    data = (
        '_smoothratio', '_posx', '_posy', '_posz', '_horiz', '_zoom', '_oposx', '_oposy',
        '_oposz', '_ohoriz', '_ozoom', '_ang', '_oang', '_cursectnum', '_numplayers',
        '_connecthead', '_connectpoint2', '_screenpeek', '_myconnectindex', '_dimensionmode',
        '_network_enabled', '_video_backend', '_frame2draw', '_frameskipcnt', '_xdim', '_ydim',
        '_windowx1', '_windowx2', '_windowy1', '_windowy2', '_viewingrange', '_world_tilt',
        '_waloff', '_totalclock', '_startumost', '_startdmost', '_tilesizx', '_tilesizy',
        '_overlay_enabled', '_walock', '_detailmode', '_overlay_column_top', '_gotpic',
        '_show2dsector', '_sector', '_weapon_tile', '_weapon_x_offset', '_weapon_y_offset',
        '_close_hit_tile', '_close_hit_frame', '_toggled_mode', '_overhead_map_width',
        '_close_hit_last_tick', '_cachecount', '_weapon_input', '_gameplay_hud_key',
        '_key_state', '_cursor_mode', '_error_buffer', '_timed_message_source',
        '_timed_message_length', '_status_message_buffer', '_timed_message_deadline',
        '_frame_text_message_timeout', '_frame_sync_error', '_frame_missed_packet',
        '_listener_view_format', '_frame_out_of_sync_text', '_frame_missed_packet_text',
    )
    calls = (
        'dointerpolations_', 'apply_crush_view_kick_', 'restoreinterpolations_', 'setview_',
        'drawrooms_', 'update_sprite_view_', 'drawmasks_', 'allocache_', 'setviewtotile_',
        'setviewback_', 'rotatesprite_', 'play_sound_', 'draw_weapon_overlay_',
        'draw_inventory_panel_', 'draw_status_panel_', 'draw_screen_text_',
        'animate_ripple_texture_', 'finalize_board_state_', 'clearview_', 'drawmapview_',
        'draw_map_overlays_', 'format_string_', 'measure_message_', 'draw_status_banner_',
        'nextpage_',
    )
    return Module(Unit('fate/render_gameplay_frame', 'frame100'), 'render_playback_frame_',
                  3376, 80, data, 'check_render_gameplay_frame', calls, marker_name='fmmark',
                  dense_counts=(4, 16))


def packet_reader():
    # Both compilers use the same complete function. Check the older output independently.
    data = ('_network_enabled', '_packet', '_numplayers', '_connecthead', '_current_input',
            '_connectpoint2', '_received_write_index', '_received_checksum', '_event_write_index',
            '_event_read_index', '_sync_error', '_generated_checksum', '_message_length',
            '_message_text', '_totalclock', '_message_deadline', '_peer_ready_stage',
            '_quit_requested', '_myconnectindex', '_last_tick')
    calls = ('getpacket_', 'snapshot_input_', 'sendpacket_', 'rand_')
    unit = Unit('fate/receive_packets', 'rx100')
    return Module(unit, 'receive_packets_', 916, 0, data, 'check_game_receive_packets', calls, headers=('syncin.h',))


def ega_text():
    return Module(Unit('engine/print_text_16', 'ega100'), 'draw_ega_text_', 690, 0,
                  ('_smalltextfont', '_textfont', '_pow2char'), 'check_draw_ega_text',
                  ('finish_ega_text_',), marker_name='egamark')


def wall_columns():
    data = (
        '_bufplce', '_chainplace', '_chainstat', '_frameplace', '_globalhoriz', '_globalpal',
        '_globalpicnum', '_globalshade', '_globalshiftval', '_globalxpanning', '_globalyscale',
        '_globalzd', '_globvis', '_gotpic', '_palookup', '_palookupoffse', '_picsiz', '_pow2char',
        '_pow2long', '_room_lower_clip', '_room_upper_clip', '_startdmost', '_startumost',
        '_tilesizx', '_tilesizy', '_viewoffset', '_vince', '_vplce', '_walock', '_waloff',
        '_windowx1', '_windowy1', '_ydimen', '_ylookup',
    )
    calls = (
        'faketimerhandler_', 'getpalookup_', 'loadtile_', 'mvlineasm1_', 'mvlineasm4_',
        'prevlineasm1_', 'setupmvlineasm_', 'setupvlineasm_', 'vlineasm1_', 'vlineasm4_',
    )
    return Module(Unit('engine/wall_columns', 'wcols100'), 'wallscan_', 6219, 0, data,
                  'check_wall_columns', calls, marker_name='wcolsmit',
                  following=((3082, 'maskwallscan_'),))


MODULES = (
    Module(Unit('fate/sector_panning', 'pan100'), 'update_sector_panning_', 262, 48,
           ('_sector', '_pan_sectors', '_pan_sector_count', '_actor_clock'), 'check_sector_panning'),
    *(patrol(1, mode) for mode in (3, 4, 5, 6)),
    *(patrol(2, mode) for mode in (3, 4, 5)),
    input_collection(),
    display_setup(),
    page_presentation(),
    hitscan(),
    drawmapview(),
    draw_map_overlays(),
    rotated_sprite(),
    gameplay_frame(),
    world_sprite(),
    sector_scan(),
    wall_bunch(),
    vertical_range(),
    clip_lines(),
    wall_push(),
    packet_reader(),
    wall_columns(),
    ega_text(),
)


def artifacts():
    names = ['FATE.EXE', 'report.json'] + [m.name for m in MODULES]
    names.extend(m.marker_name + '.obj' for m in MODULES if m.marker)
    return ['wat100a/' + n for n in names]


def stage_compiler(kit, stage):
    pins = json.loads((TOOLS / 'data/watcom100a-compiler.json').read_text(encoding='ascii'))
    for path, expected in pins.items():
        target = stage / Path(path).name
        shutil.copyfile(kit / path, target)
        if digest(target) != expected:
            raise ValueError(f'Wrong DOS Watcom 10.0a dependency: {path}')
    return pins


def measure_inline(module, stage):
    """Compare whole compiler regions, including the private switch table."""
    if not module.marker:
        return {}
    from compare_watcom_markers import compare
    ordinary = (stage / module.name).read_bytes()
    path = stage / (module.marker_name + '.obj')
    tables = module.switch_tables
    marked = path.read_bytes()
    spans = []
    count = calls = 0
    for start, end, name in module.regions:
        size, inline, ranges, _, uses = compare(ordinary, marked, name, tables)
        if size != end - start or inline != sum(b - a for a, b in ranges):
            raise ValueError(f'Wrong compiler region for {name}')
        for lo, hi in ranges:
            if not 0 <= lo < hi <= size or (spans and start + lo < spans[-1][1]):
                raise ValueError(f'Invalid inline range in {name}')
            spans.append((start + lo, start + hi))
        count += inline
        calls += uses
    if not count:
        raise ValueError(f'Invalid inline measurement for {module.name}')
    return dict(marker_object=path.name, marker_sha256=digest(path), marker_command=module.marker.command,
                inline_offsets=[list(pair) for pair in spans], inline_invocations=calls, inline_bytes=count)


# Only declaration-only headers belong here. A header with an inline
# helper would need its own instrumented copy for the marker compilation.
DECLARATIONS = {
    'syncin.h': '9c2c1420f12e37d70e0964e7c57472d00159d73e5c27fd7493ca5e3b903e27cb',
    'vgaport.h': 'b22c3545c10bf4fbf0c18e7488108a9e651c6d85bd507135dd568dca274a21fd',
    'bgeom.h': '10fdb196571ccf555e66c0a790a79658ee31c4719e78ec2e1f56ae9977667c44',
    'bsprite.h': '9ae15444f41dc2fa3e98a378fdcef62beed451587458cd015fd9fa1869134813',
}


def header_digests(module, source, stage=None):
    """Check adjacent headers before copying them into a flat DOS stage."""
    hashes = {}
    for name in module.headers:
        if name not in DECLARATIONS or name in hashes:
            raise ValueError(f'Unreviewed or duplicate header: {name}')
        data = (source.parent / name).read_bytes()
        if sha256(data.replace(b'\r\n', b'\n')).hexdigest() != DECLARATIONS[name]:
            raise ValueError(f'Unexpected declaration header: {name}')
        if stage is not None:
            path = stage / name
            if path.exists():
                if path.read_bytes() != data:
                    raise ValueError(f'Conflicting header: {name}')
            else:
                path.write_bytes(data)
        hashes[name] = sha256(data).hexdigest()
    return hashes


def needs_review(text, headers=()):
    """Ignore comment text while checking for includes and unmeasured assembly."""
    def without_comment(match):
        value = match.group()
        if value.startswith(('/*', '//')):
            return ' ' + '\n' * value.count('\n')
        return value

    code = TOKENS.sub(without_comment, text.replace('\\\n', ''))
    literal = re.compile(r'^[ \t]*#[ \t]*include[ \t]+"([a-z0-9_]+\.h)"[ \t]*$', re.M)
    if tuple(literal.findall(code)) != headers or any(h not in DECLARATIONS for h in headers):
        return True
    return bool(re.search(r'^\s*#\s*include|\b_*(?:asm|emit)\b', literal.sub('', code), re.I | re.M))


def compile_historical(stage, units, pins, dosbox, cache):
    """Cache only compiled inputs. The binder, marker comparison and fixtures still run."""
    from development_cache import fingerprint, read_record
    from restoration_build import dependencies
    sources = {p.name: p for p in stage.iterdir() if p.suffix.lower() in ('.c', '.h')}
    tools = [pins, digest(dosbox), digest(Path(__file__)), digest(TOOLS / 'restoration_build.py')]
    pending, entries = [], {}
    for unit in units:
        inputs = dependencies(stage / unit.filename, sources, root=stage)
        if any(re.search(rb'__(?:DATE|TIME|TIMESTAMP)__', (stage / name).read_bytes())
               for name in inputs):
            pending.append(unit)
            continue
        key = fingerprint([tools, unit.command, inputs])
        directory = cache / key
        outputs = [unit.name + ext for ext in ('.obj', '.log')]
        row = read_record(directory / 'entry.json')
        if (row.get('key') == key and all((directory / name).is_file()
                and digest(directory / name) == row.get(name) for name in outputs)):
            for name in outputs:
                shutil.copyfile(directory / name, stage / name)
                if digest(stage / name) != row[name]:
                    raise ValueError('Historical cache changed during copy')
        else:
            pending.append(unit)
            entries[key] = outputs
    if pending:
        run_compiler_batch(stage, pending, dosbox)
    print(f'Historical compiler: {len(pending)} compiled, {len(units)-len(pending)} reused')
    return entries


def save_historical(stage, cache, entries):
    for key, names in entries.items():
        directory = cache / key
        directory.mkdir(parents=True, exist_ok=True)
        hashes = {name: digest(stage / name) for name in names}
        for name in names:
            shutil.copyfile(stage / name, directory / name)
        write_json(directory / 'entry.json', dict(key=key, **hashes))


def compile_modules(kit, stage, modules=MODULES, *, incremental=False):
    pins = stage_compiler(kit, stage)
    rows = {}
    units = []
    for module in modules:
        unit = module.unit
        units.append(unit)
        source = ROOT / 'src' / (unit.source + '.c')
        staged = stage / unit.filename
        shutil.copyfile(source, staged)
        text = staged.read_text(encoding='ascii')
        marked, count = instrument(text)
        if bool(count) != bool(module.marker) or needs_review(text, module.headers):
            raise ValueError(f'Review {source} dependencies or inline instructions')
        if module.marker:
            (stage / module.marker.filename).write_text(marked, encoding='ascii')
            units.append(module.marker)
        rows[module.name] = dict(source=source.relative_to(ROOT).as_posix(), source_sha256=digest(staged),
                                 command=unit.command)
        if module.headers:
            rows[module.name]['headers'] = header_digests(module, source, stage)
    if len({unit.name for unit in units}) != len(units):
        raise ValueError('Duplicate historical object name')
    dosbox = TOOLS / 'inputs/dosbox/DOSBox.exe'
    cache = ROOT / 'work/cache/wat100a'
    if incremental:
        entries = compile_historical(stage, units, pins, dosbox, cache)
    else:
        run_compiler_batch(stage, units, dosbox)
    for unit in units:
        log = (stage / (unit.name + '.log')).read_text(encoding='ascii')
        if 'Version 10.0a' not in log or not re.search(r',\s*0 errors', log) or 'Error!' in log:
            raise ValueError(f'Compiler diagnostics for {unit.name}: {log[-512:]}')
    for module in modules:
        rows[module.name]['object_sha256'] = digest(stage / module.name)
        rows[module.name].update(measure_inline(module, stage))
    if incremental:
        save_historical(stage, cache, entries)
    return dict(compiler=pins, modules=rows)


def link(build, alternatives):
    """Omit replaced spans before reading inputs. Shared objects still supply other functions."""
    from build_fate_exe import pack
    from build_object_images import CODE_RAW, CODE_SIZE, DATA_RAW, DATA_SIZE, code_images, data_images, place
    from graphics_font_dependency import GRAPH_LIBRARY

    omitted = [pos for module in alternatives for pos in module.prior]
    if len(omitted) != len(set(omitted)):
        raise ValueError('Competing alternative owners')
    parts = list(code_images(build, build / 'asm', exclude_offsets=set(omitted)))
    parts.extend((module.raw, result[0]) for module, result in alternatives.items())
    code = place(parts, CODE_RAW, CODE_SIZE)
    library = (ROOT / GRAPH_LIBRARY).read_bytes()
    data = place(data_images(build, build / 'asm', library), DATA_RAW, DATA_SIZE)
    order = json.loads((TOOLS / 'data/le-relocation-order.json').read_text(encoding='utf-8'))
    image = pack(code, data, (TOOLS / 'inputs/demo/dos-stub.bin').read_bytes(), order)
    return image


def verify(image, alternatives, rows):
    from build_fate_exe import TARGET_SIZE
    from le_fixups import read_le_fixups
    from verify_c_leaf import verify_leaf_relocations

    if len(image) != TARGET_SIZE or sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Watcom 10.0a build differs from the pinned executable')
    pointers = read_le_fixups(image)['pointers']
    for module, (body, data, code, calls) in alternatives.items():
        if image[module.raw:module.raw + len(body)] != body:
            raise ValueError(f'Wrong placement for {module.name}')
        verify_leaf_relocations(body, {**data, **code}, pointers, module.raw - 0x25600, code_bindings=code)
        rows[module.name].update(
            raw_offset=hex(module.raw), symbol=module.symbol, replaces=module.replaces,
            functions=[dict(symbol=name, offset=lo, bytes=hi-lo) for lo, hi, name in module.regions],
            instruction_bytes=module.instructions, table_bytes=module.prefix,
            inline_bytes=rows[module.name]['inline_bytes'] if module.marker else 0,
            data_references=len(data), code_references=len(code), calls=len(calls),
            bound_sha256=sha256(body).hexdigest())


def inventory_modules(build):
    """Only credit a complete, verified build with current C and matching objects."""
    receipt = json.loads((build / 'validation.json').read_bytes())
    hashes = receipt.get('artifact_hashes', {})
    if receipt.get('status') != 'passed' or receipt.get('mode') != 'full' or any(
            name not in hashes or not (build / name).is_file() or hashes[name] != digest(build / name)
            for name in artifacts()):
        raise ValueError('Run full --watcom100a validation before reporting coverage')
    out = build / 'wat100a'
    report = json.loads((out / 'report.json').read_bytes())
    if report.get('status') != 'passed' or not report.get('fixtures'):
        raise ValueError('Incomplete 10.0a report')
    alternatives = {}
    measured = []
    for m in MODULES:
        row = report['modules'][m.name]
        source = ROOT / 'src' / (m.unit.source + '.c')
        if (row['source_sha256'] != digest(source) or row['source'] != source.relative_to(ROOT).as_posix()
                or row.get('headers', {}) != header_digests(m, source)
                or row['command'] != m.unit.command or row['object_sha256'] != digest(out / m.name)):
            raise ValueError(f'Stale 10.0a module: {m.name}')
        audit = measure_inline(m, out)
        if any(row.get(key) != value for key, value in audit.items()):
            raise ValueError(f'Stale inline measurement for {m.name}')
        measured.append(replace(m, inline_ranges=tuple(map(tuple, audit.get('inline_offsets', ())))))
        alternatives[m] = m.bind((out / m.name).read_bytes())
    verify((out / 'FATE.EXE').read_bytes(), alternatives, report['modules'])
    return tuple(measured)


def probe_modules(reference, kit, modules):
    """Test selected complete historical objects without replacing either executable."""
    from verify_ci_build import verify_inputs
    verify_inputs()
    with TemporaryDirectory(prefix='probe100-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        rows = compile_modules(kit, stage, modules, incremental=True)['modules']
        objects = {m: (stage / m.name).read_bytes() for m in modules}
        image = reference.read_bytes()
        verify(image, {m: m.bind(blob) for m, blob in objects.items()}, rows)
        for m, blob in objects.items():
            m.check_fixture(blob, image)
            rows[m.name]['fixture'] = m.fixture
        return rows


def rebuild(build, kit, fixtures, *, incremental=False):
    from verify_ci_build import verify_inputs
    verify_inputs()
    out = build / 'wat100a'
    out.mkdir(exist_ok=True)
    write_json(out / 'report.json', dict(status='pending'))
    with TemporaryDirectory(prefix='w100-', dir=ROOT / 'work') as tmp:
        stage = Path(tmp)
        report = compile_modules(kit, stage, incremental=incremental)
        alternatives = {m: m.bind((stage / m.name).read_bytes()) for m in MODULES}
        image = link(build, alternatives)
        verify(image, alternatives, report['modules'])
        if fixtures:
            for module in MODULES:
                module.check_fixture((stage / module.name).read_bytes(), image)
        for module in MODULES:
            shutil.copyfile(stage / module.name, out / module.name)
            if module.marker:
                name = module.marker_name + '.obj'
                shutil.copyfile(stage / name, out / name)
    (out / 'FATE.EXE').write_bytes(image)
    report.update(status='passed', executable_sha256=TARGET_SHA256, fixtures=fixtures)
    write_json(out / 'report.json', report)
    print(f'PASS: complete 10.0a modules {len(MODULES)}, {len(image)} exact bytes, SHA-256 {TARGET_SHA256}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('kit', type=Path)
    parser.add_argument('--fixtures', action='store_true')
    parser.add_argument('--incremental', action='store_true')
    args = parser.parse_args()
    build = args.build.resolve()
    if sys.flags.optimize or build.parent != ROOT / 'work' or not build.is_dir():
        parser.error('Use a named work/ build and enable Python assertions')
    rebuild(build, args.kit.resolve(), args.fixtures, incremental=args.incremental)
