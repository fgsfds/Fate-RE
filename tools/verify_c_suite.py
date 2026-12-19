"""Verify every reconstructed C span and emit an auditable coverage inventory."""
import argparse
import hashlib
import json
from pathlib import Path
from verify_c_leaf import SAVE_FIELD_LAYOUT, SAVE_BYTE_LAYOUT, SAVE_IO_ROUTINES, SAVE_DYNAMIC_LAYOUT, COMPILER_CONTEXT_OBJECTS, COMPILER_CONTEXT_PHASES
from functools import lru_cache
from verification_diagnostics import code_mismatch
from restoration_registry import switch_groups
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from match_objects import read_object
from verify_c_leaf import (LEAVES, EMPTY_GAME_HOOKS, DISABLED_MENU_HOOKS, DATA_OFFSETS,
                           GROUSCAN_SHADE_SHARED_LEAVES,
                           MAP_ARROW_SHARED_LEAVES,
                           MAP_SPRITE_SHARED_LEAVES,
                           CLIPPOLY_OPPOSITE_SHARED_LEAVES,
                           CLIPPOLY_TOP_SHARED_LEAVES,
                           AUTOMAP_ALIGNMENT_REUSED_LEAVES,
                           AUTOMAP_SPRITE_MATERIAL_REUSED_LEAVES,
                           AUTOMAP_REUSED_LEAVES,
                           CODE_OFFSETS, FUNCTION_ADDRESSES,
                           SPRITE_PATH_BOARDS, WALLSCAN_SHARED_C, WALLSCAN_SHARED_C_SUBSLICES,
                           verify_leaf_relocations)
from leaf_batch import production_binder

OBJECT_NAMES = {'__InitRtns': 'crtinit', '__FiniRtns': 'crtfinal', 'free_': 'dosfree', 'processreservedmessage_': 'netinitc', 'getpacket_head_': 'netinitc', 'getpacket_tail_': 'netinitc', 'sendpacket_': 'sendpack', 'netsend_': 'netsend', 'update_gameplay_head_': 'gamup', 'update_gameplay_tail_': 'gamup', 'draw_status_panel_': 'statpan', 'checksum_gameplay_state_': 'gamesum', 'process_gameplay_frame_': 'procfram', 'update_menu_selection_': 'menusel', 'dispatch_actor_update_': 'actdisp', 'update_actor_common_': 'actcomm', 'activate_crush_sector_': 'crushact', 'deletesprite_': 'sprlists', 'loadtables_': 'loadtabl', 'changespritesect_': 'sprchang', 'changespritestat_': 'sprchang', 'animation_prestep_': 'prestep', 'audio_volume_': 'avol', 'move_listed_sprite_': 'movelist', 'actor_angle_normalize_mode_two_three_': 'actcomm', 'actor_angle_normalize_mode_one_three_': 'actcomm', 'actor_angle_normalize_mode_one_six_': 'actcomm', 'netuninitconnection_': 'netuninc', 'convalloc32_': 'convallo', 'uninstallbicomhandlers_': 'uninstbc', 'add_listed_sprite_': 'add', 'insertsprite_': 'insert', 'spawn_template_sprite_': 'spawn', 'getpalookup_': 'pallook', 'netinitconnection_': 'netinitc', 'lookup_type_index_': 'reclook', 'transmaskvline_': 'transcol', 'lookup_record_value_': 'reclook', 'stereoinit_': 'stereo', 'stereoblit_': 'stereo', 'remove_listed_sprite_': 'reclook', 'clippoly4_': 'clippoly', 'clipinsideboxline_': 'clipline', 'clipinsidebox_': 'clbox',
                'animateoffs_': 'animate', 'getmousevalues_': 'mouse', 'initialize_mouse_': 'mouse',
                'spritewallfront_': 'sprfront', 'updatesector_': 'updsect',
                'alignceilslope_': 'slopes', 'alignflorslope_': 'slopes',
                'allocatepermanenttile_': 'alloctil', 'allocache_': 'allocach',
                'initcache_': 'initcach', 'kfilelength_': 'kfilelen',
                'plotpixel_': 'pixels', 'getpixel_': 'pixels', 'clear2dscreen_': 'editor16',
                'drawline256_': 'editor16', 'drawline16_': 'editor16',
                'qsetmode640350_': 'editor16', 'qsetmode640480_': 'editor16',
                'draw2dgrid_': 'editor16', 'uninitgroupfile_': 'uninitgr',
                'kopen4load_': 'kopen4', 'initgroupfile_': 'initgr', 'reportandexit_': 'report'}
OBJECT_NAMES.update({
    'prepare_planar_write_': 'planwr',
    'write_plane_tail_mask_': 'planpt',
    'write_vga_palette_': 'vgapal',
    'actor_common_mode_two_four_1735b_': 'actcomm',
    'actor_common_mode_one_four_1860e_': 'actcomm',
})
OBJECT_NAMES.update(dict.fromkeys((
    'audio_start_control_stores_',
    'audio_start_selector_stores_',
    'audio_stop_control_stores_',
    'audio_stop_selector_stores_',
), 'astopcs'))
OBJECT_NAMES['transmaskvline2_'] = 'transcol'
OBJECT_NAMES['audio_start_control_stores_'] = 'astartc'
# The cache/archive spans are checked from their jointly compiled prefix.
OBJECT_NAMES.update({'ceilspritescan_': 'ceilspr',
 'ceilspritehline_': 'ceilspr',
 'advance_sequences_': 'advance',
 'addclipline_': 'clipadd',
 'installbicomhandlers_': 'instbico',
 'append_sprite_event_': 'event',
 'comhandler_': 'comhandl',
 'simulateint_': 'simint',
 'activate_initial_crushers_': 'crdisp',
 'find_crush_sector_': 'crdisp',
 'loop_finish_': 'presgrp',
 'getanimationgoal_': 'anim',
 'setanimation_': 'anim',
 'dispatch_ticks_': 'presgrp',
 'dispatch_period_': 'presgrp',
 'dispatch_menu_': 'dispatch',
 'main_step_d_': 'dispatch',
 'game_loop_': 'frameprf',
 'is_crush_sector_': 'crushchk',
 'clear_crush_bank_': 'crushclr',
 'init_object_sequences_': 'initseq',
 'main_load_selection_': 'frameprf',
 'main_run_': 'frameprf',
 'main_': 'startgrp',
 'main_prepare_callback_': 'startgrp',
 'dispatch_prepare_': 'presgrp',
 'dispatch_poll_': 'presgrp',
 'setinterpolation_': 'interp',
 'stopinterpolation_': 'interp',
 'updateinterpolations_': 'interp',
 'dointerpolations_': 'intdraw',
 'restoreinterpolations_': 'intrest',
 'doanimations_': 'animstep',
 'presentation_reset_': 'presinp',
 'presentation_input_': 'presinp'})
from verify_cache_prefix import PUBLICS as CACHE_PUBLICS
from verify_cache_unit import verify as verify_cache_unit
from verify_network_defaults import verify as verify_network_defaults
OBJECT_NAMES.update({symbol: 'cacheunt' for symbol, _ in CACHE_PUBLICS})

AUDIO_LEVELS = ('get_audio_level_a_', 'set_audio_level_a_',
                'get_audio_level_b_', 'set_audio_level_b_')
PALETTE_ADJUST = ('adjust_palette_red_', 'adjust_palette_blue_', 'adjust_palette_green_',
                  'reset_palette_color_scales_')
PALETTE_FADE = ('capture_fade_palette_', 'scale_fade_palette_', 'palette_is_dimmed_',
                'start_fade_out_', 'palette_fade_out_entry_', 'start_fade_in_',
                'palette_fade_in_entry_', 'run_palette_fade_', 'reset_palette_fade_')
FRAME_TIMING = ('reset_frame_timing_', 'print_frame_rate_')
HELP_PAGES = ('run_help_page_menu_', 'run_first_help_pages_', 'run_second_help_pages_',
              'run_help_submenu_')
RASTER_SETUP = (
    'setuptvlineasm_',
    'setupvlineasm_',
    'setupmvlineasm_',
    'fixtransluscence_',
    'setpalookupaddress_',
    'setvlinebpl_',
    'setuptvlineasm2_',
    'setup_sprite_horizontal_masked_',
    'msethlineshift_',
    'tsethlineshift_',
    'setup_sprite_horizontal_unrolled_',
)
SOUND_STOP = ('stop_sound_', 'stop_sprite_sound_')
VIDEO_SETTINGS_HELP = ('print_video_settings_help_',)
VIDEO_TEXT = ('print_video_text_', 'print_video_text_at_', 'initialize_video_console_')
PLAYER_DISTANCE = ('player_within_512_xy_', 'player_within_4096_xy_')
TEXT_ARCHIVE = ('open_text_archive_', 'close_text_archive_', 'select_item_')
CONFIG_REMOVERS = ('remove_configuration_key_', 'remove_configuration_section_')
DOS_MEMORY = ('allocate_dos_memory_', 'free_video_dos_memory_')
RUNTIME_HELPERS = ('graphics_stack_limit_', 'labs_', 'min_', 'tell_')
RANDOM_NUMBER = ('initrandnext_', 'rand_', 'srand_')
ERROR_SETTERS = ('set_permission_denied_', 'set_errno_', 'set_bad_address_',
                 'set_runtime_error_', 'bad_file_descriptor_')
GRAPHICS_DEVICE = ('initialize_graphics_device_', 'shutdown_graphics_device_',
                   'begin_graphics_device_', 'end_graphics_device_')
GRAPHICS_STATE = (
    'set_absolute_graphics_pair_',
    'set_nonzero_graphics_pair_',
    'set_graphics_word_a5_',
    'set_graphics_word_ab_',
    'set_graphics_pair_ad_',
    'get_drawing_color_',
    'set_drawing_color_',
    'replace_drawing_color_',
    'get_background_color_',
)
MENU_STATE = ('get_audio_flag_a_', 'get_audio_flag_b_', 'reset_menu_animation_clock_',
              'video_mode_name_')
CRUSHER_SAVE = ('write_crusher_state_', 'read_crusher_state_', 'is_first_player_sprite_')
MENU_ENTRIES = ('initialize_demo_menu_', 'initialize_difficulty_menu_', 'initialize_audio_menu_',
                'initialize_control_limits_menu_', 'initialize_help_menus_',
                'initialize_mouse_menus_', 'initialize_key_menu_', 'reset_key_bindings_')
OBJECT_NAMES.update({symbol: 'audlevel' for symbol in AUDIO_LEVELS})
OBJECT_NAMES.update({symbol: 'paladj' for symbol in PALETTE_ADJUST})
OBJECT_NAMES.update({symbol: 'palfade' for symbol in PALETTE_FADE})
OBJECT_NAMES['tolower_'] = 'asciilow'
OBJECT_NAMES.update({'float_positive_zero_': 'fltedge', 'float_largest_finite_': 'fltedge'})
OBJECT_NAMES.update({symbol: 'frmtime' for symbol in FRAME_TIMING})
OBJECT_NAMES.update({symbol: 'helppage' for symbol in HELP_PAGES})
OBJECT_NAMES.update({symbol: 'lvlstub' for symbol in EMPTY_GAME_HOOKS})
OBJECT_NAMES.update({symbol: 'menuhook' for symbol in DISABLED_MENU_HOOKS})
OBJECT_NAMES.update({symbol: 'raspatch' for symbol in RASTER_SETUP})
OBJECT_NAMES.update({'deletespritesect_': 'sprlists', 'deletespritestat_': 'sprlists'})
OBJECT_NAMES['initspritelists_'] = 'initspr'
OBJECT_NAMES['wait_vertical_retrace_'] = 'waitret'
OBJECT_NAMES.update({'nsqrt_': 'nsqrt', 'uninitmultiplayers_': 'netstop'})
SPRITE_INSERTION = ('insertsprite_', 'insertspritesect_', 'insertspritestat_')
OBJECT_NAMES.update({symbol: 'insert' for symbol in SPRITE_INSERTION})
SPRITE_COLUMN_SETUP = ('setupspritevline_', 'msetupspritevline_', 'tsetupspritevline_')
OBJECT_NAMES.update({symbol: 'sprsetup' for symbol in SPRITE_COLUMN_SETUP})
OBJECT_NAMES['setup_sprite_horizontal_reverse_'] = 'revspan'
OBJECT_NAMES['fputc_'] = 'rtfputc'
OBJECT_NAMES['sectorofwall_'] = 'sectwall'
OBJECT_NAMES['rebuild_view_angle_table_'] = 'viewang'
OBJECT_NAMES['setview_'] = 'setview'
OBJECT_NAMES['setaspect_'] = 'setview'
OBJECT_NAMES['initksqrt_'] = 'sqrtinit'
# pushmove ownership is registered through body/setup sections below.
OBJECT_NAMES['copytilepiece_'] = 'tilecopy'
OBJECT_NAMES['preparemirror_'] = 'prepmir'
OBJECT_NAMES['load_art_files_'] = 'loadart'
OBJECT_NAMES['run_key_binding_menu_'] = 'keybind'
ENV_COPY_ENTRIES = (
    'env_scan_strings_',
    'env_allocate_and_copy_',
    'env_finish_vector_',
    'env_free_strings_',
    'env_restore_registers_',
)
OBJECT_NAMES.update(dict.fromkeys(ENV_COPY_ENTRIES, 'envcopy'))
OBJECT_NAMES['wallmost_'] = 'wallmost'
OBJECT_NAMES['wallmost_flat_height_'] = 'wallmost'
OBJECT_NAMES['wallmost_floor_height_'] = 'wallmost'
OBJECT_NAMES['wallmost_slope_geometry_'] = 'wallmost'
OBJECT_NAMES['wallmost_slope_length_'] = 'wallmost'
OBJECT_NAMES['wallmost_left_ray_'] = 'wallmost'
OBJECT_NAMES['wallmost_slope_coefficient_'] = 'wallmost'
OBJECT_NAMES['wallmost_left_height_'] = 'wallset'
OBJECT_NAMES['wallmost_right_ray_'] = 'wallset'
OBJECT_NAMES['wallmost_right_height_'] = 'wallset'
OBJECT_NAMES['wallmost_clip_flags_'] = 'wallset'
OBJECT_NAMES['wallmost_fill_clipped_'] = 'wallclip'
OBJECT_NAMES['wallmost_check_bottom_'] = 'wallclip'
OBJECT_NAMES['wallmost_clip_top_'] = 'wallclip'
OBJECT_NAMES['wallmost_fill_top_'] = 'wallclip'
OBJECT_NAMES['wallmost_clip_bottom_'] = 'wallclip'
OBJECT_NAMES['wallmost_fill_bottom_'] = 'wallclip'
OBJECT_NAMES['wallmost_interpolate_'] = 'wallclip'
OBJECT_NAMES['wallmost_read_flags_'] = 'wallclip'
OBJECT_NAMES['wallmost_restore_'] = 'wallclip'
OBJECT_NAMES['owallmost_'] = 'owallmst'
OBJECT_NAMES['owallmost_fill_clipped_'] = 'owallmst'
OBJECT_NAMES['owallmost_check_bottom_'] = 'owallmst'
OBJECT_NAMES['owallmost_clip_top_'] = 'owallmst'
OBJECT_NAMES['owallmost_fill_top_'] = 'owallmst'
OBJECT_NAMES['owallmost_clip_bottom_'] = 'owallmst'
OBJECT_NAMES['owallmost_fill_bottom_'] = 'owallmst'
OBJECT_NAMES['owallmost_interpolate_'] = 'owallmst'
OBJECT_NAMES['owallmost_return_'] = 'owallmst'
OBJECT_NAMES['ceilscan_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_check_height_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_animate_tile_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_require_tile_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_touch_tile_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_flat_axes_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_wall_axes_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_wall_length_'] = 'ceilentr'
OBJECT_NAMES['ceilscan_project_axes_'] = 'ceilentr'
OBJECT_NAMES['grouscan_wall_vector_'] = 'grougeom'
OBJECT_NAMES['grouscan_wall_length_'] = 'grougeom'
OBJECT_NAMES['grouscan_inverse_length_'] = 'grougeom'
OBJECT_NAMES['grouscan_scale_wall_vector_'] = 'grougeom'
OBJECT_NAMES['grouscan_'] = 'grouentr'
OBJECT_NAMES['grouscan_select_floor_'] = 'grouentr'
OBJECT_NAMES['grouscan_select_tile_'] = 'grouentr'
OBJECT_NAMES['grouscan_require_tile_'] = 'grouentr'
OBJECT_NAMES['grouscan_touch_tile_'] = 'grouentr'
OBJECT_NAMES['florscan_'] = 'florentr'
OBJECT_NAMES['florscan_check_height_'] = 'florentr'
OBJECT_NAMES['florscan_touch_tile_'] = 'florentr'
OBJECT_NAMES['florscan_load_tile_'] = 'florentr'
OBJECT_NAMES['florscan_set_visibility_'] = 'florentr'
OBJECT_NAMES['florscan_flat_axes_'] = 'florentr'
OBJECT_NAMES['florscan_wall_axes_'] = 'florentr'
OBJECT_NAMES['florscan_wall_length_'] = 'florentr'
OBJECT_NAMES['florscan_project_axes_'] = 'florentr'
OBJECT_NAMES['florscan_texture_'] = 'flortail'
OBJECT_NAMES['florscan_flip_x_'] = 'flortail'
OBJECT_NAMES['florscan_flip_y_'] = 'flortail'
OBJECT_NAMES['florscan_begin_spans_'] = 'flortail'
OBJECT_NAMES['florscan_scan_column_'] = 'flortail'
OBJECT_NAMES['florscan_empty_column_'] = 'flortail'
OBJECT_NAMES['florscan_test_column_'] = 'flortail'
OBJECT_NAMES['florscan_finish_spans_'] = 'flortail'
OBJECT_NAMES['ceilscan_texture_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_flip_x_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_flip_y_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_begin_spans_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_scan_column_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_empty_column_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_test_column_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_finish_spans_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_run_timer_'] = 'ceiltail'
OBJECT_NAMES['ceilscan_restore_stack_'] = 'ceiltail'
OBJECT_NAMES['hline_'] = 'hline'
OBJECT_NAMES['hline_planar_'] = 'hline'
OBJECT_NAMES['hline_next_plane_'] = 'hline'
OBJECT_NAMES['clearview_'] = 'clrview'
OBJECT_NAMES['clearview_stereo_row_'] = 'clrview'
OBJECT_NAMES['clearview_check_stereo_row_'] = 'clrview'
OBJECT_NAMES['clearview_check_planar_'] = 'clrview'
OBJECT_NAMES['clearview_linear_'] = 'clrview'
OBJECT_NAMES['clearview_service_timer_'] = 'clrview'
OBJECT_NAMES['clearallviews_'] = 'clrviews'
PAN_ENTRIES = (
    'update_sector_panning_',
    'pan_prepare_sector_',
    'pan_floor_cases_',
    'pan_ceiling_cases_',
    'pan_advance_',
    'pan_ceiling_y_normal_',
)
OBJECT_NAMES.update(dict.fromkeys(PAN_ENTRIES, 'sectpan'))
ROUTE_BOUNDS_ENTRIES = (
    'route_find_actor_sprite_',
    'route_read_bounds_',
    'route_check_bounds_index_',
)
ROUTE_CROSSING_ENTRIES = ('route_read_zone_route_', 'route_cross_zone_')
ROUTE_PATH_ENTRIES = (
    'route_move_to_zone_exit_',
    'route_choose_actor_target_',
    'route_select_target_tail_',
)
OBJECT_NAMES.update(dict.fromkeys(ROUTE_BOUNDS_ENTRIES + ROUTE_CROSSING_ENTRIES + ROUTE_PATH_ENTRIES, 'routesec'))
OBJECT_NAMES['clearallviews_fill_dwords_'] = 'clrviews'
OBJECT_NAMES['clearallviews_dispatch_backend_'] = 'clrviews'
OBJECT_NAMES['clearallviews_vga_planes_'] = 'clrviews'
OBJECT_NAMES['clearallviews_paged_display_'] = 'clrviews'
OBJECT_NAMES['clearallviews_linear_frame_'] = 'clrviews'
OBJECT_NAMES['clearallviews_port_3cd_banks_'] = 'clrviews'
OBJECT_NAMES['clearallviews_graphics_controller_banks_'] = 'clrviews'
OBJECT_NAMES['clearallviews_crtc_banks_'] = 'clrviews'
OBJECT_NAMES['clearallviews_service_timer_'] = 'clrviews'
OBJECT_NAMES['prepwall_'] = 'prepwall'
OBJECT_NAMES['prepwall_more_columns_'] = 'prepwall'
OBJECT_NAMES['prepwall_last_pair_'] = 'prepwall'
OBJECT_NAMES['prepwall_last_column_'] = 'prepwall'
OBJECT_NAMES['transmaskwallscan_'] = 'transwal'
OBJECT_NAMES['completemirror_'] = 'cmpmir'
OBJECT_NAMES['allocate_stream_'] = 'alstream'
OBJECT_NAMES['init_fpu_callbacks_'] = 'spnfpu'
OBJECT_NAMES['check_fpu_callbacks_'] = 'spnfpu'
OBJECT_NAMES['wallfront_geometry_'] = 'walfrnt'
OBJECT_NAMES['wallfront_'] = 'walfrnt'
OBJECT_NAMES['cansee_'] = 'vizporta'
OBJECT_NAMES['draw_ega_text_'] = 'egatext'
OBJECT_NAMES['draw_screen_text_'] = 'scrntxt'
OBJECT_NAMES['rotatesprite_'] = 'rotspr'
OBJECT_NAMES['makepalookup_'] = 'palookmk'
OBJECT_NAMES['getclosestcol_'] = 'closestc'
OBJECT_NAMES['initialize_color_lookup_'] = 'palinit'
OBJECT_NAMES['setxmode_'] = 'setxmode'
OBJECT_NAMES['set_vga_vertical_timing_'] = 'vgavtime'
OBJECT_NAMES['loadtile_'] = 'loadtile'
OBJECT_NAMES['setviewtotile_'] = 'viewtile'
OBJECT_NAMES['setviewback_'] = 'viewback'
OBJECT_NAMES['crt_argument_noop_'] = 'crtnop'
OBJECT_NAMES['timer_vector_noop_'] = 'tvnoop'
OBJECT_NAMES['audio_helper_region_end_'] = 'tvnoop'
OBJECT_NAMES['DISCARD_STACK_CHECK_ARGUMENT'] = 'discstk'
OBJECT_NAMES.update({symbol: 'gfxstep' for symbol in (
    'step_up_80_', 'step_down_80_', 'step_up_40_', 'step_down_40_',
)})
OBJECT_NAMES.update({symbol: 'gfxbyte' for symbol in (
    'step_byte_up_320_', 'step_byte_down_320_', 'step_byte_left_',
    'step_byte_right_', 'step_byte_up_100_', 'step_byte_down_100_',
)})
OBJECT_NAMES['getzsofslope_'] = 'slopepr'
OBJECT_NAMES['setbrightness_'] = 'setbrigh'
OBJECT_NAMES['rintersect_'] = 'rinterc'
OBJECT_NAMES['apply_projectile_hit_'] = 'prjhit'
OBJECT_NAMES['move_actor_'] = 'actmove'
OBJECT_NAMES['update_proximity_sprites_'] = 'proxupd'
OBJECT_NAMES['update_sprite_sequence_state_'] = 'sprseq'
OBJECT_NAMES['spawn_counted_player_effect_'] = 'peffspn'
OBJECT_NAMES['check_teleport_terminals_'] = 'telterm'
OBJECT_NAMES['update_board_7_script_'] = 'board7'
OBJECT_NAMES['update_board_5_script_'] = 'board5'
OBJECT_NAMES['save_build_map_'] = 'savemap'
OBJECT_NAMES['load_build_map_'] = 'loadmap'
OBJECT_NAMES['edit_save_slot_name_'] = 'savename'
OBJECT_NAMES['run_menu_loop_'] = 'menuloop'
OBJECT_NAMES['run_save_game_menu_'] = 'savmenu'
OBJECT_NAMES['run_load_game_menu_'] = 'loadmenu'
OBJECT_NAMES['getceilzofslope_'] = 'slphgt'
OBJECT_NAMES['getflorzofslope_'] = 'slphgt'
OBJECT_NAMES['lintersect_'] = 'linterc'
OBJECT_NAMES['shutdown_video_engine_'] = 'vidshut'
OBJECT_NAMES['readpixel16_'] = 'readpix'
OBJECT_NAMES['squarerotatetile_'] = 'tilerot'
OBJECT_NAMES['rotatepoint_'] = 'rotpoint'
OBJECT_NAMES['nextsectorneighborz_'] = 'neighz'
OBJECT_NAMES['keepaway_'] = 'keepaway'
OBJECT_NAMES['bunchfront_'] = 'bfront'
OBJECT_NAMES['dragpoint_'] = 'dragpt'
OBJECT_NAMES['load_audio_driver_image_'] = 'hmiimage'
OBJECT_NAMES['audio_driver_shutdown_'] = 'hmibuf'
OBJECT_NAMES['allocate_audio_buffer_'] = 'hmibuf'
OBJECT_NAMES['allocate_dpmi_audio_buffer_'] = 'hmidpmi'
OBJECT_NAMES['release_dpmi_audio_buffer_'] = 'hmidpmi'
OBJECT_NAMES['draw_menu_frame_'] = 'mnuframe'
OBJECT_NAMES['draw_menu_text_'] = 'menutext'
OBJECT_NAMES['audio_driver_init_'] = 'drvinit'
OBJECT_NAMES['initialize_audio_backend_'] = 'hmilock'
OBJECT_NAMES['shutdown_audio_backend_'] = 'hmilock'
HMI_SCAN_ROUTINES = (
    'load_detector_command_table_',
    'find_working_audio_driver_',
    'find_next_working_audio_driver_',
    'detect_audio_driver_',
)
OBJECT_NAMES.update(dict.fromkeys(HMI_SCAN_ROUTINES, 'hmiscan'))
OBJECT_NAMES['unload_audio_driver_image_'] = 'hmiimage'
OBJECT_NAMES['draw_menu_selection_marker_'] = 'mkrdraw'
HMINDET_ROUTINES = (
    'audio_detection_noop_',
    'open_audio_detector_',
    'close_audio_detector_',
    'query_detected_audio_parameters_',
    'apply_detected_audio_parameters_',
    'audio_detection_end_',
    'audio_detection_lookup_start_',
    'lookup_audio_detector_value_',
    'audio_detection_lookup_end_',
)
OBJECT_NAMES.update(dict.fromkeys(HMINDET_ROUTINES, 'hmindet'))
HMIWORK_ROUTINES = (
    'allocate_driver_workspace_',
    'release_driver_workspace_',
    'set_workspace_allocate_hook_',
    'set_workspace_release_hook_',
)
OBJECT_NAMES.update(dict.fromkeys(HMIWORK_ROUTINES, 'hmiwork'))
HMICTRL_ROUTINES = (
    'audio_init_noop_',
    'audio_system_init_',
    'audio_system_shutdown_',
    'audio_noop_61816_',
    'audio_noop_6182b_',
    'audio_empty_range_stub_657ed_',
    'audio_empty_range_stub_65ee6_',
    'audio_empty_range_stub_65efb_',
    'audio_empty_range_stub_661b8_',
    'audio_empty_range_stub_661cd_',
    'audio_empty_range_stub_662cc_',
    'audio_empty_range_stub_662e1_',
    'query_driver_interface_',
    'audio_dispatch_noop_',
)
OBJECT_NAMES.update(dict.fromkeys(HMICTRL_ROUTINES, 'hmictrl'))
HMIMARK_ROUTINES = (
    'audio_empty_range_stub_64cfc_',
    'audio_backend_region_start_',
    'audio_empty_range_stub_66b74_',
    'audio_empty_range_stub_67005_',
    'audio_input_region_start_',
    'audio_input_region_end_',
    'audio_output_region_start_',
    'audio_output_region_end_',
)
OBJECT_NAMES.update(dict.fromkeys(HMIMARK_ROUTINES, 'hmimark'))
AUDIO_SAMPLE_ROUTINES = tuple(
    symbol for symbol, (offset, _) in sorted(LEAVES.items(), key=lambda item: item[1][0])
    if 0x876d6 <= offset < 0x88097 and symbol != "close_"
)
OBJECT_NAMES.update(dict.fromkeys(AUDIO_SAMPLE_ROUTINES, 'audctrl'))
OBJECT_NAMES['int386x_'] = OBJECT_NAMES['int386_'] = 'dosint'
from pcm_byte_layout import OWNERS as PCM_INPUT_OWNERS, SECTIONS as PCM_BYTE_SECTIONS
PCM_INPUT = tuple(PCM_INPUT_OWNERS)
OBJECT_NAMES.update({symbol: ('pcmbfld' if public not in PCM_INPUT_OWNERS else 'pcminput')
                     for symbol,(public,_,_,_) in PCM_BYTE_SECTIONS.items()})
OBJECT_NAMES['output_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_unsigned_16_'] = 'pcmaudio'
OBJECT_NAMES['output_stereo_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_stereo_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_stereo_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_stereo_unsigned_16_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_mono_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_mono_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_mono_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_mono_unsigned_16_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_stereo_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_stereo_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_stereo_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_swapped_stereo_unsigned_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_mono_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_mono_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_mono_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_mono_unsigned_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_stereo_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_stereo_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_stereo_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_stereo_unsigned_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_mono_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_mono_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_mono_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_mono_unsigned_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_stereo_signed_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_stereo_signed_16_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_stereo_unsigned_8_'] = 'pcmaudio'
OBJECT_NAMES['output_clipped_swapped_stereo_unsigned_16_'] = 'pcmaudio'
TRANSLUCENCY_MODES = ('settransnormal_', 'settransreverse_')
OBJECT_NAMES.update({symbol: 'transmod' for symbol in TRANSLUCENCY_MODES})
OBJECT_NAMES.update({symbol: 'sndstop' for symbol in SOUND_STOP})
OBJECT_NAMES.update({'trigger_crusher_on_entry_': 'crdisp', 'register_pan_sector_': 'panreg'})
OBJECT_NAMES.update({'menu_glyph_tile_': 'menugly',
                     'refresh_inventory_': 'pickup', 'load_palette_tables_': 'loadpal',
                     'set_vesa_dac_width_': 'dacwidth',
                     'faketimerhandler_': 'faketick',
                     'snapshot_input_': 'inpsnap', 'getoutputcirclesize_': 'outqueue',
                     'copy_configuration_value_': 'cfgcopy', 'broadcast_network_ready_': 'netready',
                     'write_configuration_boolean_': 'cfgbool'})
OBJECT_NAMES.update({symbol: 'vidtext' for symbol in VIDEO_TEXT})
OBJECT_NAMES['prompt_video_settings_'] = 'prvset'
OBJECT_NAMES.update({symbol: 'itemsel' for symbol in TEXT_ARCHIVE})
OBJECT_NAMES.update({symbol: 'cfgrem' for symbol in CONFIG_REMOVERS})
OBJECT_NAMES.update({symbol: 'plyrdist' for symbol in PLAYER_DISTANCE})
CD_REQUESTS = ('prepare_cd_request_buffers_', 'send_cd_driver_request_', 'request_cd_device_status_',
               'request_cd_device_control_', 'request_cd_disk_info_', 'read_cd_track_start_')
CD_PLAYBACK = ('stop_cd_driver_playback_', 'resume_cd_driver_playback_')
CD_TRACK_NAVIGATION = ('next_cd_track_', 'previous_cd_track_')
OBJECT_NAMES.update({symbol: 'cdcmds' for symbol in CD_REQUESTS})
OBJECT_NAMES.update({symbol: 'cdplay' for symbol in CD_PLAYBACK})
OBJECT_NAMES.update({symbol: 'cdskip' for symbol in CD_TRACK_NAVIGATION})
OBJECT_NAMES['read_cd_track_info_'] = 'cdinfo'
OBJECT_NAMES.update({'simulate_real_mode_interrupt_': 'rmsim', 'initialize_cd_audio_': 'cdinit'})
OBJECT_NAMES['dpmi_real_mode_interrupt_'] = 'dpmirm'
OBJECT_NAMES['dpmi_real_mode_far_call_'] = 'dpmifar'
OBJECT_NAMES.update({'detect_cd_drives_': 'cddetect', 'run_exit_callbacks_': 'exitcb',
                     'spawn_float_sprite_': 'floatnew', 'shutdown_game_audio_': 'audshut',
                     'sound_sample_done_': 'audshut'})
OBJECT_NAMES['move_sprite_'] = 'mvspr'
OBJECT_NAMES['update_float_sprites_'] = 'floupd'
OBJECT_NAMES.update({symbol: 'dosmem' for symbol in DOS_MEMORY})
OBJECT_NAMES.update({symbol: 'rtleaf' for symbol in RUNTIME_HELPERS})
OBJECT_NAMES.update({symbol: 'randcrt' for symbol in RANDOM_NUMBER})
OBJECT_NAMES.update({symbol: 'errno' for symbol in ERROR_SETTERS})
OBJECT_NAMES.update({symbol: 'gfxstate' for symbol in GRAPHICS_STATE})
OBJECT_NAMES.update({symbol: 'gfxdev' for symbol in GRAPHICS_DEVICE})
OBJECT_NAMES.update({'print_runtime_message_': 'rtprint', 'flatten_sprite_': 'flatsp',
                     'crush_sprite_': 'flatsp',
                     'open_configuration_': 'cfgopen'})
OBJECT_NAMES.update({symbol: 'vidhelp' for symbol in VIDEO_SETTINGS_HELP})
OBJECT_NAMES.update({'setsprite_': 'sprpos',
                     'report_game_error_': 'gamerr',
                     'check_crushed_player_': 'crushply',
                     'audio_source_attenuation_': 'audatten',
                     'audio_pan_': 'audiopan', 'audio_sprite_pan_': 'audiopan'})
OBJECT_NAMES['initialize_sound_slots_'] = 'sndinit'
OBJECT_NAMES['register_exit_callback_'] = 'exitreg'
OBJECT_NAMES['initialize_game_audio_'] = 'audinit'
OBJECT_NAMES.update({symbol: 'state' for symbol in MENU_STATE})
OBJECT_NAMES.update({symbol: 'crushio' for symbol in CRUSHER_SAVE})
OBJECT_NAMES.update({symbol: 'menuinit' for symbol in MENU_ENTRIES})
OBJECT_NAMES['initialize_board_sprite_state_'] = 'boardvp'
OBJECT_NAMES['append_configuration_integer_'] = 'cfgins'
OBJECT_NAMES['load_sound_archive_'] = 'sndindex'
OBJECT_NAMES['initialize_game_subsystems_'] = 'gameinit'
OBJECT_NAMES['initialize_ripple_tables_'] = 'ripinit'
OBJECT_NAMES['adjust_status_value_'] = 'statadj'
OBJECT_NAMES['adjust_player_status_'] = 'adjpstat'
OBJECT_NAMES['parse_configuration_integer_'] = 'cfgparse'
OBJECT_NAMES['replace_configuration_value_'] = 'cfgnumb'
OBJECT_NAMES['load_video_settings_'] = 'vidload'
OBJECT_NAMES['write_configuration_value_'] = 'cfgvalue'
OBJECT_NAMES['append_configuration_section_'] = 'cfgapnd'
OBJECT_NAMES['run_mouse_sensitivity_menu_'] = 'mousesen'
OBJECT_NAMES['run_mouse_button_menu_'] = 'mousebtn'
OBJECT_NAMES['run_control_limits_menu_'] = 'ctlmenu'
OBJECT_NAMES['dispatch_hit_event_'] = 'hitdisp'
OBJECT_NAMES['check_crushed_sprites_'] = 'crushspr'
OBJECT_NAMES['play_crusher_sound_'] = 'crushsnd'
OBJECT_NAMES['trigger_tagged_crushers_'] = 'crushtag'
OBJECT_NAMES['advance_menu_animation_'] = 'menuanim'
OBJECT_NAMES['select_vesa_draw_page_'] = 'vesapage'
OBJECT_NAMES['update_level_effects_'] = 'crushupd'
OBJECT_NAMES['cache_menu_tiles_'] = 'ctile'
OBJECT_NAMES['draw_weapon_overlay_'] = 'weapover'
OBJECT_NAMES['teleport_sprite_'] = 'telepspr'
OBJECT_NAMES['restore_board_actor_sprites_'] = 'boardact'
OBJECT_NAMES['update_projectiles_'] = 'projup'
OBJECT_NAMES['apply_sprite_blast_'] = 'blast'
OBJECT_NAMES['build_palette_fade_tables_'] = 'fadetab'
OBJECT_NAMES['update_palette_fade_'] = 'fadeupd'
OBJECT_NAMES['run_recorded_session_'] = 'playrec'
OBJECT_NAMES['synchronize_network_players_'] = 'netrsync'
OBJECT_NAMES['rotate_network_lead_player_'] = 'netlead'
OBJECT_NAMES['finalize_board_state_'] = 'boardfin'
OBJECT_NAMES['initialize_board_entry_'] = 'boardent'
OBJECT_NAMES['board_entry_palette_1_'] = 'boardent'
OBJECT_NAMES['board_entry_palette_2_'] = 'boardent'
OBJECT_NAMES['board_entry_palette_3_'] = 'boardent'
OBJECT_NAMES['board_entry_palette_4_'] = 'boardent'
OBJECT_NAMES['board_entry_palette_5_'] = 'boardent'
OBJECT_NAMES['board_entry_palette_6_'] = 'boardent'
OBJECT_NAMES['board_entry_palette_7_'] = 'boardent'
OBJECT_NAMES['board_entry_default_palette_'] = 'boardent'
OBJECT_NAMES['find_spawn_position_'] = 'spawnpos'
OBJECT_NAMES['resolve_teleport_destination_'] = 'telepdst'
OBJECT_NAMES['sectors_share_portal_'] = 'sectport'
OBJECT_NAMES['draw_status_banner_'] = 'statusbn'
OBJECT_NAMES['draw_small_tile_text_'] = 'menutext'
OBJECT_NAMES['preload_game_tiles_'] = 'pretiles'
OBJECT_NAMES['confirm_menu_action_'] = 'cfmact'
OBJECT_NAMES['confirm_reset_key_bindings_'] = 'cfmreset'
OBJECT_NAMES['run_mouse_settings_'] = 'mouseset'
OBJECT_NAMES['run_keyboard_settings_'] = 'keyset'
OBJECT_NAMES['validate_key_binding_'] = 'keyvalid'
OBJECT_NAMES['initialize_game_menus_'] = 'gamemenu'
CONFIG_READERS = ('read_configuration_boolean_', 'read_configuration_integer_',
                  'read_configuration_string_')
OBJECT_NAMES.update({symbol: 'cfgread' for symbol in CONFIG_READERS})
OBJECT_NAMES.update({'read_audio_configuration_': 'audiocfg',
                     'parse_hex_digits_': 'hexdigit', 'parse_hexadecimal_': 'hexparse'})
TEXT_VIDEO = ('trim_and_uppercase_', 'restore_text_video_mode_', 'reset_vesa_state_')
OBJECT_NAMES.update({symbol: 'textvid' for symbol in TEXT_VIDEO})
OBJECT_NAMES.update({'find_configuration_key_': 'cfgkey', 'read_configuration_line_': 'cfgkey',
                     'append_configuration_value_': 'cfgkey',
                     'close_configuration_': 'cfgclose'})
GAME_CONFIG = ('load_game_configuration_', 'save_game_configuration_')
SAVE_PREVIEW = ('draw_save_slot_preview_', 'write_save_slot_preview_')
OBJECT_NAMES.update({symbol: 'gamecfg' for symbol in GAME_CONFIG})
OBJECT_NAMES.update({symbol: 'preview' for symbol in SAVE_PREVIEW})
OBJECT_NAMES['read_save_slot_preview_'] = 'readprev'
OBJECT_NAMES['save_video_settings_'] = 'vidset'
DEVICE_STATE = ('stop_cd_music_', 'shutdown_cd_audio_', 'reset_cd_disc_state_',
                'advance_timer_clock_')
OBJECT_NAMES.update({symbol: 'devices' for symbol in DEVICE_STATE})
GAME_TIMER = ('initialize_game_timer_', 'shutdown_game_timer_')
ENGINE_HEAP = ('engine_malloc_', 'engine_free_')
CRUSH_VIEW = ('schedule_crush_view_kick_', 'apply_crush_view_kick_')
OBJECT_NAMES.update({symbol: 'gametime' for symbol in GAME_TIMER})
OBJECT_NAMES.update({symbol: 'engheap' for symbol in ENGINE_HEAP})
OBJECT_NAMES.update({symbol: 'crushvw' for symbol in CRUSH_VIEW})
OBJECT_NAMES['request_menu_redraw_'] = 'menudraw'

GRAPHICS_AVAILABILITY = ('graphics_available_', 'check_graphics_and_hide_cursor_')
OBJECT_NAMES.update(dict.fromkeys(GRAPHICS_AVAILABILITY, 'gfxavail'))
OBJECT_NAMES['viewport_bitmap_size_'] = 'vpbits'

OBJECT_NAMES.update({'get_errno_address_': 'erraddr', 'get_dos_error_address_': 'erraddr'})

OBJECT_NAMES['scale_mouse_'] = 'mouscale'

OBJECT_NAMES.update(dict.fromkeys(('bitmap_row_bytes_', 'bitmap_rectangle_size_'), 'bitrow'))
GRAPHICS_TEXT_WINDOW = (
    'get_text_window_', 'set_text_window_', 'output_counted_text_', 'get_text_cursor_shape_',
    'get_text_position_', 'get_text_color_', 'set_text_color_', 'set_text_position_', 'clear_screen_',
    'scroll_text_by_rows_', 'set_text_cursor_shape_', 'clear_graphics_display_',
)
OBJECT_NAMES.update(dict.fromkeys(GRAPHICS_TEXT_WINDOW, 'gettxtw'))
OBJECT_NAMES['output_text_string_'] = 'txtstr'
GRAPHICS_FILL_PATTERN = ('get_fill_pattern_', 'set_fill_pattern_')
OBJECT_NAMES.update(dict.fromkeys(GRAPHICS_FILL_PATTERN, 'gfxfill'))
OBJECT_NAMES['get_video_configuration_'] = 'gfxconf'
VIDEO_MODES = (
    'set_video_mode_', 'resolve_video_mode_', 'detect_color_adapter_', 'probe_crtc_cursor_register_',
    'configure_vga_text_font_',
    'set_video_mode_and_text_rows_', 'set_cga_graphics_mode_', 'set_vga_graphics_mode_', 'set_hercules_mode_',
    'set_planar_graphics_mode_', 'bios_mode_supported_', 'reset_video_state_', 'reset_text_display_',
)
OBJECT_NAMES.update(dict.fromkeys(VIDEO_MODES, 'vidmode'))
OBJECT_NAMES['copy_world_bounds_'] = 'wrldbn'
STANDARD_TEXT_ROWS = (
    'set_standard_text_rows_', 'configure_ega_text_font_', 'set_text_rows_', 'initialize_text_pages_',
    'read_graphics_mode_state_', 'initialize_graphics_once_', 'set_bios_cursor_visible_', 'hide_graphics_cursor_',
    'apply_graphics_mode_state_', 'set_and_query_bios_mode_', 'detect_display_adapters_',
    'detect_legacy_display_adapters_', 'program_hercules_graphics_', 'clear_text_region_',
)
OBJECT_NAMES.update(dict.fromkeys(STANDARD_TEXT_ROWS, 'stdrows'))
OBJECT_NAMES['configure_other_text_font_bios_setup_'] = 'stdrows'
OBJECT_NAMES['move_text_rows_far_copy_'] = 'rtfmemcp'
OBJECT_NAMES['sbrk_dpmi_allocation_slice_'] = 'heapall'
OBJECT_NAMES['unmap_coordinate_pair_'] = 'coordun'
PALETTE_REPLACEMENT = (
    'replace_palette_entry_', 'replace_palette_', 'set_background_color_', 'upload_palette_entries_',
    'read_palette_entry_', 'write_palette_entry_',
)
OBJECT_NAMES.update(dict.fromkeys(PALETTE_REPLACEMENT, 'palrepl'))

OBJECT_NAMES['show_intro_'] = 'showintr'
OBJECT_NAMES['draw_intro_screen_'] = 'drawintr'
OBJECT_NAMES['draw_animated_intro_'] = 'animint'
OBJECT_NAMES['fatal_runtime_error_'] = 'rootfatl'
OBJECT_NAMES['notify_debugger_'] = 'rtdbg'
OBJECT_NAMES['allocate_stream_buffer_'] = 'strmbuf'
OBJECT_NAMES['fill_buffer_'] = 'rtfillb'
OBJECT_NAMES['fgetc_'] = 'rtfgetc'
OBJECT_NAMES['initialize_standard_streams_'] = 'rtinitst'
OBJECT_NAMES['flush_stream_'] = 'rtflush'
OBJECT_NAMES['write_stream_descriptor_'] = 'dwrite'
OBJECT_NAMES['u32_to_float_'] = 'u32float'
OBJECT_NAMES['i32_to_float_'] = 'i32float'
OBJECT_NAMES['truncate_float_'] = 'flttrunc'
OBJECT_NAMES['truncate_float_zero_'] = 'flttrunc'
OBJECT_NAMES['bios_print_screen_'] = 'codehelp'
OBJECT_NAMES['save_fpu_state_'] = 'spawnfpu'
OBJECT_NAMES['restore_fpu_state_'] = 'spawnfpu'
OBJECT_NAMES['or_masked_byte_'] = 'gfxbits'
OBJECT_NAMES['xor_masked_byte_'] = 'gfxbits'
OBJECT_NAMES['step_planar_left_'] = 'gfxplane'
from planar_selector_placements import PLACEMENTS as PLANAR_SELECTORS
OBJECT_NAMES.update({f'planar_selector_{raw:x}_': 'gfxplane' for raw, *_ in PLANAR_SELECTORS})
OBJECT_NAMES['step_planar_right_'] = 'gfxplane'
OBJECT_NAMES['scan_two_planes_left_'] = 'planar2'
OBJECT_NAMES['scan_two_planes_right_'] = 'planar2'
OBJECT_NAMES['get_audio_data_selector_'] = 'audcmds'
OBJECT_NAMES['get_audio_code_selector_'] = 'audcmds'
OBJECT_NAMES['truncate_magnitude_'] = 'flttrunc'
OBJECT_NAMES['truncate_shift_left_'] = 'flttrunc'
OBJECT_NAMES['truncate_limit_'] = 'flttrunc'
OBJECT_NAMES['float_to_double_'] = 'fltwiden'
CLOSE_STREAMS = ('close_nonstandard_streams_', 'close_streams_from_index_')
OBJECT_NAMES.update(dict.fromkeys(CLOSE_STREAMS, 'rtclidx'))
OBJECT_NAMES['fseek_'] = 'rtfseek'
OBJECT_NAMES['__doopen_'] = 'rtdoopen'
OBJECT_NAMES['copy_path_part_'] = 'pathpart'
OBJECT_NAMES['bounded_far_strlen_'] = 'farstrln'
OBJECT_NAMES['format_padded_hex_'] = 'numfmt'
OBJECT_NAMES['format_fixed_point_'] = 'numfmt'
OBJECT_NAMES['bounded_far_wcslen_'] = 'farstrln'
OBJECT_NAMES['div_'] = 'rtdiv'
OBJECT_NAMES['getenv_'] = 'rtgetenv'
OBJECT_NAMES['system_'] = 'rtsystem'
OBJECT_NAMES['spawnlp_'] = 'rtspawnl'
OBJECT_NAMES['lseek_'] = 'rtlseek'
OBJECT_NAMES['call_float_formatter_'] = 'rtfmtfp'
OBJECT_NAMES['probe_executable_'] = 'rtexepr'
OBJECT_NAMES['prepare_spawn_'] = 'rtprep'
OBJECT_NAMES['build_command_tail_'] = 'rtdostl'
OBJECT_NAMES['build_child_environment_'] = 'spenv'
OBJECT_NAMES['spawnve_'] = 'spawnve'
OBJECT_NAMES['stackavail_'] = 'rtstack'
OBJECT_NAMES['__CMain'] = 'rtcmain'
OBJECT_NAMES.update(dict.fromkeys(('spawn_with_arguments_', 'spawn_with_path_search_'), 'rtspawn'))

OBJECT_NAMES['draw_view_border_'] = 'viewbdf'
OBJECT_NAMES['draw_status_message_'] = 'sttext'

COORDINATE_TRANSFORMS = (
    'map_first_coordinate_', 'map_second_coordinate_', 'map_first_extent_', 'map_second_extent_',
    'recalculate_coordinate_scales_',
)
OBJECT_NAMES.update(dict.fromkeys(COORDINATE_TRANSFORMS, 'coordmap'))
OBJECT_NAMES['query_vesa_mode_'] = 'vesaq'

COORDINATE_PAIRS = ('map_coordinate_pair_', 'map_pair_stack_', 'map_pair_from_pointer_')
OBJECT_NAMES.update(dict.fromkeys(COORDINATE_PAIRS, 'coordpr'))

OBJECT_NAMES['reset_graphics_aspect_settings_'] = 'gfxasp'
OBJECT_NAMES['cosine_extended'] = 'cosine'
OBJECT_NAMES['tangent_extended'] = 'tanext'
OBJECT_NAMES['extend_single_store_'] = 'expstr'
OBJECT_NAMES.update(dict.fromkeys(('partial_remainder_extended_store_', 'trig_reduce_extended_store_', 'polynomial_in_place_extended_store_'), 'expstr'))
OBJECT_NAMES.update(dict.fromkeys(('store_d9_l2t_', 'store_d9_l2e_', 'store_d9_lg2_', 'store_d9_ln2_'), 'expstr'))
OBJECT_NAMES['store_d9_pi_'] = 'd9pi'
OBJECT_NAMES['store_d9_unity_'] = 'd9pi'
OBJECT_NAMES.update(dict.fromkeys(('fld1_unity_store_', 'fptan_unity_store_'), 'd9pi'))
OBJECT_NAMES.update(dict.fromkeys((
    'exp2_division_result_store_', 'exp2_product_store_',
    'log2_multiply_result_store_', 'log2_lower_reduction_store_',
    'log2_polynomial_input_store_', 'log2_final_result_store_',
    'reduced_atan_division_store_', 'reduced_atan_ratio_store_',
    'odd_polynomial_result_store_', 'trig_reduction_result_store_',
), 'expstr'))
OBJECT_NAMES.update(dict.fromkeys((
    'divide_extended_result_store_', 'multiply_extended_result_store_',
    'add_extended_result_store_', 'add_extended_stack_result_store_',
), 'expstr'))
OBJECT_NAMES.update(dict.fromkeys((
    'extend_integer_exponent_store_', 'exp2_fraction_store_', 'fldz_zero_store_',
    'partial_remainder_store_',
), 'expstr'))
OBJECT_NAMES['round_single_store_'] = 'rndsst'
OBJECT_NAMES['round_double_overflow_mask_'] = 'rndsst'

GRAPHICS_CLIP_HELPERS = (
    'set_cursor_enabled_', 'draw_clipped_graphics_span_', 'graphics_point_outcode_', 'clamp_point_edge_',
    'fill_graphics_rectangle_', 'draw_clipped_solid_line_', 'show_graphics_cursor_', 'clear_graphics_region_',
    'set_drawing_action_', 'set_graphics_clipping_', 'toggle_graphics_cursor_line_',
    'clip_axis_aligned_line_', 'intersect_clip_edge_',
)
OBJECT_NAMES.update(dict.fromkeys(GRAPHICS_CLIP_HELPERS, 'gfxclip'))
OBJECT_NAMES['dispatch_device_line_prefix_'] = 'gfxlpre'
OBJECT_NAMES['dispatch_device_line_pixel_shift_'] = 'gfxlpre'
OBJECT_NAMES['dispatch_device_line_c_branch_'] = 'gfxlpre'
OBJECT_NAMES['setupslopevlin_'] = 'slpcfg'
OBJECT_NAMES['setupslopevlin2_'] = 'slpcfg'

OBJECT_NAMES['disabled_positioned_sound_'] = 'sndstub'

AUDIO_FLAGS = ('set_audio_flag_a_', 'set_audio_flag_b_')
OBJECT_NAMES.update(dict.fromkeys(AUDIO_FLAGS, 'audflags'))

OBJECT_NAMES['restore_keyboard_interrupt_'] = 'kbdrest'
OBJECT_NAMES['install_keyboard_interrupt_'] = 'kbdinst'

DOS_RUNTIME_STATE = ('exchange_runtime_hook_', 'get_psp_selector_')
OBJECT_NAMES.update(dict.fromkeys(DOS_RUNTIME_STATE, 'dosstate'))

OBJECT_NAMES.update({'abs_': 'intabs',
                     '__null_int23_exit_': 'rtirq', '_disable_': 'rtirq', '_enable_': 'rtirq'})
OBJECT_NAMES['fpu_address_absolute_context_'] = 'absaddr'

UPPERCASE_STRINGS = ('uppercase_output_', 'strupr_')
OBJECT_NAMES.update(dict.fromkeys(UPPERCASE_STRINGS, 'rtstr'))

OBJECT_NAMES['find_configuration_section_'] = 'cfgsect'

OBJECT_NAMES['toggle_cd_pause_'] = 'togglect'
OBJECT_NAMES['shutdown_serial_network_'] = 'serstop'
OBJECT_NAMES['send_network_join_request_'] = 'joinnet'
OBJECT_NAMES['set_network_socket_'] = 'ipxsock'
OBJECT_NAMES['discard_level_and_load_board_'] = 'disboard'
OBJECT_NAMES['save_level_and_load_board_'] = 'savboard'
OBJECT_NAMES.update({'restore_level_modifications_': 'levrest', 'save_level_modifications_': 'levsave'})
OBJECT_NAMES['play_cd_track_'] = 'cdlaunch'

STRING_FORMAT_HELPERS = ('strncpy_', 'format_integer_', 'strncmp_', 'strcat_prologue_', 'strcat_scan_copy_', 'strcat_copy_pair_', 'strcat_restore_dest_', 'strcat_epilogue_', 'copy_string_pair_')
OBJECT_NAMES.update(dict.fromkeys(STRING_FORMAT_HELPERS, 'strmore'))

FORMATTED_OUTPUT = ('ltoa_', 'vsprintf_', 'vsprintf_putc_', 'stream_format_putc_')
OBJECT_NAMES.update(dict.fromkeys(FORMATTED_OUTPUT, 'printfmt'))
OBJECT_NAMES['sprintf_putc_'] = 'printput'
OBJECT_NAMES['sprintf_'] = 'fmtsp'
OBJECT_NAMES['parse_format_flags_'] = 'fmtflags'
OBJECT_NAMES['parse_format_specifier_'] = 'fmtspc'
OBJECT_NAMES['format_engine_'] = 'prtf'
OBJECT_NAMES['convert_format_value_'] = 'fmtconv'
OBJECT_NAMES['search_and_spawn_'] = 'spsearch'
OBJECT_NAMES['write_stream_format_'] = 'streamfm'
OBJECT_NAMES.update(dict.fromkeys(('split_path_', 'path_noop_', 'make_path_'), 'pathutil'))
OBJECT_NAMES['format_unsigned_'] = 'radix'
OBJECT_NAMES['ultoa_'] = 'radix'
ASCII_CASE_COMPARISONS = ('stricmp_', 'strnicmp_')
OBJECT_NAMES.update(dict.fromkeys(ASCII_CASE_COMPARISONS, 'rtstric'))
OBJECT_NAMES['memmove_'] = 'rtmemmv'
OBJECT_NAMES['memset_'] = 'rtmemst'
OBJECT_NAMES['open_'] = 'rtopen'
OBJECT_NAMES['close_file_'] = 'rtclose'
OBJECT_NAMES['__doclose_'] = 'rtdocls'
OBJECT_NAMES['__MkTmpFile_'] = 'rttmp'
DOS_INTERRUPT_VECTORS = ('_dos_getvect_', '_dos_setvect_')
OBJECT_NAMES.update(dict.fromkeys(DOS_INTERRUPT_VECTORS, 'rtgetvec'))
OBJECT_NAMES['__open_flags_'] = 'openflag'
NEAR_HEAP_BOOKKEEPING = ('unlink_near_heap_', 'free_space_at_break_', 'link_and_initialize_heap_')
OBJECT_NAMES.update(dict.fromkeys(NEAR_HEAP_BOOKKEEPING, 'heapul'))
OBJECT_NAMES['release_empty_heaps_'] = 'heapfree'
NEAR_HEAP_RESIZE = (
    'resize_dpmi_heap_', 'resize_heap_target_', 'resize_heap_result_',
    'resize_use_whole_block_', 'resize_return_block_', 'resize_next_heap_',
    'resize_check_heap_', 'resize_return_zero_', 'resize_restore_',
)
OBJECT_NAMES.update(dict.fromkeys(NEAR_HEAP_RESIZE, 'heaprsz'))
NEAR_HEAP_ALLOCATE = (
    'allocate_dpmi_heap_', 'allocate_dpmi_result_', 'allocate_dos_fallback_',
    'allocate_dos_heap_', 'allocate_heap_failure_', 'discard_heap_request_',
    'heap_release_restore_', 'round_allocation_size_', 'prepare_heap_split_', 'mark_allocated_heap_block_', 'scan_heap_free_block_', 'split_heap_block_', 'unlink_allocated_heap_block_', 'select_heap_free_cursor_', 'update_free_heap_counters_', 'insert_free_heap_block_', 'merge_previous_free_block_', 'estimate_heap_scan_load_', 'estimate_heap_scan_divide_', 'select_free_list_cursor_', 'scan_free_list_cursor_', 'merge_next_free_block_', 'inspect_released_block_', 'scan_physical_free_blocks_', 'find_free_insert_position_', 'update_largest_heap_free_', 'select_minimum_heap_size_',
)
OBJECT_NAMES.update(dict.fromkeys(NEAR_HEAP_ALLOCATE, 'heapall'))
NEAR_HEAP_GROWTH = (
    'expand_separate_heap_', 'expand_return_zero_', 'expand_check_limit_',
    'expand_allocate_dos_', 'expand_check_block_', 'expand_heap_limit_calc_', 'release_initial_heap_block_', 'extend_contiguous_heap_', 'resize_heap_growth_segment_',
)
OBJECT_NAMES.update(dict.fromkeys(NEAR_HEAP_GROWTH, 'heapgrow'))
DOS_BINARY_MODE = (
    '__set_binary_', 'set_binary_device_get_', 'set_binary_dos_error_',
    'set_binary_device_set_', 'set_binary_success_', 'set_binary_restore_',
)
OBJECT_NAMES.update(dict.fromkeys(DOS_BINARY_MODE, 'dosbin'))
DOS_ACCESS = ('access_', 'access_translate_')
OBJECT_NAMES.update(dict.fromkeys(DOS_ACCESS, 'dosacc'))
TIMER_IRQ_MASK = ('mask_timer_irq_', 'unmask_timer_irq_', 'program_pit_')
AUDIO_COMMAND_WRAPPERS = ('driver_command_5_', 'driver_command_0_', 'read_driver_parameters_', 'driver_command_3_', 'driver_secondary_command_1_', 'driver_configure_secondary_', 'driver_secondary_command_4_', 'driver_secondary_command_2_', 'driver_secondary_command_3_', 'allocate_dos_buffer_')
WINDOWS_DRIVER_INTERRUPT = ('windows_driver_interrupt_', 'windows_driver_interrupt_stop_')
GET_DRIVER_TABLES = ('get_driver_tables_',)
QUERY_DRIVER_INFO = ('query_dpmi_memory_', 'query_windows_version_')
SET_DRIVER_CALLBACK = ('set_driver_callback_',)
RELEASE_DOS_SELECTOR = ('release_dos_selector_',)
CONFIGURE_FPU = ('configure_fpu_',)
OBJECT_NAMES.update(dict.fromkeys(CONFIGURE_FPU, 'fpu'))
OBJECT_NAMES['fistp_m32int_'] = 'fpuimm'
OBJECT_NAMES['fist_m32int_'] = 'fpuimm'
OBJECT_NAMES['fild_m32int_'] = 'fpuimm'
OBJECT_NAMES.update(dict.fromkeys((
    'fadd_m32real_', 'fmul_m32real_', 'fsub_m32real_', 'fld_m32real_',
    'fsubr_m32real_', 'fdiv_m32real_', 'fdivr_m32real_',
), 'fpu1ar'))
OBJECT_NAMES['fistp_m16int_'] = 'fpwm16c'
OBJECT_NAMES['fist_m16int_'] = 'fpwm16c'
OBJECT_NAMES['fild_m16int_'] = 'fpwm16c'
OBJECT_NAMES['skip_bcd_load_'] = 'fpwmdsp'
OBJECT_NAMES['load_integer_low_dword_'] = 'fpwm16c'
OBJECT_NAMES['pop_without_bcd_store_'] = 'fpwmdsp'
OBJECT_NAMES['store_integer_low_dword_'] = 'fpwmemc'
OBJECT_NAMES.update(dict.fromkeys(RELEASE_DOS_SELECTOR, 'rds'))
OBJECT_NAMES.update(dict.fromkeys(SET_DRIVER_CALLBACK, 'sdc'))
OBJECT_NAMES.update(dict.fromkeys(QUERY_DRIVER_INFO, 'qwin'))
OBJECT_NAMES.update(dict.fromkeys(GET_DRIVER_TABLES, 'gdt'))
OBJECT_NAMES.update(dict.fromkeys(WINDOWS_DRIVER_INTERRUPT, 'windi'))
OBJECT_NAMES.update(dict.fromkeys(AUDIO_COMMAND_WRAPPERS, 'audiocmd'))
OBJECT_NAMES.update(dict.fromkeys(TIMER_IRQ_MASK, 'timerirq'))
HEAP_REQUEST_ROUTINES = ('round_heap_request_', 'request_more_heap_')
OBJECT_NAMES.update(dict.fromkeys(HEAP_REQUEST_ROUTINES, 'heaprnd'))
OBJECT_NAMES['select_shell_switch_'] = 'rtshell'
FLOAT_FALLBACK = ('__CommonInit_', 'float_support_missing_')
OBJECT_NAMES.update(dict.fromkeys(FLOAT_FALLBACK, 'fltfback'))

DOS_EXIT_WRAPPERS = ('exit_', '_exit_')
OBJECT_NAMES.update(dict.fromkeys(DOS_EXIT_WRAPPERS, 'exitwrap'))

DOS_RUNTIME_TRANSFERS = (
    'runtime_init_thunk_', 'runtime_fini_thunk_', 'console_exit_thunk_', 'shutdown_all_streams_',
    'fnop_', 'skip_register_operation_', 'skip_memory_operation_',
)
OBJECT_NAMES.update(dict.fromkeys(DOS_RUNTIME_TRANSFERS, 'rtthunk'))
OBJECT_NAMES.update({
    'fxam_': 'fpuentr', 'frndint_': 'fpuentr',
    'f2xm1_': 'fpuentr',
    'fsqrt_': 'fpuentr', 'fsin_': 'fpuentr', 'fcos_': 'fpuentr',
    'fadd_sti_st0_': 'fpuentr',
    'fmul_sti_st0_': 'fpuentr', 'fsubr_sti_st0_': 'fpuentr',
    'fsub_sti_st0_': 'fpuentr', 'fdivr_sti_st0_': 'fpuentr',
    'fdiv_sti_st0_': 'fpuentr',
    'fchs_': 'fpuentr', 'fabs_': 'fpuentr', 'fnstsw_ax_': 'fpuentr',
    'fnclex_': 'fpuentr',
    'fnstsw_m16_': 'fpuwmem',
    'fcom_sti_': 'fcomsti',
    'fucom_sti_': 'fucmsti',
    'fcomp_sti_': 'fcpsti',
    'fucomp_sti_': 'fucpsti',
    'fst_m32real_': 'fpustor',
    'fstp_m32real_': 'fpustor',
    'fst_m64real_': 'fpudstr',
    'fstp_m64real_': 'fpudstr',
    'fcom_m32real_': 'fcomsng',
    'fcomp_m32real_': 'fcomsng',
    'ficom_m32int_': 'fcomint',
    'ficomp_m32int_': 'fcomint',
    'ficom_m16int_': 'fcomwrd',
    'ficomp_m16int_': 'fcomwrd',
    'fiadd_m32int_': 'fpuari',
    'fimul_m32int_': 'fpuari',
    'fisub_m32int_': 'fpuari',
    'fisubr_m32int_': 'fpuari',
    'fidiv_m32int_': 'fpuari',
    'fidivr_m32int_': 'fpuari',
    'fiadd_m16int_': 'fpuwrd',
    'fimul_m16int_': 'fpuwrd',
    'fisub_m16int_': 'fpuwrd',
    'fisubr_m16int_': 'fpuwrd',
    'fidiv_m16int_': 'fpuwrd',
    'fidivr_m16int_': 'fpuwrd',
    'fcom_m64real_': 'fcomdbl',
    'fcomp_m64real_': 'fcomdbl',
    'fld_m64real_': 'fpudam',
    'fadd_m64real_': 'fpudam',
    'fmul_m64real_': 'fpudam',
    'fsub_m64real_': 'fpudsv',
    'fsubr_m64real_': 'fpudsv',
    'fdiv_m64real_': 'fpudsv',
    'fdivr_m64real_': 'fpudsv',
    'fnstcw_': 'fpuentr',
})

SPRITE_PATH_OBJECTS = {name: f'path{index + 1:02}' for index, name in enumerate(SPRITE_PATH_BOARDS)}
OBJECT_NAMES.update(SPRITE_PATH_OBJECTS)

DOS_DESCRIPTOR_MODES = (
    'get_io_mode_', 'set_io_mode_', 'close_descriptor_', 'remove_', 'remove_file_dos_',
    'isatty_', 'read_descriptor_raw_', 'read_console_character_', 'getch_', 'filelength_', 'copy_read_text_byte_',
)
OBJECT_NAMES.update(dict.fromkeys(DOS_DESCRIPTOR_MODES, 'iomode'))

STDIO_HELPERS = (
    'toupper_', 'hex_digit_', 'fopen_', 'close_', 'flushall_', 'flush_matching_streams_', '_fsopen_', 'freopen_',
    '__shutdown_stream_', 'fclose_', 'free_recycled_streams_', 'recycle_stream_', 'call_stream_hook_',
    'refill_and_get_character_', 'ftell_', 'detect_terminal_',
)
OBJECT_NAMES.update(dict.fromkeys(STDIO_HELPERS, 'stdwrap'))
OBJECT_NAMES['seek_within_buffer_'] = 'bufseek'
OBJECT_NAMES.update({'atoi_': 'rtatoi', 'strlen_': 'rtstrlen', 'memcpy_': 'rtmemcpy',
                     '_fmemcpy_': 'rtfmemcp'})
from verify_c_leaf import GRAPHICS_LINE_COPY_ALIASES
OBJECT_NAMES.update({alias['symbol']: 'rtfmemcp'
                     for alias in GRAPHICS_LINE_COPY_ALIASES})
DOS_PATH_HELPERS = ('copy_c_string_', 'normalize_separator_', 'dos_find_close_',
                    'dos_find_next_', 'dos_find_first_')
OBJECT_NAMES.update(dict.fromkeys(DOS_PATH_HELPERS, 'dospath'))
OBJECT_NAMES['dos_search_status_'] = 'dossstat'
OBJECT_NAMES['copy_dta_to_caller_'] = 'dosdta'
OBJECT_NAMES['copy_caller_to_dta_'] = 'dosdta'
OBJECT_NAMES['parse_command_line_'] = 'crtparse'
OBJECT_NAMES['apply_mouse_button_binding_'] = 'mouseact'
OBJECT_NAMES.update(dict.fromkeys(('dosret0_', 'translate_exec_result_'), 'doserrno'))
FLOAT_INTEGER_CONVERSIONS = (
    'float_to_i32_', 'float_to_u32_', 'float_to_i16_',
    'float_to_u16_', 'float_to_i8_', 'float_to_u8_',
)
OBJECT_NAMES.update(dict.fromkeys(FLOAT_INTEGER_CONVERSIONS, 'fltint'))
OBJECT_NAMES.update({'set_dos_errno_': 'doserrno', 'restore_cursor_if_enabled_': 'restcur',
                     'find_legacy_palette_index_': 'oldpal', 'build_delimiter_map_': 'delimmap',
                     'strtok_': 'rttok', 'strchr_': 'rtstrchr', 'strstr_': 'strfind',
                     'set_text_video_mode_': 'txtvmode', 'detect_mono_adapter_': 'monodet'})
PLANAR_DRAWING = (
    'begin_planar_drawing_', 'begin_interleaved_planar_drawing_',
    'end_planar_drawing_', 'end_interleaved_planar_drawing_',
)
OBJECT_NAMES.update(dict.fromkeys(PLANAR_DRAWING, 'plndraw'))
VGA_PIXEL_ADDRESS = (
    'address_vga_byte_pixel_', 'finish_banked_planar_drawing_', 'select_graphics_bank_', 'address_banked_byte_pixel_640_',
    'address_banked_byte_pixel_800_', 'address_banked_byte_pixel_1024_', 'address_planar_pixel_800_',
    'address_banked_planar_pixel_1024_', 'address_vga_mono_pixel_', 'address_cga_mono_pixel_',
    'address_hercules_pixel_',
)
OBJECT_NAMES.update(dict.fromkeys(VGA_PIXEL_ADDRESS, 'vgapix'))
OBJECT_NAMES['address_cga_two_bit_prefix_'] = 'vgapix'
OBJECT_NAMES['input_action_keys_2_load_store_'] = 'inpacts'
OBJECT_NAMES['input_cursor_turn_delta_prefix_'] = 'inpcurs'
OBJECT_NAMES.update({name: 'inpcurs' for name in (
    'input_cursor_keyboard_forward_choice_',
    'input_cursor_keyboard_strafe_choice_',
    'input_cursor_keyboard_turn_choice_',
    'input_cursor_mouse_packet_loads_',
    'input_cursor_forward_delta_',
    'input_cursor_strafe_commit_',
    'input_cursor_strafe_delta_adjust_',
    'input_cursor_map_x_negate_',
    'input_cursor_map_x_negate_strafe_',
    'input_cursor_turn_delta_scale_',
    'input_cursor_mouse_delta_store_',
)})
PLANAR_PIXEL_ADDRESSES = ('address_planar_pixel_320_', 'address_planar_pixel_640_', 'address_two_plane_pixel_')
OBJECT_NAMES.update(dict.fromkeys(PLANAR_PIXEL_ADDRESSES, 'plan320'))
GRAPHICS_DOS_BUFFER = (
    'free_graphics_dos_buffer_', 'allocate_graphics_dos_buffer_', 'initialize_graphics_memory_windows_',
)
OBJECT_NAMES.update(dict.fromkeys(GRAPHICS_DOS_BUFFER, 'gfxdos'))
BIOS_PALETTE_UPLOAD = ('upload_bios_palette_', 'call_graphics_real_mode_interrupt_')
OBJECT_NAMES.update(dict.fromkeys(BIOS_PALETTE_UPLOAD, 'upal'))
PORT_IO = ('inp_', 'outpw_', 'outp_')
OBJECT_NAMES.update(dict.fromkeys(PORT_IO, 'portio'))

LEAVES.update({
    'timer_module_noop_': (0x8612b, 21),
    'timer_initialize_': (0x86140, 215),
    'timer_shutdown_': (0x86217, 58),
    'timer_register_callback_': (0x86251, 494),
    'timer_set_frequency_': (0x8643f, 360),
    'timer_remove_callback_': (0x865a7, 408),
    'timer_get_frequency_': (0x8673f, 42),
    'timer_set_divisor_': (0x86769, 53),
    'timer_dispatch_callbacks_': (0x8679e, 160),
    'default_timer_callback_': (0x8683e, 26),
    'timer_tail_noop_': (0x86858, 21),
})

TIMER_CALLBACK_ROUTINES = (
    'timer_module_noop_',
    'timer_initialize_',
    'timer_shutdown_',
    'timer_register_callback_',
    'timer_set_frequency_',
    'timer_remove_callback_',
    'timer_get_frequency_',
    'timer_set_divisor_',
    'timer_dispatch_callbacks_',
    'default_timer_callback_',
    'timer_tail_noop_',
)

OBJECT_NAMES.update(dict.fromkeys(TIMER_CALLBACK_ROUTINES, 'timercb'))


OBJECT_NAMES.update({
    'receive_packets_entry_': 'recvpkt',
    'receive_packets_crc_store_': 'recvpkt',
    'receive_packets_delta_': 'recvpkt',
    'receive_packets_buttons_': 'recvpkt',
    'receive_packets_text_': 'recvpkt',
    'receive_packets_ready_': 'recvpkt',
    'receive_packets_ready_test_': 'recvpkt',
    'receive_packets_poll_': 'recvpkt',
    'receive_packets_finish_': 'recvpkt',
})

OBJECT_NAMES.update({'main_menu_resume_guard_': 'mainmenu',
                     'main_menu_save_': 'mainmenu',
                     'main_menu_tick_': 'mainmenu',
                     'main_menu_zero_': 'mainmenu',
                     'main_menu_initialize_': 'mainmenu',
                     'main_menu_caption_': 'menuprep',
                     'main_menu_selection_': 'menuprep',
                     'main_menu_loop_': 'mainmenu',
                     'main_menu_actions_': 'mainmenu',
                     'main_menu_exit_': 'mainmenu',
                     'getpacket_length_order_': 'recvlen',
                     'receive_packets_button_low_': 'recvfrag',
                     'receive_packets_crc_order_': 'recvfrag',
                     'receive_packets_message_delta_': 'recvfrag',
                     'receive_packets_message_clock_': 'recvfrag',
                     'receive_packets_button_high_': 'recvhigh',
                     'receive_packets_ready_head_': 'recvhead',
                     'receive_packets_ready_send_': 'recvsend',
                     'receive_packets_checksums_': 'recvcrc',
                     'receive_packets_parity_': 'recvpar'})

OBJECT_NAMES.update({'puzzle_tile_solution_': 'sectpuz',
                     'puzzle_activate_walls_': 'puzact',
                     'puzzle_key_effect_exit_': 'sectpuz'})

OBJECT_NAMES.update({'capture_header_mode_': 'pcxhdr', 'capture_header_planar_': 'pcxhdr'})
OBJECT_NAMES.update({'capture_open_body_': 'capopen', 'capture_close_success_': 'capclose'})
OBJECT_NAMES.update(dict.fromkeys(('capture_palette_compare_', 'capture_palette_color_',
                                  'capture_palette_zero_'), 'pcxstep'))
OBJECT_NAMES.update(dict.fromkeys(('setgamemode_init_save_', 'setgamemode_init_body_'), 'setinit'))
OBJECT_NAMES.update(dict.fromkeys(('setgamemode_save_tail_', 'setgamemode_backend_guard_',
                                  'setgamemode_stereo_join_'), 'setdisp'))
OBJECT_NAMES['setgamemode_padded_width_'] = 'setdisp'
OBJECT_NAMES['setgamemode_finish_return_'] = 'setdisp'
OBJECT_NAMES['setgamemode_allocate_planar_'] = 'setdisp'
OBJECT_NAMES['setgamemode_allocate_padded_'] = 'setdisp'
OBJECT_NAMES['setgamemode_allocate_linear_'] = 'setdisp'
OBJECT_NAMES['setgamemode_direct_frame_'] = 'setdisp'
OBJECT_NAMES['setgamemode_allocate_stereo_'] = 'setdisp'
OBJECT_NAMES['setgamemode_allocate_stereo_double_'] = 'setdisp'
OBJECT_NAMES['setgamemode_backend_geometry_'] = 'setdisp'
from bind_setgamemode_stereo import PHASES as STEREO_PHASES
OBJECT_NAMES.update(dict.fromkeys(STEREO_PHASES, 'ststate'))
OBJECT_NAMES.update(dict.fromkeys(('setgamemode_backend_dispatch_setup_',
                                  'setgamemode_backend_dispatch_jump_'), 'vmoddsp'))
OBJECT_NAMES['palette_lookup_'] = 'plook'
OBJECT_NAMES['setgamemode_display_reset_'] = 'setdisp'
OBJECT_NAMES.update(dict.fromkeys(('capture_flush_test_', 'capture_flush_buffer_',
                                  'capture_flush_write_', 'capture_flush_error_'), 'capflush'))
OBJECT_NAMES.update(dict.fromkeys(('masked_wall_tile_', 'masked_wall_panning_',
                                  'masked_wall_shade_', 'masked_wall_palette_'), 'mwmat'))
OBJECT_NAMES['masked_wall_depth_body_'] = 'mwdepth'
OBJECT_NAMES['masked_wall_picking_checks_'] = 'mwpick'
OBJECT_NAMES.update({'masked_wall_upper_merge_': 'mwupper', 'masked_wall_lower_merge_': 'mwlower'})
OBJECT_NAMES.update(dict.fromkeys(('masked_wall_overlap_left_', 'masked_wall_overlap_right_'), 'mwover'))
OBJECT_NAMES.update(dict.fromkeys(('masked_wall_intersection_left_', 'masked_wall_intersection_right_'), 'mwends'))
OBJECT_NAMES.update(dict.fromkeys((
    'masked_wall_clip_kind_',
    'masked_wall_clip_left_coverage_',
    'masked_wall_clip_right_coverage_',
    'masked_wall_clip_clear_setup_',
    'masked_wall_clip_upper_delta_',
    'masked_wall_clip_lower_delta_',
), 'mwclip'))
OBJECT_NAMES.update(dict.fromkeys((
    'masked_wall_portal_ceiling_',
    'masked_wall_portal_floor_',
    'masked_wall_portal_next_sector_offset_',
    'masked_wall_portal_next_sector_address_',
    'masked_wall_portal_scan_sector_',
    'masked_wall_portal_scan_wall_',
    'masked_wall_portal_upper_loop_',
    'masked_wall_portal_lower_loop_',
), 'mwportal'))
OBJECT_NAMES.update(dict.fromkeys((
    'masked_wall_raster_picking_',
    'masked_wall_raster_flag_',
    'masked_wall_raster_flag_recheck_',
    'masked_wall_raster_opaque_texture_',
    'masked_wall_raster_opaque_clip_buffers_',
    'masked_wall_raster_opaque_depth_and_bounds_',
    'masked_wall_raster_opaque_call_',
    'masked_wall_raster_translucent_',
), 'mwdraw'))
OBJECT_NAMES.update(dict.fromkeys((
    'masked_wall_scale_visibility_base_',
    'masked_wall_scale_visibility_init_',
    'masked_wall_scale_visibility_sample_',
    'masked_wall_scale_visibility_bias_',
    'masked_wall_scale_visibility_load_',
    'masked_wall_scale_visibility_store_',
    'masked_wall_scale_exponent_',
    'masked_wall_scale_inverted_exponent_',
    'masked_wall_scale_repeat_',
    'masked_wall_scale_yscale_',
    'masked_wall_scale_ceiling_product_',
    'masked_wall_scale_floor_product_',
), 'mwvert'))
OBJECT_NAMES.update(dict.fromkeys((
    'masked_wall_service_sector_scale_',
    'masked_wall_service_sector_sum_',
    'masked_wall_service_sector_base_',
    'masked_wall_service_wall_scale_',
    'masked_wall_service_address_finish_',
    'masked_wall_service_upper_front_regs_',
    'masked_wall_service_upper_front_buffer_',
    'masked_wall_service_upper_front_call_',
    'masked_wall_service_upper_back_',
    'masked_wall_service_lower_front_mode_',
    'masked_wall_service_lower_front_regs_',
    'masked_wall_service_lower_front_call_',
    'masked_wall_service_lower_back_regs_',
    'masked_wall_service_lower_back_call_',
    'masked_wall_service_prepwall_',
    'masked_wall_service_intersection_offsets_',
    'masked_wall_service_allocate_frame_',
    'masked_wall_service_start_occlusion_',
    'masked_wall_service_advance_slot_',
    'masked_wall_service_check_slot_',
    'masked_wall_service_release_frame_',
), 'mwserve'))
OBJECT_NAMES.update(dict.fromkeys((
    'masked_wall_dispatch_mask_slot_',
    'masked_wall_dispatch_scan_lookup_',
    'masked_wall_dispatch_wallfront_current_',
    'masked_wall_dispatch_wallfront_other_',
    'masked_wall_dispatch_wallfront_test_',
    'masked_wall_dispatch_load_mode_slot_',
    'masked_wall_dispatch_zero_compare_',
    'masked_wall_dispatch_profile_offsets_',
    'masked_wall_dispatch_upper_compare_',
    'masked_wall_dispatch_lower_compare_',
    'masked_wall_dispatch_zero_test_',
    'masked_wall_dispatch_intersection_order_',
    'masked_wall_dispatch_current_offset_',
    'masked_wall_dispatch_save_sector_',
    'masked_wall_dispatch_save_front_',
    'masked_wall_dispatch_restore_front_',
    'masked_wall_dispatch_save_ceiling_',
    'masked_wall_dispatch_upper_sector_',
    'masked_wall_dispatch_save_floor_',
    'masked_wall_dispatch_lower_sector_',
    'masked_wall_dispatch_visibility_sector_',
    'masked_wall_dispatch_ceiling_z_',
    'masked_wall_dispatch_floor_z_',
    'masked_wall_dispatch_pick_sector_',
), 'mwboot'))
OBJECT_NAMES.update(dict.fromkeys((
    'masked_wall_tail_animate_',
    'masked_wall_tail_short_count_',
    'masked_wall_tail_odd_byte_',
    'masked_wall_tail_word_count_',
    'masked_wall_tail_after_byte_',
    'masked_wall_tail_after_word_',
    'masked_wall_tail_split_count_',
    'masked_wall_tail_tail_word_',
    'masked_wall_tail_tail_byte_',
), 'mwtail'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_entry_frame_',
    'drawsprite_entry_sprite_address_',
    'drawsprite_entry_restore_index_',
    'drawsprite_entry_save_sprite_',
    'drawsprite_entry_projected_inputs_',
), 'spentry'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_material_sample_tile_',
    'drawsprite_material_save_inputs_',
    'drawsprite_material_owner_sprite_',
    'drawsprite_material_signed_tile_',
    'drawsprite_material_sample_owner_',
    'drawsprite_material_animation_flags_',
    'drawsprite_material_save_owner_and_test_',
    'drawsprite_material_animate_',
    'drawsprite_material_width_',
    'drawsprite_material_height_',
    'drawsprite_material_owner_',
    'drawsprite_material_x_repeat_',
    'drawsprite_material_y_repeat_',
    'drawsprite_material_sector_',
    'drawsprite_material_color_',
), 'spfull'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_projection_packed_offsets_',
    'drawsprite_projection_signed_x_',
    'drawsprite_projection_sprite_x_pointer_',
    'drawsprite_projection_y_shift_',
    'drawsprite_projection_sprite_x_sample_',
    'drawsprite_projection_y_mask_',
    'drawsprite_projection_x_offset_',
    'drawsprite_projection_signed_y_',
    'drawsprite_projection_y_offset_',
    'drawsprite_projection_orientation_',
    'drawsprite_projection_depth_',
    'drawsprite_projection_projection_base_',
    'drawsprite_projection_projection_divisor_',
    'drawsprite_projection_projection_numerator_',
    'drawsprite_projection_x_factor_',
    'drawsprite_projection_x_scale_',
    'drawsprite_projection_tile_dimensions_',
    'drawsprite_projection_width_scale_',
    'drawsprite_projection_tile_height_',
    'drawsprite_projection_scaled_width_',
    'drawsprite_projection_width_quotient_',
    'drawsprite_projection_save_width_',
    'drawsprite_projection_scaled_height_',
    'drawsprite_projection_height_quotient_',
    'drawsprite_projection_save_half_height_',
    'drawsprite_projection_reread_width_',
    'drawsprite_projection_width_guard_',
    'drawsprite_projection_height_guard_',
    'drawsprite_projection_center_',
    'drawsprite_projection_odd_width_scale_',
    'drawsprite_projection_odd_width_quotient_',
    'drawsprite_projection_odd_width_adjust_',
    'drawsprite_projection_offset_scale_',
    'drawsprite_projection_scaled_x_offset_',
    'drawsprite_projection_offset_quotient_',
    'drawsprite_projection_offset_flags_',
    'drawsprite_projection_offset_flip_',
    'drawsprite_projection_subtract_offset_',
    'drawsprite_projection_add_offset_',
), 'spfinal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_vertical_z_camera_difference_',
    'drawsprite_vertical_z_scale_',
    'drawsprite_vertical_z_delta_',
    'drawsprite_vertical_projected_z_',
    'drawsprite_vertical_y_repeat_inputs_',
    'drawsprite_vertical_y_offset_',
    'drawsprite_vertical_y_repeat_',
    'drawsprite_vertical_y_repeat_product_',
    'drawsprite_vertical_y_scale_',
    'drawsprite_vertical_top_',
    'drawsprite_vertical_center_top_',
    'drawsprite_vertical_odd_height_repeat_',
    'drawsprite_vertical_odd_height_scale_',
    'drawsprite_vertical_odd_height_top_',
    'drawsprite_vertical_endpoints_',
    'drawsprite_vertical_first_and_last_columns_',
    'drawsprite_vertical_last_visible_column_',
    'drawsprite_vertical_column_range_',
    'drawsprite_vertical_height_divide_inputs_',
), 'spvfinal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_sector_clip_ceiling_flags_',
    'drawsprite_sector_clip_ceiling_plane_',
    'drawsprite_sector_clip_ceiling_scale_',
    'drawsprite_sector_clip_ceiling_delta_',
    'drawsprite_sector_clip_project_ceiling_',
    'drawsprite_sector_clip_default_ceiling_',
    'drawsprite_sector_clip_floor_flags_',
    'drawsprite_sector_clip_floor_flag_mask_',
    'drawsprite_sector_clip_floor_plane_',
    'drawsprite_sector_clip_floor_scale_',
    'drawsprite_sector_clip_floor_delta_',
    'drawsprite_sector_clip_project_floor_',
    'drawsprite_sector_clip_default_floor_',
    'drawsprite_sector_clip_clamp_rows_',
), 'spclip'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_columns_clip_upper_edge_',
    'drawsprite_columns_clip_upper_clamp_',
    'drawsprite_columns_clip_upper_store_',
    'drawsprite_columns_clip_lower_edge_',
    'drawsprite_columns_clip_lower_clamp_',
    'drawsprite_columns_clip_advance_',
    'drawsprite_columns_clip_lower_store_',
    'drawsprite_columns_clip_compare_',
), 'spwindow'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_texture_first_column_',
    'drawsprite_texture_left_divide_inputs_',
    'drawsprite_texture_left_delta_',
    'drawsprite_texture_left_step_',
    'drawsprite_texture_left_delta_eax_',
    'drawsprite_texture_right_divide_inputs_',
    'drawsprite_texture_right_delta_',
    'drawsprite_texture_mode_',
    'drawsprite_texture_column_in_ebp_',
    'drawsprite_texture_last_column_',
    'drawsprite_texture_window_top_',
    'drawsprite_texture_clipping_count_',
), 'sptex'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_occlusion_first_overlap_',
    'drawsprite_occlusion_last_overlap_',
    'drawsprite_occlusion_depth_last_',
    'drawsprite_occlusion_depth_first_',
    'drawsprite_occlusion_facing_check_',
    'drawsprite_occlusion_facing_depth_last_',
    'drawsprite_occlusion_facing_depth_first_',
    'drawsprite_occlusion_first_bound_',
    'drawsprite_occlusion_wall_first_',
    'drawsprite_occlusion_sprite_first_',
    'drawsprite_occlusion_save_first_',
    'drawsprite_occlusion_last_record_',
    'drawsprite_occlusion_last_in_ebp_',
    'drawsprite_occlusion_wall_last_load_',
    'drawsprite_occlusion_last_compare_',
    'drawsprite_occlusion_wall_last_',
    'drawsprite_occlusion_sprite_last_',
    'drawsprite_occlusion_finish_range_',
), 'spoccl'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_occlusion_rows_upper_base_',
    'drawsprite_occlusion_rows_upper_first_',
    'drawsprite_occlusion_rows_upper_delta_',
    'drawsprite_occlusion_rows_upper_offsets_',
    'drawsprite_occlusion_rows_upper_read_',
    'drawsprite_occlusion_rows_upper_cmp_',
    'drawsprite_occlusion_rows_upper_write_',
    'drawsprite_occlusion_rows_upper_next_',
    'drawsprite_occlusion_rows_upper_continue_',
    'drawsprite_occlusion_rows_lower_base_',
    'drawsprite_occlusion_rows_lower_first_',
    'drawsprite_occlusion_rows_lower_delta_',
    'drawsprite_occlusion_rows_lower_offsets_',
    'drawsprite_occlusion_rows_lower_read_',
    'drawsprite_occlusion_rows_lower_cmp_',
    'drawsprite_occlusion_rows_lower_write_',
    'drawsprite_occlusion_rows_lower_next_',
    'drawsprite_occlusion_rows_lower_continue_',
    'drawsprite_occlusion_rows_next_record_',
), 'spapply'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_clip_dispatch_clip_record_',
    'drawsprite_clip_dispatch_clip_index_',
    'drawsprite_clip_dispatch_scale_record_',
    'drawsprite_clip_dispatch_scale_index_',
    'drawsprite_clip_dispatch_upper_type_',
    'drawsprite_clip_dispatch_lower_type_',
    'drawsprite_clip_dispatch_solid_type_',
    'drawsprite_clip_dispatch_non_empty_',
    'drawsprite_clip_dispatch_partial_first_',
    'drawsprite_clip_dispatch_partial_last_',
    'drawsprite_clip_dispatch_fill_end_',
    'drawsprite_clip_dispatch_fill_start_',
    'drawsprite_clip_dispatch_fill_setup_',
), 'spdsp'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_picking_end_column_visibility_',
    'drawsprite_picking_scan_first_',
    'drawsprite_picking_scan_last_',
    'drawsprite_picking_scan_visibility_',
    'drawsprite_picking_scan_advance_',
    'drawsprite_picking_scan_more_',
    'drawsprite_picking_scan_done_',
    'drawsprite_picking_picking_gate_',
    'drawsprite_picking_left_bound_',
    'drawsprite_picking_right_bound_',
    'drawsprite_picking_upper_bound_',
    'drawsprite_picking_lower_bound_',
    'drawsprite_picking_save_picking_result_',
), 'sppick'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_raster_state_repeat_height_',
    'drawsprite_raster_state_bottom_origin_',
    'drawsprite_raster_state_clear_orientation_value_',
    'drawsprite_raster_state_bottom_and_picture_',
    'drawsprite_raster_state_invalid_picture_',
    'drawsprite_raster_state_visibility_base_',
    'drawsprite_raster_state_visibility_factor_',
    'drawsprite_raster_state_store_adjusted_visibility_',
    'drawsprite_raster_state_height_exponent_',
    'drawsprite_raster_state_round_height_exponent_',
), 'sprstate'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_y_scale_origin_inputs_',
    'drawsprite_y_scale_origin_y_offset_',
    'drawsprite_y_scale_origin_repeat_',
    'drawsprite_y_scale_repeat_product_',
    'drawsprite_y_scale_sprite_z_',
    'drawsprite_y_scale_origin_units_',
    'drawsprite_y_scale_adjust_origin_',
    'drawsprite_y_scale_center_flag_',
    'drawsprite_y_scale_origin_in_ebp_',
    'drawsprite_y_scale_test_center_flag_',
    'drawsprite_y_scale_center_offset_',
    'drawsprite_y_scale_center_height_',
    'drawsprite_y_scale_apply_center_',
    'drawsprite_y_scale_test_center_height_',
    'drawsprite_y_scale_odd_center_offset_',
    'drawsprite_y_scale_apply_odd_center_',
    'drawsprite_y_scale_projection_exponent_',
    'drawsprite_y_scale_inputs_',
    'drawsprite_y_scale_scale_',
    'drawsprite_y_scale_vertical_flip_flag_',
    'drawsprite_y_scale_flip_vertical_scale_',
), 'spyscale'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_face_columns_last_column_',
    'drawsprite_face_columns_first_and_step_',
    'drawsprite_face_columns_column_to_eax_',
    'drawsprite_face_columns_column_distance_',
    'drawsprite_face_columns_column_offset_',
    'drawsprite_face_columns_column_count_',
    'drawsprite_face_columns_save_column_offset_',
    'drawsprite_face_columns_texture_destination_',
    'drawsprite_face_columns_texture_phase_',
    'drawsprite_face_columns_texture_full_count_',
    'drawsprite_face_columns_texture_pair_count_',
    'drawsprite_face_columns_texture_pairs_',
    'drawsprite_face_columns_texture_tail_',
    'drawsprite_face_columns_depth_inputs_',
    'drawsprite_face_columns_depth_fill_',
    'drawsprite_face_columns_translucency_',
    'drawsprite_face_columns_opaque_texture_',
    'drawsprite_face_columns_opaque_clip_bounds_',
    'drawsprite_face_columns_opaque_depth_',
    'drawsprite_face_columns_opaque_last_',
    'drawsprite_face_columns_opaque_first_',
    'drawsprite_face_columns_opaque_call_',
    'drawsprite_face_columns_translucent_call_',
    'drawsprite_face_columns_mark_gate_',
    'drawsprite_face_columns_mark_visible_',
), 'spface'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_basis_orientation_',
    'drawsprite_wall_basis_x_flip_flag_',
    'drawsprite_wall_basis_invert_x_',
    'drawsprite_wall_basis_y_flip_flag_',
    'drawsprite_wall_basis_y_flip_test_',
    'drawsprite_wall_basis_invert_y_',
    'drawsprite_wall_basis_tile_width_',
    'drawsprite_wall_basis_reset_repeat_',
    'drawsprite_wall_basis_store_width_',
    'drawsprite_wall_basis_height_and_angle_',
    'drawsprite_wall_basis_x_basis_',
    'drawsprite_wall_basis_y_basis_',
    'drawsprite_wall_basis_half_width_',
    'drawsprite_wall_basis_camera_x_',
    'drawsprite_wall_basis_center_offset_',
    'drawsprite_wall_basis_x_delta_',
    'drawsprite_wall_basis_offset_in_ebx_',
    'drawsprite_wall_basis_x_in_esi_',
    'drawsprite_wall_basis_x_basis_in_eax_',
    'drawsprite_wall_basis_first_endpoint_x_',
    'drawsprite_wall_basis_last_endpoint_x_',
    'drawsprite_wall_basis_first_endpoint_y_',
    'drawsprite_wall_basis_last_endpoint_y_',
    'drawsprite_wall_basis_right_depth_inputs_',
    'drawsprite_wall_basis_left_depth_gate_',
    'drawsprite_wall_basis_right_depth_gate_',
    'drawsprite_wall_basis_left_side_inputs_',
    'drawsprite_wall_basis_right_side_inputs_',
    'drawsprite_wall_basis_right_side_negate_',
), 'spwbasis'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_winding_load_endpoints_',
    'drawsprite_wall_winding_right_side_in_ebp_',
    'drawsprite_wall_winding_publish_right_side_',
    'drawsprite_wall_winding_first_camera_y_',
    'drawsprite_wall_winding_clear_swap_byte_',
    'drawsprite_wall_winding_finish_rebase_',
    'drawsprite_wall_winding_winding_inputs_',
    'drawsprite_wall_winding_winding_test_',
    'drawsprite_wall_winding_one_sided_test_',
    'drawsprite_wall_winding_swap_endpoint_pairs_',
), 'spwwind'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_left_left_depth_',
    'drawsprite_wall_left_left_side_',
    'drawsprite_wall_left_left_edge_test_',
    'drawsprite_wall_left_left_inside_',
    'drawsprite_wall_left_left_nonzero_',
    'drawsprite_wall_left_project_left_inputs_',
    'drawsprite_wall_left_save_left_projection_',
    'drawsprite_wall_left_increment_left_projection_',
    'drawsprite_wall_left_load_left_projection_',
    'drawsprite_wall_left_viewport_width_',
    'drawsprite_wall_left_viewport_clamp_test_',
    'drawsprite_wall_left_clamp_left_projection_',
    'drawsprite_wall_left_remember_depth_',
    'drawsprite_wall_left_other_edge_test_',
    'drawsprite_wall_left_intercept_denominator_',
    'drawsprite_wall_left_intercept_inputs_',
    'drawsprite_wall_left_save_left_intersection_',
), 'spwleft'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_right_right_edge_gate_',
    'drawsprite_wall_right_right_outside_',
    'drawsprite_wall_right_right_nonzero_',
    'drawsprite_wall_right_right_project_inputs_',
    'drawsprite_wall_right_save_right_project_',
    'drawsprite_wall_right_round_right_project_',
    'drawsprite_wall_right_save_rounded_right_',
    'drawsprite_wall_right_right_clamp_test_',
    'drawsprite_wall_right_clamp_right_',
    'drawsprite_wall_right_save_right_depth_',
    'drawsprite_wall_right_opposite_edge_',
    'drawsprite_wall_right_opposite_edge_compare_',
    'drawsprite_wall_right_right_intercept_denominator_',
    'drawsprite_wall_right_right_intercept_inputs_',
    'drawsprite_wall_right_save_right_intercept_',
    'drawsprite_wall_right_left_depth_gate_',
    'drawsprite_wall_right_right_depth_gate_',
    'drawsprite_wall_right_visible_width_',
), 'spwright'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_interpolate_initial_interpolation_',
    'drawsprite_wall_interpolate_project_left_side_',
    'drawsprite_wall_interpolate_half_view_width_',
    'drawsprite_wall_interpolate_scaled_side_',
    'drawsprite_wall_interpolate_left_column_delta_',
    'drawsprite_wall_interpolate_subtract_left_projection_',
    'drawsprite_wall_interpolate_numerator_and_depth_',
    'drawsprite_wall_interpolate_steps_and_side_delta_',
    'drawsprite_wall_interpolate_second_left_delta_',
    'drawsprite_wall_interpolate_end_column_and_reciprocal_',
    'drawsprite_wall_interpolate_store_reciprocal_',
    'drawsprite_wall_interpolate_load_integer_',
    'drawsprite_wall_interpolate_sign_carry_',
    'drawsprite_wall_interpolate_store_float_',
    'drawsprite_wall_interpolate_table_lookup_',
    'drawsprite_wall_interpolate_table_shift_',
    'drawsprite_wall_interpolate_sign_and_numerator_',
), 'spwint'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_column_loop_initial_sample_',
    'drawsprite_wall_column_loop_first_group_end_',
    'drawsprite_wall_column_loop_first_texture_store_',
    'drawsprite_wall_column_loop_step_reciprocal_',
    'drawsprite_wall_column_loop_reciprocal_argument_',
    'drawsprite_wall_column_loop_store_numerator_',
    'drawsprite_wall_column_loop_fourth_column_',
    'drawsprite_wall_column_loop_second_column_',
    'drawsprite_wall_column_loop_midpoint_',
    'drawsprite_wall_column_loop_first_column_',
    'drawsprite_wall_column_loop_third_column_inputs_',
    'drawsprite_wall_column_loop_advance_four_',
    'drawsprite_wall_column_loop_third_column_',
    'drawsprite_wall_column_loop_loop_guard_',
    'drawsprite_wall_column_loop_first_clamp_guard_',
    'drawsprite_wall_column_loop_clamp_first_',
    'drawsprite_wall_column_loop_last_clamp_guard_',
    'drawsprite_wall_column_loop_clamp_last_',
    'drawsprite_wall_column_loop_x_flip_bit_',
    'drawsprite_wall_column_loop_mirror_predicate_',
    'drawsprite_wall_column_loop_mirror_width_',
    'drawsprite_wall_column_loop_mirror_first_',
    'drawsprite_wall_column_loop_mirror_limit_',
    'drawsprite_wall_column_loop_mirror_sample_',
    'drawsprite_wall_column_loop_mirror_advance_',
    'drawsprite_wall_column_loop_mirror_subtract_',
    'drawsprite_wall_column_loop_mirror_store_',
    'drawsprite_wall_column_loop_mirror_guard_',
), 'spwcols'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_vertical_publish_depths_',
    'drawsprite_wall_vertical_first_projection_numerator_',
    'drawsprite_wall_vertical_second_clip_depth_',
    'drawsprite_wall_vertical_first_scale_ecx_',
    'drawsprite_wall_vertical_first_scale_esi_',
    'drawsprite_wall_vertical_second_projection_numerator_',
    'drawsprite_wall_vertical_depth_step_',
    'drawsprite_wall_vertical_depth_step_edi_',
    'drawsprite_wall_vertical_origin_inputs_',
    'drawsprite_wall_vertical_origin_sprite_ebp_',
    'drawsprite_wall_vertical_origin_z_ebp_',
    'drawsprite_wall_vertical_origin_units_',
    'drawsprite_wall_vertical_origin_offset_',
    'drawsprite_wall_vertical_bottom_ecx_',
    'drawsprite_wall_vertical_scale_edx_',
    'drawsprite_wall_vertical_normal_scale_',
    'drawsprite_wall_vertical_flipped_scale_',
), 'spwvert'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_bands_ceiling_flags_',
    'drawsprite_wall_bands_ceiling_compare_',
    'drawsprite_wall_bands_ceiling_bound_',
    'drawsprite_wall_bands_floor_flags_',
    'drawsprite_wall_bands_floor_flag_mask_',
    'drawsprite_wall_bands_floor_compare_',
    'drawsprite_wall_bands_floor_bound_',
    'drawsprite_wall_bands_ceiling_raster_call_',
    'drawsprite_wall_bands_floor_raster_call_',
    'drawsprite_wall_bands_first_depth_column_',
    'drawsprite_wall_bands_reciprocal_sample_',
    'drawsprite_wall_bands_store_depth_column_',
    'drawsprite_wall_bands_depth_column_guard_',
), 'spwband'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_occlude_overlap_right_',
    'drawsprite_wall_occlude_overlap_left_',
    'drawsprite_wall_occlude_clip_min_',
    'drawsprite_wall_occlude_load_far_',
    'drawsprite_wall_occlude_select_far_',
    'drawsprite_wall_occlude_compare_far_',
    'drawsprite_wall_occlude_load_max_first_',
    'drawsprite_wall_occlude_load_max_second_',
    'drawsprite_wall_occlude_compare_max_',
    'drawsprite_wall_occlude_select_max_last_',
    'drawsprite_wall_occlude_select_max_first_',
    'drawsprite_wall_occlude_load_near_',
    'drawsprite_wall_occlude_select_near_',
    'drawsprite_wall_occlude_compare_near_',
    'drawsprite_wall_occlude_set_depth_sentinel_',
    'drawsprite_wall_occlude_first_vertex_',
    'drawsprite_wall_occlude_load_first_x_',
    'drawsprite_wall_occlude_load_second_vertex_',
    'drawsprite_wall_occlude_stage_first_x_',
    'drawsprite_wall_occlude_load_first_y_',
    'drawsprite_wall_occlude_scale_second_vertex_',
    'drawsprite_wall_occlude_stage_first_y_',
    'drawsprite_wall_occlude_stage_second_x_',
    'drawsprite_wall_occlude_stage_second_y_',
    'drawsprite_wall_occlude_first_cross_product_',
    'drawsprite_wall_occlude_stage_first_cross_',
    'drawsprite_wall_occlude_stage_first_vertex_x_',
    'drawsprite_wall_occlude_finish_first_cross_',
    'drawsprite_wall_occlude_second_cross_product_',
    'drawsprite_wall_occlude_stage_second_sprite_x_',
    'drawsprite_wall_occlude_multiply_second_y_',
    'drawsprite_wall_occlude_finish_second_cross_',
    'drawsprite_wall_occlude_compare_cross_sign_',
    'drawsprite_wall_occlude_sum_cross_',
), 'spwoccl'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_cross_sprite_last_x_',
    'drawsprite_wall_cross_sprite_first_x_',
    'drawsprite_wall_cross_wall_first_y_',
    'drawsprite_wall_cross_first_segment_terms_',
    'drawsprite_wall_cross_sprite_y_pair_',
    'drawsprite_wall_cross_first_wall_determinant_',
    'drawsprite_wall_cross_sprite_y_difference_',
    'drawsprite_wall_cross_wall_x_factor_',
    'drawsprite_wall_cross_load_first_side_partial_',
    'drawsprite_wall_cross_first_side_difference_',
    'drawsprite_wall_cross_stage_first_side_',
    'drawsprite_wall_cross_second_y_factor_',
    'drawsprite_wall_cross_reload_sprite_first_x_',
    'drawsprite_wall_cross_second_wall_x_',
    'drawsprite_wall_cross_second_x_factor_',
    'drawsprite_wall_cross_stage_second_product_',
    'drawsprite_wall_cross_load_first_side_',
    'drawsprite_wall_cross_second_side_difference_',
    'drawsprite_wall_cross_compare_side_signs_',
    'drawsprite_wall_cross_negate_combined_sides_',
    'drawsprite_wall_cross_sprite_origin_x_term_',
    'drawsprite_wall_cross_sprite_origin_y_term_',
    'drawsprite_wall_cross_stage_sprite_owner_',
    'drawsprite_wall_cross_compare_wall_owner_',
    'drawsprite_wall_cross_camera_x_and_wall_x_',
    'drawsprite_wall_cross_stage_first_side_edi_',
    'drawsprite_wall_cross_wall_relative_x_',
    'drawsprite_wall_cross_stage_first_side_ebx_',
    'drawsprite_wall_cross_intersection_denominator_',
    'drawsprite_wall_cross_save_relative_x_',
    'drawsprite_wall_cross_prepare_divide_x_',
    'drawsprite_wall_cross_reload_relative_x_',
    'drawsprite_wall_cross_camera_y_',
    'drawsprite_wall_cross_add_projected_x_',
    'drawsprite_wall_cross_wall_relative_y_',
    'drawsprite_wall_cross_save_relative_y_',
    'drawsprite_wall_cross_prepare_divide_y_',
    'drawsprite_wall_cross_reload_relative_y_',
    'drawsprite_wall_cross_add_interpolated_y_',
    'drawsprite_wall_cross_load_projected_ray_x_',
    'drawsprite_wall_cross_prepare_xy_projection_',
    'drawsprite_wall_cross_test_projected_depth_',
    'drawsprite_wall_cross_read_interpolated_y_',
    'drawsprite_wall_cross_prepare_horizontal_projection_',
    'drawsprite_wall_cross_negate_horizontal_x_',
    'drawsprite_wall_cross_load_half_width_',
    'drawsprite_wall_cross_bias_projected_column_',
    'drawsprite_wall_cross_test_projected_horizontal_',
    'drawsprite_wall_cross_increment_clip_column_',
    'drawsprite_wall_cross_test_clip_side_',
    'drawsprite_wall_cross_compare_first_column_',
    'drawsprite_wall_cross_save_first_column_',
    'drawsprite_wall_cross_clamp_last_column_',
    'drawsprite_wall_cross_near_intersection_sentinel_',
    'drawsprite_wall_cross_far_intersection_sentinel_',
), 'spwcross'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_rows_check_visible_',
    'drawsprite_wall_rows_clamp_first_',
    'drawsprite_wall_rows_clamp_last_',
    'drawsprite_wall_rows_load_clip_mode_',
    'drawsprite_wall_rows_load_mode_index_',
    'drawsprite_wall_rows_scale_mode_index_',
    'drawsprite_wall_rows_compare_solid_bounds_',
    'drawsprite_wall_rows_check_left_edge_',
    'drawsprite_wall_rows_check_right_edge_',
    'drawsprite_wall_rows_prepare_solid_fill_',
    'drawsprite_wall_rows_count_at_least_four_',
    'drawsprite_wall_rows_test_short_byte_tail_',
    'drawsprite_wall_rows_short_word_count_',
    'drawsprite_wall_rows_consume_byte_',
    'drawsprite_wall_rows_consume_word_',
    'drawsprite_wall_rows_save_fill_tail_',
    'drawsprite_wall_rows_dword_count_',
    'drawsprite_wall_rows_test_word_tail_',
    'drawsprite_wall_rows_test_byte_tail_',
    'drawsprite_wall_rows_upper_table_offset_',
    'drawsprite_wall_rows_upper_clip_first_',
    'drawsprite_wall_rows_upper_row_base_',
    'drawsprite_wall_rows_lower_table_offset_',
    'drawsprite_wall_rows_lower_clip_first_',
    'drawsprite_wall_rows_stage_lower_row_base_',
    'drawsprite_wall_rows_lower_row_base_',
    'drawsprite_wall_rows_load_lower_clip_last_',
    'drawsprite_wall_rows_next_lower_clip_column_',
), 'spwrows'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_wall_pick_more_occluders_',
    'drawsprite_wall_pick_pick_state_',
    'drawsprite_wall_pick_left_edge_',
    'drawsprite_wall_pick_right_edge_',
    'drawsprite_wall_pick_row_offset_',
    'drawsprite_wall_pick_pick_y_',
    'drawsprite_wall_pick_upper_row_',
    'drawsprite_wall_pick_lower_row_',
    'drawsprite_wall_pick_save_pick_',
    'drawsprite_wall_pick_translucency_flag_',
    'drawsprite_wall_pick_push_texture_cols_',
    'drawsprite_wall_pick_lower_rows_',
    'drawsprite_wall_pick_upper_rows_',
    'drawsprite_wall_pick_push_depth_cols_',
    'drawsprite_wall_pick_right_column_',
    'drawsprite_wall_pick_left_column_',
    'drawsprite_wall_pick_opaque_call_',
    'drawsprite_wall_pick_translucent_call_',
), 'spwpick'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_basis_floor_orientation_',
    'drawsprite_floor_basis_side_clip_flag_',
    'drawsprite_floor_basis_camera_above_',
    'drawsprite_floor_basis_camera_side_bit_',
    'drawsprite_floor_basis_floor_clip_from_above_',
    'drawsprite_floor_basis_set_blocked_side_',
    'drawsprite_floor_basis_normalize_blocked_side_',
    'drawsprite_floor_basis_compare_blocked_side_',
    'drawsprite_floor_basis_tile_sizes_',
    'drawsprite_floor_basis_load_camera_x_',
    'drawsprite_floor_basis_store_tile_height_',
    'drawsprite_floor_basis_camera_relative_y_',
    'drawsprite_floor_basis_camera_relative_x_',
    'drawsprite_floor_basis_depth_rotation_inputs_',
    'drawsprite_floor_basis_horizontal_rotation_inputs_',
    'drawsprite_floor_basis_publish_horizontal_rotation_',
), 'spfbasis'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_angle_relative_angle_',
    'drawsprite_floor_angle_quarter_turn_',
    'drawsprite_floor_angle_cosine_',
    'drawsprite_floor_angle_store_cosine_',
    'drawsprite_floor_angle_sine_',
    'drawsprite_floor_angle_store_sine_',
    'drawsprite_floor_angle_half_width_',
    'drawsprite_floor_angle_x_origin_',
    'drawsprite_floor_angle_repeat_x_',
    'drawsprite_floor_angle_scale_x_',
    'drawsprite_floor_angle_zero_repeat_y_',
    'drawsprite_floor_angle_load_height_',
    'drawsprite_floor_angle_y_origin_',
    'drawsprite_floor_angle_half_height_',
    'drawsprite_floor_angle_repeat_y_',
    'drawsprite_floor_angle_height_origin_',
    'drawsprite_floor_angle_scale_y_',
    'drawsprite_floor_angle_stage_pivot_depth_',
    'drawsprite_floor_angle_stage_pivot_side_',
    'drawsprite_floor_angle_apply_side_pivot_',
), 'spfangle'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_quad_width_repeat_',
    'drawsprite_floor_quad_scale_tile_width_',
    'drawsprite_floor_quad_load_sprite_',
    'drawsprite_floor_quad_clear_y_repeat_',
    'drawsprite_floor_quad_save_width_in_ebx_',
    'drawsprite_floor_quad_load_y_repeat_',
    'drawsprite_floor_quad_load_width_sine_',
    'drawsprite_floor_quad_save_width_',
    'drawsprite_floor_quad_publish_first_depth_',
    'drawsprite_floor_quad_load_width_cosine_',
    'drawsprite_floor_quad_horizontal_from_pivot_',
    'drawsprite_floor_quad_stage_height_',
    'drawsprite_floor_quad_save_near_side_',
    'drawsprite_floor_quad_load_height_cosine_',
    'drawsprite_floor_quad_stage_other_corners_',
    'drawsprite_floor_quad_publish_far_corners_',
), 'spfquad'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_axis_height_ratio_inputs_',
    'drawsprite_floor_axis_preserve_depth_delta_',
    'drawsprite_floor_axis_test_eye_height_',
    'drawsprite_floor_axis_mapping_flags_',
    'drawsprite_floor_axis_broadcast_eye_height_',
    'drawsprite_floor_axis_normal_second_corner_',
    'drawsprite_floor_axis_normal_mapping_',
    'drawsprite_floor_axis_select_flipped_corner_',
    'drawsprite_floor_axis_select_flipped_end_',
    'drawsprite_floor_axis_save_flipped_second_',
    'drawsprite_floor_axis_publish_base_',
    'drawsprite_floor_axis_stage_axis_indices_',
    'drawsprite_floor_axis_read_end_depth_',
    'drawsprite_floor_axis_depth_delta_and_start_side_',
    'drawsprite_floor_axis_read_end_side_',
    'drawsprite_floor_axis_finish_axis_deltas_',
    'drawsprite_floor_axis_save_length_4f2c6_',
    'drawsprite_floor_axis_load_x_guard_4f2c6_',
    'drawsprite_floor_axis_test_x_guard_4f2c6_',
    'drawsprite_floor_axis_check_x_guard_4f2c6_',
    'drawsprite_floor_axis_load_y_guard_4f2c6_',
    'drawsprite_floor_axis_test_y_guard_4f2c6_',
    'drawsprite_floor_axis_check_y_guard_4f2c6_',
    'drawsprite_floor_axis_read_x_axis_4f2c6_',
    'drawsprite_floor_axis_set_denominator_4f2c6_',
    'drawsprite_floor_axis_scale_x_axis_4f2c6_',
    'drawsprite_floor_axis_write_column_x_',
    'drawsprite_floor_axis_load_column_y_',
    'drawsprite_floor_axis_scale_column_y_',
    'drawsprite_floor_axis_load_mapping_start_',
    'drawsprite_floor_axis_write_column_y_',
    'drawsprite_floor_axis_row_end_side_',
    'drawsprite_floor_axis_row_end_depth_',
    'drawsprite_floor_axis_row_start_depth_',
    'drawsprite_floor_axis_row_start_side_',
    'drawsprite_floor_axis_stage_row_axis_',
    'drawsprite_floor_axis_save_length_4f354_',
    'drawsprite_floor_axis_load_x_guard_4f354_',
    'drawsprite_floor_axis_test_x_guard_4f354_',
    'drawsprite_floor_axis_check_x_guard_4f354_',
    'drawsprite_floor_axis_load_y_guard_4f354_',
    'drawsprite_floor_axis_test_y_guard_4f354_',
    'drawsprite_floor_axis_check_y_guard_4f354_',
    'drawsprite_floor_axis_read_x_axis_4f354_',
    'drawsprite_floor_axis_set_denominator_4f354_',
    'drawsprite_floor_axis_scale_x_axis_4f354_',
    'drawsprite_floor_axis_write_row_x_',
    'drawsprite_floor_axis_load_row_y_',
    'drawsprite_floor_axis_scale_row_y_',
    'drawsprite_floor_axis_write_row_y_',
    'drawsprite_floor_axis_check_floor_back_face_',
    'drawsprite_floor_axis_swap_corner_winding_',
), 'spfaxis'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_clip_four_input_vertices_',
    'drawsprite_floor_clip_init_first_plane_',
    'drawsprite_floor_clip_next_index_',
    'drawsprite_floor_clip_loop_wrap_test_',
    'drawsprite_floor_clip_wrap_index_',
    'drawsprite_floor_clip_stage_relations_',
    'drawsprite_floor_clip_read_next_left_relation_',
    'drawsprite_floor_clip_test_visible_vertex_',
    'drawsprite_floor_clip_scale_vertex_offsets_',
    'drawsprite_floor_clip_emit_visible_vertex_',
    'drawsprite_floor_clip_test_crossing_',
    'drawsprite_floor_clip_fraction_numerator_',
    'drawsprite_floor_clip_save_fraction_',
    'drawsprite_floor_clip_stage_side_delta_',
    'drawsprite_floor_clip_scale_side_delta_',
    'drawsprite_floor_clip_emit_side_intersection_',
    'drawsprite_floor_clip_load_height_end_',
    'drawsprite_floor_clip_save_out_offset_',
    'drawsprite_floor_clip_stage_height_delta_',
    'drawsprite_floor_clip_emit_height_intersection_',
    'drawsprite_floor_clip_stage_depth_delta_',
    'drawsprite_floor_clip_scale_depth_delta_',
    'drawsprite_floor_clip_emit_depth_intersection_',
    'drawsprite_floor_clip_advance_plane_edge_',
    'drawsprite_floor_clip_test_plane_end_',
    'drawsprite_floor_clip_test_output_count_',
), 'spfclip'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_right_first_plane_coordinates_',
    'drawsprite_floor_right_reset_output_count_',
    'drawsprite_floor_right_first_right_relation_',
    'drawsprite_floor_right_reset_edge_cursor_',
    'drawsprite_floor_right_test_wrap_',
    'drawsprite_floor_right_next_right_relation_',
    'drawsprite_floor_right_scale_vertex_offsets_',
    'drawsprite_floor_right_copy_visible_vertex_',
    'drawsprite_floor_right_advance_visible_output_',
    'drawsprite_floor_right_publish_visible_depth_',
    'drawsprite_floor_right_stage_side_delta_',
    'drawsprite_floor_right_emit_side_intersection_',
    'drawsprite_floor_right_stage_height_delta_',
    'drawsprite_floor_right_emit_height_intersection_',
    'drawsprite_floor_right_stage_depth_delta_',
    'drawsprite_floor_right_emit_depth_intersection_',
    'drawsprite_floor_right_advance_crossing_output_',
    'drawsprite_floor_right_publish_intersection_depth_',
    'drawsprite_floor_right_test_plane_end_',
    'drawsprite_floor_right_test_output_count_',
), 'spfrght'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_height_clip_start_top_plane_',
    'drawsprite_floor_height_clip_top_end_point_',
    'drawsprite_floor_height_clip_start_bottom_plane_',
    'drawsprite_floor_height_clip_initial_bottom_relation_',
    'drawsprite_floor_height_clip_wrap_bottom_index_',
    'drawsprite_floor_height_clip_load_bottom_end_',
    'drawsprite_floor_height_clip_bottom_end_depth_',
    'drawsprite_floor_height_clip_bottom_end_height_',
    'drawsprite_floor_height_clip_save_bottom_fraction_',
    'drawsprite_floor_height_clip_stage_bottom_side_delta_',
    'drawsprite_floor_height_clip_scale_bottom_side_delta_',
    'drawsprite_floor_height_clip_emit_bottom_side_',
    'drawsprite_floor_height_clip_load_bottom_height_end_',
    'drawsprite_floor_height_clip_save_bottom_out_offset_',
    'drawsprite_floor_height_clip_stage_bottom_height_delta_',
    'drawsprite_floor_height_clip_emit_bottom_height_',
    'drawsprite_floor_height_clip_stage_bottom_depth_delta_',
    'drawsprite_floor_height_clip_scale_bottom_depth_delta_',
    'drawsprite_floor_height_clip_stage_bottom_depth_output_',
    'drawsprite_floor_height_clip_emit_bottom_depth_',
), 'spfhclip'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_project_initialize_extrema_',
    'drawsprite_floor_project_stage_horizontal_projection_',
    'drawsprite_floor_project_stage_vertical_projection_',
    'drawsprite_floor_project_publish_vertical_projection_',
    'drawsprite_floor_project_clip_x_minimum_',
    'drawsprite_floor_project_clip_x_maximum_',
    'drawsprite_floor_project_clip_y_minimum_',
    'drawsprite_floor_project_clip_y_maximum_',
    'drawsprite_floor_project_scale_left_index_',
    'drawsprite_floor_project_track_projected_left_',
    'drawsprite_floor_project_scale_right_index_',
    'drawsprite_floor_project_track_projected_right_',
), 'spfproj'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_edge_first_vertex_',
    'drawsprite_floor_edge_scale_vertex_indices_',
    'drawsprite_floor_edge_test_edge_column_interval_',
    'drawsprite_floor_edge_prepare_edge_slope_',
    'drawsprite_floor_edge_preserve_slope_',
    'drawsprite_floor_edge_stage_sample_delta_',
    'drawsprite_floor_edge_save_slope_',
    'drawsprite_floor_edge_subtract_base_x_',
    'drawsprite_floor_edge_prepare_scanline_store_',
    'drawsprite_floor_edge_test_sample_count_',
    'drawsprite_floor_edge_test_upper_alignment_',
    'drawsprite_floor_edge_unaligned_first_sample_',
    'drawsprite_floor_edge_reserve_first_pair_',
    'drawsprite_floor_edge_start_row_pair_',
    'drawsprite_floor_edge_commit_row_pair_',
    'drawsprite_floor_edge_advance_pair_pointer_',
    'drawsprite_floor_edge_reserve_next_pair_',
    'drawsprite_floor_edge_test_odd_tail_',
    'drawsprite_floor_edge_store_tail_sample_',
    'drawsprite_floor_edge_next_vertex_',
    'drawsprite_floor_edge_test_last_vertex_',
), 'spfedge'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_lower_wrap_index_',
    'drawsprite_floor_lower_scale_vertex_offsets_',
    'drawsprite_floor_lower_test_column_interval_',
    'drawsprite_floor_lower_stage_lower_slope_',
    'drawsprite_floor_lower_subtract_start_y_',
    'drawsprite_floor_lower_scale_slope_numerator_',
    'drawsprite_floor_lower_stage_first_sample_',
    'drawsprite_floor_lower_prepare_sample_run_',
    'drawsprite_floor_lower_test_end_vertex_',
), 'spflower'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_window_round_left_edge_',
    'drawsprite_floor_window_round_right_edge_',
    'drawsprite_floor_window_first_column_',
    'drawsprite_floor_window_last_column_',
    'drawsprite_floor_window_clip_upper_row_',
    'drawsprite_floor_window_clip_lower_row_',
    'drawsprite_floor_window_write_lower_row_',
    'drawsprite_floor_window_test_viewport_loop_',
    'drawsprite_floor_window_read_occluder_count_',
), 'spfwind'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_occ_right_overlap_',
    'drawsprite_floor_occ_left_overlap_',
    'drawsprite_floor_occ_first_depth_pair_',
    'drawsprite_floor_occ_remaining_depth_',
    'drawsprite_floor_occ_load_wall_record_',
    'drawsprite_floor_occ_wall_record_offset_',
    'drawsprite_floor_occ_wall_first_x_',
    'drawsprite_floor_occ_wall_first_y_',
    'drawsprite_floor_occ_next_wall_segment_',
    'drawsprite_floor_occ_save_wall_first_y_',
    'drawsprite_floor_occ_stage_second_vertex_',
    'drawsprite_floor_occ_load_point_and_y_',
    'drawsprite_floor_occ_load_wall_second_x_',
    'drawsprite_floor_occ_load_sprite_y_',
    'drawsprite_floor_occ_wall_delta_x_',
    'drawsprite_floor_occ_sprite_delta_y_',
    'drawsprite_floor_occ_x_cross_product_',
    'drawsprite_floor_occ_y_cross_product_',
    'drawsprite_floor_occ_depth_record_offset_',
    'drawsprite_floor_occ_reload_near_depth_',
    'drawsprite_floor_occ_reload_far_depth_',
    'drawsprite_floor_occ_front_wall_sentinel_',
    'drawsprite_floor_occ_test_wall_sign_',
    'drawsprite_floor_occ_load_sector_wall_',
    'drawsprite_floor_occ_reload_sprite_',
    'drawsprite_floor_occ_scale_sector_wall_',
    'drawsprite_floor_occ_read_sprite_sector_',
    'drawsprite_floor_occ_compare_wall_sector_',
    'drawsprite_floor_occ_rec_for_first_bound_',
    'drawsprite_floor_occ_first_bound_',
    'drawsprite_floor_occ_compare_first_bound_',
    'drawsprite_floor_occ_wall_first_to_eax_',
    'drawsprite_floor_occ_sprite_first_to_eax_',
    'drawsprite_floor_occ_store_first_bound_',
    'drawsprite_floor_occ_rec_for_last_bound_',
    'drawsprite_floor_occ_last_bound_',
    'drawsprite_floor_occ_compare_last_bound_',
    'drawsprite_floor_occ_wall_last_to_eax_',
    'drawsprite_floor_occ_sprite_last_to_eax_',
    'drawsprite_floor_occ_stage_dispatch_mode_',
    'drawsprite_floor_occ_solid_interval_',
    'drawsprite_floor_occ_solid_first_edge_',
    'drawsprite_floor_occ_solid_last_edge_',
    'drawsprite_floor_occ_prepare_solid_fill_',
    'drawsprite_floor_occ_lower_row_addresses_',
    'drawsprite_floor_occ_read_lower_row_',
    'drawsprite_floor_occ_compare_lower_row_',
    'drawsprite_floor_occ_write_lower_row_',
), 'spfoccl'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawsprite_floor_material_left_pick_bound_',
    'drawsprite_floor_material_right_pick_bound_',
    'drawsprite_floor_material_publish_material_pick_',
    'drawsprite_floor_material_set_orientation_',
    'drawsprite_floor_material_normalize_picture_',
    'drawsprite_floor_material_fallback_picture_',
    'drawsprite_floor_material_check_cache_',
    'drawsprite_floor_material_load_tile_',
    'drawsprite_floor_material_tile_lock_',
    'drawsprite_floor_material_mark_tile_',
    'drawsprite_floor_material_publish_texture_',
    'drawsprite_floor_material_seed_floor_visibility_',
    'drawsprite_floor_material_test_sector_visibility_',
    'drawsprite_floor_material_sector_visibility_factor_',
    'drawsprite_floor_material_publish_sector_visibility_',
    'drawsprite_floor_material_tile_index_',
    'drawsprite_floor_material_packed_tile_bits_',
    'drawsprite_floor_material_tile_height_shift_',
    'drawsprite_floor_material_tile_width_mask_',
    'drawsprite_floor_material_tile_height_mask_',
    'drawsprite_floor_material_read_original_tile_width_',
    'drawsprite_floor_material_save_floor_y_shift_',
    'drawsprite_floor_material_test_nominal_floor_width_',
    'drawsprite_floor_material_width_for_scale_',
    'drawsprite_floor_material_floor_width_scale_shift_',
    'drawsprite_floor_material_column_x_scale_inputs_',
    'drawsprite_floor_material_publish_scaled_column_x_',
    'drawsprite_floor_material_column_y_scale_input_',
    'drawsprite_floor_material_publish_scaled_column_y_',
    'drawsprite_floor_material_load_floor_origin_',
    'drawsprite_floor_material_stage_origin_for_column_y_',
    'drawsprite_floor_material_depth_in_ebx_',
    'drawsprite_floor_material_stage_origin_for_column_x_',
    'drawsprite_floor_material_stage_row_origin_',
    'drawsprite_floor_material_publish_final_mapping_',
    'drawsprite_floor_material_opaque_line_shift_',
    'drawsprite_floor_material_translucent_line_shift_',
    'drawsprite_floor_material_scanline_rasterizer_',
    'drawsprite_floor_material_release_sprite_frame_',
), 'spfmat'))
OBJECT_NAMES['drawsprite_floor_material_reused_wall_pick_pick_state_'] = 'spwpick'
OBJECT_NAMES['drawsprite_floor_material_reused_wall_pick_row_offset_'] = 'spwpick'
OBJECT_NAMES['drawsprite_floor_material_reused_wall_pick_pick_y_'] = 'spwpick'
OBJECT_NAMES['drawsprite_floor_material_reused_wall_pick_upper_row_'] = 'spwpick'
OBJECT_NAMES['drawsprite_floor_material_reused_wall_pick_lower_row_'] = 'spwpick'
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_save_entry_registers_',
    'maskwallscan_reserve_scan_frame_',
    'maskwallscan_stage_scan_arguments_',
    'maskwallscan_load_tile_dimensions_',
    'maskwallscan_save_width_',
    'maskwallscan_test_tile_width_',
    'maskwallscan_test_tile_height_',
    'maskwallscan_upper_first_inputs_',
    'maskwallscan_test_first_upper_endpoint_',
    'maskwallscan_test_last_upper_endpoint_',
    'maskwallscan_test_first_lower_endpoint_',
    'maskwallscan_test_last_lower_endpoint_',
    'maskwallscan_read_tile_for_cache_',
    'maskwallscan_test_tile_cache_',
    'maskwallscan_load_tile_call_',
), 'mwentry'))
OBJECT_NAMES['maskwallscan_lock_tile_index_'] = 'spfmat'
OBJECT_NAMES['maskwallscan_touch_tile_cache_'] = 'spfmat'
OBJECT_NAMES['maskwallscan_mark_tile_used_'] = 'spfmat'
OBJECT_NAMES['maskwallscan_double_first_index_'] = 'spdsp'
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_check_planar_mode_',
    'maskwallscan_configure_planar_lanes_',
    'maskwallscan_calculate_final_planar_lane_',
    'maskwallscan_linear_step_',
    'maskwallscan_configure_linear_lanes_',
    'maskwallscan_classify_texture_width_',
    'maskwallscan_prepare_texture_column_mask_',
    'maskwallscan_read_packed_texture_height_',
    'maskwallscan_read_actual_texture_height_',
    'maskwallscan_classify_texture_height_',
    'maskwallscan_prepare_texture_row_shift_',
    'maskwallscan_configure_masked_rasterizer_',
), 'mwsetup'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_seed_first_column_',
    'maskwallscan_compare_viewport_clip_rows_',
    'maskwallscan_test_last_column_',
    'maskwallscan_advance_clipped_column_',
    'maskwallscan_locate_planar_column_',
    'maskwallscan_publish_column_destination_',
    'maskwallscan_locate_linear_column_',
), 'mwtrim'))
OBJECT_NAMES['maskwallscan_check_planar_destination_'] = 'mwsetup'
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_compare_upper_clip_',
    'maskwallscan_choose_sprite_top_',
    'maskwallscan_stage_lower_clip_',
    'maskwallscan_read_lower_rows_',
    'maskwallscan_compare_lower_clip_',
    'maskwallscan_choose_viewport_bottom_',
    'maskwallscan_compare_column_bounds_',
), 'mwcolclp'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_read_depth_and_shade_',
    'maskwallscan_shade_palette_',
    'maskwallscan_column_texture_inputs_',
    'maskwallscan_test_texture_mask_',
    'maskwallscan_sign_extend_texture_column_',
    'maskwallscan_publish_column_remainder_',
    'maskwallscan_wrap_column_mask_',
    'maskwallscan_publish_wrapped_column_',
    'maskwallscan_test_texture_row_shift_',
    'maskwallscan_multiply_texture_offset_',
    'maskwallscan_read_row_shift_count_',
    'maskwallscan_shift_texture_offset_',
), 'mwcolmat'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_read_raster_column_',
    'maskwallscan_read_depth_table_',
    'maskwallscan_record_vstep_',
    'maskwallscan_record_start_texel_',
    'maskwallscan_read_first_raster_row_',
    'maskwallscan_read_texture_base_',
    'maskwallscan_draw_single_column_',
    'maskwallscan_advance_single_column_',
    'maskwallscan_test_single_scan_done_',
    'maskwallscan_test_single_scan_unaligned_',
), 'mwcolras'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_clear_group_mask_',
    'maskwallscan_prepare_group_lanes_',
    'maskwallscan_group_last_x_',
    'maskwallscan_read_group_viewport_top_',
    'maskwallscan_group_relative_viewport_top_',
    'maskwallscan_compare_group_upper_rows_',
    'maskwallscan_select_group_viewport_top_',
    'maskwallscan_save_group_top_',
    'maskwallscan_read_group_viewport_bottom_',
    'maskwallscan_group_relative_viewport_bottom_',
    'maskwallscan_compare_group_lower_rows_',
    'maskwallscan_select_group_sprite_bottom_',
    'maskwallscan_group_bottom_inclusive_',
    'maskwallscan_publish_group_bottom_',
    'maskwallscan_mark_group_lane_invisible_',
    'maskwallscan_read_group_step_',
    'maskwallscan_group_decrement_lane_',
    'maskwallscan_advance_group_column_',
    'maskwallscan_more_group_lanes_',
), 'mwgpclip'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_take_group_texture_column_',
    'maskwallscan_read_group_texture_table_',
    'maskwallscan_scale_group_texture_column_index_',
    'maskwallscan_index_group_texture_table_',
    'maskwallscan_read_group_texture_column_',
    'maskwallscan_pan_group_texture_column_',
    'maskwallscan_group_column_within_width_',
    'maskwallscan_prepare_group_texture_division_',
    'maskwallscan_group_texture_remainder_',
    'maskwallscan_mask_group_texture_column_',
    'maskwallscan_multiply_group_texture_offset_',
    'maskwallscan_read_group_texture_shift_',
    'maskwallscan_shift_group_texture_offset_',
    'maskwallscan_group_texture_base_',
    'maskwallscan_save_group_texture_pointer_',
    'maskwallscan_take_group_depth_column_',
    'maskwallscan_read_group_depth_table_',
    'maskwallscan_scale_group_depth_column_index_',
    'maskwallscan_index_group_depth_table_',
    'maskwallscan_read_group_depth_',
    'maskwallscan_scale_group_depth_',
    'maskwallscan_save_group_vertical_step_',
    'maskwallscan_group_vertical_origin_',
    'maskwallscan_scale_group_vertical_origin_',
    'maskwallscan_offset_group_vertical_origin_',
    'maskwallscan_save_group_vertical_origin_',
), 'mwgptx'))
OBJECT_NAMES['maskwallscan_test_group_texture_mask_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_test_group_texture_row_shift_'] = 'mwcolmat'
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_clear_group_mask_high_',
    'maskwallscan_check_all_group_lanes_clipped_',
    'maskwallscan_stage_group_shade_first_column_',
    'maskwallscan_read_first_group_shade_',
    'maskwallscan_publish_left_group_shade_',
    'maskwallscan_read_last_group_shade_',
    'maskwallscan_compare_outer_group_shades_',
    'maskwallscan_group_edges_clipped_',
    'maskwallscan_normalize_group_edge_mask_',
    'maskwallscan_share_group_shade_',
    'maskwallscan_stage_group_first_inner_column_',
    'maskwallscan_read_first_inner_group_shade_',
    'maskwallscan_scale_first_inner_group_shade_',
    'maskwallscan_read_group_shade_first_column_',
    'maskwallscan_stage_second_group_inner_shade_',
    'maskwallscan_read_second_inner_group_shade_',
    'maskwallscan_publish_second_group_inner_shade_',
), 'mwgpshd'))
OBJECT_NAMES['maskwallscan_lookup_left_group_shade_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_lookup_right_group_shade_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_lookup_first_inner_group_shade_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_lookup_second_inner_group_shade_'] = 'mwcolmat'
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_top_trailing_compare_',
    'maskwallscan_choose_first_trailing_top_',
    'maskwallscan_choose_second_trailing_top_',
    'maskwallscan_top_leading_compare_',
    'maskwallscan_choose_second_leading_top_',
    'maskwallscan_compare_leading_trailing_top_',
    'maskwallscan_select_common_leading_top_',
    'maskwallscan_choose_second_common_leading_top_',
    'maskwallscan_select_common_trailing_top_',
    'maskwallscan_choose_second_common_trailing_top_',
    'maskwallscan_read_last_bottom_',
    'maskwallscan_retain_common_top_',
    'maskwallscan_compare_trailing_bottom_',
    'maskwallscan_choose_first_trailing_bottom_',
    'maskwallscan_bottom_leading_compare_',
    'maskwallscan_choose_second_leading_bottom_',
    'maskwallscan_compare_leading_trailing_bottom_',
    'maskwallscan_select_common_leading_bottom_',
    'maskwallscan_choose_second_common_leading_bottom_',
    'maskwallscan_select_common_trailing_bottom_',
    'maskwallscan_choose_second_common_trailing_bottom_',
    'maskwallscan_publish_common_bottom_',
    'maskwallscan_test_shared_rows_',
    'maskwallscan_read_group_lane_0_clip_bit_',
    'maskwallscan_normalize_group_lane_0_clip_bit_',
    'maskwallscan_draw_fallback_lane_0_',
    'maskwallscan_read_group_lane_1_clip_bit_',
    'maskwallscan_normalize_group_lane_1_clip_bit_',
    'maskwallscan_draw_fallback_lane_1_',
    'maskwallscan_read_group_lane_2_clip_bit_',
    'maskwallscan_normalize_group_lane_2_clip_bit_',
    'maskwallscan_draw_fallback_lane_2_',
    'maskwallscan_read_group_lane_3_clip_bit_',
    'maskwallscan_normalize_group_lane_3_clip_bit_',
    'maskwallscan_draw_fallback_lane_3_',
    'maskwallscan_draw_fallback_lane_1_call_',
    'maskwallscan_draw_fallback_lane_2_call_',
), 'mwgpbd'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_test_group_leading_lane_0_',
    'maskwallscan_draw_group_leading_lane_0_',
    'maskwallscan_test_group_leading_lane_1_',
    'maskwallscan_draw_group_leading_lane_1_',
    'maskwallscan_test_group_leading_lane_2_',
    'maskwallscan_draw_group_leading_lane_2_',
    'maskwallscan_read_group_leading_lane_3_',
    'maskwallscan_test_group_leading_lane_3_',
    'maskwallscan_draw_group_leading_lane_3_',
    'maskwallscan_read_shared_band_bottom_',
    'maskwallscan_test_shared_band_rows_',
    'maskwallscan_draw_shared_wall_band_',
), 'mwgpband'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_read_trailing_band_bottom_',
    'maskwallscan_read_trailing_band_destination_',
    'maskwallscan_stage_first_trailing_lane_',
    'maskwallscan_place_trailing_row_destination_',
    'maskwallscan_trailing_first_lane_has_rows_',
    'maskwallscan_draw_first_trailing_lane_',
    'maskwallscan_draw_first_trailing_lane_call_',
    'maskwallscan_test_trailing_lane_1_',
    'maskwallscan_draw_trailing_lane_1_',
    'maskwallscan_read_trailing_lane_2_bottom_',
    'maskwallscan_test_trailing_lane_2_',
    'maskwallscan_draw_trailing_lane_2_',
    'maskwallscan_draw_trailing_lane_2_call_',
    'maskwallscan_read_trailing_lane_3_bottom_',
    'maskwallscan_test_trailing_lane_3_',
    'maskwallscan_draw_trailing_lane_3_',
    'maskwallscan_draw_trailing_lane_3_call_',
    'maskwallscan_advance_masked_group_',
    'maskwallscan_fits_masked_group_',
), 'mwgptrl'))
OBJECT_NAMES.update(dict.fromkeys((
    'maskwallscan_read_final_viewport_top_',
    'maskwallscan_read_final_upper_rows_',
    'maskwallscan_stage_final_viewport_bottom_',
    'maskwallscan_compare_final_lower_rows_',
    'maskwallscan_publish_final_clip_',
    'maskwallscan_read_final_depth_and_shade_',
    'maskwallscan_lookup_final_shade_',
    'maskwallscan_publish_final_palette_',
    'maskwallscan_read_final_texture_column_',
    'maskwallscan_read_final_texture_width_',
    'maskwallscan_publish_final_texture_column_',
    'maskwallscan_read_final_texture_offset_',
    'maskwallscan_mask_final_texture_column_',
    'maskwallscan_prepare_final_vertical_position_',
    'maskwallscan_retain_final_first_row_',
    'maskwallscan_publish_final_raster_position_',
    'maskwallscan_draw_final_masked_column_',
    'maskwallscan_read_wall_lane_mask_',
    'maskwallscan_copy_doubled_wall_lane_',
    'maskwallscan_test_final_wall_lane_wrap_',
    'maskwallscan_read_wall_plane_port_',
    'maskwallscan_advance_wall_lane_start_',
    'maskwallscan_save_wall_lane_start_',
    'maskwallscan_test_wall_planar_step_',
    'maskwallscan_test_wall_last_planar_lane_',
    'maskwallscan_combine_final_palette_address_',
), 'mwrem'))
OBJECT_NAMES['maskwallscan_remainder_reuse_49be1_'] = 'mwcolras'
OBJECT_NAMES['maskwallscan_remainder_reuse_49be9_'] = 'mwcolclp'
OBJECT_NAMES['maskwallscan_remainder_reuse_49c65_'] = 'mwgpshd'
OBJECT_NAMES['maskwallscan_remainder_reuse_49c90_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_remainder_reuse_49c9c_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_remainder_reuse_49ca3_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_remainder_reuse_49cb1_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_remainder_reuse_49cb8_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_remainder_reuse_49ccb_'] = 'mwgptx'
OBJECT_NAMES['maskwallscan_remainder_reuse_49ccf_'] = 'mwcolmat'
OBJECT_NAMES['maskwallscan_remainder_reuse_49cd5_'] = 'mwcolras'
OBJECT_NAMES['maskwallscan_remainder_reuse_49cd9_'] = 'mwcolras'
OBJECT_NAMES['maskwallscan_remainder_reuse_49cdd_'] = 'mwcolras'
OBJECT_NAMES['maskwallscan_remainder_reuse_49d58_'] = 'mwcolras'
OBJECT_NAMES['maskwallscan_remainder_reuse_49d6f_'] = 'mwcolras'
OBJECT_NAMES['maskwallscan_remainder_reuse_49d7d_'] = 'mwsetup'
OBJECT_NAMES['maskwallscan_remainder_reuse_49bfc_'] = 'mwcolclp'
OBJECT_NAMES['maskwallscan_remainder_reuse_49c30_'] = 'mwcolclp'
OBJECT_NAMES['maskwallscan_remainder_reuse_49d8a_'] = 'mwgpshd'
OBJECT_NAMES['maskwallscan_remainder_reuse_49da3_'] = 'mwgpshd'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_load_mode_index_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_scale_mode_index_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_mode_is_upper_'] = 'spdsp'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_load_record_index_'] = 'spwoccl'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_scale_record_index_'] = 'spwoccl'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_clip_dispatch_lower_type_'] = 'spdsp'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_clip_dispatch_solid_type_'] = 'spdsp'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_count_at_least_four_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_test_short_byte_tail_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_short_word_count_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_consume_byte_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_consume_word_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_save_fill_tail_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_dword_count_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_test_word_tail_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_test_byte_tail_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_upper_table_offset_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_upper_clip_first_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_upper_row_base_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_lower_table_offset_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_lower_clip_first_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_stage_lower_row_base_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_lower_row_base_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_load_lower_clip_last_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_first_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_offsets_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_read_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_cmp_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_write_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_next_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_continue_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_lower_first_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_next_lower_clip_column_'] = 'spwrows'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_lower_next_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_next_record_'] = 'spapply'
OBJECT_NAMES['drawsprite_floor_occ_reused_wall_pick_more_occluders_'] = 'spwpick'
OBJECT_NAMES['drawsprite_floor_window_reused_floor_right_advance_crossing_output_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_clip_next_index_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_clip_loop_wrap_test_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_test_sample_count_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_test_upper_alignment_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_unaligned_first_sample_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_reserve_first_pair_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_start_row_pair_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_commit_row_pair_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_advance_pair_pointer_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_reserve_next_pair_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_test_odd_tail_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_store_tail_sample_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_lower_reused_floor_edge_next_vertex_'] = 'spfedge'
OBJECT_NAMES['drawsprite_floor_edge_reused_floor_clip_next_index_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_edge_reused_floor_clip_loop_wrap_test_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_edge_reused_floor_height_clip_wrap_bottom_index_'] = 'spfhclip'
OBJECT_NAMES['drawsprite_floor_project_reused_floor_clip_advance_plane_edge_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_project_reused_floor_clip_test_plane_end_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_reset_output_count_4f882_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_advance_crossing_output_4f9e7_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_next_index_4f6f3_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_loop_wrap_test_4f6f9_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_wrap_index_4f6fd_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_stage_relations_4f702_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_test_visible_vertex_4f728_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_scale_vertex_offsets_4f72c_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_emit_visible_vertex_4f73e_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_test_crossing_4f773_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_fraction_numerator_4f77f_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_save_fraction_4f78d_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_stage_side_delta_4f79a_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_scale_side_delta_4f7b4_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_emit_side_intersection_4f7c2_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_load_height_end_4f7d9_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_save_out_offset_4f7dd_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_stage_height_delta_4f7e1_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_emit_height_intersection_4f7ff_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_stage_depth_delta_4f815_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_scale_depth_delta_4f829_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_emit_depth_intersection_4f837_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_advance_plane_edge_4f84e_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_test_plane_end_4f84f_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_clip_test_output_count_4f857_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_test_wrap_4f893_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_next_index_4f88d_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_scale_vertex_offsets_4f8cc_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_copy_visible_vertex_4f8de_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_advance_visible_output_4f90c_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_publish_visible_depth_4f90d_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_test_visible_vertex_4f8c8_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_test_crossing_4f913_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_fraction_numerator_4f91f_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_test_plane_end_4f9ef_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_test_output_count_4f9f7_'] = 'spfrght'
OBJECT_NAMES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_advance_plane_edge_4f9ee_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_next_index_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_wrap_index_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_stage_relations_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_test_visible_vertex_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_test_crossing_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_fraction_numerator_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_save_fraction_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_scale_side_delta_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_load_height_end_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_save_out_offset_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_scale_depth_delta_'] = 'spfclip'
OBJECT_NAMES['drawsprite_floor_right_reused_floor_clip_advance_plane_edge_'] = 'spfclip'
OBJECT_NAMES['drawsprite_wall_floor_basis_reused_wall_basis_x_flip_flag_'] = 'spwbasis'
OBJECT_NAMES['drawsprite_wall_floor_basis_reused_wall_basis_invert_x_'] = 'spwbasis'
OBJECT_NAMES['drawsprite_wall_floor_basis_reused_wall_basis_y_flip_flag_'] = 'spwbasis'
OBJECT_NAMES['drawsprite_wall_floor_basis_reused_wall_basis_y_flip_test_'] = 'spwbasis'
OBJECT_NAMES['drawsprite_wall_floor_basis_reused_wall_basis_invert_y_'] = 'spwbasis'
OBJECT_NAMES['drawsprite_wall_rows_reused_mode_below_upper_'] = 'spdsp'
OBJECT_NAMES['drawsprite_wall_rows_reused_mode_is_upper_'] = 'spdsp'
OBJECT_NAMES['drawsprite_wall_rows_reused_clip_dispatch_lower_type_'] = 'spdsp'
OBJECT_NAMES['drawsprite_wall_rows_reused_clip_dispatch_solid_type_'] = 'spdsp'
OBJECT_NAMES['drawsprite_wall_rows_reused_clip_dispatch_fill_setup_'] = 'spdsp'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_upper_first_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_upper_offsets_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_upper_read_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_upper_cmp_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_upper_write_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_upper_next_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_upper_continue_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_lower_first_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_lower_offsets_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_lower_read_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_lower_cmp_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_lower_write_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_lower_next_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_occlusion_rows_next_record_'] = 'spapply'
OBJECT_NAMES['drawsprite_wall_rows_reused_load_record_index_'] = 'spwoccl'
OBJECT_NAMES['drawsprite_wall_rows_reused_scale_record_index_'] = 'spwoccl'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_center_flag_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_test_center_flag_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_center_offset_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_center_height_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_apply_center_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_test_center_height_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_odd_center_offset_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_apply_odd_center_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_repeat_height_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_bottom_origin_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_clear_orientation_value_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_bottom_and_picture_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_invalid_picture_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_visibility_base_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_visibility_factor_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_store_adjusted_visibility_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_height_exponent_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_raster_state_round_height_exponent_'] = 'sprstate'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_projection_exponent_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_inputs_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_vertical_reused_y_scale_vertical_flip_flag_'] = 'spyscale'
OBJECT_NAMES['drawsprite_wall_bands_reused_wall_interpolate_store_reciprocal_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_bands_reused_wall_interpolate_load_integer_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_bands_reused_wall_interpolate_sign_carry_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_bands_reused_wall_interpolate_store_float_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_bands_reused_wall_interpolate_table_lookup_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_bands_reused_wall_interpolate_table_shift_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_bands_reused_texture_clipping_count_'] = 'sptex'
OBJECT_NAMES['drawsprite_wall_loop_store_reciprocal_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_loop_load_integer_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_loop_sign_carry_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_loop_store_float_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_loop_table_lookup_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_loop_table_shift_'] = 'spwint'
OBJECT_NAMES['drawsprite_wall_loop_sign_and_numerator_'] = 'spwint'
OBJECT_NAMES['drawsprite_clear_short_count_'] = 'mwtail'
OBJECT_NAMES['drawsprite_clear_odd_byte_'] = 'mwtail'
OBJECT_NAMES['drawsprite_clear_word_count_'] = 'mwtail'
OBJECT_NAMES['drawsprite_clear_after_byte_'] = 'mwtail'
OBJECT_NAMES['drawsprite_clear_after_word_'] = 'mwtail'
OBJECT_NAMES['drawsprite_clear_split_count_'] = 'mwtail'
OBJECT_NAMES['drawsprite_clear_tail_word_'] = 'mwtail'
OBJECT_NAMES['drawsprite_clear_tail_byte_'] = 'mwtail'
OBJECT_NAMES['drawmasks_projection_'] = 'drawproj'
OBJECT_NAMES['drawmasks_copybuf_count_setup_'] = 'drawproj'
OBJECT_NAMES['drawmasks_copybuf_source_setup_'] = 'drawproj'
OBJECT_NAMES['drawmasks_sort_exit_and_draw_checks_'] = 'drawproj'
OBJECT_NAMES['drawmasks_horizontal_bounds_checks_'] = 'drawproj'
OBJECT_NAMES['drawmasks_compaction_exit_'] = 'drawproj'
OBJECT_NAMES.update(dict.fromkeys((
    'ipx_missing_driver_guard_', 'ipx_context_driver_probe_args_',
    'ipx_context_driver_probe_result_', 'ipx_context_allocate_layout_',
    'ipx_context_packet_indices_', 'ipx_context_interrupt_args_', 'ipx_context_peer_id_',
    'ipx_context_simulate_packet_',
    'ipx_context_socket_failure_', 'ipx_context_socket_open_args_',
    'ipx_context_peer_receive_setup_', 'ipx_context_receive_ecb_tail_'), 'serialin'))
OBJECT_NAMES['level_encounter_exit_'] = 'encexit'
OBJECT_NAMES.update(dict.fromkeys(('encounter_entry_save_', 'encounter_initialize_',
                                  'encounter_release_frame_', 'encounter_restore_return_'), 'encexit'))
OBJECT_NAMES.update(dict.fromkeys(('encounter_latch_', 'encounter_latch_index_',
                                  'encounter_latch_zero_', 'encounter_latch_tag_',
                                  'encounter_update_second_actor_'), 'enclatch'))
OBJECT_NAMES.update({name: OBJECT_NAMES[origin]
                     for name, (_, origin) in WALLSCAN_SHARED_C.items()})
OBJECT_NAMES.update({name: OBJECT_NAMES[origin]
                     for name, (_, origin, _, _) in WALLSCAN_SHARED_C_SUBSLICES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'wallscan_save_planar_lane_',
    'wallscan_read_planar_lane_',
    'wallscan_setup_opaque_rasterizer_',
), 'owsetup'))
OBJECT_NAMES.update(dict.fromkeys((
    'wallscan_reset_clip_column_',
    'wallscan_clip_column_open_',
    'wallscan_clip_column_in_range_',
    'wallscan_linear_column_address_',
    'wallscan_initial_top_row_',
    'wallscan_sign_initial_top_row_',
    'wallscan_initial_bottom_row_',
    'wallscan_sign_initial_bottom_row_',
    'wallscan_save_initial_bottom_',
    'wallscan_first_group_column_',
    'wallscan_reset_group_mask_',
    'wallscan_group_top_pointer_',
    'wallscan_read_group_top_',
    'wallscan_sign_group_top_',
    'wallscan_group_bottom_column_',
    'wallscan_group_bottom_pointer_',
    'wallscan_read_group_bottom_',
    'wallscan_sign_group_bottom_',
    'wallscan_mark_group_lane_hidden_',
    'wallscan_test_group_lanes_',
    'wallscan_remainder_top_row_',
    'wallscan_sign_remainder_top_row_',
    'wallscan_remainder_bottom_row_',
    'wallscan_sign_remainder_bottom_row_',
), 'owclip'))
OBJECT_NAMES.update(dict.fromkeys((
    'wallscan_read_column_shade_',
    'wallscan_stage_texture_x_',
    'wallscan_wrap_texture_x_',
    'wallscan_scale_texture_offset_',
    'wallscan_record_vertical_step_',
    'wallscan_stage_vertical_position_',
    'wallscan_read_texture_base_',
    'wallscan_read_raster_row_offset_',
    'wallscan_add_texture_base_',
    'wallscan_wrap_remainder_texture_x_',
    'wallscan_scale_remainder_texture_offset_',
    'wallscan_record_remainder_vertical_step_',
    'wallscan_draw_first_opaque_column_',
    'wallscan_draw_remainder_opaque_column_',
    'wallscan_draw_fallback_0_short_opaque_column_',
    'wallscan_draw_fallback_1_short_opaque_column_',
    'wallscan_draw_fallback_2_short_opaque_column_',
    'wallscan_draw_trailing_0_short_opaque_column_',
    'wallscan_draw_trailing_1_short_opaque_column_',
    'wallscan_draw_trailing_2_short_opaque_column_',
    'wallscan_draw_trailing_3_short_opaque_column_',
    'wallscan_draw_leading_opaque_lane_0_',
    'wallscan_draw_leading_opaque_lane_1_',
    'wallscan_draw_leading_opaque_lane_2_',
    'wallscan_draw_leading_opaque_lane_3_',
    'wallscan_draw_shared_opaque_rows_',
), 'owraster'))
OBJECT_NAMES.update(dict.fromkeys((
    'wallscan_save_opaque_group_top_',
    'wallscan_make_opaque_group_bottom_inclusive_',
    'wallscan_save_opaque_group_bottom_',
    'wallscan_take_group_texture_column_',
    'wallscan_store_group_texture_',
    'wallscan_take_group_depth_column_',
    'wallscan_save_group_vertical_step_',
    'wallscan_read_relative_group_top_',
    'wallscan_project_group_top_',
    'wallscan_publish_group_texel_position_',
    'wallscan_next_group_lane_',
    'wallscan_previous_group_column_',
    'wallscan_test_group_clip_mask_',
    'wallscan_index_first_group_depth_',
    'wallscan_read_group_distance_',
    'wallscan_store_left_palette_',
    'wallscan_test_group_outer_lanes_',
    'wallscan_index_first_inner_depth_',
    'wallscan_offset_first_inner_depth_',
    'wallscan_read_second_inner_column_',
    'wallscan_publish_first_inner_palette_',
    'wallscan_publish_group_bottom_',
    'wallscan_test_lane_zero_clipped_',
    'wallscan_test_lane_one_clipped_',
    'wallscan_test_lane_two_clipped_',
    'wallscan_test_lane_three_clipped_',
), 'owgroup'))
OBJECT_NAMES.update(dict.fromkeys((
    'wallscan_save_remainder_top_',
    'wallscan_load_remainder_lower_',
    'wallscan_stage_remainder_depth_',
    'wallscan_load_remainder_texture_columns_',
    'wallscan_apply_remainder_palette_',
    'wallscan_load_remainder_panning_',
    'wallscan_save_remainder_texture_',
    'wallscan_load_remainder_divisor_',
    'wallscan_subtract_remainder_horizon_',
    'wallscan_prepare_remainder_draw_',
    'wallscan_load_remainder_step_',
    'wallscan_stage_remainder_raster_',
    'wallscan_load_remainder_advance_',
    'wallscan_advance_remainder_column_',
    'wallscan_advance_remainder_destination_',
    'wallscan_save_remainder_location_',
    'wallscan_load_planar_bit_',
    'wallscan_advance_planar_bit_',
    'wallscan_load_planar_first_column_',
    'wallscan_test_last_plane_',
    'wallscan_call_timer_and_release_frame_',
), 'owrem'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_initialize_bunch_scan_',
    'drawalls_bunch_sector_pointer_',
    'drawalls_initialize_plane_state_',
    'drawalls_project_ceiling_sector_',
    'drawalls_project_ceiling_target_',
    'drawalls_project_ceiling_direction_',
    'drawalls_project_ceiling_call_',
    'drawalls_project_floor_inputs_',
    'drawalls_project_floor_call_',
    'drawalls_fold_floor_mask_',
    'drawalls_test_next_plane_scan_',
    'drawalls_test_ceiling_clipped_',
), 'bunchent'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_choose_ceiling_kind_',
    'drawalls_ceiling_planarity_',
    'drawalls_floor_clip_mask_',
    'drawalls_read_floor_kind_',
    'drawalls_choose_floor_kind_',
    'drawalls_read_floor_planarity_',
    'drawalls_floor_planarity_',
    'drawalls_ceiling_direction_',
    'drawalls_floor_direction_',
    'drawalls_slope_ceiling_sector_',
    'drawalls_slope_ceiling_last_scan_',
    'drawalls_slope_ceiling_first_scan_',
    'drawalls_slope_ceiling_horizontal_bounds_',
    'drawalls_slope_ceiling_call_',
    'drawalls_flat_ceiling_sector_',
    'drawalls_flat_ceiling_last_scan_',
    'drawalls_flat_ceiling_first_scan_',
    'drawalls_flat_ceiling_horizontal_bounds_',
    'drawalls_flat_ceiling_call_',
    'drawalls_slope_floor_sector_',
    'drawalls_slope_floor_last_scan_',
    'drawalls_slope_floor_first_scan_',
    'drawalls_slope_floor_horizontal_bounds_',
    'drawalls_slope_floor_call_',
    'drawalls_flat_floor_sector_',
    'drawalls_flat_floor_last_scan_',
    'drawalls_flat_floor_first_scan_',
    'drawalls_flat_floor_horizontal_bounds_',
    'drawalls_flat_floor_call_',
), 'bunchsel'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_parallax_ceiling_saved_horizon_',
    'drawalls_parallax_ceiling_horizon_delta_',
    'drawalls_parallax_ceiling_scaled_horizon_',
    'drawalls_parallax_ceiling_style_',
    'drawalls_parallax_floor_saved_horizon_',
    'drawalls_parallax_floor_horizon_delta_',
    'drawalls_parallax_floor_scaled_horizon_',
    'drawalls_parallax_floor_style_',
    'drawalls_parallax_floor_visibility_',
), 'bunchpar'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_visibility_byte_',
    'drawalls_ceiling_visibility_test_',
    'drawalls_ceiling_visibility_low_byte_',
    'drawalls_ceiling_visibility_inputs_',
    'drawalls_ceiling_visibility_store_',
    'drawalls_ceiling_panning_',
    'drawalls_ceiling_animation_',
    'drawalls_ceiling_packed_height_shift_',
    'drawalls_floor_visibility_byte_',
    'drawalls_floor_visibility_test_',
    'drawalls_floor_visibility_low_byte_',
    'drawalls_floor_visibility_inputs_',
    'drawalls_floor_visibility_store_',
    'drawalls_floor_panning_',
    'drawalls_floor_y_panning_store_',
    'drawalls_floor_animation_',
    'drawalls_floor_packed_height_shift_',
), 'bunchtx'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_parallax_ceiling_height_origin_inputs_',
    'drawalls_parallax_ceiling_shift_origin_',
    'drawalls_parallax_ceiling_shift_scale_',
    'drawalls_parallax_ceiling_save_coordinates_',
    'drawalls_parallax_ceiling_test_vertical_flip_',
    'drawalls_parallax_ceiling_prepare_flip_scale_',
    'drawalls_parallax_ceiling_prepare_flip_origin_',
    'drawalls_parallax_ceiling_flip_scale_',
    'drawalls_parallax_ceiling_flip_origin_',
    'drawalls_parallax_ceiling_store_flipped_scale_',
    'drawalls_parallax_ceiling_store_flipped_origin_',
    'drawalls_parallax_ceiling_sky_index_',
    'drawalls_parallax_floor_height_origin_inputs_',
    'drawalls_parallax_floor_shift_origin_',
    'drawalls_parallax_floor_shift_scale_',
    'drawalls_parallax_floor_save_coordinates_',
    'drawalls_parallax_floor_test_vertical_flip_',
    'drawalls_parallax_floor_prepare_flip_scale_',
    'drawalls_parallax_floor_prepare_flip_origin_',
    'drawalls_parallax_floor_flip_scale_',
    'drawalls_parallax_floor_flip_origin_',
    'drawalls_parallax_floor_store_flipped_scale_',
    'drawalls_parallax_floor_store_flipped_origin_',
    'drawalls_parallax_floor_sky_index_',
), 'bunchxyz'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_sky_record_scan_',
    'drawalls_ceiling_sky_test_remaining_columns_',
    'drawalls_ceiling_sky_read_initial_sky_angle_',
    'drawalls_ceiling_sky_read_sky_range_',
    'drawalls_ceiling_sky_same_tile_test_',
    'drawalls_ceiling_sky_uniform_run_arguments_',
    'drawalls_ceiling_sky_begin_runs_',
    'drawalls_ceiling_sky_column_limit_',
    'drawalls_ceiling_sky_read_column_angle_',
    'drawalls_ceiling_sky_select_column_picture_',
    'drawalls_ceiling_sky_changed_run_arguments_',
    'drawalls_ceiling_sky_changed_run_end_',
    'drawalls_ceiling_sky_changed_run_start_',
    'drawalls_ceiling_sky_draw_changed_run_',
    'drawalls_ceiling_sky_update_run_',
    'drawalls_ceiling_sky_advance_column_',
    'drawalls_ceiling_sky_test_final_run_',
    'drawalls_ceiling_sky_final_run_arguments_',
    'drawalls_ceiling_sky_load_base_picture_',
    'drawalls_ceiling_sky_restore_base_picture_',
    'drawalls_floor_sky_record_scan_',
    'drawalls_floor_sky_test_remaining_columns_',
    'drawalls_floor_sky_read_initial_sky_angle_',
    'drawalls_floor_sky_read_sky_range_',
    'drawalls_floor_sky_same_tile_test_',
    'drawalls_floor_sky_uniform_run_arguments_',
    'drawalls_floor_sky_begin_runs_',
    'drawalls_floor_sky_column_limit_',
    'drawalls_floor_sky_read_column_angle_',
    'drawalls_floor_sky_select_column_picture_',
    'drawalls_floor_sky_changed_run_arguments_',
    'drawalls_floor_sky_changed_run_values_',
    'drawalls_floor_sky_changed_run_end_',
    'drawalls_floor_sky_changed_run_start_',
    'drawalls_floor_sky_draw_changed_run_',
    'drawalls_floor_sky_update_run_',
    'drawalls_floor_sky_advance_column_',
    'drawalls_floor_sky_test_final_run_',
    'drawalls_floor_sky_final_run_arguments_',
    'drawalls_floor_sky_draw_final_run_',
    'drawalls_floor_sky_load_base_picture_',
    'drawalls_floor_sky_restore_base_picture_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_parallax_neighbor_',
    'drawalls_ceiling_parallax_neighbor_flags_',
    'drawalls_ceiling_parallax_one_way_',
    'drawalls_ceiling_parallax_left_bound_test_',
    'drawalls_ceiling_parallax_left_bound_',
    'drawalls_ceiling_parallax_angle_table_test_',
    'drawalls_ceiling_parallax_begin_projection_',
    'drawalls_ceiling_parallax_perspective_inputs_',
    'drawalls_ceiling_parallax_perspective_angle_',
    'drawalls_ceiling_parallax_projected_column_',
    'drawalls_ceiling_parallax_projection_limit_',
    'drawalls_ceiling_parallax_begin_table_',
    'drawalls_ceiling_parallax_view_and_table_angle_',
    'drawalls_ceiling_parallax_wrap_table_angle_',
    'drawalls_ceiling_parallax_next_angle_column_',
    'drawalls_ceiling_parallax_table_column_',
    'drawalls_ceiling_parallax_table_limit_',
    'drawalls_floor_parallax_neighbor_',
    'drawalls_floor_parallax_neighbor_flags_',
    'drawalls_floor_parallax_neighbor_flag_test_',
    'drawalls_floor_parallax_one_way_',
    'drawalls_floor_parallax_left_bound_test_',
    'drawalls_floor_parallax_left_bound_',
    'drawalls_floor_parallax_angle_table_test_',
    'drawalls_floor_parallax_begin_projection_',
    'drawalls_floor_parallax_perspective_inputs_',
    'drawalls_floor_parallax_perspective_angle_',
    'drawalls_floor_parallax_projected_column_',
    'drawalls_floor_parallax_projection_limit_',
    'drawalls_floor_parallax_begin_table_',
    'drawalls_floor_parallax_view_and_table_angle_',
    'drawalls_floor_parallax_sum_table_angle_',
    'drawalls_floor_parallax_wrap_table_angle_',
    'drawalls_floor_parallax_next_angle_column_',
    'drawalls_floor_parallax_table_column_',
    'drawalls_floor_parallax_table_limit_',
), 'bunchang'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_parallax_depth_mode_',
    'drawalls_ceiling_parallax_depth_cosine_inputs_',
    'drawalls_ceiling_parallax_depth_cosine_store_',
    'drawalls_ceiling_parallax_depth_flat_value_',
    'drawalls_ceiling_parallax_depth_flat_left_',
    'drawalls_ceiling_parallax_depth_flat_right_',
    'drawalls_ceiling_parallax_depth_flat_fill_bounds_',
    'drawalls_ceiling_parallax_depth_next_scan_',
    'drawalls_floor_parallax_depth_mode_',
    'drawalls_floor_parallax_depth_cosine_inputs_',
    'drawalls_floor_parallax_depth_cosine_store_',
    'drawalls_floor_parallax_depth_flat_value_',
    'drawalls_floor_parallax_depth_flat_left_',
    'drawalls_floor_parallax_depth_flat_right_',
    'drawalls_floor_parallax_depth_flat_fill_bounds_',
    'drawalls_floor_parallax_depth_next_scan_',
), 'bunchdep'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_bound_scan_',
    'drawalls_ceiling_bound_',
    'drawalls_floor_bound_',
    'drawalls_ceiling_last_angle_',
    'drawalls_ceiling_angle_difference_',
    'drawalls_ceiling_same_picture_',
    'drawalls_floor_angle_difference_',
    'drawalls_floor_same_picture_',
    'drawalls_ceiling_uniform_last_',
    'drawalls_floor_uniform_last_',
    'drawalls_ceiling_has_column_',
    'drawalls_floor_has_column_',
    'drawalls_ceiling_next_picture_',
    'drawalls_floor_picture_index_',
    'drawalls_floor_tile_offset_',
    'drawalls_floor_next_picture_',
), 'bunchgap'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_first_wall_scan_',
    'drawalls_right_bound_',
    'drawalls_right_clip_test_',
    'drawalls_clip_search_start_',
    'drawalls_clip_column_test_',
    'drawalls_clip_search_limit_',
    'drawalls_clip_search_result_',
    'drawalls_prepare_wall_neighbor_',
    'drawalls_pick_left_bound_',
    'drawalls_pick_right_bound_',
    'drawalls_pick_above_opening_',
    'drawalls_publish_upper_pick_',
    'drawalls_pick_below_opening_',
    'drawalls_publish_lower_pick_',
    'drawalls_pick_neighbor_test_',
    'drawalls_publish_solid_pick_',
), 'bunchwal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_solid_wall_neighbor_guard_',
    'drawalls_solid_wall_select_tile_',
    'drawalls_solid_wall_texture_panning_',
    'drawalls_solid_wall_animate_tile_',
    'drawalls_solid_wall_load_lighting_',
    'drawalls_solid_wall_visibility_gate_',
    'drawalls_solid_wall_visibility_bias_input_',
    'drawalls_solid_wall_visibility_multiplier_',
    'drawalls_solid_wall_store_visibility_',
    'drawalls_solid_wall_palette_',
    'drawalls_solid_wall_full_scale_',
    'drawalls_solid_wall_repeat_scale_input_',
    'drawalls_solid_wall_apply_repeat_scale_',
    'drawalls_solid_wall_anchor_ceiling_',
    'drawalls_solid_wall_anchor_floor_',
    'drawalls_solid_wall_vertical_pan_',
    'drawalls_solid_wall_vertical_flip_',
    'drawalls_solid_wall_prep_columns_guard_',
    'drawalls_solid_wall_prep_columns_',
    'drawalls_solid_wall_raster_texture_columns_',
    'drawalls_solid_wall_raster_clip_bounds_',
    'drawalls_solid_wall_raster_left_edge_',
    'drawalls_solid_wall_raster_depth_columns_',
    'drawalls_solid_wall_raster_right_edge_',
    'drawalls_solid_wall_clip_first_column_',
    'drawalls_solid_wall_raster_call_',
    'drawalls_solid_wall_closed_top_',
    'drawalls_solid_wall_clip_column_open_',
    'drawalls_solid_wall_clip_close_column_',
    'drawalls_solid_wall_record_occlusion_',
), 'bunchsol'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_portal_neighbor_height_',
    'drawalls_portal_neighbor_slopes_',
    'drawalls_portal_compare_slopes_',
    'drawalls_portal_closed_test_',
    'drawalls_portal_record_closed_',
    'drawalls_portal_clear_closed_',
    'drawalls_portal_mask_test_',
    'drawalls_portal_queue_masked_',
    'drawalls_portal_own_ceiling_parallax_',
    'drawalls_portal_neighbor_ceiling_parallax_',
    'drawalls_portal_test_ceiling_parallax_',
    'drawalls_portal_ceiling_height_order_',
    'drawalls_portal_combine_ceiling_flags_',
    'drawalls_portal_test_ceiling_slopes_',
    'drawalls_portal_clip_left_edge_',
    'drawalls_portal_open_column_',
    'drawalls_portal_raised_top_',
    'drawalls_portal_clip_top_',
    'drawalls_portal_decrement_visible_',
    'drawalls_portal_compare_updated_ceiling_',
    'drawalls_portal_test_updated_portal_',
), 'bunchprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_portal_profile_capacity_',
    'drawalls_portal_profile_stage_',
    'drawalls_portal_profile_advance_index_',
    'drawalls_portal_profile_advance_write_',
    'drawalls_portal_profile_append_',
    'drawalls_portal_profile_project_top_',
    'drawalls_portal_profile_sample_clip_limit_',
    'drawalls_portal_profile_clamp_top_',
    'drawalls_portal_profile_advance_column_',
    'drawalls_portal_profile_limit_column_',
    'drawalls_portal_profile_pick_mode_',
    'drawalls_portal_profile_pick_left_',
    'drawalls_portal_profile_pick_height_',
), 'bunchpro'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_upper_wall_clear_tile_',
    'drawalls_upper_wall_scale_inputs_',
    'drawalls_upper_wall_scale_and_anchor_',
    'drawalls_upper_wall_neighbor_anchor_',
    'drawalls_upper_wall_own_anchor_',
    'drawalls_upper_wall_vertical_pan_',
    'drawalls_upper_wall_vertical_flip_',
    'drawalls_upper_wall_prep_guard_',
    'drawalls_upper_wall_prep_columns_',
    'drawalls_upper_wall_draw_push_texture_',
    'drawalls_upper_wall_draw_edge_arguments_',
    'drawalls_upper_wall_draw_push_depth_',
    'drawalls_upper_wall_draw_right_',
    'drawalls_upper_wall_draw_call_',
    'drawalls_upper_wall_top_clip_pair_',
    'drawalls_upper_wall_top_clip_test_',
    'drawalls_upper_wall_top_clip_store_',
    'drawalls_upper_wall_clip_decrement_',
    'drawalls_upper_wall_camera_compare_',
    'drawalls_upper_wall_stage_profile_',
    'drawalls_upper_wall_record_profile_',
    'drawalls_upper_wall_account_profile_',
), 'bunchupr'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_portal_own_parallax_',
    'drawalls_lower_portal_neighbor_parallax_',
    'drawalls_lower_portal_test_parallax_',
    'drawalls_lower_portal_floor_height_',
    'drawalls_lower_portal_floor_slopes_',
    'drawalls_lower_portal_clip_open_',
    'drawalls_lower_portal_clip_lower_',
    'drawalls_lower_portal_clip_store_',
    'drawalls_lower_portal_decrement_',
    'drawalls_lower_portal_compare_clipped_floor_',
    'drawalls_lower_portal_profile_type_',
    'drawalls_lower_portal_profile_source_',
    'drawalls_lower_portal_project_floor_',
    'drawalls_lower_portal_sample_floor_',
    'drawalls_lower_portal_clamp_floor_',
    'drawalls_lower_portal_projection_limit_',
    'drawalls_lower_portal_pick_left_',
    'drawalls_lower_portal_pick_height_',
    'drawalls_lower_portal_pick_wall_',
    'drawalls_lower_portal_other_side_',
    'drawalls_lower_portal_read_other_side_',
    'drawalls_lower_portal_publish_other_side_',
    'drawalls_lower_portal_finish_pick_',
), 'bunchlpr'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_wall_opposite_tile_',
    'drawalls_lower_wall_opposite_lighting_',
    'drawalls_lower_wall_own_lighting_',
    'drawalls_lower_wall_complement_shift_',
    'drawalls_lower_wall_neighbor_anchor_',
    'drawalls_lower_wall_own_anchor_',
    'drawalls_lower_wall_prep_guard_',
    'drawalls_lower_wall_prep_columns_',
    'drawalls_lower_wall_push_texture_',
    'drawalls_lower_wall_draw_edges_',
    'drawalls_lower_wall_push_depth_',
    'drawalls_lower_wall_draw_right_',
    'drawalls_lower_wall_draw_call_',
    'drawalls_lower_wall_clip_pair_',
    'drawalls_lower_wall_clip_gate_',
    'drawalls_lower_wall_clip_edge_',
    'drawalls_lower_wall_camera_floor_',
    'drawalls_lower_wall_profile_capacity_',
    'drawalls_lower_wall_profile_type_',
), 'bunchlow'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_one_way_wall_active_',
    'drawalls_one_way_wall_overtile_',
    'drawalls_one_way_wall_lighting_',
    'drawalls_one_way_wall_visibility_test_',
    'drawalls_one_way_wall_visibility_load_',
    'drawalls_one_way_wall_visibility_factor_',
    'drawalls_one_way_wall_visibility_store_',
    'drawalls_one_way_wall_scale_bits_',
    'drawalls_one_way_wall_scale_inputs_',
    'drawalls_one_way_wall_scale_and_anchor_',
    'drawalls_one_way_wall_neighbor_ceiling_anchor_',
    'drawalls_one_way_wall_vertical_pan_',
    'drawalls_one_way_wall_record_occluder_',
    'drawalls_one_way_wall_pick_left_',
    'drawalls_one_way_wall_publish_pick_',
), 'bunchone'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_wall_tail_visible_count_',
    'drawalls_wall_tail_neighbor_bitset_',
    'drawalls_wall_tail_right_clip_',
    'drawalls_wall_tail_scan_right_edge_',
    'drawalls_wall_tail_scan_left_edge_',
    'drawalls_wall_tail_restore_occluder_state_',
), 'bunchtal'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_sector_gate_',
    'getzrange_missing_output_',
    'getzrange_margin_and_left_',
    'getzrange_floor_output_',
    'getzrange_bounds_',
    'getzrange_push_floor_arg_',
    'getzrange_finish_y_bounds_',
    'getzrange_query_slope_',
    'getzrange_record_initial_hits_',
    'getzrange_load_sector_walls_',
    'getzrange_wall_base_',
    'getzrange_save_initial_wall_',
    'getzrange_wall_pointer_',
    'getzrange_load_neighbor_',
), 'zrangent'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_wall_endpoint_',
    'getzrange_left_first_',
    'getzrange_left_second_',
    'getzrange_right_first_',
    'getzrange_right_second_',
    'getzrange_top_first_',
    'getzrange_top_second_',
    'getzrange_bottom_first_',
    'getzrange_bottom_second_',
    'getzrange_facing_cross_',
    'getzrange_y_edge_test_',
    'getzrange_y_min_edge_',
    'getzrange_y_max_edge_',
    'getzrange_y_edge_projection_',
    'getzrange_x_edge_test_',
    'getzrange_x_max_edge_',
    'getzrange_x_min_edge_',
    'getzrange_edge_cross_test_',
    'getzrange_default_clip_',
    'getzrange_default_wall_flag_',
    'getzrange_projectile_clip_',
    'getzrange_projectile_wall_flag_',
    'getzrange_projectile_flag_test_',
    'getzrange_load_neighbor_sector_',
), 'zrangewl'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_ceiling_parallax_',
    'getzrange_ceiling_clearance_',
    'getzrange_floor_flags_',
    'getzrange_floor_parallax_',
    'getzrange_floor_clearance_',
    'getzrange_queue_begin_',
    'getzrange_queue_match_',
    'getzrange_queue_previous_',
    'getzrange_queue_active_',
    'getzrange_queue_found_',
    'getzrange_queue_append_',
    'getzrange_inner_left_',
    'getzrange_inner_left_other_',
    'getzrange_inner_right_',
    'getzrange_inner_right_other_',
    'getzrange_inner_top_',
    'getzrange_inner_top_other_',
    'getzrange_inner_bottom_',
    'getzrange_inner_bottom_other_',
    'getzrange_y_cross_shift_',
    'getzrange_y_cross_add_',
    'getzrange_y_cross_subtract_',
    'getzrange_x_cross_shift_',
    'getzrange_x_cross_subtract_',
    'getzrange_x_cross_add_',
    'getzrange_inner_cross_compare_',
    'getzrange_get_slope_',
    'getzrange_improve_ceiling_',
    'getzrange_compare_floor_',
    'getzrange_improve_floor_',
    'getzrange_publish_floor_hit_',
    'getzrange_next_wall_',
    'getzrange_next_wall_address_',
    'getzrange_save_next_wall_',
    'getzrange_wall_limit_',
    'getzrange_next_sector_',
    'getzrange_sector_limit_',
), 'zrangeng'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_sprite_begin_sectors_',
    'getzrange_sprite_sector_head_',
    'getzrange_sprite_sprite_stride_',
    'getzrange_sprite_sprite_address_',
    'getzrange_sprite_clip_type_',
    'getzrange_sprite_default_flags_',
    'getzrange_sprite_projectile_flags_',
    'getzrange_sprite_alignment_',
    'getzrange_sprite_face_alignment_',
    'getzrange_sprite_face_x_range_',
    'getzrange_sprite_face_x_sign_',
    'getzrange_sprite_face_x_abs_',
    'getzrange_sprite_face_x_compare_',
    'getzrange_sprite_face_y_delta_',
    'getzrange_sprite_face_y_sign_',
    'getzrange_sprite_face_y_abs_',
    'getzrange_sprite_face_y_compare_',
    'getzrange_sprite_height_',
    'getzrange_sprite_centering_',
    'getzrange_sprite_vertical_offset_gate_',
    'getzrange_sprite_vertical_offset_',
    'getzrange_sprite_bounds_',
), 'zrangefs'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_sprite_wall_offset_',
    'getzrange_sprite_wall_axes_',
    'getzrange_sprite_wall_start_x_',
    'getzrange_sprite_wall_finish_x_',
    'getzrange_sprite_wall_start_y_',
    'getzrange_sprite_wall_segment_pushes_',
    'getzrange_sprite_wall_segment_first_x_',
    'getzrange_sprite_wall_segment_last_x_',
    'getzrange_sprite_wall_segment_call_',
    'getzrange_sprite_wall_vertical_offset_',
    'getzrange_sprite_wall_publish_bounds_',
), 'zrangews'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_sprite_floor_plane_',
    'getzrange_sprite_floor_side_',
    'getzrange_sprite_floor_offsets_',
    'getzrange_sprite_floor_x_flip_',
    'getzrange_sprite_floor_y_flip_',
    'getzrange_sprite_floor_axes_',
    'getzrange_sprite_floor_dimensions_',
    'getzrange_sprite_floor_corner_basis_',
), 'zrangefl'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_finish_floor_corner_x_56b5e_',
    'getzrange_finish_floor_corner_y_56b8f_',
    'getzrange_project_floor_sprite_width_y_56bb4_',
    'getzrange_scale_floor_sprite_height_56bc0_',
    'getzrange_finish_floor_side_x_56bde_',
    'getzrange_finish_floor_side_y_56c09_',
    'getzrange_prepare_floor_margin_x_56c23_',
    'getzrange_prepare_floor_margin_y_56c52_',
    'getzrange_floor_load_corner0_x_56c6d_',
    'getzrange_expand_floor_corners_01_56c77_',
    'getzrange_floor_add_margin_x_56c83_',
    'getzrange_expand_floor_corners_01_56c85_',
    'getzrange_floor_load_corner3_x_56c91_',
    'getzrange_expand_floor_corners_23_56c95_',
    'getzrange_floor_add_margin_y_56c99_',
    'getzrange_expand_floor_corners_23_56c9b_',
    'getzrange_floor_load_corner3_y_56ca5_',
    'getzrange_floor_edge01_crosses_axis_56ca9_',
    'getzrange_floor_sub_margin_x_56cab_',
    'getzrange_floor_edge01_crosses_axis_56cad_',
    'getzrange_floor_edge01_crosses_axis_56cb3_',
    'getzrange_floor_edge01_changes_quadrant_56cb7_',
    'getzrange_test_floor_edge01_56cc1_',
    'getzrange_floor_edge01_on_positive_side_56ced_',
    'getzrange_toggle_floor_sprite_overlap_56cf4_',
    'getzrange_floor_edge12_crosses_axis_56cfc_',
    'getzrange_floor_edge12_crosses_axis_56d02_',
    'getzrange_floor_edge12_changes_quadrant_56d06_',
    'getzrange_floor_edge12_changes_quadrant_56d0a_',
    'getzrange_test_floor_edge12_56d10_',
    'getzrange_test_floor_edge12_56d1b_',
    'getzrange_test_floor_edge12_56d1e_',
    'getzrange_floor_edge12_on_positive_side_56d35_',
    'getzrange_toggle_floor_sprite_overlap_56d39_',
    'getzrange_floor_edge23_crosses_axis_56d41_',
    'getzrange_floor_edge23_changes_quadrant_56d4f_',
    'getzrange_test_floor_edge23_56d5d_',
    'getzrange_test_floor_edge23_56d61_',
    'getzrange_test_floor_edge23_56d64_',
    'getzrange_floor_edge23_on_positive_side_56d8d_',
    'getzrange_toggle_floor_sprite_overlap_56d94_',
    'getzrange_floor_edge30_crosses_axis_56d9c_',
    'getzrange_floor_edge30_crosses_axis_56da2_',
    'getzrange_floor_edge30_changes_quadrant_56da6_',
    'getzrange_floor_edge30_changes_quadrant_56dae_',
    'getzrange_test_floor_edge30_56db4_',
    'getzrange_test_floor_edge30_56db8_',
    'getzrange_test_floor_edge30_56dbb_',
    'getzrange_test_floor_edge30_56dd0_',
    'getzrange_floor_edge30_on_positive_side_56de4_',
    'getzrange_toggle_floor_sprite_overlap_56deb_',
), 'zrangeqd'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_sprite_overlaps_56df3_',
    'getzrange_sprite_ceiling_z_56dfd_',
    'getzrange_sprite_below_ceiling_56e04_',
    'getzrange_sprite_tightens_ceiling_56e08_',
    'getzrange_sprite_accept_ceiling_56e13_',
    'getzrange_sprite_above_floor_56e27_',
    'getzrange_sprite_tightens_floor_56e32_',
    'getzrange_sprite_accept_floor_56e3d_',
    'getzrange_sprite_accept_ceiling_56e4a_',
    'getzrange_advance_sprite_56e51_',
    'getzrange_advance_sprite_sector_56e6d_',
), 'zrangefn'))
OBJECT_NAMES.update(dict.fromkeys((
    'clipmove_save_arguments_',
    'clipmove_initial_goal_',
    'clipmove_build_wall_mask_',
    'clipmove_build_lines_call_',
    'clipmove_initialize_trace_state_',
    'clipmove_trace_line_',
), 'clipent'))
OBJECT_NAMES.update(dict.fromkeys((
    'clipmove_sign_extend_line_',
    'clipmove_end_x_',
    'clipmove_line_endpoints_',
    'clipmove_x_delta_',
    'clipmove_length_squared_',
    'clipmove_projection_dot_',
    'clipmove_projection_dividend_parts_',
    'clipmove_x_projection_operands_',
    'clipmove_projected_x_',
    'clipmove_projected_y_',
    'clipmove_movement_direction_',
    'clipmove_prior_clip_x_direction_',
    'clipmove_prior_y_start_',
    'clipmove_prior_direction_test_',
), 'clipproj'))
OBJECT_NAMES.update(dict.fromkeys((
    'clipmove_keep_goal_away_from_line_',
    'clipmove_goal_deltas_',
    'clipmove_load_hit_y_',
    'clipmove_extend_goal_deltas_',
    'clipmove_store_first_hit_',
    'clipmove_store_trace_',
    'clipmove_store_position_',
    'clipmove_trace_hit_sign_',
    'clipmove_trace_budget_sign_',
    'clipmove_candidate_cursor_zero_',
    'clipmove_clip_list_inside_',
    'clipmove_store_clip_list_sector_',
    'clipmove_candidate_cursor_increment_',
    'clipmove_candidate_cursor_compare_',
    'clipmove_sector_search_defaults_',
), 'clipstr'))
OBJECT_NAMES.update(dict.fromkeys((
    'clipmove_inside_y_pointer_',
    'clipmove_sector_index_',
    'clipmove_scan_containing_sector_',
    'clipmove_ceiling_slope_test_',
    'clipmove_fetch_ceiling_height_',
    'clipmove_sloped_ceiling_distance_',
    'clipmove_flat_ceiling_distance_',
    'clipmove_below_ceiling_',
    'clipmove_ceiling_nearest_test_',
    'clipmove_floor_flag_load_',
    'clipmove_floor_slope_test_',
    'clipmove_fetch_floor_height_',
    'clipmove_sloped_floor_distance_',
    'clipmove_flat_floor_z_pointer_',
    'clipmove_flat_floor_height_',
    'clipmove_flat_floor_distance_',
    'clipmove_below_floor_',
    'clipmove_store_inside_sector_',
    'clipmove_floor_nearest_test_',
    'clipmove_store_nearest_sector_',
    'clipmove_sector_iteration_',
    'clipmove_hit_result_',
), 'clipsect'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_initialize_count_',
    'getcliplines_midpoint_',
    'getcliplines_squared_distance_',
    'getcliplines_wall_spacing_',
    'getcliplines_negative_distance_',
    'getcliplines_absolute_distance_',
    'getcliplines_sqrt_scaling_gate_',
    'getcliplines_sqrt_input_scale_',
    'getcliplines_sqrt_shift_input_',
    'getcliplines_sqrt_shift_result_',
    'getcliplines_search_radius_',
    'getcliplines_search_box_',
    'getcliplines_current_sector_',
    'getcliplines_wall_sector_gate_',
    'getcliplines_sector_walls_',
    'getcliplines_wall_endpoints_',
    'getcliplines_wall_left_gate_',
    'getcliplines_wall_right_start_gate_',
    'getcliplines_wall_right_end_gate_',
    'getcliplines_wall_top_start_gate_',
    'getcliplines_wall_top_end_gate_',
    'getcliplines_wall_bottom_coordinate_',
    'getcliplines_wall_bottom_start_gate_',
    'getcliplines_wall_bottom_end_gate_',
), 'gclentry'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_wall_end_x_',
    'getcliplines_wall_start_and_origin_y_',
    'getcliplines_wall_delta_x_',
    'getcliplines_wall_faces_origin_',
    'getcliplines_wall_horizontal_direction_',
    'getcliplines_wall_y_from_top_',
    'getcliplines_wall_y_from_bottom_',
    'getcliplines_wall_y_cross_product_',
    'getcliplines_wall_x_from_right_',
    'getcliplines_wall_subtract_start_x_',
    'getcliplines_wall_x_from_left_',
    'getcliplines_wall_crosses_box_',
    'getcliplines_wall_neighbor_gate_',
    'getcliplines_wall_default_block_',
    'getcliplines_wall_normal_mode_',
    'getcliplines_wall_normal_flag_',
    'getcliplines_wall_normal_block_',
    'getcliplines_wall_alternate_mode_',
    'getcliplines_wall_alternate_flag_',
    'getcliplines_wall_flag_presence_',
    'getcliplines_wall_alternate_block_',
), 'gclface'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_neighbor_sector_and_editor_gate_',
    'getcliplines_intersection_wall_and_outputs_',
    'getcliplines_intersection_load_delta_y_',
    'getcliplines_intersection_z_direction_',
    'getcliplines_intersection_load_delta_x_and_origin_',
    'getcliplines_intersection_push_delta_y_',
    'getcliplines_intersection_origin_y_',
    'getcliplines_intersection_call_',
    'getcliplines_intersection_fallback_',
    'getcliplines_current_floor_height_',
    'getcliplines_neighbor_floor_args_',
    'getcliplines_neighbor_floor_height_',
    'getcliplines_floor_step_threshold_',
    'getcliplines_floor_parallax_gate_',
    'getcliplines_floor_clearance_gate_',
    'getcliplines_floor_blocked_',
    'getcliplines_ceiling_probe_gate_',
    'getcliplines_current_ceiling_height_',
    'getcliplines_neighbor_ceiling_args_',
    'getcliplines_neighbor_ceiling_height_',
    'getcliplines_ceiling_step_threshold_',
    'getcliplines_ceiling_flags_',
    'getcliplines_ceiling_parallax_gate_',
    'getcliplines_ceiling_clearance_gate_',
    'getcliplines_ceiling_blocked_',
    'getcliplines_portal_blocked_',
), 'gclport'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_vertical_move_sign_',
    'getcliplines_vertical_edge_negation_',
    'getcliplines_vertical_start_tag_',
    'getcliplines_vertical_start_save_tag_',
    'getcliplines_vertical_start_push_tag_',
    'getcliplines_vertical_start_x_',
    'getcliplines_vertical_start_offsets_',
    'getcliplines_vertical_start_add_',
    'getcliplines_vertical_end_arguments_',
    'getcliplines_vertical_end_push_tag_',
    'getcliplines_vertical_end_offsets_',
    'getcliplines_vertical_end_add_',
    'getcliplines_horizontal_move_sign_',
    'getcliplines_horizontal_edge_negation_',
    'getcliplines_horizontal_start_tag_and_offsets_',
    'getcliplines_horizontal_start_save_tag_',
    'getcliplines_horizontal_start_push_tag_',
    'getcliplines_horizontal_start_x_',
    'getcliplines_horizontal_start_add_',
    'getcliplines_horizontal_end_arguments_',
    'getcliplines_horizontal_end_push_tag_',
    'getcliplines_horizontal_end_y_base_',
    'getcliplines_horizontal_end_first_y_offset_',
    'getcliplines_horizontal_end_x_offset_',
    'getcliplines_horizontal_end_last_y_',
    'getcliplines_horizontal_end_add_',
    'getcliplines_wall_x_offset_direction_',
    'getcliplines_wall_x_offset_negation_',
    'getcliplines_wall_y_offset_direction_',
    'getcliplines_wall_y_offset_negation_',
    'getcliplines_offset_wall_tag_and_end_y_',
    'getcliplines_offset_wall_y_shift_',
    'getcliplines_offset_wall_y_coordinates_',
    'getcliplines_offset_wall_push_tag_',
    'getcliplines_offset_wall_read_x_shift_',
    'getcliplines_offset_wall_keep_x_shift_',
    'getcliplines_offset_wall_x_coordinates_',
    'getcliplines_offset_wall_add_',
    'getcliplines_queued_neighbor_lookup_',
    'getcliplines_queued_neighbor_comparison_',
    'getcliplines_queued_neighbor_previous_',
    'getcliplines_queued_neighbor_scan_',
    'getcliplines_queued_neighbor_found_',
    'getcliplines_queue_open_neighbor_',
    'getcliplines_advance_wall_',
    'getcliplines_wall_count_gate_',
    'getcliplines_advance_wall_sector_',
), 'gclwline'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_sprite_sector_cursor_start_',
    'getcliplines_first_sector_sprite_',
    'getcliplines_sprite_slot_offset_',
    'getcliplines_sprite_pointer_',
    'getcliplines_sprite_flags_and_mode_',
    'getcliplines_default_sprite_solid_mask_',
    'getcliplines_alternate_sprite_clip_mode_',
    'getcliplines_alternate_sprite_solid_mask_',
    'getcliplines_sprite_position_and_alignment_',
    'getcliplines_wall_alignment_dispatch_',
    'getcliplines_floor_alignment_dispatch_',
    'getcliplines_face_alignment_dispatch_',
    'getcliplines_face_box_left_',
    'getcliplines_face_box_right_',
    'getcliplines_face_box_top_',
    'getcliplines_face_box_bottom_',
    'getcliplines_face_tile_index_',
    'getcliplines_face_height_and_centering_flag_',
    'getcliplines_face_centered_z_',
    'getcliplines_face_uncentered_z_',
    'getcliplines_face_animation_offset_',
    'getcliplines_face_vertical_clearance_',
    'getcliplines_face_top_clearance_gate_',
    'getcliplines_face_vertical_line_radius_',
    'getcliplines_face_vertical_hit_arguments_',
    'getcliplines_face_horizontal_line_radius_',
    'getcliplines_face_horizontal_hit_arguments_',
), 'gclsprit'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_wall_sprite_height_and_centering_',
    'getcliplines_wall_sprite_animation_z_',
    'getcliplines_wall_sprite_clearance_',
    'getcliplines_wall_sprite_top_gate_',
    'getcliplines_wall_sprite_animation_x_',
    'getcliplines_wall_sprite_flip_x_',
    'getcliplines_wall_sprite_axis_x_',
    'getcliplines_wall_sprite_axis_y_',
    'getcliplines_wall_sprite_tile_width_',
    'getcliplines_wall_sprite_center_width_',
    'getcliplines_wall_sprite_read_axis_x_',
    'getcliplines_wall_sprite_width_argument_',
    'getcliplines_wall_sprite_save_axis_y_',
    'getcliplines_wall_sprite_first_x_',
    'getcliplines_wall_sprite_second_x_',
    'getcliplines_wall_sprite_first_y_',
    'getcliplines_wall_sprite_load_y_base_',
    'getcliplines_wall_sprite_push_search_radius_',
    'getcliplines_wall_sprite_final_y_and_x_',
    'getcliplines_wall_sprite_push_end_y_',
    'getcliplines_wall_sprite_start_y_and_mid_x_',
    'getcliplines_wall_sprite_push_end_x_',
    'getcliplines_wall_sprite_save_end_y_and_mid_y_',
    'getcliplines_wall_sprite_segment_test_',
), 'gclwsprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_wall_sprite_across_sine_',
    'getcliplines_wall_sprite_side_sine_',
    'getcliplines_wall_sprite_origin_x_',
    'getcliplines_wall_sprite_first_cross_inputs_',
    'getcliplines_wall_sprite_first_cross_product_',
    'getcliplines_wall_sprite_front_faces_origin_',
    'getcliplines_wall_sprite_front_side_arguments_',
    'getcliplines_wall_sprite_front_side_offsets_',
    'getcliplines_wall_sprite_one_sided_gate_',
    'getcliplines_wall_sprite_back_tag_',
    'getcliplines_wall_sprite_back_axis_',
    'getcliplines_wall_sprite_back_line_arguments_',
    'getcliplines_wall_sprite_back_side_offsets_',
    'getcliplines_wall_sprite_start_cap_test_',
    'getcliplines_wall_sprite_start_cap_arguments_',
    'getcliplines_wall_sprite_start_cap_axis_',
    'getcliplines_wall_sprite_start_cap_offsets_',
    'getcliplines_wall_sprite_start_cap_coordinates_',
    'getcliplines_wall_sprite_end_cap_test_',
    'getcliplines_wall_sprite_end_cap_arguments_',
    'getcliplines_wall_sprite_end_cap_coordinates_',
), 'gclwslin'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_floor_sprite_plane_and_bottom_gate_',
    'getcliplines_floor_sprite_top_gate_',
    'getcliplines_floor_sprite_one_sided_gate_',
    'getcliplines_floor_sprite_side_gate_',
    'getcliplines_floor_sprite_offsets_and_x_flag_',
    'getcliplines_floor_sprite_flip_x_',
    'getcliplines_floor_sprite_y_flip_gate_',
    'getcliplines_floor_sprite_flip_y_',
    'getcliplines_floor_sprite_dimensions_',
    'getcliplines_floor_sprite_x_basis_',
    'getcliplines_floor_sprite_y_basis_and_cosine_',
    'getcliplines_floor_sprite_first_corner_inputs_',
), 'gclflent'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_floor_quad_first_x_',
    'getcliplines_floor_quad_first_y_',
    'getcliplines_floor_quad_second_x_',
    'getcliplines_floor_quad_second_y_',
    'getcliplines_floor_quad_remaining_x_',
    'getcliplines_floor_quad_remaining_y_',
    'getcliplines_floor_quad_first_margin_sine_',
    'getcliplines_floor_quad_second_margin_sine_',
    'getcliplines_floor_quad_origin_y_',
    'getcliplines_floor_quad_first_edge_cross_',
    'getcliplines_sprite_scan_link_',
    'getcliplines_sprite_scan_link_gate_',
    'getcliplines_sprite_scan_sector_advance_',
    'getcliplines_sprite_scan_sector_gate_',
), 'gclquad'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_edge_01_radius_',
    'getcliplines_edge_01_push_radius_',
    'getcliplines_edge_01_end_',
    'getcliplines_edge_01_push_end_y_',
    'getcliplines_edge_01_start_',
    'getcliplines_edge_01_push_end_x_',
    'getcliplines_edge_01_center_',
    'getcliplines_edge_01_box_call_',
    'getcliplines_edge_01_line_tag_',
    'getcliplines_edge_01_line_y_basis_',
    'getcliplines_edge_01_line_coordinates_',
    'getcliplines_edge_01_line_end_',
    'getcliplines_edge_23_first_coordinates_',
    'getcliplines_edge_23_first_cross_',
    'getcliplines_edge_23_faces_origin_',
    'getcliplines_edge_23_radius_',
    'getcliplines_edge_23_push_radius_',
    'getcliplines_edge_23_end_y_and_mid_y_',
    'getcliplines_edge_23_push_end_y_',
    'getcliplines_edge_23_end_x_',
    'getcliplines_edge_23_mid_x_',
    'getcliplines_edge_23_push_end_x_',
    'getcliplines_edge_23_start_',
    'getcliplines_edge_23_box_call_',
    'getcliplines_edge_23_line_coordinates_',
    'getcliplines_edge_23_line_end_',
    'getcliplines_edge_12_faces_origin_',
    'getcliplines_edge_12_radius_',
    'getcliplines_edge_12_push_radius_',
    'getcliplines_edge_12_end_',
    'getcliplines_edge_12_push_end_y_',
    'getcliplines_edge_12_start_',
    'getcliplines_edge_12_push_end_x_',
    'getcliplines_edge_12_center_',
    'getcliplines_edge_12_box_call_',
    'getcliplines_edge_12_line_tag_',
    'getcliplines_edge_12_line_x_basis_',
    'getcliplines_edge_12_line_coordinates_',
    'getcliplines_edge_12_line_end_',
    'getcliplines_edge_30_first_coordinates_',
    'getcliplines_edge_30_first_cross_',
    'getcliplines_edge_30_second_coordinates_',
    'getcliplines_edge_30_faces_origin_',
    'getcliplines_edge_30_radius_',
    'getcliplines_edge_30_push_radius_',
    'getcliplines_edge_30_end_y_',
    'getcliplines_edge_30_mid_y_',
    'getcliplines_edge_30_push_end_y_',
    'getcliplines_edge_30_end_x_',
    'getcliplines_edge_30_mid_x_',
    'getcliplines_edge_30_push_end_x_',
    'getcliplines_edge_30_start_',
    'getcliplines_edge_30_box_call_',
    'getcliplines_edge_30_line_coordinates_',
    'getcliplines_edge_30_line_end_prefix_',
    'getcliplines_edge_30_line_end_x_',
), 'gclqedge'))
OBJECT_NAMES.update(dict.fromkeys((
    'neartag_entry_clear_results_',
    'neartag_entry_tag_mode_minimum_',
    'neartag_entry_tag_mode_maximum_',
    'neartag_entry_ray_x_sine_',
    'neartag_entry_ray_x_and_y_sine_',
    'neartag_entry_seed_sector_list_',
    'neartag_entry_clear_scan_cursor_',
    'neartag_entry_initialize_scan_count_',
    'neartag_entry_read_sector_wall_bounds_',
    'neartag_entry_wall_byte_offset_',
    'neartag_entry_save_first_wall_id_',
    'neartag_entry_first_wall_address_',
), 'ntagentr'))
OBJECT_NAMES.update(dict.fromkeys((
    'neartag_wall_endpoints_',
    'neartag_sector_low_mode_',
    'neartag_sector_low_tag_',
    'neartag_sector_mark_low_tag_',
    'neartag_sector_high_mode_',
    'neartag_sector_high_mode_zero_extend_',
    'neartag_sector_high_tag_',
    'neartag_sector_mark_high_tag_',
    'neartag_wall_low_mode_',
    'neartag_wall_low_tag_',
    'neartag_wall_mark_low_tag_',
    'neartag_wall_high_mode_',
    'neartag_wall_high_mode_zero_extend_',
    'neartag_wall_high_tag_',
    'neartag_wall_mark_high_tag_',
    'neartag_wall_tag_candidate_',
    'neartag_wall_neighbor_candidate_',
), 'ntagwall'))
OBJECT_NAMES.update(dict.fromkeys((
    'neartag_wall_faces_ray_',
    'neartag_wall_intersection_output_and_wall_args_',
    'neartag_wall_stage_ray_zy_',
    'neartag_wall_push_ray_z_',
    'neartag_wall_stage_ray_x_and_start_z_',
    'neartag_wall_push_ray_y_',
    'neartag_wall_stage_origin_xy_',
    'neartag_wall_intersection_call_',
    'neartag_wall_intersection_tag_gate_',
    'neartag_wall_intersection_sector_tag_gate_',
    'neartag_wall_intersection_publish_sector_',
    'neartag_wall_intersection_wall_tag_gate_',
    'neartag_wall_intersection_publish_wall_args_',
    'neartag_wall_intersection_publish_wall_',
    'neartag_wall_intersection_project_y_inputs_',
    'neartag_wall_intersection_project_x_inputs_',
    'neartag_wall_shortened_ray_',
    'neartag_wall_visit_neighbor_gate_',
    'neartag_wall_duplicate_search_start_',
    'neartag_wall_duplicate_search_test_',
    'neartag_wall_duplicate_search_advance_',
    'neartag_wall_duplicate_search_continues_',
    'neartag_wall_duplicate_search_found_',
    'neartag_wall_queue_neighbor_',
), 'ntagwhit'))
OBJECT_NAMES.update(dict.fromkeys((
    'neartag_sprite_scan_advance_wall_index_',
    'neartag_sprite_scan_advance_wall_address_',
    'neartag_sprite_scan_publish_wall_index_',
    'neartag_sprite_scan_wall_limit_',
    'neartag_sprite_scan_first_sprite_',
    'neartag_sprite_scan_sprite_slot_',
    'neartag_sprite_scan_low_tag_mode_',
    'neartag_sprite_scan_address_and_low_mask_',
    'neartag_sprite_scan_low_tag_',
    'neartag_sprite_scan_mark_low_tag_',
    'neartag_sprite_scan_high_tag_',
    'neartag_sprite_scan_mark_high_tag_',
    'neartag_sprite_scan_tag_gate_',
    'neartag_sprite_scan_candidate_position_',
    'neartag_sprite_scan_origin_x_',
    'neartag_sprite_scan_forward_projection_',
    'neartag_sprite_scan_square_ray_x_',
    'neartag_sprite_scan_norm_y_',
    'neartag_sprite_scan_square_ray_y_',
    'neartag_sprite_scan_square_norm_',
    'neartag_sprite_scan_z_projection_inputs_',
    'neartag_sprite_scan_projected_z_',
    'neartag_sprite_scan_tile_',
    'neartag_sprite_scan_tile_height_',
    'neartag_sprite_scan_height_and_centering_',
    'neartag_sprite_scan_centered_height_',
    'neartag_sprite_scan_animation_index_',
    'neartag_sprite_scan_animate_height_',
    'neartag_sprite_scan_bottom_gate_',
    'neartag_sprite_scan_top_gate_',
), 'ntagsprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'neartag_sprite_hit_lateral_cross_inputs_',
    'neartag_sprite_hit_lateral_cross_',
    'neartag_sprite_hit_lateral_norm_argument_',
    'neartag_sprite_hit_lateral_x_inputs_',
    'neartag_sprite_hit_lateral_y_inputs_',
    'neartag_sprite_hit_lateral_distance_and_tile_',
    'neartag_sprite_hit_tile_width_',
    'neartag_sprite_hit_radius_gate_',
    'neartag_sprite_hit_forward_x_inputs_',
    'neartag_sprite_hit_forward_x_',
    'neartag_sprite_hit_forward_y_and_left_gate_',
    'neartag_sprite_hit_absolute_x_',
    'neartag_sprite_hit_forward_y_gate_',
    'neartag_sprite_hit_absolute_y_',
    'neartag_sprite_hit_distance_and_old_x_',
    'neartag_sprite_hit_old_absolute_x_',
    'neartag_sprite_hit_old_y_inputs_',
    'neartag_sprite_hit_old_y_gate_',
    'neartag_sprite_hit_old_absolute_y_',
    'neartag_sprite_hit_closer_gate_',
    'neartag_sprite_hit_publish_index_',
    'neartag_sprite_hit_projection_angle_',
    'neartag_sprite_hit_projection_y_',
    'neartag_sprite_hit_projection_sine_',
    'neartag_sprite_hit_projection_y_delta_',
    'neartag_sprite_hit_projection_x_inputs_',
    'neartag_sprite_hit_next_link_',
    'neartag_sprite_hit_more_in_sector_',
    'neartag_sprite_hit_sector_advance_',
    'neartag_sprite_hit_result_zero_',
), 'ntagshit'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_entry_clear_sector_',
    'hitscan_entry_invalid_sector_',
    'hitscan_entry_seed_sector_list_',
    'hitscan_entry_select_sector_',
    'hitscan_entry_ceiling_flags_',
    'hitscan_entry_ceiling_slope_flag_',
    'hitscan_entry_ceiling_limit_',
    'hitscan_entry_first_ceiling_edge_',
    'hitscan_entry_ceiling_edge_deltas_',
    'hitscan_entry_ceiling_edge_dx_',
    'hitscan_entry_ceiling_edge_squared_',
    'hitscan_entry_ceiling_length_absolute_',
    'hitscan_entry_ceiling_root_length_',
    'hitscan_entry_ceiling_slope_dividend_',
    'hitscan_entry_ceiling_edge_load_dx_',
    'hitscan_entry_ceiling_edge_store_dx_scale_dy_',
    'hitscan_entry_ceiling_ray_components_',
    'hitscan_entry_ceiling_edge_origin_and_scale_',
), 'hitsent'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_floor_first_edge_',
    'hitscan_floor_length_absolute_',
    'hitscan_floor_root_length_',
    'hitscan_floor_edge_load_dx_',
    'hitscan_floor_edge_store_dx_scale_dy_',
    'hitscan_floor_ray_components_',
    'hitscan_floor_edge_origin_and_scale_',
), 'hitsent'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_plane_5126e_',
    'hitscan_plane_51278_',
    'hitscan_plane_5127f_',
    'hitscan_plane_512a5_',
    'hitscan_plane_51306_',
    'hitscan_plane_51092_',
    'hitscan_plane_51368_',
    'hitscan_plane_510a2_',
    'hitscan_plane_51378_',
    'hitscan_plane_510b5_',
    'hitscan_plane_5138b_',
    'hitscan_plane_5138f_',
    'hitscan_plane_5139c_',
    'hitscan_plane_513a2_',
    'hitscan_plane_51225_',
), 'hitplane'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_flat_51501_',
), 'hitplane'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_flat_510ed_',
    'hitscan_flat_510f9_',
    'hitscan_flat_51182_',
    'hitscan_flat_511d2_',
    'hitscan_flat_511de_',
    'hitscan_flat_511f2_',
    'hitscan_flat_51209_',
    'hitscan_flat_513c3_',
    'hitscan_flat_513cf_',
    'hitscan_flat_5145c_',
    'hitscan_flat_514ae_',
    'hitscan_flat_514ba_',
    'hitscan_flat_514ce_',
    'hitscan_flat_514e5_',
), 'hitsent'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_flat_51157_',
    'hitscan_flat_51162_',
    'hitscan_flat_51437_',
    'hitscan_flat_51170_',
    'hitscan_flat_51445_',
    'hitscan_flat_51107_',
    'hitscan_flat_5110b_',
    'hitscan_flat_51188_',
    'hitscan_flat_5118c_',
    'hitscan_flat_513dd_',
    'hitscan_flat_513e1_',
    'hitscan_flat_51464_',
    'hitscan_flat_51468_',
    'hitscan_flat_51113_',
    'hitscan_flat_51194_',
    'hitscan_flat_513e9_',
    'hitscan_flat_51470_',
    'hitscan_flat_51122_',
    'hitscan_flat_5112a_',
    'hitscan_flat_511a3_',
    'hitscan_flat_511ab_',
    'hitscan_flat_513f8_',
    'hitscan_flat_51400_',
    'hitscan_flat_5147f_',
    'hitscan_flat_51487_',
    'hitscan_flat_5114c_',
    'hitscan_flat_51422_',
    'hitscan_flat_511c0_',
    'hitscan_flat_5149c_',
    'hitscan_flat_511d4_',
    'hitscan_flat_514b0_',
    'hitscan_flat_511e3_',
    'hitscan_flat_514bf_',
    'hitscan_flat_511f4_',
    'hitscan_flat_514d0_',
    'hitscan_flat_5120b_',
    'hitscan_flat_514e7_',
), 'hitflat'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_wall_51631_',
    'hitscan_wall_5163f_',
    'hitscan_wall_51653_',
    'hitscan_wall_51666_',
), 'hitsent'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_wall_51668_',
), 'hitflat'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_wall_5154a_',
    'hitscan_wall_51577_',
    'hitscan_wall_51589_',
    'hitscan_wall_51593_',
    'hitscan_wall_5159d_',
    'hitscan_wall_515a5_',
    'hitscan_wall_515aa_',
    'hitscan_wall_515b0_',
    'hitscan_wall_51672_',
    'hitscan_wall_5167f_',
    'hitscan_wall_51690_',
    'hitscan_wall_516fa_',
    'hitscan_wall_51704_',
    'hitscan_wall_51724_',
    'hitscan_wall_5173a_',
    'hitscan_wall_5174e_',
    'hitscan_wall_515c2_',
    'hitscan_wall_51623_',
    'hitscan_wall_51633_',
    'hitscan_wall_51644_',
    'hitscan_wall_51655_',
    'hitscan_wall_5170a_',
    'hitscan_wall_51711_',
    'hitscan_wall_5171b_',
    'hitscan_wall_51720_',
), 'hitwall'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_face_51828_',
), 'ntagsprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_face_51960_',
    'hitscan_sprite_face_5196e_',
    'hitscan_sprite_face_51982_',
    'hitscan_sprite_face_51995_',
), 'hitsent'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_face_51962_',
    'hitscan_sprite_face_51973_',
    'hitscan_sprite_face_51984_',
), 'hitwall'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_face_5175d_',
    'hitscan_sprite_face_5176f_',
    'hitscan_sprite_face_5178b_',
    'hitscan_sprite_face_517c3_',
    'hitscan_sprite_face_517f7_',
    'hitscan_sprite_face_5180c_',
    'hitscan_sprite_face_5181b_',
    'hitscan_sprite_face_51824_',
    'hitscan_sprite_face_51830_',
    'hitscan_sprite_face_51846_',
    'hitscan_sprite_face_51854_',
    'hitscan_sprite_face_51864_',
    'hitscan_sprite_face_5188a_',
    'hitscan_sprite_face_5189a_',
    'hitscan_sprite_face_51f35_',
    'hitscan_sprite_face_51f84_',
    'hitscan_sprite_face_51f90_',
    'hitscan_sprite_face_51fa0_',
    'hitscan_sprite_face_51fa4_',
    'hitscan_sprite_face_518aa_',
    'hitscan_sprite_face_518e1_',
    'hitscan_sprite_face_518f0_',
    'hitscan_sprite_face_5191e_',
    'hitscan_sprite_face_5192f_',
    'hitscan_sprite_face_51944_',
    'hitscan_sprite_face_51997_',
), 'hitsface'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_wall_519d1_',
    'hitscan_sprite_wall_51afd_',
    'hitscan_sprite_wall_51b0b_',
    'hitscan_sprite_wall_51b23_',
    'hitscan_sprite_wall_51b36_',
), 'hitsent'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_wall_51b46_',
), 'ntagsprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_wall_519a6_',
    'hitscan_sprite_wall_519d3_',
    'hitscan_sprite_wall_519f2_',
    'hitscan_sprite_wall_51a2b_',
    'hitscan_sprite_wall_51a41_',
    'hitscan_sprite_wall_51a65_',
    'hitscan_sprite_wall_51a71_',
    'hitscan_sprite_wall_51aed_',
    'hitscan_sprite_wall_51aff_',
    'hitscan_sprite_wall_51b10_',
    'hitscan_sprite_wall_51b25_',
    'hitscan_sprite_wall_51b38_',
    'hitscan_sprite_wall_51b42_',
    'hitscan_sprite_wall_51b4e_',
    'hitscan_sprite_wall_51b63_',
    'hitscan_sprite_wall_51b72_',
    'hitscan_sprite_wall_51b89_',
    'hitscan_sprite_wall_51baf_',
    'hitscan_sprite_wall_51bbf_',
    'hitscan_sprite_wall_51a9f_',
    'hitscan_sprite_wall_51acb_',
    'hitscan_sprite_wall_51ad7_',
    'hitscan_sprite_wall_51ad8_',
    'hitscan_sprite_wall_51adc_',
    'hitscan_sprite_wall_51ae0_',
), 'hitswall'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_floor_51c7c_',
    'hitscan_sprite_floor_51c8a_',
    'hitscan_sprite_floor_51c9e_',
    'hitscan_sprite_floor_51cb5_',
    'hitscan_sprite_floor_51d07_',
), 'hitsent'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_floor_51cb7_',
), 'hitswall'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_sprite_floor_51bd4_',
    'hitscan_sprite_floor_51be3_',
    'hitscan_sprite_floor_51c01_',
    'hitscan_sprite_floor_51c0b_',
    'hitscan_sprite_floor_51c2a_',
    'hitscan_sprite_floor_51c45_',
    'hitscan_sprite_floor_51c60_',
    'hitscan_sprite_floor_51c7e_',
    'hitscan_sprite_floor_51c8f_',
    'hitscan_sprite_floor_51ca0_',
    'hitscan_sprite_floor_51cc1_',
    'hitscan_sprite_floor_51cfc_',
    'hitscan_sprite_floor_51d09_',
    'hitscan_sprite_floor_51d14_',
    'hitscan_sprite_floor_51d16_',
    'hitscan_sprite_floor_51d5e_',
    'hitscan_sprite_floor_51d78_',
    'hitscan_sprite_floor_51da6_',
    'hitscan_sprite_floor_51dd5_',
    'hitscan_sprite_floor_51df0_',
    'hitscan_sprite_floor_51e16_',
    'hitscan_sprite_floor_51e38_',
    'hitscan_sprite_floor_51e3a_',
    'hitscan_sprite_floor_51e3e_',
    'hitscan_sprite_floor_51e4b_',
    'hitscan_sprite_floor_51e57_',
    'hitscan_sprite_floor_51e5e_',
    'hitscan_sprite_floor_51e7c_',
    'hitscan_sprite_floor_51e84_',
    'hitscan_sprite_floor_51e92_',
    'hitscan_sprite_floor_51eb7_',
    'hitscan_sprite_floor_51ebf_',
    'hitscan_sprite_floor_51ecd_',
    'hitscan_sprite_floor_51ef4_',
    'hitscan_sprite_floor_51efc_',
    'hitscan_sprite_floor_51f0a_',
    'hitscan_sprite_floor_51f16_',
    'hitscan_sprite_floor_51eb5_',
    'hitscan_sprite_floor_51ef2_',
    'hitscan_sprite_floor_51f2f_',
    'hitscan_sprite_floor_51f31_',
), 'hitsflor'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_calls_515d7_',
    'hitscan_calls_51603_',
    'hitscan_calls_5160f_',
    'hitscan_calls_51612_',
    'hitscan_calls_51616_',
), 'hitswall'))
OBJECT_NAMES.update(dict.fromkeys((
    'hitscan_calls_51211_',
    'hitscan_calls_514ed_',
    'hitscan_calls_516e9_',
    'hitscan_calls_516f1_',
    'hitscan_calls_516f2_',
    'hitscan_calls_51610_',
    'hitscan_calls_51fb3_',
), 'hitcalls'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_entry_573b5_',
    'rotated_sprite_entry_573f9_',
    'rotated_sprite_entry_57403_',
    'rotated_sprite_entry_57441_',
    'rotated_sprite_entry_57451_',
    'rotated_sprite_entry_5745c_',
    'rotated_sprite_entry_574a5_',
), 'rotentry'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_basis_574d5_',
    'rotated_sprite_basis_574e0_',
    'rotated_sprite_basis_574e8_',
    'rotated_sprite_basis_574fc_',
    'rotated_sprite_basis_57504_',
    'rotated_sprite_basis_5750e_',
    'rotated_sprite_basis_57537_',
    'rotated_sprite_basis_57547_',
    'rotated_sprite_basis_5754b_',
    'rotated_sprite_basis_57559_',
    'rotated_sprite_basis_5756c_',
    'rotated_sprite_basis_57585_',
    'rotated_sprite_basis_57595_',
    'rotated_sprite_basis_575a8_',
    'rotated_sprite_basis_575bf_',
    'rotated_sprite_basis_575c5_',
    'rotated_sprite_basis_575cd_',
    'rotated_sprite_basis_575f5_',
    'rotated_sprite_basis_57649_',
    'rotated_sprite_basis_57670_',
    'rotated_sprite_basis_576a6_',
    'rotated_sprite_basis_576d0_',
    'rotated_sprite_basis_57700_',
    'rotated_sprite_basis_57706_',
    'rotated_sprite_basis_57728_',
    'rotated_sprite_basis_5775e_',
), 'rotbasis'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_scan_579d4_',
    'rotated_sprite_scan_579ed_',
), 'rotbasis'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_scan_577aa_',
    'rotated_sprite_scan_577b0_',
    'rotated_sprite_scan_577bf_',
    'rotated_sprite_scan_577e8_',
    'rotated_sprite_scan_577ec_',
    'rotated_sprite_scan_577ff_',
    'rotated_sprite_scan_57803_',
    'rotated_sprite_scan_5780b_',
    'rotated_sprite_scan_5783a_',
    'rotated_sprite_scan_57840_',
    'rotated_sprite_scan_57858_',
    'rotated_sprite_scan_5786a_',
    'rotated_sprite_scan_57882_',
    'rotated_sprite_scan_5789f_',
    'rotated_sprite_scan_578d6_',
    'rotated_sprite_scan_578a7_',
    'rotated_sprite_scan_578b4_',
    'rotated_sprite_scan_578c3_',
    'rotated_sprite_scan_578e9_',
    'rotated_sprite_scan_578fb_',
    'rotated_sprite_scan_57902_',
    'rotated_sprite_scan_57915_',
    'rotated_sprite_scan_5791c_',
    'rotated_sprite_scan_57936_',
    'rotated_sprite_scan_5794c_',
    'rotated_sprite_scan_57966_',
    'rotated_sprite_scan_57960_',
    'rotated_sprite_scan_5797a_',
    'rotated_sprite_scan_57980_',
), 'rotscan'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_dispatch_579fd_',
    'rotated_sprite_dispatch_57a12_',
    'rotated_sprite_dispatch_57a29_',
    'rotated_sprite_dispatch_57a2f_',
    'rotated_sprite_dispatch_57a3f_',
    'rotated_sprite_dispatch_57a68_',
    'rotated_sprite_dispatch_57a6e_',
    'rotated_sprite_dispatch_57a73_',
    'rotated_sprite_dispatch_57a79_',
    'rotated_sprite_dispatch_57a95_',
    'rotated_sprite_dispatch_57aba_',
    'rotated_sprite_dispatch_57ad0_',
    'rotated_sprite_dispatch_57af6_',
    'rotated_sprite_dispatch_57b02_',
    'rotated_sprite_dispatch_57b12_',
    'rotated_sprite_dispatch_57b1c_',
    'rotated_sprite_dispatch_57b35_',
    'rotated_sprite_dispatch_57b42_',
    'rotated_sprite_dispatch_57b56_',
    'rotated_sprite_dispatch_57b69_',
    'rotated_sprite_dispatch_57b7a_',
    'rotated_sprite_dispatch_57b8a_',
    'rotated_sprite_dispatch_57b96_',
    'rotated_sprite_dispatch_57ba0_',
    'rotated_sprite_dispatch_57bb3_',
), 'rotdisp'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_generic_585cf_',
    'rotated_sprite_generic_585f0_',
    'rotated_sprite_generic_585fd_',
    'rotated_sprite_generic_58601_',
    'rotated_sprite_generic_58609_',
    'rotated_sprite_generic_58615_',
    'rotated_sprite_generic_58648_',
    'rotated_sprite_generic_5865b_',
    'rotated_sprite_generic_58662_',
    'rotated_sprite_generic_58675_',
    'rotated_sprite_generic_5867c_',
    'rotated_sprite_generic_58693_',
    'rotated_sprite_generic_586a0_',
    'rotated_sprite_generic_586b4_',
    'rotated_sprite_generic_586c7_',
    'rotated_sprite_generic_586fc_',
    'rotated_sprite_generic_58723_',
    'rotated_sprite_generic_58727_',
    'rotated_sprite_generic_58791_',
    'rotated_sprite_generic_5879d_',
    'rotated_sprite_generic_587a1_',
    'rotated_sprite_generic_587a3_',
    'rotated_sprite_generic_588eb_',
    'rotated_sprite_generic_588f7_',
    'rotated_sprite_generic_588fb_',
    'rotated_sprite_generic_588fd_',
    'rotated_sprite_generic_587b7_',
    'rotated_sprite_generic_587c3_',
    'rotated_sprite_generic_587c7_',
    'rotated_sprite_generic_587c9_',
    'rotated_sprite_generic_5890e_',
    'rotated_sprite_generic_5891a_',
    'rotated_sprite_generic_5891e_',
    'rotated_sprite_generic_58920_',
    'rotated_sprite_generic_587dd_',
    'rotated_sprite_generic_587fc_',
    'rotated_sprite_generic_58815_',
    'rotated_sprite_generic_58866_',
), 'rotgedge'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_tail_58953_',
    'rotated_sprite_tail_58988_',
    'rotated_sprite_tail_589af_',
    'rotated_sprite_tail_58a48_',
    'rotated_sprite_tail_58a54_',
    'rotated_sprite_tail_58a58_',
    'rotated_sprite_tail_58a5a_',
    'rotated_sprite_tail_58abd_',
    'rotated_sprite_tail_58ac9_',
    'rotated_sprite_tail_58acd_',
    'rotated_sprite_tail_58acf_',
    'rotated_sprite_tail_58a6e_',
    'rotated_sprite_tail_58a7a_',
    'rotated_sprite_tail_58a7e_',
    'rotated_sprite_tail_58a80_',
    'rotated_sprite_tail_58ae0_',
    'rotated_sprite_tail_58aec_',
    'rotated_sprite_tail_58af0_',
    'rotated_sprite_tail_58af2_',
), 'rotgedge'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_tail_5892f_',
    'rotated_sprite_tail_58940_',
    'rotated_sprite_tail_589b3_',
    'rotated_sprite_tail_58767_',
    'rotated_sprite_tail_588c1_',
    'rotated_sprite_tail_589fb_',
    'rotated_sprite_tail_58bbb_',
    'rotated_sprite_tail_58a25_',
    'rotated_sprite_tail_58a38_',
    'rotated_sprite_tail_58a94_',
    'rotated_sprite_tail_58aaa_',
    'rotated_sprite_tail_58b01_',
    'rotated_sprite_tail_58b15_',
    'rotated_sprite_tail_58b28_',
    'rotated_sprite_tail_58bee_',
    'rotated_sprite_tail_58c10_',
    'rotated_sprite_tail_58c31_',
    'rotated_sprite_tail_58c40_',
    'rotated_sprite_tail_58c44_',
    'rotated_sprite_tail_58c4f_',
    'rotated_sprite_tail_58c65_',
), 'rotgtail'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_vertical_58fb7_',
    'rotated_sprite_vertical_58fd8_',
    'rotated_sprite_vertical_590f2_',
    'rotated_sprite_vertical_590fe_',
), 'rotdisp'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_vertical_58db7_',
    'rotated_sprite_vertical_58dd2_',
    'rotated_sprite_vertical_58de6_',
    'rotated_sprite_vertical_58df8_',
    'rotated_sprite_vertical_58e10_',
    'rotated_sprite_vertical_58e28_',
    'rotated_sprite_vertical_58e3e_',
    'rotated_sprite_vertical_58e4e_',
    'rotated_sprite_vertical_58e55_',
    'rotated_sprite_vertical_58e63_',
    'rotated_sprite_vertical_58eb2_',
    'rotated_sprite_vertical_58ec1_',
    'rotated_sprite_vertical_58ec5_',
    'rotated_sprite_vertical_58ed8_',
    'rotated_sprite_vertical_58edf_',
    'rotated_sprite_vertical_58ef2_',
    'rotated_sprite_vertical_58f13_',
    'rotated_sprite_vertical_58f44_',
    'rotated_sprite_vertical_58f75_',
    'rotated_sprite_vertical_58ff7_',
    'rotated_sprite_vertical_59019_',
    'rotated_sprite_vertical_59035_',
    'rotated_sprite_vertical_5909c_',
    'rotated_sprite_vertical_590ac_',
    'rotated_sprite_vertical_590bc_',
    'rotated_sprite_vertical_590ca_',
    'rotated_sprite_vertical_590d8_',
    'rotated_sprite_vertical_5910e_',
    'rotated_sprite_vertical_59117_',
), 'rotvert'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_four_column_57bf5_',
    'rotated_sprite_four_column_57c06_',
    'rotated_sprite_four_column_57c0b_',
    'rotated_sprite_four_column_57c14_',
    'rotated_sprite_four_column_57c58_',
    'rotated_sprite_four_column_57c67_',
    'rotated_sprite_four_column_57c6b_',
    'rotated_sprite_four_column_57c81_',
    'rotated_sprite_four_column_57c88_',
    'rotated_sprite_four_column_57c9b_',
    'rotated_sprite_four_column_57d28_',
    'rotated_sprite_four_column_57dc3_',
    'rotated_sprite_four_column_57e0b_',
    'rotated_sprite_four_column_581b0_',
    'rotated_sprite_four_column_57e1b_',
    'rotated_sprite_four_column_57e50_',
    'rotated_sprite_four_column_581f5_',
    'rotated_sprite_four_column_57e60_',
    'rotated_sprite_four_column_57e97_',
    'rotated_sprite_four_column_5823c_',
    'rotated_sprite_four_column_57ea7_',
    'rotated_sprite_four_column_57ee0_',
    'rotated_sprite_four_column_58285_',
    'rotated_sprite_four_column_57ef4_',
    'rotated_sprite_four_column_57d3a_',
    'rotated_sprite_four_column_57d42_',
    'rotated_sprite_four_column_57d46_',
    'rotated_sprite_four_column_57d48_',
    'rotated_sprite_four_column_57d5a_',
    'rotated_sprite_four_column_57d6a_',
    'rotated_sprite_four_column_57d78_',
    'rotated_sprite_four_column_57d91_',
    'rotated_sprite_four_column_57da2_',
    'rotated_sprite_four_column_57db5_',
    'rotated_sprite_four_column_581c0_',
    'rotated_sprite_four_column_58205_',
    'rotated_sprite_four_column_5824c_',
    'rotated_sprite_four_column_58299_',
), 'rotfour'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_group_sweep_57f32_',
    'rotated_sprite_group_sweep_582d7_',
    'rotated_sprite_group_sweep_5805f_',
    'rotated_sprite_group_sweep_58404_',
    'rotated_sprite_group_sweep_5808b_',
    'rotated_sprite_group_sweep_58430_',
    'rotated_sprite_group_sweep_580a7_',
    'rotated_sprite_group_sweep_5844c_',
    'rotated_sprite_group_sweep_57f72_',
    'rotated_sprite_group_sweep_58317_',
    'rotated_sprite_group_sweep_580dc_',
    'rotated_sprite_group_sweep_58481_',
    'rotated_sprite_group_sweep_57fc1_',
    'rotated_sprite_group_sweep_58366_',
    'rotated_sprite_group_sweep_58116_',
    'rotated_sprite_group_sweep_584bb_',
    'rotated_sprite_group_sweep_58010_',
    'rotated_sprite_group_sweep_583b5_',
    'rotated_sprite_group_sweep_58152_',
    'rotated_sprite_group_sweep_584f7_',
    'rotated_sprite_group_sweep_57f36_',
    'rotated_sprite_group_sweep_580b0_',
    'rotated_sprite_group_sweep_580c9_',
    'rotated_sprite_group_sweep_57f81_',
    'rotated_sprite_group_sweep_580e9_',
    'rotated_sprite_group_sweep_57fd0_',
    'rotated_sprite_group_sweep_58123_',
    'rotated_sprite_group_sweep_5801f_',
    'rotated_sprite_group_sweep_58163_',
    'rotated_sprite_group_sweep_58071_',
    'rotated_sprite_group_sweep_582db_',
    'rotated_sprite_group_sweep_58455_',
    'rotated_sprite_group_sweep_5846e_',
    'rotated_sprite_group_sweep_58326_',
    'rotated_sprite_group_sweep_5848e_',
    'rotated_sprite_group_sweep_58375_',
    'rotated_sprite_group_sweep_584c8_',
    'rotated_sprite_group_sweep_583c4_',
    'rotated_sprite_group_sweep_58504_',
    'rotated_sprite_group_sweep_58416_',
), 'rotsweep'))
OBJECT_NAMES.update(dict.fromkeys((
    'rotated_sprite_finish_58533_',
    'rotated_sprite_finish_586c2_',
    'rotated_sprite_finish_58810_',
    'rotated_sprite_finish_5894e_',
    'rotated_sprite_finish_58b23_',
    'rotated_sprite_finish_58c9e_',
    'rotated_sprite_finish_590e2_',
    'rotated_sprite_finish_5853b_',
    'rotated_sprite_finish_58c7c_',
    'rotated_sprite_finish_58c90_',
    'rotated_sprite_finish_58ca3_',
    'rotated_sprite_finish_58cae_',
    'rotated_sprite_finish_58cd2_',
    'rotated_sprite_finish_58cdf_',
    'rotated_sprite_finish_58d63_',
    'rotated_sprite_finish_58d8f_',
    'rotated_sprite_finish_58d7b_',
    'rotated_sprite_finish_58da7_',
    'rotated_sprite_finish_58d33_',
    'rotated_sprite_finish_58d49_',
    'rotated_sprite_finish_57654_',
    'rotated_sprite_finish_57658_',
    'rotated_sprite_finish_57660_',
    'rotated_sprite_finish_57664_',
    'rotated_sprite_finish_57682_',
    'rotated_sprite_finish_5768a_',
    'rotated_sprite_finish_57692_',
    'rotated_sprite_finish_5769a_',
    'rotated_sprite_finish_57710_',
    'rotated_sprite_finish_5771c_',
    'rotated_sprite_finish_5773a_',
    'rotated_sprite_finish_57742_',
    'rotated_sprite_finish_5774a_',
    'rotated_sprite_finish_57752_',
    'rotated_sprite_finish_5854c_',
    'rotated_sprite_finish_58572_',
    'rotated_sprite_finish_58580_',
    'rotated_sprite_finish_5858f_',
    'rotated_sprite_finish_5859e_',
    'rotated_sprite_finish_585ac_',
    'rotated_sprite_finish_585c2_',
    'rotated_sprite_finish_5770c_',
    'rotated_sprite_finish_57718_',
    'rotated_sprite_finish_58c72_',
    'rotated_sprite_finish_590e8_',
    'rotated_sprite_finish_5875d_',
    'rotated_sprite_finish_588b3_',
    'rotated_sprite_finish_589ed_',
    'rotated_sprite_finish_58bad_',
    'rotated_sprite_finish_58d29_',
), 'rotfin'))
OBJECT_NAMES.update(dict.fromkeys((
    'automap_entry_59d37_',
    'automap_entry_59d70_',
    'automap_entry_59d87_',
    'automap_entry_59da5_',
    'automap_entry_59dad_',
    'automap_entry_59db1_',
    'automap_entry_59dc6_',
    'automap_entry_59dd6_',
    'automap_entry_59de4_',
    'automap_entry_59e0b_',
    'automap_entry_59e1f_',
    'automap_entry_59e31_',
    'automap_entry_59e45_',
    'automap_entry_59e57_',
    'automap_entry_59e5b_',
    'automap_entry_59e6f_',
    'automap_entry_59e8a_',
    'automap_entry_59eaf_',
), 'mapentry'))
OBJECT_NAMES.update(dict.fromkeys((
    'automap_wall_59ef3_',
    'automap_wall_59efa_',
    'automap_wall_59f0c_',
    'automap_wall_59f0f_',
    'automap_wall_59f12_',
    'automap_wall_59f14_',
    'automap_wall_59f36_',
    'automap_wall_59f59_',
    'automap_wall_59f6f_',
    'automap_wall_59f7d_',
    'automap_wall_59f84_',
    'automap_wall_59f96_',
    'automap_wall_59fb5_',
    'automap_wall_59fc7_',
    'automap_wall_59fc9_',
    'automap_wall_5a041_',
    'automap_wall_5a05a_',
    'automap_wall_5a068_',
), 'mapwall'))
OBJECT_NAMES.update(dict.fromkeys((
    'automap_sector_5a02a_',
    'automap_sector_5a077_',
    'automap_sector_5a081_',
    'automap_sector_5a0a4_',
    'automap_sector_5a0bc_',
    'automap_sector_5a0d0_',
    'automap_sector_5a0da_',
    'automap_sector_5a0e1_',
    'automap_sector_5a0eb_',
    'automap_sector_5a0fc_',
    'automap_sector_5a10b_',
    'automap_sector_5a112_',
    'automap_sector_5a119_',
    'automap_sector_5a11d_',
    'automap_sector_5a137_',
    'automap_sector_5a151_',
    'automap_sector_5a16d_',
    'automap_sector_5a17a_',
    'automap_sector_5a190_',
    'automap_sector_5a199_',
    'automap_sector_5a1cc_',
    'automap_sector_5a1e4_',
    'automap_sector_5a1f2_',
    'automap_sector_5a201_',
    'automap_sector_5a20d_',
    'automap_sector_5a21e_',
), 'mapsect'))
OBJECT_NAMES['automap_mark_floor_tile_'] = OBJECT_NAMES['drawsprite_floor_material_mark_tile_']
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in AUTOMAP_REUSED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'automap_texture_5a223_',
    'automap_texture_5a24a_',
    'automap_texture_5a24c_',
    'automap_texture_5a250_',
    'automap_texture_5a268_',
    'automap_texture_5a26a_',
    'automap_texture_5a280_',
    'automap_texture_5a297_',
    'automap_texture_5a29c_',
    'automap_texture_5a2ad_',
), 'maptrans'))
OBJECT_NAMES.update({
    'automap_length_5a320_': 'grougeom',
    'automap_length_5a325_': 'grougeom',
    'automap_length_5a4a7_': 'grougeom',
    'automap_length_5a4ac_': 'grougeom',
    'automap_wall_length_zero_': 'owclip',
})
OBJECT_NAMES.update(dict.fromkeys((
    'automap_raster_5a516_',
    'automap_raster_5a55b_',
    'automap_raster_5a567_',
    'automap_raster_5a5a1_',
    'automap_raster_5a5c5_',
    'automap_raster_5a5c7_',
    'automap_raster_5a615_',
    'automap_raster_5a681_',
    'automap_raster_5a617_',
    'automap_raster_5a62c_',
    'automap_raster_5a638_',
    'automap_raster_5a662_',
    'automap_raster_5a66e_',
    'automap_raster_5a674_',
    'automap_raster_5a67a_',
    'automap_raster_5a683_',
    'automap_raster_5a696_',
    'automap_raster_5a6a3_',
    'automap_raster_5a6b9_',
    'automap_raster_5a6c9_',
    'automap_raster_5a6d7_',
    'automap_raster_5a6e3_',
    'automap_raster_5a6f7_',
    'automap_raster_5a70c_',
    'automap_raster_5a71d_',
), 'maprast'))
OBJECT_NAMES.update(dict.fromkeys((
    'automap_sprite_5a733_',
    'automap_sprite_5a747_',
    'automap_sprite_5a75a_',
    'automap_sprite_5a765_',
    'automap_sprite_5a77a_',
    'automap_sprite_5a77c_',
    'automap_sprite_5a78f_',
    'automap_sprite_5a799_',
    'automap_sprite_5a7aa_',
    'automap_sprite_5a7bc_',
    'automap_sprite_5a7c7_',
    'automap_sprite_5a7cb_',
    'automap_sprite_5a7d2_',
    'automap_sprite_5a7dd_',
    'automap_sprite_5a7e4_',
    'automap_sprite_5a7ea_',
    'automap_sprite_5a7f3_',
    'automap_sprite_5a80e_',
    'automap_sprite_5a81c_',
    'automap_sprite_5a825_',
    'automap_sprite_5a82e_',
    'automap_sprite_5a86b_',
    'automap_sprite_5a87e_',
    'automap_sprite_5a87c_',
    'automap_sprite_5a88f_',
    'automap_sprite_5a891_',
), 'mapspr'))
OBJECT_NAMES.update(dict.fromkeys((
    'automap_corner_5a8ca_',
    'automap_corner_5a8ce_',
    'automap_corner_5a8d2_',
    'automap_corner_5a8d4_',
    'automap_corner_5a8d8_',
    'automap_corner_5a8da_',
    'automap_corner_5a8dd_',
    'automap_corner_5a8e9_',
    'automap_corner_5a916_',
    'automap_corner_5a932_',
    'automap_corner_5a945_',
    'automap_corner_5a95d_',
    'automap_corner_5a985_',
    'automap_corner_5a998_',
    'automap_corner_5a9ad_',
    'automap_corner_5a9ce_',
    'automap_corner_5a9d8_',
    'automap_corner_5aa03_',
    'automap_corner_5aa07_',
    'automap_corner_5aa33_',
    'automap_corner_5aa35_',
), 'mapcorn'))
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in AUTOMAP_SPRITE_MATERIAL_REUSED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'automap_sprite_material_5ad39_',
    'automap_sprite_material_5ad54_',
    'automap_sprite_material_5ad70_',
    'automap_sprite_material_5ad86_',
    'automap_sprite_material_5adc2_',
    'automap_sprite_material_5adda_',
    'automap_sprite_material_5ade8_',
    'automap_sprite_material_5adf2_',
    'automap_sprite_material_5ae1b_',
    'automap_sprite_material_5ae53_',
    'automap_sprite_material_5ae5c_',
    'automap_sprite_material_5ae63_',
    'automap_sprite_material_5ae6c_',
    'automap_sprite_material_5ae89_',
    'automap_sprite_material_5ae8d_',
    'automap_sprite_material_5ae87_',
    'automap_sprite_material_5aeac_',
    'automap_sprite_material_5aeb0_',
    'automap_sprite_material_5aeb2_',
    'automap_sprite_material_5aefa_',
), 'mapspmat'))
OBJECT_NAMES.update(dict.fromkeys((
    'automap_sprite_raster_5b147_',
    'automap_sprite_raster_5b15d_',
    'automap_sprite_raster_5b16d_',
    'automap_sprite_raster_5b18c_',
    'automap_sprite_raster_5b192_',
    'automap_sprite_raster_5b19d_',
    'automap_sprite_raster_5b19f_',
    'automap_sprite_raster_5b1b4_',
    'automap_sprite_raster_5b216_',
    'automap_sprite_raster_5b21a_',
    'automap_sprite_raster_5aeff_',
    'automap_sprite_raster_5af0c_',
    'automap_sprite_raster_5af10_',
    'automap_sprite_raster_5af24_',
    'automap_sprite_raster_5af26_',
    'automap_sprite_raster_5af46_',
    'automap_sprite_raster_5afff_',
    'automap_sprite_raster_5af59_',
    'automap_sprite_raster_5af5d_',
    'automap_sprite_raster_5af68_',
    'automap_sprite_raster_5b012_',
    'automap_sprite_raster_5af80_',
    'automap_sprite_raster_5b039_',
    'automap_sprite_raster_5af98_',
    'automap_sprite_raster_5b051_',
    'automap_sprite_raster_5afb4_',
    'automap_sprite_raster_5b06d_',
    'automap_sprite_raster_5afbb_',
    'automap_sprite_raster_5afc5_',
    'automap_sprite_raster_5afda_',
    'automap_sprite_raster_5b0cf_',
    'automap_sprite_raster_5b121_',
), 'mapsrast'))
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in AUTOMAP_ALIGNMENT_REUSED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'automap_wall_alignment_5a2e2_',
    'automap_wall_alignment_5a2f0_',
    'automap_wall_alignment_5a2f9_',
    'automap_wall_alignment_5a2ff_',
    'automap_wall_alignment_5a301_',
    'automap_wall_alignment_5a36a_',
    'automap_wall_alignment_5a374_',
    'automap_wall_alignment_5a376_',
    'automap_wall_alignment_5a3de_',
    'automap_wall_alignment_5a3e2_',
    'automap_wall_alignment_5a3e8_',
    'automap_wall_alignment_5a3eb_',
    'automap_wall_alignment_5a3ee_',
    'automap_wall_alignment_5a3f4_',
    'automap_wall_alignment_5a3f6_',
    'automap_wall_alignment_5a412_',
    'automap_wall_alignment_5a414_',
    'automap_wall_alignment_5a436_',
    'automap_wall_alignment_5a45f_',
    'automap_wall_alignment_5a48f_',
    'automap_wall_alignment_5a4e9_',
    'automap_wall_alignment_5a4f6_',
    'automap_wall_alignment_5a506_',
), 'mapalign'))
OBJECT_NAMES.update(dict.fromkeys((
    'automap_project_59f9d_',
    'automap_project_5aab8_',
    'automap_project_5ab7e_',
    'automap_project_5ac4c_',
    'automap_project_5accd_',
    'automap_project_59fa0_',
    'automap_project_5aabb_',
    'automap_project_5ab81_',
    'automap_project_5ac4f_',
    'automap_project_5acd0_',
    'automap_project_59fa4_',
    'automap_project_5aabf_',
    'automap_project_5ab85_',
    'automap_project_5ac53_',
    'automap_project_5acd4_',
    'automap_project_59fa8_',
    'automap_project_5aac3_',
    'automap_project_5ab89_',
    'automap_project_5ac57_',
    'automap_project_5acd8_',
    'automap_project_59fac_',
    'automap_project_5aac7_',
    'automap_project_5ab8d_',
    'automap_project_5ac5b_',
    'automap_project_5acdc_',
    'automap_project_5aad0_',
    'automap_project_5aae0_',
    'automap_project_5aae4_',
    'automap_project_5aaec_',
    'automap_project_5aaee_',
    'automap_project_5ab4c_',
    'automap_project_5ab66_',
    'automap_project_5ab6a_',
    'automap_project_5ab7a_',
    'automap_project_5ab96_',
    'automap_project_5abba_',
    'automap_project_5abbc_',
    'automap_project_5aa7b_',
    'automap_project_5ac08_',
    'automap_project_5ac45_',
    'automap_project_5acc6_',
    'automap_project_5ac83_',
    'automap_project_5ace5_',
    'automap_project_5ac64_',
    'automap_project_5ac85_',
    'automap_project_5ac95_',
    'automap_project_5ac99_',
    'automap_project_5ace7_',
), 'mapproj'))
OBJECT_NAMES.update(dict.fromkeys((
    'clippoly_left_5b23a_',
    'clippoly_left_5b296_',
    'clippoly_left_5b2a6_',
    'clippoly_left_5b2c3_',
    'clippoly_left_5b2aa_',
    'clippoly_left_5b2b1_',
    'clippoly_left_5b2c7_',
    'clippoly_left_5b2cd_',
    'clippoly_left_5b2d4_',
    'clippoly_left_5b395_',
    'clippoly_left_5b2d8_',
    'clippoly_left_5b304_',
    'clippoly_left_5b310_',
    'clippoly_left_5b340_',
    'clippoly_left_5b35d_',
    'clippoly_left_5b365_',
    'clippoly_left_5b371_',
    'clippoly_left_5b373_',
    'clippoly_left_5b37f_',
    'clippoly_left_5b399_',
    'clippoly_left_5b3b0_',
    'clippoly_left_5b3c2_',
    'clippoly_left_5b3cb_',
    'clippoly_left_5b3d3_',
    'clippoly_left_5b3e2_',
    'clippoly_left_5b3f5_',
    'clippoly_left_5b3fd_',
    'clippoly_left_5b406_',
    'clippoly_left_5b40a_',
    'clippoly_left_5b414_',
    'clippoly_left_5b417_',
    'clippoly_left_5b421_',
    'clippoly_left_5b428_',
    'clippoly_left_5b42f_',
), 'clippass'))
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in CLIPPOLY_TOP_SHARED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'clippoly_top_5b5ce_',
    'clippoly_top_5b5d8_',
    'clippoly_top_5b5e8_',
    'clippoly_top_5b605_',
    'clippoly_top_5b5ec_',
    'clippoly_top_5b5f3_',
    'clippoly_top_5b609_',
    'clippoly_top_5b616_',
    'clippoly_top_5b61c_',
    'clippoly_top_5b654_',
    'clippoly_top_5b684_',
    'clippoly_top_5b6a1_',
    'clippoly_top_5b6a9_',
    'clippoly_top_5b6b5_',
    'clippoly_top_5b6b7_',
    'clippoly_top_5b6c3_',
    'clippoly_top_5b6dd_',
    'clippoly_top_5b6f4_',
    'clippoly_top_5b706_',
    'clippoly_top_5b70f_',
    'clippoly_top_5b717_',
    'clippoly_top_5b726_',
    'clippoly_top_5b739_',
    'clippoly_top_5b741_',
    'clippoly_top_5b74e_',
    'clippoly_top_5b75b_',
    'clippoly_top_5b765_',
    'clippoly_top_5b6ff_',
), 'cliptop'))
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in CLIPPOLY_OPPOSITE_SHARED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'clippoly_opposite_5b923_',
    'clippoly_opposite_5b933_',
    'clippoly_opposite_5b937_',
    'clippoly_opposite_5b93e_',
    'clippoly_opposite_5b963_',
    'clippoly_opposite_5bca6_',
    'clippoly_opposite_5b940_',
    'clippoly_opposite_5b956_',
    'clippoly_opposite_5b95d_',
    'clippoly_opposite_5b965_',
    'clippoly_opposite_5bca8_',
    'clippoly_opposite_5b969_',
    'clippoly_opposite_5bc76_',
    'clippoly_opposite_5bc7a_',
    'clippoly_opposite_5bc81_',
    'clippoly_opposite_5bc83_',
    'clippoly_opposite_5bc9f_',
), 'clipopp'))
OBJECT_NAMES.update(dict.fromkeys((
    'fillpoly_edge_5bfc0_',
    'fillpoly_edge_5bfc7_',
    'fillpoly_edge_5bfda_',
    'fillpoly_edge_5bff0_',
    'fillpoly_edge_5bff2_',
    'fillpoly_edge_5bff6_',
    'fillpoly_edge_5c001_',
    'fillpoly_edge_5c003_',
    'fillpoly_edge_5c1ba_',
    'fillpoly_edge_5c00b_',
    'fillpoly_edge_5c013_',
    'fillpoly_edge_5c016_',
    'fillpoly_edge_5c01a_',
    'fillpoly_edge_5c01d_',
    'fillpoly_edge_5c020_',
    'fillpoly_edge_5c02b_',
    'fillpoly_edge_5c030_',
    'fillpoly_edge_5c03e_',
    'fillpoly_edge_5c045_',
    'fillpoly_edge_5c05b_',
    'fillpoly_edge_5c082_',
    'fillpoly_edge_5c08a_',
    'fillpoly_edge_5c094_',
    'fillpoly_edge_5c0a8_',
    'fillpoly_edge_5c0ae_',
    'fillpoly_edge_5c0c4_',
    'fillpoly_edge_5c0ec_',
    'fillpoly_edge_5c10f_',
    'fillpoly_edge_5c11f_',
    'fillpoly_edge_5c133_',
    'fillpoly_edge_5c194_',
    'fillpoly_edge_5c136_',
    'fillpoly_edge_5c151_',
    'fillpoly_edge_5c172_',
    'fillpoly_edge_5c182_',
    'fillpoly_edge_5c197_',
    'fillpoly_edge_5c19e_',
    'fillpoly_edge_5c1a0_',
    'fillpoly_edge_5c1a7_',
    'fillpoly_edge_5c1a8_',
    'fillpoly_edge_5c1b2_',
    'fillpoly_edge_5c1be_',
    'fillpoly_edge_5bfc2_',
    'fillpoly_edge_5c0f2_',
    'fillpoly_edge_5c159_',
    'fillpoly_edge_5c0f7_',
    'fillpoly_edge_5c0fb_',
    'fillpoly_edge_5c15e_',
    'fillpoly_edge_5c103_',
    'fillpoly_edge_5c166_',
    'fillpoly_edge_5c105_',
    'fillpoly_edge_5c168_',
), 'polyedge'))
OBJECT_NAMES.update(dict.fromkeys((
    'fillpolygon_spans_5c1ca_',
    'fillpolygon_spans_5c1db_',
    'fillpolygon_spans_5c1f4_',
    'fillpolygon_spans_5c207_',
    'fillpolygon_spans_5c20d_',
    'fillpolygon_spans_5c23c_',
    'fillpolygon_spans_5c24f_',
    'fillpolygon_spans_5c25a_',
    'fillpolygon_spans_5c274_',
    'fillpolygon_spans_5c294_',
    'fillpolygon_spans_5c29c_',
    'fillpolygon_spans_5c2a0_',
    'fillpolygon_spans_5c2a3_',
    'fillpolygon_spans_5c2a5_',
    'fillpolygon_spans_5c2ae_',
    'fillpolygon_spans_5c2b0_',
    'fillpolygon_spans_5c2b7_',
    'fillpolygon_spans_5c2bb_',
    'fillpolygon_spans_5c2ca_',
    'fillpolygon_spans_5c2cc_',
    'fillpolygon_spans_5c2cd_',
    'fillpolygon_spans_5c2d1_',
    'fillpolygon_spans_5c2da_',
    'fillpolygon_spans_5c2dd_',
    'fillpolygon_spans_5c2e5_',
    'fillpolygon_spans_5c2f2_',
    'fillpolygon_spans_5c308_',
    'fillpolygon_spans_5c316_',
    'fillpolygon_spans_5c334_',
    'fillpolygon_spans_5c338_',
    'fillpolygon_spans_5c33b_',
    'fillpolygon_spans_5c355_',
    'fillpolygon_spans_5c357_',
), 'polyspan'))
OBJECT_NAMES.update(dict.fromkeys((
    'fillpolygon_opaque_5c375_',
    'fillpolygon_opaque_5c382_',
    'fillpolygon_opaque_5c3aa_',
    'fillpolygon_opaque_5c3ae_',
    'fillpolygon_opaque_5c3b0_',
    'fillpolygon_opaque_5c3cb_',
    'fillpolygon_opaque_5c3d5_',
    'fillpolygon_opaque_5c3f6_',
    'fillpolygon_opaque_5c41c_',
    'fillpolygon_opaque_5c42f_',
    'fillpolygon_opaque_5c431_',
    'fillpolygon_opaque_5c43b_',
    'fillpolygon_opaque_5c448_',
    'fillpolygon_opaque_5c47d_',
    'fillpolygon_opaque_5c452_',
    'fillpolygon_opaque_5c479_',
    'fillpolygon_opaque_5c47f_',
), 'polyopaq'))
OBJECT_NAMES.update(dict.fromkeys((
    'fillpolygon_masked_5c48e_',
    'fillpolygon_masked_5c49b_',
    'fillpolygon_masked_5c4e2_',
    'fillpolygon_masked_5c6ce_',
    'fillpolygon_masked_5c6b6_',
    'fillpolygon_masked_5c6e0_',
    'fillpolygon_masked_5c704_',
    'fillpolygon_masked_5c71c_',
    'fillpolygon_masked_5c73c_',
    'fillpolygon_masked_5c740_',
    'fillpolygon_masked_5c744_',
    'fillpolygon_masked_5c74c_',
), 'polymask'))
OBJECT_NAMES.update(dict.fromkeys((
    'fillpolygon_planar_masked_5c4e6_',
    'fillpolygon_planar_masked_5c537_',
    'fillpolygon_planar_masked_5c543_',
    'fillpolygon_planar_masked_5c558_',
    'fillpolygon_planar_masked_5c566_',
    'fillpolygon_planar_masked_5c62c_',
    'fillpolygon_planar_masked_5c572_',
    'fillpolygon_planar_masked_5c638_',
    'fillpolygon_planar_masked_5c576_',
    'fillpolygon_planar_masked_5c63c_',
    'fillpolygon_planar_masked_5c57a_',
    'fillpolygon_planar_masked_5c640_',
    'fillpolygon_planar_masked_5c588_',
    'fillpolygon_planar_masked_5c5a8_',
    'fillpolygon_planar_masked_5c5cb_',
    'fillpolygon_planar_masked_5c697_',
    'fillpolygon_planar_masked_5c5de_',
    'fillpolygon_planar_masked_5c6aa_',
    'fillpolygon_planar_masked_5c5e0_',
    'fillpolygon_planar_masked_5c6ac_',
    'fillpolygon_planar_masked_5c5ea_',
    'fillpolygon_planar_masked_5c5f5_',
    'fillpolygon_planar_masked_5c601_',
    'fillpolygon_planar_masked_5c612_',
    'fillpolygon_planar_masked_5c61c_',
    'fillpolygon_planar_masked_5c64a_',
    'fillpolygon_planar_masked_5c668_',
    'fillpolygon_planar_masked_5c674_',
    'fillpolygon_planar_masked_5c68a_',
    'fillpolygon_planar_masked_5c68f_',
    'fillpolygon_planar_masked_5c3f5_',
    'fillpolygon_planar_masked_5c557_',
    'fillpolygon_planar_masked_5c5a7_',
    'fillpolygon_planar_masked_5c5f4_',
    'fillpolygon_planar_masked_5c611_',
    'fillpolygon_planar_masked_5c61b_',
    'fillpolygon_planar_masked_5c667_',
    'fillpolygon_planar_masked_5c673_',
), 'polyplan'))
OBJECT_NAMES.update(dict.fromkeys((
    'draw2d_visibility_55231_',
    'draw2d_visibility_55241_',
    'draw2d_visibility_55291_',
    'draw2d_visibility_5524b_',
    'draw2d_visibility_55255_',
    'draw2d_visibility_55270_',
    'draw2d_visibility_55275_',
    'draw2d_visibility_5529b_',
    'draw2d_visibility_552c0_',
    'draw2d_visibility_552f5_',
    'draw2d_visibility_552c4_',
    'draw2d_visibility_552f9_',
    'draw2d_visibility_55305_',
    'draw2d_visibility_552c8_',
    'draw2d_visibility_552fd_',
    'draw2d_visibility_552cc_',
    'draw2d_visibility_55309_',
    'draw2d_visibility_5531e_',
    'draw2d_visibility_55330_',
    'draw2d_visibility_55342_',
    'draw2d_visibility_55347_',
    'draw2d_visibility_55356_',
    'draw2d_visibility_55360_',
    'draw2d_visibility_5536e_',
), 'mapvis'))
OBJECT_NAMES.update(dict.fromkeys((
    'draw_2d_map_wall_lines_55382_',
    'draw_2d_map_wall_lines_5538d_',
    'draw_2d_map_wall_lines_55397_',
    'draw_2d_map_wall_lines_553aa_',
    'draw_2d_map_wall_lines_553c9_',
    'draw_2d_map_wall_lines_553e6_',
    'draw_2d_map_wall_lines_553e8_',
    'draw_2d_map_wall_lines_553fd_',
    'draw_2d_map_wall_lines_5540d_',
    'draw_2d_map_wall_lines_5540b_',
    'draw_2d_map_wall_lines_55417_',
    'draw_2d_map_wall_lines_55419_',
    'draw_2d_map_wall_lines_5541d_',
    'draw_2d_map_wall_lines_55428_',
    'draw_2d_map_wall_lines_554c3_',
    'draw_2d_map_wall_lines_55500_',
    'draw_2d_map_wall_lines_5550d_',
    'draw_2d_map_wall_lines_5551d_',
    'draw_2d_map_wall_lines_55526_',
    'draw_2d_map_wall_lines_55532_',
    'draw_2d_map_wall_lines_5553b_',
    'draw_2d_map_wall_lines_55457_',
    'draw_2d_map_wall_lines_55464_',
    'draw_2d_map_wall_lines_55472_',
    'draw_2d_map_wall_lines_55476_',
    'draw_2d_map_wall_lines_5547c_',
    'draw_2d_map_wall_lines_55493_',
    'draw_2d_map_wall_lines_554a2_',
    'draw_2d_map_wall_lines_554b1_',
    'draw_2d_map_wall_lines_554c8_',
    'draw_2d_map_wall_lines_554d6_',
    'draw_2d_map_wall_lines_554da_',
    'draw_2d_map_wall_lines_554f0_',
    'draw_2d_map_wall_lines_554f7_',
    'draw_2d_map_wall_lines_55452_',
    'draw_2d_map_wall_lines_5549d_',
    'draw_2d_map_wall_lines_554be_',
    'draw_2d_map_wall_lines_554fb_',
), 'maplines'))
OBJECT_NAMES.update(dict.fromkeys((
    'draw_2d_map_wall_markers_5554c_',
    'draw_2d_map_wall_markers_55556_',
    'draw_2d_map_wall_markers_5555d_',
    'draw_2d_map_wall_markers_55565_',
    'draw_2d_map_wall_markers_5556d_',
    'draw_2d_map_wall_markers_5557b_',
    'draw_2d_map_wall_markers_5559c_',
    'draw_2d_map_wall_markers_555a0_',
    'draw_2d_map_wall_markers_555b0_',
    'draw_2d_map_wall_markers_555c9_',
    'draw_2d_map_wall_markers_555f7_',
    'draw_2d_map_wall_markers_5561b_',
    'draw_2d_map_wall_markers_5563f_',
    'draw_2d_map_wall_markers_55663_',
    'draw_2d_map_wall_markers_55687_',
    'draw_2d_map_wall_markers_556ab_',
    'draw_2d_map_wall_markers_556cf_',
    'draw_2d_map_wall_markers_556f3_',
    'draw_2d_map_wall_markers_55717_',
    'draw_2d_map_wall_markers_5573b_',
    'draw_2d_map_wall_markers_5575f_',
    'draw_2d_map_wall_markers_55780_',
    'draw_2d_map_wall_markers_557a4_',
    'draw_2d_map_wall_markers_557c8_',
    'draw_2d_map_wall_markers_557e9_',
    'draw_2d_map_wall_markers_555d7_',
    'draw_2d_map_wall_markers_555d9_',
    'draw_2d_map_wall_markers_555fd_',
    'draw_2d_map_wall_markers_55621_',
    'draw_2d_map_wall_markers_55645_',
    'draw_2d_map_wall_markers_55669_',
    'draw_2d_map_wall_markers_5568d_',
    'draw_2d_map_wall_markers_556b1_',
    'draw_2d_map_wall_markers_556d5_',
    'draw_2d_map_wall_markers_556f9_',
    'draw_2d_map_wall_markers_5571d_',
    'draw_2d_map_wall_markers_55741_',
    'draw_2d_map_wall_markers_55762_',
    'draw_2d_map_wall_markers_55786_',
    'draw_2d_map_wall_markers_557aa_',
    'draw_2d_map_wall_markers_557cb_',
    'draw_2d_map_wall_markers_557ef_',
    'draw_2d_map_wall_markers_555db_',
    'draw_2d_map_wall_markers_555ff_',
    'draw_2d_map_wall_markers_55623_',
    'draw_2d_map_wall_markers_55647_',
    'draw_2d_map_wall_markers_5566b_',
    'draw_2d_map_wall_markers_5568f_',
    'draw_2d_map_wall_markers_556b3_',
    'draw_2d_map_wall_markers_556d7_',
    'draw_2d_map_wall_markers_556fb_',
    'draw_2d_map_wall_markers_5571f_',
    'draw_2d_map_wall_markers_55743_',
    'draw_2d_map_wall_markers_55764_',
    'draw_2d_map_wall_markers_55788_',
    'draw_2d_map_wall_markers_557ac_',
    'draw_2d_map_wall_markers_557cd_',
    'draw_2d_map_wall_markers_557f1_',
    'draw_2d_map_wall_markers_555cf_',
    'draw_2d_map_wall_markers_555e0_',
    'draw_2d_map_wall_markers_55604_',
    'draw_2d_map_wall_markers_55628_',
    'draw_2d_map_wall_markers_5564c_',
    'draw_2d_map_wall_markers_55670_',
    'draw_2d_map_wall_markers_55694_',
    'draw_2d_map_wall_markers_556b8_',
    'draw_2d_map_wall_markers_556dc_',
    'draw_2d_map_wall_markers_55700_',
    'draw_2d_map_wall_markers_55724_',
    'draw_2d_map_wall_markers_55748_',
    'draw_2d_map_wall_markers_55769_',
    'draw_2d_map_wall_markers_5578d_',
    'draw_2d_map_wall_markers_557b1_',
    'draw_2d_map_wall_markers_557d2_',
    'draw_2d_map_wall_markers_557f6_',
    'draw_2d_map_wall_markers_555e6_',
    'draw_2d_map_wall_markers_555e9_',
    'draw_2d_map_wall_markers_5560a_',
    'draw_2d_map_wall_markers_5560d_',
    'draw_2d_map_wall_markers_5562e_',
    'draw_2d_map_wall_markers_55631_',
    'draw_2d_map_wall_markers_55652_',
    'draw_2d_map_wall_markers_55655_',
    'draw_2d_map_wall_markers_55676_',
    'draw_2d_map_wall_markers_55679_',
    'draw_2d_map_wall_markers_5569a_',
    'draw_2d_map_wall_markers_5569d_',
    'draw_2d_map_wall_markers_556be_',
    'draw_2d_map_wall_markers_556c1_',
    'draw_2d_map_wall_markers_556e2_',
    'draw_2d_map_wall_markers_556e5_',
    'draw_2d_map_wall_markers_55706_',
    'draw_2d_map_wall_markers_55709_',
    'draw_2d_map_wall_markers_5572a_',
    'draw_2d_map_wall_markers_5572d_',
    'draw_2d_map_wall_markers_5574e_',
    'draw_2d_map_wall_markers_55751_',
    'draw_2d_map_wall_markers_5576f_',
    'draw_2d_map_wall_markers_55772_',
    'draw_2d_map_wall_markers_55793_',
    'draw_2d_map_wall_markers_55796_',
    'draw_2d_map_wall_markers_557b7_',
    'draw_2d_map_wall_markers_557ba_',
    'draw_2d_map_wall_markers_557d8_',
    'draw_2d_map_wall_markers_557db_',
    'draw_2d_map_wall_markers_557fc_',
    'draw_2d_map_wall_markers_557ff_',
    'draw_2d_map_wall_markers_5580d_',
    'draw_2d_map_wall_markers_55811_',
    'draw_2d_map_wall_markers_55812_',
    'draw_2d_map_wall_markers_55819_',
), 'mapmark'))
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in MAP_SPRITE_SHARED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'draw_2d_map_sprite_markers_55825_',
    'draw_2d_map_sprite_markers_5582d_',
    'draw_2d_map_sprite_markers_55835_',
    'draw_2d_map_sprite_markers_55843_',
    'draw_2d_map_sprite_markers_5584e_',
    'draw_2d_map_sprite_markers_5585b_',
    'draw_2d_map_sprite_markers_558aa_',
    'draw_2d_map_sprite_markers_55867_',
    'draw_2d_map_sprite_markers_5588c_',
    'draw_2d_map_sprite_markers_55898_',
    'draw_2d_map_sprite_markers_5589c_',
    'draw_2d_map_sprite_markers_558a5_',
    'draw_2d_map_sprite_markers_558b6_',
    'draw_2d_map_sprite_markers_558d9_',
    'draw_2d_map_sprite_markers_558e7_',
    'draw_2d_map_sprite_markers_55908_',
    'draw_2d_map_sprite_markers_5590c_',
    'draw_2d_map_sprite_markers_55928_',
    'draw_2d_map_sprite_markers_5593e_',
    'draw_2d_map_sprite_markers_5595c_',
    'draw_2d_map_sprite_markers_55967_',
    'draw_2d_map_sprite_markers_5597d_',
    'draw_2d_map_sprite_markers_55991_',
    'draw_2d_map_sprite_markers_5599a_',
    'draw_2d_map_sprite_markers_55b65_',
    'draw_2d_map_sprite_markers_55b89_',
    'draw_2d_map_sprite_markers_55bad_',
    'draw_2d_map_sprite_markers_55bd1_',
    'draw_2d_map_sprite_markers_559b3_',
), 'mapsmark'))
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in MAP_ARROW_SHARED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'draw_2d_map_arrow_crosshair_55bf5_',
    'draw_2d_map_arrow_crosshair_55c34_',
    'draw_2d_map_arrow_crosshair_55d6b_',
    'draw_2d_map_arrow_crosshair_55d98_',
    'draw_2d_map_arrow_crosshair_55c28_',
    'draw_2d_map_arrow_crosshair_55d65_',
    'draw_2d_map_arrow_crosshair_55d92_',
    'draw_2d_map_arrow_crosshair_55c18_',
    'draw_2d_map_arrow_crosshair_55c4b_',
    'draw_2d_map_arrow_crosshair_55d82_',
    'draw_2d_map_arrow_crosshair_55daf_',
    'draw_2d_map_arrow_crosshair_55c22_',
    'draw_2d_map_arrow_crosshair_55c55_',
    'draw_2d_map_arrow_crosshair_55d8c_',
    'draw_2d_map_arrow_crosshair_55db9_',
    'draw_2d_map_arrow_crosshair_55c24_',
    'draw_2d_map_arrow_crosshair_55c57_',
    'draw_2d_map_arrow_crosshair_55c5b_',
    'draw_2d_map_arrow_crosshair_55c70_',
    'draw_2d_map_arrow_crosshair_55d34_',
    'draw_2d_map_arrow_crosshair_55d3c_',
    'draw_2d_map_arrow_crosshair_55d44_',
    'draw_2d_map_arrow_crosshair_55d48_',
    'draw_2d_map_arrow_crosshair_55d5b_',
    'draw_2d_map_arrow_crosshair_55d8e_',
    'draw_2d_map_arrow_crosshair_55dbb_',
    'draw_2d_map_arrow_crosshair_55dc6_',
    'draw_2d_map_arrow_crosshair_55de3_',
    'draw_2d_map_arrow_crosshair_55dee_',
    'draw_2d_map_arrow_crosshair_55e0a_',
    'draw_2d_map_arrow_crosshair_55c95_',
    'draw_2d_map_arrow_crosshair_55ca1_',
    'draw_2d_map_arrow_crosshair_55cb2_',
    'draw_2d_map_arrow_crosshair_55cc2_',
    'draw_2d_map_arrow_crosshair_55ccc_',
    'draw_2d_map_arrow_crosshair_55cdc_',
    'draw_2d_map_arrow_crosshair_55ce8_',
    'draw_2d_map_arrow_crosshair_55cf4_',
    'draw_2d_map_arrow_crosshair_55d04_',
    'draw_2d_map_arrow_crosshair_55d09_',
    'draw_2d_map_arrow_crosshair_55d1c_',
), 'maparrow'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawrooms_view_44799_',
    'drawrooms_view_447b6_',
    'drawrooms_view_447bc_',
    'drawrooms_view_447d6_',
    'drawrooms_view_447fe_',
    'drawrooms_view_44818_',
    'drawrooms_view_4481e_',
    'drawrooms_view_4484a_',
    'drawrooms_view_44860_',
    'drawrooms_view_44871_',
    'drawrooms_view_44881_',
    'drawrooms_view_4489a_',
    'drawrooms_view_448dc_',
    'drawrooms_view_448e5_',
    'drawrooms_view_44934_',
    'drawrooms_view_448f6_',
    'drawrooms_view_44915_',
    'drawrooms_view_4491b_',
    'drawrooms_view_4491d_',
    'drawrooms_view_44945_',
    'drawrooms_view_44964_',
    'drawrooms_view_4492d_',
    'drawrooms_view_4497d_',
    'drawrooms_view_44987_',
), 'roomview'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawrooms_scan_4498c_',
    'drawrooms_scan_44995_',
    'drawrooms_scan_449a0_',
    'drawrooms_scan_449ac_',
    'drawrooms_scan_449bb_',
    'drawrooms_scan_449d9_',
    'drawrooms_scan_449df_',
    'drawrooms_scan_449f7_',
    'drawrooms_scan_449fa_',
    'drawrooms_scan_44a54_',
    'drawrooms_scan_44a82_',
    'drawrooms_scan_44a92_',
    'drawrooms_scan_44aae_',
    'drawrooms_scan_44abe_',
    'drawrooms_scan_44acc_',
    'drawrooms_scan_44ad4_',
    'drawrooms_scan_44ae3_',
    'drawrooms_scan_44aef_',
    'drawrooms_scan_44b27_',
    'drawrooms_scan_44afc_',
    'drawrooms_scan_44b34_',
    'drawrooms_scan_44b06_',
    'drawrooms_scan_44b3e_',
    'drawrooms_scan_44b0e_',
    'drawrooms_scan_44b48_',
    'drawrooms_scan_44b0f_',
    'drawrooms_scan_44b49_',
    'drawrooms_scan_44b1a_',
    'drawrooms_scan_44b46_',
    'drawrooms_scan_44b1e_',
    'drawrooms_scan_44b54_',
    'drawrooms_scan_44b5b_',
    'drawrooms_scan_44b64_',
    'drawrooms_scan_44b6e_',
    'drawrooms_scan_44b9f_',
), 'roomscan'))
OBJECT_NAMES.update(dict.fromkeys((
    'scansector_entry_44be0_',
    'scansector_entry_44be9_',
    'scansector_entry_44bf2_',
    'scansector_entry_44c10_',
    'scansector_entry_44c25_',
    'scansector_entry_44c50_',
    'scansector_entry_44c66_',
    'scansector_entry_44c73_',
    'scansector_entry_44c7d_',
    'scansector_entry_44c87_',
    'scansector_entry_44c93_',
    'scansector_entry_44cb7_',
    'scansector_entry_44ccb_',
    'scansector_entry_44cec_',
    'scansector_entry_44d05_',
    'scansector_entry_44d12_',
    'scansector_entry_44d23_',
    'scansector_entry_44d4b_',
), 'scnentry'))
OBJECT_NAMES.update(dict.fromkeys((
    'scansector_portals_44da4_',
    'scansector_portals_44db0_',
    'scansector_portals_44db4_',
    'scansector_portals_44ddc_',
    'scansector_portals_44de6_',
    'scansector_portals_44ddf_',
    'scansector_portals_44de8_',
    'scansector_portals_44df3_',
    'scansector_portals_44e08_',
    'scansector_portals_44e2c_',
    'scansector_portals_44e4c_',
    'scansector_portals_44e74_',
    'scansector_portals_44e78_',
    'scansector_portals_44e92_',
    'scansector_portals_44e9d_',
    'scansector_portals_44eae_',
    'scansector_portals_44ed1_',
    'scansector_portals_44efa_',
    'scansector_portals_44efe_',
    'scansector_portals_44f02_',
    'scansector_portals_44f06_',
), 'scnporta'))
OBJECT_NAMES.update(dict.fromkeys((
    'scansector_bunches_4517c_',
    'scansector_bunches_451cc_',
    'scansector_bunches_451e1_',
    'scansector_bunches_451f1_',
    'scansector_bunches_4520a_',
    'scansector_bunches_4520e_',
    'scansector_bunches_45212_',
    'scansector_bunches_45213_',
    'scansector_bunches_45216_',
    'scansector_bunches_4521e_',
    'scansector_bunches_4522d_',
    'scansector_bunches_4523c_',
    'scansector_bunches_45263_',
    'scansector_bunches_45273_',
    'scansector_bunches_452a2_',
    'scansector_bunches_452a6_',
    'scansector_bunches_452b3_',
    'scansector_bunches_452bd_',
    'scansector_bunches_452c8_',
    'scansector_bunches_452d9_',
    'scansector_bunches_452dd_',
    'scansector_bunches_452f3_',
    'scansector_bunches_45300_',
), 'scnbunch'))
OBJECT_NAMES.update(dict.fromkeys((
    'scansector_clipping_44f29_',
    'scansector_clipping_44f4e_',
    'scansector_clipping_44f5a_',
    'scansector_clipping_44f65_',
    'scansector_clipping_44f80_',
    'scansector_clipping_44f88_',
    'scansector_clipping_44f98_',
    'scansector_clipping_44fa0_',
    'scansector_clipping_44fa8_',
    'scansector_clipping_44fb6_',
    'scansector_clipping_44fd6_',
    'scansector_clipping_44fdf_',
    'scansector_clipping_44ff7_',
    'scansector_clipping_45000_',
    'scansector_clipping_45010_',
    'scansector_clipping_45022_',
    'scansector_clipping_45044_',
    'scansector_clipping_45049_',
    'scansector_clipping_4504d_',
    'scansector_clipping_45053_',
    'scansector_clipping_45064_',
    'scansector_clipping_4507e_',
    'scansector_clipping_4508e_',
    'scansector_clipping_4509a_',
    'scansector_clipping_450a2_',
    'scansector_clipping_450b2_',
    'scansector_clipping_450d3_',
    'scansector_clipping_450dc_',
    'scansector_clipping_450f4_',
    'scansector_clipping_450fd_',
    'scansector_clipping_4510a_',
    'scansector_clipping_45116_',
    'scansector_clipping_45133_',
    'scansector_clipping_45145_',
    'scansector_clipping_4514f_',
    'scansector_clipping_4516e_',
), 'scnclip'))
OBJECT_NAMES.update(dict.fromkeys((
    'grouscan_columns_5fd05_',
    'grouscan_columns_5fd2f_',
    'grouscan_columns_5fd63_',
    'grouscan_columns_5fd81_',
    'grouscan_columns_5fde7_',
    'grouscan_columns_5fdaa_',
    'grouscan_columns_5fdc8_',
    'grouscan_columns_5fe10_',
    'grouscan_columns_5fe2e_',
    'grouscan_columns_5fdcc_',
    'grouscan_columns_5fe32_',
    'grouscan_columns_5fe4c_',
    'grouscan_columns_5fe6e_',
    'grouscan_columns_5fe73_',
    'grouscan_columns_5febf_',
), 'gcolrast'))
OBJECT_NAMES.update({name: OBJECT_NAMES[source] for name, source in GROUSCAN_SHADE_SHARED_LEAVES.items()})
OBJECT_NAMES.update(dict.fromkeys((
    'grouscan_shades_5fb6a_',
    'grouscan_shades_5fb74_',
    'grouscan_shades_5fb92_',
    'grouscan_shades_5fbae_',
    'grouscan_shades_5fb96_',
    'grouscan_shades_5fb98_',
    'grouscan_shades_5fbb4_',
    'grouscan_shades_5fb9b_',
    'grouscan_shades_5fbb2_',
    'grouscan_shades_5fbb5_',
    'grouscan_shades_5fbc5_',
    'grouscan_shades_5fbda_',
    'grouscan_shades_5fc01_',
    'grouscan_shades_5fc78_',
    'grouscan_shades_5fc05_',
    'grouscan_shades_5fc8a_',
    'grouscan_shades_5fc86_',
    'grouscan_shades_5fc4c_',
    'grouscan_shades_5fccd_',
    'grouscan_shades_5fc54_',
    'grouscan_shades_5fcd5_',
    'grouscan_shades_5fc5b_',
    'grouscan_shades_5fc6f_',
    'grouscan_shades_5fc72_',
    'grouscan_shades_5fcdc_',
), 'gcolshad'))
OBJECT_NAMES.update(dict.fromkeys((
    'grouscan_axes_5f468_',
    'grouscan_axes_5f4bb_',
    'grouscan_axes_5f4d7_',
    'grouscan_axes_5f501_',
    'grouscan_axes_5f534_',
    'grouscan_axes_5f563_',
    'grouscan_axes_5f581_',
    'grouscan_axes_5f5a2_',
    'grouscan_axes_5f5c6_',
    'grouscan_axes_5f5eb_',
    'grouscan_axes_5f5f6_',
    'grouscan_axes_5f619_',
    'grouscan_axes_5f649_',
    'grouscan_axes_5f673_',
    'grouscan_axes_5f6c8_',
    'grouscan_axes_5f6f0_',
    'grouscan_axes_5f720_',
    'grouscan_axes_5f74a_',
    'grouscan_axes_5f66b_',
    'grouscan_axes_5f6e8_',
    'grouscan_axes_5f742_',
    'grouscan_axes_5f609_',
    'grouscan_axes_5f617_',
), 'gaxes'))
OBJECT_NAMES.update(dict.fromkeys((
    'grouscan_texture_5f74f_',
    'grouscan_texture_5f7d1_',
    'grouscan_texture_5f804_',
    'grouscan_texture_5f758_',
    'grouscan_texture_5f7af_',
    'grouscan_texture_5f7b6_',
    'grouscan_texture_5f7da_',
    'grouscan_texture_5f80d_',
    'grouscan_texture_5f835_',
    'grouscan_texture_5f879_',
    'grouscan_texture_5f88e_',
    'grouscan_texture_5f89e_',
    'grouscan_texture_5f8b0_',
    'grouscan_texture_5f8c0_',
    'grouscan_texture_5f8c5_',
    'grouscan_texture_5f90a_',
    'grouscan_texture_5f918_',
    'grouscan_texture_5f93c_',
    'grouscan_texture_5f94e_',
    'grouscan_texture_5f950_',
    'grouscan_texture_5f968_',
    'grouscan_texture_5f974_',
    'grouscan_texture_5f976_',
    'grouscan_texture_5f988_',
    'grouscan_texture_5f9b1_',
), 'gtexmap'))
OBJECT_NAMES.update(dict.fromkeys((
    'grouscan_startup_5f9d7_',
    'grouscan_startup_5f9ff_',
    'grouscan_startup_5fa12_',
    'grouscan_startup_5fa17_',
    'grouscan_startup_5fa26_',
    'grouscan_startup_5fa37_',
    'grouscan_startup_5faa1_',
    'grouscan_startup_5faa9_',
    'grouscan_startup_5fab3_',
    'grouscan_startup_5fac5_',
    'grouscan_startup_5fad3_',
    'grouscan_startup_5fadc_',
    'grouscan_startup_5faef_',
    'grouscan_startup_5faf3_',
    'grouscan_startup_5faf5_',
    'grouscan_startup_5faf6_',
    'grouscan_startup_5fb0a_',
    'grouscan_startup_5fb2b_',
    'grouscan_startup_5fb31_',
    'grouscan_startup_5fb35_',
    'grouscan_startup_5fb50_',
    'grouscan_startup_5fb55_',
    'grouscan_startup_5fb58_',
    'grouscan_startup_5fb5a_',
), 'grastini'))
OBJECT_NAMES.update(dict.fromkeys((
    'grouscan_float_depth_5f5df_',
    'grouscan_float_depth_5fc1a_',
    'grouscan_float_depth_5fc22_',
    'grouscan_float_depth_5fc9b_',
    'grouscan_float_depth_5fca3_',
    'grouscan_float_depth_5fd9a_',
    'grouscan_float_depth_5fda2_',
    'grouscan_float_depth_5fe00_',
    'grouscan_float_depth_5fe08_',
), 'gfloat'))
OBJECT_NAMES.update(dict.fromkeys((
    'overhead_sector_3282a_',
    'overhead_sector_32831_',
    'overhead_sector_32841_',
    'overhead_sector_3284d_',
    'overhead_sector_3285c_',
    'overhead_sector_32863_',
), 'maptotal'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_portal_32849_',
    'map_overlay_portal_32854_',
    'map_overlay_portal_32866_',
    'map_overlay_portal_32871_',
    'map_overlay_portal_32884_',
    'map_overlay_portal_328a9_',
    'map_overlay_portal_328b6_',
    'map_overlay_portal_328df_',
    'map_overlay_portal_328f9_',
    'map_overlay_portal_32905_',
    'map_overlay_portal_32921_',
    'map_overlay_portal_329e9_',
), 'mapframe'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_floor_32944_',
    'map_overlay_floor_32960_',
    'map_overlay_floor_3297c_',
    'map_overlay_floor_32995_',
    'map_overlay_floor_329a7_',
    'map_overlay_floor_329bb_',
    'map_overlay_floor_329bd_',
    'map_overlay_floor_329c0_',
    'map_overlay_floor_329d7_',
), 'mapfloor'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_projection_329f1_',
    'map_overlay_projection_32a2d_',
    'map_overlay_projection_32a65_',
    'map_overlay_projection_32aa2_',
    'map_overlay_projection_32abe_',
    'map_overlay_projection_32ae0_',
    'map_overlay_projection_32af6_',
), 'mapprv2'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_sprite_32b33_',
    'map_overlay_sprite_32b3b_',
    'map_overlay_sprite_32b3f_',
    'map_overlay_sprite_32b4d_',
    'map_overlay_sprite_32b51_',
    'map_overlay_sprite_32b64_',
    'map_overlay_sprite_32b85_',
    'map_overlay_sprite_32b92_',
    'map_overlay_sprite_32bc1_',
    'map_overlay_sprite_32be4_',
    'map_overlay_sprite_32bec_',
    'map_overlay_sprite_32bf9_',
    'map_overlay_sprite_32c01_',
    'map_overlay_sprite_32c30_',
), 'ovmapspr'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_interpolation_32c3b_',
    'map_overlay_interpolation_32c42_',
    'map_overlay_interpolation_32c4d_',
    'map_overlay_interpolation_32c54_',
    'map_overlay_interpolation_32c58_',
    'map_overlay_interpolation_32c5f_',
    'map_overlay_interpolation_32c6d_',
    'map_overlay_interpolation_32c7c_',
    'map_overlay_interpolation_32c8d_',
    'map_overlay_interpolation_32c9e_',
    'map_overlay_interpolation_32cac_',
    'map_overlay_interpolation_32cb5_',
    'map_overlay_interpolation_32cd8_',
    'map_overlay_interpolation_32cf8_',
), 'ovinterp'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_facing_32d28_',
    'map_overlay_facing_32d31_',
    'map_overlay_facing_32d6f_',
    'map_overlay_facing_32d9c_',
    'map_overlay_facing_32dbb_',
    'map_overlay_facing_32dd9_',
    'map_overlay_facing_32df5_',
    'map_overlay_facing_32e11_',
    'map_overlay_facing_32e1f_',
    'map_overlay_facing_32e37_',
    'map_overlay_facing_32e55_',
    'map_overlay_facing_32e77_',
), 'ovfacing'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_arrow_32e8a_',
    'map_overlay_arrow_32e92_',
    'map_overlay_arrow_32e9f_',
    'map_overlay_arrow_32f10_',
    'map_overlay_arrow_32f34_',
    'map_overlay_arrow_32f37_',
    'map_overlay_arrow_32f47_',
    'map_overlay_arrow_32f48_',
    'map_overlay_arrow_32f4a_',
    'map_overlay_arrow_32f4e_',
), 'ovarrv3'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_billboard_32f53_',
    'map_overlay_billboard_32f70_',
    'map_overlay_billboard_32f92_',
    'map_overlay_billboard_32fb9_',
    'map_overlay_billboard_32fc8_',
    'map_overlay_billboard_32fe4_',
), 'ovbill'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_icon_32ff8_',
    'map_overlay_icon_33002_',
    'map_overlay_icon_3300b_',
    'map_overlay_icon_33014_',
    'map_overlay_icon_3301c_',
    'map_overlay_icon_33020_',
    'map_overlay_icon_33030_',
    'map_overlay_icon_33046_',
    'map_overlay_icon_33074_',
), 'ovicon'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_wall_sprite_3307e_',
    'map_overlay_wall_sprite_330b0_',
    'map_overlay_wall_sprite_330c0_',
    'map_overlay_wall_sprite_330c2_',
    'map_overlay_wall_sprite_33127_',
), 'ovwalls'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_wall_edge_3314e_',
    'map_overlay_wall_edge_33157_',
    'map_overlay_wall_edge_33166_',
    'map_overlay_wall_edge_3317f_',
    'map_overlay_wall_edge_33188_',
    'map_overlay_wall_edge_33193_',
    'map_overlay_wall_edge_331a4_',
    'map_overlay_wall_edge_331ea_',
    'map_overlay_wall_edge_3321b_',
    'map_overlay_wall_edge_3325a_',
    'map_overlay_wall_edge_33287_',
    'map_overlay_wall_edge_33291_',
), 'ovedges'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_floor_sprite_332c0_',
    'map_overlay_floor_sprite_332db_',
    'map_overlay_floor_sprite_33322_',
    'map_overlay_floor_sprite_33332_',
    'map_overlay_floor_sprite_33334_',
    'map_overlay_floor_sprite_33390_',
    'map_overlay_floor_sprite_333cb_',
), 'ovfloor'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_floor_corner_333f5_',
    'map_overlay_floor_corner_3341e_',
    'map_overlay_floor_corner_33438_',
    'map_overlay_floor_corner_33443_',
    'map_overlay_floor_corner_33466_',
    'map_overlay_floor_corner_3349f_',
    'map_overlay_floor_corner_334b7_',
    'map_overlay_floor_corner_3350f_',
    'map_overlay_floor_corner_33540_',
    'map_overlay_floor_corner_33561_',
), 'ovcorn'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_floor_lines_3357d_',
    'map_overlay_floor_lines_335b2_',
    'map_overlay_floor_lines_335c3_',
    'map_overlay_floor_lines_335f5_',
    'map_overlay_floor_lines_33623_',
    'map_overlay_floor_lines_33645_',
    'map_overlay_floor_lines_33661_',
), 'ovflproj'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_floor_draw_3368b_',
    'map_overlay_floor_draw_336be_',
    'map_overlay_floor_draw_336c9_',
    'map_overlay_floor_draw_336da_',
    'map_overlay_floor_draw_336f2_',
    'map_overlay_floor_draw_336fb_',
    'map_overlay_floor_draw_3370e_',
    'map_overlay_floor_draw_33715_',
    'map_overlay_floor_draw_33718_',
    'map_overlay_floor_draw_33727_',
    'map_overlay_floor_draw_3373b_',
), 'ovfldr2'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_traversal_33752_',
    'map_overlay_traversal_33772_',
    'map_overlay_traversal_33785_',
    'map_overlay_traversal_337cd_',
    'map_overlay_traversal_337d8_',
    'map_overlay_traversal_337f9_',
    'map_overlay_traversal_3380d_',
    'map_overlay_traversal_3381b_',
    'map_overlay_traversal_33828_',
), 'ovtrav'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_outer_wall_33790_',
    'map_overlay_outer_wall_337ac_',
    'map_overlay_outer_wall_338c8_',
    'map_overlay_outer_wall_3394e_',
    'map_overlay_outer_wall_33956_',
), 'ovouter'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_basis_327a8_',
    'map_overlay_basis_327fe_',
    'map_overlay_basis_32818_',
), 'ovbas'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_ebp_32844_',
    'map_overlay_ebp_3286a_',
    'map_overlay_ebp_32b38_',
    'map_overlay_ebp_32bb8_',
    'map_overlay_ebp_32e90_',
    'map_overlay_ebp_33120_',
    'map_overlay_ebp_3318f_',
    'map_overlay_ebp_33258_',
    'map_overlay_ebp_33387_',
    'map_overlay_ebp_3343f_',
    'map_overlay_ebp_334b3_',
    'map_overlay_ebp_336ee_',
    'map_overlay_ebp_33708_',
    'map_overlay_ebp_33762_',
    'map_overlay_ebp_337a7_',
    'map_overlay_ebp_337c6_',
    'map_overlay_ebp_33983_',
    'map_overlay_ebp_3399c_',
), 'ovebp'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_branch_32825_',
    'map_overlay_branch_3286c_',
    'map_overlay_branch_32b80_',
    'map_overlay_branch_32b8d_',
    'map_overlay_branch_32d23_',
    'map_overlay_branch_32f8d_',
    'map_overlay_branch_33079_',
    'map_overlay_branch_332bb_',
    'map_overlay_branch_33766_',
    'map_overlay_branch_3378b_',
    'map_overlay_branch_337c8_',
    'map_overlay_branch_3383d_',
), 'ovbran'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_branch_339a7_',
), 'ovguard'))
OBJECT_NAMES.update(dict.fromkeys((
    'inventory_panel_11631_',
    'inventory_panel_1164b_',
    'inventory_panel_11650_',
    'inventory_panel_1166b_',
    'inventory_panel_11673_',
    'inventory_panel_1167a_',
    'inventory_panel_1169a_',
    'inventory_panel_1169f_',
    'inventory_panel_116a6_',
    'inventory_panel_116ba_',
    'inventory_panel_116c6_',
    'inventory_panel_116cb_',
    'inventory_panel_116da_',
    'inventory_panel_116eb_',
    'inventory_panel_116ee_',
    'inventory_panel_116f5_',
    'inventory_panel_116fb_',
    'inventory_panel_1172a_',
    'inventory_panel_1172c_',
    'inventory_panel_1173b_',
    'inventory_panel_11743_',
    'inventory_panel_1175c_',
    'inventory_panel_11772_',
    'inventory_panel_11776_',
    'inventory_panel_11780_',
    'inventory_panel_11785_',
), 'invpan'))
OBJECT_NAMES.update(dict.fromkeys((
    'inventory_scroll_1178f_',
    'inventory_scroll_117a3_',
    'inventory_scroll_117a5_',
    'inventory_scroll_117af_',
    'inventory_scroll_117b7_',
    'inventory_scroll_117b9_',
    'inventory_scroll_117c8_',
    'inventory_scroll_117cf_',
    'inventory_scroll_117d1_',
    'inventory_scroll_117e4_',
    'inventory_scroll_117eb_',
    'inventory_scroll_117f9_',
    'inventory_scroll_11804_',
    'inventory_scroll_11808_',
    'inventory_scroll_1180f_',
    'inventory_scroll_11811_',
    'inventory_scroll_11816_',
    'inventory_scroll_1182b_',
    'inventory_scroll_11831_',
    'inventory_scroll_11853_',
    'inventory_scroll_1185b_',
    'inventory_scroll_1188b_',
    'inventory_scroll_11897_',
    'inventory_scroll_118ac_',
    'inventory_scroll_118b8_',
    'inventory_scroll_118d0_',
    'inventory_scroll_118db_',
    'inventory_scroll_118e0_',
    'inventory_scroll_118e7_',
    'inventory_scroll_118ec_',
    'inventory_scroll_118ff_',
    'inventory_scroll_11904_',
), 'invscrl'))
OBJECT_NAMES.update(dict.fromkeys((
    'inventory_grid_1190d_',
    'inventory_grid_11922_',
    'inventory_grid_11936_',
    'inventory_grid_11949_',
    'inventory_grid_11951_',
    'inventory_grid_1195c_',
    'inventory_grid_1197c_',
    'inventory_grid_11998_',
    'inventory_grid_119ba_',
    'inventory_grid_119c6_',
    'inventory_grid_119cf_',
    'inventory_grid_119d9_',
    'inventory_grid_119f2_',
    'inventory_grid_119f9_',
    'inventory_grid_11a11_',
    'inventory_grid_11a20_',
    'inventory_grid_11a2d_',
    'inventory_grid_11a2e_',
    'inventory_grid_11a36_',
    'inventory_grid_11a3a_',
    'inventory_grid_11a44_',
    'inventory_grid_11a48_',
    'inventory_grid_11a56_',
    'inventory_grid_11a5b_',
    'inventory_grid_11a62_',
    'inventory_grid_11a69_',
    'inventory_grid_11ab2_',
    'inventory_grid_11af3_',
    'inventory_grid_11b07_',
    'inventory_grid_11b15_',
    'inventory_grid_11b2a_',
), 'invgrid'))
OBJECT_NAMES.update(dict.fromkeys((
    'inventory_draw_11a6e_',
    'inventory_draw_11a71_',
    'inventory_draw_11a76_',
    'inventory_draw_11a7e_',
    'inventory_draw_11a8b_',
    'inventory_draw_11a94_',
    'inventory_draw_11a9b_',
    'inventory_draw_11aa0_',
    'inventory_draw_11aba_',
    'inventory_draw_11abd_',
    'inventory_draw_11abe_',
    'inventory_draw_11ac3_',
    'inventory_draw_11ac8_',
    'inventory_draw_11acd_',
    'inventory_draw_11cd0_',
    'inventory_draw_11cd4_',
    'inventory_draw_11cd8_',
    'inventory_draw_11cd9_',
    'inventory_draw_11cde_',
    'inventory_draw_11ce3_',
    'inventory_draw_11e16_',
    'inventory_draw_11e1a_',
    'inventory_draw_11e1f_',
    'inventory_draw_11e23_',
    'inventory_draw_11e24_',
    'inventory_draw_11e29_',
), 'invdraw'))
OBJECT_NAMES.update(dict.fromkeys((
    'inventory_drop_11d20_',
    'inventory_drop_11d42_',
    'inventory_drop_11d73_',
    'inventory_drop_11db0_',
    'inventory_drop_11dc9_',
    'inventory_drop_11dd9_',
    'inventory_drop_11e05_',
    'inventory_drop_11e0d_',
), 'invdrop'))
OBJECT_NAMES.update(dict.fromkeys((
    'inventory_pickup_11b38_',
    'inventory_pickup_11b55_',
    'inventory_pickup_11b6e_',
    'inventory_pickup_11b7e_',
    'inventory_pickup_11bb7_',
    'inventory_pickup_11bbe_',
    'inventory_pickup_11bc7_',
    'inventory_pickup_11be0_',
    'inventory_pickup_11bf0_',
    'inventory_pickup_11bf9_',
    'inventory_pickup_11c06_',
    'inventory_pickup_11c10_',
    'inventory_pickup_11c1e_',
    'inventory_pickup_11c3d_',
    'inventory_pickup_11c5b_',
    'inventory_pickup_11c60_',
    'inventory_pickup_11c69_',
    'inventory_pickup_11ca7_',
    'inventory_pickup_11cab_',
    'inventory_pickup_11cb9_',
    'inventory_pickup_11cbd_',
), 'invpick'))
OBJECT_NAMES.update(dict.fromkeys((
    'save_preview_39a1a_',
    'save_preview_39a2e_',
    'save_preview_39a56_',
    'save_preview_39a6b_',
    'save_preview_39a82_',
    'save_preview_39a89_',
    'save_preview_39a9b_',
    'save_preview_39aa2_',
    'save_preview_39aa9_',
    'save_preview_39aab_',
    'save_preview_39ac7_',
    'save_preview_39af3_',
    'save_preview_39b03_',
    'save_preview_39b06_',
    'save_preview_39b24_',
    'save_preview_39b58_',
    'save_preview_39b71_',
    'save_preview_39b74_',
    'save_preview_39b7b_',
    'save_preview_39b95_',
    'save_preview_39b9d_',
    'save_preview_39bac_',
    'save_preview_39c00_',
), 'svprev'))
OBJECT_NAMES.update(dict.fromkeys((
    'path_target_19c7d_',
    'path_target_19c83_',
    'path_target_19c98_',
    'path_target_19c9c_',
    'path_target_19cc6_',
    'path_target_19cd2_',
    'path_target_19cdf_',
    'path_target_19ce9_',
    'path_target_19cf5_',
    'path_target_19cfc_',
    'path_target_19d0b_',
    'path_target_19d0d_',
    'path_target_19d19_',
    'path_target_19d1f_',
    'path_target_19d35_',
    'path_target_19d46_',
    'path_target_19d49_',
    'path_target_19d53_',
    'path_target_19d64_',
    'path_target_19d6b_',
    'path_target_19d75_',
    'path_target_19d92_',
    'path_target_19ef3_',
    'path_target_19ef8_',
    'path_target_19f01_',
    'path_target_19f0b_',
    'path_target_19f15_',
    'path_target_19f1f_',
    'path_target_19f22_',
    'path_target_19f2d_',
    'path_target_19f33_',
    'path_target_19f3c_',
    'path_target_19f57_',
    'path_target_19f61_',
    'path_target_19f72_',
    'path_target_19f93_',
    'path_target_19f9c_',
    'path_target_19f9f_',
    'path_target_19fb1_',
), 'pathtarg'))
OBJECT_NAMES.update(dict.fromkeys((
    'path_target_197f8_',
    'path_movement_19801_',
    'path_target_19815_',
    'path_target_19818_',
    'path_target_1982f_',
    'path_target_1983c_',
    'path_movement_19849_',
    'path_target_19855_',
    'path_movement_1985b_',
    'path_target_19866_',
    'path_target_19868_',
    'path_movement_1986c_',
    'path_target_1986f_',
    'path_movement_19872_',
    'path_target_19887_',
    'path_target_1988f_',
    'path_target_198a3_',
    'path_target_198a7_',
    'path_target_198ab_',
    'path_target_198b0_',
    'path_target_198b9_',
    'path_target_198c4_',
    'path_target_198cd_',
    'path_target_198db_',
    'path_target_198df_',
    'path_target_198ed_',
    'path_movement_19902_',
    'path_target_19907_',
    'path_movement_1990c_',
    'path_target_19910_',
    'path_target_1991d_',
    'path_target_19921_',
    'path_target_1992f_',
    'path_target_19937_',
    'path_target_1993c_',
    'path_target_1994a_',
    'path_target_19985_',
    'path_movement_19994_',
    'path_movement_199a7_',
    'path_target_199b5_',
    'path_movement_199b7_',
    'path_movement_199c4_',
    'path_movement_199ce_',
    'path_movement_199d0_',
    'path_movement_199d4_',
    'path_movement_199dc_',
    'path_movement_199f1_',
    'path_target_199f5_',
    'path_movement_199f8_',
    'path_target_19a04_',
    'path_target_19a17_',
    'path_movement_19a26_',
    'path_target_19a39_',
    'path_movement_19a49_',
    'path_target_19a56_',
    'path_target_19a62_',
    'path_movement_19a66_',
    'path_target_19a6e_',
    'path_target_19a7e_',
    'path_target_19a85_',
    'path_target_19a8e_',
    'path_target_19a94_',
    'path_target_19aa2_',
    'path_target_19aaf_',
    'path_movement_19ab4_',
    'path_target_19abc_',
    'path_movement_19ac1_',
    'path_movement_19ad0_',
    'path_movement_19ad5_',
    'path_movement_19ada_',
    'path_target_19add_',
    'path_target_19adf_',
    'path_target_19ae2_',
    'path_movement_19aea_',
    'path_movement_19aed_',
    'path_movement_19aef_',
    'path_target_19af7_',
    'path_target_19b11_',
    'path_target_19b27_',
    'path_target_19b2a_',
    'path_movement_19b2d_',
    'path_target_19b31_',
    'path_movement_19b33_',
    'path_target_19b3c_',
    'path_target_19b44_',
    'path_target_19b54_',
    'path_movement_19b69_',
    'path_movement_19b75_',
    'path_movement_19b77_',
    'path_movement_19b7d_',
    'path_movement_19b84_',
    'path_target_19b87_',
    'path_movement_19b93_',
    'path_movement_19b95_',
    'path_movement_19b9d_',
    'path_movement_19ba3_',
    'path_movement_19bad_',
    'path_movement_19beb_',
    'path_target_19bb3_',
    'path_movement_19bc8_',
    'path_target_19bc9_',
    'path_movement_19bcd_',
    'path_target_19bd1_',
    'path_movement_19bd2_',
    'path_target_19bd6_',
    'path_target_19c07_',
    'path_target_19c5c_',
    'path_target_19c63_',
    'path_target_1980a_prefix_',
    'path_target_1980a_middle_',
    'path_target_1980a_suffix_',
    'movement_compare_sector_tag_',
), 'pathmove'))
OBJECT_NAMES['waypoint_index_sign_extension_'] = 'ptidx'
OBJECT_NAMES['waypoint_index_scale_'] = 'ptidx'
OBJECT_NAMES['waypoint_sector_sign_extension_'] = 'ptidx'
OBJECT_NAMES['waypoint_origin_sector_'] = 'ptidx'
OBJECT_NAMES['movement_add_avoidance_offset_600_'] = 'mvoff'
OBJECT_NAMES['movement_add_avoidance_offset_200_'] = 'mvoff'
OBJECT_NAMES['movement_add_avoidance_offset_800_'] = 'mvoff'
OBJECT_NAMES['movement_add_avoidance_offset_400_'] = 'mvoff'
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_traversal_33842_',
    'map_overlay_traversal_3387e_',
    'map_overlay_traversal_338b6_',
    'map_overlay_traversal_33916_',
    'map_overlay_traversal_33938_',
    'map_overlay_traversal_33979_',
), 'mapprv2'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_traversal_3397e_',
    'map_overlay_traversal_33986_',
    'map_overlay_traversal_3398a_',
    'map_overlay_traversal_33998_',
    'map_overlay_traversal_339a0_',
), 'ovmapspr'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_floor_draw_336c4_',
    'map_overlay_floor_draw_336f6_',
    'map_overlay_floor_draw_33722_',
    'map_overlay_floor_draw_3374d_',
), 'mapprv2'))
OBJECT_NAMES.update(dict.fromkeys((
    'map_overlay_floor_sprite_33310_',
    'map_overlay_floor_sprite_33320_',
), 'ovwalls'))
OBJECT_NAMES.update({
    'clippoly_stitch_5b439_': 'clipjnl',
    'clippoly_stitch_5b440_': 'clipjnl',
    'clippoly_stitch_5b47c_': 'clipjnl',
    'clippoly_stitch_5b482_': 'clipjnl',
    'clippoly_stitch_5b48a_': 'clipjnl',
    'clippoly_stitch_5b4a5_': 'clipjnl',
    'clippoly_stitch_5b4cc_': 'clipjnl',
    'clippoly_stitch_5b4f0_': 'clipjnl',
    'clippoly_stitch_5b51e_': 'clipjnl',
    'clippoly_stitch_5b53e_': 'clipjnl',
    'clippoly_stitch_5b563_': 'clipjnl',
    'clippoly_stitch_5b588_': 'clipjnl',
    'clippoly_stitch_5b48c_': 'clipjnl',
    'clippoly_stitch_5b48e_': 'clipjnl',
    'clippoly_stitch_5b4a7_': 'clipjnl',
    'clippoly_stitch_5b4b1_': 'clipjnl',
    'clippoly_stitch_5b4aa_': 'clipjnl',
    'clippoly_stitch_5b4b5_': 'clipjnl',
    'clippoly_stitch_5b4ce_': 'clipjnl',
    'clippoly_stitch_5b4f2_': 'clipjnl',
    'clippoly_stitch_5b520_': 'clipjnl',
    'clippoly_stitch_5b536_': 'clipjnl',
    'clippoly_stitch_5b540_': 'clipjnl',
    'clippoly_stitch_5b58c_': 'clipjnl',
    'clippoly_stitch_5b542_': 'clipjnl',
    'clippoly_stitch_5b565_': 'clipjnl',
    'clippoly_stitch_5b58a_': 'clipjnl',
    'clippoly_stitch_5b58e_': 'clipjnl',
    'clippoly_stitch_5b592_': 'clipjnl',
    'clippoly_stitch_5b5c4_': 'clipjnl',
    'clippoly_stitch_5b5c5_': 'clipjnl',
    'clippoly_stitch_5b5cd_': 'clipjnl',
    'clippoly_stitch_5b77a_': 'clipjnt',
    'clippoly_stitch_5b781_': 'clipjnt',
    'clippoly_stitch_5b7bd_': 'clipjnt',
    'clippoly_stitch_5b7c3_': 'clipjnt',
    'clippoly_stitch_5b7cb_': 'clipjnt',
    'clippoly_stitch_5b7e6_': 'clipjnt',
    'clippoly_stitch_5b80d_': 'clipjnt',
    'clippoly_stitch_5b831_': 'clipjnt',
    'clippoly_stitch_5b85f_': 'clipjnt',
    'clippoly_stitch_5b87f_': 'clipjnt',
    'clippoly_stitch_5b8a4_': 'clipjnt',
    'clippoly_stitch_5b8c9_': 'clipjnt',
    'clippoly_stitch_5b7cd_': 'clipjnt',
    'clippoly_stitch_5b7cf_': 'clipjnt',
    'clippoly_stitch_5b7e8_': 'clipjnt',
    'clippoly_stitch_5b7f2_': 'clipjnt',
    'clippoly_stitch_5b7eb_': 'clipjnt',
    'clippoly_stitch_5b7f6_': 'clipjnt',
    'clippoly_stitch_5b80f_': 'clipjnt',
    'clippoly_stitch_5b833_': 'clipjnt',
    'clippoly_stitch_5b861_': 'clipjnt',
    'clippoly_stitch_5b877_': 'clipjnt',
    'clippoly_stitch_5b881_': 'clipjnt',
    'clippoly_stitch_5b8cd_': 'clipjnt',
    'clippoly_stitch_5b883_': 'clipjnt',
    'clippoly_stitch_5b8a6_': 'clipjnt',
    'clippoly_stitch_5b8cb_': 'clipjnt',
    'clippoly_stitch_5b8cf_': 'clipjnt',
    'clippoly_stitch_5b8d3_': 'clipjnt',
    'clippoly_stitch_5b905_': 'clipjnt',
    'clippoly_stitch_5b906_': 'clipjnt',
    'clippoly_stitch_5b90e_': 'clipjnt',
    'clippoly_stitch_5bac7_': 'clipjnr',
    'clippoly_stitch_5bace_': 'clipjnr',
    'clippoly_stitch_5bb0a_': 'clipjnr',
    'clippoly_stitch_5bb10_': 'clipjnr',
    'clippoly_stitch_5bb18_': 'clipjnr',
    'clippoly_stitch_5bb33_': 'clipjnr',
    'clippoly_stitch_5bb5a_': 'clipjnr',
    'clippoly_stitch_5bb7e_': 'clipjnr',
    'clippoly_stitch_5bbac_': 'clipjnr',
    'clippoly_stitch_5bbcc_': 'clipjnr',
    'clippoly_stitch_5bbf1_': 'clipjnr',
    'clippoly_stitch_5bc16_': 'clipjnr',
    'clippoly_stitch_5bb1a_': 'clipjnr',
    'clippoly_stitch_5bb1c_': 'clipjnr',
    'clippoly_stitch_5bb35_': 'clipjnr',
    'clippoly_stitch_5bb3f_': 'clipjnr',
    'clippoly_stitch_5bb38_': 'clipjnr',
    'clippoly_stitch_5bb43_': 'clipjnr',
    'clippoly_stitch_5bb5c_': 'clipjnr',
    'clippoly_stitch_5bb80_': 'clipjnr',
    'clippoly_stitch_5bbae_': 'clipjnr',
    'clippoly_stitch_5bbc4_': 'clipjnr',
    'clippoly_stitch_5bbce_': 'clipjnr',
    'clippoly_stitch_5bc1a_': 'clipjnr',
    'clippoly_stitch_5bbd0_': 'clipjnr',
    'clippoly_stitch_5bbf3_': 'clipjnr',
    'clippoly_stitch_5bc18_': 'clipjnr',
    'clippoly_stitch_5bc1c_': 'clipjnr',
    'clippoly_stitch_5bc20_': 'clipjnr',
    'clippoly_stitch_5bc3d_': 'clipjnr',
    'clippoly_stitch_5bc52_': 'clipjnr',
    'clippoly_stitch_5bc53_': 'clipjnr',
    'clippoly_stitch_5bc5b_': 'clipjnr',
    'clippoly_stitch_5be0a_': 'clipjnb',
    'clippoly_stitch_5be11_': 'clipjnb',
    'clippoly_stitch_5be4d_': 'clipjnb',
    'clippoly_stitch_5be53_': 'clipjnb',
    'clippoly_stitch_5be5b_': 'clipjnb',
    'clippoly_stitch_5be76_': 'clipjnb',
    'clippoly_stitch_5be9d_': 'clipjnb',
    'clippoly_stitch_5bec1_': 'clipjnb',
    'clippoly_stitch_5beef_': 'clipjnb',
    'clippoly_stitch_5bf0f_': 'clipjnb',
    'clippoly_stitch_5bf34_': 'clipjnb',
    'clippoly_stitch_5bf59_': 'clipjnb',
    'clippoly_stitch_5be5d_': 'clipjnb',
    'clippoly_stitch_5be5f_': 'clipjnb',
    'clippoly_stitch_5be78_': 'clipjnb',
    'clippoly_stitch_5be82_': 'clipjnb',
    'clippoly_stitch_5be7b_': 'clipjnb',
    'clippoly_stitch_5be86_': 'clipjnb',
    'clippoly_stitch_5be9f_': 'clipjnb',
    'clippoly_stitch_5bec3_': 'clipjnb',
    'clippoly_stitch_5bef1_': 'clipjnb',
    'clippoly_stitch_5bf07_': 'clipjnb',
    'clippoly_stitch_5bf11_': 'clipjnb',
    'clippoly_stitch_5bf5d_': 'clipjnb',
    'clippoly_stitch_5bf13_': 'clipjnb',
    'clippoly_stitch_5bf36_': 'clipjnb',
    'clippoly_stitch_5bf5b_': 'clipjnb',
    'clippoly_stitch_5bf5f_': 'clipjnb',
    'clippoly_stitch_5bf63_': 'clipjnb',
    'clippoly_stitch_5bf95_': 'clipjnb',
    'clippoly_stitch_5bf96_': 'clipjnb',
    'clippoly_stitch_5bf9e_': 'clipjnb',
})
OBJECT_NAMES.update(dict.fromkeys((
    'neartag_sprite_scan_high_tag_mode_',
    'neartag_sprite_scan_high_tag_mode_zero_extend_',
), 'ntagwall'))
OBJECT_NAMES.update(dict.fromkeys((
    'neartag_sprite_hit_shorten_ray_',
), 'ntagwhit'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_edge_01_push_tag_',
    'getcliplines_edge_23_push_tag_',
    'getcliplines_edge_pair_first_add_line_',
    'getcliplines_edge_12_push_tag_',
    'getcliplines_edge_30_push_tag_',
), 'gclwline'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_wall_sprite_front_push_tag_',
    'getcliplines_wall_sprite_back_push_tag_',
    'getcliplines_wall_sprite_emit_side_',
    'getcliplines_wall_sprite_start_cap_push_tag_',
    'getcliplines_wall_sprite_end_cap_push_tag_',
), 'gclwline'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_wall_sprite_centered_z_',
    'getcliplines_wall_sprite_uncentered_z_',
), 'gclsprit'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_wall_sprite_animation_gate_',
    'getcliplines_wall_sprite_read_animation_',
), 'zrangefs'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_face_vertical_radius_negate_',
    'getcliplines_face_vertical_stacked_tag_',
    'getcliplines_face_vertical_load_x_',
    'getcliplines_face_vertical_coordinates_',
    'getcliplines_face_vertical_add_line_',
    'getcliplines_face_horizontal_radius_negate_',
    'getcliplines_face_horizontal_stacked_tag_',
    'getcliplines_face_horizontal_coordinates_',
    'getcliplines_sprite_common_add_line_',
), 'gclwline'))
OBJECT_NAMES.update(dict.fromkeys((
    'getcliplines_face_tile_height_lookup_',
    'getcliplines_face_tile_animation_gate_',
    'getcliplines_face_tile_animation_read_',
), 'zrangefs'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_sprite_wall_height_',
    'getzrange_sprite_wall_centering_',
    'getzrange_sprite_wall_offset_gate_',
), 'zrangefs'))
OBJECT_NAMES.update(dict.fromkeys((
    'getzrange_sprite_projectile_mode_',
), 'zrangewl'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_wall_tail_next_scan_',
), 'bunchdep'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_wall_tail_advance_column_',
    'drawalls_wall_tail_store_next_scan_',
    'drawalls_wall_tail_load_next_scan_',
    'drawalls_wall_tail_test_next_scan_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_wall_tail_one_way_guard_',
), 'bunchone'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_wall_tail_left_start_',
), 'bunchprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_wall_tail_neighbor_guard_',
), 'bunchsol'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_wall_tail_column_clip_',
    'drawalls_wall_tail_column_limit_',
    'drawalls_wall_tail_column_result_',
), 'bunchwal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_one_way_wall_clip_advance_',
    'drawalls_lower_wall_clip_advance_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_one_way_wall_own_ceiling_anchor_',
), 'bunchlow'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_wall_swap_guard_',
    'drawalls_lower_wall_clip_store_',
    'drawalls_lower_wall_clip_decrement_',
    'drawalls_lower_wall_floor_flags_',
    'drawalls_lower_wall_profile_source_',
), 'bunchlpr'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_wall_invalid_own_tile_',
), 'bunchpar'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_wall_closed_test_',
), 'bunchprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_one_way_wall_panning_',
    'drawalls_one_way_wall_animation_',
    'drawalls_one_way_wall_palette_',
    'drawalls_one_way_wall_vertical_flip_',
    'drawalls_one_way_wall_prep_guard_',
    'drawalls_one_way_wall_prep_columns_',
    'drawalls_one_way_wall_draw_texture_',
    'drawalls_one_way_wall_draw_bounds_',
    'drawalls_one_way_wall_draw_left_',
    'drawalls_one_way_wall_draw_depth_',
    'drawalls_one_way_wall_draw_right_',
    'drawalls_one_way_wall_clip_first_',
    'drawalls_one_way_wall_draw_call_',
    'drawalls_one_way_wall_closed_clip_',
    'drawalls_one_way_wall_clip_open_',
    'drawalls_one_way_wall_clip_close_',
    'drawalls_lower_wall_opposite_panning_',
    'drawalls_lower_wall_opposite_animation_',
    'drawalls_lower_wall_own_tile_',
    'drawalls_lower_wall_own_panning_',
    'drawalls_lower_wall_own_animation_',
    'drawalls_lower_wall_base_visibility_',
    'drawalls_lower_wall_visibility_gate_',
    'drawalls_lower_wall_visibility_input_',
    'drawalls_lower_wall_visibility_factor_',
    'drawalls_lower_wall_visibility_store_',
    'drawalls_lower_wall_scale_inputs_',
    'drawalls_lower_wall_scale_',
    'drawalls_lower_wall_vertical_pan_',
    'drawalls_lower_wall_vertical_flip_',
    'drawalls_lower_wall_draw_left_',
    'drawalls_lower_wall_clip_first_',
    'drawalls_lower_wall_clip_open_',
), 'bunchsol'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_one_way_wall_height_bits_',
    'drawalls_lower_wall_tile_height_',
), 'bunchtx'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_wall_stage_profile_',
    'drawalls_lower_wall_profile_record_',
    'drawalls_lower_wall_profile_kind_',
    'drawalls_lower_wall_profile_account_',
), 'bunchupr'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_one_way_wall_clip_limit_',
    'drawalls_one_way_wall_pick_right_',
    'drawalls_lower_wall_reload_original_wall_',
    'drawalls_lower_wall_restore_original_wall_',
    'drawalls_lower_wall_clip_limit_',
), 'bunchwal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_portal_clip_advance_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_portal_profile_capacity_',
    'drawalls_lower_portal_profile_stage_',
    'drawalls_lower_portal_profile_increment_',
    'drawalls_lower_portal_profile_write_',
    'drawalls_lower_portal_profile_append_',
    'drawalls_lower_portal_profile_samples_',
    'drawalls_lower_portal_project_next_',
    'drawalls_lower_portal_pick_mode_',
), 'bunchpro'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_portal_clip_start_',
    'drawalls_lower_portal_check_closed_',
), 'bunchprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_lower_portal_clip_limit_',
    'drawalls_lower_portal_pick_right_',
), 'bunchwal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_upper_wall_clip_advance_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_upper_wall_profile_capacity_',
), 'bunchpro'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_upper_wall_closed_test_',
    'drawalls_upper_wall_ceiling_flags_',
    'drawalls_upper_wall_ceiling_slopes_',
), 'bunchprt'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_upper_wall_tile_',
    'drawalls_upper_wall_pan_',
    'drawalls_upper_wall_full_shift_',
    'drawalls_upper_wall_convert_shift_',
    'drawalls_upper_wall_animate_',
    'drawalls_upper_wall_lighting_',
    'drawalls_upper_wall_visibility_test_',
    'drawalls_upper_wall_visibility_bias_',
    'drawalls_upper_wall_visibility_scale_',
    'drawalls_upper_wall_visibility_store_',
    'drawalls_upper_wall_draw_left_',
    'drawalls_upper_wall_clip_first_',
    'drawalls_upper_wall_clip_open_',
), 'bunchsol'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_upper_wall_height_bits_',
), 'bunchtx'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_upper_wall_clip_limit_',
), 'bunchwal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_portal_clip_advance_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_portal_clip_limit_',
    'drawalls_portal_profile_pick_right_',
    'drawalls_portal_profile_publish_pick_',
), 'bunchwal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_solid_wall_clip_advance_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_solid_wall_texture_height_',
), 'bunchtx'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_solid_wall_clip_limit_',
), 'bunchwal'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_clip_search_advance_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_parallax_depth_cosine_start_',
    'drawalls_ceiling_parallax_depth_cosine_limit_',
    'drawalls_floor_parallax_depth_cosine_start_',
    'drawalls_floor_parallax_depth_cosine_limit_',
), 'bunchang'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_sky_gap_can_draw_',
    'drawalls_ceiling_sky_gap_tile_width_',
    'drawalls_ceiling_sky_gap_first_column_angle_',
    'drawalls_ceiling_sky_gap_first_column_tile_',
    'drawalls_ceiling_sky_gap_first_column_base_',
    'drawalls_ceiling_sky_gap_uniform_arguments_',
    'drawalls_ceiling_sky_gap_uniform_first_',
    'drawalls_ceiling_sky_gap_begin_runs_',
    'drawalls_ceiling_sky_gap_get_sky_shift_',
    'drawalls_ceiling_sky_gap_shift_angle_',
    'drawalls_ceiling_sky_gap_run_0_columns_clip_',
    'drawalls_ceiling_sky_gap_run_0_depth_',
    'drawalls_ceiling_sky_gap_run_0_plane_edge_',
    'drawalls_ceiling_sky_gap_run_0_first_',
    'drawalls_ceiling_sky_gap_run_0_call_',
    'drawalls_ceiling_sky_gap_run_1_columns_clip_',
    'drawalls_ceiling_sky_gap_run_1_depth_',
    'drawalls_ceiling_sky_gap_run_1_plane_edge_',
    'drawalls_ceiling_sky_gap_run_1_first_',
    'drawalls_ceiling_sky_gap_run_1_call_',
    'drawalls_ceiling_sky_gap_update_run_',
    'drawalls_ceiling_sky_gap_advance_',
    'drawalls_ceiling_sky_gap_test_last_run_',
    'drawalls_ceiling_sky_gap_load_picture_',
    'drawalls_ceiling_sky_gap_restore_picture_',
    'drawalls_floor_sky_gap_can_draw_',
    'drawalls_floor_sky_gap_tile_width_',
    'drawalls_floor_sky_gap_first_column_angle_',
    'drawalls_floor_sky_gap_first_column_tile_',
    'drawalls_floor_sky_gap_first_column_base_',
    'drawalls_floor_sky_gap_uniform_arguments_',
    'drawalls_floor_sky_gap_uniform_values_',
    'drawalls_floor_sky_gap_uniform_first_',
    'drawalls_floor_sky_gap_begin_runs_',
    'drawalls_floor_sky_gap_get_sky_shift_',
    'drawalls_floor_sky_gap_run_0_columns_clip_',
    'drawalls_floor_sky_gap_run_0_depth_',
    'drawalls_floor_sky_gap_run_0_plane_edge_',
    'drawalls_floor_sky_gap_run_0_first_',
    'drawalls_floor_sky_gap_run_0_call_',
    'drawalls_floor_sky_gap_run_1_columns_clip_',
    'drawalls_floor_sky_gap_run_1_depth_',
    'drawalls_floor_sky_gap_run_1_plane_edge_',
    'drawalls_floor_sky_gap_run_1_first_',
    'drawalls_floor_sky_gap_run_1_call_',
    'drawalls_floor_sky_gap_update_run_',
    'drawalls_floor_sky_gap_advance_',
    'drawalls_floor_sky_gap_test_last_run_',
    'drawalls_floor_sky_gap_load_picture_',
    'drawalls_floor_sky_gap_restore_picture_',
), 'bunchend'))
OBJECT_NAMES.update(dict.fromkeys((
    'drawalls_ceiling_sky_gap_clear_left_edge_',
    'drawalls_floor_sky_gap_clear_left_edge_',
), 'bunchxyz'))
OBJECT_NAMES['wallscan_remainder_texture_pointer_'] = 'owraster'
OBJECT_NAMES['wallscan_remainder_row_offset_'] = 'owraster'


from verify_c_leaf import RUNTIME_MEMCPY_REUSED_LEAVES
OBJECT_NAMES.update(dict.fromkeys(RUNTIME_MEMCPY_REUSED_LEAVES, 'rtmemcpy'))
from verify_c_leaf import FWRITE_ENTRY_PARTS
OBJECT_NAMES.update(dict.fromkeys(FWRITE_ENTRY_PARTS, 'rtfwrite'))
from verify_c_leaf import FWRITE_BINARY_PARTS
OBJECT_NAMES.update(dict.fromkeys(FWRITE_BINARY_PARTS, 'rtfwrite'))
OBJECT_NAMES['fwrite_binary_advance_'] = 'rtfwadv'
from verify_c_leaf import FWRITE_BUFFER_PARTS, FWRITE_TEXT_PARTS, FWRITE_RETURN_PARTS
OBJECT_NAMES.update(dict.fromkeys(FWRITE_BUFFER_PARTS, 'rtfwbuf'))
OBJECT_NAMES.update(dict.fromkeys(FWRITE_TEXT_PARTS, 'rtfwtxt'))
OBJECT_NAMES.update(dict.fromkeys(FWRITE_RETURN_PARTS, 'rtfwret'))
from verify_c_leaf import FWRITE_TEXT_LOOP_PARTS
OBJECT_NAMES.update(dict.fromkeys(FWRITE_TEXT_LOOP_PARTS, 'rtfwtlp'))
OBJECT_NAMES['fwrite_binary_loop_dispatch_'] = 'rtfwtlp'
from verify_c_leaf import PLAYER_STATUS_PARTS
OBJECT_NAMES.update(dict.fromkeys(PLAYER_STATUS_PARTS, 'adjpstat'))
from verify_c_leaf import FWRITE_POST_PARTS
OBJECT_NAMES.update(dict.fromkeys(FWRITE_POST_PARTS, 'rtfpost'))


COMPILER_GROUP_PUBLIC_LAYOUTS = {
    'expstr': (
        ('store_extended_value', 0), ('store_extended_value_ecx', 10),
        ('store_d9_l2t_', 20), ('store_d9_l2e_', 40),
        ('store_d9_lg2_', 60), ('store_d9_ln2_', 80),
        ('store_extended_value_edi_', 100),
        ('store_extended_value_ebx_esi_', 110),
        ('store_extended_value_ebx_ecx_', 120),
        ('store_extended_value_edi_ebx_', 130),
        ('store_extended_value_esi_eax_', 140),
        ('store_extended_value_eax_edx_', 150),
    ),
    'd9pi': (('store_d9_pi_', 0), ('store_d9_unity_', 20)),
    'rndsst': (('round_single_store', 0), ('round_double_overflow_mask', 10)),
    'rtthunk': (
        ('runtime_init_thunk_', 0), ('runtime_fini_thunk_', 5),
        ('console_exit_thunk_', 10), ('shutdown_all_streams_', 15),
        ('fnop_', 27), ('skip_register_operation_', 27), ('skip_memory_operation_', 27),
    ),
}
COMPILER_GROUP_PUBLIC_LAYOUTS['gfxlpre'] = (('dispatch_device_line_prefix_', 0),)
COMPILER_GROUP_PUBLIC_LAYOUTS['slpcfg'] = (('setupslopevlin_', 0), ('setupslopevlin2_', 69))

GROUPS = {
    'transcol': (1542, ('transmaskvline_', 'transmaskvline2_')),
    'stdwrap': (462, STDIO_HELPERS),
    'bufseek': (66, ('seek_within_buffer_',)),
    'rtatoi': (87, ('atoi_',)),
    'rtstrlen': (25, ('strlen_',)),
    'rtmemcpy': (37, ('memcpy_',)),
    'rtfmemcp': (40, ('_fmemcpy_',)),
    'dospath': (93, DOS_PATH_HELPERS),
    'doserrno': (114, ('dosret0_', 'translate_exec_result_', 'set_dos_errno_')),
    'fltint': (60, FLOAT_INTEGER_CONVERSIONS),
    'crtparse': (233, ('parse_command_line_',)),
    'mouseact': (255, ('apply_mouse_button_binding_',)),
    'restcur': (15, ('restore_cursor_if_enabled_',)),
    'oldpal': (37, ('find_legacy_palette_index_',)),
    'delimmap': (62, ('build_delimiter_map_',)),
    'strfind': (194, ('strstr_',)),
    'rttok': (149, ('strtok_',)),
    'rtstrchr': (26, ('strchr_',)),
    'txtvmode': (30, ('set_text_video_mode_',)),
    'monodet': (129, ('detect_mono_adapter_',)),
    'plndraw': (99, PLANAR_DRAWING),
    'vgapix': (712, VGA_PIXEL_ADDRESS),
    'plan320': (190, PLANAR_PIXEL_ADDRESSES),
    'gfxdos': (340, GRAPHICS_DOS_BUFFER),
    'upal': (344, BIOS_PALETTE_UPLOAD),
    'portio': (33, PORT_IO),
    'iomode': (678, DOS_DESCRIPTOR_MODES),
    **{obj: (LEAVES[name][1], (name,)) for name, obj in SPRITE_PATH_OBJECTS.items()},
    'fpuentr': (284, ('fxam_', 'frndint_', 'fchs_', 'fabs_', 'fnstsw_ax_', 'fnclex_', 'fnstcw_', 'f2xm1_', 'fsqrt_', 'fsin_', 'fcos_', 'fadd_sti_st0_', 'fmul_sti_st0_', 'fsubr_sti_st0_', 'fsub_sti_st0_', 'fdivr_sti_st0_', 'fdiv_sti_st0_')),
    'fpuwmem': (14, ('fnstsw_m16_',)),
    'fcomsti': (18, ('fcom_sti_',)),
    'fucmsti': (18, ('fucom_sti_',)),
    'fcpsti': (18, ('fcomp_sti_',)),
    'fucpsti': (18, ('fucomp_sti_',)),
    'fpustor': (34, ('fst_m32real_', 'fstp_m32real_')),
    'fpudstr': (42, ('fst_m64real_', 'fstp_m64real_')),
    'fcomsng': (56, ('fcom_m32real_', 'fcomp_m32real_')),
    'fcomint': (56, ('ficom_m32int_', 'ficomp_m32int_')),
    'fcomwrd': (60, ('ficom_m16int_', 'ficomp_m16int_')),
    'fpuari': (186, ('fiadd_m32int_', 'fimul_m32int_', 'fisub_m32int_',
                     'fisubr_m32int_', 'fidiv_m32int_', 'fidivr_m32int_')),
    'fpuwrd': (198, ('fiadd_m16int_', 'fimul_m16int_', 'fisub_m16int_',
                     'fisubr_m16int_', 'fidiv_m16int_', 'fidivr_m16int_')),
    'fcomdbl': (64, ('fcom_m64real_', 'fcomp_m64real_')),
    'fpudam': (132, ('fadd_m64real_', 'fmul_m64real_', 'fld_m64real_')),
    'fpudsv': (140, ('fsub_m64real_', 'fsubr_m64real_', 'fdiv_m64real_', 'fdivr_m64real_')),
    'rtthunk': (32, DOS_RUNTIME_TRANSFERS),
    'exitwrap': (46, DOS_EXIT_WRAPPERS),
    'printfmt': (84, FORMATTED_OUTPUT),
    'fltfback': (29, FLOAT_FALLBACK),
    'printput': (19, ('sprintf_putc_',)),
    'fmtsp': (48, ('sprintf_',)),
    'fmtflags': (91, ('parse_format_flags_',)),
    'fmtspc': (307, ('parse_format_specifier_',)),
    'prtf': (641, ('format_engine_',)),
    'fmtconv': (1097, ('convert_format_value_',)),
    'spsearch': (305, ('search_and_spawn_',)),
    'streamfm': (133, ('write_stream_format_',)),
    'pathutil': (341, ('split_path_', 'path_noop_', 'make_path_')),
    'radix': (147, ('format_unsigned_', 'ultoa_')),
    'rtstric': (144, ASCII_CASE_COMPARISONS),
    'rtmemmv': (76, ('memmove_',)),
    'rtmemst': (24, ('memset_',)),
    'rtopen': (36, ('open_',)),
    'rtclose': (104, ('close_file_',)),
    'rtdocls': (137, ('__doclose_',)),
    'rttmp': (105, ('__MkTmpFile_',)),
    'rtgetvec': (95, DOS_INTERRUPT_VECTORS),
    'openflag': (180, ('__open_flags_',)),
    'heapul': (257, NEAR_HEAP_BOOKKEEPING),
    'heaprsz': (259, NEAR_HEAP_RESIZE),
    'heapall': (721, NEAR_HEAP_ALLOCATE),
    'heapgrow': (334, NEAR_HEAP_GROWTH),
    'dosbin': (101, DOS_BINARY_MODE),
    'dosacc': (59, DOS_ACCESS),
    'timerirq': (158, TIMER_IRQ_MASK),
    'audiocmd': (446, AUDIO_COMMAND_WRAPPERS),
    'windi': (106, WINDOWS_DRIVER_INTERRUPT),
    'gdt': (63, GET_DRIVER_TABLES),
    'qwin': (72, QUERY_DRIVER_INFO),
    'sdc': (54, SET_DRIVER_CALLBACK),
    'rds': (46, RELEASE_DOS_SELECTOR),
    'fpu': (39, CONFIGURE_FPU),
    'heaprnd': (122, HEAP_REQUEST_ROUTINES),
    'rtshell': (38, ('select_shell_switch_',)),
    'strmore': (183, STRING_FORMAT_HELPERS),
    'togglect': (140, ('toggle_cd_pause_',)),
    'serstop': (123, ('shutdown_serial_network_',)),
    'joinnet': (236, ('send_network_join_request_',)),
    'ipxsock': (214, ('set_network_socket_',)),
    'disboard': (233, ('discard_level_and_load_board_',)),
    'savboard': (349, ('save_level_and_load_board_',)),
    'levrest': (220, ('restore_level_modifications_',)),
    'levsave': (206, ('save_level_modifications_',)),
    'cdlaunch': (435, ('play_cd_track_',)),
    'cfgsect': (133, ('find_configuration_section_',)),
    'rtstr': (55, UPPERCASE_STRINGS),
    'intabs': (7, ('abs_',)),
    'absaddr': (6, ('fpu_address_absolute_context_',)),
    'cosine': (13, ('cosine_extended',)),
    'tanext': (13, ('tangent_extended',)),
    'expstr': (160, ('extend_single_store_',)),
    'd9pi': (36, ('store_d9_pi_',)),
    'rndsst': (24, ('round_single_store_', 'round_double_overflow_mask_')),
    'rtirq': (5, ('__null_int23_exit_', '_disable_', '_enable_')),
    'dosstate': (22, DOS_RUNTIME_STATE),
    'kbdrest': (38, ('restore_keyboard_interrupt_',)),
    'kbdinst': (90, ('install_keyboard_interrupt_',)),
    'audflags': (58, AUDIO_FLAGS),
    'sndstub': (8, ('disabled_positioned_sound_',)),
    'gfxclip': (1080, GRAPHICS_CLIP_HELPERS),
    'gfxlpre': (184, ('dispatch_device_line_prefix_',)),
    'slpcfg': (140, ('setupslopevlin_', 'setupslopevlin2_')),
    'gfxasp': (96, ('reset_graphics_aspect_settings_',)),
    'coordpr': (126, COORDINATE_PAIRS),
    'coordmap': (370, COORDINATE_TRANSFORMS),
    'vesaq': (73, ('query_vesa_mode_',)),
    'viewbdf': (201, ('draw_view_border_',)),
    'sttext': (197, ('draw_status_message_',)),
    'showintr': (140, ('show_intro_',)),
    'drawintr': (207, ('draw_intro_screen_',)),
    'animint': (319, ('draw_animated_intro_',)),
    'rootfatl': (29, ('fatal_runtime_error_',)),
    'rtdbg': (38, ('notify_debugger_',)),
    'strmbuf': (119, ('allocate_stream_buffer_',)),
    'rtfillb': (171, ('fill_buffer_',)),
    'rtfgetc': (137, ('fgetc_',)),
    'rtinitst': (120, ('initialize_standard_streams_',)),
    'rtflush': (191, ('flush_stream_',)),
    'rtclidx': (87, CLOSE_STREAMS),
    'rtfseek': (252, ('fseek_',)),
    'rtdoopen': (200, ('__doopen_',)),
    'pathpart': (68, ('copy_path_part_',)),
    'farstrln': (71, ('bounded_far_strlen_', 'bounded_far_wcslen_')),
    'numfmt': (316, ('format_padded_hex_', 'format_fixed_point_')),
    'rtdiv': (56, ('div_',)),
    'rtgetenv': (90, ('getenv_',)),
    'rtsystem': (105, ('system_',)),
    'rtspawnl': (22, ('spawnlp_',)),
    'rtlseek': (65, ('lseek_',)),
    'rtfmtfp': (7, ('call_float_formatter_',)),
    'rtexepr': (31, ('probe_executable_',)),
    'rtprep': (51, ('prepare_spawn_',)),
    'rtdostl': (85, ('build_command_tail_',)),
    'spenv': (312, ('build_child_environment_',)),
    'spawnve': (766, ('spawnve_',)),
    'rtstack': (9, ('stackavail_',)),
    'rtcmain': (79, ('__CMain',)),
    'crtinit': (75, ('__InitRtns',)),
    'crtfinal': (79, ('__FiniRtns',)),
    'rtspawn': (44, ('spawn_with_arguments_', 'spawn_with_path_search_')),
    'bitrow': (123, ('bitmap_row_bytes_', 'bitmap_rectangle_size_')),
    'gettxtw': (1055, GRAPHICS_TEXT_WINDOW),
    'txtstr': (61, ('output_text_string_',)),
    'gfxfill': (158, GRAPHICS_FILL_PATTERN),
    'gfxconf': (34, ('get_video_configuration_',)),
    'vidmode': (2274, VIDEO_MODES),
    'wrldbn': (35, ('copy_world_bounds_',)),
    'stdrows': (2773, STANDARD_TEXT_ROWS),
    'coordun': (327, ('unmap_coordinate_pair_',)),
    'palrepl': (608, PALETTE_REPLACEMENT),
    'mouscale': (61, ('scale_mouse_',)),
    'erraddr': (12, ('get_errno_address_', 'get_dos_error_address_')),
    'gfxavail': (72, GRAPHICS_AVAILABILITY),
    'vpbits': (64, ('viewport_bitmap_size_',)),
    'audlevel': (92, AUDIO_LEVELS),
    'paladj': (47, PALETTE_ADJUST),
    'palfade': (335, PALETTE_FADE),
    'asciilow': (14, ('tolower_',)),
    'fltedge': (14, ('float_positive_zero_', 'float_largest_finite_')),
    'frmtime': (145, FRAME_TIMING),
    'helppage': (344, HELP_PAGES),
    'raspatch': (504, RASTER_SETUP),
    'initspr': (213, ('initspritelists_',)),
    'nsqrt': (60, ('nsqrt_',)),
    'netstop': (69, ('uninitmultiplayers_',)),
    'insert': (337, SPRITE_INSERTION),
    'sprsetup': (138, SPRITE_COLUMN_SETUP),
    'revspan': (87, ('setup_sprite_horizontal_reverse_',)),
    'rtfputc': (164, ('fputc_',)),
    'sectwall': (170, ('sectorofwall_',)),
    'viewang': (123, ('rebuild_view_angle_table_',)),
    'setview': (631, ('setview_', 'setaspect_')),
    'sqrtinit': (144, ('initksqrt_',)),
    'tilecopy': (336, ('copytilepiece_',)),
    'prepmir': (712, ('preparemirror_',)),
    'loadart': (752, ('load_art_files_',)),
    'routesec': (754, ROUTE_BOUNDS_ENTRIES + ROUTE_CROSSING_ENTRIES + ROUTE_PATH_ENTRIES),
    'wallmost': (646, (
        'wallmost_',
        'wallmost_flat_height_',
        'wallmost_floor_height_',
        'wallmost_slope_geometry_',
        'wallmost_slope_length_',
        'wallmost_left_ray_',
        'wallmost_slope_coefficient_',
    )),
    'wallset': (817, (
        'wallmost_left_height_',
        'wallmost_right_ray_',
        'wallmost_right_height_',
        'wallmost_clip_flags_',
    )),
    'wallclip': (1053, (
        'wallmost_fill_clipped_',
        'wallmost_check_bottom_',
        'wallmost_clip_top_',
        'wallmost_fill_top_',
        'wallmost_clip_bottom_',
        'wallmost_fill_bottom_',
        'wallmost_interpolate_',
        'wallmost_read_flags_',
        'wallmost_restore_',
    )),
    'owallmst': (1236, (
        'owallmost_',
        'owallmost_fill_clipped_',
        'owallmost_check_bottom_',
        'owallmost_clip_top_',
        'owallmost_fill_top_',
        'owallmost_clip_bottom_',
        'owallmost_fill_bottom_',
        'owallmost_interpolate_',
        'owallmost_return_',
    )),
    'sectpan': (262, PAN_ENTRIES),
    'ceilentr': (871, (
        'ceilscan_',
        'ceilscan_check_height_',
        'ceilscan_animate_tile_',
        'ceilscan_require_tile_',
        'ceilscan_touch_tile_',
        'ceilscan_flat_axes_',
        'ceilscan_wall_axes_',
        'ceilscan_wall_length_',
        'ceilscan_project_axes_',
    )),
    'grougeom': (279, (
        'grouscan_wall_vector_',
        'grouscan_wall_length_',
        'grouscan_inverse_length_',
        'grouscan_scale_wall_vector_',
    )),
    'grouentr': (345, (
        'grouscan_',
        'grouscan_select_floor_',
        'grouscan_select_tile_',
        'grouscan_require_tile_',
        'grouscan_touch_tile_',
    )),
    'florentr': (870, (
        'florscan_',
        'florscan_check_height_',
        'florscan_touch_tile_',
        'florscan_load_tile_',
        'florscan_set_visibility_',
        'florscan_flat_axes_',
        'florscan_wall_axes_',
        'florscan_wall_length_',
        'florscan_project_axes_',
    )),
    'flortail': (788, (
        'florscan_texture_',
        'florscan_flip_x_',
        'florscan_flip_y_',
        'florscan_begin_spans_',
        'florscan_scan_column_',
        'florscan_empty_column_',
        'florscan_test_column_',
        'florscan_finish_spans_',
    )),
    'ceiltail': (752, (
        'ceilscan_texture_',
        'ceilscan_flip_x_',
        'ceilscan_flip_y_',
        'ceilscan_begin_spans_',
        'ceilscan_scan_column_',
        'ceilscan_empty_column_',
        'ceilscan_test_column_',
        'ceilscan_finish_spans_',
        'ceilscan_run_timer_',
        'ceilscan_restore_stack_',
    )),
    'envcopy': (185, ENV_COPY_ENTRIES),
    'hline': (565, ('hline_', 'hline_planar_', 'hline_next_plane_')),
    'clrview': (751, (
        'clearview_',
        'clearview_stereo_row_',
        'clearview_check_stereo_row_',
        'clearview_check_planar_',
        'clearview_linear_',
        'clearview_service_timer_',
    )),
    'clrviews': (413, (
        'clearallviews_',
        'clearallviews_fill_dwords_',
        'clearallviews_dispatch_backend_',
        'clearallviews_vga_planes_',
        'clearallviews_paged_display_',
        'clearallviews_linear_frame_',
        'clearallviews_port_3cd_banks_',
        'clearallviews_graphics_controller_banks_',
        'clearallviews_crtc_banks_',
        'clearallviews_service_timer_',
    )),
    'prepwall': (919, ('prepwall_', 'prepwall_more_columns_', 'prepwall_last_pair_', 'prepwall_last_column_')),
    'transwal': (440, ('transmaskwallscan_',)),
    'cmpmir': (1192, ('completemirror_',)),
    'spnfpu': (59, ('init_fpu_callbacks_', 'check_fpu_callbacks_')),
    'walfrnt': (532, ('wallfront_', 'wallfront_geometry_')),
    'vizporta': (482, ('cansee_',)),
    'egatext': (690, ('draw_ega_text_',)),
    'scrntxt': (519, ('draw_screen_text_',)),
    'rotspr': (555, ('rotatesprite_',)),
    'palookmk': (462, ('makepalookup_',)),
    'closestc': (478, ('getclosestcol_',)),
    'palinit': (490, ('initialize_color_lookup_',)),
    'setxmode': (1528, ('setxmode_',)),
    'vgavtime': (403, ('set_vga_vertical_timing_',)),
    'loadtile': (385, ('loadtile_',)),
    'viewback': (309, ('setviewback_',)),
    'slopepr': (301, ('getzsofslope_',)),
    'setbrigh': (318, ('setbrightness_',)),
    'rinterc': (246, ('rintersect_',)),
    'prjhit': (290, ('apply_projectile_hit_',)),
    'actmove': (326, ('move_actor_',)),
    'savename': (370, ('edit_save_slot_name_',)),
    'proxupd': (361, ('update_proximity_sprites_',)),
    'sprseq': (477, ('update_sprite_sequence_state_',)),
    'peffspn': (374, ('spawn_counted_player_effect_',)),
    'telterm': (334, ('check_teleport_terminals_',)),
    'board7': (361, ('update_board_7_script_',)),
    'board5': (435, ('update_board_5_script_',)),
    'savemap': (378, ('save_build_map_',)),
    'loadmap': (401, ('load_build_map_',)),
    'savmenu': (394, ('run_save_game_menu_',)),
    'loadmenu': (431, ('run_load_game_menu_',)),
    'slphgt': (522, ('getceilzofslope_', 'getflorzofslope_')),
    'linterc': (271, ('lintersect_',)),
    'vidshut': (236, ('shutdown_video_engine_',)),
    'readpix': (213, ('readpixel16_',)),
    'tilerot': (180, ('squarerotatetile_',)),
    'rotpoint': (146, ('rotatepoint_',)),
    'neighz': (208, ('nextsectorneighborz_',)),
    'keepaway': (167, ('keepaway_',)),
    'bfront': (154, ('bunchfront_',)),
    'dragpt': (173, ('dragpoint_',)),
    'mkrdraw': (242, ('draw_menu_selection_marker_',)),
    'audctrl': (2492, AUDIO_SAMPLE_ROUTINES),
    'hmindet': (1166, HMINDET_ROUTINES),
    'hmiimage': (680, ('load_audio_driver_image_', 'unload_audio_driver_image_')),
    'hmibuf': (678, ('audio_driver_shutdown_', 'allocate_audio_buffer_')),
    'hmidpmi': (397, ('allocate_dpmi_audio_buffer_', 'release_dpmi_audio_buffer_')),
    'mnuframe': (298, ('draw_menu_frame_',)),
    'menutext': (524, ('draw_small_tile_text_', 'draw_menu_text_')),
    'drvinit': (1123, ('audio_driver_init_',)),
    'timercb': (1858, TIMER_CALLBACK_ROUTINES),
    'hmilock': (1764, ('initialize_audio_backend_', 'shutdown_audio_backend_')),
    'hmiscan': (2111, HMI_SCAN_ROUTINES),
    'hmiwork': (234, HMIWORK_ROUTINES),
    'hmictrl': (517, HMICTRL_ROUTINES),
    'dosint': (52, ('int386x_', 'int386_')),
    'pcmaudio': (1384, (
        'output_signed_8_', 'output_signed_16_',
        'output_unsigned_8_', 'output_unsigned_16_',
        'output_stereo_signed_8_', 'output_stereo_signed_16_',
        'output_stereo_unsigned_8_', 'output_stereo_unsigned_16_',
        'output_swapped_mono_signed_8_', 'output_swapped_mono_signed_16_',
        'output_swapped_mono_unsigned_8_', 'output_swapped_mono_unsigned_16_',
        'output_swapped_stereo_signed_8_', 'output_swapped_stereo_signed_16_',
        'output_swapped_stereo_unsigned_8_', 'output_swapped_stereo_unsigned_16_',
        'output_clipped_mono_signed_8_', 'output_clipped_mono_signed_16_',
        'output_clipped_mono_unsigned_8_', 'output_clipped_mono_unsigned_16_',
        'output_clipped_stereo_signed_8_', 'output_clipped_stereo_signed_16_',
        'output_clipped_stereo_unsigned_8_', 'output_clipped_stereo_unsigned_16_',
        'output_clipped_swapped_mono_signed_8_', 'output_clipped_swapped_mono_signed_16_',
        'output_clipped_swapped_mono_unsigned_8_', 'output_clipped_swapped_mono_unsigned_16_',
        'output_clipped_swapped_stereo_signed_8_', 'output_clipped_swapped_stereo_signed_16_',
        'output_clipped_swapped_stereo_unsigned_8_', 'output_clipped_swapped_stereo_unsigned_16_',
    )),
    'transmod': (254, TRANSLUCENCY_MODES),
    'sndstop': (308, SOUND_STOP),
    'panreg': (73, ('register_pan_sector_',)),
    'pickup': (2185, ('refresh_inventory_', 'interact_with_sector_sprites_')),
    'vidhelp': (109, VIDEO_SETTINGS_HELP),
    'loadpal': (281, ('load_palette_tables_',)),
    'mouse': (90, ('getmousevalues_', 'initialize_mouse_')),
    'vidtext': (277, VIDEO_TEXT),
    'prvset': (268, ('prompt_video_settings_',)),
    'faketick': (1347, ('faketimerhandler_',)),
    'inpsnap': (129, ('snapshot_input_',)),
    'outqueue': (58, ('getoutputcirclesize_',)),
    'cfgcopy': (147, ('copy_configuration_value_',)),
    'netready': (126, ('broadcast_network_ready_',)),
    'itemsel': (334, TEXT_ARCHIVE),
    'cfgbool': (86, ('write_configuration_boolean_',)),
    'cfgrem': (203, CONFIG_REMOVERS),
    'cddetect': (95, ('detect_cd_drives_',)),
    'cdcmds': (459, CD_REQUESTS),
    'cdplay': (298, CD_PLAYBACK),
    'cdinfo': (107, ('read_cd_track_info_',)),
    'rmsim': (112, ('simulate_real_mode_interrupt_',)),
    'dpmirm': (239, ('dpmi_real_mode_interrupt_',)),
    'dpmifar': (292, ('dpmi_real_mode_far_call_',)),
    'cdinit': (280, ('initialize_cd_audio_',)),
    'cdskip': (106, CD_TRACK_NAVIGATION),
    'dosmem': (149, DOS_MEMORY),
    'floatnew': (270, ('spawn_float_sprite_',)),
    'mvspr': (311, ('move_sprite_',)),
    'floupd': (163, ('update_float_sprites_',)),
    'audshut': (140, ('shutdown_game_audio_', 'sound_sample_done_')),
    'rtleaf': (37, RUNTIME_HELPERS),
    'randcrt': (58, RANDOM_NUMBER),
    'errno': (52, ERROR_SETTERS),
    'gfxstate': (166, GRAPHICS_STATE),
    'gfxdev': (39, GRAPHICS_DEVICE),
    'flatsp': (387, ('flatten_sprite_', 'crush_sprite_')),
    'cfgopen': (242, ('open_configuration_',)),
    'rtprint': (34, ('print_runtime_message_',)),
    'exitcb': (55, ('run_exit_callbacks_',)),
    'exitreg': (60, ('register_exit_callback_',)),
    'plyrdist': (106, PLAYER_DISTANCE),
    'dacwidth': (64, ('set_vesa_dac_width_',)),
    'menugly': (117, ('menu_glyph_tile_',)),
    'sprpos': (98, ('setsprite_',)),
    'gamerr': (39, ('report_game_error_',)),
    'crushply': (170, ('check_crushed_player_',)),
    'audatten': (101, ('audio_source_attenuation_',)),
    'audiopan': (250, ('audio_pan_', 'audio_sprite_pan_')),
    'sndinit': (227, ('initialize_sound_slots_',)),
    'audinit': (185, ('initialize_game_audio_',)),
    'state': (44, MENU_STATE),
    'crushio': (92, CRUSHER_SAVE),
    'menuinit': (466, MENU_ENTRIES),
    'boardvp': (209, ('initialize_board_sprite_state_',)),
    'cfgins': (277, ('append_configuration_integer_',)),
    'sndindex': (260, ('load_sound_archive_',)),
    'gameinit': (219, ('initialize_game_subsystems_',)),
    'ripinit': (181, ('initialize_ripple_tables_',)),
    'statadj': (203, ('adjust_status_value_',)),
    'cfgparse': (174, ('parse_configuration_integer_',)),
    'cfgnumb': (253, ('replace_configuration_value_',)),
    'vidload': (196, ('load_video_settings_',)),
    'cfgvalue': (196, ('write_configuration_value_',)),
    'cfgapnd': (164, ('append_configuration_section_',)),
    'mousesen': (275, ('run_mouse_sensitivity_menu_',)),
    'mousebtn': (550, ('run_mouse_button_menu_',)),
    'ctlmenu': (240, ('run_control_limits_menu_',)),
    'hitdisp': (132, ('dispatch_hit_event_',)),
    'crushspr': (162, ('check_crushed_sprites_',)),
    'crushsnd': (89, ('play_crusher_sound_',)),
    'crushupd': (487, ('update_level_effects_',)),
    'crushtag': (170, ('trigger_tagged_crushers_',)),
    'menuanim': (124, ('advance_menu_animation_',)),
    'vesapage': (164, ('select_vesa_draw_page_',)),
    'ctile': (137, ('cache_menu_tiles_',)),
    'weapover': (169, ('draw_weapon_overlay_',)),
    'telepspr': (182, ('teleport_sprite_',)),
    'boardact': (698, ('restore_board_actor_sprites_',)),
    'projup': (651, ('update_projectiles_',)),
    'blast': (532, ('apply_sprite_blast_',)),
    'fadeupd': (574, ('update_palette_fade_',)),
    'playrec': (475, ('run_recorded_session_',)),
    'netrsync': (335, ('synchronize_network_players_',)),
    'netlead': (457, ('rotate_network_lead_player_',)),
    'boardfin': (723, ('finalize_board_state_',)),
    'boardent': (513, (
        'initialize_board_entry_',
        'board_entry_palette_1_',
        'board_entry_palette_2_',
        'board_entry_palette_3_',
        'board_entry_palette_4_',
        'board_entry_palette_5_',
        'board_entry_palette_6_',
        'board_entry_palette_7_',
        'board_entry_default_palette_',
    )),
    'spawnpos': (507, ('find_spawn_position_',)),
    'telepdst': (501, ('resolve_teleport_destination_',)),
    'sectport': (157, ('sectors_share_portal_',)),
    'statusbn': (230, ('draw_status_banner_',)),
    'pretiles': (295, ('preload_game_tiles_',)),
    'cfmact': (89, ('confirm_menu_action_',)),
    'cfmreset': (79, ('confirm_reset_key_bindings_',)),
    'mouseset': (98, ('run_mouse_settings_',)),
    'keyset': (98, ('run_keyboard_settings_',)),
    'keyvalid': (124, ('validate_key_binding_',)),
    'gamemenu': (199, ('initialize_game_menus_',)),
    'cfgread': (191, CONFIG_READERS),
    'audiocfg': (201, ('read_audio_configuration_',)),
    'hexdigit': (53, ('parse_hex_digits_',)),
    'hexparse': (55, ('parse_hexadecimal_',)),
    'cfgkey': (568, ('find_configuration_key_', 'read_configuration_line_',
                     'append_configuration_value_')),
    'cfgclose': (94, ('close_configuration_',)),
    'textvid': (111, TEXT_VIDEO),
    'gamecfg': (532, GAME_CONFIG),
    'preview': (181, SAVE_PREVIEW),
    'readprev': (155, ('read_save_slot_preview_',)),
    'vidset': (172, ('save_video_settings_',)),
    'devices': (191, DEVICE_STATE),
    'gametime': (124, GAME_TIMER),
    'engheap': (10, ENGINE_HEAP),
    'crushvw': (109, CRUSH_VIEW),
    'menudraw': (8, ('request_menu_redraw_',)),
    'sprchang': (160, ('changespritesect_', 'changespritestat_')),
    'presinp': (191, ('presentation_reset_', 'presentation_input_')),
    'presgrp': (920, ('loop_finish_', 'dispatch_ticks_', 'dispatch_period_', 'dispatch_prepare_', 'dispatch_poll_')),
    'interp': (200, ('setinterpolation_', 'stopinterpolation_', 'updateinterpolations_')),
    'anim': (148, ('getanimationgoal_', 'setanimation_')),
    'distime': (97, ('dispatch_ticks_', 'dispatch_period_')),
    'crdisp': (335, ('activate_initial_crushers_', 'find_crush_sector_', 'trigger_crusher_on_entry_')),
    'dispatch': (127, ('dispatch_menu_', 'main_step_d_')),
    'frameprf': (700, ('main_run_', 'main_load_selection_', 'game_loop_')),
    'startgrp': (272, ('main_prepare_callback_', 'main_')),
    'ceilspr': (1157, ('ceilspritescan_', 'ceilspritehline_')),
    'reclook': (212, ('remove_listed_sprite_', 'lookup_record_value_', 'lookup_type_index_')),
    'slopes': (425, ('alignceilslope_', 'alignflorslope_')),
    'editor16': (3516, ('drawline256_', 'drawline16_', 'qsetmode640350_',
                       'qsetmode640480_', 'clear2dscreen_', 'draw2dgrid_')),
}


from verify_c_leaf import FREAD_ENTRY_PARTS, FREAD_BUFFER_PARTS, FREAD_TEXT_PARTS, FREAD_EOF_PARTS
OBJECT_NAMES.update(dict.fromkeys(FREAD_ENTRY_PARTS, 'rtfread'))
OBJECT_NAMES.update(dict.fromkeys(FREAD_BUFFER_PARTS, 'rdfbuf'))
OBJECT_NAMES.update(dict.fromkeys(FREAD_TEXT_PARTS, 'rdftxt'))
OBJECT_NAMES.update(dict.fromkeys(FREAD_EOF_PARTS, 'rdfeof'))
OBJECT_NAMES['interact_with_sector_sprites_'] = 'pickup'


def verify_group_layout(blob, size, layout):
    """Require one complete CODE group and exact public offsets, including tails."""
    segments, publics = read_object(blob)
    code_segments = [i for i, segment in enumerate(segments[1:], 1) if segment['cls'] == 'CODE']
    if len(code_segments) != 1:
        raise ValueError('Expected exactly one group CODE segment')
    segment = code_segments[0]
    if len(segments[segment]['data']) != size:
        raise ValueError('Unexpected group CODE size')
    expected = sorted((segment, offset, symbol) for symbol, offset in layout)
    if sorted(publics) != expected:
        raise ValueError('Group public names/offsets differ from original layout')
    if any(item['data'] for i, item in enumerate(segments[1:], 1) if i != segment):
        raise ValueError('Group must keep non-code data external')


def verify_compiler_groups(exe, directory, names=None):
    selected = lambda name: names is None or name in names
    for name, (size, symbols) in GROUPS.items():
        if not selected(name):
            continue
        # The compiler packs these functions into one segment. The executable
        # can place the same functions apart, with other routines between them.
        layout = []
        offset = 0
        for symbol in symbols:
            layout.append((symbol, offset))
            offset += LEAVES[symbol][1]
        if name in COMPILER_GROUP_PUBLIC_LAYOUTS:
            verify_group_layout((directory/(name+'.obj')).read_bytes(), size, list(COMPILER_GROUP_PUBLIC_LAYOUTS[name]))
            continue
        if offset != size:
            raise ValueError(f'Unexpected span sizes for {name}')
        verify_group_layout((directory/(name+'.obj')).read_bytes(), size, layout)
    for name,size,public in (('viewtile',335,'setviewtotile_'),('tvmodes',43,'tile_modes_context_'),('rtfwrite',484,'fwrite_'),('rtfpost',484,'fwrite_post_context_'),('rtfwadv',490,'fwrite_advance_context_'),('rtfwbuf',476,'fwrite_buffer_context_'),('rtfwtxt',488,'fwrite_text_context_'),('rtfwret',491,'fwrite_return_context_'),('rtfwtlp',497,'fwrite_text_loop_context_'),('adjpstat',308,'adjust_player_status_'),('rtfread',463,'fread_context_'),('rdfbuf',471,'fread_buffer_context_'),('rdftxt',476,'fread_text_context_'),('rdfeof',12,'fread_eof_context_')):
        if selected(name):
            verify_group_layout((directory/(name+'.obj')).read_bytes(),size,[(public,0)])
    # The local insertion candidates are only present to preserve Watcom's shared tail.
    for name, size, public in (('recvhigh', 10, 'receive_button_high_'),
                               ('recvhead', 37, 'receive_ready_context_'),
                               ('recvsend', 18, 'receive_ready_send_')):
        if selected(name):
            verify_group_layout((directory/(name+'.obj')).read_bytes(), size, [(public, 0)])
    if selected('bplanes'):
        from bind_board_pulse_planes import verify_context
        verify_context((directory/'bplanes.obj').read_bytes())
    if selected('bpprims'):
        from bind_board_pulse_primitives import verify_context
        verify_context((directory/'bpprims.obj').read_bytes())
    if selected('benvpuls'):
        from bind_board_pulse_sections import verify_context
        verify_context((directory/'benvpuls.obj').read_bytes())
    if selected('pentfld'):
        from bind_player_entry_fields import verify_context
        verify_context((directory/'pentfld.obj').read_bytes())
    if selected('pentinp'):
        from bind_player_entry_input import verify_context
        verify_context((directory/'pentinp.obj').read_bytes())
    if selected('pactfld'):
        from bind_player_activation_fields import verify_context
        verify_context((directory/'pactfld.obj').read_bytes())
    if selected('pactile'):
        from bind_player_activation_tiles import verify_context
        verify_context((directory/'pactile.obj').read_bytes())
    if selected('pvtarg'):
        from bind_player_vertical_target_fields import verify_context
        verify_context((directory/'pvtarg.obj').read_bytes())
    if selected('pvinput'):
        from bind_player_vertical_input_fields import verify_context
        verify_context((directory/'pvinput.obj').read_bytes())
    if selected('pvwater'):
        from bind_player_vertical_water_fields import verify_context
        verify_context((directory/'pvwater.obj').read_bytes())
    if selected('pposfld'):
        from bind_player_pose_fields import verify_context
        verify_context((directory/'pposfld.obj').read_bytes())
    if selected('pusefld'):
        from bind_player_use_fields import verify_context
        verify_context((directory/'pusefld.obj').read_bytes())
    if selected('rtimed'):
        from bind_render_gameplay_timed import verify_context
        verify_context((directory/'rtimed.obj').read_bytes())
    if selected('rworld'):
        from bind_render_gameplay_world import verify_context
        verify_context((directory/'rworld.obj').read_bytes())
    if selected('rselect'):
        from bind_render_gameplay_selection import verify_context
        verify_context((directory/'rselect.obj').read_bytes())
    if selected('rangle'):
        from bind_render_gameplay_angle import verify_context
        verify_context((directory/'rangle.obj').read_bytes())
    if selected('rangsum'):
        from bind_render_camera_angle_sum import verify_context
        verify_context((directory/'rangsum.obj').read_bytes())
    if selected('rcamera'):
        from bind_render_gameplay_coordinates import verify_context
        verify_context((directory/'rcamera.obj').read_bytes())
    if selected('rcamfld'):
        from bind_render_camera_z_fields import verify_context
        verify_context((directory/'rcamfld.obj').read_bytes())
    if selected('rsetup'):
        from bind_render_gameplay_setup import verify_context
        verify_context((directory/'rsetup.obj').read_bytes())
    if selected('rmid'):
        from bind_render_gameplay_middle import verify_context
        verify_context((directory/'rmid.obj').read_bytes())
    if selected('rfinish'):
        from bind_render_gameplay_finish import verify_context
        verify_context((directory/'rfinish.obj').read_bytes())
    if selected('closehit'):
        from bind_render_gameplay_close_hit import verify_context
        verify_context((directory/'closehit.obj').read_bytes())
    if selected('vpcase'):
        from bind_viewport_case_values import verify_context
        verify_context((directory/'vpcase.obj').read_bytes())
    if selected('vport'):
        from bind_render_gameplay_viewport import verify_context
        verify_context((directory/'vport.obj').read_bytes())
    if selected('vwzfld'):
        from bind_render_world_z_field import verify_context
        verify_context((directory/'vwzfld.obj').read_bytes())
    if selected('heldbtn'):
        from bind_held_buttons import verify_context
        verify_context((directory/'heldbtn.obj').read_bytes())
    if selected('heldspr'):
        from bind_mouse_held_sprite import verify_context
        verify_context((directory/'heldspr.obj').read_bytes())
    if selected('rlfinish'):
        from bind_render_listener_finish import verify_context
        verify_context((directory/'rlfinish.obj').read_bytes())
    if selected('rlisten'):
        from bind_render_listener_rank import verify_context
        verify_context((directory/'rlisten.obj').read_bytes())
    if selected('rsector'):
        from bind_render_sector_visibility import verify_context
        verify_context((directory/'rsector.obj').read_bytes())
    if selected('rclip'):
        from bind_render_overlay_clip import verify_context
        verify_context((directory/'rclip.obj').read_bytes())
    if selected('rweapon'):
        from bind_render_gameplay_weapon import verify_context
        verify_context((directory/'rweapon.obj').read_bytes())
    if selected('rparam'):
        from bind_render_player_parameter import verify_context
        verify_context((directory/'rparam.obj').read_bytes())
    if selected('rviewfld'):
        from bind_render_gameplay_view_fields import verify_context
        verify_context((directory/'rviewfld.obj').read_bytes())
    if selected('rview'):
        from bind_render_gameplay_view import verify_context
        verify_context((directory/'rview.obj').read_bytes())
    if selected('rhud'):
        from bind_render_gameplay_hud import verify_context
        verify_context((directory/'rhud.obj').read_bytes())
    if selected('pptail'):
        from bind_player_prefix_tail_fields import verify_context
        verify_context((directory/'pptail.obj').read_bytes())
    if selected('pprefix'):
        from bind_player_prefix_fields import verify_context
        verify_context((directory/'pprefix.obj').read_bytes())
    if selected('phlane'):
        from bind_player_horizontal_lane_fields import verify_context
        verify_context((directory/'phlane.obj').read_bytes())
    if selected('pweap'):
        from bind_player_weapon_sections import verify_context
        verify_context((directory/'pweap.obj').read_bytes())
    if selected('pactiv'):
        from bind_player_activation_sections import verify_context
        verify_context((directory/'pactiv.obj').read_bytes())
    if selected('puse'):
        from bind_player_use_sections import verify_context
        verify_context((directory/'puse.obj').read_bytes())
    if selected('ppose'):
        from bind_player_pose_sections import verify_context
        verify_context((directory/'ppose.obj').read_bytes())
    if selected('pzmove'):
        from bind_player_z_sections import verify_context
        verify_context((directory/'pzmove.obj').read_bytes())
    if selected('pvert'):
        from bind_player_vertical_sections import verify_context
        verify_context((directory/'pvert.obj').read_bytes())
    if selected('pmouse'):
        from bind_player_mouse_sections import verify_context
        verify_context((directory/'pmouse.obj').read_bytes())
    if selected('pentry'):
        from bind_player_entry_sections import verify_context
        verify_context((directory/'pentry.obj').read_bytes())
    if selected('pstrafe'):
        from bind_player_strafe_sections import verify_context
        verify_context((directory/'pstrafe.obj').read_bytes())
    if selected('pgeom'):
        from bind_player_geometry_sections import verify_context
        verify_context((directory/'pgeom.obj').read_bytes())
    if selected('pgfields'):
        from bind_player_geometry_fields import verify_context
        verify_context((directory/'pgfields.obj').read_bytes())
    if selected('phoriz'):
        from bind_player_horizontal_sections import verify_context
        verify_context((directory/'phoriz.obj').read_bytes())
    if selected('pmfields'):
        from bind_player_motion_fields import verify_context
        verify_context((directory/'pmfields.obj').read_bytes())
    if selected('blatemov'):
        from bind_board_late_sections import verify_context
        verify_context((directory/'blatemov.obj').read_bytes())
    if selected('blatefld'):
        from bind_board_late_fields import verify_context
        verify_context((directory/'blatefld.obj').read_bytes())
    if selected('bhinge'):
        from bind_board_hinge_sections import verify_context
        verify_context((directory/'bhinge.obj').read_bytes())
    if selected('bhgfield'):
        from bind_board_hinge_fields import verify_context
        verify_context((directory/'bhgfield.obj').read_bytes())
    if selected('bmovsect'):
        from bind_board_moving_sections import verify_context
        verify_context((directory/'bmovsect.obj').read_bytes())
    if selected('bmfields'):
        from bind_board_moving_fields import verify_context
        verify_context((directory/'bmfields.obj').read_bytes())
    if selected('bpanctx'):
        from bind_board_panning_sections import verify_context
        verify_context((directory/'bpanctx.obj').read_bytes())
    if selected('bteleprt'):
        from bind_board_teleport_sections import verify_context
        verify_context((directory/'bteleprt.obj').read_bytes())
    if selected('benvmdl'):
        from bind_board_environment_sections import verify_context
        verify_context((directory/'benvmdl.obj').read_bytes())
    if selected('pcminput') or selected('pcmbfld'):
        from bind_pcm_byte_sections import verify_context
        for _name in ('pcminput','pcmbfld'):
            if selected(_name):verify_context((directory/(_name+'.obj')).read_bytes())
    if selected('puframe'):
        verify_group_layout((directory/'puframe.obj').read_bytes(), 61,
                            [('stack_read_dx_', 0), ('stack_read_dy_', 5), ('stack_store_neighbor_', 10), ('stack_read_pass_', 15), ('stack_store_pass_cx_', 20), ('stack_store_pass_bx_', 25), ('stack_read_queue_index_', 30), ('stack_store_queue_index_', 36), ('stack_store_dx_', 41), ('stack_store_dy_', 46), ('stack_read_dy_bx_', 51), ('stack_read_dx_dx_', 56)])
    if selected('pushmove'):
        verify_group_layout((directory/'pushmove.obj').read_bytes(), 999, [('pushmove_', 0)])
    for name, size, public in (('sectpuz', 933, 'update_level_sector_puzzle_'),
                               ('puzact', 929, 'puzzle_activation_context_')):
        if selected(name):
            verify_group_layout((directory/(name+'.obj')).read_bytes(), size, [(public, 0)])
    if selected('ripout'):
        verify_group_layout((directory/'ripout.obj').read_bytes(), 49,
                            [('ripple_output_row_', 0), ('ripple_store_output_', 32),
                             ('ripple_mask_begin_', 41)])
    for _routine in SAVE_FIELD_LAYOUT['routines']:
        if selected(_routine['object']):
            _runs = _routine['runs']
            verify_group_layout((directory/(_routine['object']+'.obj')).read_bytes(),
                                sum(row['public_size'] for row in _runs),
                                [(row['public'], row['public_start']) for row in _runs])
    if selected('svbytes'):
        verify_group_layout((directory/'svbytes.obj').read_bytes(),
                            SAVE_BYTE_LAYOUT['object_size'], SAVE_BYTE_LAYOUT['public_layout'])
    for _object in COMPILER_CONTEXT_OBJECTS:
        if selected(_object['object']):
            verify_group_layout((directory/(_object['object']+'.obj')).read_bytes(),
                                _object['size'], [(row['public'],row['start']) for row in _object['contexts']])
    if selected('ripflow'):
        verify_group_layout((directory/'ripflow.obj').read_bytes(), 865, [('ripple_flow_context_', 0)])
    if selected('ripidx'):
        verify_group_layout((directory/'ripidx.obj').read_bytes(), 37,
                            [('ripple_seed_and_read_ecx_', 0), ('ripple_commit_and_read_eax_', 13),
                             ('ripple_step_and_read_eax_', 26)])
    if selected('riptest'):
        verify_group_layout((directory/'riptest.obj').read_bytes(), 44,
                            [('ripple_particle_guard_', 0), ('ripple_sample_step_', 9),
                             ('ripple_sample_guard_', 11), ('ripple_spawn_guard_', 20),
                             ('ripple_last_slot_', 29), ('ripple_random_draw_', 36)])
    if selected('ripbook'):
        verify_group_layout((directory/'ripbook.obj').read_bytes(), 49,
                            [('ripple_spawn_countdown_', 0), ('ripple_radial_set_slot_', 5), ('ripple_radial_load_y_', 8), ('ripple_row_reset_', 16), ('ripple_tile_register_', 19), ('ripple_spawn_step_', 22), ('ripple_output_tile_', 28), ('ripple_stencil_center_', 31), ('ripple_stencil_next1_', 34), ('ripple_first_lane_', 38), ('ripple_stencil_next2_', 41), ('ripple_stencil_next3_', 45)])
    if selected('riploop'):
        verify_group_layout((directory/'riploop.obj').read_bytes(), 32,
                            [('ripple_output_word_guard_', 0),
                             ('ripple_output_row_increment_', 11), ('ripple_output_row_guard_', 13)])
    if selected('riprad'):
        verify_group_layout((directory/'riprad.obj').read_bytes(), 109,
                            [('ripple_radial_sample_', 0), ('ripple_radial_setup_', 53)])
    if selected('rippack'):
        verify_group_layout((directory/'rippack.obj').read_bytes(), 47,
                            [('ripple_pack_two_', 0), ('ripple_pack_third_', 20),
                             ('ripple_pack_fourth_', 31)])
    if selected('rippart'):
        verify_group_layout((directory/'rippart.obj').read_bytes(), 141,
                            [('ripple_store_y_slot_', 0), ('ripple_floor_pixel_', 34),
                             ('ripple_advance_radius_', 49), ('ripple_store_x_slot_', 123)])
    if selected('ripbord'):
        verify_group_layout((directory/'ripbord.obj').read_bytes(), 141,
                            [('ripple_border_columns_', 0), ('ripple_border_corners_', 47),
                             ('ripple_vertical_head_', 93), ('ripple_vertical_tail_', 105)])
    if selected('ripctl'):
        verify_group_layout((directory/'ripctl.obj').read_bytes(), 56,
                            [('ripple_spawn_limit_', 0), ('ripple_mask_row_', 23)])
    if selected('enclatch'):
        verify_group_layout((directory/'enclatch.obj').read_bytes(), 1409, [('encounter_latch_context_', 160)])
    for context in ENCOUNTER_SPAWN_LAYOUT['contexts']:
        if selected(context['object']):
            prefix = context.get('prefix', 160)
            verify_group_layout((directory/(context['object']+'.obj')).read_bytes(), prefix+context['size'], [(context['public'], prefix)])
    if selected('actorcfg'):
        verify_group_layout((directory/'actorcfg.obj').read_bytes(), BOARD_ACTOR_LAYOUT['size'], [(p[2], p[1]) for p in BOARD_ACTOR_LAYOUT['publics']])
    for layout in BOARD_ACTOR_CONFIGURATION_LAYOUTS:
        context = layout['context']
        if selected(context['object']):
            verify_group_layout((directory/(context['object']+'.obj')).read_bytes(), context['size'], [(context['public'], 0)])
    if selected('inpsel'):
        context = INPUT_SELECTION_LAYOUT['context']
        verify_group_layout((directory/'inpsel.obj').read_bytes(),context['size'],[(context['public'],0)])
    if selected('inpcurs'):
        context = INPUT_CURSOR_LAYOUT['context']
        verify_group_layout((directory/'inpcurs.obj').read_bytes(),context['size'],[(context['public'],0)])
    if selected('inpacts'):
        context = INPUT_ACTIONS_LAYOUT['context']
        verify_group_layout((directory/'inpacts.obj').read_bytes(),context['size'],[(context['public'],0)])
    if selected('inpfifo'):
        context = INPUT_FIFO_LAYOUT['context']
        verify_group_layout((directory/'inpfifo.obj').read_bytes(),context['size'],[(context['public'],0)])
    if selected('inpclamp'):
        context = INPUT_CLAMP_LAYOUT['context']
        verify_group_layout((directory/'inpclamp.obj').read_bytes(),context['size'],[(context['public'],0)])
    if selected('encexit'):
        verify_group_layout((directory/'encexit.obj').read_bytes(), 1385, [('encounter_exit_context_', 160)])
    if selected('menuprep'):
        verify_group_layout((directory/'menuprep.obj').read_bytes(), 75,
                            [('main_caption_setup_', 0), ('main_menu_select_', 46)])
    if selected('mainmenu'):
        verify_group_layout((directory/'mainmenu.obj').read_bytes(), 529, [('dispatch_main_menu_', 32)])
    if selected('recvlen'):
        verify_group_layout((directory/'recvlen.obj').read_bytes(), 54, [('getpacket_length_copy_', 0)])
    if selected('recvfrag'):
        verify_group_layout((directory/'recvfrag.obj').read_bytes(), 84, [
            ('receive_button_low_', 0), ('receive_checksum_order_', 28),
            ('receive_message_delta_', 52), ('receive_message_clock_', 63)])
    if selected('recvcrc'):
        verify_group_layout((directory/'recvcrc.obj').read_bytes(), 106,
                            [('compare_received_checksums_', 0)])
    if selected('recvpar'):
        verify_group_layout((directory/'recvpar.obj').read_bytes(), 32,
                            [('receiver_parity_tick_', 0)])
    if selected('recvpkt'):
        verify_group_layout((directory/'recvpkt.obj').read_bytes(), 910, [('receive_packets_', 0)])
    if selected('sprlists'):
        verify_group_layout((directory/'sprlists.obj').read_bytes(), 774, [
            ('insertsprite_', 0), ('insertspritesect_', 21), ('insertspritestat_', 177),
            ('deletesprite_', 332), ('deletespritesect_', 352), ('deletespritestat_', 563),
        ])
    # Watcom merges identical empty functions. The linker places each at its
    # original dispatch address, which has its own entry in the inventory.
    if selected('lvlstub'):
        verify_group_layout((directory/'lvlstub.obj').read_bytes(), 1,
                            [(symbol, 0) for symbol in EMPTY_GAME_HOOKS])
    if selected('menuhook'):
        verify_group_layout((directory/'menuhook.obj').read_bytes(), 3,
                            [(symbol, 0) for symbol in DISABLED_MENU_HOOKS])
    if selected('hmimark'):
        verify_group_layout((directory/'hmimark.obj').read_bytes(), 1,
                            [(symbol, 0) for symbol in HMIMARK_ROUTINES])
    if selected('cacheunt'):
        verify_cache_unit(exe, (directory/'cacheunt.obj').read_bytes())
    if selected('netdefs'):
        verify_network_defaults(exe, (directory/'netdefs.obj').read_bytes())


for _name in ('ripple_sum_first_', 'ripple_sum_second_',
              'ripple_sum_third_', 'ripple_sum_fourth_'):
    OBJECT_NAMES[_name] = 'ripsum'

OBJECT_NAMES['ripple_spawn_limit_phase_'] = 'ripctl'
OBJECT_NAMES['ripple_mask_row_phase_'] = 'ripctl'

OBJECT_NAMES['ripple_border_initialize_'] = 'ripbord'
OBJECT_NAMES['ripple_border_loop_'] = 'ripbord'

for _name in ('ripple_store_y_phase_', 'ripple_floor_phase_', 'ripple_advance_radius_phase_'):
    OBJECT_NAMES[_name] = 'rippart'

for _name in ('ripple_x_draw_', 'ripple_x_index_', 'ripple_x_store_'):
    OBJECT_NAMES[_name] = 'rippart'
for _name in ('ripple_corners_load_', 'ripple_corners_mask_', 'ripple_corners_store_'):
    OBJECT_NAMES[_name] = 'ripbord'

OBJECT_NAMES['ripple_radial_setup_phase_'] = 'riprad'
OBJECT_NAMES['ripple_radial_sample_phase_'] = 'riprad'
OBJECT_NAMES['ripple_pack_two_bits_'] = 'rippack'
OBJECT_NAMES['ripple_pack_two_add_'] = 'rippack'
OBJECT_NAMES['ripple_pack_third_bits_'] = 'rippack'
OBJECT_NAMES['ripple_pack_third_add_'] = 'rippack'
OBJECT_NAMES['ripple_pack_fourth_phase_'] = 'rippack'

OBJECT_NAMES['ripple_vertical_head_phase_'] = 'ripbord'
OBJECT_NAMES['ripple_vertical_tail_phase_'] = 'ripbord'
OBJECT_NAMES['ripple_output_row_phase_'] = 'ripout'
OBJECT_NAMES['ripple_store_output_phase_'] = 'ripout'
OBJECT_NAMES['ripple_mask_begin_phase_'] = 'ripout'
OBJECT_NAMES['ripple_control_saved_registers_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2eb80_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ebca_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ebd5_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ec1a_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ec61_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ecc6_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ecef_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ed1b_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ed52_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2ed85_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_branch_2eda9_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_control_restored_registers_phase_'] = 'ripflow'
OBJECT_NAMES['ripple_frame_allocate_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_index_seed_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_index_commit_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_index_spawn_read_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_index_radial_seed_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_index_floor_read_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_index_step_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_index_radial_read_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_frame_release_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_frame_return_phase_'] = 'ripidx'
OBJECT_NAMES['ripple_particle_guard_phase_'] = 'riptest'
OBJECT_NAMES['ripple_sample_step_phase_'] = 'riptest'
OBJECT_NAMES['ripple_sample_test_phase_'] = 'riptest'
OBJECT_NAMES['ripple_spawn_test_phase_'] = 'riptest'
OBJECT_NAMES['ripple_last_slot_phase_'] = 'riptest'
OBJECT_NAMES['ripple_random_x_call_phase_'] = 'riptest'
OBJECT_NAMES['ripple_random_y_call_phase_'] = 'riptest'
OBJECT_NAMES['ripple_mask_guard_compare_phase_'] = 'riploop'
OBJECT_NAMES['ripple_vertical_guard_compare_phase_'] = 'riploop'
OBJECT_NAMES['ripple_spawn_count_copy_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_spawn_count_step_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_radial_set_slot_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_radial_load_y_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_mask_row_reset_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_vertical_row_reset_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_output_row_reset_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_tile_register_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_spawn_step_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_output_tile_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_stencil_center_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_stencil_next1_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_first_lane_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_stencil_next2_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_stencil_next3_phase_'] = 'ripbook'
OBJECT_NAMES['ripple_output_word_guard_phase_'] = 'riploop'
OBJECT_NAMES['ripple_output_row_increment_phase_'] = 'riploop'
OBJECT_NAMES['ripple_mask_row_increment_phase_'] = 'riploop'
OBJECT_NAMES['ripple_vertical_row_increment_phase_'] = 'riploop'
OBJECT_NAMES['ripple_output_row_guard_phase_'] = 'riploop'

for _routine in SAVE_IO_ROUTINES:
    for _run in _routine['runs']:
        OBJECT_NAMES[_run['phase']] = _routine['object']

for _phase in COMPILER_CONTEXT_PHASES:
    OBJECT_NAMES[_phase['phase']] = _phase['object']

OBJECT_NAMES['sound_playback_options_'] = 'sndopts'

OBJECT_NAMES['sound_playback_description_'] = 'snddesc'

OBJECT_NAMES['encounter_actor_load_'] = 'enclatch'
OBJECT_NAMES['encounter_actor_condition_'] = 'enclatch'
OBJECT_NAMES['encounter_actor_kind_'] = 'enclatch'
OBJECT_NAMES['encounter_actor_kind_store_'] = 'enclatch'
OBJECT_NAMES['encounter_actor_continue_'] = 'enclatch'
OBJECT_NAMES['encounter_actor_reset_'] = 'actreset'

OBJECT_NAMES['sound_playback_position_'] = 'sndpos'

OBJECT_NAMES['sound_queue_metadata_'] = 'sndqueue'
OBJECT_NAMES['sound_queue_y_'] = 'sndqueue'
OBJECT_NAMES['sound_queue_descriptor_'] = 'sndqueue'
OBJECT_NAMES['sound_queue_compare_'] = 'sndqueue'

OBJECT_NAMES['sound_queue_cleanup_'] = 'sndqueue'
OBJECT_NAMES['sound_queue_success_'] = 'sndqueue'

OBJECT_NAMES['sound_playback_archive_'] = 'sndarch'

OBJECT_NAMES['sound_playback_cache_'] = 'sndcache'

OBJECT_NAMES['sound_playback_slots_'] = 'sndscan'

OBJECT_NAMES['sound_frame_prologue_'] = 'sndframe'
OBJECT_NAMES['sound_frame_guard_'] = 'sndframe'
OBJECT_NAMES['sound_frame_invalid_'] = 'sndframe'
OBJECT_NAMES['sound_frame_return_jump_'] = 'sndframe'
OBJECT_NAMES['sound_frame_epilogue_'] = 'sndframe'
OBJECT_NAMES['sound_frame_limit_'] = 'sndlimit'

from verify_c_leaf import ENCOUNTER_SPAWN_LAYOUT
OBJECT_NAMES.update({p['symbol']: p['object'] for p in ENCOUNTER_SPAWN_LAYOUT['phases']})

from verify_c_leaf import BOARD_ACTOR_LAYOUT, BOARD_ACTOR_CONFIGURATION_LAYOUTS, BOARD_ACTOR_PLACEMENT_LAYOUTS
from verify_c_leaf import INPUT_SELECTION_LAYOUT, INPUT_CURSOR_LAYOUT, INPUT_ACTIONS_LAYOUT, INPUT_FIFO_LAYOUT, INPUT_CLAMP_LAYOUT, INPUT_PLACEMENT_LAYOUTS
for _input_layout in INPUT_PLACEMENT_LAYOUTS:
    OBJECT_NAMES.update({p['symbol']:_input_layout['context']['object'] for p in _input_layout['phases']})
from bind_input_selection import ATTRIBUTION_ALIASES as _INPUT_ATTRIBUTION_ALIASES
OBJECT_NAMES.update({alias['symbol']: next(layout['context']['object'] for layout in INPUT_PLACEMENT_LAYOUTS
                                           if layout['context']['public'] == alias['public'])
                     for alias in _INPUT_ATTRIBUTION_ALIASES})
OBJECT_NAMES['update_weapon_animation_'] = 'wanim'
GROUPS['wanim'] = (1307, ('update_weapon_animation_',))
OBJECT_NAMES.update({p['symbol']: 'actorcfg' for p in BOARD_ACTOR_LAYOUT['phases']})
for _actor_layout in BOARD_ACTOR_PLACEMENT_LAYOUTS:
    OBJECT_NAMES.update({p['symbol']: _actor_layout['context']['object'] for p in _actor_layout['phases']})
    OBJECT_NAMES.update({p['symbol']: _actor_layout['context']['object'] for p in _actor_layout.get('exact_sections', [])})
OBJECT_NAMES.update({'menu_entries_heading_':'entdraw','menu_entries_title_':'entdraw','menu_entries_saved_regs_':'entdraw'})

OBJECT_NAMES.update({
    'menu_row_y_38c3a_': 'menurwy',
    'menu_row_y_38c42_': 'menurwy',
    'menu_row_y_38c49_': 'menurwy',
    'menu_row_y_38c51_': 'menurwy',
    'menu_row_y_38c62_': 'menurwy',
    'menu_row_y_38c7e_': 'menurwy',
    'menu_row_y_38c94_': 'menurwy',
})

OBJECT_NAMES.update({
    'menu_plain_38d7e_': 'mnplain',
    'menu_plain_38d85_': 'mnplain',
    'menu_plain_38d8d_': 'mnplain',
    'menu_plain_38d99_': 'mnplain',
    'menu_plain_38dae_': 'mnplain',
    'menu_plain_38ddb_': 'mnplain',
    'menu_plain_38e0b_': 'mnplain',
})

OBJECT_NAMES.update({
    'menu_plain_pause_step_': 'mnstep',
})

OBJECT_NAMES.update({
    'menu_center_38db7_': 'mncenter',
    'menu_center_38dc5_': 'mncenter',
    'menu_center_38dc7_': 'mncenter',
    'menu_center_38dcc_': 'mncenter',
    'menu_center_38dcd_': 'mncenter',
    'menu_center_38dd1_': 'mncenter',
    'menu_center_38dd3_': 'mncenter',
    'menu_center_38dd5_': 'mncenter',
})

OBJECT_NAMES.update({
    'menu_slider_38eac_': 'mnslider',
    'menu_slider_38eb9_': 'mnslider',
    'menu_slider_38ed8_': 'mnslider',
    'menu_slider_38ee4_': 'mnslider',
    'menu_slider_38ef2_': 'mnslider',
    'menu_slider_38eff_': 'mnslider',
    'menu_slider_38f1d_': 'mnslider',
    'menu_slider_38f28_': 'mnslider',
    'menu_slider_38f2a_': 'mnslider',
    'menu_slider_38f2c_': 'mnslider',
    'menu_slider_38f2e_': 'mnslider',
    'menu_slider_38f30_': 'mnslider',
    'menu_slider_38f32_': 'mnslider',
    'menu_slider_38f35_': 'mnslider',
    'menu_slider_38f37_': 'mnslider',
    'menu_slider_38f3c_': 'mnslider',
    'menu_slider_38f43_': 'mnslider',
    'menu_slider_38f6b_': 'mnslider',
    'menu_slider_38f84_': 'mnslider',
    'menu_slider_38f86_': 'mnslider',
    'menu_slider_38f89_': 'mnslider',
    'menu_slider_38f8b_': 'mnslider',
    'menu_slider_38f93_': 'mnslider',
    'menu_slider_38f9b_': 'mnslider',
    'menu_slider_38fa8_': 'mnslider',
})

OBJECT_NAMES.update({
    'menu_spacing_38f4b_': 'mnspace',
    'menu_spacing_38f5b_': 'mnspace',
    'menu_spacing_38f5e_': 'mnspace',
    'menu_spacing_38f60_': 'mnspace',
})

OBJECT_NAMES.update({
    'menu_toggle_38ff4_': 'mntoggle',
    'menu_toggle_3900a_': 'mntoggle',
    'menu_toggle_39010_': 'mntoggle',
    'menu_toggle_39024_': 'mntoggle',
    'menu_toggle_3902a_': 'mntoggle',
    'menu_toggle_39031_': 'mntoggle',
    'menu_toggle_39040_': 'mntoggle',
    'menu_toggle_3904b_': 'mntoggle',
    'menu_toggle_39051_': 'mntoggle',
    'menu_toggle_3905d_': 'mntoggle',
    'menu_toggle_39068_': 'mntoggle',
    'menu_toggle_39074_': 'mntoggle',
    'menu_toggle_39076_': 'mntoggle',
    'menu_toggle_3907c_': 'mntoggle',
    'menu_toggle_39083_': 'mntoggle',
    'menu_toggle_39084_': 'mntoggle',
    'menu_toggle_39088_': 'mntoggle',
})

OBJECT_NAMES.update({
    'menu_right_38fb2_': 'mnright',
})

OBJECT_NAMES.update({
    'menu_advance_39093_': 'mnrowadv',
})

OBJECT_NAMES.update({
    'menu_height_38bd5_': 'mnhgtsum',
    'menu_height_38bd7_': 'mnhgtsum',
    'menu_height_38bdd_': 'mnhgtsum',
    'menu_height_38bdf_': 'mnhgtsum',
    'menu_height_38c08_': 'mnhgtsum',
    'menu_height_38c15_': 'mnhgtsum',
    'menu_height_38c1d_': 'mnhgtsum',
})

OBJECT_NAMES.update({
    'menu_toggle_post_39038_': 'mntgrght',
    'menu_toggle_post_39047_': 'mntgrght',
    'menu_toggle_post_3904f_': 'mntgrght',
    'menu_toggle_post_39056_': 'mntgrght',
    'menu_toggle_post_39060_': 'mntgrght',
    'menu_toggle_post_3906e_': 'mntgrght',
    'menu_toggle_post_3907a_': 'mntgrght',
    'menu_toggle_post_39086_': 'mntgrght',
    'menu_toggle_post_3908f_': 'mntgrght',
})

OBJECT_NAMES.update({
    'menu_height_add_38c06_': 'mnhgtadd',
    'menu_height_add_38c0e_': 'mnhgtadd',
})

OBJECT_NAMES.update({
    'menu_local52_38b2f_': 'mnframe',
    'menu_local52_38c25_': 'mnframe',
    'menu_local52_38c32_': 'mnframe',
    'menu_local52_38c7a_': 'mnframe',
    'menu_local52_38caf_': 'mnframe',
    'menu_local52_38cbb_': 'mnframe',
    'menu_local52_38d04_': 'mnframe',
    'menu_local52_38d0e_': 'mnframe',
    'menu_local52_38d17_': 'mnframe',
    'menu_local52_38d2d_': 'mnframe',
    'menu_local52_38d37_': 'mnframe',
    'menu_local52_38d39_': 'mnframe',
    'menu_local52_38d4b_': 'mnframe',
    'menu_local52_38d5a_': 'mnframe',
    'menu_local52_38d76_': 'mnframe',
    'menu_local52_38d89_': 'mnframe',
    'menu_local52_38de8_': 'mnframe',
    'menu_local52_38e1f_': 'mnframe',
    'menu_local52_38e2e_': 'mnframe',
    'menu_local52_38e4a_': 'mnframe',
    'menu_local52_38e52_': 'mnframe',
    'menu_local52_38e5e_': 'mnframe',
    'menu_local52_38e64_': 'mnframe',
    'menu_local52_38e67_': 'mnframe',
    'menu_local52_38e6e_': 'mnframe',
    'menu_local52_38e82_': 'mnframe',
    'menu_local52_38e89_': 'mnframe',
    'menu_local52_38e93_': 'mnframe',
    'menu_local52_38e99_': 'mnframe',
    'menu_local52_38e9c_': 'mnframe',
    'menu_local52_38ed4_': 'mnframe',
    'menu_local52_38eee_': 'mnframe',
    'menu_local52_38f0f_': 'mnframe',
    'menu_local52_38f90_': 'mnframe',
    'menu_local52_38fa0_': 'mnframe',
    'menu_local52_38fec_': 'mnframe',
    'menu_local52_39006_': 'mnframe',
    'menu_local52_390a0_': 'mnframe',
})


OBJECT_NAMES.update({
    'pushmove_setup_0_': 'pusetup',
    'pushmove_setup_22_': 'pusetup',
    'pushmove_setup_44_': 'pusetup',
    'pushmove_setup_5e_': 'pusetup',
    'pushmove_setup_99_': 'pusetup',
    'pushmove_setup_b0_': 'pusetup',
})



OBJECT_NAMES.update({
    'pushmove_frame_166_': 'puframe',
    'pushmove_frame_15b_': 'puframe',
    'pushmove_frame_17c_': 'puframe',
    'pushmove_frame_138_': 'puframe',
    'pushmove_frame_3cd_': 'puframe',
    'pushmove_frame_3c_': 'puframe',
    'pushmove_frame_32e_': 'puframe',
    'pushmove_frame_59_': 'puframe',
    'pushmove_frame_1c7_': 'puframe',
    'pushmove_frame_22c_': 'puframe',
    'pushmove_frame_40_': 'puframe',
    'pushmove_frame_14a_': 'puframe',
    'pushmove_frame_1b8_': 'puframe',
    'pushmove_frame_153_': 'puframe',
    'pushmove_frame_1e3_': 'puframe',
    'pushmove_frame_231_': 'puframe',
    'pushmove_frame_246_': 'puframe',
    'pushmove_frame_1d2_': 'puframe',
    'pushmove_frame_1e7_': 'puframe',
    'pushmove_frame_235_': 'puframe',
    'pushmove_frame_24a_': 'puframe',
    'pushmove_body_12_': 'pushmove',
    'pushmove_body_34_': 'pushmove',
    'pushmove_body_79_': 'pushmove',
    'pushmove_body_ab_': 'pushmove',
    'pushmove_body_c0_': 'pushmove',
    'pushmove_body_13c_': 'pushmove',
    'pushmove_body_14e_': 'pushmove',
    'pushmove_body_157_': 'pushmove',
    'pushmove_body_15f_': 'pushmove',
    'pushmove_body_16a_': 'pushmove',
    'pushmove_body_180_': 'pushmove',
    'pushmove_body_1bc_': 'pushmove',
    'pushmove_body_1cc_': 'pushmove',
    'pushmove_body_1d6_': 'pushmove',
    'pushmove_body_1eb_': 'pushmove',
    'pushmove_body_239_': 'pushmove',
    'pushmove_body_24e_': 'pushmove',
    'pushmove_body_332_': 'pushmove',
    'pushmove_body_3d1_': 'pushmove',
})

OBJECT_NAMES.update(dict.fromkeys((name for name in LEAVES if name.startswith('board_env_trigger_')),'benvmdl'))

OBJECT_NAMES.update(dict.fromkeys((name for name in LEAVES if name.startswith('board_pulse_')),'benvpuls'))

OBJECT_NAMES.update(dict.fromkeys(('board_planes_142_',),'bplanes'))

OBJECT_NAMES.update(dict.fromkeys(('board_primitive_139_', 'board_primitive_13e_', 'board_primitive_16f_', 'board_primitive_160_', 'board_primitive_164_', 'board_primitive_166_', 'board_primitive_16b_'),'bpprims'))

OBJECT_NAMES.update({'board_pulse_fc_':'benvpuls','board_planes_158_':'bplanes'})

OBJECT_NAMES.update(dict.fromkeys(('board_teleport_1a5_','board_teleport_1c4_'),'bteleprt'))

OBJECT_NAMES.update(dict.fromkeys(('board_pan_25b_', 'board_pan_25f_', 'board_pan_26e_', 'board_pan_294_', 'board_pan_2b6_', 'board_pan_2c6_', 'board_pan_2d8_', 'board_pan_2dd_', 'board_pan_2de_', 'board_pan_2ef_', 'board_pan_321_', 'board_pan_332_', 'board_pan_33c_'),'bpanctx'))

OBJECT_NAMES.update({'board_pulse_pan_26a_': 'benvpuls', 'board_pulse_pan_2b1_': 'benvpuls', 'board_planes_pan_275_': 'bplanes', 'board_planes_pan_27d_': 'bplanes', 'board_primitive_pan_285_': 'bpprims', 'board_primitive_pan_289_': 'bpprims', 'board_primitive_pan_28b_': 'bpprims', 'board_primitive_pan_290_': 'bpprims'})

OBJECT_NAMES.update({'board_move_field_38c_': 'bmfields', 'board_move_field_390_': 'bmfields', 'board_move_field_392_': 'bmfields', 'board_move_field_44b_': 'bmfields', 'board_move_field_397_': 'bmfields', 'board_move_field_450_': 'bmfields', 'board_move_field_47d_': 'bmfields', 'board_move_field_490_': 'bmfields', 'board_move_field_498_': 'bmfields', 'board_move_field_4ce_': 'bmfields', 'board_move_field_567_': 'bmfields', 'board_move_field_4e3_': 'bmfields', 'board_move_field_55a_': 'bmfields', 'board_move_field_56b_': 'bmfields', 'board_pulse_move_371_': 'benvpuls', 'board_pulse_move_3c1_': 'benvpuls', 'board_pulse_move_3ef_': 'benvpuls', 'board_pulse_move_41d_': 'benvpuls', 'board_pulse_move_48b_': 'benvpuls', 'board_moving_35d_': 'bmovsect', 'board_moving_364_': 'bmovsect', 'board_moving_367_': 'bmovsect', 'board_moving_36e_': 'bmovsect', 'board_moving_375_': 'bmovsect', 'board_moving_37c_': 'bmovsect', 'board_moving_384_': 'bmovsect', 'board_moving_39b_': 'bmovsect', 'board_moving_3b2_': 'bmovsect', 'board_moving_3b6_': 'bmovsect', 'board_moving_3c6_': 'bmovsect', 'board_moving_3f4_': 'bmovsect', 'board_moving_407_': 'bmovsect', 'board_moving_410_': 'bmovsect', 'board_moving_422_': 'bmovsect', 'board_moving_43c_': 'bmovsect', 'board_moving_440_': 'bmovsect', 'board_moving_45a_': 'bmovsect', 'board_moving_482_': 'bmovsect', 'board_moving_49d_': 'bmovsect', 'board_moving_4b8_': 'bmovsect', 'board_moving_4c6_': 'bmovsect', 'board_moving_4d2_': 'bmovsect', 'board_moving_4dd_': 'bmovsect', 'board_moving_4e0_': 'bmovsect', 'board_moving_4e7_': 'bmovsect', 'board_moving_4f0_': 'bmovsect', 'board_moving_4f8_': 'bmovsect', 'board_moving_507_': 'bmovsect', 'board_moving_514_': 'bmovsect', 'board_moving_522_': 'bmovsect', 'board_moving_55f_': 'bmovsect', 'board_moving_578_': 'bmovsect'})

OBJECT_NAMES.update({'board_hinge_field_5a7_': 'bhgfield', 'board_hinge_field_760_': 'bhgfield', 'board_hinge_field_77f_': 'bhgfield', 'board_hinge_field_8ec_': 'bhgfield', 'board_hinge_field_8a1_': 'bhgfield', 'board_hinge_field_5ab_': 'bhgfield', 'board_hinge_field_639_': 'bhgfield', 'board_hinge_field_862_': 'bhgfield', 'board_hinge_field_63d_': 'bhgfield', 'board_hinge_field_755_': 'bhgfield', 'board_hinge_field_866_': 'bhgfield', 'board_hinge_field_86d_': 'bhgfield', 'board_hinge_field_8f0_': 'bhgfield', 'board_move_hinge_5ad_': 'bmfields', 'board_move_hinge_727_': 'bmfields', 'board_move_hinge_878_': 'bmfields', 'board_move_hinge_885_': 'bmfields', 'board_move_hinge_889_': 'bmfields', 'board_move_hinge_8b0_': 'bmfields', 'board_move_hinge_8df_': 'bmfields', 'board_hinge_588_': 'bhinge', 'board_hinge_58f_': 'bhinge', 'board_hinge_5a0_': 'bhinge', 'board_hinge_5b9_': 'bhinge', 'board_hinge_5e7_': 'bhinge', 'board_hinge_5ec_': 'bhinge', 'board_hinge_5f6_': 'bhinge', 'board_hinge_607_': 'bhinge', 'board_hinge_648_': 'bhinge', 'board_hinge_64f_': 'bhinge', 'board_hinge_663_': 'bhinge', 'board_hinge_678_': 'bhinge', 'board_hinge_67c_': 'bhinge', 'board_hinge_68d_': 'bhinge', 'board_hinge_699_': 'bhinge', 'board_hinge_6a2_': 'bhinge', 'board_hinge_6b5_': 'bhinge', 'board_hinge_6c0_': 'bhinge', 'board_hinge_6ff_': 'bhinge', 'board_hinge_731_': 'bhinge', 'board_hinge_73f_': 'bhinge', 'board_hinge_74e_': 'bhinge', 'board_hinge_764_': 'bhinge', 'board_hinge_767_': 'bhinge', 'board_hinge_76f_': 'bhinge', 'board_hinge_785_': 'bhinge', 'board_hinge_793_': 'bhinge', 'board_hinge_79d_': 'bhinge', 'board_hinge_7a4_': 'bhinge', 'board_hinge_7ac_': 'bhinge', 'board_hinge_7b8_': 'bhinge', 'board_hinge_7cd_': 'bhinge', 'board_hinge_7d6_': 'bhinge', 'board_hinge_7e9_': 'bhinge', 'board_hinge_7eb_': 'bhinge', 'board_hinge_7ed_': 'bhinge', 'board_hinge_7f3_': 'bhinge', 'board_hinge_800_': 'bhinge', 'board_hinge_86b_': 'bhinge', 'board_hinge_87d_': 'bhinge', 'board_hinge_896_': 'bhinge', 'board_hinge_8a9_': 'bhinge', 'board_hinge_8b4_': 'bhinge', 'board_hinge_8da_': 'bhinge', 'board_hinge_8e3_': 'bhinge', 'board_hinge_8f5_': 'bhinge'})


OBJECT_NAMES.update({'board_late_907_': 'blatemov', 'board_late_90e_': 'blatemov', 'board_late_91d_': 'blatemov', 'board_late_925_': 'blatemov', 'board_late_931_': 'blatemov', 'board_late_93e_': 'blatemov', 'board_late_941_': 'blatemov', 'board_late_94a_': 'blatemov', 'board_late_95c_': 'blatemov', 'board_late_964_': 'blatemov', 'board_late_96c_': 'blatemov', 'board_late_991_': 'blatemov', 'board_late_99d_': 'blatemov', 'board_late_99f_': 'blatemov', 'board_late_9aa_': 'blatemov', 'board_late_9ae_': 'blatemov', 'board_late_9be_': 'blatemov', 'board_late_9c5_': 'blatemov', 'board_late_9de_': 'blatemov', 'board_late_9e3_': 'blatemov', 'board_late_9ea_': 'blatemov', 'board_late_9f1_': 'blatemov', 'board_late_9f8_': 'blatemov', 'board_late_a17_': 'blatemov', 'board_late_a6d_': 'blatemov', 'board_late_a7e_': 'blatemov', 'board_late_a82_': 'blatemov', 'board_late_a85_': 'blatemov', 'board_late_a8d_': 'blatemov', 'board_late_a94_': 'blatemov', 'board_late_aba_': 'blatemov', 'board_late_adc_': 'blatemov', 'board_late_ae5_': 'blatemov', 'board_late_aef_': 'blatemov', 'board_late_b01_': 'blatemov', 'board_late_b1b_': 'blatemov', 'board_late_b23_': 'blatemov', 'board_late_b2b_': 'blatemov', 'board_late_b36_': 'blatemov', 'board_late_b39_': 'blatemov', 'board_late_b3e_': 'blatemov', 'board_late_b48_': 'blatemov', 'board_late_b55_': 'blatemov', 'board_late_b5e_': 'blatemov', 'board_late_b61_': 'blatemov', 'board_late_b6a_': 'blatemov', 'board_late_b72_': 'blatemov', 'board_late_c1d_': 'blatemov', 'board_late_c3b_': 'blatemov', 'board_late_c4c_': 'blatemov', 'board_late_c56_': 'blatemov', 'board_late_c5e_': 'blatemov', 'board_late_c75_': 'blatemov', 'board_late_c79_': 'blatemov', 'board_late_c85_': 'blatemov', 'board_late_c95_': 'blatemov', 'board_late_ca3_': 'blatemov', 'board_late_cca_': 'blatemov', 'board_late_ce9_': 'blatemov', 'board_late_cf5_': 'blatemov', 'board_late_cfa_': 'blatemov', 'board_late_d09_': 'blatemov', 'board_late_d12_': 'blatemov', 'board_late_d18_': 'blatemov', 'board_late_d1a_': 'blatemov', 'board_late_d2b_': 'blatemov', 'board_late_d3e_': 'blatemov', 'board_late_field_a0c_': 'blatefld', 'board_late_field_ae0_': 'blatefld', 'board_late_field_b17_': 'blatefld', 'board_late_field_c81_': 'blatefld', 'board_late_field_b56_': 'blatefld', 'board_late_field_c2b_': 'blatefld', 'board_late_field_b45_': 'blatefld', 'board_late_field_c9f_': 'blatefld', 'board_late_field_cb7_': 'blatefld', 'board_late_field_cd6_': 'blatefld', 'board_late_field_a00_': 'blatefld', 'board_late_reuse_9a5_': 'benvpuls', 'board_late_reuse_9ed_': 'benvpuls', 'board_late_reuse_a90_': 'benvpuls', 'board_late_reuse_a68_': 'benvpuls', 'board_late_reuse_ad7_': 'benvpuls', 'board_late_reuse_a9b_': 'bplanes', 'board_late_reuse_aa3_': 'bplanes', 'board_late_reuse_939_': 'bpprims', 'board_late_reuse_a08_': 'bpprims', 'board_late_reuse_aab_': 'bpprims', 'board_late_reuse_a0e_': 'bpprims', 'board_late_reuse_ab1_': 'bpprims', 'board_late_reuse_a13_': 'bpprims', 'board_late_reuse_ab6_': 'bpprims', 'board_late_reuse_aaf_': 'bpprims', 'board_late_reuse_92d_': 'bmfields', 'board_late_reuse_946_': 'bmfields', 'board_late_reuse_c18_': 'bmfields', 'board_late_reuse_c25_': 'bmfields', 'board_late_reuse_a71_': 'bhgfield', 'board_late_reuse_b13_': 'bhgfield', 'board_late_reuse_c52_': 'bhgfield'})


OBJECT_NAMES.update({'player_horizontal_b2_': 'phoriz', 'player_horizontal_c8_': 'phoriz', 'player_horizontal_dd_': 'phoriz', 'player_horizontal_df_': 'phoriz', 'player_horizontal_e5_': 'phoriz', 'player_horizontal_f2_': 'phoriz', 'player_horizontal_fc_': 'phoriz', 'player_horizontal_106_': 'phoriz', 'player_horizontal_10a_': 'phoriz', 'player_horizontal_13d_': 'phoriz', 'player_horizontal_151_': 'phoriz', 'player_horizontal_157_': 'phoriz', 'player_horizontal_16e_': 'phoriz', 'player_horizontal_17b_': 'phoriz', 'player_horizontal_190_': 'phoriz', 'player_horizontal_1af_': 'phoriz', 'player_horizontal_1b4_': 'phoriz', 'player_horizontal_1bb_': 'phoriz', 'player_horizontal_1c0_': 'phoriz', 'player_horizontal_1c8_': 'phoriz', 'player_horizontal_1d8_': 'phoriz', 'player_horizontal_1e1_': 'phoriz', 'player_horizontal_1e3_': 'phoriz', 'player_horizontal_1e6_': 'phoriz', 'player_horizontal_1fe_': 'phoriz', 'player_horizontal_208_': 'phoriz', 'player_horizontal_227_': 'phoriz', 'player_horizontal_23e_': 'phoriz', 'player_horizontal_24a_': 'phoriz', 'player_horizontal_253_': 'phoriz', 'player_horizontal_25b_': 'phoriz', 'player_motion_field_d9_': 'pmfields', 'player_motion_field_170_': 'pmfields', 'player_motion_field_18c_': 'pmfields', 'player_motion_field_264_': 'pmfields', 'player_motion_field_ef_': 'pmfields', 'player_motion_field_154_': 'pmfields', 'player_motion_field_1b8_': 'pmfields', 'player_motion_field_258_': 'pmfields', 'player_motion_field_1c5_': 'pmfields', 'player_motion_field_104_': 'pmfields', 'player_motion_field_1f2_': 'pmfields', 'player_motion_field_243_': 'pmfields', 'player_motion_field_1d2_': 'pmfields', 'player_motion_field_168_': 'pmfields', 'player_motion_field_12d_': 'pmfields', 'player_motion_field_16b_': 'pmfields'})


OBJECT_NAMES.update({'player_horizontal_21d_':'phoriz'})


OBJECT_NAMES.update({'player_geometry_27d_': 'pgeom', 'player_geometry_280_': 'pgeom', 'player_geometry_282_': 'pgeom', 'player_geometry_28c_': 'pgeom', 'player_geometry_29a_': 'pgeom', 'player_geometry_2c3_': 'pgeom', 'player_geometry_2c8_': 'pgeom', 'player_geometry_2e8_': 'pgeom', 'player_geometry_2f9_': 'pgeom', 'player_geometry_305_': 'pgeom', 'player_geometry_315_': 'pgeom', 'player_geometry_328_': 'pgeom', 'player_geometry_33a_': 'pgeom', 'player_geometry_33c_': 'pgeom', 'player_geometry_346_': 'pgeom', 'player_geometry_359_': 'pgeom', 'player_geometry_364_': 'pgeom', 'player_geometry_369_': 'pgeom', 'player_geometry_36b_': 'pgeom', 'player_geometry_383_': 'pgeom', 'player_geometry_387_': 'pgeom', 'player_geometry_38f_': 'pgeom', 'player_geometry_392_': 'pgeom', 'player_geometry_39a_': 'pgeom', 'player_geometry_39f_': 'pgeom', 'player_geometry_3a9_': 'pgeom', 'player_geometry_3c9_': 'pgeom', 'player_geometry_3c7_': 'pgeom', 'player_geometry_field_26f_': 'pgfields', 'player_geometry_field_30f_': 'pgfields', 'player_geometry_field_336_': 'pgfields', 'player_geometry_field_3a6_': 'pgfields', 'player_geometry_field_397_': 'pgfields', 'player_geometry_field_273_': 'pgfields', 'player_geometry_field_276_': 'pgfields', 'player_geometry_field_2fe_': 'pgfields', 'player_geometry_field_2db_': 'pgfields', 'player_geometry_field_291_': 'pgfields', 'player_geometry_field_2b5_': 'pgfields', 'player_geometry_field_2ba_': 'pgfields', 'player_geometry_field_29f_': 'pgfields', 'player_geometry_field_2a2_': 'pgfields', 'player_geometry_field_2aa_': 'pgfields', 'player_geometry_field_2af_': 'pgfields', 'player_geometry_field_308_': 'pgfields', 'player_geometry_field_2ad_': 'pgfields', 'player_geometry_field_2bf_': 'pgfields', 'player_geometry_field_2c1_': 'pgfields', 'player_geometry_field_2a8_': 'pgfields', 'player_geometry_field_2e2_': 'pgfields', 'player_geometry_field_2ed_': 'pgfields', 'player_geometry_field_2f3_': 'pgfields', 'player_geometry_field_352_': 'pgfields', 'player_geometry_field_37b_': 'pgfields', 'player_geometry_field_390_': 'pgfields', 'player_geometry_field_313_': 'pgfields', 'player_geometry_field_320_': 'pgfields', 'player_geometry_shared_26c_': 'pmfields'})


OBJECT_NAMES.update({'player_entry_0_': 'pentry', 'player_entry_2a_': 'pentry', 'player_entry_79_': 'pentry', 'player_entry_8c_': 'pentry', 'player_entry_33_': 'pentry', 'player_entry_35_': 'pentry', 'player_entry_3a_': 'pentry', 'player_entry_41_': 'pentry', 'player_entry_49_': 'pentry', 'player_entry_69_': 'pentry', 'player_entry_174_': 'pentry', 'player_entry_3d9_': 'pentry', 'player_strafe_test_': 'pstrafe'})

OBJECT_NAMES.update({'mouse_sample': 'pmouse', 'mouse_player': 'pmouse', 'mouse_angle_add': 'pmouse', 'mouse_scale_index': 'pmouse', 'mouse_wrap_status': 'pmouse', 'mouse_latch_exit': 'pmouse', 'mouse_check_down': 'pmouse', 'mouse_check_up': 'pmouse', 'mouse_read_up': 'pmouse', 'mouse_increase': 'pmouse'})

OBJECT_NAMES.update({'vertical_player': 'pvert', 'vertical_hit_base': 'pvert', 'vertical_timer_scale': 'pvert', 'vertical_sector_tag': 'pvert', 'vertical_floor_kind': 'pvert', 'vertical_water_level': 'pvert', 'vertical_clip_type': 'pvert', 'vertical_clip_floor': 'pvert', 'vertical_clip_ceiling': 'pvert', 'vertical_clip_radius': 'pvert', 'vertical_clip_yvel': 'pvert', 'vertical_clip_xvel': 'pvert', 'vertical_clip_call': 'pvert', 'vertical_water_timer_test': 'pvert', 'vertical_water_timer_decrement': 'pvert', 'vertical_water_timer_read': 'pvert', 'vertical_water_sound': 'pvert', 'vertical_clamp': 'pvert', 'vertical_status': 'pvert', 'vertical_jump_input': 'pvert', 'vertical_jump_clear': 'pvert', 'vertical_jump_bit': 'pvert', 'vertical_jump_test': 'pvert', 'vertical_jump_speed_input': 'pvert', 'vertical_jump_clock': 'pvert', 'vertical_jump_deadline': 'pvert', 'vertical_jump_speed_mask': 'pvert', 'vertical_jump_clock_compare': 'pvert', 'vertical_jump_clearance': 'pvert', 'vertical_jump_target': 'pvert', 'vertical_jump_target_run': 'pvert', 'vertical_jump_velocity_test': 'pvert', 'vertical_jump_velocity_run_store': 'pvert', 'vertical_duck_clear': 'pvert', 'vertical_duck_bit': 'pvert', 'vertical_duck_test': 'pvert', 'vertical_duck_speed_input': 'pvert', 'vertical_duck_player': 'pvert', 'vertical_duck_offset': 'pvert', 'vertical_duck_deadline': 'pvert', 'vertical_duck_speed_mask': 'pvert', 'vertical_duck_target': 'pvert', 'vertical_duck_target_run': 'pvert', 'vertical_duck_velocity': 'pvert', 'vertical_duck_velocity_store': 'pvert', 'vertical_duck_velocity_run': 'pvert', 'vertical_velocity_index': 'pvert', 'vertical_delta_base': 'pvert', 'vertical_delta_store': 'pvert', 'vertical_damping_quarter': 'pvert'})

OBJECT_NAMES.update({'z_integrate_floor': 'pzmove', 'z_global_hit_decay': 'pzmove', 'z_quiet_velocity': 'pzmove', 'z_quiet_defer_clear': 'pzmove'})

OBJECT_NAMES.update({'pose_hit_clamp': 'ppose', 'pose_ceiling_clamp': 'ppose', 'pose_floor_clamp': 'ppose', 'pose_mode_test': 'ppose', 'pose_shrink_clear_high': 'ppose', 'pose_shrink_test_bit': 'ppose', 'pose_shrink_test': 'ppose', 'pose_shrink_offset': 'ppose', 'pose_shrink_view': 'ppose', 'pose_expand_clear_high': 'ppose', 'pose_expand_test_bit': 'ppose', 'pose_expand_test': 'ppose', 'pose_expand_view': 'ppose', 'pose_player_word_offset': 'ppose', 'pose_sprite_index_and_height': 'ppose', 'pose_setsprite_call': 'ppose', 'pose_reload_sprite_angle': 'ppose', 'pose_postcall_sector_test': 'ppose', 'pose_invalid_player_copy': 'ppose', 'pose_invalid_y_base': 'ppose', 'pose_invalid_player_offset': 'ppose', 'pose_invalid_sound_args': 'ppose', 'pose_valid_ceiling_compare': 'ppose', 'pose_valid_y_base_and_kind': 'ppose', 'pose_valid_sound_args': 'ppose', 'pose_valid_sound_call': 'ppose', 'pose_status_delta': 'ppose', 'pose_adjust_status_call': 'ppose'})

OBJECT_NAMES.update({'use_held_check': 'puse', 'use_held_status': 'puse', 'use_prior_wall_index': 'puse', 'use_prior_wall_tag': 'puse', 'use_held_mask_low': 'puse', 'use_held_mask_high': 'puse', 'use_held_button_test': 'puse', 'use_release_pictures': 'puse', 'use_button_low': 'puse', 'use_button_high': 'puse', 'use_button_test': 'puse', 'use_query_mode_range_distance': 'puse', 'use_query_index': 'puse', 'use_query_sprite_pointer': 'puse', 'use_query_z': 'puse', 'use_query_wall_pointer': 'puse', 'use_query_angle': 'puse', 'use_query_sector_pointer': 'puse', 'use_query_sector': 'puse', 'use_query_xy': 'puse', 'use_query_call_and_result': 'puse', 'use_sector_fallback_index': 'puse', 'use_sector_fallback_tags': 'puse', 'use_sector_fallback_select': 'puse', 'use_query_tag7_test': 'puse', 'use_overpic_idle_test': 'puse', 'use_overpic_player': 'puse', 'use_overpic_y_base': 'puse', 'use_overpic_player_offset': 'puse', 'use_overpic_sound_and_hold': 'puse', 'use_pic_idle_test': 'puse', 'use_pic_player': 'puse', 'use_pic_y_base': 'puse', 'use_pic_player_offset': 'puse', 'use_pic_sound_and_active_tile': 'puse', 'use_pic_hold': 'puse', 'use_heal_held_check': 'puse', 'use_heal_timer_subtract': 'puse', 'use_heal_timer_store': 'puse', 'use_heal_timer_test': 'puse', 'use_heal_timer_and_sound': 'puse', 'use_heal_status_delta': 'puse', 'use_heal_status_call': 'puse'})

OBJECT_NAMES.update({'activation_latch_gate': 'pactiv', 'activation_sector': 'pactiv', 'activation_wall_index': 'pactiv', 'activation_wall_tag': 'pactiv', 'activation_wall_event': 'pactiv', 'activation_wall_frame_input': 'pactiv', 'activation_wall_dispatch': 'pactiv', 'activation_wall_first_reload': 'pactiv', 'activation_wall_frame_compare': 'pactiv', 'activation_wall_second_reload': 'pactiv', 'activation_midpoint_wall_index': 'pactiv', 'activation_midpoint_sound_type': 'pactiv', 'activation_midpoint_point2_and_start': 'pactiv', 'activation_midpoint_end_y': 'pactiv', 'activation_midpoint_y_pointer': 'pactiv', 'activation_midpoint_sum_half': 'pactiv', 'activation_midpoint_push_y': 'pactiv', 'activation_midpoint_rng': 'pactiv', 'activation_midpoint_volume': 'pactiv', 'activation_midpoint_pitch': 'pactiv', 'activation_midpoint_x_pointer': 'pactiv', 'activation_midpoint_sound_call': 'pactiv', 'activation_sprite_index': 'pactiv', 'activation_sprite_tag': 'pactiv', 'activation_sprite_event_arg': 'pactiv', 'activation_sprite_dispatch_and_tile': 'pactiv', 'activation_sprite_store_event': 'pactiv', 'activation_sprite_first_toggle': 'pactiv', 'activation_sprite_frame_compare_567': 'pactiv', 'activation_sprite_second_reload': 'pactiv', 'activation_sprite_frame_compare_3aa': 'pactiv', 'activation_sprite_sound_and_clear': 'pactiv'})

OBJECT_NAMES.update({'weapon_primary_zero_index': 'pweap', 'weapon_primary_key': 'pweap', 'weapon_primary_zero_slot': 'pweap', 'weapon_primary_stock': 'pweap', 'weapon_secondary_zero_index': 'pweap', 'weapon_secondary_key': 'pweap', 'weapon_secondary_stock': 'pweap', 'weapon_charge_zero_index': 'pweap', 'weapon_charge_key': 'pweap', 'weapon_charge_add': 'pweap', 'weapon_charge_read': 'pweap', 'weapon_charge_speed_store': 'pweap', 'weapon_charge_speed_read': 'pweap', 'weapon_charge_finish': 'pweap', 'weapon_mode_edge': 'pweap', 'weapon_mode_status': 'pweap', 'weapon_mode_increment': 'pweap', 'weapon_mode_reread': 'pweap', 'weapon_mode_normalize_and_save': 'pweap'})

OBJECT_NAMES['player_entry_return_']='pentry'

OBJECT_NAMES.update({'entry_copy_raw_player': 'pentfld', 'entry_compute_input_index': 'pentfld', 'entry_double_player_slot': 'pentfld', 'entry_load_deferred_word': 'pentfld'})

OBJECT_NAMES.update({'entry_read_packed_buttons': 'pentinp', 'entry_store_input_home': 'pentinp'})

OBJECT_NAMES.update({'activation_midpoint_linked_x': 'pactfld', 'activation_midpoint_x_sum': 'pactfld', 'activation_midpoint_store_point': 'pactfld'})

OBJECT_NAMES.update({'activation_wall_set_567': 'pactile', 'activation_wall_set_568': 'pactile', 'activation_sprite_set_568': 'pactile'})

OBJECT_NAMES.update({'vertical_target_clock_ebp': 'pvtarg', 'vertical_target_deadline_cmp': 'pvtarg', 'vertical_target_z_ebp': 'pvtarg', 'vertical_target_z_cmp': 'pvtarg', 'vertical_target_add_96': 'pvtarg', 'vertical_target_z_delta': 'pvtarg'})

OBJECT_NAMES.update({'vertical_control_player': 'pvinput', 'vertical_control_jump_bit_sign': 'pvinput', 'vertical_control_jump_run_eax': 'pvinput', 'vertical_control_jump_run_test': 'pvinput', 'vertical_control_jump_velocity_load': 'pvinput', 'vertical_control_jump_velocity_sub': 'pvinput', 'vertical_control_jump_fast_sign': 'pvinput', 'vertical_control_jump_velocity_store': 'pvinput', 'vertical_control_jump_velocity_lea': 'pvinput', 'vertical_control_duck_input_eax': 'pvinput', 'vertical_control_duck_bit_widen': 'pvinput', 'vertical_control_duck_clock': 'pvinput', 'vertical_control_duck_deadline_cmp': 'pvinput', 'vertical_control_duck_run_eax': 'pvinput', 'vertical_control_duck_run_test': 'pvinput', 'vertical_control_duck_fast_sign': 'pvinput'})

OBJECT_NAMES.update({'vertical_water_word_offset': 'pvwater', 'vertical_water_read_hit_timer': 'pvwater', 'vertical_water_read_sector': 'pvwater', 'vertical_water_sector_base': 'pvwater', 'vertical_water_z_base': 'pvwater', 'vertical_water_sector_pointer': 'pvwater', 'vertical_water_z_pointer': 'pvwater', 'vertical_water_save_sector': 'pvwater', 'vertical_water_y_base': 'pvwater', 'vertical_water_reload_sector': 'pvwater', 'vertical_water_y_pointer': 'pvwater', 'vertical_water_x_pointer': 'pvwater', 'vertical_water_read_timer': 'pvwater', 'vertical_water_store_timer': 'pvwater', 'vertical_water_timer_carry': 'pvwater'})

OBJECT_NAMES.update({'pose_fields_ceiling_player': 'pposfld', 'pose_fields_floor_player': 'pposfld', 'pose_fields_mode_player': 'pposfld', 'pose_fields_shrink_input': 'pposfld', 'pose_fields_shrink_bit': 'pposfld', 'pose_fields_view_load': 'pposfld', 'pose_fields_can_shrink': 'pposfld', 'pose_fields_shrink_sixteenth_input': 'pposfld', 'pose_fields_shrink_value': 'pposfld', 'pose_fields_expand_input': 'pposfld', 'pose_fields_expand_bit': 'pposfld', 'pose_fields_sprite_player': 'pposfld', 'pose_fields_player_copy': 'pposfld', 'pose_fields_save_player': 'pposfld', 'pose_fields_dword_offset': 'pposfld', 'pose_fields_load_z': 'pposfld', 'pose_fields_load_y': 'pposfld', 'pose_fields_load_x': 'pposfld', 'pose_fields_inactive': 'pposfld', 'pose_fields_invalid_player': 'pposfld', 'pose_fields_sound_y': 'pposfld', 'pose_fields_sound_x': 'pposfld', 'pose_fields_reload_player': 'pposfld'})

OBJECT_NAMES.update({'pose_invalid_status_delta': 'ppose', 'pose_invalid_status_player': 'ppose'})

OBJECT_NAMES.update({'pose_valid_sound_sample':'ppose','pose_invalid_sound_call':'ppose'})

OBJECT_NAMES.update({'use_fields_previous_lotag': 'pusefld', 'use_fields_held_input': 'pusefld', 'use_fields_held_use_bit': 'pusefld', 'use_fields_release_held': 'pusefld', 'use_fields_query_input': 'pusefld', 'use_fields_query_use_bit': 'pusefld', 'use_fields_query_lotag': 'pusefld', 'use_fields_query_overpic': 'pusefld', 'use_fields_set_overpic': 'pusefld', 'use_fields_query_pic': 'pusefld', 'use_fields_set_pic': 'pusefld', 'use_fields_heal_word_offset': 'pusefld', 'use_fields_heal_timer_carrier': 'pusefld', 'use_fields_heal_player_offset': 'pusefld', 'use_fields_heal_status_player': 'pusefld'})

OBJECT_NAMES.update({'deferred_clip_fields_player': 'pprefix', 'deferred_clip_fields_coordinate_offset': 'pprefix', 'deferred_clip_fields_read_y': 'pprefix', 'deferred_clip_fields_sector_pointer': 'pprefix', 'deferred_clip_fields_z_base': 'pprefix', 'deferred_clip_fields_read_x': 'pprefix', 'deferred_clip_fields_z_pointer': 'pprefix', 'deferred_clip_fields_save_z': 'pprefix', 'deferred_clip_fields_reload_z': 'pprefix', 'deferred_clip_fields_y_pointer': 'pprefix', 'deferred_clip_fields_x_pointer': 'pprefix', 'deferred_clip_fields_save_hit': 'pprefix', 'deferred_clip_fields_set_active': 'pprefix'})

OBJECT_NAMES.update({'horizontal_lane_input_index': 'phlane', 'horizontal_lane_zero_x': 'phlane', 'horizontal_lane_cosine_product': 'phlane', 'horizontal_lane_angle_word': 'phlane', 'horizontal_lane_project_x': 'phlane', 'horizontal_lane_add_strafe': 'phlane', 'horizontal_lane_velocity_x': 'phlane', 'horizontal_lane_velocity_store_value': 'phlane', 'horizontal_lane_tagged_x': 'phlane'})

OBJECT_NAMES.update({'entry_copy_forward_angle_player': 'pentry', 'mouse_check_up_mask': 'pmouse', 'mouse_check_up_predicate': 'pmouse', 'mouse_horizontal_run_predicate': 'pmouse'})

OBJECT_NAMES.pop('mouse_check_up',None)

OBJECT_NAMES.update({'prefix_tail_geometry_player':'pptail','prefix_tail_mouse_delta':'pptail','prefix_tail_lower_horizon':'pptail','prefix_tail_store_horizon':'pptail','player_motion_mouse_horizon_input':'pmfields'})

OBJECT_NAMES.update({'gameplay_hud_toggle': 'rhud', 'gameplay_hud_inventory': 'rhud', 'gameplay_hud_status': 'rhud', 'gameplay_hud_text': 'rhud', 'gameplay_hud_cache_test': 'rhud', 'gameplay_hud_clip_right': 'rhud', 'gameplay_hud_push_right': 'rhud', 'gameplay_hud_clip_top': 'rhud', 'gameplay_hud_push_top': 'rhud', 'gameplay_hud_clip_left': 'rhud', 'gameplay_hud_push_left': 'rhud', 'gameplay_hud_tile': 'rhud', 'gameplay_hud_cache_clear': 'rhud'})

OBJECT_NAMES.update({'gameplay_view_compare': 'rview', 'gameplay_view_local_sector': 'rview', 'gameplay_view_local_rooms': 'rview', 'gameplay_view_remote_sector': 'rview', 'gameplay_view_remote_angle': 'rview', 'gameplay_view_remote_horizon': 'rview', 'gameplay_view_remote_z': 'rview', 'gameplay_view_remote_xy': 'rview', 'gameplay_view_remote_rooms': 'rview', 'gameplay_view_remote_reload_xy': 'rview', 'gameplay_view_sprite_and_masks': 'rview', 'gameplay_hud_cache_bypass': 'rhud'})

OBJECT_NAMES.update({'render_view_fields_world_horizon': 'rviewfld', 'render_view_fields_world_angle': 'rviewfld', 'render_view_fields_world_y': 'rviewfld', 'render_view_fields_world_x': 'rviewfld', 'render_view_fields_world_reload_y': 'rviewfld', 'render_view_fields_world_reload_x': 'rviewfld', 'render_view_fields_world_z': 'vwzfld', 'render_parameter_initial_player': 'rparam', 'render_parameter_focus_player': 'rparam', 'render_parameter_view_player': 'rparam', 'render_parameter_world_player': 'rparam', 'render_parameter_sector_player': 'rparam', 'render_parameter_map_player': 'rparam'})
OBJECT_NAMES.update({'render_view_fields_read_horizon': 'rviewfld', 'render_view_fields_read_angle': 'rviewfld', 'render_view_fields_read_y': 'rviewfld', 'render_view_fields_read_x': 'rviewfld', 'render_view_fields_read_z': 'rviewfld', 'render_view_fields_reload_y': 'rviewfld', 'render_view_fields_reload_x': 'rviewfld'})

OBJECT_NAMES.update({'viewport_common_inputs': 'vport', 'viewport_common_edges': 'vport', 'viewport_layout_compare': 'vport', 'viewport_quad_bound': 'vport', 'viewport_quad_dispatch_index': 'vport', 'viewport_grid_bound': 'vport', 'viewport_grid_geometry': 'vport', 'viewport_setview': 'vport'})

OBJECT_NAMES.update({'viewport_case_quad_zero_half_right': 'vport', 'viewport_case_column_zero_left': 'vport', 'viewport_case_quad_one_right': 'vport', 'viewport_case_upper_row_top': 'vport', 'viewport_case_quad_two_left': 'vport', 'viewport_case_quad_three_right': 'vport', 'viewport_case_grid_zero_bounds': 'vport', 'viewport_case_grid_one_bounds': 'vport', 'viewport_case_grid_one_half_right': 'vport', 'viewport_case_grid_two_bounds': 'vport', 'viewport_case_grid_three_bounds': 'vport', 'viewport_case_grid_four_bounds': 'vport', 'viewport_case_grid_five_top': 'vport', 'viewport_case_grid_five_nine_left': 'vport', 'viewport_case_second_column_half_right': 'vport', 'viewport_case_grid_six_bounds': 'vport', 'viewport_case_grid_seven_bounds': 'vport', 'viewport_case_grid_seven_eleven_left': 'vport', 'viewport_case_grid_eight_bounds': 'vport', 'viewport_case_grid_nine_bottom': 'vport', 'viewport_case_grid_ten_bottom': 'vport', 'viewport_case_grid_ten_fourteen_right': 'vport', 'viewport_case_grid_eleven_bounds': 'vport', 'viewport_case_grid_twelve_top': 'vport', 'viewport_case_grid_twelve_horizontal': 'vport', 'viewport_case_grid_thirteen_bounds': 'vport', 'viewport_case_grid_fourteen_top': 'vport', 'viewport_case_grid_fifteen_bounds': 'vport', 'viewport_case_pool_top_origin': 'vpcase', 'viewport_case_pool_quad_two_bottom': 'vpcase', 'viewport_case_pool_last_column_bottom': 'vpcase', 'viewport_case_pool_grid_twelve_bottom': 'vpcase', 'viewport_case_pool_grid_thirteen_bottom': 'vpcase', 'viewport_case_pool_grid_fourteen_bottom': 'vpcase'})

OBJECT_NAMES.update({'timed_entry_test': 'rtimed', 'timed_column_width': 'rtimed', 'timed_copy_init': 'rtimed', 'timed_copy_save_and_reload': 'rtimed', 'timed_copy_backedge': 'rtimed', 'timed_terminator_length_zero': 'rtimed', 'timed_terminator_length_test': 'rtimed', 'timed_terminate_partial': 'rtimed', 'timed_terminate_full_zero': 'rtimed', 'timed_lastline_numerator': 'rtimed', 'timed_lastline_quotient': 'rtimed', 'timed_line_sign_extend': 'rtimed', 'timed_mode_and_background': 'rtimed', 'timed_line_scale': 'rtimed', 'timed_push_buffer': 'rtimed', 'timed_line_y': 'rtimed', 'timed_line_x': 'rtimed', 'timed_line_foreground': 'rtimed', 'timed_draw_and_live_length': 'rtimed', 'timed_line_backedge': 'rtimed', 'timed_deadline_test': 'rtimed', 'timed_deadline_clear': 'rtimed'})
OBJECT_NAMES.update({'world_split_next': 'rworld', 'world_split_predicate': 'rworld', 'world_tile_enable': 'rworld', 'world_cache_lock_write': 'rworld', 'world_allocate_and_tilt_test': 'rworld', 'world_setviewtotile_and_band_test': 'rworld', 'world_pre_overlay_gate': 'rworld', 'world_pre_overlay_left': 'rworld', 'world_pre_overlay_right': 'rworld', 'world_pre_overlay_range': 'rworld', 'world_pre_overlay_tilt': 'rworld', 'world_pre_overlay_center': 'rworld', 'world_room_sector': 'rworld', 'world_room_call': 'rworld', 'world_sprite_and_restore_gate': 'rworld', 'world_restore_and_clip_bottom': 'rworld', 'world_restore_push_bottom': 'rworld', 'world_restore_clip_right': 'rworld', 'world_restore_push_right': 'rworld', 'world_restore_clip_top': 'rworld', 'world_restore_push_top': 'rworld', 'world_restore_clip_left': 'rworld', 'world_restore_push_left': 'rworld', 'world_restore_blit_angle': 'rworld', 'world_restore_blit_and_unlock': 'rworld', 'world_post_overlay_gate': 'rworld', 'world_post_overlay_left': 'rworld', 'world_post_overlay_right': 'rworld', 'world_post_overlay_range': 'rworld', 'world_post_overlay_tilt': 'rworld', 'world_post_overlay_center': 'rworld', 'world_overlay_clip_bottom': 'rworld', 'world_overlay_clip_right': 'rworld', 'world_overlay_clip_top': 'rworld', 'world_overlay_listener': 'rworld', 'world_overlay_sector_and_left': 'rworld', 'world_overlay_sector_offset': 'rworld', 'world_overlay_sector_stride': 'rworld', 'world_overlay_floor_shade': 'rworld', 'world_overlay_x_and_draw': 'rworld'})
OBJECT_NAMES.update({'selection_mode_test': 'rselect', 'selection_count_test': 'rselect', 'selection_network_test': 'rselect', 'selection_clear_loop': 'rselect', 'selection_focus_xy': 'rselect', 'selection_focus_rounds': 'rselect', 'selection_score_minimum': 'rselect', 'selection_score_first_player': 'rselect', 'selection_score_visible_test': 'rselect', 'selection_score_displacements': 'rselect', 'selection_score_weight_and_motion': 'rselect', 'selection_score_next_test': 'rselect', 'selection_age_loop': 'rselect', 'selection_winner_age_reset': 'rselect', 'selection_winner_mark_view': 'rselect', 'selection_all_set_flag': 'rselect', 'selection_all_first': 'rselect', 'selection_all_next': 'rselect', 'selection_split_first': 'rselect', 'selection_view_visible_test': 'rselect'})
OBJECT_NAMES.update({'camera_angle_current': 'rangle', 'camera_angle_delta': 'rangle', 'camera_angle_previous_word': 'rangle', 'camera_mode_clear': 'rangle', 'camera_mode_read': 'rangle', 'camera_angle_store': 'rangle', 'camera_angle_sum_value': 'rangsum'})
OBJECT_NAMES.update({'camera_x_inputs': 'rcamera', 'camera_x_y_stage': 'rcamera', 'camera_y_prior': 'rcamera', 'camera_y_z_stage': 'rcamera', 'camera_y_store': 'rcamera', 'camera_z_horizon': 'rcamera', 'camera_horizon_zoom': 'rcamera', 'camera_zoom_finish': 'rcamera', 'camera_prior_z_read': 'rcamfld', 'camera_z_delta_value': 'rcamfld'})
OBJECT_NAMES.update({'clamp_temporary': 'rsetup', 'clamp_upper_cmp': 'rsetup', 'clamp_upper_value': 'rsetup', 'clamp_lower_value': 'rsetup', 'fraction_store': 'rsetup', 'interpolation_callbacks': 'rsetup'})
OBJECT_NAMES.update({'render_ripple_request': 'rmid', 'render_listener_format': 'rmid', 'render_listener_length_scale': 'rmid', 'render_listener_screen_half': 'rmid', 'render_listener_draw': 'rmid'})
OBJECT_NAMES.update({'render_gameplay_finish_body':'rfinish'})
OBJECT_NAMES.update({'close_hit_active': 'closehit', 'close_hit_start': 'closehit', 'close_hit_sound_sample': 'closehit', 'close_hit_sound_arguments': 'closehit', 'close_hit_sound_frame': 'closehit', 'close_hit_clip_tile': 'closehit', 'close_hit_draw_angle': 'closehit', 'close_hit_draw_tile': 'closehit', 'close_hit_draw_y': 'closehit', 'close_hit_draw_elapsed': 'closehit', 'close_hit_advance_frame': 'closehit', 'close_hit_clear': 'closehit'})

OBJECT_NAMES.update({'world_pre_overlay_clip_height': 'rclip', 'world_pre_overlay_clip_write_left': 'rclip', 'world_pre_overlay_clip_center_row': 'rclip', 'world_pre_overlay_clip_write_row': 'rclip', 'world_pre_overlay_clip_first_counter': 'rclip', 'world_pre_overlay_clip_read_row': 'rclip', 'world_pre_overlay_clip_signed_edges': 'rclip', 'world_pre_overlay_clip_pick_edge': 'rclip', 'world_pre_overlay_clip_read_left': 'rclip', 'world_pre_overlay_clip_advance': 'rclip', 'world_pre_overlay_clip_width': 'rclip', 'world_post_overlay_clip_limit': 'rclip', 'world_post_overlay_clip_write_limit': 'rclip', 'world_post_overlay_clip_write_left': 'rclip', 'world_post_overlay_clip_read_limit': 'rclip', 'world_post_overlay_clip_enter_test': 'rclip', 'world_post_overlay_clip_read_left': 'rclip', 'world_post_overlay_clip_advance': 'rclip', 'world_post_overlay_clip_width_and_branch': 'rclip', 'weapon_overlay_enabled': 'rweapon', 'weapon_overlay_x': 'rweapon', 'weapon_overlay_listener': 'rweapon', 'weapon_overlay_input': 'rweapon', 'weapon_overlay_sector_stride': 'rweapon', 'weapon_overlay_movement': 'rweapon', 'weapon_overlay_shade_and_tile': 'rweapon', 'weapon_overlay_call': 'rweapon'})

OBJECT_NAMES.update({'world_pre_overlay_clip_height': 'rclip', 'world_pre_overlay_clip_write_left': 'rclip', 'world_pre_overlay_clip_center_row': 'rclip', 'world_pre_overlay_clip_write_row': 'rclip', 'world_pre_overlay_clip_first_counter': 'rclip', 'world_pre_overlay_clip_read_row': 'rclip', 'world_pre_overlay_clip_signed_edges': 'rclip', 'world_pre_overlay_clip_pick_edge': 'rclip', 'world_pre_overlay_clip_read_left': 'rclip', 'world_pre_overlay_clip_advance': 'rclip', 'world_pre_overlay_clip_store': 'rclip', 'world_pre_overlay_clip_width': 'rclip', 'world_post_overlay_clip_limit': 'rclip', 'world_post_overlay_clip_write_limit': 'rclip', 'world_post_overlay_clip_write_left': 'rclip', 'world_post_overlay_clip_read_limit': 'rclip', 'world_post_overlay_clip_enter_test': 'rclip', 'world_post_overlay_clip_read_left': 'rclip', 'world_post_overlay_clip_advance': 'rclip', 'world_post_overlay_clip_store': 'rclip', 'world_post_overlay_clip_width_and_branch': 'rclip', 'render_view_fields_read_horizon': 'rviewfld', 'render_view_fields_read_angle': 'rviewfld', 'render_view_fields_read_y': 'rviewfld', 'render_view_fields_read_x': 'rviewfld', 'render_view_fields_read_z': 'rviewfld', 'render_view_fields_reload_y': 'rviewfld', 'render_view_fields_reload_x': 'rviewfld', 'render_view_fields_world_horizon': 'rviewfld', 'render_view_fields_world_angle': 'rviewfld', 'render_view_fields_world_y': 'rviewfld', 'render_view_fields_world_x': 'rviewfld', 'render_view_fields_world_reload_y': 'rviewfld', 'render_view_fields_world_reload_x': 'rviewfld', 'render_view_fields_map_zoom': 'rviewfld', 'render_view_fields_map_angle_before': 'rviewfld', 'render_view_fields_map_y_before': 'rviewfld', 'render_view_fields_map_x_before': 'rviewfld', 'render_view_fields_map_angle_overlay': 'rviewfld', 'render_view_fields_map_y_overlay': 'rviewfld', 'render_view_fields_map_x_overlay': 'rviewfld', 'listener_rank_player_count': 'rlisten', 'listener_rank_guard': 'rlisten', 'listener_rank_traversal': 'rlisten', 'sector_visibility_lookup': 'rsector', 'sector_visibility_reread': 'rsector', 'sector_visibility_bit': 'rsector', 'sector_visibility_count': 'rsector', 'sector_visibility_finalize': 'rsector'})

OBJECT_NAMES['sector_visibility_widen_byte']='rsector'

OBJECT_NAMES.update({'listener_rank_player_count_exit': 'rlfinish', 'listener_rank_local_player_exit': 'rlfinish'})

OBJECT_NAMES.update({'tile_view_retained_prefix':'viewtile',
                     'tile_view_native_modes':'tvmodes',
                     'tile_view_retained_suffix':'viewtile'})

from bind_held_buttons import SECTIONS as _held_button_sections
OBJECT_NAMES.update({name:'heldbtn' for name,_,_,_ in _held_button_sections})
from bind_mouse_held_sprite import SECTIONS as _held_sections
OBJECT_NAMES.update({name:'heldspr' for name,_,_,_ in _held_sections})
OBJECT_NAMES['held_sprite_retained_297'] = 'heldzrg'
GROUPS['heldzrg'] = (47, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['heldzrg'] = (('held_sprite_zrange_index_', 0),)
OBJECT_NAMES['nextpage_clock_tail'] = 'nptail'
GROUPS['nptail'] = (59, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['nptail'] = (('nextpage_clock_tail_', 0),)
OBJECT_NAMES['nextpage_frame_tail'] = 'nptfrm'
GROUPS['nptfrm'] = (26, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['nptfrm'] = (('nextpage_frame_tail_', 0),)
OBJECT_NAMES.update({
    'nextpage_redblue_shift_': 'nprb',
    'nextpage_redblue_store_': 'nprb',
    'nextpage_redblue_advance_': 'nprb',
})
GROUPS['nprb'] = (23, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['nprb'] = (
    ('nextpage_redblue_load_', 0),
    ('nextpage_redblue_shift_', 4),
    ('nextpage_redblue_add_', 8),
    ('nextpage_redblue_store_', 12),
    ('nextpage_redblue_advance_', 19),
)
OBJECT_NAMES.update({name: 'vidscan' for name in (
    'initialize_video_scanline_loop_', 'initialize_video_scanline_zero_',
    'initialize_video_scanline_pitch_', 'initialize_video_scanline_last_',
    'initialize_video_page_one_', 'initialize_video_page_chain_',
    'initialize_video_page_store_', 'initialize_video_page_update_',
    'initialize_video_clamp_pages_', 'initialize_video_stereo_pages_',
    'initialize_video_view_setup_', 'initialize_video_picking_center_', 'initialize_video_mode_number_')})
GROUPS['vidscan'] = (210, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['vidscan'] = (
    ('initialize_video_scanline_loop_', 0), ('initialize_video_scanline_zero_', 18),
    ('initialize_video_scanline_pitch_', 21), ('initialize_video_scanline_last_', 28),
    ('initialize_video_page_one_', 35), ('initialize_video_page_chain_', 41),
    ('initialize_video_page_store_', 48), ('initialize_video_page_update_', 54),
    ('initialize_video_clamp_pages_', 68), ('initialize_video_stereo_pages_', 100),
    ('initialize_video_view_setup_', 122), ('initialize_video_picking_center_', 169),
    ('initialize_video_mode_number_', 200))
OBJECT_NAMES['held_sprite_snapshot_']='heldsnap'
OBJECT_NAMES['load_numbered_board_'] = 'numboard'
GROUPS['numboard'] = (935, ('load_numbered_board_',))
# These standalone C checks retain their private RET. Neither adds CODE coverage.
for _unit, _size, _public in (('numslot', 169, 'numbered_slot_'), ('ntagadd', 25, 'append_numbered_tag_')):
    GROUPS[_unit] = (_size, ())
    COMPILER_GROUP_PUBLIC_LAYOUTS[_unit] = ((_public, 0),)
OBJECT_NAMES.update({name:'nanonly' for name in ('compare_nan_left_save_','compare_nan_left_gate_','compare_nan_right_exp_','compare_nan_right_gate_','compare_nan_right_payload_')})
OBJECT_NAMES['sequence_start_before_move'] = 'startseq'
OBJECT_NAMES['sequence_start_move_and_finish'] = 'startseq'
GROUPS['startseq'] = (1017, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['startseq'] = (('start_sequence_', 0),)

OBJECT_NAMES.update({
    'allocate_video_dos_copy_far_call_': 'allocvid',
    'load_video_dos_segment_': 'allocvid',
    'get_vesa_mode_info_': 'allocvid',
    'copy_vesa_mode_list_': 'vesainit',
    'setup_software_framebuffer_': 'vesainit',
    'map_video_memory_': 'mapvido',
})


_VLINEASM4_PATCH_NAMES = (
    'vlineasm4_vinc_pair_0_', 'vlineasm4_vinc_pair_1_',
    'vlineasm4_bufplce_pair_0_', 'vlineasm4_bufplce_pair_1_',
    'vlineasm4_palookup_pair_0_', 'vlineasm4_palookup_pair_1_',
)
_MVLINEASM4_PATCH_NAMES = (
    'mvlineasm4_bufplce_pair_0_', 'mvlineasm4_bufplce_pair_1_',
    'mvlineasm4_palookup_pair_0_', 'mvlineasm4_palookup_pair_1_',
)
_raspatch_original_setup = RASTER_SETUP
_raspatch_layout = []
_raspatch_offset = 0
for _symbol in _raspatch_original_setup:
    _raspatch_layout.append((_symbol, _raspatch_offset))
    _raspatch_offset += LEAVES[_symbol][1]
if _raspatch_offset != 504:
    raise ValueError('Unexpected original raster setup group size')
for _symbol in _VLINEASM4_PATCH_NAMES:
    _raspatch_layout.append((_symbol, _raspatch_offset))
    _raspatch_offset += 23
for _symbol in _MVLINEASM4_PATCH_NAMES:
    _raspatch_layout.append((_symbol, _raspatch_offset))
    _raspatch_offset += 23
RASTER_SETUP = _raspatch_original_setup + _VLINEASM4_PATCH_NAMES + _MVLINEASM4_PATCH_NAMES
GROUPS['raspatch'] = (_raspatch_offset, RASTER_SETUP)
COMPILER_GROUP_PUBLIC_LAYOUTS['raspatch'] = tuple(_raspatch_layout)
OBJECT_NAMES.update(dict.fromkeys(_VLINEASM4_PATCH_NAMES + _MVLINEASM4_PATCH_NAMES, 'raspatch'))
OBJECT_NAMES.update(dict.fromkeys((
    'hline_x_bits_stores_', 'hline_dimension_stores_', 'hline_mask_stores_',
    'masked_hline_setup_stores_', 'translucent_hline_setup_stores_'), 'hldim'))
GROUPS['hldim'] = (288, ('hline_x_bits_stores_', 'hline_dimension_stores_',
                         'hline_mask_stores_', 'masked_hline_setup_stores_',
                         'translucent_hline_setup_stores_'))
COMPILER_GROUP_PUBLIC_LAYOUTS['hldim'] = (
    ('hline_x_bits_stores_', 0),
    ('hline_dimension_stores_', 16),
    ('hline_mask_stores_', 121),
    ('masked_hline_setup_stores_', 146),
    ('translucent_hline_setup_stores_', 222),
)



FPU_ADDRESS_SYMBOLS = (
    'address_eax_disp8_',
    'address_ecx_disp8_',
    'address_edx_disp8_',
    'address_ebx_disp8_',
    'address_esi_disp8_',
    'address_edi_disp8_',
    'address_eax_disp32_',
    'address_ecx_disp32_',
    'address_edx_disp32_',
    'address_ebx_disp32_',
    'address_esi_disp32_',
    'address_edi_disp32_',
    'address_eax_',
    'address_ecx_',
    'address_edx_',
    'address_ebx_',
    'address_esi_',
    'address_edi_',
    'address_esp_',
    'address_esp_disp8_',
    'address_ebp_disp8_',
)
OBJECT_NAMES.update(dict.fromkeys(FPU_ADDRESS_SYMBOLS, 'fpuaddr'))
GROUPS['fpuaddr'] = (166, FPU_ADDRESS_SYMBOLS)
OBJECT_NAMES['address_esp_disp32_'] = 'fpu32esp'
GROUPS['fpu32esp'] = (11, ('address_esp_disp32_',))
COMPILER_GROUP_PUBLIC_LAYOUTS['fpu32esp'] = (('address_esp_disp32_', 0),)
OBJECT_NAMES['address_ebp_disp32_'] = 'fpu32ebp'
GROUPS['fpu32ebp'] = (11, ('address_ebp_disp32_',))
COMPILER_GROUP_PUBLIC_LAYOUTS['fpu32ebp'] = (('address_ebp_disp32_', 0),)
COMPILER_GROUP_PUBLIC_LAYOUTS['fpuaddr'] = (
    ('address_eax_disp8_', 0),
    ('address_ecx_disp8_', 8),
    ('address_edx_disp8_', 16),
    ('address_ebx_disp8_', 24),
    ('address_esi_disp8_', 32),
    ('address_edi_disp8_', 40),
    ('address_eax_disp32_', 48),
    ('address_ecx_disp32_', 57),
    ('address_edx_disp32_', 66),
    ('address_ebx_disp32_', 75),
    ('address_esi_disp32_', 84),
    ('address_edi_disp32_', 93),
    ('address_eax_', 102),
    ('address_ecx_', 108),
    ('address_edx_', 114),
    ('address_ebx_', 120),
    ('address_esi_', 126),
    ('address_edi_', 132),
    ('address_esp_', 138),
    ('address_esp_disp8_', 146),
    ('address_ebp_disp8_', 156),
)


OBJECT_NAMES['setuphlineasm4_'] = 'hset'
GROUPS['hset'] = (50, ('setuphlineasm4_',))
COMPILER_GROUP_PUBLIC_LAYOUTS['hset'] = (('setuphlineasm4_', 0),)

OBJECT_NAMES['board_actor_disable_z_offset_store_'] = 'actdisab'
OBJECT_NAMES['board_actor_clobber_actor103_x_'] = 'actclob'
OBJECT_NAMES['board_actor_clobber_initialization_actor105_modes_'] = 'actclob'

OBJECT_NAMES['mspritevline_pixel_stride_'] = 'msprpix'
OBJECT_NAMES['spritevline_pixel_stride_'] = 'sprpix'
OBJECT_NAMES['movement_reject_tag_store_'] = 'movrej'
OBJECT_NAMES['movement_read_sprite_sector_'] = 'movsec'
OBJECT_NAMES['movement_sign_extend_short_'] = 'movcwde'
OBJECT_NAMES['movement_compare_sector_registers_'] = 'movcmp'
OBJECT_NAMES['capture_pixel_setup_'] = 'capset'
OBJECT_NAMES['capture_pixel_mode_load_'] = 'capset'
OBJECT_NAMES['capture_pixel_loop_init_'] = 'capset'
OBJECT_NAMES['capture_legacy_geometry_'] = 'capgeom'
OBJECT_NAMES['capture_display_dimensions_'] = 'capdim'
OBJECT_NAMES['capture_scale_coordinate_'] = 'capscale'
OBJECT_NAMES['capture_vga_palette_byte_'] = 'capvga'
OBJECT_NAMES['capture_vga_palette_start_'] = 'capvgas'
OBJECT_NAMES['capture_vga_palette_next_'] = 'capvgan'
OBJECT_NAMES['capture_flush_complete_0_'] = 'capdone'
OBJECT_NAMES['capture_flush_complete_1_'] = 'capdone'
OBJECT_NAMES['capture_flush_complete_2_'] = 'capdone'
OBJECT_NAMES['capture_flush_complete_3_'] = 'capdone'
OBJECT_NAMES['capture_flush_complete_4_'] = 'capdone'
OBJECT_NAMES['graphics_cursor_step_0_'] = 'gfxbyte'
OBJECT_NAMES['graphics_cursor_step_1_'] = 'gfxbyte'
OBJECT_NAMES['graphics_cursor_step_2_'] = 'gfxbyte'
OBJECT_NAMES['graphics_cursor_step_3_'] = 'gfxbyte'
OBJECT_NAMES['graphics_cursor_step_4_'] = 'gfxbyte'
OBJECT_NAMES['graphics_cursor_step_5_'] = 'gfxbyte'
OBJECT_NAMES['clippoly_successor_load_'] = 'clpstfr'
OBJECT_NAMES['clippoly_successor_store_'] = 'clpstfr'

import actor_profile_sounds as _sounds
for _symbol, _, _, _unit in _sounds.placements():
    OBJECT_NAMES[_symbol] = _unit
for _unit, (_size, _layout) in _sounds.LAYOUT.items():
    GROUPS[_unit] = (_size, ())
    COMPILER_GROUP_PUBLIC_LAYOUTS[_unit] = _layout

import actor_action_distances as _distances
for _symbol, _, _, _, _unit in _distances.placements():
    OBJECT_NAMES[_symbol] = _unit
for _unit, (_size, _layout) in _distances.LAYOUT.items():
    GROUPS[_unit] = (_size, ())
    COMPILER_GROUP_PUBLIC_LAYOUTS[_unit] = _layout

import actor_response as _response
for _symbol, _, _size, _public, _unit in _response.placements():
    OBJECT_NAMES[_symbol] = _unit
    GROUPS[_unit] = (_size + 10, ())
    COMPILER_GROUP_PUBLIC_LAYOUTS[_unit] = ((_public, 0),)

import actor_sound_state as _post
for _symbol, _, _, _ in _post.placements():
    OBJECT_NAMES[_symbol] = 'sndstate'
GROUPS['sndstate'] = (379, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['sndstate'] = tuple(
    (public, context[0]) for public, context in _post.CONTEXTS.items())

import actor_visibility as _visibility
for _symbol, _, _, _path, _ in _visibility.placements():
    OBJECT_NAMES[_symbol] = f'avis{_path}'
for _path, _public in enumerate(_visibility.PUBLICS):
    GROUPS[f'avis{_path}'] = (_visibility.EXTENTS[_path], ())
    COMPILER_GROUP_PUBLIC_LAYOUTS[f'avis{_path}'] = ((_public, 0),)

import actor_goal as _goal
for _symbol, _, _, _path, _ in _goal.placements():
    OBJECT_NAMES[_symbol] = f'agoal{_path}'
for _path, _public in enumerate(_goal.PUBLICS):
    GROUPS[f'agoal{_path}'] = (_goal.EXTENTS[_path], ())
    COMPILER_GROUP_PUBLIC_LAYOUTS[f'agoal{_path}'] = ((_public, 0),)

import actor_profile_one as _actor_one
import actor_profile_one_sidestep as _actor_sidestep
for _symbol, *_ in _actor_one.placements():
    OBJECT_NAMES[_symbol] = 'act1m1'
OBJECT_NAMES[_actor_sidestep.SYMBOL] = 'act1sid'
GROUPS['act1m1'] = (_actor_one.COMPILED_SIZE, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['act1m1'] = ((_actor_one.PUBLIC, 0),)

import actor_profile_one_ranged as _one_ranged
import actor_profile_two_ranged as _two_ranged
import actor_profile_two_movement as _movement
import board_loader as _destination
import board_setup as _setup
import moving_sprite_motion as _physics
import actor_projectile as _shot
import player_projectile as _player_shot
for _ranged in (_one_ranged, _two_ranged, _movement, _destination, _setup, _physics, _shot, _player_shot):
    _prefix = _ranged.SIZE if hasattr(_ranged, 'PREFIXES') else 0
    for _unit, (_public, _size, _) in _ranged.PUBLICS.items():
        GROUPS[_unit] = (_prefix + _size, ())
        COMPILER_GROUP_PUBLIC_LAYOUTS[_unit] = ((_public, _prefix),)
    for _symbol, _unit, *_ in _ranged.placements():
        OBJECT_NAMES[_symbol] = _unit

import sector_activation as _activation
import inventory_panel_epilogue as _inventory_epilogue
OBJECT_NAMES[_inventory_epilogue.SYMBOL] = _inventory_epilogue.OBJECT
for _unit, (_public, _size, _) in _activation.PUBLICS.items():
    GROUPS[_unit] = (_size, ())
    COMPILER_GROUP_PUBLIC_LAYOUTS[_unit] = ((_public, 0),)
for _symbol, _unit, *_ in _activation.placements():
    OBJECT_NAMES[_symbol] = _unit


OBJECT_NAMES.update(dict.fromkeys(('scroll_height_size_', 'scroll_width_size_', 'scroll_scale_count_', 'scroll_graphics_y_bounds_', 'scroll_graphics_x_bounds_', 'scroll_clear_bounds_', 'scroll_move_bounds_', 'scroll_text_move_bounds_', 'scroll_clear_text_top_', 'scroll_clear_text_bottom_'), 'txtscrl'))
OBJECT_NAMES['prepare_text_row_addresses_'] = 'txtscrl'
OBJECT_NAMES['prepare_text_row_copy_'] = 'txtscrl'
OBJECT_NAMES['scale_text_row_stride_'] = 'txtscrl'
OBJECT_NAMES.update(dict.fromkeys(('load_text_row_copy_', 'advance_text_row_copy_'), 'txtscrl'))
OBJECT_NAMES.update(dict.fromkeys(('scroll_window_save_registers_', 'scroll_window_restore_registers_'), 'txtscrl'))
OBJECT_NAMES.update(dict.fromkeys(('scroll_window_direction_', 'scroll_window_graphics_test_'), 'txtscrl'))
GROUPS['txtscrl'] = (921, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['txtscrl'] = (
    ('scroll_height_size_', 0), ('scroll_width_size_', 19), ('scroll_scale_count_', 36),
    ('scroll_graphics_y_bounds_', 39), ('scroll_graphics_x_bounds_', 68),
    ('scroll_clear_bounds_', 103), ('scroll_move_bounds_', 154), ('scroll_text_move_bounds_', 223),
    ('scroll_clear_text_top_', 316), ('scroll_clear_text_bottom_', 354), ('prepare_text_row_addresses_', 385), ('prepare_text_row_copy_', 436), ('scale_text_row_stride_', 460), ('load_text_row_copy_', 474), ('advance_text_row_copy_', 486), ('scroll_text_window_', 500))


OBJECT_NAMES.update(dict.fromkeys(('newline_column_', 'text_newline_', 'text_wrap_cursor_', 'text_draw_single_', 'text_carriage_return_', 'text_update_bios_cursor_', 'text_pair_fits_', 'finish_text_cursor_update_'), 'txtout'))
OBJECT_NAMES['select_text_cell_buffer_'] = 'txtout'
OBJECT_NAMES['select_text_row_buffer_'] = 'txtout'
OBJECT_NAMES.update(dict.fromkeys(('select_small_bitmap_glyph_', 'select_tall_bitmap_glyph_', 'load_bitmap_pixel_height_', 'load_bitmap_text_rows_', 'divide_bitmap_text_height_'), 'txtout'))
OBJECT_NAMES.update(dict.fromkeys(('prepare_bitmap_glyph_coordinates_', 'center_bitmap_glyph_coordinates_'), 'txtout'))
GROUPS['txtout'] = (470, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['txtout'] = (('newline_column_', 0), ('text_newline_', 12), ('text_wrap_cursor_', 53), ('text_draw_single_', 142), ('text_carriage_return_', 171), ('text_update_bios_cursor_', 182), ('text_pair_fits_', 226), ('finish_text_cursor_update_', 252), ('select_text_cell_buffer_', 265), ('select_text_row_buffer_', 301), ('select_bitmap_glyph_', 337), ('measure_bitmap_text_height_', 394), ('prepare_bitmap_glyph_position_', 417))

# The resize stage reuses the first two bytes of the preceding C span.
# Validate the full compiler public layout independently of credited slices.
COMPILER_GROUP_PUBLIC_LAYOUTS['heapgrow'] = tuple(
    (symbol, sum(LEAVES[s][1] for s in NEAR_HEAP_GROWTH[:i]))
    for i, symbol in enumerate(NEAR_HEAP_GROWTH)) + (('initialize_new_heap_region_', 286), ('is_contiguous_heap_region_', 309),)

OBJECT_NAMES.update(dict.fromkeys(('new_heap_request_load_', 'new_heap_link_', 'heap_region_test_', 'heap_region_compare_'), 'heapgrow'))
OBJECT_NAMES['sopen_default_mode_'] = 'openflag'
OBJECT_NAMES['read_mode_error_'] = 'iomode'
OBJECT_NAMES.update(dict.fromkeys(('heap_region_limit_', 'heap_region_rover_', 'heap_region_head_', 'try_near_heap_region_', 'finish_heap_search_', 'align_heap_request_lea_', 'clear_heap_search_state_', 'heap_request_guard_', 'heap_request_zero_'), 'heapall'))
OBJECT_NAMES.update(dict.fromkeys(('read_text_eof_check_', 'read_text_cr_check_', 'read_eof_cursor_', 'read_eof_distance_', 'read_eof_origin_', 'read_eof_seek_', 'skip_dos_path_spaces_', 'open_mode_mask_', 'open_mode_share_', 'open_file_path_', 'open_file_sentinel_', 'open_file_service_', 'open_file_test_', 'open_file_clear_', 'open_access_test_', 'open_handle_test_', 'open_terminal_check_', 'reject_existing_dos_file_', 'truncate_handle_', 'truncate_count_', 'truncate_service_', 'truncate_interrupt_', 'create_path_', 'create_attribute_', 'create_service_', 'create_interrupt_', 'translate_read_dos_error_', 'prepare_dos_creation_attributes_', 'created_close_service_', 'reopen_path_', 'reopen_service_', 'truncate_close_service_', 'created_handle_clear_', 'derive_dos_handle_flags_', 'access_mode_readwrite_', 'access_mode_read_', 'access_mode_write_', 'access_mode_copy_', 'access_mode_text_', 'translation_test_', 'translation_copy_', 'read_binary_service_', 'read_text_service_', 'translate_text_error_word_'), 'iomode'))
COMPILER_GROUP_PUBLIC_LAYOUTS['iomode'] = tuple((s, sum(LEAVES[p][1] for p in DOS_DESCRIPTOR_MODES[:i])) for i, s in enumerate(DOS_DESCRIPTOR_MODES)) + (('classify_read_text_byte_', 383), ('rewind_read_text_eof_', 410), ('skip_dos_path_spaces_', 428), ('combine_dos_open_mode_', 436), ('open_existing_dos_file_', 443), ('select_open_dos_handle_', 458), ('check_existing_dos_handle_', 467), ('reject_existing_dos_file_', 498), ('truncate_open_dos_file_', 523), ('create_open_dos_file_', 535), ('translate_read_dos_error_', 551), ('prepare_dos_creation_attributes_', 561), ('derive_dos_handle_flags_', 587), ('apply_dos_access_mode_', 605), ('select_dos_translation_', 632), ('read_dos_buffer_', 658), ('translate_text_dos_error_', 668))
GROUPS['dwrite'] = (124, ())
OBJECT_NAMES.update(dict.fromkeys(('write_append_seek_', 'write_chunk_flush_', 'write_full_flush_', 'write_tail_flush_'), 'dwrite'))
OBJECT_NAMES.update(dict.fromkeys(('write_binary_partial_error_', 'write_cr_partial_error_',
                                   'write_tail_partial_error_', 'write_seek_result_test_',
                                   'write_binary_result_test_', 'write_cr_result_test_',
                                   'write_full_result_test_', 'write_tail_result_test_'), 'dwrite'))
COMPILER_GROUP_PUBLIC_LAYOUTS['dwrite'] = (('write_stream_descriptor_', 0),)

COMPILER_GROUP_PUBLIC_LAYOUTS['strmore'] = (
    ('strncpy_', 0), ('format_integer_', 37), ('strncmp_', 64), ('strcat_', 105), ('copy_string_pair_', 152))

# The scan estimate uses two slices of one compiler public.
from heap_field_placements import ORIGINAL_SIZES as HEAP_FIELD_ORIGINAL_SIZES
COMPILER_GROUP_PUBLIC_LAYOUTS['heapall'] = tuple(
    (symbol, sum(HEAP_FIELD_ORIGINAL_SIZES.get(s, 21 if s == 'round_allocation_size_' else LEAVES[s][1])
                 for s in NEAR_HEAP_ALLOCATE[:i]))
    for i, symbol in enumerate(NEAR_HEAP_ALLOCATE[:-10])
) + (('estimate_heap_scan_', 427), ('select_free_list_cursor_', 443), ('scan_free_list_cursor_', 453), ('merge_next_free_block_', 476), ('inspect_released_block_', 507), ('scan_physical_free_blocks_', 532), ('find_free_insert_position_', 556), ('update_largest_heap_free_', 594), ('select_minimum_heap_size_', 615), ('select_near_heap_region_', 627), ('try_near_heap_region_', 661), ('finish_heap_search_', 688), ('align_heap_request_', 698), ('clear_heap_search_state_', 704), ('validate_heap_request_', 708),)


OBJECT_NAMES.update(dict.fromkeys(('text_row_default_guard_', 'text_row_monitor_default_', 'text_row_unsupported_', 'graphics_rows_unsupported_', 'graphics_rows_bios_reset_', 'graphics_rows_ega_setup_', 'graphics_rows_font_apply_', 'graphics_rows_mode_guard_', 'graphics_rows_saved_registers_'), 'stdrows'))
OBJECT_NAMES.update(dict.fromkeys(('graphics_rows_14_scanline_font_', 'graphics_rows_16_scanline_font_'), 'stdrows'))
OBJECT_NAMES.update(dict.fromkeys(('text_rows_default_50_', 'text_rows_vga_font_service_', 'text_rows_return_and_compare_', 'text_rows_other_font_service_'), 'stdrows'))
OBJECT_NAMES.update(dict.fromkeys(('text_rows_saved_registers_', 'text_rows_early_return_', 'text_rows_vga_28_check_', 'text_rows_50_check_', 'text_rows_final_return_', 'graphics_rows_font_register_'), 'stdrows'))
COMPILER_GROUP_PUBLIC_LAYOUTS['stdrows'] = (
    ('set_standard_text_rows_', 0), ('configure_ega_text_font_', 91),
    ('set_text_rows_', 240), ('initialize_text_pages_', 470),
    ('read_graphics_mode_state_', 585), ('initialize_graphics_once_', 881),
    ('set_bios_cursor_visible_', 1018), ('hide_graphics_cursor_', 1055),
    ('apply_graphics_mode_state_', 1160), ('set_and_query_bios_mode_', 1273),
    ('detect_display_adapters_', 1392), ('detect_legacy_display_adapters_', 1603),
    ('program_hercules_graphics_', 1833), ('clear_text_region_', 2003),
    ('select_text_row_font_', 2182), ('select_graphics_text_rows_', 2516), ('validate_graphics_text_mode_', 2743),
)

from verify_c_leaf import GRAPHICS_CLIP_LINE_SPANS
GROUPS['gfxclip'] = (1413, GRAPHICS_CLIP_HELPERS)
COMPILER_GROUP_PUBLIC_LAYOUTS['gfxclip'] = tuple(
    (symbol, sum(LEAVES[s][1] for s in GRAPHICS_CLIP_HELPERS[:i]))
    for i, symbol in enumerate(GRAPHICS_CLIP_HELPERS)
) + (('reconstruct_graphics_line_clip_', 1080),)
for _target, _compiler, _length in GRAPHICS_CLIP_LINE_SPANS:
    OBJECT_NAMES[f'clip_line_span_{_target:x}_'] = 'gfxclip'

OBJECT_NAMES.update(dict.fromkeys(('write_window_save_registers_',
    'write_window_load_pointer_', 'write_window_restore_registers_'), 'txtout'))
GROUPS['txtout'] = (778, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['txtout'] += (('write_text_window_', 470),)

OBJECT_NAMES.update(dict.fromkeys(('other_font_bios_services_', 'other_font_cursor_port_'), 'stdrows'))
GROUPS['stdrows'] = (3007, GROUPS['stdrows'][1])
COMPILER_GROUP_PUBLIC_LAYOUTS['stdrows'] += (('configure_other_text_font_', 2773),)

OBJECT_NAMES.update(dict.fromkeys(('banked_mode_table_', 'banked_mode_probe_',
    'banked_mode_probe_test_', 'banked_mode_translate_', 'banked_mode_extended_',
    'banked_mode_dispatch_setup_', 'banked_mode_dispatch_'), 'stdrows'))
GROUPS['stdrows'] = (3525, GROUPS['stdrows'][1])
COMPILER_GROUP_PUBLIC_LAYOUTS['stdrows'] += (('set_banked_graphics_mode_', 3031),)
GROUPS['txtrows'] = (227, ('move_text_bios_access_', 'move_text_copy_guard_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['txtrows'][1], 'txtrows'))
COMPILER_GROUP_PUBLIC_LAYOUTS['txtrows'] = (('move_text_rows_', 0),)
GROUPS['txframe'] = (233, ('move_text_rows_frame_save_', 'move_text_rows_frame_page_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['txframe'][1], 'txframe'))
COMPILER_GROUP_PUBLIC_LAYOUTS['txframe'] = (('move_text_rows_frame_', 0),)
GROUPS['nearmal'] = (191, ('near_allocate_save_registers_',) +
                     tuple(f'near_allocate_part_{i}_' for i in range(6)))
OBJECT_NAMES.update({f'near_allocate_part_{i}_': 'nearmal' for i in range(6)})
GROUPS['rtfmove'] = (148, ('far_move_part_0_', 'far_move_part_1_'))
OBJECT_NAMES.update({f'far_move_part_{i}_': 'rtfmove' for i in range(2)})
COMPILER_GROUP_PUBLIC_LAYOUTS['rtfmove'] = (('far_memmove_', 0),)
GROUPS['findgrow'] = (33, ('find_growth_region_',))
OBJECT_NAMES['find_growth_region_'] = 'findgrow'
COMPILER_GROUP_PUBLIC_LAYOUTS['findgrow'] = (('find_growth_region_', 0),)
GROUPS['dispgrow'] = (40, ('dispatch_heap_growth_',))
OBJECT_NAMES['dispatch_heap_growth_'] = 'dispgrow'
COMPILER_GROUP_PUBLIC_LAYOUTS['dispgrow'] = (('dispatch_heap_growth_', 0),)
GROUPS['limdisp'] = (25, ('check_growth_limit_',))
OBJECT_NAMES['check_growth_limit_'] = 'limdisp'
COMPILER_GROUP_PUBLIC_LAYOUTS['limdisp'] = (('check_growth_limit_', 0),)
GROUPS['seglim'] = (38, ('update_segment_limit_',))
OBJECT_NAMES['update_segment_limit_'] = 'seglim'
COMPILER_GROUP_PUBLIC_LAYOUTS['seglim'] = (('update_segment_limit_', 0),)
OBJECT_NAMES['near_allocate_save_registers_'] = 'nearmal'
COMPILER_GROUP_PUBLIC_LAYOUTS['nearmal'] = (('near_allocate_', 0),)
GROUPS['cgatwo'] = (132, ('cga_two_bit_row_shift_', 'cga_two_bit_selector_',
                        'cga_two_bit_offset_store_', 'cga_two_bit_selector_store_',
                        'cga_two_bit_base_add_', 'cga_two_bit_mask_setup_',
                        'cga_two_bit_mask_rotate_', 'cga_two_bit_mask_pack_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['cgatwo'][1], 'cgatwo'))
COMPILER_GROUP_PUBLIC_LAYOUTS['cgatwo'] = (('address_cga_two_bit_pixel_', 0),)
GROUPS['gspan'] = (171, ('graphics_span_entry_', 'graphics_span_device_', 'graphics_span_locate_',
                         'graphics_span_solid_setup_', 'graphics_span_solid_action_', 'graphics_span_origin_x_',
                         'graphics_span_abs_x_', 'graphics_span_origin_y_', 'graphics_span_abs_y_', 'graphics_span_pattern_action_', 'graphics_span_color_', 'graphics_span_load_screen_',
                         'graphics_span_draw_return_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['gspan'][1], 'gspan'))
COMPILER_GROUP_PUBLIC_LAYOUTS['gspan'] = (('draw_graphics_span_', 0),)

GROUPS['gclipwr'] = (176, ('clip_line_entry_', 'clip_line_local_', 'clip_line_call_',
                            'clip_line_pattern_guard_', 'clip_line_delta_x_', 'clip_line_delta_y_',
                            'clip_line_delta_abs_', 'clip_line_draw_args_', 'clip_line_success_',
                            'clip_line_reject_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['gclipwr'][1], 'gclipwr'))
COMPILER_GROUP_PUBLIC_LAYOUTS['gclipwr'] = (('draw_clipped_patterned_line_', 0),)

GROUPS['growmov'] = (303, ('graphics_move_rows_span_0_', 'graphics_move_rows_span_16_', 'graphics_move_rows_span_20_', 'graphics_move_rows_span_4a_', 'graphics_move_rows_span_54_', 'graphics_move_rows_span_5e_', 'graphics_move_rows_span_6e_', 'graphics_move_rows_span_98_', 'graphics_move_rows_span_ab_', 'graphics_move_rows_span_b2_', 'graphics_move_rows_span_d3_', 'graphics_move_rows_span_ef_', 'graphics_move_rows_span_108_', 'graphics_move_rows_span_121_'))
GROUPS['growmov'] = (303, GROUPS['growmov'][1] + tuple(f'graphics_move_load_{i}_' for i in range(4)))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['growmov'][1], 'growmov'))
COMPILER_GROUP_PUBLIC_LAYOUTS['growmov'] = (('move_graphics_rows_', 0),)

GROUPS['bmsel'] = (84, ('bitmap_select_replace_mask_', 'bitmap_select_replace_run_', 'bitmap_select_replace_return_', 'bitmap_select_and_mask_', 'bitmap_select_and_run_', 'bitmap_select_and_return_', 'bitmap_select_or_mask_', 'bitmap_select_or_run_', 'bitmap_select_or_return_', 'bitmap_select_xor_mask_', 'bitmap_select_xor_run_', 'bitmap_select_xor_return_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['bmsel'][1], 'bmsel'))
COMPILER_GROUP_PUBLIC_LAYOUTS['bmsel'] = (('select_bitmap_replace_', 0), ('select_bitmap_and_', 21), ('select_bitmap_or_', 42), ('select_bitmap_xor_', 63))

GROUPS['txtchr'] = (558, ('text_character_span_4_', 'text_character_span_a_', 'text_character_span_84_', 'text_character_span_b8_', 'text_character_span_10f_', 'text_character_span_119_', 'text_character_span_129_', 'text_character_span_134_', 'text_character_span_15c_', 'text_character_span_181_', 'text_character_span_18f_', 'text_character_span_19f_', 'text_character_span_1b9_', 'text_character_span_1cd_', 'text_character_span_1e1_', 'text_character_span_1f5_', 'text_character_span_204_', 'text_character_span_22a_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['txtchr'][1], 'txtchr'))
COMPILER_GROUP_PUBLIC_LAYOUTS['txtchr'] = (('draw_text_character_', 0),)

GROUPS['banksh'] = (33, ('graphics_bank_immediate_', 'graphics_bank_divide_', 'graphics_bank_shift_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['banksh'][1], 'banksh'))
COMPILER_GROUP_PUBLIC_LAYOUTS['banksh'] = (('calculate_bank_shift_', 0),)

GROUPS['vberet'] = (83, ('vbe_retry_span_0_', 'vbe_retry_span_17_',
                         'vbe_retry_span_22_', 'vbe_retry_span_26_', 'vbe_retry_span_35_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['vberet'][1], 'vberet'))
COMPILER_GROUP_PUBLIC_LAYOUTS['vberet'] = (('set_vbe_mode_retry_', 0),)

GROUPS['vberet'] = (83, GROUPS['vberet'][1] + ('graphics_legacy_bios_setup_',))
OBJECT_NAMES['graphics_legacy_bios_setup_'] = 'vberet'

GROUPS['stdrows'] = (3525, GROUPS['stdrows'][1] + ('other_font_entry_frame_',))
OBJECT_NAMES['other_font_entry_frame_'] = 'stdrows'

GROUPS['modechk'] = (50, (
    *(f'mode_check_span_{i}_' for i in range(6)),
    *(f'mode_check_{part}_{i}_' for i in range(6) for part in ('mask', 'clear')),
    *(f'mode_check_compare_{i}_' for i in (0, 1, 5)),
))
GROUPS['modechk'] = (50, GROUPS['modechk'][1] + ('graphics_probe_bios_interrupt_',))
OBJECT_NAMES['graphics_probe_bios_interrupt_'] = 'modechk'
GROUPS['modechk'] = (50, GROUPS['modechk'][1] + tuple(f'graphics_bios_setup_{i}_' for i in range(4)))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['modechk'][1], 'modechk'))
COMPILER_GROUP_PUBLIC_LAYOUTS['modechk'] = (('check_extended_mode_', 0),)

GROUPS['ovrtest'] = (21, ('adapter_override_test_', 'adapter_override_load_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['ovrtest'][1], 'ovrtest'))
COMPILER_GROUP_PUBLIC_LAYOUTS['ovrtest'] = (('probe_video_adapter_override_', 0),)

GROUPS['legbios'] = (64, tuple(f'legacy_bios_span_{i}_' for i in range(6)))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['legbios'][1], 'legbios'))
COMPILER_GROUP_PUBLIC_LAYOUTS['legbios'] = (('detect_legacy_video_bios_', 0),)

GROUPS['vgareg'] = (159, tuple(f'vga_register_span_{i}_' for i in range(15)))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['vgareg'][1], 'vgareg'))
COMPILER_GROUP_PUBLIC_LAYOUTS['vgareg'] = (('probe_vga_registers_', 0),)

GROUPS['vberet'] = (83, GROUPS['vberet'][1] + ('graphics_vbe_status_setup_',))
OBJECT_NAMES['graphics_vbe_status_setup_'] = 'vberet'
GROUPS['modechk'] = (50, GROUPS['modechk'][1] + ('graphics_legacy_mode_compare_',))
OBJECT_NAMES['graphics_legacy_mode_compare_'] = 'modechk'

# Reused slices do not occupy additional space in the compiler object.
COMPILER_GROUP_PUBLIC_LAYOUTS['heapul'] = tuple(
    (symbol, sum(LEAVES[s][1] for s in GROUPS['heapul'][1][:i]))
    for i, symbol in enumerate(GROUPS['heapul'][1])
)

# Shared port setup slices belong to the existing planar drawing object.
COMPILER_GROUP_PUBLIC_LAYOUTS['plndraw'] = (
    ('begin_planar_drawing_', 0), ('begin_interleaved_planar_drawing_', 37),
    ('end_planar_drawing_', 50), ('end_interleaved_planar_drawing_', 86),
)
_PLANAR_PORT_REUSE = tuple(f'planar_controller_port_{i}_' for i in range(3))
GROUPS['plndraw'] = (GROUPS['plndraw'][0], GROUPS['plndraw'][1] + _PLANAR_PORT_REUSE)
OBJECT_NAMES.update(dict.fromkeys(_PLANAR_PORT_REUSE, 'plndraw'))

_PACKED_READ_PARTS = tuple(f'{public}_{part}_' for public in ('read_mono_pixel', 'read_two_bit_pixel')
                           for part in ('load', 'count', 'tail'))
GROUPS['pkread'] = (30, _PACKED_READ_PARTS)
OBJECT_NAMES.update(dict.fromkeys(_PACKED_READ_PARTS, 'pkread'))
COMPILER_GROUP_PUBLIC_LAYOUTS['pkread'] = (('read_mono_pixel_', 0), ('read_two_bit_pixel_', 15))

GROUPS['blitwrap'] = (38, ('blit_two_bit_', 'blit_two_bit_with_action_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['blitwrap'][1], 'blitwrap'))
COMPILER_GROUP_PUBLIC_LAYOUTS['blitwrap'] = (('blit_two_bit_', 0), ('blit_two_bit_with_action_', 14))

for _object, _names in (
    ('iomode', ('sbrk_entry_frame_', 'dos_resize_result_0_', 'dos_resize_result_1_')),
    ('heapul', ('heap_segment_limit_reuse_',)),
    ('stdrows', ('resize_entry_frame_', 'other_font_video_segment_')),
):
    GROUPS[_object] = (GROUPS[_object][0], GROUPS[_object][1] + _names)
    OBJECT_NAMES.update(dict.fromkeys(_names, _object))

GROUPS['bitand'] = (18, ('and_byte_run_loop_c_0', 'and_byte_run_loop_c_1'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['bitand'][1], 'bitand'))
COMPILER_GROUP_PUBLIC_LAYOUTS['bitand'] = (('and_byte_run_', 0),)
GROUPS['bitor'] = (18, ('or_byte_run_loop_c_0', 'or_byte_run_loop_c_1'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['bitor'][1], 'bitor'))
COMPILER_GROUP_PUBLIC_LAYOUTS['bitor'] = (('or_byte_run_', 0),)
GROUPS['bitxor'] = (18, ('xor_byte_run_loop_c_0', 'xor_byte_run_loop_c_1'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['bitxor'][1], 'bitxor'))
COMPILER_GROUP_PUBLIC_LAYOUTS['bitxor'] = (('xor_byte_run_', 0),)

GROUPS['bitcopy'] = (27, ('replace_byte_run_copy_c_0', 'replace_byte_run_copy_c_1', 'replace_byte_run_copy_c_2', 'replace_byte_run_copy_c_3', 'replace_byte_run_copy_c_4', 'replace_byte_run_copy_c_5'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['bitcopy'][1], 'bitcopy'))
COMPILER_GROUP_PUBLIC_LAYOUTS['bitcopy'] = (('replace_byte_run_', 0),)

OBJECT_NAMES['capture_even_planes_'] = 'cape'

GROUPS['capfour'] = (25, ('capture_four_planes_part_0_', 'capture_four_planes_part_1_', 'capture_four_planes_part_2_', 'capture_four_planes_part_3_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['capfour'][1], 'capfour'))
COMPILER_GROUP_PUBLIC_LAYOUTS['capfour'] = (('capture_four_planes_', 0),)

OBJECT_NAMES['prepare_planar_capture_'] = 'capprep'
OBJECT_NAMES['capture_plane_'] = 'capplane'
OBJECT_NAMES.update({f'capture_plane_part_{i}_': 'capplane' for i in range(4)})
OBJECT_NAMES['draw_pattern_whole_'] = 'patwhole'
OBJECT_NAMES.update({f'pattern_whole_part_{i}_': 'patwhole' for i in range(6)})
OBJECT_NAMES['prepare_pattern_tail_'] = 'pattail'
OBJECT_NAMES.update({f'pattern_tail_part_{i}_': 'pattail' for i in range(5)})
OBJECT_NAMES.update({'step_cga_up_': 'cgaup', 'step_cga_up_alternate_': 'cgaup'})
OBJECT_NAMES.update({f'cga_step_{v}_{i}_': 'cgaup' for v in ('up', 'alt') for i in range(2)})
OBJECT_NAMES['prepare_planar_whole_'] = 'planwhol'
OBJECT_NAMES.update({f'planar_whole_part_{i}_': 'planwhol' for i in range(2)})
OBJECT_NAMES['finish_planar_span_'] = 'planfin'
OBJECT_NAMES.update({f'planar_finish_part_{i}_': 'planfin' for i in range(2)})
OBJECT_NAMES['capture_interleaved_planes_'] = 'capinter'
OBJECT_NAMES.update({f'capture_interleaved_part_{i}_': 'capinter' for i in range(4)})

OBJECT_NAMES['select_crtc_bank_'] = 'crtcsel'
OBJECT_NAMES.update({f'crtc_bank_part_{i}_': 'crtcsel' for i in range(3)})

OBJECT_NAMES['fill_dwords_'] = 'filldw'
OBJECT_NAMES.update({f'fill_dwords_part_{i}_': 'filldw' for i in range(18)})

OBJECT_NAMES['fill_bytes_'] = 'fillby'
OBJECT_NAMES.update({f'fill_bytes_part_{i}_': 'fillby' for i in range(8)})

OBJECT_NAMES['initialize_arguments_'] = 'initargs'
OBJECT_NAMES.update({f'init_arguments_part_{i}_': 'initargs' for i in range(14)})
OBJECT_NAMES['sbrk_'] = 'adjbrk'
OBJECT_NAMES.update({f'adjust_break_part_{i}_': 'adjbrk' for i in range(9)})

# The former heap fragments remain in the compiler context for heapgrow.
# Their physical bytes are now owned by the shared-frame checks.
GROUPS['heapgrow'] = (GROUPS['heapgrow'][0], tuple(
    s for s in GROUPS['heapgrow'][1] if s not in
    ('expand_heap_limit_calc_', 'resize_heap_growth_segment_')))
for _old_symbol in ('check_growth_limit_', 'update_segment_limit_',
                    'expand_heap_limit_calc_', 'resize_heap_growth_segment_',
                    'find_growth_region_', 'heap_region_test_', 'heap_region_compare_',
                    'extend_contiguous_heap_'):
    del LEAVES[_old_symbol]
GROUPS['heapgrow'] = (GROUPS['heapgrow'][0], tuple(
    s for s in GROUPS['heapgrow'][1] if s != 'extend_contiguous_heap_'))
for _old_group in ('limdisp', 'seglim', 'findgrow'):
    del GROUPS[_old_group]
GROUPS['regcheck'] = (137, ('heap_growth_region_checks_',))
OBJECT_NAMES['heap_growth_region_checks_'] = 'regcheck'
COMPILER_GROUP_PUBLIC_LAYOUTS['regcheck'] = (('region_checks_', 0),)
GROUPS['growchk'] = (133, ('growth_checks_',))
OBJECT_NAMES['growth_checks_'] = 'growchk'
COMPILER_GROUP_PUBLIC_LAYOUTS['growchk'] = (('growth_checks_', 0),)

GROUPS['pageprep'] = (52, ('prepare_resize_pages_',))
OBJECT_NAMES['prepare_resize_pages_'] = 'pageprep'
COMPILER_GROUP_PUBLIC_LAYOUTS['pageprep'] = (('prepare_resize_pages_', 0),)

GROUPS['reslimit'] = (14, ('publish_resize_limit_',))
OBJECT_NAMES['publish_resize_limit_'] = 'reslimit'
COMPILER_GROUP_PUBLIC_LAYOUTS['reslimit'] = (('publish_resize_limit_', 0),)

GROUPS['resfail'] = (17, ('resize_failure_',))
OBJECT_NAMES['resize_failure_'] = 'resfail'
COMPILER_GROUP_PUBLIC_LAYOUTS['resfail'] = (('resize_failure_', 0),)

# The shared translation loop replaces the independently compiled fragments.
GROUPS['iomode'] = (GROUPS['iomode'][0], tuple(
    s for s in GROUPS['iomode'][1] if s != 'copy_read_text_byte_'))
for _symbol in ('read_text_eof_check_', 'read_text_cr_check_', 'copy_read_text_byte_'):
    del LEAVES[_symbol]
GROUPS['readloop'] = (62, ('read_loop_seek_handle_', 'read_loop_eof_', 'read_loop_copy_', 'read_loop_limit_', 'read_loop_repeat_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['readloop'][1], 'readloop'))
COMPILER_GROUP_PUBLIC_LAYOUTS['readloop'] = (('translate_loop_', 0),)

GROUPS['wrcopy'] = (26, ('write_loop_advance_', 'write_loop_increment_', 'write_loop_compare_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['wrcopy'][1], 'wrcopy'))
COMPILER_GROUP_PUBLIC_LAYOUTS['wrcopy'] = (('copy_write_byte_', 0),)

GROUPS['stkbound'] = (39, ('stack_check_bounds_', 'stack_check_selector_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['stkbound'][1], 'stkbound'))
COMPILER_GROUP_PUBLIC_LAYOUTS['stkbound'] = (('check_stack_space_', 0),)

GROUPS['ovrflow'] = (18, ('stack_overflow_report_',))
OBJECT_NAMES['stack_overflow_report_'] = 'ovrflow'
COMPILER_GROUP_PUBLIC_LAYOUTS['ovrflow'] = (('report_stack_overflow_', 0),)

GROUPS['openmode'] = (114, ('open_mode_lookup_', 'open_mode_publish_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['openmode'][1], 'openmode'))
COMPILER_GROUP_PUBLIC_LAYOUTS['openmode'] = (('apply_open_mode_', 0),)

OBJECT_NAMES.update({
    'line_kernel_finish_': 'gfxlpre', 'text_rows_error_return_': 'stdrows',
    'text_rows_monitor_check_': 'stdrows', 'text_window_cursor_lookup_': 'txtout',
})

GROUPS['wrtmode'] = (36, ('write_mode_lookup_', 'write_mode_test_', 'write_mode_failure_',
                                'write_access_test_', 'write_access_error_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['wrtmode'][1], 'wrtmode'))
COMPILER_GROUP_PUBLIC_LAYOUTS['wrtmode'] = (('writable_descriptor_mode_', 0),)

GROUPS['rdmode'] = (36, ('read_mode_lookup_', 'read_mode_test_', 'read_access_test_', 'read_access_error_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['rdmode'][1], 'rdmode'))
COMPILER_GROUP_PUBLIC_LAYOUTS['rdmode'] = (('readable_descriptor_mode_', 0),)


# The narrowing helper contributes independently verified native instructions.
OBJECT_NAMES['double_float_exponent_test_'] = 'dblflt'
OBJECT_NAMES['double_float_save_ebx_'] = 'dblflt'
OBJECT_NAMES['double_float_restore_ebx_'] = 'dblflt'
OBJECT_NAMES['double_float_shift_low_'] = 'dblflt'
OBJECT_NAMES['double_float_shift_low_again_'] = 'dblflt'
OBJECT_NAMES['x87_explicit_bit_'] = 'x87class'
OBJECT_NAMES['round_single_overflow_store_'] = 'rndsst'
OBJECT_NAMES['round_single_mask_setup_'] = 'rndmodel'
OBJECT_NAMES['round_single_increment_'] = 'rndmodel'
OBJECT_NAMES['pack_single_mask_setup_'] = 'rndmodel'
OBJECT_NAMES.update(dict.fromkeys(('pack_integer_high_', 'pack_integer_negate_',
                                   'pack_integer_indefinite_'), 'pkint'))
OBJECT_NAMES.update(dict.fromkeys(('pack_single_round_add_', 'pack_single_round_overflow_'), 'pksngl'))
OBJECT_NAMES.update(dict.fromkeys(('pack_double_mask_', 'pack_double_round_add_',
    'pack_double_round_overflow_', 'pack_double_normal_limit_', 'pack_double_range_limit_',
    'pack_double_underflow_limit_', 'pack_double_special_limit_'), 'pkdbl'))
OBJECT_NAMES.update(dict.fromkeys(('round_integer_store_one_', 'round_integer_clear_low_'), 'rndint'))
OBJECT_NAMES.update(dict.fromkeys(('round_low_load_', 'round_low_clear_', 'round_low_add_',
    'round_high_load_', 'round_high_clear_', 'round_high_add_'), 'rndmore'))
OBJECT_NAMES['double_float_round_add_'] = 'dblflt'
OBJECT_NAMES['double_float_overflow_test_'] = 'dblflt'
OBJECT_NAMES['double_float_underflow_test_'] = 'dblflt'
OBJECT_NAMES.update(dict.fromkeys(('floor_save_', 'floor_save_ecx_', 'floor_save_edx_',
                                  'floor_restore_edx_', 'floor_negate_', 'floor_return_'), 'flrext'))
OBJECT_NAMES['floor_overflow_'] = 'flrext'
OBJECT_NAMES.update(dict.fromkeys(('narrow_rebase_', 'narrow_merge_high_', 'narrow_result_',
                                   'narrow_infinity_', 'narrow_merge_infinity_'), 'narfld'))
OBJECT_NAMES['write_text_buffer_size_'] = 'wrbufsz'
OBJECT_NAMES.update(dict.fromkeys(('write_align_address_', 'write_align_mask_',
                                   'write_zero_count_', 'write_zero_cursor_',
                                   'write_carriage_return_', 'write_line_feed_test_',
                                   'write_buffer_byte_store_'), 'wrbufsz'))

OBJECT_NAMES.update(dict.fromkeys(('round_double_mask_setup_', 'round_double_increment_'), 'rnddbl'))

OBJECT_NAMES['clear_extended_zero_'] = 'clrnum'

OBJECT_NAMES['set_extended_indefinite_'] = 'setindef'

OBJECT_NAMES.update(dict.fromkeys(('extended_exponent_', 'extended_high_', 'extended_low_'), 'extfld'))

from extended_field_placements import placements as extended_field_placements
OBJECT_NAMES.update({f'extended_{field}_at_{raw:x}_': 'extfld'
                     for raw, field, _ in extended_field_placements()})

from verify_c_leaf import _X87_SLOT_LOADS, _X87_SLOT_SITES, x87_slot_symbol
for _field, _public, _lo, _hi, _size, _hash in _X87_SLOT_LOADS:
    for _site, _high, _exp in _X87_SLOT_SITES:
        _raw = _site + {'low': 0, 'high': _high, 'exponent': _exp}[_field]
        OBJECT_NAMES[x87_slot_symbol(_field, _site, _raw)] = 'fpuslot'

from verify_c_leaf import _X87_SOURCE_LOADS
for _symbol, _public, _offset, _length, _size, _hash in _X87_SOURCE_LOADS:
    OBJECT_NAMES[_symbol] = 'fpuslot'

from verify_c_leaf import _X87_STORE_FIELDS, _X87_STORE_SITES
for _field, _length, _, _ in _X87_STORE_FIELDS:
    for _site, _kind in _X87_STORE_SITES:
        _raw = _site + {'low': 0, 'high': 8, 'exponent': 17}[_field]
        OBJECT_NAMES[f'x87_store_{_field}_{_raw:x}_'] = 'fpuslot'

from verify_c_leaf import _X87_INDIRECT_FIELDS
for _operation, _field, _, _, _ in _X87_INDIRECT_FIELDS:
    OBJECT_NAMES[f'x87_indirect_{_operation}_{_field}_'] = 'fpuslot'

from verify_c_leaf import X87_ADDRESS_PLACEMENTS
for _raw, _, _ in X87_ADDRESS_PLACEMENTS:
    OBJECT_NAMES[f'x87_address_{_raw:x}_'] = 'slotaddr'

from verify_c_leaf import X87_TEMP_ADDRESS_SITES
for _raw in X87_TEMP_ADDRESS_SITES:
    OBJECT_NAMES[f'x87_temporary_address_{_raw:x}_'] = 'slotaddr'

from verify_c_leaf import X87_DOUBLE_STORE_SLICES
for _symbol, _, _, _ in X87_DOUBLE_STORE_SLICES:
    OBJECT_NAMES[_symbol] = 'expstr'

from verify_c_leaf import WORD_OP_SITES
from fpu_word_compare_placements import SPECIAL_CX, BOUNDARY_DX
for _kind, _sites in (('special_cx', SPECIAL_CX), ('boundary_dx', BOUNDARY_DX)):
    OBJECT_NAMES.update({f'fpu_word_compare_{_kind}_{raw:x}_': 'wordops' for raw in _sites})
for _raw, _ in WORD_OP_SITES:
    OBJECT_NAMES[f'word_op_{_raw:x}_'] = 'wordops'

from verify_c_leaf import EXPONENT_BIAS_SITES
for _raw, _ in EXPONENT_BIAS_SITES:
    OBJECT_NAMES[f'exponent_bias_{_raw:x}_'] = 'expbias'

from verify_c_leaf import EXTENDED_SIGN_SITES
for _raw, _ in EXTENDED_SIGN_SITES:
    OBJECT_NAMES[f'extended_sign_{_raw:x}_'] = 'extsign'

from verify_c_leaf import EXTENDED_BIT_SITES
for _raw, _ in EXTENDED_BIT_SITES:
    OBJECT_NAMES[f'extended_bits_{_raw:x}_'] = 'extbits'

from verify_c_leaf import FP_IMMEDIATE_SITES
for _raw, _ in FP_IMMEDIATE_SITES:
    OBJECT_NAMES[f'fp_immediate_{_raw:x}_'] = 'immops'

from extended_more_field_placements import LOADS as MORE_FIELD_LOADS
for _public, _object, _size, _hash, _sites in MORE_FIELD_LOADS:
    for _raw in _sites:
        OBJECT_NAMES[f'more_field_{_raw:x}_'] = _object

from extended_store_placements import STORES as EXTENDED_STORES
for _public, _object, _lo, _hi, _extent, _hash, _sites in EXTENDED_STORES:
    for _raw in _sites:
        OBJECT_NAMES[f'extended_store_{_raw:x}_'] = _object

from verify_c_leaf import COORDINATE_READS
for _raw, _, _ in COORDINATE_READS:
    OBJECT_NAMES[f'clip_coordinate_read_{_raw:x}_'] = 'coordrd'

GROUPS['fpupdate'] = (22, ('probe_fpu_type_update_',))
OBJECT_NAMES['probe_fpu_type_update_'] = 'fpupdate'
COMPILER_GROUP_PUBLIC_LAYOUTS['fpupdate'] = (('update_fpu_probe_type_', 0),)
GROUPS['fpinit'] = (23, ('probe_fpu_presence_store_', 'probe_fpu_type_load_', 'probe_fpu_type_test_'))
OBJECT_NAMES['probe_fpu_presence_store_'] = 'fpinit'
OBJECT_NAMES['probe_fpu_type_load_'] = 'fpinit'
OBJECT_NAMES['probe_fpu_type_test_'] = 'fpinit'
COMPILER_GROUP_PUBLIC_LAYOUTS['fpinit'] = (('store_fpu_probe_presence_', 0), ('read_fpu_probe_type_', 7),
                                           ('fpu_probe_type_is_zero_', 14))
GROUPS['fpdetect'] = (14, ('probe_fpu_type_select_',))
OBJECT_NAMES['probe_fpu_type_select_'] = 'fpdetect'
COMPILER_GROUP_PUBLIC_LAYOUTS['fpdetect'] = (('choose_fpu_probe_type_', 0),)

from verify_c_leaf import _X87_EXTRA_ADDRESSES
for _raw, _ in _X87_EXTRA_ADDRESSES:
    OBJECT_NAMES[f'x87_extra_address_{_raw:x}_'] = 'slotaddr'

GROUPS['cmpext'] = (208, ('compare_extended_unordered_',))
OBJECT_NAMES['compare_extended_unordered_'] = 'cmpext'
COMPILER_GROUP_PUBLIC_LAYOUTS['cmpext'] = (('compare_extended_model_', 0),)

from verify_c_leaf import _EXTENDED_COMPARE_FIELDS
GROUPS['cmpfld'] = (22, tuple(row[0] for row in _EXTENDED_COMPARE_FIELDS))
for _symbol, *_ in _EXTENDED_COMPARE_FIELDS:
    OBJECT_NAMES[_symbol] = 'cmpfld'
COMPILER_GROUP_PUBLIC_LAYOUTS['cmpfld'] = (('left_sign_word_', 0), ('right_sign_word_', 4),
                                           ('left_nan_low_', 8), ('merge_magnitudes_', 11))

from verify_c_leaf import _EXTENDED_COMPARE_EQUALITIES
GROUPS['cmpfld'] = (44, tuple(row[0] for row in _EXTENDED_COMPARE_FIELDS + _EXTENDED_COMPARE_EQUALITIES))
for _symbol, *_ in _EXTENDED_COMPARE_EQUALITIES:
    OBJECT_NAMES[_symbol] = 'cmpfld'
COMPILER_GROUP_PUBLIC_LAYOUTS['cmpfld'] += (('same_exponent_', 22), ('same_high_', 35), ('same_low_', 40))

from verify_c_leaf import _EXTENDED_HIGH_BIT_SITES
for _raw in _EXTENDED_HIGH_BIT_SITES:
    OBJECT_NAMES[f'extended_high_bit_{_raw:x}_'] = 'pkdbl'

OBJECT_NAMES['extend_double_exponent_limit_'] = 'pkdbl'
OBJECT_NAMES['sopen_register_saves_'] = 'alstream'
OBJECT_NAMES['sopen_mode_cursor_'] = 'rtopen'
OBJECT_NAMES['sopen_register_restore_'] = 'adjbrk'
OBJECT_NAMES['read_register_restore_'] = 'rtfwret'
OBJECT_NAMES['extend_integer_save_'] = 'extint'
for _raw in (0x8f1a2, 0x8f1a3, 0x8f1ab, 0x8f1d5):
    OBJECT_NAMES[f'extend_integer_frame_{_raw:x}_'] = 'extint'
for _raw in (0x8f39e, 0x8f39f, 0x8f3e0, 0x8f3e1, 0x8f3e2):
    OBJECT_NAMES[f'extend_single_frame_{_raw:x}_'] = 'extsgl'

OBJECT_NAMES['floor_sign_byte_'] = 'flrexp'

for _symbol in ('pack_signed_width_limit_', 'pack_unsigned_width_limit_', 'pack_integer_sign_byte_'):
    OBJECT_NAMES[_symbol] = 'flrexp'

OBJECT_NAMES['round_allocation_tail_'] = 'heapall'
OBJECT_NAMES.update(dict.fromkeys(('heap_request_add_seven_', 'heap_request_align_'), 'heapmod'))

from verify_c_leaf import HEAP_FIELD_NATIVE, HEAP_FIELD_RETAINED
OBJECT_NAMES.update(dict.fromkeys(HEAP_FIELD_NATIVE, 'heapfld'))
OBJECT_NAMES.update(dict.fromkeys(HEAP_FIELD_RETAINED, 'heapall'))
from verify_c_leaf import PRESENTATION_EXTENTS
OBJECT_NAMES.update({symbol: 'presext' for symbol, _, _ in PRESENTATION_EXTENTS})
GROUPS['presext'] = (8, ())
COMPILER_GROUP_PUBLIC_LAYOUTS['presext'] = (
    ('presentation_extent_edx_', 0), ('presentation_extent_ebx_', 4))
from verify_c_leaf import RENDER_NATIVE_SLICES
OBJECT_NAMES.update({symbol: obj for symbol, _, _, _, _, _, obj in RENDER_NATIVE_SLICES})

GROUPS['lnemit'] = (35, ('emit_line_opcodes_slice_',) + tuple(f'line_append_byte_{i}_' for i in range(3)) + ('line_sub_prefix_', 'line_add_prefix_'))
OBJECT_NAMES.update(dict.fromkeys(GROUPS['lnemit'][1], 'lnemit'))
COMPILER_GROUP_PUBLIC_LAYOUTS['lnemit'] = (('emit_line_opcodes_', 0), ('emit_line_byte_', 13), ('emit_line_sub_prefix_', 17), ('emit_line_add_prefix_', 26))


for _i in range(5):
    OBJECT_NAMES[f'capture_write_full_buffer_{_i}_'] = 'capfull'

for _i in range(2):
    OBJECT_NAMES[f'capture_read_pixel_{_i}_'] = 'capread'


for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_width_{_i}_'] = 'planpair'
    OBJECT_NAMES[f'nextpage_planar_count_{_i}_'] = 'planpair'


for _i in range(4):
    for _kind in ('high_pair', 'shift', 'low_pair'):
        OBJECT_NAMES[f'nextpage_planar_{_kind}_{_i}_'] = 'planpack'


for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_step_shift_{_i}_'] = 'planpack'
for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_step_shift_second_{_i}_'] = 'planstep'
for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_step_advance_source_{_i}_'] = 'planstep'
for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_step_advance_dest_{_i}_'] = 'planstep'
for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_step_decrement_{_i}_'] = 'planstep'
for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_step_advance_single_source_{_i}_'] = 'planstep'
for _i in range(4):
    OBJECT_NAMES[f'nextpage_planar_step_advance_single_dest_{_i}_'] = 'planstep'


for _i in range(4):
    for _kind, _object in (
            ('high_a0', 'planpack'),
            ('high_b0', 'nppairs'),
            ('high_a1', 'planpack'),
            ('high_b1', 'nppairs'),
            ('low_a0', 'planpack'),
            ('low_b0', 'nppairs'),
            ('low_a1', 'planpack'),
            ('low_b1', 'nppairs'),
            ('store_first', 'nppairs'),
            ('store_second', 'nppairs'),
):
        OBJECT_NAMES[f'nextpage_planar_part_{_kind}_{_i}_'] = _object


for _i in range(4):
    OBJECT_NAMES[f'presentation_row_load_{_i}_'] = 'prowcopy'
    OBJECT_NAMES[f'presentation_row_offsets_{_i}_'] = 'prowcopy'

OBJECT_NAMES['presentation_row_load_b_'] = 'prowcopy'


for _i in range(8):
    OBJECT_NAMES[f'presentation_copy_odd_{_i}_'] = 'pcpyprt'
    OBJECT_NAMES[f'presentation_copy_dwords_{_i}_'] = 'pcpyprt'


for _i in range(4):
    OBJECT_NAMES[f'presentation_queue_offset_{_i}_'] = 'pqoffset'

for _i in range(5):
    OBJECT_NAMES[f'presentation_queue_flag_{_i}_'] = 'pqflags'

for _i in range(5):
    OBJECT_NAMES[f'presentation_byte_value_{_i}_'] = 'pbyteval'

for _i in range(5):
    OBJECT_NAMES[f'presentation_timer_tick_{_i}_'] = 'ptimtick'

for _i in range(3):
    OBJECT_NAMES[f'presentation_row_limit_{_i}_'] = 'prolimit'

OBJECT_NAMES['pixel_alignment_mask_'] = 'pixalign'
OBJECT_NAMES['pixel_alignment_previous_'] = 'pixalign'

OBJECT_NAMES['text_scroll_count_'] = 'txtscnt'

for _n in (1, 2, 4, 8):
    OBJECT_NAMES[f'presentation_plane_mask_{_n}_'] = 'plnmask'
OBJECT_NAMES['capture_byte_value_'] = 'plnmask'

for _symbol in ('rom_scan_cursor_', 'rom_scan_advance_', 'rom_scan_second_'):
    OBJECT_NAMES[_symbol] = 'romstep'

for _n in (7, 8, 10, 12):
    OBJECT_NAMES[f'adapter_result_code_{_n}_'] = 'adapres'

for _i in range(2):
    OBJECT_NAMES[f'write_chunk_reset_{_i}_'] = 'wrreset'

GROUPS['wrcopy'] = (26, GROUPS['wrcopy'][1] + ('write_loop_save_source_',))
OBJECT_NAMES['write_loop_save_source_'] = 'wrcopy'

OBJECT_NAMES['prepare_write_chunk_'] = 'wrprep'

OBJECT_NAMES['prepare_write_tail_'] = 'wrtail'

OBJECT_NAMES['prepare_write_cr_chunk_'] = 'wrprep'

OBJECT_NAMES['prepare_write_copy_'] = 'wrcprep'

OBJECT_NAMES['insert_write_cr_load_'] = 'wrcr'

OBJECT_NAMES.update(dict.fromkeys(
    ('write_slots_counts_', 'write_slots_source_load_', 'write_slots_source_store_'), 'wrslots'))

OBJECT_NAMES.update({
    'write_mode_handle_': 'wrprep', 'write_binary_handle_': 'wrprep',
    'write_loop_count_load_': 'wrreset',
})

OBJECT_NAMES['finish_read_slots_'] = 'rdslots'
OBJECT_NAMES['finish_read_count_'] = 'rdslots'

OBJECT_NAMES['prepare_read_slots_'] = 'rdprep'

OBJECT_NAMES.update({'load_read_arguments_': 'rdargs', 'save_read_result_': 'rdresult'})

OBJECT_NAMES.update({'read_binary_handle_': 'rdargs', 'read_binary_result_': 'rdresult'})

OBJECT_NAMES.update(dict.fromkeys(('free_scan_allocation_count_',), 'heapfld'))

OBJECT_NAMES['save_read_mode_'] = 'rdmodefr'

OBJECT_NAMES['apply_open_access_frame_'] = 'opnframe'
OBJECT_NAMES['save_interrupt_register_block_'] = 'regsav'
OBJECT_NAMES['load_interrupt_register_block_'] = 'regsav'
from open_result_placements import OPEN_RESULT_OFFSETS
OBJECT_NAMES.update({f'open_result_test_{raw:x}_': 'opnframe' for raw in OPEN_RESULT_OFFSETS})

OBJECT_NAMES['open_translation_frame_'] = 'iomode'

OBJECT_NAMES['prepare_open_translation_'] = 'opnframe'

OBJECT_NAMES['write_binary_partial_error_'] = 'wrpart'

OBJECT_NAMES.update(dict.fromkeys(('write_binary_result_save_', 'write_tail_result_save_'), 'wrpart'))
OBJECT_NAMES.update(dict.fromkeys((name + part for name in ('write_cr_result_save_', 'write_chunk_result_save_')
                                  for part in ('frame_',)), 'wrpart'))
OBJECT_NAMES['read_binary_count_slot_'] = 'rdbinres'
OBJECT_NAMES['read_return_count_load_'] = 'rdbinres'
OBJECT_NAMES['sqrt_special_exponent_compare_'] = 'pksngl'


OBJECT_NAMES['graphics_row_register_saves_'] = 'growmov'


OBJECT_NAMES.update(dict.fromkeys(('extended_special_exponent_', 'extended_denormal_exponent_'), 'expbits'))

from verify_c_leaf import FP_WORD_SITES
OBJECT_NAMES.update({symbol: obj for symbol, raw, obj in FP_WORD_SITES})

from verify_c_leaf import FP_CONSTANT_SITES
OBJECT_NAMES.update(dict.fromkeys((symbol for symbol, raw in FP_CONSTANT_SITES), 'fpconst'))

from x87_top_placements import TOP_TABLE_OFFSETS, CLEAR_TABLE_OFFSETS, EMPTY_TABLE_OFFSETS
for _kind, _offsets in (('top', TOP_TABLE_OFFSETS), ('clear', CLEAR_TABLE_OFFSETS), ('empty', EMPTY_TABLE_OFFSETS)):
    OBJECT_NAMES.update({f'x87_table_{_kind}_{raw:x}_': 'x87top' for raw in _offsets})
from x87_top_placements import CLEAR_TAG_OFFSETS, SET_TAG_OFFSETS
for _kind, _offsets in (('clear', CLEAR_TAG_OFFSETS), ('set', SET_TAG_OFFSETS)):
    OBJECT_NAMES.update({f'x87_tag_{_kind}_{raw:x}_': 'x87top' for raw in _offsets})
from x87_top_placements import RAW_OFFSETS as X87_TOP_OFFSETS
OBJECT_NAMES.update({f'x87_top_merge_{raw:x}_': 'x87top' for raw in X87_TOP_OFFSETS})
OBJECT_NAMES.update(dict.fromkeys(('lock_region_word_loads_', 'unlock_region_word_loads_'), 'dpmiword'))
OBJECT_NAMES['text_output_enabled_test_'] = 'txtenabl'
OBJECT_NAMES['text_window_length_test_'] = 'txtenabl'

from x87_top_placements import STATUS_STORE_DX_OFFSETS, TAG_MERGE_AX_OFFSETS
for _kind, _offsets in (('status_store_dx', STATUS_STORE_DX_OFFSETS), ('tag_merge_ax', TAG_MERGE_AX_OFFSETS)):
    OBJECT_NAMES.update({f'x87_{_kind}_{raw:x}_': 'x87top' for raw in _offsets})
from x87_top_placements import TOP_INDEX_OFFSETS
OBJECT_NAMES.update({f'x87_top_index_{raw:x}_': 'x87top' for raw in TOP_INDEX_OFFSETS})
from x87_top_placements import STATUS_DX_OFFSETS
OBJECT_NAMES.update({f'x87_status_dx_{raw:x}_': 'x87top' for raw in STATUS_DX_OFFSETS})

OBJECT_NAMES.update(dict.fromkeys(('strcat_segment_enter_', 'strcat_segment_restore_'), 'catseg'))
OBJECT_NAMES['signed_integer_pack_flags_'] = 'flrexp'
OBJECT_NAMES.update({f'timer_vector_number_{raw:x}_': 'tvnoop'
                     for raw in (0x8a3fe, 0x8a413, 0x8a4fa)})
from graphics_port_placements import PORTS as GRAPHICS_PORTS
OBJECT_NAMES.update({f'graphics_port_{raw:x}_': 'gfxports'
                     for _, _, sites in GRAPHICS_PORTS for raw in sites})
from planar_constant_placements import PLACEMENTS as PLANAR_CONSTANTS
OBJECT_NAMES.update({f'planar_constant_{raw:x}_': 'gfxpcnst' for raw, _ in PLANAR_CONSTANTS})
from planar_scan_setup_placements import placements as scan_setup_placements
OBJECT_NAMES.update({f'scan_setup_{raw:x}_': 'planset' for raw, *_ in scan_setup_placements()})

from planar_step_placements import PLACEMENTS as PLANAR_STEP
OBJECT_NAMES.update({f'planar_step_down_{raw:x}_': 'gfxplane' for raw, *_ in PLANAR_STEP})

OBJECT_NAMES['planar_step_up_tail_'] = 'gfxplane'

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        parser.error('Unknown FATE.EXE')
    pointers = read_le_fixups(exe)['pointers']
    verify_compiler_groups(exe, args.directory)
    rows, covered = [], set()
    read_blob = lru_cache(maxsize=None)(lambda name: (args.directory/name).read_bytes())
    bind = production_binder(DATA_OFFSETS, FUNCTION_ADDRESSES, CODE_OFFSETS)
    for symbol, (offset, size) in sorted(LEAVES.items(), key=lambda item: item[1][0]):
        filename = OBJECT_NAMES.get(symbol, symbol[:-1])+'.obj'
        blob = read_blob(filename)
        code_bindings = {}
        code, bindings = bind(blob, symbol, offset-0x25600, code_bindings)
        if code != exe[offset:offset+size]:
            raise ValueError(code_mismatch(symbol, code, exe[offset:offset+size], offset-0x25600))
        verify_leaf_relocations(code, bindings, pointers, offset-0x25600,
                                code_bindings=code_bindings)
        sites = set(range(offset, offset+size))
        if covered & sites:
            raise ValueError('Overlapping coverage spans')
        covered.update(sites)
        rows.append(dict(symbol=symbol, object=filename,
                         object_sha256=hashlib.sha256(blob).hexdigest(),
                         sha256=hashlib.sha256(code).hexdigest(),
                         raw_offset=hex(offset), loaded_address=hex(offset-0x25600),
                         bytes=size, le_pointers=len(bindings)))
    # Generated CODE tables precede these functions but are not extra routines.
    non_routine = []
    # The banked mode switch table precedes its compiler public.
    from bind_banked_graphics import BASE as banked_base, bind_context as bind_banked_context
    banked_blob = read_blob('stdrows.obj')
    banked_code, _, banked_pointers, _ = bind_banked_context(banked_blob)
    banked_table = banked_code[:24]
    banked_refs = {site: value for site, value in banked_pointers.items() if site < 24}
    banked_raw = banked_base + 0x25600
    if (banked_table != exe[banked_raw:banked_raw+24] or len(banked_refs) != 6
            or covered.intersection(range(banked_raw, banked_raw+24))):
        raise ValueError('Banked graphics generated table differs or overlaps')
    verify_leaf_relocations(banked_table, banked_refs, pointers, banked_base, code_bindings=banked_refs)
    covered.update(range(banked_raw, banked_raw+24))
    non_routine.append(dict(kind='compiler-generated jump table', object='stdrows.obj',
                            object_sha256=hashlib.sha256(banked_blob).hexdigest(),
                            raw_offset=hex(banked_raw), loaded_address=hex(banked_base), bytes=24,
                            sha256=hashlib.sha256(banked_table).hexdigest(), le_pointers=6))
    for filename, (binder, base, size, parts, counts) in switch_groups().items():
        blob = (args.directory/filename).read_bytes()
        code, data_bindings, code_bindings, calls = binder(blob)
        offset = base+0x25600
        if len(code) != size or code != exe[offset:offset+size]:
            raise ValueError('Generated-table compiler group differs: '+filename)
        if (len(data_bindings), len(code_bindings), len(calls)) != counts:
            raise ValueError('Unexpected group binding inventory: '+filename)
        bindings = data_bindings | code_bindings
        verify_leaf_relocations(code, bindings, pointers, base, code_bindings=code_bindings)
        if parts[0][0] != 0 or parts[-1][1] != size or any(
                left[1] != right[0] for left, right in zip(parts, parts[1:])):
            raise ValueError('Compiler group spans do not cover the group: '+filename)
        sites = set(range(offset, offset+size))
        if covered & sites:
            raise ValueError('Overlapping compiler group coverage: '+filename)
        covered.update(sites)
        digest = hashlib.sha256(blob).hexdigest()
        for start, end, symbol, kind, expected_le in parts:
            le_count = sum(start <= site < end for site in bindings)
            if le_count != expected_le:
                raise ValueError(f'Compiler group relocation count differs at {filename}+{start:#x}')
            row = dict(object=filename, object_sha256=digest, raw_offset=hex(offset + start),
                       sha256=hashlib.sha256(code[start:end]).hexdigest(),
                       loaded_address=hex(base + start), bytes=end - start, le_pointers=le_count)
            if symbol is None:
                non_routine.append(dict(kind=kind, **row))
            else:
                rows.append(dict(symbol=symbol, **row))
    # Bind the near x87 handler pointers through their OMF relocations.
    from bind_x87_dispatch import bind_x87_dispatch
    dispatch_blob = read_blob('fpudisp.obj')
    dispatch_code, dispatch_bindings = bind_x87_dispatch(dispatch_blob)
    for label, start, address, size in (
            ('address', 0, 0x67afc, 192), ('memory', 192, 0x67bbc, 256),
            ('register', 448, 0x67cbc, 256)):
        table = dispatch_code[start:start+size]
        raw = address + 0x25600
        if len(table) != size or table != exe[raw:raw+size]:
            raise ValueError('x87 dispatch differs: '+label)
        bindings = {offset-start: value for offset, value in dispatch_bindings.items()
                    if start <= offset < start+size}
        verify_leaf_relocations(table, bindings, pointers, address, code_bindings=bindings)
        sites = set(range(raw, raw+size))
        if covered & sites:
            raise ValueError('Overlapping x87 dispatch')
        covered.update(sites)
        non_routine.append(dict(kind='compiler-placed x87 dispatch', object='fpudisp.obj',
            object_sha256=hashlib.sha256(dispatch_blob).hexdigest(), table_offset=start,
            raw_offset=hex(raw), loaded_address=hex(address), bytes=size,
            sha256=hashlib.sha256(table).hexdigest(), le_pointers=len(bindings)))

    # Polynomial constants and the term-selection table share a CODE segment.
    poly_blob = read_blob('fpupoly.obj')
    poly_segments, poly_publics = read_object(poly_blob)
    if poly_publics != [(6, 0, '_sine_coefficients'), (6, 90, '_cosine_coefficients'),
                        (6, 180, '_exp2_factors'), (6, 220, '_log_denominator'),
                        (6, 250, '_log_numerator'), (6, 290, '_trig_coefficient_skip')]:
        raise ValueError('Polynomial constants public layout differs')
    poly_segment = poly_segments[6]
    if (poly_segment['cls'].upper() != 'CODE' or len(poly_segment['data']) != 308
            or any(item and item['data'] for i, item in enumerate(poly_segments) if i != 6)):
        raise ValueError('Polynomial constants have unexpected segments')
    from omf_fixups import read_fixups
    if read_fixups(poly_blob):
        raise ValueError('Polynomial constants contain unexpected fixups')
    for label, start, address, size in (
            ('sine', 0, 0x6a606, 90), ('cosine', 90, 0x6a660, 90),
            ('exp2', 180, 0x6a8e8, 40), ('log_denominator', 220, 0x6a392, 30),
            ('log_numerator', 250, 0x6a3b0, 40), ('term_selection', 290, 0x6a6ba, 18)):
        table = bytes(poly_segment['data'][start:start+size])
        raw = address + 0x25600
        if len(table) != size or table != exe[raw:raw+size]:
            raise ValueError('Polynomial constant differs: '+label)
        verify_leaf_relocations(table, {}, pointers, address)
        sites = set(range(raw, raw+size))
        if covered & sites:
            raise ValueError('Overlapping polynomial constant')
        covered.update(sites)
        non_routine.append(dict(kind='compiler-placed polynomial constant', object='fpupoly.obj',
            object_sha256=hashlib.sha256(poly_blob).hexdigest(), object_code_segment=6,
            object_code_offset=start, raw_offset=hex(raw), loaded_address=hex(address),
            bytes=size, sha256=hashlib.sha256(table).hexdigest(), le_pointers=0))

    # Extended-precision constants are packed ten-byte values in CODE.
    extended_blob = read_blob('fpuconst.obj')
    extended_segments, extended_publics = read_object(extended_blob)
    if extended_publics != [(6, 0, '_x87_positive_zero'), (6, 10, '_atan_coefficients')]:
        raise ValueError('Extended constants public layout differs')
    extended_segment = extended_segments[6]
    if (extended_segment['cls'].upper() != 'CODE' or len(extended_segment['data']) != 100
            or any(item and item['data'] for i, item in enumerate(extended_segments) if i != 6)):
        raise ValueError('Extended constants have unexpected segments')
    from omf_fixups import read_fixups
    if read_fixups(extended_blob):
        raise ValueError('Extended constants contain unexpected fixups')
    for label, start, address, size in (
            ('positive_zero', 0, 0x67a44, 10), ('atan_coefficients', 10, 0x69f96, 90)):
        table = bytes(extended_segment['data'][start:start+size])
        raw = address + 0x25600
        if len(table) != size or table != exe[raw:raw+size]:
            raise ValueError('Extended constant differs: '+label)
        verify_leaf_relocations(table, {}, pointers, address)
        sites = set(range(raw, raw+size))
        if covered & sites:
            raise ValueError('Overlapping extended constant')
        covered.update(sites)
        non_routine.append(dict(kind='compiler-placed extended constant', object='fpuconst.obj',
            object_sha256=hashlib.sha256(extended_blob).hexdigest(), object_code_segment=6,
            object_code_offset=start, raw_offset=hex(raw), loaded_address=hex(address),
            bytes=size, sha256=hashlib.sha256(table).hexdigest(), le_pointers=0))

    # The x87 emulator's read-only state and fraction tables occupy CODE.
    fpu_blob = read_blob('fpuctbl.obj')
    fpu_segments, fpu_publics = read_object(fpu_blob)
    if fpu_publics != [(6, 0, '_x87_integer_fraction_masks'), (6, 128, '_x87_state_slots'),
                       (6, 208, '_x87_tag_masks'), (6, 288, '_x87_status_high_bytes')]:
        raise ValueError('x87 table public layout differs')
    fpu_segment = fpu_segments[6]
    if (fpu_segment['cls'].upper() != 'CODE' or len(fpu_segment['data']) != 300
            or any(item and item['data'] for i, item in enumerate(fpu_segments) if i != 6)):
        raise ValueError('x87 tables have unexpected segments')
    from omf_fixups import read_fixups
    if read_fixups(fpu_blob):
        raise ValueError('x87 tables contain unexpected fixups')
    for label, start, address, size in (
            ('fraction_masks', 0, 0x69de3, 128), ('state_tables', 128, 0x67a4e, 172)):
        table = bytes(fpu_segment['data'][start:start+size])
        raw = address + 0x25600
        if len(table) != size or table != exe[raw:raw+size]:
            raise ValueError('x87 table differs: '+label)
        verify_leaf_relocations(table, {}, pointers, address)
        sites = set(range(raw, raw+size))
        if covered & sites:
            raise ValueError('Overlapping x87 table')
        covered.update(sites)
        non_routine.append(dict(kind='compiler-placed x87 table', object='fpuctbl.obj',
            object_sha256=hashlib.sha256(fpu_blob).hexdigest(), object_code_segment=6,
            object_code_offset=start, raw_offset=hex(raw), loaded_address=hex(address),
            bytes=size, sha256=hashlib.sha256(table).hexdigest(), le_pointers=0))

    # Watcom places these read-only radix alphabets in a separate CODE segment.
    digit_blob = read_blob('digittab.obj')
    digit_segments, digit_publics = read_object(digit_blob)
    if digit_publics != [(5, 0, '_format_digits'), (5, 37, '_integer_digits')]:
        raise ValueError('Radix table public layout differs')
    digit_segment = digit_segments[5]
    if (digit_segment['cls'].upper() != 'CODE' or len(digit_segment['data']) != 74
            or any(item and item['data'] for i, item in enumerate(digit_segments) if i != 5)):
        raise ValueError('Radix tables have unexpected segments')
    from omf_fixups import read_fixups
    if read_fixups(digit_blob):
        raise ValueError('Radix tables contain unexpected fixups')
    for label, start, address in (('format_digits', 0, 0x67491), ('integer_digits', 37, 0x62cbf)):
        table = bytes(digit_segment['data'][start:start+37])
        raw = address + 0x25600
        if table != b'0123456789abcdefghijklmnopqrstuvwxyz\0' or table != exe[raw:raw+37]:
            raise ValueError('Radix table differs: '+label)
        verify_leaf_relocations(table, {}, pointers, address)
        sites = set(range(raw, raw+37))
        if covered & sites:
            raise ValueError('Overlapping radix table')
        covered.update(sites)
        non_routine.append(dict(kind='compiler-generated radix table', object='digittab.obj',
            object_sha256=hashlib.sha256(digit_blob).hexdigest(), object_code_segment=5,
            object_code_offset=start, raw_offset=hex(raw), loaded_address=hex(address),
            bytes=37, sha256=hashlib.sha256(table).hexdigest(), le_pointers=0))

    # These source-level local arrays precede encounter_spawn_context_'s
    # public body in Watcom's CODE segment. Verify the literal object slices
    # independently and count them as compiler-generated tables.
    encounter_blob = read_blob('encspawn.obj')
    encounter_segments, encounter_publics = read_object(encounter_blob)
    if (len(encounter_segments) <= 1 or encounter_segments[1] is None
            or encounter_segments[1]['cls'].upper() != 'CODE'):
        raise ValueError('Encounter spawn tables are not in an OMF CODE segment')
    encounter_code = bytes(encounter_segments[1]['data'])
    if ((1, 160, 'encounter_spawn_context_') not in encounter_publics
            or len(encounter_code) < 160):
        raise ValueError('Unexpected encounter spawn compiler table layout')
    from omf_fixups import read_fixups
    encounter_fixups = read_fixups(encounter_blob)
    for label, object_start, address, size in (
            ('spawn_positions', 0, 0x1de8e, 128),
            ('spawn_counts', 128, 0x1df0e, 32)):
        table = encounter_code[object_start:object_start+size]
        raw = address+0x25600
        if len(table) != size or table != exe[raw:raw+size]:
            raise ValueError(f'Encounter {label} C table differs from target')
        if any(fix.segment == 1 and fix.offset < object_start+size
               and object_start < fix.offset+fix.width
               for fix in encounter_fixups):
            raise ValueError(f'Unexpected OMF fixup in encounter {label} table')
        verify_leaf_relocations(table, {}, pointers, address)
        sites = set(range(raw, raw+size))
        if covered & sites:
            raise ValueError(f'Overlapping encounter {label} table coverage')
        covered.update(sites)
        non_routine.append(dict(
            kind=f'compiler-generated encounter {label} table',
            object='encspawn.obj',
            object_sha256=hashlib.sha256(encounter_blob).hexdigest(),
            object_code_segment=1, object_code_offset=object_start,
            sha256=hashlib.sha256(table).hexdigest(),
            raw_offset=hex(raw), loaded_address=hex(address), bytes=size,
            le_pointers=0))
    rows.sort(key=lambda row: int(row['raw_offset'], 16))
    result = dict(target_sha256=TARGET_SHA256, routines=len(rows), unique_code_bytes=len(covered),
                  le_pointers=sum(row['le_pointers'] for row in rows+non_routine),
                  non_routine_code_spans=non_routine,
                  complete_modules=0, complete_executable=False,
                  note='Isolated spans/compiler groups, including generated jump-table prefixes; no complete original modules.', spans=rows)
    if args.output:
        args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(f"PASS: {result['routines']} routines, {len(covered)} unique bytes, {result['le_pointers']} LE targets")


