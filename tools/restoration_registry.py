"""Shared build/fixture registrations; expected ABI and placement remain independent."""
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEHAVIOR_FIXTURES = {
    'actmove': 'check_actor_movement',
    'tilecopy': 'check_copytilepiece_candidate',
    'mousebtn': 'check_mouse_button_menu',
    'sectport': 'check_sector_portal',
    'bfront': 'check_bunchfront',
    'viewang': 'check_view_angle_table',
}


@dataclass(frozen=True)
class Fixture:
    script: str
    arguments: tuple
    objects: frozenset

    def command(self, executable, build):
        values = dict(exe=str(executable), build=str(build), asm=str(build / 'asm'))
        return [str(ROOT / 'tools' / (self.script + '.py')),
                *(arg.format(**values) for arg in self.arguments)]


def fixtures(objects=None):
    rows = []
    path = ROOT / 'tools/data/restoration-fixtures.txt'
    for line in path.read_text(encoding='ascii').splitlines():
        line = line.partition('#')[0].strip()
        if not line:
            continue
        command, separator, dependencies = line.partition('|')
        script, *arguments = command.split()
        names = frozenset(dependencies.split())
        if not separator or not names or not (ROOT / 'tools' / (script + '.py')).is_file():
            raise ValueError('Invalid fixture registration: ' + line)
        if objects is None or names.intersection(objects):
            rows.append(Fixture(script, tuple(arguments), names))
    if len({row.script for row in rows}) != len(rows):
        raise ValueError('Duplicate fixture script')
    return rows


def switch_groups():
    """One binder registration shared by validation, linking, and targeted probes."""
    table = 'compiler-generated jump table'
    specs = (
        ('applyvid', 'bind_apply_video', [
            (0, 24, None, table, 6), (24, 48, None, table, 6), (48, 72, None, table, 6),
            (72, 970, 'apply_video_mode_', None, 49),
            (970, 1078, 'print_command_line_help_', None, 7),
            (1078, None, 'parse_startup_arguments_', None, 6)], (59, 21, 33)),
        ('mnswitch', 'menu_renderer', [(0, 28, None, table, 7)], (0, 7, 0)),
        ('pgshow', 'page_presentation', [(0, 24, None, table, 6)], (0, 6, 0)),
        ('actshot', 'actor_projectile', [(0, 24, None, table, 6)], (0, 6, 0)),
        ('vmoddsp', 'bind_setgamemode_dispatch', [(0, 32, None, table, 8)], (0, 8, 0)),
        ('boardent', 'bind_board_entry', [(0, 28, None, table, 7),
                                          (28, None, 'initialize_board_entry_', None, 24)], (23, 8, 2)),
        ('pagefill', 'bind_display_clear', [(0, 32, None, table, 8),
                                           (32, None, 'clearallviews_', None, 12)], (11, 9, 4)),
        ('melee', 'bind_melee_group', [(0, 32, None, table, 8),
                                     (32, None, 'melee_trigger_', None, 17)], (16, 9, 11)),
        ('crushini', 'bind_crush_init_group', [(0, 60, None, table, 15),
                                             (60, None, 'init_crush_bank_', None, 19)], (18, 16, 4)),
        ('diffmenu', 'bind_difficulty_group', [(0, 16, None, table, 4),
                                              (16, None, 'run_difficulty_menu_', None, 8)], (7, 5, 1)),
        ('helpmenu', 'bind_help_menu_group', [(0, 16, None, table, 4),
                                             (16, None, 'run_help_menu_', None, 5)], (4, 5, 4)),
        ('setmenu', 'bind_settings_menu', None, (16, 13, 9)),
        ('audmenu', 'bind_audio_menu', [(0, 20, None, table, 5),
                                       (20, None, 'run_audio_menu_', None, 17)], (16, 6, 9)),
        ('initnet', 'bind_network_init', [
            (0, 24, None, table, 6),
            (24, 293, 'initialize_network_', None, 19),
            (293, 337, 'uninitmultiplayers_', None, 3),
            (337, 362, 'close_ipx_socket_', None, 1),
            (362, 1307, 'initialize_ipx_', None, 84),
            (1307, 1308, None, 'compiler alignment', 0),
            (1308, 1324, None, table, 4),
            (1324, None, 'initialize_serial_network_', None, 42)], (147, 12, 18)),
        ('routedsp', 'bind_sprite_routes', [(0, 100, None, table, 25),
                                             (100, None, 'route_actor_toward_target_', None, 115)],
         (114, 26, 30)),
        ('vidprmpt', 'bind_video_prompt', [(0, 24, None, table, 6),
                                            (24, None, 'prompt_video_mode_', None, 29)], (25, 10, 13)),
        ('vidparse', 'bind_video_mode_parser', [(0, 24, None, table, 6),
                                               (24, None, 'parse_video_mode_', None, 8)], (7, 7, 1)),
        ('drawact', 'bind_drawing_action', [(0, 16, None, table, 4),
                                           (16, None, 'get_drawing_action_', None, 2)], (1, 5, 0)),
        ('brdsp', 'bind_level_script_dispatch', [(0, 100, None, table, 25),
                                                (100, None, 'update_board_actors_and_script_', None, 9)],
         (8, 26, 26)),
        ('sprview', 'bind_sprite_view', [(0, 104, None, 'compiler-generated switch keys', 0),
                                       (104, 316, None, table, 53),
                                       (316, None, 'update_sprite_view_', None, 16)],
         (14, 55, 1)),
    )
    rows = {}
    for name, module_name, parts, counts in specs:
        module = import_module(module_name)
        if parts is None:
            parts = [(0, 20, None, table, 5),
                     (20, module.SETTINGS_END, 'run_settings_menu_', None, 6),
                     (module.SETTINGS_END, module.OPTIONS_TABLE, None, 'compiler alignment', 0),
                     (module.OPTIONS_TABLE, module.OPTIONS_ENTRY, None, table, 6),
                     (module.OPTIONS_ENTRY, module.SIZE, 'run_options_menu_', None, 12)]
        # Function ends are defined by the binder, not duplicated here.
        parts[-1] = (parts[-1][0], module.SIZE, *parts[-1][2:])
        rows[name + '.obj'] = (module.bind, module.BASE, module.SIZE, parts, counts)
    from menu_renderer import BASE, alignment
    rows['mnreturn.obj'] = (alignment, BASE - 2, 2, [(0, 2, None, 'compiler alignment', 0)], (0, 0, 0))
    return rows

def section_binders():
    """One route for selected switch contexts in linking and attribution."""
    from bind_player_entry_fields import PUBLICS as entry_fields
    from bind_player_entry_input import PUBLICS as entry_input
    from bind_player_activation_fields import PUBLICS as activation_fields
    from bind_player_activation_tiles import PUBLICS as activation_tiles
    from bind_player_vertical_target_fields import PUBLICS as vertical_target_fields
    from bind_player_vertical_input_fields import PUBLICS as vertical_input_fields
    from bind_player_vertical_water_fields import PUBLICS as vertical_water_fields
    from bind_player_pose_fields import PUBLICS as pose_fields
    from bind_player_use_fields import PUBLICS as use_fields
    from bind_render_world_z_field import PUBLICS as world_z_field
    from bind_render_overlay_clip import PUBLICS as clip_publics
    from bind_render_gameplay_weapon import PUBLICS as weapon_publics
    from bind_render_listener_rank import PUBLICS as rank_publics
    from bind_render_sector_visibility import PUBLICS as visibility_publics
    from bind_render_listener_finish import PUBLICS as listener_finish_publics
    from bind_render_player_parameter import PUBLICS as parameter_publics
    from bind_render_gameplay_timed import PUBLICS as timed_publics
    from bind_render_gameplay_world import PUBLICS as world_publics
    from bind_render_gameplay_selection import PUBLICS as camera_selection
    from bind_render_gameplay_angle import PUBLICS as camera_angle
    from bind_render_camera_angle_sum import PUBLICS as camera_angle_sum
    from bind_render_gameplay_coordinates import PUBLICS as camera_coordinates
    from bind_render_camera_z_fields import PUBLICS as camera_z_fields
    from bind_render_gameplay_setup import PUBLICS as render_setup
    from bind_render_gameplay_middle import PUBLICS as render_middle
    from bind_render_gameplay_finish import PUBLICS as render_finish
    from bind_render_gameplay_close_hit import PUBLICS as render_close_hit
    from bind_viewport_case_values import PUBLICS as viewport_case_values
    from bind_render_gameplay_viewport import PUBLICS as render_viewport
    from bind_render_gameplay_view_fields import PUBLICS as render_view_fields
    from bind_render_gameplay_view import PUBLICS as render_view
    from bind_render_gameplay_hud import PUBLICS as render_hud
    from bind_player_prefix_tail_fields import PUBLICS as prefix_tail_fields
    from bind_player_prefix_fields import PUBLICS as prefix_fields
    from bind_player_horizontal_lane_fields import PUBLICS as horizontal_lane_fields
    from bind_player_weapon_sections import PUBLICS as weapon_publics
    from bind_player_activation_sections import PUBLICS as activation_publics
    from bind_player_use_sections import PUBLICS as use_publics
    from bind_player_pose_sections import PUBLICS as pose_publics
    from bind_player_z_sections import PUBLICS as z_publics
    from bind_player_vertical_sections import PUBLICS as vertical_publics
    from bind_player_mouse_sections import PUBLICS as mouse_publics
    from bind_player_entry_sections import PUBLICS as entry_publics
    from bind_player_strafe_sections import PUBLICS as strafe_publics
    from bind_player_geometry_fields import PUBLICS as geometry_fields
    from bind_player_geometry_sections import PUBLICS as geometry_publics
    from bind_player_motion_fields import PUBLICS as player_fields
    from bind_player_horizontal_sections import PUBLICS as player_horizontal
    from bind_board_late_fields import PUBLICS as late_fields
    from bind_board_late_sections import PUBLICS as late_publics
    from bind_board_hinge_fields import PUBLICS as hinge_fields
    from bind_board_hinge_sections import PUBLICS as hinge_publics
    from bind_board_moving_fields import PUBLICS as moving_fields
    from bind_board_moving_sections import PUBLICS as moving_publics
    from bind_board_panning_sections import PUBLICS as panning_publics
    from pcm_byte_layout import PUBLICS as pcm_publics
    from bind_board_pulse_planes import PUBLICS as plane_publics
    from bind_board_pulse_primitives import PUBLICS as primitive_publics
    result = (dict.fromkeys(listener_finish_publics,'bind_render_listener_finish') | dict.fromkeys(rank_publics,'bind_render_listener_rank') | dict.fromkeys(visibility_publics,'bind_render_sector_visibility') | dict.fromkeys(clip_publics,'bind_render_overlay_clip') | dict.fromkeys(weapon_publics,'bind_render_gameplay_weapon') | dict.fromkeys(world_z_field,'bind_render_world_z_field') | dict.fromkeys(parameter_publics,'bind_render_player_parameter') | dict.fromkeys(timed_publics,'bind_render_gameplay_timed') | dict.fromkeys(world_publics,'bind_render_gameplay_world') | dict.fromkeys(camera_selection,'bind_render_gameplay_selection') | dict.fromkeys(camera_angle,'bind_render_gameplay_angle') | dict.fromkeys(camera_angle_sum,'bind_render_camera_angle_sum') | dict.fromkeys(camera_coordinates,'bind_render_gameplay_coordinates') | dict.fromkeys(camera_z_fields,'bind_render_camera_z_fields') | dict.fromkeys(render_setup,'bind_render_gameplay_setup') | dict.fromkeys(render_middle,'bind_render_gameplay_middle') | dict.fromkeys(render_finish,'bind_render_gameplay_finish') | dict.fromkeys(render_close_hit,'bind_render_gameplay_close_hit') | dict.fromkeys(viewport_case_values,'bind_viewport_case_values') | dict.fromkeys(render_viewport,'bind_render_gameplay_viewport') | dict.fromkeys(render_view_fields,'bind_render_gameplay_view_fields') | dict.fromkeys(render_view,'bind_render_gameplay_view') | dict.fromkeys(render_hud,'bind_render_gameplay_hud') | dict.fromkeys(prefix_tail_fields,'bind_player_prefix_tail_fields') | dict.fromkeys(horizontal_lane_fields,'bind_player_horizontal_lane_fields') | dict.fromkeys(prefix_fields,'bind_player_prefix_fields') | dict.fromkeys(use_fields,'bind_player_use_fields') | dict.fromkeys(pose_fields,'bind_player_pose_fields') | dict.fromkeys(vertical_water_fields,'bind_player_vertical_water_fields') | dict.fromkeys(vertical_input_fields,'bind_player_vertical_input_fields') | dict.fromkeys(vertical_target_fields,'bind_player_vertical_target_fields') | dict.fromkeys(activation_tiles,'bind_player_activation_tiles') | dict.fromkeys(activation_fields,'bind_player_activation_fields') | dict.fromkeys(entry_input,'bind_player_entry_input') | dict.fromkeys(entry_fields,'bind_player_entry_fields') | dict.fromkeys(weapon_publics,'bind_player_weapon_sections') | dict.fromkeys(activation_publics,'bind_player_activation_sections') | dict.fromkeys(use_publics,'bind_player_use_sections') | dict.fromkeys(pose_publics,'bind_player_pose_sections') | dict.fromkeys(z_publics,'bind_player_z_sections') | dict.fromkeys(vertical_publics,'bind_player_vertical_sections') | dict.fromkeys(mouse_publics,'bind_player_mouse_sections') | dict.fromkeys(entry_publics,'bind_player_entry_sections') | dict.fromkeys(strafe_publics,'bind_player_strafe_sections') | dict.fromkeys(geometry_fields,'bind_player_geometry_fields') | dict.fromkeys(geometry_publics,'bind_player_geometry_sections') | dict.fromkeys(player_fields,'bind_player_motion_fields') | dict.fromkeys(player_horizontal,'bind_player_horizontal_sections') | dict.fromkeys(late_fields,'bind_board_late_fields') | dict.fromkeys(late_publics,'bind_board_late_sections') | dict.fromkeys(hinge_fields,'bind_board_hinge_fields') | dict.fromkeys(hinge_publics,'bind_board_hinge_sections') | dict.fromkeys(moving_fields,'bind_board_moving_fields') | dict.fromkeys(moving_publics,'bind_board_moving_sections') | dict.fromkeys(panning_publics,'bind_board_panning_sections') | dict.fromkeys(pcm_publics,'bind_pcm_byte_sections') | dict.fromkeys(plane_publics,'bind_board_pulse_planes') | dict.fromkeys(primitive_publics,'bind_board_pulse_primitives')) | {'dispatch_main_menu_':'bind_main_menu_sections',
            'draw_menu_entries_':'bind_menu_entries_sections',
            'menu_local52_':'bind_menu_local52_sections',
            'pushmove_setup_':'bind_pushmove_setup_sections',
            'update_board_environment_':'bind_board_environment_sections',
            'update_board_pulse_':'bind_board_pulse_sections',
            'update_board_teleport_':'bind_board_teleport_sections'}
    return result | {'set_banked_graphics_mode_': 'bind_banked_graphics'}
