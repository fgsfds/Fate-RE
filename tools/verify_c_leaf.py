"""Check a compiled OMF leaf against FATE after explicit external binding.

This verifies isolated code and its fixups, not final executable linkage.
Absolute data operands use DS offsets; absolute CODE operands use code-object
offsets and explicit metadata. Relative externals require loaded code addresses.
Relative operands are checked by exact bytes, not LE pointer records.
"""
import argparse
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import Reader, read_externals, read_fixups
from le_fixups import read_le_fixups, pointer_range
from verification_diagnostics import code_mismatch, relocation_mismatch

LEAVES = {'processreservedmessage_': (0x688c1, 719), 'sendpacket_': (0x67aec, 1177), 'netsend_': (0x67359, 629), 'checksum_gameplay_state_': (0x5923f, 1490), 'process_gameplay_frame_': (0x5283e, 732), 'update_menu_selection_': (0x5e835, 595), 'dispatch_actor_update_': (0x39c10, 647), 'update_actor_common_': (0x39e97, 697), 'clipinsideboxline_': (0x717b2, 225), 'inside_': (0x71e8f, 189),
          'animateoffs_': (0x75d58, 139), 'krand_': (0x7b8e5, 20),
          'getmousevalues_': (0x79a24, 68),
          'clipinsidebox_': (0x716c7, 235), 'lastwall_': (0x77ecf, 80),
          'spritewallfront_': (0x6ab27, 79),
          'updatesector_': (0x798c4, 184),
          'alignceilslope_': (0x837a7, 212), 'alignflorslope_': (0x8387b, 213),
          'allocatepermanenttile_': (0x7128e, 184), 'agecache_': (0x6652d, 113),
          'allocache_': (0x66273, 698), 'initcache_': (0x66249, 42),
          'klseek_': (0x66a51, 122), 'kfilelength_': (0x66acb, 56),
          'kclose_': (0x66b03, 39), 'plotpixel_': (0x82847, 94),
          'getpixel_': (0x828a5, 79), 'clear2dscreen_': (0x7a522, 98),
          'drawline256_': (0x79a6b, 1123),
          'uninitgroupfile_': (0x6684c, 53), 'kopen4load_': (0x66881, 252),
          'kread_': (0x6697d, 212), 'initgroupfile_': (0x6665b, 497),
          'reportandexit_': (0x6659e, 189), 'drawline16_': (0x79ece, 1225),
          'qsetmode640350_': (0x7a397, 143), 'qsetmode640480_': (0x7a426, 252),
          'draw2dgrid_': (0x7a584, 675), 'clippoly4_': (0x7e735, 639), 'remove_listed_sprite_': (0x3659f, 84),
          'stereoinit_': (0x7ef4a, 123), 'stereoblit_': (0x7f158, 150),
          'initcrc_': (0x6851a, 89), 'getcrc_': (0x68573, 72),
          'lookup_record_value_': (0x365f3, 66),
          'transmaskvline_': (0x70028, 413), 'comsend_': (0x675ce, 129),
          'netinitconnection_': (0x67919, 374), 'lookup_type_index_': (0x36635, 62), 'getpalookup_': (0x854d7, 46), 'spawn_template_sprite_': (0x36673, 302), 'insertsprite_': (0x75eb8, 21), 'add_listed_sprite_': (0x38ac2, 88),
          'convalloc32_': (0x685bb, 65), 'uninstallbicomhandlers_': (0x68843, 126),
          'raytrace_': (0x792d5, 520), 'netuninitconnection_': (0x67a8f, 93),
          'advance_sequences_': (0x379d6, 203), 'addclipline_': (0x791ed, 65),
          'installbicomhandlers_': (0x686cc, 375)}
DATA_OFFSETS = {'_actor_recovery_counter': 0x7f295, '_alternate_fire_requested': 0x7dee6, '_conventional_memory_error': 0x191d, '_inbufplc': 0x18fdbc, '_inbufend': 0x18fdf0, '_outbufplc': 0x18fdd8, '_comport': 0x18fde8, '_comtype': 0x18fdf8, '_comerror': 0x18fe1c, '_comresend': 0x18fdf4, '_incnt': 0x18fe00, '_inbuf': 0x18fe24, '_rmbuffer': 0x13ce4, '_sequence_sprites': 0x2040a0, '_object_sequences': 0x6807c, '_active_sequence_count': 0x7dee0, '_active_sequence_sprites': 0x67a3c, '_clipobjectval': 0x196750, '_sector': 0x27c3a0, '_wall': 0x2310a0, '_numsectors': 0x289154, '_numwalls': 0x289152,
                '_picanm': 0x1ed3a0, '_totalclocklock': 0x2863c0, '_randomseed': 0x287e78, '_moustat': 0x14002,
                '_sqrtable': 0x1dfa60, '_picsiz': 0x1e5fe0, '_pow2long': 0x14031,
                '_tilesizx': 0x1f2020, '_tilesizy': 0x1f4020,
                '_walock': 0x1f8ca0, '_waloff': 0x1ffca0,
                '_agecount': 0x13bd1, '_cacnum': 0x13bcd, '_lockptr': 0x17eca4,
                '_cachecount': 0x13bc0, '_cachestart': 0x13bc5, '_cachesize': 0x13bc9,
                '_zerochar': 0x13bc4, '_handptr': 0x17aca4, '_cacleng': 0x182ca4,
                '_cache_size_format': 0x1748, '_cache_request_format': 0x1758,
                '_cache_too_big': 0x1787, '_cache_zero_lock': 0x17a8, '_cache_all_locked': 0x17ca,
                '_filehandle': 0x13bd9, '_filepos': 0x17aba4,
                '_groupfil': 0x13bd5, '_fileoffs': 0x186cb0,
                '_chainplace': 0x286b4c, '_chainstat': 0x14003, '_frameplace': 0x286b74,
                '_ylookup': 0x286bb0, '_pageoffset': 0x286a74,
                '_qsetmode': 0x140ba, '_ydim16': 0x286a5c,
                '_palookup': 0x203ca0, '_pow2char': 0x14029,
                '_startdmost': 0x1f8020, '_startumost': 0x1f13a0,
                '_wx1': 0x286b10, '_wx2': 0x286b0c, '_wy1': 0x286b1c, '_wy2': 0x286b18,
                '_filelist': 0x186ca4, '_numfiles': 0x186ca8, '_groupfilpos': 0x186cac,
                '_group_too_many_files': 0x189e,
                '_group_list_allocation_error': 0x1846, '_group_offsets_allocation_error': 0x1872,
                '_cache_report_size': 0x17e6, '_cache_report_count': 0x17f7,
                '_cache_report_index': 0x1805, '_cache_report_handle': 0x180b,
                '_cache_report_length': 0x1817, '_cache_report_lock': 0x1823,
                '_cache_report_total': 0x182e, '_stereofps': 0x14014,
                '_rx1': 0x1cd160, '_ry1': 0x1d1160, '_rx2': 0x1cb160, '_ry2': 0x1cf160,
                '_listed_sprite_count': 0x2be8, '_listed_sprites': 0x6fcbc, '_page': 0x286b50, '_stereopixelwidth': 0x286b44,
                '_crctable': 0x18f778, '_lookup_records': 0x2c07, '_lookup_error_text': 0x12c,
                '_outbufend': 0x18fdd0, '_outbuf': 0x18fe34,
                '_dwall': 0x1a63e0, '_globalhoriz': 0x286ae4, '_globalpal': 0x286adc,
                '_globalpicnum': 0x289144, '_globalshade': 0x286a88, '_globalxpanning': 0x286abc,
                '_globalyscale': 0x286ab4, '_globalzd': 0x286a8c, '_globvis': 0x286ab8,
                '_lwall': 0x199150, '_swall': 0x1a18e0, '_transarea': 0x14008,
                '_uwall': 0x19aa60, '_viewoffset': 0x286ae8, '_windowx1': 0x286b9c,
                '_windowy1': 0x286b94, '_xdimen': 0x140b5,
                '_compaddr': 0x186d88, '_connecthead': 0x19028a, '_connectnum': 0x186d48,
                '_connectpoint2': 0x18fd78, '_myconnectindex': 0x13ce2,
                '_myconnectnum': 0x18fe30, '_numplayers': 0x13ce0, '_socket': 0x13e64,
                '_type_records': 0x2c07, '_type_lookup_error_text': 0x15c, '_numpalookups': 0x289156,
                '_record_lookup_entries': 0x2c07, '_record_icon_error': 0x12c, '_record_type_error': 0x15c,
                '_sprite_templates': 0x2bfe, '_game_sprites': 0x2040a0,
                '_sprite_old_positions': 0x20a2c, '_sprite_visibility': 0x1ecfa0,
                '_sector_wall_counts': 0x27c3a2, '_sector_wall_starts': 0x27c3a0,
                '_sprite_sector_numbers': 0x2040b8, '_show_2d_sectors': 0x1ec6a0,
                '_listed_sprite_records': 0x2040a0, '_listed_sprite_overflow_text': 0x21c,
                '_listed_sprite_error_buffer': 0x67e3c,
                '_comvect': 0x18fe04, '_orig_pm_off': 0x18fe20, '_orig_pm_sel': 0x190288,
                '_orig_rm_seg': 0x190284, '_orig_rm_off': 0x190286, '_clipnum': 0x289136,
                '_clipx1': 0x190b60, '_clipy1': 0x197350, '_clipx2': 0x190360, '_clipy2': 0x196b50}

DATA_OFFSETS.update({
    '_prevspritesect': 0x1f6020,
    '_headspritestat': 0x28811c,
    '_prevspritestat': 0x1fdca0,
    '_nextspritestat': 0x1fbca0,
})

DATA_OFFSETS.update({
    '_pit_programming_enabled': 0x16528,
    '_use_dpmi_vector': 0x1652c,
    '_timer_flags': 0x166c4,
    '_pit_divisor': 0x166c8,
    '_timer_callbacks': 0x166cc,
    '_timer_frequencies': 0x1670c,
    '_timer_increments': 0x1674c,
    '_timer_accumulators': 0x1678c,
    '_timer_contexts': 0x167cc,
    '_current_timer_context': 0x1680c,
    '_spawn_path_variable': 0x1f18,
    '_fpu_present': 0x141a9,
    '_fpu_control_word': 0x17490,
    '_save_spawn_state': 0x17408,
    '_restore_spawn_state': 0x1740c,
    '_current_directory_prefix': 0x1c24,
    '_batch_extension': 0x1c27,
    '_com_extension': 0x1c2c,
    '_exe_extension': 0x1c31,
    '_comspec_name': 0x1c36,
    '_spawn_cmd_name': 0x1c3e,
    '_spawn_command_name': 0x1c42,
    '_default_timer_slot': 0x16708,
    '_default_timer_frequency': 0x16748,
    '_default_timer_increment': 0x16788,
})

DATA_OFFSETS.update({
    '_argument_count': 0x1419c,
    '_argument_vector': 0x141a0,
    '_map_extension': 0xb79,
    '_extension_separator': 0xb7e,
    '_command_line_options': 0x12d18,
    '_force_video_setup': 0x173d48,
    '_sector_wallptr': 0x27c3a0,
    '_wall_x': 0x2310a0,
    '_wall_y': 0x2310a4,
    '_wall_point2': 0x2310a8,
    '_ceiling_flags': 0x27c3ac,
    '_ceiling_heinum': 0x27c3b2,
    '_ceiling_z': 0x27c3a4,
    '_floor_flags': 0x27c3ae,
    '_floor_heinum': 0x27c3ba,
    '_floor_z': 0x27c3a8,
})

# Absolute CODE pointers are object-relative, unlike loaded relative-call targets.
CODE_OFFSETS = {'comhandler_': 0x3215b, '_format_digits': 0x57491, '_integer_digits': 0x52cbf}
CODE_OFFSETS.update({
    'stream_format_putc_': 0x5316b,
    'timer_module_noop_': 0x50b2b,
    'timer_tail_noop_': 0x51258,
    'timer_dispatch_callbacks_': 0x5119e,
    'default_timer_callback_': 0x5123e,
    'audio_init_noop_': 0x51768,
    'audio_noop_61816_': 0x51816,
    'audio_noop_6182b_': 0x5182b,
    'audio_noop_62185_': 0x52185,
    'audio_noop_6219f_': 0x5219f,
    'audio_noop_62414_': 0x52414,
    'audio_noop_62429_': 0x52429,
    'audio_noop_62a82_': 0x52a82,
    'audio_empty_range_stub_64cfc_': 0x54cfc,
    'timer_vector_noop_': 0x54f9d,
    'audio_empty_range_stub_657ed_': 0x557ed,
    'audio_empty_range_stub_65ee6_': 0x55ee6,
    'audio_empty_range_stub_65efb_': 0x55efb,
    'audio_empty_range_stub_661b8_': 0x561b8,
    'audio_empty_range_stub_661cd_': 0x561cd,
    'audio_empty_range_stub_662cc_': 0x562cc,
    'audio_empty_range_stub_662e1_': 0x562e1,
    'audio_dispatch_noop_': 0x5637b,
    'audio_backend_region_start_': 0x56390,
    'audio_helper_region_end_': 0x56b73,
    'audio_empty_range_stub_66b74_': 0x56b74,
    'audio_empty_range_stub_67005_': 0x57005,
    'audio_detection_noop_': 0x5b0ea,
    'audio_detection_end_': 0x5bd4e,
    'audio_detection_lookup_start_': 0x5bd63,
    'audio_detection_lookup_end_': 0x5bda2,
    'audio_input_region_start_': 0x5bdb8,
    'audio_input_region_end_': 0x5dcf9,
    'audio_output_region_start_': 0x5dcfc,
    'audio_output_region_end_': 0x5e665,
})
LEAVES['ceilspritescan_'] = (0x75871, 220)
LEAVES['startcom_'] = (0x6764f, 268)
LEAVES['comhandler_'] = (0x6775b, 446)
LEAVES['simulateint_'] = (0x685fc, 208)
DATA_OFFSETS.update({'_ecbput': 0x18fde0, '_ipxout': 0x18fdac, '_messout': 0x18fd98})
# Guard-prefixed arrays describe the original broadcast peer-minus-one reads.
DATA_OFFSETS.update({'_multioption': 0x13cde, '_comrateoption': 0x13cdf,
    '_outbufindex': 0x18fb78, '_outcnt': 0x18fe14, '_netoutcnt_backing': 0x186e47,
    '_omessnum_backing': 0x18f6d6, '_omessout_backing': 0x1865d0,
    '_omessleng_backing': 0x18f6f0, '_omessconnectindex_backing': 0x186cb0})
DATA_OFFSETS.update({
    '_RMI': 0x19028c,
    '_rmoffset32': 0x18fdc0,
    '_rmsegment16': 0x18fdec,
})
DATA_OFFSETS.update({
    '_comtemp': 0x18fe3c,
    '_comi': 0x18fe18,
})
LEAVES['append_sprite_event_'] = (0x3654e, 81)
DATA_OFFSETS.update({'_sprite_event_count': 0x3be6, '_sprite_events': 0x77124,
                     '_sprite_event_overflow_text': 0x108,
                     '_sprite_event_error_buffer': 0x67e3c})
DATA_OFFSETS['_lastx'] = 0x197d50
DATA_OFFSETS.update({
    '_detector_data_selector': 0x169e4,
    '_detector_code_selector': 0x169ec,
    '_detector_data_offset': 0x169e0,
    '_detector_code_offset': 0x169e8,
    '_detector_values': 0x16a04,
    '_detector_flags': 0x16810,
    '_detector_file': 0x169f0,
    '_detector_active_offset': 0x169f4,
    '_detector_linear_base': 0x16a00,
    '_detector_memory_handle': 0x169fc,
    '_detector_parameter_ax': 0x16bf0,
    '_detector_parameter_cl': 0x16bf4,
    '_detector_parameter_ch': 0x16bf8,
    '_detector_parameter_dx': 0x16bfc,
    '_driver_records': 0x16b60,
    '_driver_records_selector': 0x16b64,
    '_driver_callbacks': 0x16b68,
    '_driver_callbacks_selector': 0x16b6c,
    '_dpmi_memory_info': 0x16b70,
    '_detector_path': 0x16894,
    '_detector_filename': 0x1ef0,
    '_detector_header': 0x16914,
    '_detector_data_pointer': 0x169e0,
    '_detector_code_pointer': 0x169e8,
    '_workspace_allocate_hook': 0x166bc,
    '_workspace_release_hook': 0x166c0,
    '_audio_system_flags': 0x16538,
    '_audio_driver_path': 0x1653c,
})
DATA_OFFSETS.update({
    '_pcm_mix_end': 0x16c10,
    '_audio_driver_slots': 0x1663c,
    '_dma_count_ports': 0x16a64,
    '_audio_driver_services': 0x16a84,
    '_dpmi_audio_exchange': 0x16650,
    '_timer_state_start': 0x144f8,
    '_timer_state_end': 0x16530,
    '_driver_state_start': 0x16534,
    '_driver_state_end': 0x16a98,
    '_dpmi_state_start': 0x16b0c,
    '_dpmi_state_end': 0x16c02,
    '_mixer_state_start': 0x16c08,
    '_mixer_state_end': 0x16c4c,
    '_menu_font_zoom': 0x12de8,
    '_dpmi_buffer_address': 0x1665c,
    '_dpmi_buffer_low_address': 0x1665c,
    '_redraw_menu_frame': 0x772b8,
    '_detector_entry_index': 0x169f8,
    '_detector_entry_count': 0x16934,
    '_detector_entry_header': 0x16940,
    '_detector_entry_size': 0x16964,
    '_detector_entry_id': 0x16968,
    '_detector_entry_flags': 0x1696d,
    '_detector_active_commands': 0x169dc,
    '_detector_commands': 0x16970,
    '_detector_command_flags': 0x169ad,
    '_save_slot_menu_rows': 0x173fc0,
    '_save_slot_name_format': 0xd13,
    '_save_menu_title': 0xc23,
    '_load_menu_title': 0xc19,
    '_save_slot_preview_enabled': 0x1314d,
    '_save_names_filename': 0xd2b,
    '_save_names_open_error': 0xd37,
    '_save_names': 0x1303a,
    '_save_menu_records': 0x174104,
    '_save_name_key_ascii': 0x3d04,
    '_editing_save_slot': 0x1740c8,
    '_editing_save_slot_name': 0x1314e,
    '_driver_file_path': 0x165bc,
    '_driver_filename': 0x1e80,
    '_driver_file_header': 0x16660,
    '_driver_entry_count': 0x16680,
    '_driver_entry_header': 0x1668c,
    '_driver_entry_id': 0x166b4,
    '_driver_entry_flags': 0x166b9,
    '_driver_entry_size': 0x166b0,
    '_pcm_sample_end': 0x16c20,
    '_pcm_fractional_step': 0x16c24,
    '_pcm_source_step': 0x16c28,
    '_pcm_left_gain': 0x16c3c,
    '_pcm_right_gain': 0x16c40,
})

# Error/printing dependencies remain identified bindings, not reconstructed code.
FUNCTION_ADDRESSES = {'netuninitconnection_': 0x4248f, 'getpacket_': 0x42985, 'processreservedmessage_': 0x432c1, 'netinitconnection_': 0x42319, 'sendpacket_': 0x424ec, 'comsend_': 0x41fce, 'getcrc_': 0x42f73, 'netsend_': 0x41d59, 'simulate_network_interrupt_': 0x42ffc, 'convalloc32_': 0x42fbb, 'sequence_remove_sprite_': 0x10f9f, 'int386_': 0x630b3, 'int386x_': 0x6309a, 'format_listed_sprite_error_': 0x601f3, 'report_listed_sprite_error_': 0x26a03, 'insertspritesect_': 0x508cd, 'insertspritestat_': 0x5096b, 'insert_template_sprite_': 0x508b8, 'record_lookup_error_': 0x26a03, 'memcpy_': 0x63245, 'type_lookup_error_': 0x26a03, 'getpalookup_': 0x5fed7, 'tvlineasm1_': 0x744d0, 'lookup_error_': 0x26a03, 'setverts_': 0x599c5, 'remove_engine_sprite_': 0x50a09, 'inside_': 0x4c88f, 'allocache_': 0x40c73,
                      'printf_': 0x40bb4, 'reportandexit_': 0x40f9e,
                      'lseek_': 0x615b6, 'filelength_': 0x63208, 'close_': 0x6219a, 'outpw_': 0x63320,
                      'kfree_': 0x44791, 'read_': 0x615f7, 'min_': 0x63201,
                      'open_': 0x61368, 'exit_': 0x60353, 'kmalloc_': 0x4478c, 'uninitgroupfile_': 0x4124c, 'drawline16_': 0x548ce}


FUNCTION_ADDRESSES.update({
    'ceilspritehline_': 0x5034d,
    'faketimerhandler_': 0x31ec4,
})
FUNCTION_ADDRESSES.update({'format_sprite_event_error_': 0x601f3,
                           'report_sprite_event_error_': 0x26a03})
FUNCTION_ADDRESSES['update_actor_common_'] = 0x14897

# Menu input accumulators and signed word mouse deltas.
DATA_OFFSETS.update({
    '_menu_mouse_x': 0x1741d6,
    '_menu_mouse_y': 0x1741da,
    '_mouse_dx': 0x7deda,
    '_mouse_dy': 0x7dedc,
})
FUNCTION_ADDRESSES['update_menu_selection_'] = 0x39235


# Synchronization checksum reads these fields through its own typed view.
DATA_OFFSETS.update({
    '_checksum_checksum_table': 0x18f778,
    '_checksum_first_player': 0x19028a,
    '_checksum_hit_sprite_list_head': 0x28811c,
    '_checksum_next_player': 0x18fd78,
    '_checksum_next_sprite_stat': 0x1fbca0,
    '_checksum_player_angle': 0x6308c,
    '_checksum_player_horizon': 0x62f8c,
    '_checksum_player_sector': 0x5acfc,
    '_checksum_player_x': 0x5ad9c,
    '_checksum_player_y': 0x5ad5c,
    '_checksum_player_z': 0x5ad1c,
    '_checksum_random_seed': 0x287e78,
    '_checksum_sprite': 0x2040a0,
    '_checksum_status_right_tenths': 0x6319c,
})

# Gameplay input frames, interpolation snapshots, and recording state.
DATA_OFFSETS.update({
    '_actor_clock': 0x770b8,
    '_connecthead': 0x19028a,
    '_connectpoint2': 0x18fd78,
    '_frame_current_input': 0x5ac8c,
    '_event_queue': 0x1f7fc,
    '_event_write_index': 0x3cdc,
    '_frame_network_enabled': 0x3c98,
    '_frame_old_angle': 0x209fc,
    '_frame_old_height': 0x2cb2c,
    '_frame_old_horizon': 0x2ca2c,
    '_frame_old_x': 0x2caac,
    '_frame_old_y': 0x2caec,
    '_frame_old_z': 0x2ca6c,
    '_frame_player_angle': 0x6308c,
    '_frame_player_height': 0x5ae1c,
    '_frame_player_horizon': 0x62f8c,
    '_frame_player_sector': 0x5acfc,
    '_frame_player_x': 0x5ad9c,
    '_frame_player_y': 0x5ad5c,
    '_frame_player_z': 0x5ad1c,
    '_frame_previous_sector': 0x5acdc,
    '_frame_recorded_input': 0x2db6c,
    '_frame_recording_mode': 0x3cd6,
    '_frame_sprite': 0x2040a0,
    '_frame_sprite_positions': 0x20a2c,
    '_frame_status_mask': 0x3ccb,
    '_headspritestat': 0x28811c,
    '_input_history': 0x55bbc,
    '_input_read_index': 0x770cc,
    '_nextspritestat': 0x1fbca0,
    '_player_count': 0x13ce0,
    '_processed_frame_count': 0x770d4,
    '_recorded_frame_count': 0x770d0,
})
FUNCTION_ADDRESSES.update({
    'checksum_gameplay_state_': 0x33c3f,
    'do_animations_': 0x2eeae,
    'process_gameplay_frame_': 0x2d23e,
    'rotate_network_lead_player_': 0x2f035,
    'update_board_environment_': 0x2a56e,
    'update_interpolations_': 0x34589,
    'update_player_motion_': 0x2b3ed,
})

FUNCTION_ADDRESSES['dispatch_actor_update_'] = 0x14610

# Actor mode-transition dispatcher and original field/callee aliases.
DATA_OFFSETS.update({
    '_actor_mode': 0x7f67f,
    '_previous_mode': 0x7f964,
    '_defer_mode_change': 0x709bc,
    '_actor_sprite_index': 0x7dab8,
    '_actor_state_byte': 0x7e0f8,
    '_actor_delay_byte': 0x7df03,
    '_sprite_x': 0x2040a0,
    '_sprite_y': 0x2040a4,
    '_sprite_sector': 0x2040b8,
    '_sprite_tile': 0x2040ae,
    '_actor_x': 0x799e8,
    '_actor_y': 0x7a1bc,
    '_actor_sector': 0x7d2e4,
    '_actor_tiles': 0x7abc0,
    '_mode_one_tile': 0x7abc2,
    '_mode_two_tile': 0x7abc4,
    '_mode_three_tile': 0x7abc6,
    '_mode_four_tile': 0x7abc8,
    '_mode_five_tile': 0x7abca,
    '_mode_six_tile': 0x7abcc,
    '_actor_profile': 0x7e8cc,
    '_actor_sequence_initial': 0x7e4e2,
})
FUNCTION_ADDRESSES.update({
    'profile_one_mode_one_': 0x15411,
    'profile_one_mode_two_': 0x163f2,
    'profile_one_mode_three_': 0x18a37,
    'profile_one_mode_four_': 0x183ce,
    'profile_one_mode_five_': 0x17da9,
    'profile_one_mode_six_': 0x190aa,
    'profile_two_mode_one_': 0x14b50,
    'profile_two_mode_two_': 0x15e07,
    'profile_two_mode_three_': 0x16aa8,
    'profile_two_mode_four_': 0x1711b,
    'profile_two_mode_five_': 0x17784,
})

FUNCTION_ADDRESSES['__GETDS'] = 0x601d4
FUNCTION_ADDRESSES['memset_'] = 0x61350
FUNCTION_ADDRESSES['fill_byte_pattern_'] = 0x62de0
FUNCTION_ADDRESSES['sopen_'] = 0x6138c


LEAVES['ceilspritehline_'] = (0x7594d, 937)
DATA_OFFSETS.update({
    '_asm1': 0x286aa4,
    '_asm2': 0x286aa8,
    '_asm3': 0x286aac,
    '_globalbufplc': 0x286a90,
    '_globalorientation': 0x286a84,
    '_globalx1': 0x286a80,
    '_globalx2': 0x286a4c,
    '_globaly1': 0x286a50,
    '_globaly2': 0x286a58,
    '_globalypanning': 0x286ac0,
    '_horizlookup': 0x286ac4,
    '_horizycent': 0x286ae0,
    '_horizon_reciprocals': 0x286ac4,
    '_horizon_aspect': 0x286aec,
    '_viewingrange': 0x287e7c,
    '_viewingrange_reciprocal': 0x286bac,
    '_viewingrange_scaled': 0x286b00,
    '_viewingrange_reciprocal_scaled': 0x286b14,
})
FUNCTION_ADDRESSES.update({
    'mhline_': 0x74a80,
    'mhlineskipmodify_': 0x74ad0,
    'thline_': 0x74bf0,
    'thlineskipmodify_': 0x74c40,
})


LEAVES['activate_initial_crushers_'] = (0x65868, 111)
LEAVES['find_crush_sector_'] = (0x658d7, 87)
DATA_OFFSETS.update({
    '_dispatch_crush_banks': 0x174640,
    '_dispatch_crush_silent': 0x13bb0,
    '_dispatch_invalid_bank': 0x13e6,
    '_dispatch_disabled_bank': 0x1406,
    '_lookup_invalid_bank': 0x1429,
    '_lookup_disabled_bank': 0x1441,
})
FUNCTION_ADDRESSES.update({
    'dispatch_crush_error_': 0x26a03,
    'dispatch_crush_activate_': 0x40849,
})
LEAVES['loop_finish_'] = (0x5a86c, 425)
LEAVES['getanimationgoal_'] = (0x545a1, 31)
LEAVES['setanimation_'] = (0x545c0, 117)
DATA_OFFSETS.update({
    '_audio_enabled': 0x171602,
    '_audio_tick': 0x770b8,
    '_audio_last_tick': 0x1714e4,
    '_audio_listener_x': 0x5ad9c,
    '_audio_listener_y': 0x5ad5c,
    '_audio_driver': 0x12cd0,
    '_audio_sources': 0x854dc,
    '_sprite': 0x2040a0,
    '_audio_channels': 0x170608,
    '_animatecnt': 0x3e04,
    '_animateptr': 0x1a234,
    '_animategoal': 0x1b234,
    '_animatevel': 0x1aa34,
    '_animateacc': 0x19a04,
})
FUNCTION_ADDRESSES.update({
    'audio_volume_': 0x34e1b,
    'audio_pan_': 0x34e77,
    'audio_sprite_pan_': 0x34f18,
    'labs_': 0x602c3,
    'audio_set_volume_': 0x62480,
    'audio_set_pan_': 0x6266a,
    'setinterpolation_': 0x344e4,
})
LEAVES['dispatch_ticks_'] = (0x5aa15, 13)
LEAVES['dispatch_period_'] = (0x5aa22, 84)
FUNCTION_ADDRESSES['dispatch_period_'] = 0x35422
LEAVES['dispatch_menu_'] = (0x5ac04, 48)
LEAVES['main_step_d_'] = (0x5ac34, 79)
DATA_OFFSETS.update({
    '_dispatch_mode': 0x772bc,
    '_dispatch_active': 0x77118,
    '_dispatch_play': 0x772b8,
})
FUNCTION_ADDRESSES.update({
    'start_fade_out_': 0x3662e,
    'start_fade_in_': 0x36669,
    'run_palette_fade_': 0x365ee,
    'check_fade_out_': 0x366aa,
    'check_palette_fade_input_': 0x36601,
    'dispatch_prepare_': 0x35476,
    'dispatch_poll_': 0x35545,
    'dispatch_command_': 0x3a148,
    'game_loop_': 0x3b496,
    'dispatch_menu_': 0x35604,
})
LEAVES['game_loop_'] = (0x60a96, 371)
DATA_OFFSETS.update({
    '_loop_running': 0x3ce9,
    '_loop_exit': 0x6793d,
    '_loop_candidate': 0x7dee4,
    '_loop_request_a': 0x3be6,
    '_loop_request_b': 0x2bdc,
    '_loop_candidate_b': 0x7dee6,
    '_loop_toggle_a': 0x2297,
    '_loop_toggle_b': 0x2299,
    '_loop_skip_neighbors': 0x2bfa,
    '_loop_sector': 0x5acfc,
    '_loop_scale': 0x3cfa,
    '_loop_last_tick': 0x202c,
    '_loop_queue_read': 0x770cc,
    '_loop_queue_write': 0x770c4,
    '_loop_updates': 0x7a994,
    '_main_state_b': 0x3cee,
    '_totalclock': 0x287e88,
    '_sector': 0x27c3a0,
    '_wall': 0x2310a0,
})
FUNCTION_ADDRESSES.update({
    'loop_poll_': 0x111a1,
    'loop_process_': 0x2d23e,
    'loop_special_': 0x109f9,
    'loop_mark_': 0x2949c,
    'loop_render_': 0x14133,
    'loop_timing_': 0x2c48d,
    'loop_finish_': 0x3526c,
})
LEAVES['is_crush_sector_'] = (0x652cb, 70)
LEAVES['clear_crush_bank_'] = (0x65311, 206)
DATA_OFFSETS.update({
    '_crush_num_sectors': 0x289154,
    '_crush_sectors': 0x27c3a0,
    '_crush_invalid_sector_text': 0x1368,
    '_crush_banks': 0x174640,
    '_crush_invalid_bank_text': 0x1387,
})
FUNCTION_ADDRESSES.update({
    'crush_report_error_': 0x26a03,
})
LEAVES['init_object_sequences_'] = (0x60c09, 18114)
DATA_OFFSETS['_object_sequence_definitions'] = 0x6807c
LEAVES['main_load_selection_'] = (0x60a04, 146)
DATA_OFFSETS.update({
    '_main_resource': 0x1e5ac,
    '_selection_names': 0x2041,
    '_selection_terminator': 0x135c,
    '_selection_extension': 0x1361,
    '_selection_scan': 0x7f87e,
    '_selection_current': 0x7f87d,
})
FUNCTION_ADDRESSES.update({
    'strcpy_': 0x60333,
    'stricmp_': 0x62d95,
    'strcat_': 0x60223,
})
LEAVES['main_run_'] = (0x6094d, 183)
DATA_OFFSETS.update({
    '_network_enabled': 0x3c98,
    '_network_settings': 0x3c99,
    '_engine_1ed1a0': 0x1ed1a0,
    '_engine_1ed1a2': 0x1ed1a2,
    '_engine_289150': 0x289150,
    '_art_archive_filename': 0x131c,
    '_slime_allocation_error': 0x1329,
    '_shutdown_network': 0x13ba8,
    '_shutdown_b': 0x13ba9,
    '_shutdown_c': 0x13baa,
    '_shutdown_d': 0x13bab,
    '_shutdown_e': 0x13bac,
    '_shutdown_video': 0x13bad,
    '_shutdown_group': 0x13bae,
    '_shutdown_h': 0x13baf,
    '_shutdown_message': 0x1348,
})
FUNCTION_ADDRESSES.update({
    'uninitmultiplayers_': 0x4164f,
    'network_init_return_': 0x4164e,
    'shutdown_serial_network_': 0x41cde,
    'shutdown_step_b_': 0x34bf6,
    'shutdown_step_c_': 0x37a68,
    'shutdown_step_d_': 0x34860,
    'shutdown_step_e_': 0x2f258,
    'uninitengine_': 0x4b390,
    'uninitgroupfile_': 0x4124c,
    'shutdown_step_h_': 0x380b4,
    'printf_': 0x40bb4,
})
LEAVES['main_prepare_callback_'] = (0x35610, 28)
DATA_OFFSETS['_main_cleanup_message'] = 4
LEAVES['main_'] = (0x3562c, 244)
DATA_OFFSETS.update({
    '_main_group_name': 0x30,
    '_main_load_error': 0x3a,
    '_main_default_selection': 0x50,
    '_main_resource': 0x1e5ac,
    '_main_indices': 0x7d2e2,
    '_main_records': 0x78a3c,
    '_main_before_players': 0x770d0,
    '_main_state_a': 0x3cea,
    '_main_state_b': 0x3cee,
    '_main_state_c': 0x770d4,
    '_main_finished': 0x3e08,
})
FUNCTION_ADDRESSES.update({
    'main_prepare_': 0x40c0d,
    'main_init_sequences_': 0x3b609,
    'initgroupfile_': 0x4105b,
    'main_get_selection_': 0x37524,
    'main_load_selection_': 0x3b404,
    'main_report_': 0x26a03,
    'main_step_a_': 0x3b272,
    'main_step_b_': 0x1e91a,
    'main_install_resource_': 0x27a8c,
    'main_step_c_': 0x383d2,
    'main_initialize_player_': 0x2e14f,
    'main_reset_timer_': 0x4c0b0,
    'main_step_d_': 0x35634,
    'main_step_e_': 0x4367c,
    'main_step_f_': 0x38a16,
    'main_run_': 0x3b34d,
})
CODE_OFFSETS.update({
    'main_prepare_callback_': 0x10,
})


LEAVES['dispatch_prepare_'] = (0x5aa76, 207)
LEAVES['dispatch_poll_'] = (0x5ab45, 191)
LEAVES['setinterpolation_'] = (0x59ae4, 70)
LEAVES['stopinterpolation_'] = (0x59b2a, 95)
LEAVES['updateinterpolations_'] = (0x59b89, 35)
LEAVES['dointerpolations_'] = (0x59bac, 94)
LEAVES['restoreinterpolations_'] = (0x59c0a, 35)
DATA_OFFSETS.update({
    '_audio_enabled': 0x171602,
    '_audio_tick': 0x770b8,
    '_audio_last_tick': 0x1714e4,
    '_audio_listener_x': 0x5ad9c,
    '_audio_listener_y': 0x5ad5c,
    '_audio_driver': 0x12cd0,
    '_audio_sources': 0x854dc,
    '_sprite': 0x2040a0,
    '_audio_channels': 0x170608,
    '_totalclock': 0x287e88,
    '_status_minimum_width': 0x7ded8,
    '_status_depletion_sound': 0x514,
    '_active_status_format': 0x51e,
    '_depleted_status_message': 0x52a,
    '_status_message_buffer': 0x1df6c,
    '_viewed_player': 0x3cfa,
    '_player_status_sprite': 0x62f2c,
    '_presentation_width': 0x287e90,
    '_presentation_height': 0x287e8c,
    '_numinterpolations': 0x3cf2,
    '_startofdynamicinterpolations': 0x3cf6,
    '_smoothratio': 0x770bc,
    '_curipos': 0x2cb6c,
    '_oldipos': 0x1f9fc,
    '_bakipos': 0x1e7fc,
})
FUNCTION_ADDRESSES.update({
    'audio_volume_': 0x34e1b,
    'audio_pan_': 0x34e77,
    'audio_sprite_pan_': 0x34f18,
    'labs_': 0x602c3,
    'audio_set_volume_': 0x62480,
    'audio_set_pan_': 0x6266a,
    'dispatch_ticks_': 0x35415,
    'presentation_reset_': 0x36246,
    'presentation_input_': 0x3625c,
    'presentation_sound_': 0x34f79,
    'presentation_stop_sound_': 0x34c82,
    'wallmost_': 0x5e824,
    'wallmost_flat_height_': 0x5e864,
    'wallmost_floor_height_': 0x5e86e,
    'wallmost_slope_geometry_': 0x5e893,
    'wallmost_slope_length_': 0x5e971,
    'wallmost_left_ray_': 0x5e9c6,
    'wallmost_slope_coefficient_': 0x5ea56,
    'wallmost_left_height_': 0x5eaaa,
    'wallmost_right_ray_': 0x5eb98,
    'wallmost_right_height_': 0x5ec3f,
    'wallmost_clip_flags_': 0x5ecc4,
    'wallmost_fill_clipped_': 0x5eddb,
    'wallmost_check_bottom_': 0x5ee1d,
    'wallmost_clip_top_': 0x5ee3d,
    'wallmost_fill_top_': 0x5ef3e,
    'wallmost_clip_bottom_': 0x5ef7d,
    'wallmost_fill_bottom_': 0x5f0a6,
    'wallmost_interpolate_': 0x5f0e7,
    'wallmost_read_flags_': 0x5f1ed,
    'wallmost_restore_': 0x5f1f1,
    'owallmost_': 0x5e350,
    'owallmost_fill_clipped_': 0x5e460,
    'owallmost_check_bottom_': 0x5e4a2,
    'owallmost_clip_top_': 0x5e4c2,
    'owallmost_fill_top_': 0x5e597,
    'owallmost_clip_bottom_': 0x5e5d6,
    'owallmost_fill_bottom_': 0x5e6da,
    'owallmost_interpolate_': 0x5e717,
    'owallmost_return_': 0x5e818,
    'ceilscan_': 0x478b5,
    'ceilscan_check_height_': 0x478f7,
    'ceilscan_animate_tile_': 0x4792a,
    'ceilscan_require_tile_': 0x4794a,
    'ceilscan_touch_tile_': 0x4797f,
    'ceilscan_flat_axes_': 0x479f7,
    'ceilscan_wall_axes_': 0x47a50,
    'ceilscan_wall_length_': 0x47ad4,
    'ceilscan_project_axes_': 0x47af0,
    'grouscan_': 0x5f1f8,
    'grouscan_select_floor_': 0x5f273,
    'grouscan_select_tile_': 0x5f2c3,
    'grouscan_require_tile_': 0x5f2e7,
    'grouscan_touch_tile_': 0x5f31e,
    'grouscan_restore_stack_': 0x5fed0,
    'florscan_': 0x47f0c,
    'florscan_check_height_': 0x47f50,
    'florscan_touch_tile_': 0x47f7e,
    'florscan_load_tile_': 0x47ff2,
    'florscan_set_visibility_': 0x48008,
    'florscan_flat_axes_': 0x4804d,
    'florscan_wall_axes_': 0x480a6,
    'florscan_wall_length_': 0x4812a,
    'florscan_project_axes_': 0x48146,
    'florscan_texture_': 0x48272,
    'florscan_flip_x_': 0x48321,
    'florscan_flip_y_': 0x48357,
    'florscan_begin_spans_': 0x4838b,
    'florscan_scan_column_': 0x4849d,
    'florscan_empty_column_': 0x4852a,
    'florscan_test_column_': 0x48565,
    'florscan_finish_spans_': 0x4856e,
    'ceilscan_texture_': 0x47c1c,
    'ceilscan_flip_x_': 0x47cc7,
    'ceilscan_flip_y_': 0x47cfd,
    'ceilscan_begin_spans_': 0x47d31,
    'ceilscan_scan_column_': 0x47e30,
    'ceilscan_empty_column_': 0x47ebe,
    'ceilscan_test_column_': 0x47ee2,
    'ceilscan_finish_spans_': 0x47eeb,
    'ceilscan_run_timer_': 0x47eff,
    'ceilscan_restore_stack_': 0x47f04,
    'hline_': 0x4a7f3,
    'sethlinesizes_': 0x73ff0,
    'hline_planar_': 0x4a904,
    'hline_next_plane_': 0x4a9b6,
    'hlineasm4_': 0x74150,
    'setuphlineasm4_': 0x74110,
    'clearview_': 0x5cd99,
    'clearview_restore_': 0x4bb05,
    'clearview_stereo_row_': 0x5ce0c,
    'clearview_check_stereo_row_': 0x5cea1,
    'clearview_check_planar_': 0x5ceb2,
    'clearview_linear_': 0x5d00c,
    'clearview_service_timer_': 0x5d07e,
    'rotatesprite_': 0x57181,
    'animateoffs_': 0x50758,
    'draw_rotated_sprite_': 0x573ac,
    'end_rotated_sprite_': 0x573a3,
    'next_rotated_sprite_': 0x57377,
    'advance_permanent_tail_': 0x5738a,
    'nextpage_': 0x4b496,
})
CODE_OFFSETS.update({
    '_presentation_durations': 0x247bb,
    '_presentation_pictures': 0x247d9,
})


LEAVES['presentation_reset_'] = (0x5b846, 22)
LEAVES['float_to_i32_'] = (0x994c4, 10)
LEAVES['float_to_u32_'] = (0x994ce, 10)
LEAVES['float_to_i16_'] = (0x994d8, 10)
LEAVES['float_to_u16_'] = (0x994e2, 10)
LEAVES['float_to_i8_'] = (0x994ec, 10)
LEAVES['float_to_u8_'] = (0x994f6, 10)
LEAVES['presentation_input_'] = (0x5b85c, 169)
LEAVES['ksqrt_'] = (0x72038, 54)
LEAVES['initksqrt_'] = (0x720aa, 144)
LEAVES['pushmove_'] = (0x794dd, 999)
LEAVES['copytilepiece_'] = (0x7213a, 336)
LEAVES['preparemirror_'] = (0x82c56, 712)
LEAVES['load_art_files_'] = (0x71346, 752)
LEAVES['wallmost_'] = (0x83e24, 64)
LEAVES['wallmost_flat_height_'] = (0x83e64, 10)
LEAVES['wallmost_floor_height_'] = (0x83e6e, 37)
LEAVES['wallmost_slope_geometry_'] = (0x83e93, 222)
LEAVES['wallmost_slope_length_'] = (0x83f71, 85)
LEAVES['wallmost_left_ray_'] = (0x83fc6, 144)
LEAVES['wallmost_slope_coefficient_'] = (0x84056, 84)
LEAVES['wallmost_left_height_'] = (0x840aa, 238)
LEAVES['wallmost_right_ray_'] = (0x84198, 167)
LEAVES['wallmost_right_height_'] = (0x8423f, 133)
LEAVES['wallmost_clip_flags_'] = (0x842c4, 279)
LEAVES['wallmost_fill_clipped_'] = (0x843db, 66)
LEAVES['wallmost_check_bottom_'] = (0x8441d, 32)
LEAVES['wallmost_clip_top_'] = (0x8443d, 257)
LEAVES['wallmost_fill_top_'] = (0x8453e, 63)
LEAVES['wallmost_clip_bottom_'] = (0x8457d, 297)
LEAVES['wallmost_fill_bottom_'] = (0x846a6, 65)
LEAVES['wallmost_interpolate_'] = (0x846e7, 262)
LEAVES['wallmost_read_flags_'] = (0x847ed, 4)
LEAVES['wallmost_restore_'] = (0x847f1, 7)
LEAVES['owallmost_'] = (0x83950, 272)
LEAVES['owallmost_fill_clipped_'] = (0x83a60, 66)
LEAVES['owallmost_check_bottom_'] = (0x83aa2, 32)
LEAVES['owallmost_clip_top_'] = (0x83ac2, 213)
LEAVES['owallmost_fill_top_'] = (0x83b97, 63)
LEAVES['owallmost_clip_bottom_'] = (0x83bd6, 260)
LEAVES['owallmost_fill_bottom_'] = (0x83cda, 61)
LEAVES['owallmost_interpolate_'] = (0x83d17, 257)
LEAVES['owallmost_return_'] = (0x83e18, 12)
LEAVES['ceilscan_'] = (0x6ceb5, 66)
LEAVES['ceilscan_check_height_'] = (0x6cef7, 51)
LEAVES['ceilscan_animate_tile_'] = (0x6cf2a, 32)
LEAVES['ceilscan_require_tile_'] = (0x6cf4a, 53)
LEAVES['ceilscan_touch_tile_'] = (0x6cf7f, 120)
LEAVES['ceilscan_flat_axes_'] = (0x6cff7, 89)
LEAVES['ceilscan_wall_axes_'] = (0x6d050, 132)
LEAVES['ceilscan_wall_length_'] = (0x6d0d4, 28)
LEAVES['ceilscan_project_axes_'] = (0x6d0f0, 300)
DATA_OFFSETS.update({
    '_slope_view_axis_x': 0x286a78,
    '_slope_view_axis_y': 0x286a7c,
})
LEAVES['grouscan_wall_vector_'] = (0x84951, 71)
LEAVES['grouscan_wall_length_'] = (0x84998, 61)
LEAVES['grouscan_inverse_length_'] = (0x849d5, 61)
LEAVES['grouscan_scale_wall_vector_'] = (0x84a12, 86)
LEAVES['grouscan_'] = (0x847f8, 123)
LEAVES['grouscan_select_floor_'] = (0x84873, 80)
LEAVES['grouscan_select_tile_'] = (0x848c3, 36)
LEAVES['grouscan_require_tile_'] = (0x848e7, 55)
LEAVES['grouscan_touch_tile_'] = (0x8491e, 51)
LEAVES['florscan_'] = (0x6d50c, 68)
LEAVES['florscan_check_height_'] = (0x6d550, 46)
LEAVES['florscan_touch_tile_'] = (0x6d57e, 116)
LEAVES['florscan_load_tile_'] = (0x6d5f2, 22)
LEAVES['florscan_set_visibility_'] = (0x6d608, 69)
LEAVES['florscan_flat_axes_'] = (0x6d64d, 89)
LEAVES['florscan_wall_axes_'] = (0x6d6a6, 132)
LEAVES['florscan_wall_length_'] = (0x6d72a, 28)
LEAVES['florscan_project_axes_'] = (0x6d746, 300)
LEAVES['florscan_texture_'] = (0x6d872, 175)
LEAVES['florscan_flip_x_'] = (0x6d921, 54)
LEAVES['florscan_flip_y_'] = (0x6d957, 52)
LEAVES['florscan_begin_spans_'] = (0x6d98b, 274)
LEAVES['florscan_scan_column_'] = (0x6da9d, 141)
LEAVES['florscan_empty_column_'] = (0x6db2a, 59)
LEAVES['florscan_test_column_'] = (0x6db65, 9)
LEAVES['florscan_finish_spans_'] = (0x6db6e, 24)
LEAVES['ceilscan_texture_'] = (0x6d21c, 171)
LEAVES['ceilscan_flip_x_'] = (0x6d2c7, 54)
LEAVES['ceilscan_flip_y_'] = (0x6d2fd, 52)
LEAVES['ceilscan_begin_spans_'] = (0x6d331, 255)
LEAVES['ceilscan_scan_column_'] = (0x6d430, 142)
LEAVES['ceilscan_empty_column_'] = (0x6d4be, 36)
LEAVES['ceilscan_test_column_'] = (0x6d4e2, 9)
LEAVES['ceilscan_finish_spans_'] = (0x6d4eb, 20)
LEAVES['ceilscan_run_timer_'] = (0x6d4ff, 5)
LEAVES['ceilscan_restore_stack_'] = (0x6d504, 8)
LEAVES['hline_'] = (0x6fdf3, 273)
LEAVES['hline_planar_'] = (0x6ff04, 178)
LEAVES['hline_next_plane_'] = (0x6ffb6, 114)
LEAVES['clearview_'] = (0x82399, 115)
LEAVES['clearview_stereo_row_'] = (0x8240c, 149)
LEAVES['clearview_check_stereo_row_'] = (0x824a1, 17)
LEAVES['clearview_check_planar_'] = (0x824b2, 346)
LEAVES['clearview_linear_'] = (0x8260c, 114)
LEAVES['clearview_service_timer_'] = (0x8267e, 10)
LEAVES['clearallviews_'] = (0x826aa, 106)
LEAVES['clearallviews_fill_dwords_'] = (0x82714, 7)
LEAVES['clearallviews_dispatch_backend_'] = (0x8271b, 26)
LEAVES['clearallviews_vga_planes_'] = (0x82735, 26)
LEAVES['clearallviews_paged_display_'] = (0x8274f, 95)
LEAVES['clearallviews_linear_frame_'] = (0x827ae, 29)
LEAVES['clearallviews_port_3cd_banks_'] = (0x827cb, 34)
LEAVES['clearallviews_graphics_controller_banks_'] = (0x827ed, 41)
LEAVES['clearallviews_crtc_banks_'] = (0x82816, 39)
LEAVES['clearallviews_service_timer_'] = (0x8283d, 10)
LEAVES['prepwall_'] = (0x6cb1e, 300)
LEAVES['prepwall_more_columns_'] = (0x6cc4a, 233)
LEAVES['prepwall_last_pair_'] = (0x6cd33, 141)
LEAVES['prepwall_last_column_'] = (0x6cdc0, 245)
LEAVES['transmaskwallscan_'] = (0x6f3d1, 440)
LEAVES['completemirror_'] = (0x82f1e, 1192)
LEAVES.update({'init_fpu_callbacks_': (0x89c00, 49), 'check_fpu_callbacks_': (0x89c31, 10)})
LEAVES['run_menu_loop_'] = (0x5ec4c, 266)
LEAVES['wallfront_'] = (0x6a913, 5)
LEAVES['wallfront_geometry_'] = (0x6a918, 527)
LEAVES['cansee_'] = (0x76333, 482)
LEAVES['draw_ega_text_'] = (0x7b42c, 690)
LEAVES['draw_screen_text_'] = (0x7b6de, 519)
LEAVES['rotatesprite_'] = (0x7c781, 555)
LEAVES['makepalookup_'] = (0x7e9b4, 462)
LEAVES['getclosestcol_'] = (0x7ed6c, 478)
LEAVES['initialize_color_lookup_'] = (0x7eb82, 490)
LEAVES['set_vga_vertical_timing_'] = (0x7efc5, 403)
LEAVES['loadtile_'] = (0x7110d, 385)
LEAVES['setviewtotile_'] = (0x828f4, 377)
LEAVES['setviewback_'] = (0x82a6d, 309)
LEAVES['getzsofslope_'] = (0x8367a, 301)
LEAVES['setbrightness_'] = (0x7f1ee, 318)
LEAVES['rintersect_'] = (0x77d2c, 246)
LEAVES['apply_projectile_hit_'] = (0x38715, 290)
LEAVES['update_projectiles_'] = (0x38837, 651)
DATA_OFFSETS.update({
    '_projectile_list': 0x7053c,
    '_projectile_player_sprite': 0x62f2c,
    '_projectile_sector': 0x2040b8,
    '_projectile_owner': 0x2040be,
    '_projectile_lotag': 0x2040c6,
    '_projectile_hitag': 0x2040c8,
    '_projectile_xvel': 0x2040c0,
    '_projectile_yvel': 0x2040c2,
    '_projectile_zvel': 0x2040c4,
    '_projectile_x': 0x2040a0,
    '_projectile_y': 0x2040a4,
    '_projectile_z': 0x2040a8,
    '_projectile_ticks': 0x7a994,
    '_projectile_player_x': 0x5ad9c,
    '_projectile_player_y': 0x5ad5c,
    '_projectile_player_z': 0x5ad1c,
    '_projectile_player_hit_x': 0x7097c,
    '_projectile_player_hit_y': 0x7093c,
    '_projectile_player_hit_timer': 0x6f89c,
    '_projectile_selected_weapon': 0x2be2,
    '_projectile_close_hit_tile': 0x2be6,
    '_projectile_player_mode': 0x62f1c,
    '_projectile_extra_high': 0x2040cb,
})
LEAVES['move_actor_'] = (0x3ecb2, 326)
LEAVES['update_proximity_sprites_'] = (0x358ca, 361)
LEAVES['update_sprite_sequence_state_'] = (0x35a33, 477)
LEAVES['spawn_counted_player_effect_'] = (0x35ff9, 374)
LEAVES['check_teleport_terminals_'] = (0x3939f, 334)
LEAVES['update_board_7_script_'] = (0x43bd1, 361)
LEAVES['update_board_5_script_'] = (0x43a1d, 435)
LEAVES['save_build_map_'] = (0x6f71a, 378)
LEAVES['load_build_map_'] = (0x6f589, 401)
LEAVES['getceilzofslope_'] = (0x83470, 261)
LEAVES['getflorzofslope_'] = (0x83575, 261)
LEAVES['lintersect_'] = (0x77c1d, 271)
LEAVES['shutdown_video_engine_'] = (0x70990, 236)
LEAVES['readpixel16_'] = (0x71893, 213)
LEAVES['squarerotatetile_'] = (0x82ba2, 180)
LEAVES['rotatepoint_'] = (0x7997c, 146)
LEAVES['doanimations_'] = (0x544ae, 243)
DATA_OFFSETS.update({
    '_presentation_keys': 0x6793c,
    '_presentation_mouse_x': 0x7deda,
    '_presentation_mouse_y': 0x7dedc,
    '_presentation_buttons': 0x7dee2,
    '_presentation_previous_buttons': 0x173d34,
    '_sqrtable': 0x1dfa60,
    '_animatecnt': 0x3e04,
    '_animateptr': 0x1a234,
    '_animategoal': 0x1b234,
    '_animatevel': 0x1aa34,
    '_animateacc': 0x19a04,
})
FUNCTION_ADDRESSES.update({
    '__STOSB': 0x62de0,
    'presentation_reset_': 0x36246,
    'readmousexy_': 0x54424,
    'animation_prestep_': 0x37ee0,
    'stopinterpolation_': 0x3452a,
})


LEAVES['getangle_'] = (0x71f4c, 236)
LEAVES['validate_key_binding_'] = (0x5f9b0, 124)
LEAVES['run_key_binding_menu_'] = (0x5fa92, 458)
LEAVES.update({
    'env_scan_strings_': (0x93cd4, 40),
    'env_allocate_and_copy_': (0x93cfc, 92),
    'env_finish_vector_': (0x93d58, 37),
    'env_free_strings_': (0x93d7d, 7),
    'env_restore_registers_': (0x93d84, 9),
})
LEAVES['advance_menu_animation_'] = (0x5e6c7, 124)
LEAVES['select_vesa_draw_page_'] = (0x6977c, 164)
LEAVES['cache_menu_tiles_'] = (0x5ea88, 137)
LEAVES['draw_weapon_overlay_'] = (0x5d595, 169)
LEAVES['teleport_sprite_'] = (0x53fec, 182)
LEAVES['restore_board_actor_sprites_'] = (0x4bd49, 698)
DATA_OFFSETS.update({
    '_restored_sprite': 0x2040a0,
    '_saved_actor_board': 0x7eac1,
    '_saved_actor_mode': 0x7f67f,
    '_saved_actor_active': 0x7ecb6,
    '_restored_current_board': 0x7f87e,
    '_restored_actor_sprite': 0x7dab8,
    '_restored_sprite_actor': 0x709dc,
    '_restored_tile_height': 0x1f4020,
    '_restored_actor_tiles': 0x7abc0,
    '_inactive_actor_tiles': 0x68080,
    '_saved_actor_x': 0x772c4,
    '_saved_actor_y': 0x772c8,
    '_saved_actor_z': 0x772cc,
    '_restored_actor_z_offset': 0x79214,
    '_restored_sector_floor': 0x27c3a8,
    '_restored_sprite_position': 0x20a2c,
    '_restored_sprite_interpolated': 0x1ecfa0,
    '_restore_actor_error_buffer': 0x67e3c,
    '_restore_actor_sector_error': 0x3e0,
    '_restore_template_cstat': 0x2a9d,
    '_restore_template_angle': 0x2aa8,
    '_restore_template_status': 0x2ab2,
    '_restore_template_hitag': 0x2ab6,
    '_restore_template_xvel': 0x2aaa,
    '_restore_template_yvel': 0x2aac,
    '_restore_template_zvel': 0x2aae,
    '_restore_template_owner': 0x2ab0,
    '_restore_template_shade': 0x2a9f,
    '_restore_template_palette': 0x2aa0,
    '_restore_template_clip_distance': 0x2aa1,
    '_restore_template_xrepeat': 0x2aa2,
    '_restore_template_yrepeat': 0x2aa3,
    '_restore_template_xoffset': 0x2aa4,
    '_restore_template_yoffset': 0x2aa5,
})
LEAVES['apply_sprite_blast_'] = (0x3633a, 532)
DATA_OFFSETS.update({
    '_blast_horizontal_scale': 0xf8,
    '_blast_vertical_scale': 0xfc,
    '_blast_vertical_limit': 0x100,
    '_blast_vertical_velocity': 0x104,
    '_blast_player_x': 0x5ad9c,
    '_blast_player_y': 0x5ad5c,
    '_blast_sprite_actor': 0x709dc,
    '_blast_next_sprite_status': 0x1fbca0,
    '_blast_sprite_x': 0x2040a0,
    '_blast_sprite_y': 0x2040a4,
    '_blast_sprite_cstat': 0x2040ac,
    '_blast_sprite_tile': 0x2040ae,
    '_blast_sprite_xrepeat': 0x2040b2,
    '_blast_sprite_xvel': 0x2040c0,
    '_blast_sprite_yvel': 0x2040c2,
    '_blast_sprite_zvel': 0x2040c4,
    '_blast_sprite_lotag': 0x2040c6,
    '_blast_head_sprite_status': 0x28811c,
})
LEAVES['update_palette_fade_'] = (0x5bcf2, 574)
DATA_OFFSETS.update({
    '_palette_fade_up': 0x173d14,
    '_palette_fade_down': 0x173d18,
    '_palette_tint_a_ticks': 0x173d1c,
    '_palette_tint_b_ticks': 0x173d28,
    '_palette_tint_c_ticks': 0x173d20,
    '_palette_fade_step': 0x173d24,
    '_palette_fade_last_tick': 0x173d2c,
    '_palette_tint_a': 0x171614,
    '_palette_tint_b': 0x172214,
    '_palette_tint_c': 0x173114,
})
LEAVES['run_recorded_session_'] = (0x53950, 475)
LEAVES['synchronize_network_players_'] = (0x590f0, 335)
LEAVES['rotate_network_lead_player_'] = (0x54635, 457)
DATA_OFFSETS.update({
    '_rotate_network_enabled': 0x3c98,
    '_rotate_first_player': 0x19028a,
    '_rotate_next_player': 0x18fd78,
    '_rotate_local_player': 0x13ce2,
    '_rotate_player_input_word': 0x5ac8f,
    '_rotate_current_a': 0x5ac3c,
    '_rotate_current_b': 0x5ac3d,
    '_rotate_current_c': 0x5ac3e,
    '_rotate_current_word': 0x5ac3f,
    '_rotate_previous_a': 0x55b6c,
    '_rotate_previous_b': 0x55b6d,
    '_rotate_previous_c': 0x55b6e,
    '_rotate_previous_word': 0x55b6f,
    '_rotate_local_a': 0x7def9,
    '_rotate_local_b': 0x7defa,
    '_rotate_local_c': 0x7defb,
    '_rotate_local_word': 0x7defc,
    '_rotate_saved_local_a': 0x7def4,
    '_rotate_saved_local_b': 0x7def5,
    '_rotate_saved_local_c': 0x7def6,
    '_rotate_saved_local_word': 0x7def7,
    '_rotate_actor_clock': 0x770b8,
    '_rotate_event_read': 0x3ce4,
    '_rotate_event_state': 0x3ce0,
    '_rotate_event_write': 0x3cdc,
    '_rotate_saved_clock': 0x3cee,
    '_rotate_last_tick': 0x3cea,
    '_rotate_lead_text': 0x7aa70,
    '_rotate_remote_lead_format': 0x5c6,
    '_rotate_lead_message': 0x7aa70,
    '_rotate_local_lead_message': 0x5b4,
    '_rotate_lead_text_length': 0x7f874,
    '_rotate_text_deadline': 0x7709c,
})
DATA_OFFSETS.update({
    '_sync_player_count': 0x13ce0,
    '_sync_local_player': 0x13ce2,
    '_sync_packet': 0x1d92c,
    '_sync_packet_ready_stage': 0x1d92d,
    '_sync_peer_ready_stage': 0x20a1c,
    '_sync_next_player': 0x18fd78,
    '_sync_first_player': 0x19028a,
})
LEAVES['finalize_board_state_'] = (0x59811, 723)
DATA_OFFSETS.update({
    '_final_player_sprite': 0x62f2c,
    '_final_sector_seed': 0x1d12c,
    '_final_sector_queue': 0x1d12a,
    '_final_wall_first': 0x27c3a0,
    '_final_wall_count': 0x27c3a2,
    '_final_sector_lotag': 0x27c3c2,
    '_final_ceiling_tile': 0x27c3b0,
    '_final_floor_tile': 0x27c3b8,
    '_final_wall_tile': 0x2310b0,
    '_final_wall_overlay': 0x2310b2,
    '_final_wall_lotag': 0x2310ba,
    '_final_tile_cache': 0x1ffca0,
    '_final_sectors_before': 0x1ec69f,
    '_final_walls_before': 0x1ec91f,
    '_final_sprites_before': 0x1ecf9f,
    '_final_sectors_visible': 0x1ec6a0,
    '_final_walls_visible': 0x1ec920,
    '_final_sprites_visible': 0x1ecfa0,
    '_final_visibility_dirty': 0x2891d8,
    '_final_walls': 0x2310a0,
})
LEAVES['update_sprite_view_'] = (0x4f92b, 579)
DATA_OFFSETS.update({
    '_temporary_view_sprites': 0x2710a0,
    '_view_tile_animation_flags': 0x1ed3a0,
    '_view_interpolation_modes': 0x3ccb,
    '_view_previous_positions': 0x20a2c,
    '_view_interpolation_fraction': 0x770bc,
    '_view_interpolation_clock': 0x770d4,
    '_view_sprite_count': 0x287e84,
    '_view_sector_ceiling_flags': 0x27c3ac,
    '_view_sector_ceiling_shade': 0x27c3b4,
    '_view_sector_floor_shade': 0x27c3bc,
})
LEAVES['initialize_board_entry_'] = (0x5374f, 293)
LEAVES['board_entry_palette_1_'] = (0x53874, 26)
LEAVES['board_entry_palette_2_'] = (0x5388e, 26)
LEAVES['board_entry_palette_3_'] = (0x538a8, 26)
LEAVES['board_entry_palette_4_'] = (0x538c2, 23)
LEAVES['board_entry_palette_5_'] = (0x538d9, 23)
LEAVES['board_entry_palette_6_'] = (0x538f0, 23)
LEAVES['board_entry_palette_7_'] = (0x53907, 23)
LEAVES['board_entry_default_palette_'] = (0x5391e, 50)
DATA_OFFSETS.update({
    '_board_player_sprites': 0x2040a0,
    '_board_player_sprite': 0x62f2c,
    '_board_player_sector': 0x5acfc,
    '_board_player_angle': 0x6308c,
    '_board_player_x': 0x5ad9c,
    '_board_player_y': 0x5ad5c,
    '_board_player_z': 0x5ad1c,
    '_board_player_positions': 0x20a2c,
    '_board_sprite_visibility': 0x1ecfa0,
    '_board_player_palette': 0x1df6c,
    '_board_player_ramp': 0x1e02b,
})
DATA_OFFSETS.update({
    '_playback_view_key': 0x3cab,
    '_playback_mode_key': 0x3caa,
    '_playback_timer_enabled': 0x3ce9,
    '_playback_pending_time': 0x3cd6,
    '_playback_last_tick': 0x3cea,
    '_playback_saved_clock': 0x3cee,
    '_playback_listener': 0x3cfa,
    '_playback_first_player': 0x19028a,
    '_playback_next_player': 0x18fd78,
    '_playback_actor_clock': 0x770b8,
    '_playback_frame_count': 0x770d0,
    '_playback_keys': 0x6793c,
    '_playback_player_mode': 0x62f1c,
    '_playback_board_name': 0x1e5ac,
    '_recorded_input_a': 0x2db6c,
    '_recorded_input_b': 0x2db6d,
    '_recorded_input_c': 0x2db6e,
    '_recorded_input_word': 0x2db6f,
    '_playback_input_a': 0x5ac3c,
    '_playback_input_b': 0x5ac3d,
    '_playback_input_c': 0x5ac3e,
    '_playback_input_word': 0x5ac3f,
    '_playback_quit': 0x6793d,
})
LEAVES['find_spawn_position_'] = (0x53bfc, 507)
DATA_OFFSETS.update({
    '_spawn_hitag': 0x27c3c4,
    '_spawn_lotag': 0x27c3c2,
    '_spawn_floor_flags': 0x27c3ae,
    '_spawn_first_wall': 0x27c3a0,
    '_spawn_wall_count': 0x27c3a2,
    '_spawn_ceiling': 0x27c3a4,
    '_spawn_floor': 0x27c3a8,
    '_spawn_wall_x': 0x2310a0,
    '_spawn_wall_y': 0x2310a4,
})
LEAVES['resolve_teleport_destination_'] = (0x53df7, 501)
DATA_OFFSETS.update({
    '_teleport_sound_name': 0x5a8,
    '_teleport_sectors': 0x1ccac,
    '_teleport_count': 0x7dece,
    '_teleport_wall_x': 0x2310a0,
    '_teleport_wall_y': 0x2310a4,
    '_teleport_wall_next': 0x2310a8,
    '_teleport_wall_link': 0x2310ac,
    '_teleport_sector_wall_starts': 0x27c3a0,
    '_teleport_sector_wall_counts': 0x27c3a2,
    '_teleport_sector_floors': 0x27c3a8,
    '_teleport_sector_tags': 0x27c3c4,
})
LEAVES['sectors_share_portal_'] = (0x549ce, 157)
LEAVES['preload_game_tiles_'] = (0x6074b, 295)
LEAVES['confirm_menu_action_'] = (0x5f6ce, 89)
LEAVES['confirm_reset_key_bindings_'] = (0x5fa43, 79)
LEAVES['run_mouse_settings_'] = (0x603e2, 98)
LEAVES['run_keyboard_settings_'] = (0x5fc5c, 98)
LEAVES['trigger_tagged_crushers_'] = (0x65bb8, 170)
LEAVES['check_crushed_sprites_'] = (0x65a34, 162)
LEAVES['play_crusher_sound_'] = (0x65ad6, 89)
LEAVES['update_level_effects_'] = (0x65c62, 487)
DATA_OFFSETS.update({
    '_crusher_update_bad_bank': 0x1634,
    '_crusher_update_disabled': 0x1651,
    '_crusher_update_bad_sector': 0x1675,
    '_update_crusher_banks': 0x174640,
    '_crusher_update_sectors': 0x27c3a0,
    '_crusher_update_sector_ceiling': 0x27c3a4,
    '_crusher_update_floor_shade': 0x27c3bc,
})
LEAVES['dispatch_hit_event_'] = (0x50969, 132)
LEAVES['run_control_limits_menu_'] = (0x6065b, 240)
LEAVES['run_mouse_sensitivity_menu_'] = (0x600a9, 275)
LEAVES['run_mouse_button_menu_'] = (0x601bc, 550)
DATA_OFFSETS.update({
    '_mouse_row_format': 0x122c, '_mouse_blank': 0x1232,
    '_mouse_empty_format': 0x1233, '_mouse_menu_title': 0x123b,
    '_mouse_menu_prompt': 0x1248, '_mouse_action_labels': 0x13558,
    '_mouse_bindings': 0x139f4, '_mouse_button_names': 0x139f7,
    '_mouse_menu_entries': 0x1741f4, '_mouse_menu_rows': 0x174268,
    '_mouse_menu_selection': 0x1745ac, '_mouse_buttons': 0x7dee2,
})
LEAVES['append_configuration_section_'] = (0x5b52c, 164)
LEAVES['write_configuration_value_'] = (0x5b288, 196)
LEAVES['load_video_settings_'] = (0x5bf52, 196)
LEAVES['replace_configuration_value_'] = (0x5b18b, 253)
LEAVES['parse_configuration_integer_'] = (0x5afb8, 174)
LEAVES['initialize_game_subsystems_'] = (0x60872, 219)
LEAVES['initialize_ripple_tables_'] = (0x540a2, 181)
LEAVES['load_sound_archive_'] = (0x59f56, 260)
LEAVES['append_configuration_integer_'] = (0x5b6c5, 277)
LEAVES['initialize_board_sprite_state_'] = (0x53b2b, 209)
LEAVES['adjust_status_value_'] = (0x35f2e, 203)
LEAVES['adjust_player_status_'] = (0x4e917, 308)
LEAVES['audio_pan_'] = (0x5a477, 161)
LEAVES['audio_sprite_pan_'] = (0x5a518, 89)
FUNCTION_ADDRESSES['getangle_'] = 0x4c94c
DATA_OFFSETS.update({'_radarang': 0x287e94, '_column_angles': 0x1dcde0,
                     '_view_width_reciprocal': 0x286b04,
                     '_xdim': 0x287e90, '_ydim': 0x287e8c, '_bytesperline': 0x286b64,
                     '_view_left_scaled': 0x286b10, '_view_right_scaled': 0x286b0c,
                     '_view_top_scaled': 0x286b1c, '_view_bottom_scaled': 0x286b18,
                     '_half_view_width': 0x286b08, '_view_height': 0x286af4})


LEAVES['move_listed_sprite_'] = (0x38b1a, 405)
LEAVES['move_sprite_'] = (0x58fb9, 311)
DATA_OFFSETS.update({'_move_sprites': 0x2040a0, '_move_tile_heights': 0x1f4020})
DATA_OFFSETS.update({'_move_ceiling_z': 0x770a4, '_move_ceiling_hit': 0x770a8,
                     '_move_floor_z': 0x770b4, '_move_floor_hit': 0x770b0})
FUNCTION_ADDRESSES.update({'move_clip_': 0x5291f, 'move_change_sector_': 0x50bc3,
                           'move_zrange_': 0x562f9, 'move_add_listed_': 0x134c2})


LEAVES['audio_volume_'] = (0x5a41b, 92)
DATA_OFFSETS.update({'_audio_listener_index': 0x3cfa, '_audio_listener_angles': 0x6308c,
                     '_audio_pan_table': 0x12c40})
FUNCTION_ADDRESSES['ksqrt_'] = 0x4ca38
FUNCTION_ADDRESSES['wallfront_'] = 0x45313
DATA_OFFSETS.update({
    '_bunchfirst': 0x1d7560,
    '_bunchlast': 0x1d9560,
    '_p2': 0x1d8560,
    '_xb1': 0x1c5160,
    '_xb2': 0x1c3160,
})


LEAVES['animation_prestep_'] = (0x5d4e0, 181)
DATA_OFFSETS.update({'_prestep_value': 0x12d84, '_prestep_direction': 0x12d88,
                     '_prestep_speed': 0x12d8c, '_prestep_hold': 0x12d90})


LEAVES.update({'changespritesect_': (0x761c3, 80), 'changespritestat_': (0x76213, 80)})
FUNCTION_ADDRESSES.update({'deletespritesect_': 0x50a1d, 'insertspritesect_': 0x508cd,
                           'deletespritestat_': 0x50af0, 'insertspritestat_': 0x5096b})


LEAVES.update({'activate_crush_sector_': (0x65e49, 328),
               'deletesprite_': (0x76009, 20), 'loadtables_': (0x6f894, 211)})
DATA_OFFSETS.update({'_activate_crush_banks': 1525312, '_activate_crush_sectors': 2605984, '_activate_crush_numsectors': 2658644, '_activate_crush_goals': 111156, '_activate_crush_velocity': 109108, '_activate_crush_silent': 80816, '_activate_bad_bank': 5776, '_activate_disabled': 5805, '_activate_bad_sector': 5837, '_activate_bad_slot': 5868, '_tablesloaded': 82105, '_tables_filename': 6716, '_reciptable': 1913184, '_sintable': 2293920, '_radarang': 2653844, '_textfont': 1841504, '_smalltextfont': 1921376, '_britable': 1842528})
FUNCTION_ADDRESSES.update({
    'windows_driver_interrupt_': 0x6684c,
    'windows_driver_interrupt_stop_': 0x66881,
    'copy_far_driver_interface_': 0x665e5,
    'driver_command_3_': 0x66724,
    'read_driver_parameters_': 0x66687,
    'unlock_memory_region_': 0x663ce,
    'release_driver_memory_': 0x664b7,
    'lock_memory_region_': 0x66391,
    'allocate_driver_memory_': 0x6640b,
    'read_driver_image_': 0x6e666,
    'query_extender_': 0x669a0,
    'allocate_dpmi_audio_buffer_': 0x61f49,
    'allocate_dos_buffer_': 0x6654a,
    'driver_command_5_': 0x66641,
    'driver_secondary_command_1_': 0x66754,
    'release_dpmi_audio_buffer_': 0x62065,
    'read_driver_command_table_': 0x666cb,
    'get_driver_tables_': 0x668b6,
    'copy_driver_record_': 0x668f5,
    'set_driver_callback_': 0x6693f,
    'driver_command_0_': 0x66664,
    'allocate_exchange_block_': 0x669bd,
    'release_exchange_block_': 0x669fe,
    'query_dpmi_buffer_': 0x66a2c,
    'map_dpmi_buffer_': 0x66ae5,
    'free_dpmi_buffer_': 0x66a98,
    '_fmemcpy_': 0x63272,
    'draw_menu_entries_': 0x38ac0,
    'draw_screen_text_': 0x560de,
    'menu_glyph_tile_': 0x38499,
    'small_text_return_': 0x386cd,
    'advance_menu_animation_': 0x390c7,
    'draw_menu_selection_marker_': 0x39143,
    'draw_save_slot_preview_': 0x39c45,
    'menu_frame_return_': 0x386cd,
    'release_dos_buffer_': 0x66580,
    'unload_audio_driver_image_': 0x660f2,
    'release_driver_workspace_': 0x66246,
    'get_driver_alias_': 0x664ed,
    'initialize_audio_backend_': 0x65802,
    'shutdown_audio_backend_': 0x65b74,
})
FUNCTION_ADDRESSES.update({'activate_crush_error_': 158211, 'activate_crush_lookup_': 262871, 'activate_find_animation_': 192417, 'activate_set_animation_': 192448, 'activate_crush_sound_': 263382, 'initksqrt_': 314026, 'kopen4load_': 266881, 'kread_': 267133, 'klseek_': 267345, 'kclose_': 267523})

SPRITE_PATH_BOARDS = tuple(f'initialize_sprite_path_board_{board + 1:02}_' for board in range(25))
SPRITE_PATH_INITIALIZER_SIZE = 443
SPRITE_PATH_VARIANTS = (
    (0x40fb4, 797),
    (0x412d1, 443),
    (0x4148c, 1328),
    (0x419bc, 797),
    (0x41cd9, 443),
    (0x41e94, 856),
    (0x421ec, 561),
    (0x4241d, 443),
    (0x425d8, 443),
    (0x42793, 503),
)
LEAVES.update({
    name: (0x3f5bf + index * SPRITE_PATH_INITIALIZER_SIZE, SPRITE_PATH_INITIALIZER_SIZE)
    for index, name in enumerate(SPRITE_PATH_BOARDS[:15])
})
LEAVES.update(zip(SPRITE_PATH_BOARDS[15:], SPRITE_PATH_VARIANTS))
LEAVES['initialize_board_routes_'] = (0x42a4a, 733)
LEAVES['route_actor_toward_target_'] = (0x429ee, 92)
FUNCTION_ADDRESSES.update({name: LEAVES[name][0] - 0x25600 for name in SPRITE_PATH_BOARDS})
FUNCTION_ADDRESSES['resolve_route_sectors_'] = 0x1d727
FUNCTION_ADDRESSES['route_find_actor_sprite_'] = 0x1d7f6
LEAVES.update({
    'resolve_route_sectors_': (0x42d27, 11),
    'route_start_zone_scan_': (0x42d32, 7),
    'resolve_route_waypoint_': (0x42d39, 60),
    'route_report_bad_waypoint_': (0x42d75, 36),
    'store_route_waypoint_sector_': (0x42d99, 26),
    'route_check_waypoint_index_': (0x42db3, 46),
    'advance_route_zone_': (0x42de1, 4),
    'route_check_zone_index_': (0x42de5, 17),
    'route_find_actor_sprite_': (0x42df6, 77),
    'route_read_bounds_': (0x42e43, 126),
    'route_check_bounds_index_': (0x42ec1, 16),
    'route_read_zone_route_': (0x42f3d, 118),
    'route_cross_zone_': (0x42fb3, 201),
    'route_move_to_zone_exit_': (0x4307c, 96),
    'route_choose_actor_target_': (0x42ed1, 108),
    'route_select_target_tail_': (0x430dc, 12),
})
FUNCTION_ADDRESSES.update({
    'route_start_zone_scan_': 0x1d732,
    'resolve_route_waypoint_': 0x1d739,
    'route_report_bad_waypoint_': 0x1d775,
    'store_route_waypoint_sector_': 0x1d799,
    'route_check_waypoint_index_': 0x1d7b3,
    'advance_route_zone_': 0x1d7e1,
    'route_check_zone_index_': 0x1d7e5,
    'route_read_bounds_': 0x1d843,
    'route_check_bounds_index_': 0x1d8c1,
    'finish_actor_route_': 0x1dae1,
    'route_move_to_zone_exit_': 0x1da7c,
    'route_select_target_tail_': 0x1dadc,
    'select_sprite_path_target_': 0x19c7d,
    'format_route_error_': 0x601f3,
    'report_route_error_': 0x26a03,
})
DATA_OFFSETS.update({
    '_route_last_zone': 0x841dc,
    '_route_zone_routes': 0x841d8,
    '_route_zone_bounds': 0x841d4,
    '_route_records': 0x83d88,
    '_route_sector_lists': 0x83d8c,
    '_route_actor_sprite': 0x7dab8,
    '_route_sprite_hitag': 0x2040ca,
    '_route_actor_sequence': 0x7e4e2,
    '_route_sprite_x': 0x2040a0,
    '_route_sprite_sector': 0x2040b8,
    '_route_sprite_z': 0x2040a8,
    '_route_sector_floor_z': 0x27c3a8,
    '_route_floor_offsets': 0x83d9a,
    '_route_ceiling_offsets': 0x83d96,
    '_route_widths': 0x83d94,
    '_route_next_hops': 0x83d90,
    '_route_sprite_y': 0x2040a4,
    '_route_error_buffer': 0x67e3c,
    '_route_bad_waypoint': 0x378,
    '_route_missing_terminator': 0x3aa,
    '_route_current_board': 0x7f87e,
    '_route_loaded_board': 0x127e4,
    '_actor_route_cache': 0x841de,
})

LEAVES.update({
    'crt_argument_noop_': (0x88a14, 1),
    'audio_helper_region_end_': (0x8c173, 1),
    'timer_vector_noop_': (0x8a59d, 1),
    'DISCARD_STACK_CHECK_ARGUMENT': (0x8c628, 3),
    'step_up_80_': (0x97820, 4),
    'step_down_80_': (0x97825, 4),
    'step_up_40_': (0x9782a, 4),
    'step_down_40_': (0x9782f, 4),
    'step_byte_up_320_': (0x97d6f, 7),
    'step_byte_down_320_': (0x97d77, 7),
    'step_byte_left_': (0x97d7f, 2),
    'step_byte_right_': (0x97d82, 2),
    'step_byte_up_100_': (0x98081, 4),
    'step_byte_down_100_': (0x98086, 4),
    'get_audio_level_a_': (0x5acd6, 6),
    'set_audio_level_a_': (0x5acdc, 40),
    'get_audio_level_b_': (0x5ad04, 6),
    'set_audio_level_b_': (0x5ad0a, 40),
    'adjust_palette_red_': (0x5bcdd, 7),
    'adjust_palette_blue_': (0x5bce4, 7),
    'adjust_palette_green_': (0x5bceb, 7),
    'request_menu_redraw_': (0x5de00, 8),
    'capture_fade_palette_': (0x5bb8e, 40),
    'scale_fade_palette_': (0x5bbb6, 37),
    'palette_is_dimmed_': (0x5bbdb, 19),
    'reset_palette_fade_': (0x5bcc6, 23),
    'reset_palette_color_scales_': (0x5bf30, 26),
    'run_palette_fade_': (0x5bbee, 64),
    'palette_fade_out_entry_': (0x5bc62, 7),
    'start_fade_out_': (0x5bc2e, 52),
    'start_fade_in_': (0x5bc69, 55),
    'palette_fade_in_entry_': (0x5bca0, 38),
    'print_frame_rate_': (0x71636, 122),
    'reset_frame_timing_': (0x716b0, 23),
    'setsprite_': (0x75cf6, 98),
    'report_game_error_': (0x4c003, 39),
    'audio_source_attenuation_': (0x5a3b6, 101),
    'run_help_page_menu_': (0x5fd53, 95),
    'run_first_help_pages_': (0x5fdb2, 78),
    'run_second_help_pages_': (0x5fe00, 113),
    'menu_glyph_tile_': (0x5da99, 117),
    'run_help_submenu_': (0x5fe71, 58),
    'trigger_crusher_on_entry_': (0x65b2f, 137),
    'stop_sound_': (0x5a282, 140),
    'initialize_sound_slots_': (0x5a113, 227),
    'initialize_game_audio_': (0x5a05a, 185),
    'stop_sprite_sound_': (0x5a30e, 168),
    'register_pan_sector_': (0x37594, 73),
    'build_palette_fade_tables_': (0x5b905, 649),
    'update_sector_panning_': (0x3748e, 18),
    'pan_prepare_sector_': (0x374a0, 86),
    'pan_floor_cases_': (0x374f6, 50),
    'pan_ceiling_cases_': (0x37528, 77),
    'pan_advance_': (0x37575, 23),
    'pan_ceiling_y_normal_': (0x3758c, 8),
    'setuptvlineasm_': (0x99910, 6),
    'setupvlineasm_': (0x998d0, 31),
    'setupmvlineasm_': (0x998f0, 26),
    'fixtransluscence_': (0x999a0, 46),
    'setpalookupaddress_': (0x996e0, 36),
    'setvlinebpl_': (0x99690, 76),
    'setuptvlineasm2_': (0x9a320, 35),
    'setup_sprite_horizontal_masked_': (0x9a830, 30),
    'msethlineshift_': (0x9a050, 36),
    'tsethlineshift_': (0x9a1c0, 36),
    'setup_sprite_horizontal_unrolled_': (0x9a680, 146),
    'refresh_inventory_': (0x4ea4b, 81),
    'print_command_line_help_': (0x5cab8, 108),
    'parse_startup_arguments_': (0x5cb24, 197),
    'load_palette_tables_': (0x6f967, 281),
    'initialize_mouse_': (0x79a0e, 22),
    'print_video_settings_help_': (0x5c67f, 109),
    'set_vesa_dac_width_': (0x6973c, 64),
    'print_video_text_at_': (0x5c10e, 92),
    'initialize_video_console_': (0x5c16a, 138),
    'prompt_video_settings_': (0x5c573, 268),
    'snapshot_input_': (0x527bd, 129),
    'output_queue_depth_': (0x68cfa, 58),
    'copy_configuration_value_': (0x5b066, 147),
    'broadcast_network_ready_': (0x68c7c, 126),
    'select_item_': (0x5d6d8, 180),
    'detect_cd_drives_': (0x5ccbb, 95),
    'simulate_real_mode_interrupt_': (0x5cbe9, 112),
    'dpmi_real_mode_interrupt_': (0x68e0a, 239),
    'dpmi_real_mode_far_call_': (0x68ef9, 292),
    'initialize_cd_audio_': (0x5cf50, 280),
    'prepare_cd_request_buffers_': (0x5cd1a, 141),
    'send_cd_driver_request_': (0x5cda7, 94),
    'request_cd_device_status_': (0x5ce05, 44),
    'request_cd_device_control_': (0x5ce31, 30),
    'request_cd_disk_info_': (0x5ce4f, 30),
    'next_cd_track_': (0x5d406, 72),
    'previous_cd_track_': (0x5d44e, 34),
    'read_cd_track_start_': (0x5ced8, 120),
    'stop_cd_driver_playback_': (0x5d085, 157),
    'resume_cd_driver_playback_': (0x5d2d5, 141),
    'toggle_cd_pause_': (0x5d362, 140),
    'shutdown_serial_network_': (0x672de, 123),
    'set_network_socket_': (0x68d34, 214),
    'send_network_join_request_': (0x68b90, 236),
    'discard_level_and_load_board_': (0x3964a, 233),
    'save_level_and_load_board_': (0x394ed, 349),
    'restore_level_modifications_': (0x35720, 220),
    'save_level_modifications_': (0x357fc, 206),
    'play_cd_track_': (0x5d122, 435),
    'read_cd_track_info_': (0x5ce6d, 107),
    'allocate_dos_memory_': (0x5cc59, 98),
    'free_video_dos_memory_': (0x6901d, 51),
    'spawn_float_sprite_': (0x38d52, 270),
    'update_float_sprites_': (0x38caf, 163),
    'shutdown_game_audio_': (0x5a1f6, 64),
    'sound_sample_done_': (0x5a236, 76),
    'graphics_stack_limit_': (0x97186, 6),
    'labs_': (0x858c3, 7),
    'min_': (0x88801, 7),
    'tell_': (0x903b5, 17),
    'initrandnext_': (0x858ca, 6),
    'rand_': (0x858d0, 36),
    'srand_': (0x858f4, 16),
    'fputc_': (0x8a257, 164),
    'set_permission_denied_': (0x89c89, 5),
    'set_errno_': (0x89c8e, 12),
    'set_bad_address_': (0x89c9a, 7),
    'set_runtime_error_': (0x89cb1, 12),
    'bad_file_descriptor_': (0x89ca1, 16),
    'print_runtime_message_': (0x661b4, 34),
    'set_absolute_graphics_pair_': (0x96c2c, 31),
    'set_nonzero_graphics_pair_': (0x96c4b, 34),
    'set_graphics_word_a5_': (0x96c6d, 7),
    'set_graphics_word_ab_': (0x96c74, 7),
    'set_graphics_pair_ad_': (0x96c7b, 14),
    'get_drawing_color_': (0x9703f, 7),
    'set_drawing_color_': (0x97046, 30),
    'replace_drawing_color_': (0x97064, 30),
    'set_drawing_action_': (0x96f50, 81),
    'set_graphics_clipping_': (0x96c89, 115),
    'get_fill_pattern_': (0x96fa1, 42),
    'set_fill_pattern_': (0x96fcb, 116),
    'get_video_configuration_': (0x951d8, 34),
    'set_video_mode_': (0x9428a, 234),
    'set_video_mode_and_text_rows_': (0x96987, 23),
    'set_cga_graphics_mode_': (0x95664, 124),
    'set_vga_graphics_mode_': (0x95bf7, 171),
    'address_vga_byte_pixel_': (0x95d08, 60),
    'finish_banked_planar_drawing_': (0x9630f, 7),
    'select_graphics_bank_': (0x96316, 21),
    'address_banked_byte_pixel_640_': (0x963dd, 70),
    'address_banked_byte_pixel_800_': (0x96423, 11),
    'address_banked_byte_pixel_1024_': (0x9642e, 9),
    'address_banked_planar_pixel_1024_': (0x9637d, 96),
    'address_vga_mono_pixel_': (0x95ca2, 102),
    'address_cga_mono_pixel_': (0x956e0, 126),
    'address_hercules_pixel_': (0x958fc, 128),
    'address_planar_pixel_800_': (0x9632b, 82),
    'address_planar_pixel_320_': (0x95b39, 85),
    'address_planar_pixel_640_': (0x95b8e, 12),
    'address_two_plane_pixel_': (0x95b9a, 93),
    'set_hercules_mode_': (0x95893, 105),
    'set_planar_graphics_mode_': (0x9597c, 346),
    'bios_mode_supported_': (0x97736, 74),
    'set_and_query_bios_mode_': (0x97780, 119),
    'resolve_video_mode_': (0x94374, 309),
    'detect_color_adapter_': (0x96bd8, 21),
    'detect_display_adapters_': (0x9699e, 211),
    'detect_legacy_display_adapters_': (0x96a71, 230),
    'program_hercules_graphics_': (0x957e9, 170),
    'detect_mono_adapter_': (0x96b57, 129),
    'probe_crtc_cursor_register_': (0x96bed, 63),
    'configure_vga_text_font_': (0x967aa, 116),
    'set_standard_text_rows_': (0x9674f, 91),
    'set_text_rows_': (0x96437, 230),
    'initialize_text_pages_': (0x951fa, 115),
    'read_graphics_mode_state_': (0x9526d, 296),
    'initialize_graphics_once_': (0x95395, 137),
    'set_bios_cursor_visible_': (0x95526, 37),
    'hide_graphics_cursor_': (0x954bd, 105),
    'apply_graphics_mode_state_': (0x9541e, 113),
    'configure_ega_text_font_': (0x9681e, 149),
    'get_background_color_': (0x947b9, 6),
    'set_background_color_': (0x947bf, 109),
    'flatten_sprite_': (0x65f91, 183),
    'bitmap_row_bytes_': (0x9714a, 60),
    'bitmap_rectangle_size_': (0x9710b, 63),
    'set_text_window_': (0x948e7, 124),
    'get_text_window_': (0x948b2, 53),
    'draw_view_border_': (0x59cf2, 201),
    'draw_status_message_': (0x59c2d, 197),
    'map_first_coordinate_': (0x9886a, 43),
    'map_second_coordinate_': (0x98895, 64),
    'map_first_extent_': (0x988d5, 53),
    'map_second_extent_': (0x9890a, 42),
    'recalculate_coordinate_scales_': (0x98b1c, 168),
    'map_coordinate_pair_': (0x98a7b, 67),
    'map_pair_stack_': (0x98abe, 30),
    'map_pair_from_pointer_': (0x98adc, 29),
    'copy_world_bounds_': (0x98af9, 35),
    'unmap_coordinate_pair_': (0x98934, 327),
    'set_audio_flag_a_': (0x5ac9c, 29),
    'set_audio_flag_b_': (0x5acb9, 29),
    'abs_': (0x8592c, 7),
    'get_io_mode_': (0x8ad83, 85),
    '__set_binary_': (0x86b51, 32),
    'set_binary_device_get_': (0x86b71, 19),
    'set_binary_dos_error_': (0x86b84, 13),
    'set_binary_device_set_': (0x86b91, 27),
    'set_binary_success_': (0x86bac, 2),
    'set_binary_restore_': (0x86bae, 8),
    'set_io_mode_': (0x8add8, 21),
    'close_descriptor_': (0x8a220, 50),
    'isatty_': (0x8acf3, 30),
    'read_descriptor_raw_': (0x89fa9, 31),
    'read_console_character_': (0x904a1, 29),
    'getch_': (0x884df, 29),
    'filelength_': (0x88808, 61),
    'remove_': (0x8a252, 5),
    'remove_file_dos_': (0x9053a, 31),
    'toupper_': (0x883ce, 14),
    'hex_digit_': (0x85e46, 12),
    '_fsopen_': (0x85b87, 27),
    'fopen_': (0x85ba2, 10),
    'freopen_': (0x85c14, 36),
    'close_': (0x8779a, 5),
    'flushall_': (0x88483, 5),
    'flush_matching_streams_': (0x88488, 47),
    '__shutdown_stream_': (0x85e31, 21),
    'fclose_': (0x85e02, 47),
    'fgetc_': (0x89fc8, 137),
    'flush_stream_': (0x8a131, 191),
    'write_stream_descriptor_': (0x904be, 124),
    'u32_to_float_': (0x99548, 43),
    'i32_to_float_': (0x99573, 17),
    'truncate_float_': (0x99500, 12),
    'truncate_float_zero_': (0x99545, 3),
    'truncate_magnitude_': (0x9950c, 37),
    'truncate_shift_left_': (0x99531, 7),
    'truncate_limit_': (0x99538, 13),
    'float_to_double_': (0x99584, 86),
    'initialize_standard_streams_': (0x903c6, 120),
    'close_nonstandard_streams_': (0x9044a, 5),
    'close_streams_from_index_': (0x9044f, 82),
    'refill_and_get_character_': (0x8a051, 47),
    'ftell_': (0x8a1f0, 48),
    'detect_terminal_': (0x89f01, 49),
    'allocate_stream_': (0x89cc4, 168),
    'allocate_stream_buffer_': (0x89f32, 119),
    'fill_buffer_': (0x8a080, 171),
    'atoi_': (0x88268, 87),
    'strlen_': (0x85981, 25),
    'memcpy_': (0x88845, 37),
    '_fmemcpy_': (0x88872, 40),
    'copy_c_string_': (0x8cbf4, 15),
    'dos_find_close_': (0x8cbab, 3),
    'dos_search_status_': (0x93d8e, 19),
    'copy_dta_to_caller_': (0x8cbae, 35),
    'copy_caller_to_dta_': (0x8cbd1, 35),
    'dosret0_': (0x8ad11, 7),
    'access_': (0x88730, 29),
    'access_translate_': (0x8874d, 30),
    'mask_timer_irq_': (0x8a470, 44),
    'unmask_timer_irq_': (0x8a49c, 44),
    'program_pit_': (0x8a36f, 70),
    'driver_command_5_': (0x8bc41, 35),
    'driver_command_0_': (0x8bc64, 35),
    'read_driver_parameters_': (0x8bc87, 68),
    'windows_driver_interrupt_': (0x8be4c, 53),
    'windows_driver_interrupt_stop_': (0x8be81, 53),
    'get_driver_tables_': (0x8beb6, 63),
    'set_driver_callback_': (0x8bf3f, 54),
    'query_dpmi_memory_': (0x8bf75, 43),
    'query_windows_version_': (0x8bfa0, 29),
    'release_dos_selector_': (0x8bffe, 46),
    'configure_fpu_': (0x9038e, 39),
    'driver_command_3_': (0x8bd24, 48),
    'driver_secondary_command_1_': (0x8bd54, 35),
    'driver_configure_secondary_': (0x8bd77, 53),
    'driver_secondary_command_4_': (0x8bdac, 41),
    'driver_secondary_command_2_': (0x8bdd5, 38),
    'driver_secondary_command_3_': (0x8bdfb, 39),
    'translate_exec_result_': (0x8ad18, 5),
    'set_dos_errno_': (0x8ad1d, 102),
    'parse_command_line_': (0x88ad2, 233),
    'apply_mouse_button_binding_': (0x5ffaa, 255),
    'dos_find_next_': (0x8cb8f, 28),
    'dos_find_first_': (0x8cb72, 29),
    'inp_': (0x8886a, 8),
    'outpw_': (0x88920, 11),
    'outp_': (0x8599a, 14),
    'normalize_separator_': (0x8cf2c, 18),
    'split_path_': (0x8cea2, 137),
    'path_noop_': (0x8cf2b, 1),
    'make_path_': (0x8cf3e, 203),
    'seek_within_buffer_': (0x89dc3, 66),
    'fseek_': (0x89e05, 252),
    'copy_path_part_': (0x8ce5e, 68),
    'bounded_far_strlen_': (0x88fca, 36),
    'format_padded_hex_': (0x89011, 97),
    'format_fixed_point_': (0x89072, 219),
    'bounded_far_wcslen_': (0x88fee, 35),
    'div_': (0x888e8, 56),
    'getenv_': (0x895b5, 90),
    'call_float_formatter_': (0x8914d, 7),
    'probe_executable_': (0x89635, 31),
    'prepare_spawn_': (0x89654, 51),
    'build_command_tail_': (0x8cd3b, 85),
    'build_child_environment_': (0x8cc03, 312),
    'spawnve_': (0x89687, 766),
    'stackavail_': (0x8c606, 9),
    '__CMain': (0x8892b, 79),
    'system_': (0x8585a, 105),
    'spawnlp_': (0x89985, 22),
    'lseek_': (0x86bb6, 65),
    'spawn_with_arguments_': (0x8d015, 30),
    'spawn_with_path_search_': (0x8d033, 14),
    'free_recycled_streams_': (0x89da5, 30),
    'recycle_stream_': (0x89d6c, 57),
    'call_stream_hook_': (0x89cbd, 7),
    'find_configuration_section_': (0x5ae82, 133),
    'uppercase_output_': (0x8959d, 24),
    'strupr_': (0x884fc, 31),
    'strncpy_': (0x8889a, 37),
    'strncmp_': (0x888bf, 41),
    'format_integer_': (0x8caff, 27),
    'ltoa_': (0x8832e, 27),
    '__CommonInit_': (0x8ca74, 11),
    'float_support_missing_': (0x8ca7f, 18),
    'stream_format_putc_': (0x8876b, 17),
    'write_stream_format_': (0x8877c, 133),
    'vsprintf_putc_': (0x884b7, 19),
    'sprintf_putc_': (0x857e0, 19),
    'sprintf_': (0x857f3, 48),
    'parse_format_flags_': (0x88f6f, 91),
    'parse_format_specifier_': (0x88e3c, 307),
    'format_engine_': (0x88bbb, 641),
    'convert_format_value_': (0x89154, 1097),
    'format_unsigned_': (0x8cab6, 73),
    'ultoa_': (0x882e4, 74),
    'stricmp_': (0x88395, 57),
    'memmove_': (0x88349, 76),
    'memset_': (0x86950, 24),
    'open_': (0x86968, 36),
    'close_file_': (0x85bac, 104),
    '__doclose_': (0x85ebb, 137),
    '__MkTmpFile_': (0x85e52, 105),
    '_dos_getvect_': (0x859a8, 52),
    '_dos_setvect_': (0x859de, 43),
    '__open_flags_': (0x85a0b, 180),
    '__doopen_': (0x85abf, 200),
    'strnicmp_': (0x8cb1a, 87),
    'unlink_near_heap_': (0x8a751, 63),
    'release_empty_heaps_': (0x8a790, 94),
    'resize_dpmi_heap_': (0x8a7ee, 25),
    'resize_heap_target_': (0x8a807, 117),
    'resize_heap_result_': (0x8a87c, 87),
    'resize_use_whole_block_': (0x8a8d3, 7),
    'resize_return_block_': (0x8a8da, 4),
    'resize_next_heap_': (0x8a8de, 3),
    'resize_check_heap_': (0x8a8e1, 8),
    'resize_return_zero_': (0x8a8e9, 2),
    'resize_restore_': (0x8a8eb, 6),
    'allocate_dpmi_heap_': (0x8a9b3, 49),
    'allocate_dpmi_result_': (0x8a9e4, 29),
    'allocate_dos_fallback_': (0x8aa01, 21),
    'allocate_dos_heap_': (0x8aa16, 101),
    'allocate_heap_failure_': (0x8aa7b, 2),
    'discard_heap_request_': (0x8aa7d, 3),
    'heap_release_restore_': (0x8aa80, 6),
    'free_space_at_break_': (0x8a965, 78),
    'link_and_initialize_heap_': (0x8a8f1, 116),
    'round_heap_request_': (0x8ac79, 119),
    'expand_separate_heap_': (0x8aa86, 15),
    'expand_return_zero_': (0x8aa95, 4),
    'expand_check_limit_': (0x8aa99, 52),
    'expand_allocate_dos_': (0x8aacd, 27),
    'expand_check_block_': (0x8aae8, 77),
    'select_shell_switch_': (0x8960f, 38),
    'request_more_heap_': (0x8acf0, 3),
    'vsprintf_': (0x884ca, 21),
    '__null_int23_exit_': (0x85952, 1),
    'runtime_init_thunk_': (0x85922, 5),
    'runtime_fini_thunk_': (0x85927, 5),
    'console_exit_thunk_': (0x93c97, 5),
    'shutdown_all_streams_': (0x9043e, 12),
    'exit_': (0x85953, 24),
    '_exit_': (0x8596b, 22),
    '_disable_': (0x859dc, 2),
    '_enable_': (0x85a09, 2),
    'restore_keyboard_interrupt_': (0x54858, 38),
    'install_keyboard_interrupt_': (0x547fe, 90),
    'exchange_runtime_hook_': (0x90559, 16),
    'get_psp_selector_': (0x8a12b, 6),
    'disabled_positioned_sound_': (0x5a571, 8),
    'set_cursor_enabled_': (0x94bbd, 18),
    'fill_graphics_rectangle_': (0x97082, 73),
    'output_counted_text_': (0x940eb, 32),
    'get_text_cursor_shape_': (0x9416f, 12),
    'set_text_cursor_shape_': (0x9417b, 69),
    'scroll_text_by_rows_': (0x9410b, 100),
    'get_text_position_': (0x941c0, 50),
    'set_text_position_': (0x941f2, 152),
    'clear_screen_': (0x94a2c, 128),
    'get_text_color_': (0x9482c, 49),
    'set_text_color_': (0x9485d, 85),
    'output_text_string_': (0x940ae, 61),
    'replace_palette_entry_': (0x96cfc, 82),
    'read_palette_entry_': (0x96eac, 67),
    'replace_palette_': (0x96d85, 82),
    'upload_palette_entries_': (0x96d4e, 55),
    'show_graphics_cursor_': (0x9548f, 46),
    'restore_cursor_if_enabled_': (0x9562e, 15),
    'find_legacy_palette_index_': (0x96eef, 37),
    'write_palette_entry_': (0x96dd7, 213),
    'build_delimiter_map_': (0x8c658, 62),
    'strstr_': (0x8851b, 194),
    'strtok_': (0x885dd, 149),
    'strchr_': (0x93ef8, 26),
    'search_and_spawn_': (0x93da1, 305),
    'set_text_video_mode_': (0x957cb, 30),
    'begin_planar_drawing_': (0x95ad6, 37),
    'end_planar_drawing_': (0x95b08, 36),
    'begin_interleaved_planar_drawing_': (0x95afb, 13),
    'end_interleaved_planar_drawing_': (0x95b2c, 13),
    'upload_bios_palette_': (0x982bd, 166),
    'call_graphics_real_mode_interrupt_': (0x98420, 178),
    'free_graphics_dos_buffer_': (0x983f4, 44),
    'allocate_graphics_dos_buffer_': (0x98363, 145),
    'initialize_graphics_memory_windows_': (0x9718c, 151),
    'clear_graphics_region_': (0x94aac, 94),
    'clear_text_region_': (0x94b0a, 179),
    'clear_graphics_display_': (0x94963, 201),
    'draw_clipped_solid_line_': (0x97223, 65),
    'toggle_graphics_cursor_line_': (0x9554b, 155),
    'draw_clipped_graphics_span_': (0x98c7a, 69),
    'graphics_point_outcode_': (0x98cbf, 68),
    'clamp_point_edge_': (0x98ec8, 62),
    'clip_axis_aligned_line_': (0x98f06, 130),
    'intersect_clip_edge_': (0x98d03, 104),
    'reset_graphics_aspect_settings_': (0x944a9, 96),
    'reset_video_state_': (0x94509, 434),
    'reset_text_display_': (0x946bb, 254),
    'query_vesa_mode_': (0x69128, 73),
    'show_intro_': (0x5e016, 140),
    'draw_status_banner_': (0x5db0e, 230),
    'draw_small_tile_text_': (0x5dbf4, 223),
    'draw_intro_screen_': (0x5de08, 207),
    'draw_animated_intro_': (0x5ded7, 319),
    'fatal_runtime_error_': (0x93c9c, 29),
    'notify_debugger_': (0x93ed2, 38),
    'scale_mouse_': (0x5ff6d, 61),
    'get_errno_address_': (0x8d009, 6),
    'get_dos_error_address_': (0x8d00f, 6),
    'graphics_available_': (0x955e6, 36),
    'check_graphics_and_hide_cursor_': (0x9560a, 36),
    'viewport_bitmap_size_': (0x970cb, 64),
    'crush_sprite_': (0x66048, 204),
    'open_configuration_': (0x5ad32, 242),
    'initialize_graphics_device_': (0x9563d, 12),
    'shutdown_graphics_device_': (0x95649, 9),
    'begin_graphics_device_': (0x95652, 9),
    'end_graphics_device_': (0x9565b, 9),
    'run_exit_callbacks_': (0x661d6, 55),
    'register_exit_callback_': (0x6620d, 60),
    'open_text_archive_': (0x5d63e, 118),
    'write_configuration_boolean_': (0x5b40b, 86),
    'remove_configuration_key_': (0x5b461, 92),
    'remove_configuration_section_': (0x5b4bd, 111),
    'player_within_512_xy_': (0x35c10, 53),
    'player_within_4096_xy_': (0x35c45, 53),
    'print_video_text_': (0x5c0df, 47),
    'get_audio_flag_a_': (0x5ac83, 16),
    'get_audio_flag_b_': (0x5ac93, 9),
    'video_mode_name_': (0x5c1f4, 8),
    'reset_menu_animation_clock_': (0x5e6bc, 11),
    'write_crusher_state_': (0x6592e, 38),
    'read_crusher_state_': (0x65954, 38),
    'is_first_player_sprite_': (0x6597a, 16),
    'initialize_demo_menu_': (0x5fcbe, 39),
    'initialize_difficulty_menu_': (0x60444, 39),
    'initialize_audio_menu_': (0x60504, 39),
    'initialize_control_limits_menu_': (0x60634, 39),
    'initialize_help_menus_': (0x5fce8, 107),
    'initialize_mouse_menus_': (0x5ff24, 73),
    'initialize_key_menu_': (0x5f945, 107),
    'reset_key_bindings_': (0x5fa2c, 23),
    'initialize_game_menus_': (0x5d9d2, 199),
    'read_configuration_boolean_': (0x5b34c, 80),
    'read_configuration_integer_': (0x5b39c, 52),
    'read_configuration_string_': (0x5b3d0, 59),
    'read_audio_configuration_': (0x59e8d, 201),
    'parse_hex_digits_': (0x5b811, 53),
    'parse_hexadecimal_': (0x5b7da, 55),
    'find_configuration_key_': (0x5af07, 177),
    'read_configuration_line_': (0x5b0f9, 146),
    'append_configuration_value_': (0x5b5d0, 245),
    'close_configuration_': (0x5ae24, 94),
    'trim_and_uppercase_': (0x5d9a0, 50),
    'restore_text_video_mode_': (0x5c0c2, 29),
    'reset_vesa_state_': (0x69d6c, 32),
    'save_video_settings_': (0x5c016, 172),
    'draw_save_slot_preview_': (0x5f245, 70),
    'write_save_slot_preview_': (0x5f28b, 111),
    'read_save_slot_preview_': (0x5f2fa, 155),
    'load_game_configuration_': (0x5d78c, 261),
    'save_game_configuration_': (0x5d891, 271),
    'stop_cd_music_': (0x5d3ee, 24),
    'shutdown_cd_audio_': (0x5d068, 29),
    'reset_cd_disc_state_': (0x5d470, 112),
    'close_text_archive_': (0x5d6b4, 36),
    'advance_timer_clock_': (0x59df7, 26),
    'initialize_game_timer_': (0x59e11, 79),
    'shutdown_game_timer_': (0x59e60, 45),
    'engine_malloc_': (0x69d8c, 5),
    'engine_free_': (0x69d91, 5),
    'schedule_crush_view_kick_': (0x66114, 53),
    'apply_crush_view_kick_': (0x66149, 56),
    'check_crushed_player_': (0x6598a, 170),
})
EMPTY_LEVEL_SCRIPTS = {
    f'empty_level_script_{board + index:02}_': (raw + index, 1)
    for board, raw, count in ((1, 0x430e8, 2), (6, 0x43bd0, 1), (8, 0x43d3a, 18))
    for index in range(count)
}
EMPTY_GAME_HOOKS = {**EMPTY_LEVEL_SCRIPTS, 'empty_menu_hook_': (0x5ff20, 1)}
DISABLED_MENU_HOOKS = {'disabled_menu_hook_': (0x5ff21, 3), 'new_game_disabled_': (0x5fce5, 3)}
LEAVES.update(EMPTY_GAME_HOOKS)
LEAVES.update(DISABLED_MENU_HOOKS)

DATA_OFFSETS.update({
    '_audio_level_a': 0x12cdc,
    '_audio_level_b': 0x12ce0,
    '_palette_red_scale': 0x173d1c,
    '_palette_blue_scale': 0x173d28,
    '_palette_green_scale': 0x173d20,
    '_menu_redraw_pending': 0x1314f,
    '_saved_palette': 0x172e14,
    '_brightness_palette': 0x27c0a0,
    '_fade_level': 0x12d14,
    '_fade_in_active': 0x173d14,
    '_fade_out_active': 0x173d18,
    '_fade_speed': 0x173d24,
    '_fade_last_tick': 0x173d2c,
    '_frame_count': 0x287e74,
    '_frame_rate_format': 0x1bdf,
    '_error_newline': 0x40c,
    '_audio_flag_a': 0x12cd4,
    '_audio_flag_b': 0x12cd8,
    '_video_mode_names': 0x12d30,
    '_radial_sample_count': 0x5ae5c,
    '_radial_x_offsets': 0x5aedc,
    '_radial_y_offsets': 0x5eedc,
    '_ripple_speed': 0x630fc,
    '_ripple_wave': 0x6783c,
    '_ripple_count': 0x770e0,
    '_ripple_frame': 0x770f4,
    '_video_settings_border': 0xa1f,
    '_video_settings_mode_format': 0xa32,
    '_video_settings_separator': 0xa3e,
    '_menu_animation_clock': 0x13150,
    '_menu_tile_frame': 0x12de0,
    '_menu_marker_scale': 0x12de8,
    '_menu_color_frame': 0x12de4,
    '_crusher_state': 0x174640,
    '_tagged_crush_banks': 0x174640,
    '_hit_sectors': 0x27c3a0,
    '_hit_sprites': 0x2040a0,
    '_hit_sprite_list_head': 0x28811c,
    '_next_sprite_stat': 0x1fbca0,
    '_current_board': 0x7f87e,
    '_trigger_bad_bank': 0x159e,
    '_trigger_inactive_bank': 0x15bc,
    '_trigger_bad_sector': 0x15e8,
    '_trigger_bad_entry': 0x1608,
    '_first_player_sprite': 0x62f2c,
    '_demo_records': 0x138cc,
    '_demo_entries': 0x17455c,
    '_menu_selection_storage': 0x1740f4,
    '_menu_selection': 0x1740f0,
    '_menu_entry_count': 0x1740f8,
    '_enabled_menu_entries': 0x1740fc,
    '_active_menu_entries': 0x174048,
    '_menu_loop_state': 0x12dd4,
    '_difficulty_records': 0x13a90,
    '_difficulty_entries': 0x1745d0,
    '_audio_records': 0x13ae4,
    '_audio_entries': 0x1745e8,
    '_limits_records': 0x13b60,
    '_limits_entries': 0x174608,
    '_control_limits_selection': 0x174604,
    '_control_limits_title': 0x130c,
    '_strafe_limit': 0x13b9f,
    '_strafe_step': 0x13ba3,
    '_help_records': 0x1390c,
    '_help_entries': 0x17456c,
    '_help_extra_records': 0x1399f,
    '_help_extra_entries': 0x174580,
    '_help_back_records': 0x13960,
    '_help_back_entries': 0x174590,
    '_help_page_selection': 0x174594,
    '_help_page_title': 0x1147,
    '_back_selection': 0x17457c,
    '_help_back_title': 0x111b,
    '_crusher_index_error': 0x1506,
    '_crusher_inactive_error': 0x1525,
    '_crusher_sector_error': 0x1551,
    '_crusher_lookup_error': 0x1572,
    '_sound_slots': 0x854dc,
    '_sample_callback_overflow': 0x84c,
    '_sound_slot_storage': 0x8531c,
    '_sound_cache': 0x8551c,
    '_sound_playback': 0x16fdac,
    '_sound_cache_error': 0x831,
    '_sound_slot_overflow': 0x870,
    '_null_sample_handle': 0x892,
    '_stop_sample_error': 0x8b4,
    '_sprite_sound_slot_overflow': 0x8d7,
    '_stop_sprite_sample_error': 0x901,
    '_stopped_sprite_message': 0x924,
    '_error_buffer': 0x67e3c,
    '_restore_extension': 0x58,
    '_restore_copy_prefix': 0x5f,
    '_restore_space': 0x65,
    '_restore_mod_extension': 0x67,
    '_restore_copy_options': 0x6c,
    '_restore_copy_error': 0x79,
    '_save_extension': 0xa0,
    '_save_copy_prefix': 0xa7,
    '_save_mod_extension_and_space': 0xad,
    '_save_copy_options': 0xb3,
    '_save_copy_error': 0xc0,
    '_level_names': 0x2041,
    '_modified_levels': 0x7dea2,
    '_current_level': 0x7f87e,
    '_pan_sector_count': 0x2bea,
    '_palette_red_fade': 0x171614,
    '_palette_green_fade': 0x172214,
    '_palette_blue_fade': 0x173114,
    '_saved_palette': 0x172e14,
    '_pan_sectors': 0x704bc,
    '_pan_clock': 0x770b8,
    '_pan_clock_byte': 0x770b8,
    '_pan_sector_tag': 0x27c3c2,
    '_pan_ceiling_x': 0x27c3b6,
    '_pan_ceiling_y': 0x27c3b7,
    '_pan_floor_x': 0x27c3be,
    '_pan_floor_y': 0x27c3bf,
    '_pan_overflow': 0x18c,
    '_inventory_available': 0x2267,
    '_inventory_primary_count': 0x2277,
    '_inventory_secondary_count': 0x2287,
    '_selected_inventory_slot': 0x770c8,
    '_video_newline': 0xa51,
    '_command_line_title': 0xb4d,
    '_command_line_format': 0xb69,
    '_command_line_switches': 0x12d18,
    '_command_line_descriptions': 0x12d24,
    '_palette_filename': 0x1a47,
    '_palette_lock': 0x1401c,
    '_translucency_table': 0x140be,
    '_palette_loaded': 0x140c2,
    '_palette': 0x27c0a0,
    '_current_palookup': 0x286af0,
    '_video_mode_format': 0xa53,
    '_video_size_format': 0xa66,
    '_video_settings_instructions': 0xa7e,
    '_vesa_capabilities': 0x1ec2aa,
    '_demo_version': 0x9cb,
    '_demo_name': 0x9d1,
    '_demo_title_format': 0x9db,
    '_input_clock': 0x3cee,
    '_input_frame': 0x770c4,
    '_current_input': 0x5ac3c,
    '_input_history': 0x55bbc,
    '_transport': 0x13cde,
    '_network_id_byte': 0x18fe0c,
    '_ipx_local_address': 0x18fdc4,
    '_ipx_send_event': 0x18fde4,
    '_current_socket_low': 0x18fdce,
    '_current_socket_high': 0x18fdcf,
    '_ready_player_count': 0x13ce0,
    '_frame_state_12cd4': 0x12cd4,
    '_frame_state_12cd8': 0x12cd8,
    '_runtime_hook': 0x17494,
    '_descriptor_count': 0x16ab4,
    '_descriptor_modes': 0x16b08,
    '_open_streams': 0x2891e0,
    '_environment_vector': 0x173d8,
    '_environment_flags': 0x173dc,
    '_dos_environment_offset': 0x1449d,
    '_stack_bottom': 0x1447c,
    '_argument_workspace_size': 0x14484,
    '_argument_workspace_end': 0x14488,
    '_argc_value': 0x28924c,
    '_argv_pointer': 0x289250,
    '_float_formatter': 0x173d0,
    '_comspec': 0x1bfc,
    '_default_shell': 0x1c0c,
    '_cmd_name': 0x1c18,
    '_command_name': 0x1c1c,
    '_stderr_buffer_flags': 0x14295,
    '_static_streams': 0x14254,
    '_static_streams_end': 0x1445c,
    '_standard_streams_end': 0x142d6,
    '_allocation_error_message': 0x1ec0,
    '_default_file_mode': 0x1445d,
    '_recycled_streams': 0x2891dc,
    '_stream_hook': 0x144a5,
    '_psp_selector': 0x14478,
    '_previous_keyboard_vector': 0x7abb4,
    '_software_framebuffer': 0x13ff0,
    '_video_backend': 0x2891db,
    '_red_color_distance': 0x28643c,
    '_blue_color_distance': 0x286640,
    '_green_color_distance': 0x286844,
    '_occupied_palette_buckets': 0x289158,
    '_palette_bucket_head': 0x191360,
    '_palette_bucket_next': 0x196350,
    '_lookup_palette_end': 0x27c39d,
    '_palette_neighbor_offsets': 0x2863cc,
    '_visibility_queue': 0x195f50,
    '_art_size': 0x14021,
    '_art_file_count': 0x2863bc,
    '_art_header_version': 0x286b30,
    '_art_header_total_tiles': 0x286ba4,
    '_art_cache_bytes': 0x14025,
    '_art_tile_locks': 0x1ecda0,
    '_gotpic': 0x1ecda0,
    '_camera_z': 0x286ad8,
    '_view_ray_x': 0x286ac8,
    '_view_ray_y': 0x286af8,
    '_wallmost_sqrt_scratch': 0x286b20,
    '_wall_clip_top': 0x286acc,
    '_wall_clip_bottom': 0x286afc,
    '_yb1': 0x1c7160,
    '_yb2': 0x1c9160,
    '_view_x1': 0x1cf160,
    '_view_x2': 0x1d1160,
    '_xb1': 0x1c5160,
    '_xb2': 0x1c3160,
    '_translucent_tile_shift': 0x289146,
    '_mirror_row': 0x2863a0,
    '_mirror_scanline': 0x1dda60,
    '_mirror_z': 0x2863a4,
    '_mirror_sector': 0x289120,
    '_scan_wall_index': 0x1c2160,
    '_camera_x': 0x286ad0,
    '_camera_y': 0x286ad4,
    '_clipsectorlist': 0x195f50,
    '_clipsectnum': 0x28912e,
    '_windowx2': 0x286b98,
    '_windowy2': 0x286b90,
    '_base_plane_visibility': 0x286a94,
    '_ceiling_sqrt_scratch': 0x286b20,
    '_floor_sqrt_scratch': 0x286b20,
    '_tile_x_shift': 0x2891d5,
    '_tile_y_shift': 0x2891d6,
    '_lower_plane_edge': 0x19f360,
    '_upper_plane_edge': 0x19e6e0,
    '_upper_clip_edge': 0x1a3e60,
    '_lower_clip_edge': 0x1a7ce0,
    '_clear_stereo_buffer': 0x13ff0,
    '_display_page_bytes': 0x286b70,
    '_display_page_count': 0x287e80,
    '_permanent_sprite_tail': 0x140cb,
    '_permanent_sprite_head': 0x140cf,
    '_permanent_sprite_queue': 0x191750,
    '_permanent_sprite_phase': 0x14010,
    '_draw_single_page_sprite': 0x13ffd,
    '_color_neighbor_order': 0x140c3,
    '_view_stack_depth': 0x14190,
    '_saved_window_bottom': 0x190350,
    '_saved_window_right': 0x1902e0,
    '_saved_window_top': 0x1902c0,
    '_saved_window_left': 0x1902f0,
    '_saved_startumost': 0x1a31e0,
    '_saved_startdmost': 0x1a7060,
    '_saved_stereo_mode': 0x1902d0,
    '_restored_stereo_mode': 0x14004,
    '_saved_chainstat': 0x190340,
    '_saved_video_backend': 0x190320,
    '_saved_frameplace': 0x190330,
    '_saved_tile_width': 0x190300,
    '_saved_tile_height': 0x190310,
    '_current_brightness': 0x14018,
    '_brightness_video_mode': 0x286b24,
    '_brightness_table': 0x1c1d60,
    '_shutdown_art_handle': 0x1418b,
    '_art_tile_file': 0x1e3d20,
    '_loaded_art_number': 0x2863c4,
    '_art_file_position': 0x2863c8,
    '_art_tile_offsets': 0x1e6fe0,
    '_art_filename': 0x2863a8,
    '_debug_tile_loads': 0x1418f,
    '_tile_load_message': 0x1bd5,
    '_art_tile_cache': 0x1401d,
    '_vesa_pm_set_window': 0x13ff5,
    '_linear_page_addresses': 0x1ec5a0,
    '_skip_bank_switch': 0x286b54,
    '_bank_shift': 0x286b5c,
    '_linear_framebuffer_enabled': 0x286b60,
    '_draw_page_address': 0x286b74,
    '_use_software_framebuffer': 0x286b84,
    '_key_fifo_read': 0x7f87b,
    '_key_fifo_write': 0x7f878,
    '_key_state': 0x6793c,
    '_cd_registers': 0x173f56,
    '_cd_request_segment': 0x173f9e,
    '_cd_driver_offset': 0x173f94,
    '_cd_probe_result': 0x173fa6,
    '_cd_buffers_segment': 0x173fa8,
    '_cd_buffer_offset': 0x173f9c,
    '_cd_request_address': 0x173f88,
    '_cd_track_start': 0x173ee8,
    '_cd_lead_out': 0x173fb5,
    '_cd_header_segment': 0x173fa4,
    '_cd_header_offset': 0x173f98,
    '_cd_header_address': 0x173f50,
    '_cd_driver_name': 0x173fac,
    '_dos_segment': 0x173fa0,
    '_dos_buffer_offset': 0x173f90,
    '_float_sprite_list': 0x6f8bc,
    '_float_sprite_count': 0x2bec,
    '_float_sprite_overflow': 0x244,
    '_audio_timer_handle': 0x1714e8,
    '_audio_sample_rate': 0x1714f0,
    '_audio_driver_buffer_size': 0x171530,
    '_audio_driver_configuration': 0x1714ec,
    '_audio_timer_callback': 0x1715f4,
    '_audio_system_init_error': 0x789,
    '_audio_driver_init_error': 0x7b6,
    '_audio_callback_error': 0x7e3,
    '_audio_configuration_error': 0x814,
    '_sound_index_buffer': 0x171603,
    '_sound_index_storage': 0x16fe2c,
    '_sound_index_entries': 0x16fb1c,
    '_sound_index_memory_error': 0x72a,
    '_sound_archive_filename': 0x75a,
    '_sound_archive_open_error': 0x761,
    '_sound_archive_handle': 0x1714e0,
    '_graphics_stack_floor': 0x1447c,
    '_random_seed': 0x141a4,
    '_stdout_stream': 0x1426e,
    '_graphics_word_a7': 0x16ca7,
    '_graphics_word_a9': 0x16ca9,
    '_graphics_word_a1': 0x16ca1,
    '_graphics_word_a3': 0x16ca3,
    '_cursor_enabled': 0x16c74,
    '_cursor_visible': 0x16c76,
    '_bios_data_offset': 0x16d01,
    '_bios_data_selector': 0x16cf7,
    '_preserve_display': 0x199a4,
    '_hercules_crtc_registers': 0x16e64,
    '_mono_video_offset': 0x16d05,
    '_mono_video_selector': 0x16cf9,
    '_text_page_offset': 0x16c7a,
    '_text_page_count': 0x289208,
    '_video_memory_kib': 0x289210,
    '_active_text_page': 0x16c78,
    '_clipping_enabled': 0x16c70,
    '_saved_clip_left': 0x28921e,
    '_saved_clip_right': 0x289220,
    '_saved_clip_top': 0x289222,
    '_saved_clip_bottom': 0x289224,
    '_screen_width': 0x2891fc,
    '_screen_height': 0x2891fe,
    '_clip_left': 0x289216,
    '_clip_right': 0x289218,
    '_clip_top': 0x28921a,
    '_clip_bottom': 0x28921c,
    '_graphics_error': 0x16c66,
    '_graphics_word_a5': 0x16ca5,
    '_graphics_word_ab': 0x16cab,
    '_graphics_word_ad': 0x16cad,
    '_graphics_word_af': 0x16caf,
    '_drawing_color': 0x16c80,
    '_drawing_action': 0x16c9f,
    '_planar_action_bits': 0x16ec0,
    '_dos_extender_type': 0x1449a,
    '_extender_flags': 0x1449c,
    '_extender_subtype': 0x1449b,
    '_minimum_heap_growth': 0x17498,
    '_low_memory_selector': 0x1419a,
    '_saved_data_selector': 0x289238,
    '_mono_text_selector': 0x16cf9,
    '_color_text_selector': 0x16cfb,
    '_graphics_selector': 0x16cfd,
    '_video_rom_selector': 0x16cff,
    '_mono_text_offset': 0x16d05,
    '_color_text_offset': 0x16d09,
    '_graphics_offset': 0x16d0d,
    '_video_rom_offset': 0x16d11,
    '_cursor_restore_enabled': 0x16c74,
    '_legacy_rgb_palette': 0x17390,
    '_ega_component_bits': 0x1738c,
    '_bit_masks': 0x2024,
    '_token_resume': 0x14250,
    '_pending_console_char': 0x1448c,
    '_dos_major_version': 0x144a3,
    '_dos_error_table_window': 0x16a99,
    '_character_types': 0x1f20,
    '_small_text_character_widths': 0x12df4,
    '_status_character_width': 0x12df4,
    '_near_heap_head': 0x141b8,
    '_near_heap_rover': 0x141bc,
    '_memory_limit': 0x1446c,
    '_dos_reserve_bytes': 0x2892dc,
    '_dos_reserve_high_word': 0x2892de,
    '_debugger_present': 0x199a8,
    '_window_bottom': 0x286b90,
    '_window_top': 0x286b94,
    '_window_right': 0x286b98,
    '_window_left': 0x286b9c,
    '_weapon_bob_angle': 0x12d84,
    '_weapon_bob_scale': 0x12d88,
    '_weapon_bob_limit': 0x12d8c,
    '_weapon_idle': 0x12d90,
    '_common_init_value': 0x17498,
    '_float_support_message': 0x1e8c,
    '_fill_pattern': 0x16c84,
    '_default_fill_pattern': 0x16c8c,
    '_fill_pattern_enabled': 0x16c94,
    '_background_color': 0x16c7c,
    '_viewport_offset_x': 0x16c68,
    '_viewport_offset_y': 0x16c6a,
    '_text_wrap_enabled': 0x16c72,
    '_pattern_transparent': 0x16c95,
    '_pattern_origin_x': 0x16c97,
    '_pattern_origin_y': 0x16c99,
    '_line_pattern': 0x16c9b,
    '_line_pattern_phase': 0x16c9d,
    '_screen_stride': 0x289226,
    '_screen_offset': 0x289228,
    '_cursor_shape': 0x28923c,
    '_palette_size': 0x289204,
    '_video_mode': 0x28920a,
    '_video_device_table': 0x141c4,
    '_graphics_init_pending': 0x16c64,
    '_initial_text_rows': 0x28923a,
    '_initial_video_mode': 0x289246,
    '_adapter_class': 0x28920c,
    '_monitor_class': 0x28920e,
    '_adapter_class_table': 0x16d1c,
    '_monitor_class_table': 0x16d40,
    '_video_memory_table': 0x16d64,
    '_mouse_x_scale': 0x13a81,
    '_mouse_y_scale': 0x13a85,
    '_bitmap_layout_flags': 0x289234,
    '_mode_buffer_offset': 0x28922e,
    '_mode_buffer_selector': 0x289232,
    '_mode_buffer_stride': 0x28922c,
    '_current_buffer_stride': 0x289226,
    '_current_buffer_offset': 0x289228,
    '_pixel_address': 0x2891ec,
    '_bank_selector_callback': 0x2891e8,
    '_pixel_selector': 0x2891f0,
    '_pixel_color': 0x2891f2,
    '_pixel_bit_offset': 0x2891f6,
    '_pixel_mask': 0x2891f4,
    '_two_plane_color_map': 0x16ec4,
    '_current_buffer_selector': 0x289226,
    '_bitmap_bits_per_pixel': 0x289206,
    '_pixel_height': 0x2891fe,
    '_pixel_width': 0x2891fc,
    '_text_rows': 0x289202,
    '_text_columns': 0x289200,
    '_text_window_top': 0x289244,
    '_text_cursor_row': 0x2891f8,
    '_text_cursor_column': 0x2891fa,
    '_text_window_bottom': 0x289240,
    '_text_window_left': 0x289242,
    '_text_window_right': 0x28923e,
    '_difficulty_divisor': 0x7deec,
    '_status_left_tenths': 0x2263,
    '_invalid_difficulty_message': 0xe8,
    '_status_right_tenths': 0x6319c,
    '_world_bounds': 0x16cd5,
    '_world_first_min': 0x16ce7,
    '_world_first_max': 0x16cef,
    '_world_second_min': 0x16ceb,
    '_first_pixel_scale': 0x2892e4,
    '_pixel_first_min': 0x289216,
    '_pixel_first_max': 0x289218,
    '_first_extent': 0x2891fc,
    '_first_extent_scale': 0x2892ec,
    '_reverse_second_axis': 0x16ce5,
    '_world_second_max': 0x16cf3,
    '_second_pixel_scale': 0x2892e0,
    '_pixel_second_min': 0x28921a,
    '_pixel_second_max': 0x28921c,
    '_second_extent': 0x2891fe,
    '_second_extent_scale': 0x2892e8,
    '_errno_value': 0x289258,
    '_dos_error_value': 0x289254,
    '_graphics_active': 0x16c65,
    '_text_attribute': 0x16c71,
    '_viewport_origin_x': 0x16c6c,
    '_viewport_origin_y': 0x16c6e,
    '_graphics_device': 0x289212,
    '_two_plane_device': 0x17008,
    '_adapter_mode_masks': 0x1995c,
    '_invalid_flatten_sector': 0x1710,
    '_invalid_crush_sprite': 0x1732,
    '_sprite_actor_index': 0x709dc,
    '_actor_health': 0x7cefa,
    '_actor_kind': 0x7f0a0,
    '_movement_actor_sprite': 0x7dab8,
    '_movement_sprite_x': 0x2040a0,
    '_movement_sprite_y': 0x2040a4,
    '_movement_sprite_angle': 0x2040bc,
    '_advance_clock': 0x229b,
    '_activation_sprite_index': 0x7497c,
    '_activation_sprite_count': 0x7def0,
    '_activation_counter': 0x7496c,
    '_effect_count': 0x225d,
    '_terminal_x': 0x3e74,
    '_terminal_y': 0x3e78,
    '_terminal_destination_x': 0x3e7c,
    '_terminal_destination_y': 0x3e80,
    '_terminal_destination_level': 0x3e84,
    '_terminal_destination_entry': 0x3e88,
    '_destination_level': 0x2040,
    '_destination_entry': 0x7deee,
    '_terminal_special_case': 0x6793d,
    '_terminal_projectiles': 0x7053c,
    '_projectile_count': 0x2bee,
    '_moving_sprite_count': 0x2be8,
    '_destination_x': 0x7a998,
    '_destination_y': 0x7a99c,
    '_terminal_special_counter': 0x77118,
    '_terminal_table_error': 0x268,
    '_board7_reset': 0x12844,
    '_board5_actor_steps': 0x851b0,
    '_board5_actors': 0x12818,
    '_board5_script_sprites': 0x7494e,
    '_board5_target_x': 0x12820,
    '_board5_target_y': 0x12824,
    '_map_version': 0x286b28,
    '_show_2d_walls': 0x1ec920,
    '_board7_present': 0x12846,
    '_board7_previous_present': 0x12848,
    '_board7_trigger_sectors': 0x1284a,
    '_board7_sector_head': 0x288a4a,
    '_board7_sector_lotag': 0x27c3c2,
    '_board7_key_wall_tile': 0x236fd0,
    '_board7_sprite_tile': 0x2040ae,
    '_board7_key_consumed': 0x12840,
    '_board7_level_flags': 0x203c,
    '_effect_speed': 0x225f,
    '_effect_sprite_xvel': 0x2040c0,
    '_effect_sprite_yvel': 0x2040c2,
    '_effect_sprite_zvel': 0x2040c4,
    '_sequence_actor_sprite': 0x7dab8,
    '_sequence_actor_sector': 0x7d2e4,
    '_sequence_tile_height': 0x1f4020,
    '_sequence_actor_x': 0x799e8,
    '_sequence_actor_y': 0x7a1bc,
    '_sequence_actor_z_offset': 0x79214,
    '_sequence_actor_state': 0x7e2ed,
    '_sequence_actor_flag': 0x7f67f,
    '_sequence_actor_first': 0x7e4e2,
    '_sequence_actor_frame': 0x7e6d7,
    '_sequence_sprite_tile': 0x2040ae,
    '_sequence_sprite_yrepeat': 0x2040b5,
    '_proximity_player_x': 0x5ad9c,
    '_proximity_player_y': 0x5ad5c,
    '_proximity_player_z': 0x5ad1c,
    '_proximity_player_sector': 0x5acfc,
    '_proximity_sprite_x': 0x2040a0,
    '_proximity_sprite_y': 0x2040a4,
    '_proximity_sprite_z': 0x2040a8,
    '_proximity_sprite_tile': 0x2040ae,
    '_proximity_sprite_sector': 0x2040b8,
    '_hit_sprite_lotag': 0x2040c6,
    '_hit_actor_index': 0x709dc,
    '_hit_actor_health': 0x7cefa,
    '_hit_sprite_sector': 0x2040b8,
    '_hit_sprite_cstat': 0x2040ac,
    '_hit_sprite_owner': 0x2040be,
    '_player_sprite': 0x62f2c,
    '_held_item': 0x2bf6,
    '_hit_sprite_tile': 0x2040ae,
    '_hit_sprite_z': 0x2040a8,
    '_sector_floor_z': 0x27c3a8,
    '_hit_sprite_xrepeat': 0x2040b2,
    '_held_sprite_type': 0x2bf6,
    '_holding_sprite': 0x2bfa,
    '_board_path_data': 0x4d1c,
    '_board_path_sectors': 0x82c90,
    '_atexit_hook': 0x141ac,
    '_int23_exit_hook': 0x141b0,
    '_fpe_exit_hook': 0x141b4,
    '_exit_callback_count': 0x17aba0,
    '_exit_callbacks': 0x17ab20,
    '_cd_drive_letter': 0x173fa2,
    '_player_x': 0x5ad9c,
    '_player_y': 0x5ad5c,
    '_null_crusher_sound': 0x14e9,
    '_text_seek_error': 0xbc5,
    '_text_read_error': 0xbe6,
    '_text_archive_index': 0x12d9c,
    '_text_archive_records': 0x12da0,
    '_text_archive_record': 0x12da4,
    '_text_archive_message': 0x12da8,
    '_active_text_message': 0x7711c,
    '_text_message_timeout': 0x77108,
    '_mouse_records': 0x13a42,
    '_mouse_entries': 0x1745bc,
    '_mouse_button_records': 0x13a03,
    '_mouse_button_entries': 0x1745b0,
    '_mouse_sensitivity_selection': 0x1745c8,
    '_mouse_sensitivity_title': 0x120e,
    '_mouse_sensitivity_multiplier': 0x1220,
    '_mouse_sensitivity_divisor': 0x1224,
    '_key_records': 0x13656,
    '_key_entries': 0x1741f4,
    '_key_scan_names': 0x13154,
    '_key_blank_name': 0xd84,
    '_key_menu_row_format': 0x1098,
    '_key_menu_title': 0x10a0,
    '_key_menu_prompt': 0x10b0,
    '_key_menu_rejected': 0x10bc,
    '_key_action_labels': 0x13558,
    '_key_bindings_one_based': 0x1363c,
    '_key_forward': 0x1363d,
    '_key_entries_one_based': 0x1741f0,
    '_key_menu_selection': 0x17425c,
    '_key_menu_rows': 0x174268,
    '_key_action_records': 0x1388d,
    '_key_action_entries': 0x1741e8,
    '_key_confirm_records': 0x13863,
    '_key_confirm_entries': 0x1741e0,
    '_main_menu_records': 0x12e18,
    '_main_entries': 0x173ff0,
    '_pause_records': 0x12ec0,
    '_pause_entries': 0x174028,
    '_options_records': 0x12f68,
    '_options_entries': 0x174010,
    '_confirm_records': 0x13010,
    '_confirm_entries': 0x173fe8,
    '_confirm_selection': 0x1740e4,
    '_confirm_menu_title': 0xd65,
    '_key_confirm_selection': 0x174258,
    '_key_confirm_title': 0x1086,
    '_mouse_settings_selection': 0x1745ac,
    '_mouse_settings_title': 0x125b,
    '_key_settings_selection': 0x174260,
    '_key_settings_title': 0x10c7,
    '_controller_records': 0x130e4,
    '_controller_entries': 0x1740d0,
    '_default_key_bindings': 0x13624,
    '_active_key_bindings': 0x1363d,
    '_configuration_true': 0x955,
    '_configuration_true_output': 0x959,
    '_configuration_false_output': 0x95d,
    '_text_archive_filename': 0xbbc,
    '_audio_config_filename': 0x6d4,
    '_audio_config_open_error': 0x6df,
    '_digital_section': 0x6fa,
    '_device_id_key': 0x702,
    '_device_port_key': 0x70b,
    '_device_dma_key': 0x716,
    '_device_irq_key': 0x720,
    '_audio_device_id': 0x1715f0,
    '_audio_device_port': 0x171548,
    '_audio_device_dma': 0x171550,
    '_audio_device_irq': 0x17154c,
    '_hex_digit_set': 0x12cf0,
    '_hex_place_values': 0x12cf4,
    '_saved_text_mode': 0x12d70,
    '_saved_text_width': 0x12d74,
    '_saved_text_height': 0x12d78,
    '_video_dos_buffer_size': 0x13fe8,
    '_video_dos_allocation': 0x13fec,
    '_vesa_probe_attempted': 0x13ff4,
    '_video_settings_filename': 0x9c1,
    '_text_mode': 0x12d70,
    '_text_width': 0x12d74,
    '_text_height': 0x12d78,
    '_video_settings_record': 0x173d38,
    '_video_setup_pending': 0x173d48,
    '_save_preview_pixels': 0x203c98,
    '_save_preview_lock': 0x1f9c9e,
    '_save_preview_filename': 0xd19,
    '_save_preview_format': 0xd21,
    '_game_configuration_filename': 0xce4,
    '_mouse_button_bindings': 0x139f4,
    '_pending_mouse_action': 0x13a89,
    '_mouse_action_keys': 0x1363d,
    '_mouse_key_state': 0x6793c,
    '_previous_mouse_action': 0x13a8d,
    '_mouse_input_actions': 0x7defc,
    '_stored_audio_settings': 0x13b4d,
    '_mouse_scales': 0x13a81,
    '_movement_limits': 0x13b9f,
    '_cd_device_handle': 0x173f96,
    '_first_cd_track': 0x173f8e,
    '_last_cd_track': 0x173f9a,
    '_selected_cd_track': 0x12d7c,
    '_active_cd_track': 0x12d80,
    '_cd_playback_pending': 0x173faa,
    '_cd_paused_message': 0xb80,
    '_serial_uses_uart': 0x13cdd,
    '_cd_resumed_message': 0xb8a,
    '_cd_status_buffer': 0x67e3c,
    '_cd_stopped_message': 0xb9b,
    '_cd_reset_message': 0xbac,
    '_text_archive_handle': 0x12d98,
    '_text_archive_open': 0x12d94,
    '_timer_callback_handle': 0x1714dc,
    '_timer_error': 0x171600,
    '_timer_init_error': 0x61c,
    '_timer_callback_error': 0x647,
    '_remove_timer_error': 0x674,
    '_shutdown_timer_error': 0x6a1,
    '_crush_view_kick': 0x13bb4,
    '_player_horizon': 0x62f8c,
    '_intro_visibility': 0x286ba8,
    '_player_sector': 0x5acfc,
    '_player_z': 0x5ad1c,
    '_player_angle': 0x6308c,
    '_actor_active': 0x7ecb6,
    '_actor_level': 0x7eac1,
    '_actor_sprite': 0x7dab8,
    '_held_sprite': 0x2bf8,
    '_discard_error': 0x2ac,
    '_save_error': 0x288,
    '_saved_actor_positions': 0x772c4,
    '_saved_actor_lotag': 0x7d6ce,
    '_restore_count': 0x3e04,
    '_restore_addresses': 0x1a234,
    '_restore_values': 0x1b234,
    '_crusher_bad_sector': 0x145c,
    '_headspritesect': 0x28891e,
    '_nextspritesect': 0x1f9ca0,
    '_crusher_floor': 0x27c3a8,
    '_crusher_ceiling': 0x27c3a4,
    '_crusher_sprite_tile': 0x2040ae,
    '_crusher_sprite_repeat': 0x2040b5,
    '_crushed_sprite_bad_sector': 0x14a3,
    '_crushed_sprite_null_record': 0x14c8,
    '_crusher_null_record': 0x1481,
    '_crush_view_before': 0x17ab14,
    '_crush_view_after': 0x17ab18,
})
FUNCTION_ADDRESSES.update({
    'memmove_': 0x62d49,
    'build_palette_fade_tables_': 0x36305,
    'update_palette_fade_': 0x366f2,
    'scale_fade_palette_': 0x365b6,
    'palette_fade_shared_return_': 0x36587,
    'palette_fade_changed_address_': 0x367ab,
    'wait_vertical_retrace_': 0x40b82,
    'write_vga_palette_': 0x40b99,
    'updatesector_': 0x542c4,
    'restore_board_actor_sprites_': 0x26749,
    'changespritesect_': 0x50bc3,
    'resolve_teleport_destination_': 0x2e7f7,
    'run_recorded_session_': 0x2e350,
    'prepare_loaded_board_': 0x27a8c,
    'initialize_board_entry_': 0x2e14f,
    'board_entry_finish_': 0x2e347,
    'board_entry_default_palette_': 0x2e31e,
    'board_player_palette_finish_': 0x2e330,
    'makepalookup_': 0x593b4,
    'reset_playback_timer_': 0x4c0b0,
    'snapshot_playback_input_': 0x2d1bd,
    'process_playback_frame_': 0x2d23e,
    'render_playback_frame_': 0x2c48d,
    'shutdown_engine_': 0x4b390,
    'find_spawn_position_': 0x2e5fc,
    'spawn_try_sector_': 0x2e613,
    'spawn_test_retry_budget_': 0x2e7e4,
    'pushmove_': 0x53edd,
    'shutdown_game_': 0x3b34d,
    'run_menu_loop_': 0x3963b,
    'truncate_magnitude_': 0x73f0c,
    'truncate_for_i32_': 0x73f00,
    'truncate_for_u32_': 0x73f00,
    'truncate_for_i16_': 0x73f00,
    'truncate_for_u16_': 0x73f00,
    'truncate_for_i8_': 0x73f00,
    'truncate_for_u8_': 0x73f00,
    'update_menu_selection_': 0x39235,
    'read_save_slot_preview_': 0x39cfa,
    'setviewtotile_': 0x5d2f4,
    'setviewback_': 0x5d46d,
    'access_': 0x63130,
    'edit_save_slot_name_': 0x39890,
    'render_save_slot_preview_': 0x39a02,
    'write_save_slot_preview_': 0x39c8b,
    'finish_save_game_menu_': 0x39482,
    'reset_key_bindings_': 0x3a42c,
    'confirm_reset_key_bindings_': 0x3a443,
    'run_mouse_sensitivity_menu_': 0x3aaa9,
    'run_mouse_button_menu_': 0x3abbc,
    'run_key_binding_menu_': 0x3a492,
    'memset_': 0x61350,
    'env_restore_registers_': 0x6e784,
    'format_string_': 0x601f3,
    'validate_key_binding_': 0x3a3b0,
    'run_help_page_menu_': 0x3a753,
    'report_game_error_': 0x26a03,
    'load_sound_archive_': 0x34956,
    'initialize_sound_slots_': 0x34b13,
    'reset_mouse_driver_': 0x5440e,
    'initialize_video_console_': 0x36b6a,
    'load_video_settings_': 0x36952,
    'save_video_settings_': 0x36a16,
    'print_video_settings_help_': 0x3707f,
    'restore_text_video_mode_': 0x36ac2,
    'install_keyboard_interrupt_': 0x2f1fe,
    'initialize_game_timer_': 0x34811,
    'initialize_network_': 0x41542,
    'initialize_game_audio_': 0x34a5a,
    'load_art_files_': 0x4bd46,
    'initcache_': 0x40c49,
    'allocate_permanent_tile_': 0x4bc8e,
    'open_text_archive_': 0x3803e,
    'initialize_ripple_tables_': 0x2eaa2,
    'play_sound_': 0x34f79,
    'apply_sprite_blast_': 0x10d3a,
    'adjust_blast_player_status_': 0x1092e,
    'blast_random_': 0x602d0,
    'blast_distance_root_': 0x4ca38,
    'truncate_st0_': 0x60304,
    'start_blast_sequence_': 0x11fdd,
    'move_sprite_': 0x339b9,
    'deletesprite_': 0x50a09,
    'save_build_map_': 0x4a11a,
    'find_crush_sector_': 0x402d7,
    'classify_sector_hit_': 0x3fccb,
    'activate_sector_': 0x28710,
    'trigger_tagged_crushers_': 0x405b8,
    'is_first_player_sprite_': 0x4037a,
    'crush_sprite_': 0x40a48,
    'activate_crush_sector_': 0x40849,
    'update_level_effects_': 0x40662,
    'get_animation_goal_': 0x2efa1,
    'restore_crusher_registers_': 0x40261,
    'check_crushed_player_': 0x4038a,
    'check_crushed_sprites_': 0x40434,
    'play_crusher_sound_': 0x404d6,
    'request_sample_stop_': 0x62334,
    'print_video_text_': 0x36adf,
    'initialize_color_lookup_': 0x59582,
    'setpalookupaddress_': 0x740e0,
    'fixtransluscence_': 0x743a0,
    'draw_graphics_span_': 0x735c4,
    'clip_graphics_line_': 0x7376b,
    'dispatch_device_line_': 0x71d0f,
    'begin_graphics_device_': 0x70052,
    'end_graphics_device_': 0x7005b,
    'set_cursor_enabled_': 0x6f5bd,
    'dpmi_real_mode_interrupt_': 0x4380a,
    'video_vformat_': 0x62eca,
    'output_video_string_': 0x6eaae,
    'print_video_text_at_': 0x36b0e,
    'prompt_video_mode_': 0x36d0a,
    'prompt_video_settings_': 0x36f73,
    'set_text_position_': 0x6ebf2,
    'get_text_position_': 0x6ebc0,
    'set_video_mode_': 0x6ec8a,
    'return_after_font_setup_': 0x712b2,  # configure_ega_text_font's shared ret
    'resolve_video_mode_': 0x6ed74,
    'detect_display_adapters_': 0x7139e,
    'detect_legacy_display_adapters_': 0x71471,
    'detect_mono_adapter_': 0x71557,
    'detect_color_adapter_': 0x715d8,
    'probe_video_adapter_': 0x72ed2,
    'probe_crtc_cursor_register_': 0x715ed,
    'initialize_graphics_device_': 0x7003d,
    'shutdown_graphics_device_': 0x70049,
    'set_text_rows_': 0x70e37,
    'configure_text_rows_in_graphics_mode_': 0x71061,
    'configure_text_rows_in_text_mode_': 0x70f1d,
    'initialize_text_pages_': 0x6fbfa,
    'reset_video_state_': 0x6ef09,
    'finish_text_display_reset_': 0x6ed6e,  # shared register restore in set_video_mode
    'reset_text_display_': 0x6f0bb,
    'reset_graphics_aspect_settings_': 0x6eea9,
    'set_graphics_clipping_': 0x71689,
    'read_palette_entry_': 0x718ac,
    'write_palette_entry_': 0x717d7,
    'upload_palette_entries_': 0x7174e,
    'upload_bios_palette_': 0x72cbd,
    'allocate_graphics_dos_buffer_': 0x72d63,
    'free_graphics_dos_buffer_': 0x72df4,
    'call_graphics_real_mode_interrupt_': 0x72e20,
    'set_background_color_': 0x6f1bf,
    'find_legacy_palette_index_': 0x718ef,
    'replace_palette_entry_': 0x716fc,
    'set_text_color_': 0x6f25d,
    'set_text_window_': 0x6f2e7,
    'clear_screen_': 0x6f42c,
    'clear_graphics_display_': 0x6f363,
    'clear_graphics_region_': 0x6f4ac,
    'clear_text_region_': 0x6f50a,
    'startcom_': 0x4204f,
    'disable_interrupts_': 0x603dc,
    'enable_interrupts_': 0x60409,
    'uninstallbicomhandlers_': 0x43243,
    'send_ready_packet_': 0x424ec,
    'send_packet_': 0x424ec,
    'receive_packets_': 0x32407,
    'simulate_real_mode_interrupt_': 0x375e9,
    'segread_': 0x63072,
    'dispatch_interrupt_registers_': 0x67096,
    'service_driver_': 0x66b75,
    'lastwall_': 0x528cf,
    'finish_neighbor_height_': 0x4c1ab,  # shared 12-byte search frame cleanup
    'far_memmove_': 0x630ce,
    'detect_cd_drives_': 0x376bb,
    'prepare_cd_request_buffers_': 0x3771a,
    'allocate_dos_memory_': 0x37659,
    'send_cd_driver_request_': 0x377a7,
    'random_value_': 0x602d0,
    'spawn_sprite_at_position_': 0x11073,
    'set_sprite_motion_': 0x339b9,
    'add_listed_sprite_': 0x134c2,
    'apply_terminal_special_case_': 0x38800,
    'audio_driver_shutdown_': 0x61ca3,
    'audio_system_shutdown_': 0x617d9,
    'audio_system_init_': 0x6177d,
    'audio_driver_init_': 0x61840,
    'load_audio_driver_image_': 0x65f10,
    'allocate_driver_workspace_': 0x661e2,
    'query_driver_interface_': 0x662f6,
    'allocate_audio_buffer_': 0x61e80,
    'driver_command_11_': 0x66b45,
    'driver_configure_secondary_': 0x66777,
    'driver_secondary_command_3_': 0x667fb,
    'driver_secondary_command_2_': 0x667d5,
    'driver_secondary_command_4_': 0x667ac,
    'read_audio_configuration_': 0x3488d,
    'initrandnext_': 0x602ca,
    'draw_intro_screen_': 0x38808,
    'menu_restore_without_ebp_': 0x39482,
    'drawrooms_': 0x44796,
    'drawmasks_': 0x4cc8a,
    'restore_saved_registers_': 0x39481,
    'dpmi_real_mode_interrupt_': 0x4380a,
    'shared_graphics_epilogue_': 0x4abbf,
    'finish_palette_lookup_': 0x4bd3e,
    'finish_color_search_': 0x47f04,
    'finish_vertical_timing_': 0x4918a,
    'finish_save_map_': 0x4918a,
    'kopen4load_': 0x41281,
    'kread_': 0x4137d,
    'kclose_': 0x41503,
    'initspritelists_': 0x507e3,
    'insertsprite_': 0x508b8,
    'finish_load_map_': 0x4918a,
    'finish_screen_text_': 0x4918a,
    'finish_ega_text_': 0x4918a,
    'split_ega_row_start_': 0x55f7e,
    'split_ega_row_check_': 0x560a3,
    'finish_palookup_': 0x4918a,
    'done_palookup_': 0x5957a,
    'engine_malloc_': 0x4478c,
    'getclosestcol_': 0x5976c,
    'finish_restored_view_': 0x4abbe,
    'finish_tile_view_': 0x54374,
    'setvlinebpl_': 0x74090,
    'finish_combined_height_': 0x548c8,
    'finish_ega_brightness_': 0x50344,
    'finish_rgb_brightness_': 0x50344,
    'finish_rintersect_': 0x51fbb,
    'finish_slope_height_': 0x4c944,
    'finish_startup_arguments_': 0x374b1,
    'print_command_line_help_': 0x374b8,
    'strtok_': 0x62fdd,
    'strstr_': 0x62f1b,
    'finish_lintersect_': 0x51fbb,
    'finish_video_shutdown_': 0x4abbe,
    'shutdown_video_backend_': 0x4476c,
    'shutdown_close_art_': 0x41503,
    'finish_tile_load_': 0x4abbe,
    'open_tile_art_': 0x41281,
    'seek_tile_art_': 0x41451,
    'read_tile_art_': 0x4137d,
    'finish_planar_pixel_': 0x4abbf,
    'restore_square_tile_rotation_': 0x4d6c2,
    'finish_rotation_': 0x4c28a,
    'finish_keepaway_': 0x47f04,  # shared cleanup for the clip-line stack frame
    'loadtile_': 0x4bb0d,
    'menu_return_': 0x39234,
    'draw_animated_intro_': 0x388d7,
    'status_banner_cleanup_': 0x385ec,
    'initialize_graphics_once_': 0x6fd95,
    'initialize_graphics_memory_windows_': 0x71b8c,
    'read_graphics_mode_state_': 0x6fc6d,
    'set_and_query_bios_mode_': 0x72180,
    'bios_mode_supported_': 0x72136,
    'end_planar_drawing_': 0x70508,
    'select_graphics_bank_': 0x70d16,
    'apply_graphics_mode_state_': 0x6fe1e,
    'program_hercules_graphics_': 0x701e9,
    'hide_graphics_cursor_': 0x6febd,
    'set_bios_cursor_visible_': 0x6ff26,
    'toggle_graphics_cursor_line_': 0x6ff4b,
    'draw_clipped_solid_line_': 0x71c23,
    'graphics_point_outcode_': 0x736bf,
    'clamp_point_edge_': 0x738c8,
    'return_axis_clip_result_': 0x738c2,  # shared outcode intersection and register restore
    'restore_cursor_if_enabled_': 0x7002e,
    'show_graphics_cursor_': 0x6fe8f,
    'set_drawing_action_': 0x71950,
    'recalculate_coordinate_scales_': 0x7351c,
    'get_drawing_action_': 0x71924,
    'get_fill_pattern_': 0x719a1,
    'set_fill_pattern_': 0x719cb,
    'get_drawing_color_': 0x71a3f,
    'set_drawing_color_': 0x71a46,
    'fill_graphics_rectangle_': 0x71a82,
    'write_text_window_': 0x6e912,
    'scroll_text_window_': 0x6f5cf,
    'get_text_color_': 0x6f22c,
    'map_first_coordinate_': 0x7326a,
    'map_second_coordinate_': 0x73295,
    'map_coordinate_pair_': 0x7347b,
    '__FDFS': 0x73cca,
    '__FSS': 0x73d16,
    '__FSA': 0x73d20,
    '__FSFD': 0x73f84,
    '__FSM': 0x73dcd,
    '__FSD': 0x73e44,
    '__FSI4': 0x73ec4,
    '__I4FS': 0x73f73,
    'u32_to_float_': 0x73f48,
    'get_vesa_mode_info_': 0x43a50,
    'set_absolute_graphics_pair_': 0x7162c,
    'set_nonzero_graphics_pair_': 0x7164b,
    'set_graphics_word_a5_': 0x7166d,
    'set_graphics_word_ab_': 0x71674,
    'set_graphics_pair_ad_': 0x7167b,
    '__CHP': 0x60304,
    'get_errno_address_': 0x67a09,
    'get_dos_error_address_': 0x67a0f,
    'set_errno_': 0x6468e,
    'write_stream_format_': 0x6317c,
    'normalize_separator_': 0x6792c,
    'copy_path_part_': 0x6785e,
    'graphics_available_': 0x6ffe6,
    'replace_drawing_color_': 0x71a64,
    'bitmap_rectangle_size_': 0x71b0b,
    'bitmap_row_bytes_': 0x71b4a,
    'adjust_status_value_': 0x1092e,
    'absolute_long_': 0x602c3,
    'absolute_int_': 0x6032c,
    'route_actor_toward_target_': 0x1d3ee,
    'move_actor_return_': 0x197f0,
    'move_actor_': 0x196b2,
    'setsprite_': 0x506f6,
    'activate_sprite_at_player_': 0x129fc,
    'cansee_': 0x50d33,
    'lintersect_': 0x5261d,
    'getzsofslope_': 0x5e07a,
    'visibility_wall_start_': 0x50da9,
    'visibility_wall_test_': 0x50ed1,
    'visibility_blocked_': 0x50f0b,
    'visibility_cleanup_': 0x50f0d,
    'finish_visibility_': 0x4cc84,
    'finish_wall_push_': 0x4cc84,
    'preparemirror_finish_': 0x5d916,
    'configure_fpu_': 0x6ad8e,
    'completemirror_restore_': 0x4abbb,
    'check_planar_bounds_': 0x5da3a,
    'check_linear_bounds_': 0x5dcc3,
    'check_linear_row_': 0x5ddb6,
    'reverse_linear_row_': 0x5dd30,
    'preparemirror_restore_': 0x52c82,
    'ceiling_sprite_restore_registers_': 0x50347,
    'set_translucent_column_shift_': 0x74310,
    'select_display_page_': 0x4417c,
    'clearallviews_fill_dwords_': 0x5d114,
    'clearallviews_service_timer_': 0x5d23d,
    'prepwall_more_columns_': 0x4764a,
    'prepwall_last_pair_': 0x47733,
    'prepwall_last_column_': 0x477c0,
    'wallfront_return_': 0x4551f,
    'transmaskvline_': 0x4aa28,
    'transmaskvline_pair_': 0x4abc5,
    'translucent_wall_cleanup_': 0x49f26,
    'tile_copy_done_': 0x4cc81,
    'tile_copy_column_test_': 0x4cc74,
    'tile_copy_row_test_': 0x4cc53,
    'tile_copy_first_column_': 0x4cbe0,
    'pushmove_closest_wall_': 0x53f8d,
    'pushmove_test_wall_': 0x5427c,
    'clipinsidebox_': 0x4c0c7,
    'getceilzofslope_': 0x5de70,
    'getflorzofslope_': 0x5df75,
    'krand_': 0x562e5,
    'play_positioned_sound_': 0x34f76,
    'draw_status_message_': 0x3462d,
    'start_negative_delta_effect_': 0x40b14,
    'start_sequence_': 0x11fdd,
    'update_projectiles_': 0x13237,
    'dispatch_hit_event_': 0x2b369,
    'apply_projectile_hit_': 0x13115,
    'flatten_sprite_': 0x40991,
    'fread_': 0x60638,
    'fwrite_': 0x60944,
    'initialize_demo_menu_': 0x3a6be,
    'initialize_difficulty_menu_': 0x3ae44,
    'initialize_audio_menu_': 0x3af04,
    'initialize_control_limits_menu_': 0x3b034,
    'initialize_help_menus_': 0x3a6e8,
    'initialize_mouse_menus_': 0x3a924,
    'initialize_key_menu_': 0x3a345,
    'load_game_configuration_': 0x3818c,
    'find_configuration_key_': 0x35907,
    'replace_configuration_value_': 0x35b8b,
    'copy_configuration_value_': 0x35a66,
    'parse_configuration_integer_': 0x359b8,
    'open_configuration_': 0x35732,
    'find_configuration_section_': 0x35882,
    'write_configuration_value_': 0x35c88,
    'close_configuration_': 0x35824,
    'read_configuration_integer_': 0x35d9c,
    'report_audio_config_error_': 0x26a03,
    'toupper_': 0x62dce,
    'parse_format_flags_': 0x6396f,
    'format_unsigned_': 0x674b6,
    'ultoa_': 0x62ce4,
    'ltoa_': 0x62d2e,
    'format_engine_': 0x635bb,
    'parse_format_specifier_': 0x6383c,
    'convert_format_value_': 0x63b54,
    'call_float_formatter_': 0x63b4d,
    'uppercase_output_': 0x63f9d,
    'format_integer_': 0x674ff,
    'format_signed_integer_': 0x674ff,
    'format_padded_hex_': 0x63a11,
    'format_fixed_point_': 0x63a72,
    'bounded_far_strlen_': 0x639ca,
    'bounded_far_wcslen_': 0x639ee,
    'fatal_runtime_error_': 0x6e69c,
    'unlink_near_heap_': 0x65151,
    'heap_release_restore_': 0x65480,
    'release_empty_heaps_': 0x65190,
    'link_and_initialize_heap_': 0x652f1,
    'resize_dpmi_heap_': 0x651ee,
    'resize_heap_target_': 0x65207,
    'resize_heap_result_': 0x6527c,
    'resize_use_whole_block_': 0x652d3,
    'resize_return_block_': 0x652da,
    'resize_next_heap_': 0x652de,
    'resize_check_heap_': 0x652e1,
    'resize_return_zero_': 0x652e9,
    'resize_restore_': 0x652eb,
    'allocate_dpmi_heap_': 0x653b3,
    'allocate_dpmi_result_': 0x653e4,
    'allocate_dos_fallback_': 0x65401,
    'allocate_dos_heap_': 0x65416,
    'allocate_heap_failure_': 0x6547b,
    'discard_heap_request_': 0x6547d,
    'expand_separate_heap_': 0x65486,
    'expand_return_zero_': 0x65495,
    'expand_check_limit_': 0x65499,
    'expand_allocate_dos_': 0x654cd,
    'expand_check_block_': 0x654e8,
    'heap_release_restore_': 0x65480,
    'free_space_at_break_': 0x65365,
    'notify_debugger_': 0x6e8d2,
    'detect_terminal_': 0x64901,
    'fputc_': 0x64c57,
    'fill_buffer_': 0x64a80,
    'refill_and_get_character_': 0x64a51,
    'allocate_stream_buffer_': 0x64932,
    'read_descriptor_raw_': 0x649a9,
    'read_console_character_': 0x6aea1,
    'flush_matching_streams_': 0x62e88,
    'build_delimiter_map_': 0x67058,
    'copy_dta_to_caller_': 0x675ae,
    'copy_caller_to_dta_': 0x675d1,
    'dos_search_status_': 0x6e78e,
    'tell_': 0x6adb5,
    '_exit_': 0x6036b,
    'startup_exit_': 0x60197,
    'isatty_': 0x656f3,
    '__doclose_': 0x608bb,
    'close_stream_descriptor_': 0x64c20,
    'ftell_': 0x64bf0,
    '__MkTmpFile_': 0x60852,
    'getpid_': 0x64b2b,
    'hex_digit_': 0x60846,
    'remove_': 0x64c52,
    '__shutdown_stream_': 0x60831,
    'free_stream_': 0x6476c,
    '_fsopen_': 0x60587,
    'allocate_stream_': 0x646c4,
    '__doopen_': 0x604bf,
    '__open_flags_': 0x6040b,
    'fseek_': 0x64805,
    'close_file_': 0x605ac,
    'tolower_': 0x6467b,
    'close_stream_': 0x608bb,
    'close_descriptor_': 0x64c20,
    'set_io_mode_': 0x657d8,
    'remove_file_dos_': 0x6af3a,
    'set_dos_errno_': 0x6571d,
    'set_runtime_error_': 0x646b1,
    'flush_stream_': 0x64b31,
    'seek_within_buffer_': 0x647c3,
    'write_stream_descriptor_': 0x6aebe,
    'get_io_mode_': 0x65783,
    'access_': 0x63130,
    'access_translate_': 0x6314d,
    'dosret0_': 0x65711,
    '__set_binary_': 0x61551,
    'set_binary_device_get_': 0x61571,
    'set_binary_dos_error_': 0x61584,
    'set_binary_device_set_': 0x61591,
    'set_binary_success_': 0x615ac,
    'set_binary_restore_': 0x615ae,
    'runtime_init_': 0x6439c,
    'runtime_fini_': 0x64521,
    'write_console_and_exit_': 0x60199,
    'close_streams_from_index_': 0x6ae4f,
    'free_recycled_streams_': 0x647a5,
    'strlen_': 0x60381,
    'apply_video_mode_': 0x37136,
    'parse_hex_digits_': 0x36211,
    'parse_hexadecimal_': 0x361da,
    'atoi_': 0x62c68,
    'free_': 0x6170a,
    'round_heap_request_': 0x65679,
    'write_': 0x62a97,
    'strupr_': 0x62efc,
    'restore_engine_video_mode_': 0x4b04e,
    'flushall_': 0x62e83,
    'sprintf_': 0x601f3,
    'trim_and_uppercase_': 0x383a0,
    'draw_menu_frame_': 0x39511,
    'system_': 0x6025a,
    'getenv_': 0x63fb5,
    'dos_find_first_': 0x67572,
    'select_shell_switch_': 0x6400f,
    'spawnlp_': 0x64385,
    'spawn_with_path_search_': 0x67a33,
    'build_command_tail_': 0x6773b,
    'dos_exec_': 0x67790,
    'stackavail_': 0x67006,
    'common_init_': 0x67474,
    'game_main_': 0x1002c,
    'runtime_exit_': 0x60353,
    'copy_c_string_': 0x675f4,
    'spawnve_': 0x64087,
    'split_path_': 0x678a2,
    'make_path_': 0x6793e,
    'build_child_environment_': 0x67603,
    'probe_executable_': 0x64035,
    'prepare_spawn_': 0x64054,
    'spawn_with_arguments_': 0x67a15,
    'strnicmp_': 0x6751a,
    'search_and_spawn_': 0x6e7a1,
    'check_stack_': 0x67018,
    'strchr_': 0x6e8f8,
    'read_game_data_': 0x2f46b,
    'write_game_data_': 0x309a3,
    'get_audio_flag_a_': 0x35683,
    'get_audio_flag_b_': 0x35693,
    'get_audio_level_a_': 0x356d6,
    'get_audio_level_b_': 0x35704,
    'set_audio_flag_a_': 0x3569c,
    'set_audio_flag_b_': 0x356b9,
    'set_audio_level_a_': 0x356dc,
    'set_audio_level_b_': 0x3570a,
    'stop_cd_driver_playback_': 0x37a85,
    'play_cd_track_': 0x37b22,
    'resume_cd_driver_playback_': 0x37cd5,
    'request_cd_disk_info_': 0x3784f,
    '_dos_setvect_': 0x603de,
    '_dos_getvect_': 0x603a8,
    'read_cd_track_info_': 0x3786d,
    'read_cd_track_start_': 0x378d8,
    'outp_': 0x6039a,
    'initialize_video_mode_': 0x4a480,
    'rebuild_view_angle_table_': 0x56e8f,
    'setview_': 0x56f0a,
    'setaspect_': 0x5708a,
    'draw_view_border_': 0x346f2,
    'report_timer_error_': 0x26a03,
    'timer_initialize_': 0x60b40,
    'timer_register_callback_': 0x60c51,
    'timer_remove_callback_': 0x60fa7,
    'timer_shutdown_': 0x60c17,
    'timer_set_divisor_': 0x61169,
    'program_pit_': 0x64d6f,
    'install_timer_vector_': 0x64db5,
    'mask_timer_irq_': 0x64e70,
    'unmask_timer_irq_': 0x64e9c,
    'restore_timer_vector_': 0x64ec8,
    'chain_original_timer_': 0x64f44,
    'malloc_': 0x6126d,
})
CODE_OFFSETS.update({'save_fpu_state_': 0x545f7, 'restore_fpu_state_': 0x545fc})
CODE_OFFSETS['run_exit_callbacks_'] = 0x30bd6
CODE_OFFSETS['keyboard_interrupt_'] = 0x1f27e
CODE_OFFSETS['advance_timer_clock_'] = 0x247f7
CODE_OFFSETS['vsprintf_putc_'] = 0x52eb7
CODE_OFFSETS['sprintf_putc_'] = 0x501e0

# Instruction operands written by the original self-modifying renderer.
CODE_OFFSETS.update({
    '_translucent_column_shift': 0x644e4,
    '_previous_column_shift': 0x6432c,
    '_opaque_column_shift': 0x6434e,
    '_opaque_group_shift_3': 0x64605,
    '_opaque_group_shift_2': 0x645fa,
    '_opaque_group_shift_1': 0x645d7,
    '_opaque_group_shift_0': 0x645d2,
    '_masked_column_shift': 0x64377,
    '_masked_group_shift_3': 0x64781,
    '_masked_group_shift_2': 0x64763,
    '_masked_group_shift_1': 0x64731,
    '_masked_group_shift_0': 0x6472e,
    '_column_blend_table': 0x644f7,
    '_span_blend_table_0': 0x64c7a,
    '_span_blend_table_1': 0x64ce7,
    '_span_blend_table_2': 0x64cfe,
    '_sprite_blend_table': 0x64a1c,
    '_paired_column_blend_table_0': 0x64e2b,
    '_paired_column_blend_table_1': 0x64e31,
    '_paired_column_blend_table_2': 0x64dc4,
    '_paired_column_blend_table_3': 0x64e54,
    '_opaque_span_palette_0': 0x64169,
    '_opaque_span_palette_1': 0x64191,
    '_opaque_span_palette_2': 0x641b2,
    '_opaque_span_palette_3': 0x64265,
    '_opaque_span_palette_4': 0x64276,
    '_opaque_span_palette_5': 0x642ac,
    '_opaque_span_palette_6': 0x642ba,
    '_previous_column_pitch': 0x64346,
    '_opaque_column_pitch': 0x64351,
    '_masked_column_pitch': 0x6438a,
    '_translucent_column_pitch': 0x64501,
    '_opaque_sprite_pitch': 0x64928,
    '_masked_sprite_pitch': 0x6499c,
    '_translucent_sprite_pitch': 0x64a24,
    '_opaque_group_pitch': 0x6463b,
    '_masked_group_pitch_0': 0x64711,
    '_masked_group_pitch_1': 0x6479f,
    '_paired_column_pitch_0': 0x64d87,
    '_paired_column_pitch_1': 0x64ddc,
    '_paired_column_pitch_2': 0x64e25,
    '_paired_column_pitch_3': 0x64dbe,
    '_paired_column_pitch_4': 0x64e4e,
    '_paired_column_shift_0': 0x64de6,
    '_paired_column_shift_1': 0x64deb,
    '_paired_column_left_palette_0': 0x64e19,
    '_paired_column_right_palette_0': 0x64e1f,
    '_paired_column_left_palette_1': 0x64db8,
    '_paired_column_right_palette_1': 0x64e48,
    '_masked_span_u_step': 0x65274,
    '_masked_span_texture_step': 0x6527c,
    '_masked_span_palette': 0x65282,
    '_masked_span_u_carry_step': 0x65293,
    '_masked_span_v_step': 0x65288,
    '_masked_span_x_shift_0': 0x64adf,
    '_masked_span_y_shift_0': 0x64ae3,
    '_masked_span_x_shift_1': 0x64b3d,
    '_masked_span_y_shift_1': 0x64b41,
    '_masked_span_x_shift_2': 0x64b56,
    '_masked_span_y_shift_2': 0x64b5a,
    '_translucent_span_x_shift_0': 0x64c51,
    '_translucent_span_y_shift_0': 0x64c55,
    '_translucent_span_x_shift_1': 0x64ca3,
    '_translucent_span_y_shift_1': 0x64ca7,
    '_translucent_span_x_shift_2': 0x64cbc,
    '_translucent_span_y_shift_2': 0x64cc0,
    '_unrolled_span_u_step_0': 0x6518f,
    '_unrolled_span_u_step_1': 0x651ab,
    '_unrolled_span_u_step_2': 0x651da,
    '_unrolled_span_u_step_3': 0x651f6,
    '_unrolled_span_u_step_4': 0x65154,
    '_unrolled_span_texture_step_0': 0x65197,
    '_unrolled_span_texture_step_1': 0x651bb,
    '_unrolled_span_texture_step_2': 0x651e2,
    '_unrolled_span_texture_step_3': 0x65206,
    '_unrolled_span_texture_step_4': 0x6515c,
    '_unrolled_span_palette_0': 0x6519d,
    '_unrolled_span_palette_1': 0x651c1,
    '_unrolled_span_palette_2': 0x651e8,
    '_unrolled_span_palette_3': 0x6520c,
    '_unrolled_span_palette_4': 0x65162,
    '_unrolled_span_u_carry_step_0': 0x651b3,
    '_unrolled_span_u_carry_step_1': 0x651cd,
    '_unrolled_span_u_carry_step_2': 0x651fe,
    '_unrolled_span_u_carry_step_3': 0x65218,
    '_unrolled_span_u_carry_step_4': 0x65168,
    '_unrolled_span_v_step_0': 0x651a3,
    '_unrolled_span_v_step_1': 0x651c7,
    '_unrolled_span_v_step_2': 0x651ee,
    '_unrolled_span_v_step_3': 0x65212,
    '_unrolled_span_v_step_4': 0x6516e,
})


# These small-model operands address the original DATA object through DS.
# Each entry identifies the exact routine, operand, external, and opcode.
SMALL_MODEL_DATA_REFERENCES = {
    'clear_text_region_': {
        22: ('_video_mode', b'\x66\x83\x3d'),
        31: ('_mono_text_selector', b'\x8e\x25'),
        36: ('_mono_text_offset', b'\xa1'),
        44: ('_color_text_selector', b'\x8e\x25'),
        49: ('_color_text_offset', b'\xa1'),
        56: ('_text_columns', b'\x0f\xbf\x1d'),
        68: ('_bios_data_offset', b'\x8b\x15'),
        74: ('_bios_data_selector', b'\x8e\x05'),
        94: ('_active_text_page', b'\x0f\xbf\x1d'),
        114: ('_text_attribute', b'\x66\x0f\xb6\x0d'),
        158: ('_text_columns', b'\x0f\xbf\x15'),
    },
    'call_graphics_real_mode_interrupt_': {
        16: ('_dos_extender_type', b'\x80\x3d'),
    },
    'getenv_': {10: ('_environment_vector', b'\x8b\x35')},
    'program_hercules_graphics_': {
        7: ('_bios_data_offset', b'\xa1'),
        13: ('_bios_data_selector', b'\x8e\x05'),
        48: ('_hercules_crtc_registers', b'\x0f\xb6\x90'),
        78: ('_mono_video_offset', b'\x8b\x3d'),
        85: ('_mono_video_selector', b'\x66\x8b\x15'),
        117: ('_bios_data_offset', b'\xa1'),
        123: ('_bios_data_selector', b'\x8e\x05'),
    },
    'detect_legacy_display_adapters_': {
        96: ('_bios_data_offset', b'\xa1'),
        102: ('_bios_data_selector', b'\x8e\x05'),
    },
    'detect_display_adapters_': {
        104: ('_bios_data_offset', b'\xa1'),
        110: ('_bios_data_selector', b'\x8e\x05'),
    },
    'set_and_query_bios_mode_': {
        20: ('_bios_data_offset', b'\xa1'),
        26: ('_bios_data_selector', b'\x8e\x05'),
        67: ('_preserve_display', b'\x66\x83\x3d'),
    },
    'apply_graphics_mode_state_': {
        8: ('_graphics_active', b'\xc6\x05'),
        24: ('_pixel_width', b'\x66\x89\x35'),
        31: ('_pixel_height', b'\x66\x89\x15'),
        38: ('_palette_size', b'\x66\x89\x1d'),
        45: ('_bitmap_bits_per_pixel', b'\x66\x89\x0d'),
        53: ('_mode_buffer_offset', b'\xa3'),
        63: ('_text_page_count', b'\x66\x89\x15'),
        72: ('_mode_buffer_selector', b'\x66\xa3'),
        82: ('_mode_buffer_stride', b'\x66\x89\x15'),
        89: ('_bitmap_layout_flags', b'\x66\x09\x05'),
        99: ('_current_buffer_stride', b'\x66\x89\x15'),
        104: ('_current_buffer_offset', b'\xa3'),
    },
    'hide_graphics_cursor_': {
        6: ('_cursor_visible', b'\x66\x83\x3d'),
        15: ('_graphics_active', b'\x80\x3d'),
        34: ('_active_text_page', b'\x0f\xbf\x05'),
        40: ('_bios_data_offset', b'\x8b\x15'),
        50: ('_bios_data_selector', b'\x8e\x05'),
        64: ('_text_cursor_row', b'\x0f\xbf\x05'),
        71: ('_text_cursor_column', b'\x0f\xbf\x15'),
        95: ('_cursor_visible', b'\x66\xc7\x05'),
    },
    'set_bios_cursor_visible_': {6: ('_cursor_shape', b'\x66\x8b\x0d')},
    'set_text_rows_': {
        9: ('_graphics_error', b'\x66\xc7\x05'),
        22: ('_graphics_active', b'\x80\x3d'),
        50: ('_graphics_error', b'\x66\x83\x3d'),
        65: ('_bios_data_offset', b'\xa1'),
        71: ('_bios_data_selector', b'\x8e\x05'),
        99: ('_text_rows', b'\x66\xa3'),
        105: ('_graphics_active', b'\x80\x3d'),
        125: ('_text_window_top', b'\x66\xc7\x05'),
        134: ('_text_window_left', b'\x66\xc7\x05'),
        143: ('_text_cursor_row', b'\x66\xc7\x05'),
        152: ('_text_cursor_column', b'\x66\xc7\x05'),
        160: ('_text_rows', b'\x66\xa1'),
        167: ('_text_page_offset', b'\x66\xc7\x05'),
        178: ('_text_window_bottom', b'\x66\xa3'),
        184: ('_text_columns', b'\x66\xa1'),
        195: ('_text_window_right', b'\x66\xa3'),
        207: ('_active_text_page', b'\x66\xc7\x05'),
        221: ('_text_rows', b'\x66\xa1'),
    },
    'initialize_graphics_once_': {
        5: ('_graphics_init_pending', b'\x80\x3d'),
        14: ('_graphics_init_pending', b'\xc6\x05'),
        31: ('_video_mode', b'\x66\xa1'),
        38: ('_text_rows', b'\x66\x8b\x1d'),
        44: ('_initial_video_mode', b'\x66\xa3'),
        51: ('_initial_text_rows', b'\x66\x89\x1d'),
        56: ('_bios_data_offset', b'\xa1'),
        62: ('_bios_data_selector', b'\x8e\x05'),
        77: ('_text_window_top', b'\x66\xc7\x05'),
        89: ('_text_window_left', b'\x66\xc7\x05'),
        101: ('_text_window_bottom', b'\x66\x89\x1d'),
        107: ('_text_cursor_row', b'\x66\xa3'),
        113: ('_text_columns', b'\x66\xa1'),
        123: ('_text_cursor_column', b'\x66\x89\x15'),
        129: ('_text_window_right', b'\x66\xa3'),
    },
    'read_graphics_mode_state_': {
        7: ('_pixel_width', b'\x66\xc7\x05'),
        16: ('_pixel_height', b'\x66\xc7\x05'),
        25: ('_bitmap_bits_per_pixel', b'\x66\xc7\x05'),
        34: ('_bitmap_layout_flags', b'\x66\xc7\x05'),
        41: ('_bios_data_offset', b'\xa1'),
        47: ('_bios_data_selector', b'\x8e\x05'),
        75: ('_text_rows', b'\x66\xa3'),
        80: ('_bios_data_offset', b'\xa1'),
        86: ('_bios_data_selector', b'\x8e\x05'),
        105: ('_text_columns', b'\x66\xa3'),
        117: ('_palette_size', b'\x66\xc7\x05'),
        135: ('_video_mode', b'\x66\xa3'),
        151: ('_adapter_class_table', b'\x66\x8b\x14\x45'),
        159: ('_monitor_class_table', b'\x66\x8b\x04\x45'),
        165: ('_monitor_class', b'\x66\xa3'),
        176: ('_video_memory_table', b'\x66\x8b\x04\x45'),
        182: ('_video_memory_kib', b'\x66\xa3'),
        190: ('_adapter_class', b'\x66\x89\x15'),
        228: ('_video_memory_kib', b'\x66\x89\x1d'),
        234: ('_graphics_active', b'\x80\x3d'),
        244: ('_adapter_class', b'\x66\x83\x3d'),
        254: ('_text_page_count', b'\x66\xc7\x05'),
        268: ('_bios_data_offset', b'\xa1'),
        274: ('_bios_data_selector', b'\x8e\x05'),
        287: ('_cursor_shape', b'\x66\xa3'),
    },
    'initialize_text_pages_': {
        6: ('_text_rows', b'\x66\xa1'),
        14: ('_text_columns', b'\x66\x0f\xaf\x05'),
        35: ('_bios_data_offset', b'\xa1'),
        43: ('_bios_data_selector', b'\x8e\x05'),
        59: ('_video_memory_kib', b'\x66\x83\x3d'),
        106: ('_text_page_count', b'\x66\x89\x15'),
    },
    'configure_ega_text_font_': {
        84: ('_bios_data_offset', b'\xa1'),
        90: ('_bios_data_selector', b'\x8e\x05'),
        137: ('_cursor_visible', b'\x66\xc7\x05'),
    },
    'set_standard_text_rows_': {
        43: ('_bios_data_offset', b'\xa1'),
        49: ('_bios_data_selector', b'\x8e\x05'),
        80: ('_cursor_visible', b'\x66\xc7\x05'),
    },
    'unmap_coordinate_pair_': {
        31: ('_viewport_origin_x', b'\x0f\xbf\x05'),
        41: ('_pixel_first_min', b'\x0f\xbf\x35'),
        56: ('_world_first_min', b'\x8b\x15'),
        63: ('_world_first_max', b'\xa1'),
        84: ('_pixel_first_max', b'\x0f\xbf\x05'),
        107: ('_world_first_min', b'\xa1'),
        130: ('_viewport_origin_y', b'\x0f\xbf\x05'),
        140: ('_pixel_second_min', b'\x0f\xbf\x0d'),
        158: ('_pixel_second_max', b'\x0f\xbf\x05'),
        185: ('_reverse_second_axis', b'\x66\x83\x3d'),
        193: ('_world_second_max', b'\xa1'),
        199: ('_world_second_min', b'\x8b\x15'),
        220: ('_world_second_max', b'\xa1'),
        243: ('_world_second_min', b'\xa1'),
        249: ('_world_second_max', b'\x8b\x15'),
        269: ('_world_second_max', b'\x8b\x15'),
    },
    'copy_world_bounds_': {14: ('_world_bounds', b'\xbe')},
    'get_video_configuration_': {16: ('_pixel_width', b'\xbe')},
    'get_fill_pattern_': {
        8: ('_fill_pattern', b'\xbe'),
        29: ('_fill_pattern_enabled', b'\x80\x3d'),
    },
    'set_fill_pattern_': {
        8: ('_fill_pattern', b'\xbf'),
        13: ('_default_fill_pattern', b'\xbe'),
        24: ('_fill_pattern_enabled', b'\xc6\x05'),
        42: ('_fill_pattern', b'\xbf'),
        69: ('_default_fill_pattern', b'\xbf'),
        96: ('_fill_pattern_enabled', b'\xc6\x05'),
        107: ('_fill_pattern_enabled', b'\xc6\x05'),
    },
}


def flat_frame_groups(blob):
    """Identify the explicit empty FLAT groups used by the verified Watcom objects.

    Absolute references need frame placement metadata. Other absolute frames
    are only supported for the known small-model DATA operands above.
    """
    names, groups, offset = [''], [], 0
    while offset < len(blob):
        header = Reader(blob[offset:offset+3])
        kind, size = header.number(), header.number(2)
        end = offset+3+size
        if size < 1 or end > len(blob):
            raise ValueError('Truncated OMF record')
        reader = Reader(blob[offset+3:end-1])
        if kind == 0x96:
            while reader.pos < len(reader.data):
                names.append(reader.name())
        elif kind == 0x9a:
            name = reader.index()
            if not 0 < name < len(names):
                raise ValueError('Group name outside LNAMES')
            groups.append(names[name] == 'FLAT' and reader.pos == len(reader.data))
        offset = end
    return {index for index, flat in enumerate(groups, 1) if flat}


# Watcom resolves these direct jumps in the object without an OMF fixup.
# The public entries retain their original, nonadjacent executable spans.
INTERNAL_LEAF_JUMPS = {
    'processreservedmessage_': {
        **dict.fromkeys((32, 171, 515, 534, 603, 714), ('netinitconnection_', 365)),
        39: ('netinitconnection_', 365, 0x85),
        176: ('netinitconnection_', 365, 0x8c),
        226: ('netinitconnection_', 365, 0x84),
        270: ('netinitconnection_', 365, 0x85),
        293: ('netinitconnection_', 365, 0x85),
        608: ('netinitconnection_', 365, 0x8c),
        624: ('netinitconnection_', 365, 0x8d),
        698: ('netinitconnection_', 365, 0x8c),
    },
    'getpacket_': {1424: ('netinitconnection_', 368)},
    'deletespritesect_': {0x1f: ('insertspritesect_', 0x96), 0xce: ('insertspritesect_', 0x96)},
    'deletespritestat_': {0x1f: ('insertspritesect_', 0x96), 0xce: ('insertspritesect_', 0x96)},
    'read_configuration_line_': {141: ('find_configuration_key_', 0xaa)},
    'append_configuration_value_': {
        55: ('find_configuration_key_', 0xaa),
        111: ('find_configuration_key_', 0xaa),
        240: ('find_configuration_key_', 0xaa),
    },
}


# This local tail is compiled into the unlinked insertion candidate.
# The exact image supplies the same pop/pop/pop/pop/pop/ret sequence in transmaskvline.
INTERNAL_EPILOGUE_ALIASES = {
    ('insertspritesect_', 0x96): ('shared_graphics_epilogue_', bytes.fromhex('5f5e5a595bc3')),
}


# Watcom emits both shutdown early exits to a local RET. In FATE those
# conditional jumps use the equivalent RET owned by network initialization.
INTERNAL_SHORT_RETURNS = {
    'uninitmultiplayers_': (
        'network_init_return_', 0x44, ((0x08, 0x7e), (0x2a, 0x7c)),
    ),
}


def bind_short_returns(code, symbol, address, functions, fixup_fields):
    if symbol not in INTERNAL_SHORT_RETURNS:
        return
    target_symbol, local_ret, branches = INTERNAL_SHORT_RETURNS[symbol]
    if address is None or target_symbol not in (functions or {}):
        raise ValueError('Short return requires loaded source and target addresses')
    if local_ret >= len(code) or code[local_ret] != 0xc3:
        raise ValueError('Expected compiler-local near return')
    for site, opcode in branches:
        if (site + 2 > len(code) or code[site] != opcode
                or fixup_fields.intersection(range(site, site + 2))):
            raise ValueError('Invalid short return branch')
        original = int.from_bytes(code[site + 1:site + 2], 'little', signed=True)
        if site + 2 + original != local_ret:
            raise ValueError('Unexpected local short return target')
        displacement = functions[target_symbol] - (address + site + 2)
        if not -128 <= displacement <= 127:
            raise ValueError('Shared return is outside short branch range')
        code[site + 1] = displacement & 0xff



# Status-panel body; its 84-byte entry remains separately verified assembly.
LEAVES['draw_status_panel_'] = (0x35cce, 608)
FUNCTION_ADDRESSES.update({'draw_status_panel_': 0x1067a,
                           'draw_tile_': 0x57181, 'draw_number_text_': 0x385f4})
DATA_OFFSETS.update({
    '_number_format': 0xe4, '_show_left_icon': 0x2038,
    '_show_middle_icon': 0x203a, '_show_right_icon': 0x203c,
    '_status_left_value': 0x225d, '_status_left_tenths': 0x2263,
    '_status_right_values': 0x2277, '_status_right_index': 0x2be2,
    '_status_right_tenths': 0x6319c, '_panel_top': 0x7f898,
    '_window_bottom': 0x286b90, '_window_top': 0x286b94,
    '_window_right': 0x286b98, '_window_left': 0x286b9c,
})


# Gameplay-controller compiler sections; calls enter the original public address.
LEAVES.update({'getpacket_head_': (0x67f85, 914), 'getpacket_tail_': (0x6831b, 511),
               'getpacket_length_order_': (0x68317, 4)})
DATA_OFFSETS.update({'_syncstate': 81116, '_netincnt': 1600824, '_comescape': 1637884, '_comreset': 1637932, '_syncbufleng': 1637944, '_syncbuf_backing': 1638496, '_getmess': 1637952, '_myconnectnum': 1637936, '_otherconnectnum': 1637896, '_inbuf': 1637924, '_inbufplc': 1637820, '_inbufend': 1637872, '_outbufplc': 1637848, '_comresend': 1637876, '_comerror': 1637916, '_incnt': 1637888, '_netinbuf': 1637812, '_netinbufplc': 1637816, '_netinbufend': 1637800})
LEAVES.update({'update_gameplay_head_': (0x39733, 550),
               'update_gameplay_tail_': (0x3996b, 677)})
FUNCTION_ADDRESSES.update({'select_item_': 229592, 'refresh_inventory_': 169035, 'check_teleport_terminals_': 81311, 'absolute_long_': 393923, 'activate_sector_': 165648, 'update_sector_events_': 171220, 'update_periodic_sequences_': 74710, 'update_proximity_sprites_': 66250, 'update_float_sprites_': 79535, 'update_moving_sprite_physics_': 79968, 'update_projectiles_': 78391, 'update_sector_panning_': 73358, 'update_fall_triggers_': 68495, 'update_level_effects_': 263778, 'save_level_and_load_board_': 81645, 'initialize_destination_': 158250, 'update_actor_states_': 124848, 'update_gameplay_': 82227})
DATA_OFFSETS.update({'_inventory_override_request': 424318, '_inventory_override': 19732, '_previous_override': 19734, '_status_right_tenths': 405916, '_saved_status_right': 19736, '_item_enabled': 8807, '_item_stock': 8823, '_item_alternate_stock': 8839, '_saved_item_enabled': 522574, '_saved_item_stock': 522558, '_saved_item_alternate_stock': 522542, '_left_icon': 8248, '_middle_icon': 8250, '_right_icon': 8252, '_effect_count': 8797, '_status_flag': 8801, '_saved_left_icon': 522540, '_saved_middle_icon': 522538, '_saved_right_icon': 522536, '_saved_effect_count': 522534, '_saved_status_flag': 522532, '_game_clock': 2653832, '_last_step_clock': 502160, '_advance_clock': 8859, '_level_sector_ids': 484252, '_level_sector_active': 484254, '_sector_hitag': 2606020, '_level_sector_x': 477596, '_level_sector_y': 477600, '_player_x': 372124, '_player_y': 372060, '_actor_active': 519350, '_actor_level': 518849, '_actor_sprite': 514744, '_sprite_x': 2113696, '_sprite_y': 2113700, '_current_level': 522366, '_level_sector_count': 502332, '_player_sector': 371964, '_special_sector': 515812, '_last_sequence_clock': 8240, '_destination_level': 8256, '_loaded_level': 522365, '_level_left_icon': 502176, '_level_middle_icon': 502178, '_level_right_icon': 502180, '_modified_levels': 515746, '_mod_extension': 720, '_destination_entry': 515822, '_destination_x': 502168, '_destination_y': 502172})

# These main-public entries are supplied separately: menu-loop assembly and
# status-panel compiler contexts. Keep their original main-public tails.
LEAF_ENTRY_PREFIXES = {'run_menu_loop_': 17, 'draw_status_panel_': 84}
# Only these compiler-prefix references may be excluded from the main-public
# tail. Independently verified entry suppliers own the production operands.
LEAF_ENTRY_PREFIX_FIXUPS = {
    'draw_status_panel_': {
        16: ('_window_bottom', False), 23: ('_window_right', False),
        30: ('_window_top', False), 37: ('_window_left', False),
        58: ('_panel_top', False), 80: ('draw_tile_', True),
    },
}


# Unchanged compiler sections surrounding a separately verified assembly island.
# Each row names the real OMF public, kept bounds, and required full public size.
LEAF_CONTEXT_SUFFIXES = {
    'main_caption_setup_': b'\xe8\x00\x00\x00\x00\xc3',
    'main_menu_select_': b'\xa1\x00\x00\x00\x00\xc3',
    'getpacket_length_copy_': b'\xc3',
    'receive_button_low_': b'\xc3',
    'receive_checksum_order_': b'\xc3',
    'receive_message_delta_': b'\xc3',
    'receive_message_clock_': b'\xc3',
    'compare_received_checksums_': b'\xc3',
    'receiver_parity_tick_': b'\xc3',
    'receive_button_high_': b'\xc3',
    'receive_ready_context_': b'\xc3',
    'receive_ready_send_': b'\xe9\x00\x00\x00\x00',
}

# Exact literal prefixes belong to unlinked compiler context, not C coverage.
# public -> (prefix bytes, SHA-256, operand offsets -> literal-prefix offsets,
#            optional placed CODE-object offset for selected literal pointers).
LEAF_CONTEXT_LITERALS = {}

# Complete private contexts, including unlinked stack wrappers and shared tails.
LEAF_CONTEXT_BYTES = {}
# Digest guards keep larger complete contexts compact.
LEAF_CONTEXT_SHA256 = {}
LEAF_CONTEXT_RECORDS = {}

LEAF_CONTEXT_FIXUPS = {
    'main_caption_setup_': {2: ('_loading_caption_columns', False),
                            12: ('_loading_caption', False), 41: ('draw_menu_text_', True)},
    'main_menu_select_': {2: ('_game_in_progress', False),
                          11: ('_main_menu_selection', False),
                          19: ('_main_menu_selection', False),
                          24: ('_menu_dispatch_active', False)},
}

LEAF_CODE_SLICES = {
    'main_menu_resume_guard_': ('dispatch_main_menu_', 0x1d1, 0x1de, 497),
    'main_menu_save_': ('dispatch_main_menu_', 0, 17, 497),
    'main_menu_tick_': ('dispatch_main_menu_', 19, 25, 497),
    'main_menu_zero_': ('dispatch_main_menu_', 17, 19, 497),
    'main_menu_initialize_': ('dispatch_main_menu_', 25, 41, 497),
    'main_menu_caption_': ('main_caption_setup_', 0, 40, 46),
    'main_menu_selection_': ('main_menu_select_', 0, 23, 29),
    'main_menu_loop_': ('dispatch_main_menu_', 0x43, 0x117, 497),
    'main_menu_actions_': ('dispatch_main_menu_', 0x13f, 0x1ae, 497),
    'main_menu_exit_': ('dispatch_main_menu_', 0x1ae, 0x1f1, 497),
    'getpacket_length_order_': ('getpacket_length_copy_', 0, 4, 54),
    'receive_packets_button_low_': ('receive_button_low_', 0, 17, 28),
    'receive_packets_crc_order_': ('receive_checksum_order_', 0, 3, 24),
    'receive_packets_message_delta_': ('receive_message_delta_', 0, 10, 11),
    'receive_packets_message_clock_': ('receive_message_clock_', 0, 20, 21),
    'receive_packets_button_high_': ('receive_button_high_', 0, 9, 10),
    'receive_packets_ready_head_': ('receive_ready_context_', 0, 18, 37),
    'receive_packets_ready_send_': ('receive_ready_send_', 0, 13, 18),
    'receive_packets_checksums_': ('compare_received_checksums_', 0, 105, 106),
    'receive_packets_parity_': ('receiver_parity_tick_', 0, 7, 32),
    'receive_packets_entry_': ('receive_packets_', 0, 342, 910),
    'receive_packets_crc_store_': ('receive_packets_', 345, 370, 910),
    'receive_packets_delta_': ('receive_packets_', 472, 615, 910),
    'receive_packets_buttons_': ('receive_packets_', 636, 687, 910),
    'receive_packets_text_': ('receive_packets_', 696, 739, 910),
    'receive_packets_ready_': ('receive_packets_', 767, 783, 910),
    'receive_packets_ready_test_': ('receive_packets_', 801, 820, 910),
    'receive_packets_poll_': ('receive_packets_', 833, 874, 910),
    'receive_packets_finish_': ('receive_packets_', 876, 910, 910),

    'getpacket_head_': ('getpacket_', 0, 914, 1429),
    'getpacket_tail_': ('getpacket_', 918, 1429, 1429),
    'update_gameplay_head_': ('update_gameplay_', 0, 550, 1245),
    'update_gameplay_tail_': ('update_gameplay_', 568, 1245, 1245),
}



LEAVES.update({
    'receive_packets_entry_': (0x57a07, 342),
    'receive_packets_crc_store_': (0x57b60, 25),
    'receive_packets_delta_': (0x57be2, 143),
    'receive_packets_buttons_': (0x57c82, 51),
    'receive_packets_text_': (0x57cbe, 43),
    'receive_packets_ready_': (0x57d07, 16),
    'receive_packets_ready_test_': (0x57d29, 19),
    'receive_packets_poll_': (0x57d49, 41),
    'receive_packets_finish_': (0x57d79, 34),
})
DATA_OFFSETS.update({
    '_sync_error': 0x3cda,
    '_received_write_index': 0x3ce0,
    '_event_read_index': 0x3ce4,
    '_last_tick': 0x3cea,
    '_local_player': 0x13ce2,
    '_packet': 0x1d92c,
    '_received_checksum': 0x1e5fc,
    '_generated_checksum': 0x1f7fc,
    '_peer_ready_stage': 0x20a1c,
    '_quit_requested': 0x6793d,
    '_message_deadline': 0x7709c,
    '_message_text': 0x7aa70,
    '_message_length': 0x7f874,
})
FUNCTION_ADDRESSES.update({
    'snapshot_input_': 0x2d1bd,
    'receive_ready_send_': 0x3273c,
})

LEAVES.update({
    'receive_packets_checksums_': (0x57b79, 105),
    'receive_packets_button_low_': (0x57c71, 17),
    'receive_packets_crc_order_': (0x57b5d, 3),
    'receive_packets_message_delta_': (0x57ce9, 10),
    'receive_packets_message_clock_': (0x57cf3, 20),
    'receive_packets_button_high_': (0x57cb5, 9),
    'receive_packets_ready_head_': (0x57d17, 18),
    'receive_packets_ready_send_': (0x57d3c, 13),
    'receive_packets_parity_': (0x57d72, 7),
})
DATA_OFFSETS.update({
    '_receiver_button_bytes': 0x5ac3c,
    '_receiver_crc_words': 0x1e5fc,
    '_receiver_crc_cursor': 0x3ce0,
    '_checksum_write_cursor': 0x3cdc,
    '_checksum_received_cursor': 0x3ce0,
    '_checksum_read_cursor': 0x3ce4,
})

# Selected sections of one compiler public may straddle retained assembly.
# Entries record immutable opcodes, compiler target offsets, and original target
# offsets. Only displacement operands in the selected section are rebound.
LEAF_SECTION_BRANCHES = {
    'main_menu_select_': (29, 29, {7: (b'\x74', 17, 17), 15: (b'\xeb', 23, 23)}),
    'receive_packets_': (910, 916, {
        15: (b'\x0f\x84', 901, 907),
        49: (b'\x0f\x8e', 855, 856),
        62: (b'r', 90, 90),
        64: (b'\x0f\x86', 701, 700),
        72: (b'r', 27, 27),
        74: (b'\x0f\x86', 772, 773),
        82: (b'\x0f\x84', 843, 844),
        88: (b'\xeb', 27, 27),
        92: (b'\x0f\x87', 491, 494),
        121: (b'\xe9', 284, 284),
        152: (b't', 175, 175),
        179: (b't', 202, 202),
        206: (b't', 229, 229),
        233: (b't', 273, 273),
        286: (b'\x0f\x8d', 126, 126),
        299: (b't', 370, 370),
        368: (b'\xeb', 292, 292),
        486: (b'\xe9', 27, 27),
        507: (b't', 538, 541),
        541: (b't', 568, 571),
        571: (b't', 598, 601),
        601: (b't', 646, 645),
        649: (b'\x0f\x84', 27, 27),
        696: (b'\xe9', 27, 27),
        720: (b'\xeb', 735, 734),
        737: (b'}', 722, 721),
        767: (b'\xe9', 27, 27),
        801: (b'\x0f\x85', 27, 27),
        814: (b'\x0f\x85', 27, 27),
        838: (b'\xe9', 27, 27),
        850: (b'\xe9', 27, 27),
        868: (b't', 901, 907),
        876: (b'u', 901, 907),
        885: (b't', 895, 901),
        893: (b'\xeb', 901, 907),
    }),
}


def bind_section_branches(code, public, address, functions, fields, kept_start, kept_end, *, metadata=None):
    if metadata is None:
        if public not in LEAF_SECTION_BRANCHES:
            return
        metadata = LEAF_SECTION_BRANCHES[public]
    compiler_size, placed_size, branches = metadata
    if len(code) != compiler_size or address is None or public not in (functions or {}):
        raise ValueError('Section branch public extent/address differs')
    for site, (opcode, compiled_target, placed_target) in branches.items():
        if len(opcode) == 1 and (opcode == b'\xeb' or 0x70 <= opcode[0] <= 0x7f):
            width = 1
        elif opcode == b'\xe9' or (len(opcode) == 2 and opcode[0] == 0x0f and 0x80 <= opcode[1] <= 0x8f):
            width = 4
        else:
            raise ValueError('Unsupported section branch opcode')
        operand, end = site + len(opcode), site + len(opcode) + width
        if (site < 0 or end > len(code) or code[site:operand] != opcode
                or fields.intersection(range(site, end))):
            raise ValueError('Section branch opcode/fixup differs')
        if not 0 <= compiled_target < compiler_size or not 0 <= placed_target < placed_size:
            raise ValueError('Section branch target outside public')
        if end + int.from_bytes(code[operand:end], 'little', signed=True) != compiled_target:
            raise ValueError('Section branch compiler target differs')
        fields.update(range(site, end))
        if any(site < boundary < end for boundary in (kept_start, kept_end)):
            raise ValueError('Section boundary splits a branch')
        if kept_start <= site < kept_end:
            displacement = functions[public] + placed_target - (address + end)
            try:
                code[operand:end] = displacement.to_bytes(width, 'little', signed=True)
            except OverflowError as error:
                raise ValueError('Placed section branch exceeds original width') from error


def leaf_public_name(symbol):
    return LEAF_CODE_SLICES.get(symbol, (symbol,))[0]


def leaf_code_bounds(symbol, public_size):
    if symbol in LEAF_CODE_SLICES:
        if symbol in LEAF_ENTRY_PREFIXES or symbol in LEAF_ENTRY_PREFIX_FIXUPS:
            raise ValueError('A sliced leaf cannot also retain an entry prefix')
        _, start, end, expected_size = LEAF_CODE_SLICES[symbol]
        if public_size != expected_size or not 0 <= start < end <= public_size:
            raise ValueError('Compiler public extent differs from registered leaf slice')
        return start, end
    prefix = LEAF_ENTRY_PREFIXES.get(symbol, 0)
    if not 0 <= prefix < public_size:
        raise ValueError('Retained assembly prefix exceeds the compiler public')
    return prefix, public_size


@lru_cache(maxsize=512)
def parsed_leaf_object(blob):
    """Cache only immutable parser results, never placed code or binding outputs."""
    segments, publics = read_object(blob)
    immutable = tuple(None if segment is None else MappingProxyType(
        {**segment, 'data': bytes(segment['data'])}) for segment in segments)
    return (immutable, tuple(publics), tuple(read_externals(blob)),
            frozenset(flat_frame_groups(blob)), tuple(read_fixups(blob)))


def bind_leaf_details(blob, symbol, values, *, address=None, functions=None,
                      absolute_code=None, code_bindings=None):
    """Return unchanged (code, all_absolute_bindings), plus optional CODE metadata.

    address and returned fixup offsets refer to the placed span after any
    retained assembly entry prefix or registered compiler section.

    code_bindings must be an empty output dict when a CODE pointer is used. It
    receives leaf-relative site -> final object-relative operand, including
    addends. Pass it to verify_leaf_relocations; it is not a relative-call map.
    """
    if code_bindings is not None and (not isinstance(code_bindings, dict) or code_bindings):
        raise ValueError('CODE binding output must be an empty dict; stale metadata rejected')
    segments, publics, externals, flat_groups, fixups = parsed_leaf_object(bytes(blob))
    public_name = leaf_public_name(symbol)
    from bind_board_actor import PUBLICS as board_actor_publics, verify_context as verify_board_actor_context
    if public_name in board_actor_publics:
        verify_board_actor_context(blob, public_name)
    from bind_input_selection import PUBLICS as input_publics, verify_context as verify_input_selection_context
    if public_name in input_publics:
        verify_input_selection_context(blob,public_name)
    if public_name == 'setgamemode_dispatch_context_':
        from bind_setgamemode_dispatch import bind_section
        return bind_section(blob, symbol, address=address, code_bindings=code_bindings)
    from bind_setgamemode_stereo import CONTEXTS as stereo_contexts, verify_context
    if public_name in stereo_contexts:
        verify_context(blob)
    from bind_setgamemode_display import ALLOCATION_PHASES, bind_allocation_phase
    if symbol in ALLOCATION_PHASES:
        return bind_allocation_phase(blob, symbol, address)
    if symbol == 'setgamemode_backend_geometry_':
        from bind_setgamemode_display import bind_backend_geometry
        return bind_backend_geometry(blob, address)
    if symbol == 'setgamemode_display_reset_':
        from bind_setgamemode_display import bind_display_reset
        return bind_display_reset(blob, address)
    if public_name == 'dispatch_main_menu_' and symbol in LEAF_CODE_SLICES:
        from bind_main_menu_sections import bind_section, DATA as menu_data, FUNCTIONS as menu_functions
        # This shared-frame binder supports the fixed production placement.
        # Loaded/alternate execution uses the explicit full-group fixture.
        if (any(name in values and values[name] != target for name, target in menu_data.items())
                or any(name in (functions or {}) and functions[name] != target
                       for name, target in menu_functions.items())
                or set(menu_data).intersection(absolute_code or {})):
            raise ValueError('Main-menu sections require fixed bindings; use the full-group fixture')
        return bind_section(blob, symbol, address=address, code_bindings=code_bindings)
    found = [(seg, off) for seg, off, name in publics if name == public_name]
    if len(found) != 1:
        raise ValueError('Expected exactly one leaf public symbol')
    seg, start = found[0]
    if segments[seg]['cls'] != 'CODE':
        raise ValueError('Leaf is not code')
    end = min([a for s, a, _ in publics if s == seg and a > start]
              or [len(segments[seg]['data'])])
    code = bytearray(segments[seg]['data'][start:end])
    expected_context = LEAF_CONTEXT_BYTES.get(public_name)
    if expected_context is not None and bytes(code) != expected_context:
        raise ValueError('Compiler private context bytes differ')
    expected_digest = LEAF_CONTEXT_SHA256.get(public_name)
    if expected_digest is not None and hashlib.sha256(code).hexdigest() != expected_digest:
        raise ValueError('Compiler private context digest differs')
    suffix = LEAF_CONTEXT_SUFFIXES.get(public_name, b'')
    if suffix and not code.endswith(suffix):
        raise ValueError('Unlinked compiler context suffix differs')
    # The selected border loop already receives the original pixel pointer
    # in EDX. Its excluded MOV EDX,ESI only repeats the private entry copy.
    if (public_name == 'ripple_border_columns_'
            and (code[:3] != bytes.fromhex('5689d6')
                 or code[5:7] != bytes.fromhex('89f2'))):
        raise ValueError('Unlinked ripple pixel copy differs')
    if public_name in LEAF_CONTEXT_RECORDS:
        expected_records = LEAF_CONTEXT_RECORDS[public_name]
        if any(f.target[0] == 2 and not 0 < f.target[1] < len(externals) for f in fixups):
            raise ValueError('Compiler context external index out of range')
        observed_records = [[f.segment, f.offset, f.width, f.location, f.relative,
                             list(f.frame), list(f.target), f.displacement,
                             externals[f.target[1]] if f.target[0] == 2 else None]
                            for f in fixups]
        if (observed_records != expected_records['fixups']
                or sorted(flat_groups) != expected_records['flat_groups']):
            raise ValueError('Compiler context fixup records differ')
    context_fixups = LEAF_CONTEXT_FIXUPS.get(public_name)
    if context_fixups is not None:
        observed = [f for f in fixups if f.segment == seg and start <= f.offset < end]
        if len(observed) != len(context_fixups) or {f.offset-start for f in observed} != context_fixups.keys():
            raise ValueError('Compiler context fixup inventory differs')
        for f in observed:
            expected = context_fixups[f.offset-start]
            if len(expected) not in (2, 3):
                raise ValueError('Invalid compiler context fixup metadata')
            name, relative = expected[:2]
            addend = expected[2] if len(expected) == 3 else 0
            if (type(addend) is not int or not 0 <= addend <= 0xffffffff
                    or f.location != 9 or f.width != 4 or f.target[0] != 2
                    or not 0 < f.target[1] < len(externals)
                    or f.frame[0] != 1 or f.frame[1] not in flat_groups
                    or f.displacement
                    or int.from_bytes(code[f.offset-start:f.offset-start+4], 'little') != addend
                    or (externals[f.target[1]], f.relative) != (name, relative)):
                raise ValueError('Compiler context fixup target/form/addend differs')
    literal = LEAF_CONTEXT_LITERALS.get(public_name)
    literal_sites = {} if literal is None else literal[2]
    literal_base = literal[3] if literal is not None and len(literal) == 4 else None
    if literal is not None:
        if len(literal) not in (3, 4):
            raise ValueError('Invalid compiler literal metadata')
        size, digest = literal[:2]
        if len(literal) == 4 and (type(literal_base) is not int
                                        or not 0 <= literal_base <= 0xffffffff-size):
            raise ValueError('Invalid placed literal CODE offset')
        if (start != size or hashlib.sha256(segments[seg]['data'][:start]).hexdigest() != digest
                or [(s, a, n) for s, a, n in publics if s == seg] != [(seg, start, public_name)]):
            raise ValueError('Compiler literal prefix/layout differs')
        if any(f.segment == seg and (f.offset < start or f.offset+f.width > end-len(suffix))
               for f in fixups):
            raise ValueError('Fixup intersects compiler literal prefix or context suffix')
        observed = [f.offset-start for f in fixups if f.segment == seg and start <= f.offset < end
                    and (f.target[0] == 0 or f.offset-start in literal_sites)]
        if len(observed) != len(literal_sites) or set(observed) != set(literal_sites):
            raise ValueError('Compiler literal fixup inventory differs')
    kept_start, kept_end = leaf_code_bounds(symbol, len(code))
    prefix = LEAF_ENTRY_PREFIXES.get(symbol, 0)
    if address is not None:
        address -= kept_start
    prefix_fixups = LEAF_ENTRY_PREFIX_FIXUPS.get(symbol, {})
    seen_prefix_fixups = set()
    fields = set()
    literal_instructions = {byte for site in literal_sites for byte in range(site-1, site+4)}
    bindings = {}
    generated_code_bindings = {}
    for fix in fixups:
        if fix.segment != seg or not start <= fix.offset < end:
            continue
        offset = fix.offset - start
        if offset < prefix:
            if offset not in prefix_fixups:
                raise ValueError('Relocation in retained assembly prefix')
            if offset + 4 > prefix:
                raise ValueError('Relocation crosses retained assembly prefix boundary')
        if symbol in LEAF_CODE_SLICES and any(
                0 < boundary < len(code) and offset < boundary < offset + 4
                for boundary in (kept_start, kept_end)):
            raise ValueError('Relocation crosses selected leaf boundary')
        if offset not in literal_sites and literal_instructions.intersection(range(offset, offset+4)):
            raise ValueError('Fixup overlaps a compiler literal instruction')
        if offset in literal_sites:
            sites = set(range(offset, offset+4))
            if (fix.location != 9 or fix.width != 4 or fix.relative
                    or fix.target != (0, seg) or fix.displacement
                    or fix.frame[0] != 1 or fix.frame[1] not in flat_groups
                    or not 0 < offset <= len(code)-4 or fields & sites
                    or code[offset-1] != 0xbe
                    or int.from_bytes(code[offset:offset+4], 'little') != literal_sites[offset]
                    or not 0 <= literal_sites[offset] < start):
                raise ValueError('Compiler literal fixup form/addend differs')
            if kept_start <= offset < kept_end:
                if literal_base is None:
                    raise ValueError('Compiler literal operands must remain unlinked')
                if symbol not in LEAF_CODE_SLICES:
                    raise ValueError('Placed literal context requires a registered slice')
                if code_bindings is None:
                    raise ValueError('Selected literal pointer requires CODE binding metadata')
            if address is None:
                raise ValueError('Compiler literal binding requires a loaded address')
            # A separately placed, digest-checked literal prefix may supply the
            # initializer's CODE pointers. Otherwise only private fields bind
            # virtually; cropping excludes their bytes and metadata.
            base = address-start-0x10000 if literal_base is None else literal_base
            value = (base+literal_sites[offset]) & 0xffffffff
            code[offset:offset+4] = value.to_bytes(4, 'little')
            fields.update(sites)
            bindings[offset] = value
            generated_code_bindings[offset] = value
            continue
        if fix.location != 9 or fix.target[0] != 2:
            raise ValueError('Unsupported leaf relocation')
        # Small-model Watcom emits frame-by-target near calls. Both addresses
        # are in the same CODE object, so their displacement needs no frame base.
        small_model_call = (fix.frame == (5, None) and fix.relative
                            and not fix.displacement and offset > 0
                            and code[offset-1:offset+4] == b'\xe8\x00\x00\x00\x00')
        if not 0 < fix.target[1] < len(externals):
            raise ValueError('External index outside table')
        name = externals[fix.target[1]]
        if offset < prefix:
            if prefix_fixups[offset] != (name, fix.relative):
                raise ValueError('Unexpected retained assembly prefix relocation')
            seen_prefix_fixups.add(offset)
        is_code_pointer = not fix.relative and name in (absolute_code or {})
        data_name, opcode = SMALL_MODEL_DATA_REFERENCES.get(public_name, {}).get(offset, (None, b''))
        small_model_data = (fix.frame == (5, None) and not fix.relative
                            and not is_code_pointer and not fix.displacement
                            and data_name == name and offset >= len(opcode)
                            and code[offset-len(opcode):offset+4] == opcode + bytes(4))
        flat_frame = fix.frame[0] == 1 and fix.frame[1] in flat_groups
        if not (flat_frame or small_model_call or small_model_data):
            raise ValueError('Unsupported leaf frame')
        if is_code_pointer and name in values:
            raise ValueError(f'Ambiguous absolute DATA/CODE symbol: {name}')
        if is_code_pointer and code_bindings is None:
            raise ValueError('Absolute CODE binding requires code_bindings output metadata')
        targets = (functions or {}) if fix.relative else (absolute_code if is_code_pointer else values)
        if fix.relative and address is None:
            raise ValueError('Relative binding requires loaded code address')
        if name not in targets:
            raise ValueError(f'Unbound leaf symbol: {name}')
        sites = set(range(offset, offset+4))
        if offset+4 > len(code) or fields & sites:
            raise ValueError('Invalid or overlapping leaf fixups')
        fields.update(sites)
        value = int.from_bytes(code[offset:offset+4], 'little')
        value = value+fix.displacement+targets[name]
        if fix.relative:
            value -= address+offset+4
        value &= 0xffffffff
        code[offset:offset+4] = value.to_bytes(4, 'little')
        if not fix.relative:
            bindings[offset] = value
            if is_code_pointer:
                generated_code_bindings[offset] = value
    for site, spec in INTERNAL_LEAF_JUMPS.get(public_name, {}).items():
        # A third element records the immutable near-Jcc condition byte.
        # Only the displacement is rebound when compiler publics move apart.
        if len(spec) not in (2, 3) or (len(spec) == 3 and not 0x80 <= spec[2] <= 0x8f):
            raise ValueError('Unsupported internal leaf jump form')
        target_symbol, target_offset = spec[:2]
        opcode = b'\xe9' if len(spec) == 2 else bytes((0x0f, spec[2]))
        operand = site + len(opcode)
        instruction_end = operand + 4
        target = [off for s, off, name in publics if s == seg and name == target_symbol]
        alias = INTERNAL_EPILOGUE_ALIASES.get((target_symbol, target_offset))
        placed_symbol, placed_offset = (alias[0], 0) if alias else (target_symbol, target_offset)
        if address is None or placed_symbol not in (functions or {}):
            raise ValueError('Internal leaf jump requires loaded source and target addresses')
        if (len(target) != 1 or site < 0 or instruction_end > len(code)
                or code[site:operand] != opcode
                or fields.intersection(range(site, instruction_end))):
            raise ValueError('Invalid internal leaf jump')
        displacement = int.from_bytes(code[operand:instruction_end], 'little', signed=True)
        if start + instruction_end + displacement != target[0] + target_offset:
            raise ValueError('Unexpected internal leaf jump target')
        if alias:
            epilogue = target[0] + target_offset
            if segments[seg]['data'][epilogue:epilogue + len(alias[1])] != alias[1]:
                raise ValueError('Compiler-local epilogue does not match the shared epilogue')
        displacement = functions[placed_symbol] + placed_offset - (address + instruction_end)
        code[operand:instruction_end] = displacement.to_bytes(4, 'little', signed=True)
    if symbol in LEAF_CODE_SLICES:
        bind_section_branches(code, public_name, address, functions, fields, kept_start, kept_end)
    if seen_prefix_fixups != set(prefix_fixups):
        raise ValueError('Missing retained assembly prefix relocation')
    bind_short_returns(code, public_name, address, functions, fields)
    if code_bindings is not None:
        code_bindings.update((site - kept_start, ref) for site, ref in generated_code_bindings.items()
                             if kept_start <= site < kept_end)
    return bytes(code[kept_start:kept_end]), {site - kept_start: ref for site, ref in bindings.items()
                                               if kept_start <= site < kept_end}


def bind_leaf(blob, symbol, values, **kwargs):
    code, bindings = bind_leaf_details(blob, symbol, values, **kwargs)
    return code, len(bindings)


def verify_leaf_relocations(code, bindings, pointers, address, *, code_bindings=None):
    """Check all original LE pointers with explicit DATA versus CODE object bases."""
    code_bindings = {} if code_bindings is None else code_bindings
    if not isinstance(code_bindings, dict):
        raise ValueError('CODE metadata must be a dict')
    for offset, value in code_bindings.items():
        if (offset not in bindings or bindings[offset] != value
                or not isinstance(offset, int) or offset < 0 or offset + 4 > len(code)
                or int.from_bytes(code[offset:offset + 4], 'little') != value):
            raise ValueError('Stale or inconsistent CODE binding metadata')
    actual = pointer_range(pointers, address, len(code))
    expected = {offset: value+(0x10000 if offset in code_bindings else 0x80000)
                for offset, value in bindings.items()}
    if actual != expected:
        raise ValueError('Original LE relocation sites or targets differ from bound leaf: '
                         + relocation_mismatch(actual, expected))


CODE_OFFSETS['_clearallviews_dispatch_table'] = 0x4d08a
CODE_OFFSETS['_route_navigation_dispatch'] = 0xd38a
CODE_OFFSETS['_pan_dispatch'] = 0x1e5e
CODE_OFFSETS['_directional_sprite_tiles'] = 0x1a1ef
CODE_OFFSETS['_sprite_view_dispatch'] = 0x1a257
CODE_OFFSETS['_board_player_palette_dispatch'] = 0x1e133
FUNCTION_ADDRESSES.update({
    'pan_check_count_': 0x11f76,
    'pan_advance_': 0x11f75,
    'pan_prepare_sector_': 0x11ea0,
})

CODE_OFFSETS.update({
    # Sprite renderer instruction operands, relative to the CODE object.
    '_opaque_sprite_palette': 0x64920,
    '_opaque_sprite_x_fraction_0': 0x64912,
    '_opaque_sprite_x_fraction_1': 0x64939,
    '_opaque_sprite_texture_step_0': 0x6491a,
    '_opaque_sprite_texture_step_1': 0x64941,
    '_opaque_sprite_y_step': 0x6492e,
    '_masked_sprite_palette': 0x64994,
    '_masked_sprite_x_fraction_0': 0x64982,
    '_masked_sprite_x_fraction_1': 0x649ad,
    '_masked_sprite_texture_step_0': 0x6498a,
    '_masked_sprite_texture_step_1': 0x649b5,
    '_masked_sprite_y_step': 0x649a2,
    '_translucent_sprite_palette': 0x64a16,
    '_translucent_sprite_x_fraction_0': 0x64a02,
    '_translucent_sprite_x_fraction_1': 0x64a35,
    '_translucent_sprite_texture_step_0': 0x64a0a,
    '_translucent_sprite_texture_step_1': 0x64a3d,
    '_translucent_sprite_y_step': 0x64a2a,
    # Reverse span renderer operands.
    '_reverse_fraction_step': 0x65335,
    '_reverse_texel_step': 0x6533c,
    '_reverse_second_sample_0': 0x65362,
    '_reverse_second_sample_1': 0x65388,
    '_reverse_pair_fraction_0': 0x65368,
    '_reverse_pair_fraction_1': 0x6538e,
    '_reverse_pair_texel_0': 0x6536e,
    '_reverse_pair_texel_1': 0x65394,
    '_reverse_palette_0': 0x65374,
    '_reverse_palette_1': 0x6537a,
    '_reverse_palette_2': 0x6539a,
    '_reverse_palette_3': 0x653a0,
    '_reverse_palette_single': 0x65342,
    # Operand bytes written by the translucency mode setters.
    '_column_framebuffer_operand': 0x644ee,
    '_column_palette_operand': 0x644f4,
    '_sprite_framebuffer_operand': 0x64a13,
    '_sprite_palette_operand': 0x64a15,
    '_span_first_palette_operand': 0x64c71,
    '_span_first_blend_operand': 0x64c77,
    '_span_left_palette_operand': 0x64cde,
    '_span_left_blend_operand': 0x64ce4,
    '_span_right_palette_operand': 0x64cf5,
    '_span_right_blend_operand': 0x64cfb,
    '_pair_tail_framebuffer_operand': 0x64db1,
    '_pair_tail_palette_operand': 0x64db7,
    '_pair_framebuffer_operand': 0x64e10,
    '_pair_pixel_registers': 0x64e16,
    '_pair_left_palette_operand': 0x64e18,
    '_pair_right_palette_operand': 0x64e1e,
    '_pair_second_framebuffer_operand': 0x64e41,
    '_pair_second_palette_operand': 0x64e47,
})

DATA_OFFSETS.update({'_sqrt_float_bits': 0x286b20, '_sqrt_lookup': 0x1d3160})

LEAVES.update({
    'setup_sprite_horizontal_reverse_': (0x9a8b0, 87),
    'setupspritevline_': (0x99ee0, 46),
    'msetupspritevline_': (0x99f50, 46),
    'tsetupspritevline_': (0x99fc0, 46),
    'initspritelists_': (0x75de3, 213),
    'sectorofwall_': (0x833c6, 170),
    'nextsectorneighborz_': (0x76263, 208),
    'rebuild_view_angle_table_': (0x7c48f, 123),
    'setview_': (0x7c50a, 384),
    'setaspect_': (0x7c68a, 247),
    'keepaway_': (0x7922e, 167),
    'bunchfront_': (0x6ab76, 154),
    'output_signed_8_': (0x936fd, 14),
    'output_signed_16_': (0x9370b, 15),
    'output_unsigned_8_': (0x9371a, 19),
    'output_unsigned_16_': (0x9372d, 20),
    'output_stereo_signed_8_': (0x93741, 20),
    'output_stereo_signed_16_': (0x93755, 22),
    'output_stereo_unsigned_8_': (0x9376b, 31),
    'output_stereo_unsigned_16_': (0x9378a, 33),
    'output_swapped_mono_signed_8_': (0x937ab, 14),
    'output_swapped_mono_signed_16_': (0x937b9, 15),
    'output_swapped_mono_unsigned_8_': (0x937c8, 19),
    'output_swapped_mono_unsigned_16_': (0x937db, 20),
    'output_swapped_stereo_signed_8_': (0x937ef, 20),
    'output_swapped_stereo_signed_16_': (0x93803, 22),
    'output_swapped_stereo_unsigned_8_': (0x93819, 31),
    'output_swapped_stereo_unsigned_16_': (0x93838, 33),
    'output_clipped_mono_signed_8_': (0x93859, 42),
    'output_clipped_mono_signed_16_': (0x93883, 43),
    'output_clipped_mono_unsigned_8_': (0x938ae, 47),
    'output_clipped_mono_unsigned_16_': (0x938dd, 48),
    'output_clipped_stereo_signed_8_': (0x9390d, 78),
    'output_clipped_stereo_signed_16_': (0x9395b, 80),
    'output_clipped_stereo_unsigned_8_': (0x939ab, 89),
    'output_clipped_stereo_unsigned_16_': (0x93a04, 91),
    'output_clipped_swapped_mono_signed_8_': (0x93a5f, 42),
    'output_clipped_swapped_mono_signed_16_': (0x93a89, 43),
    'output_clipped_swapped_mono_unsigned_8_': (0x93ab4, 47),
    'output_clipped_swapped_mono_unsigned_16_': (0x93ae3, 48),
    'output_clipped_swapped_stereo_signed_8_': (0x93b13, 78),
    'output_clipped_swapped_stereo_signed_16_': (0x93b61, 80),
    'output_clipped_swapped_stereo_unsigned_8_': (0x93bb1, 89),
    'output_clipped_swapped_stereo_unsigned_16_': (0x93c0a, 91),
    'segread_': (0x88672, 40),
    'initialize_audio_backend_': (0x8ae02, 882),
    'shutdown_audio_backend_': (0x8b174, 882),
    'draw_menu_text_': (0x5dcd3, 301),
    'load_detector_command_table_': (0x90b4b, 378),
    'find_working_audio_driver_': (0x90cc5, 573),
    'find_next_working_audio_driver_': (0x90f02, 529),
    'detect_audio_driver_': (0x908d4, 631),
    'audio_driver_init_': (0x86e40, 1123),
    'audio_driver_shutdown_': (0x872a3, 477),
    'allocate_audio_buffer_': (0x87480, 201),
    'allocate_dpmi_audio_buffer_': (0x87549, 284),
    'release_dpmi_audio_buffer_': (0x87665, 113),
    'draw_menu_frame_': (0x5eb11, 298),
    'edit_save_slot_name_': (0x5ee90, 370),
    'run_save_game_menu_': (0x5f395, 394),
    'run_load_game_menu_': (0x5f51f, 431),
    'load_audio_driver_image_': (0x8b510, 482),
    'unload_audio_driver_image_': (0x8b6f2, 198),
    'audio_detection_noop_': (0x906ea, 21),
    'open_audio_detector_': (0x906ff, 333),
    'close_audio_detector_': (0x9084c, 136),
    'query_detected_audio_parameters_': (0x91113, 384),
    'apply_detected_audio_parameters_': (0x91293, 187),
    'audio_detection_end_': (0x9134e, 21),
    'audio_detection_lookup_start_': (0x91363, 21),
    'lookup_audio_detector_value_': (0x91378, 42),
    'audio_detection_lookup_end_': (0x913a2, 21),
    'allocate_driver_workspace_': (0x8b7e2, 100),
    'release_driver_workspace_': (0x8b846, 70),
    'set_workspace_allocate_hook_': (0x8b88c, 32),
    'set_workspace_release_hook_': (0x8b8ac, 32),
    'audio_init_noop_': (0x86d68, 21),
    'audio_system_init_': (0x86d7d, 92),
    'audio_system_shutdown_': (0x86dd9, 61),
    'audio_noop_61816_': (0x86e16, 21),
    'audio_noop_6182b_': (0x86e2b, 21),
    'audio_empty_range_stub_657ed_': (0x8aded, 21),
    'audio_empty_range_stub_65ee6_': (0x8b4e6, 21),
    'audio_empty_range_stub_65efb_': (0x8b4fb, 21),
    'audio_empty_range_stub_661b8_': (0x8b7b8, 21),
    'audio_empty_range_stub_661cd_': (0x8b7cd, 21),
    'audio_empty_range_stub_662cc_': (0x8b8cc, 21),
    'audio_empty_range_stub_662e1_': (0x8b8e1, 21),
    'query_driver_interface_': (0x8b8f6, 133),
    'audio_dispatch_noop_': (0x8b97b, 21),
    'audio_empty_range_stub_64cfc_': (0x8a2fc, 1),
    'audio_backend_region_start_': (0x8b990, 1),
    'audio_empty_range_stub_66b74_': (0x8c174, 1),
    'audio_empty_range_stub_67005_': (0x8c605, 1),
    'audio_input_region_start_': (0x913b8, 1),
    'audio_input_region_end_': (0x932f9, 1),
    'audio_output_region_start_': (0x932fc, 1),
    'audio_output_region_end_': (0x93c65, 1),
    'int386x_': (0x8869a, 25),
    'int386_': (0x886b3, 27),
    'dragpoint_': (0x77e22, 173),
    'draw_menu_selection_marker_': (0x5e743, 242),
    'service_audio_driver_0_': (0x876d6, 35),
    'service_audio_driver_1_': (0x876f9, 35),
    'service_audio_driver_2_': (0x8771c, 35),
    'service_audio_driver_3_': (0x8773f, 35),
    'service_audio_driver_4_': (0x87762, 35),
    'audio_noop_62185_': (0x87785, 21),
    'audio_noop_6219f_': (0x8779f, 21),
    'queue_audio_sample_': (0x877b4, 384),
    'request_sample_stop_': (0x87934, 114),
    'request_all_samples_stop_': (0x879a6, 110),
    'audio_noop_62414_': (0x87a14, 21),
    'audio_noop_62429_': (0x87a29, 21),
    'read_driver_field_1c_': (0x87a3e, 66),
    'set_sample_field_2c_': (0x87a80, 136),
    'get_sample_field_2c_': (0x87b08, 118),
    'get_sample_field_58_': (0x87b7e, 118),
    'get_sample_field_30_': (0x87bf4, 118),
    'set_sample_field_44_': (0x87c6a, 134),
    'get_sample_field_44_': (0x87cf0, 118),
    'set_sample_field_34_': (0x87d66, 134),
    'get_sample_field_34_': (0x87dec, 118),
    'get_sample_field_48_': (0x87e62, 118),
    'get_sample_identifier_': (0x87ed8, 100),
    'find_sample_by_identifier_': (0x87f3c, 138),
    'read_driver_field_54_': (0x87fc6, 66),
    'sample_is_inactive_': (0x88008, 122),
    'audio_noop_62a82_': (0x88082, 21),
    'mix_mono_to_mono_signed_8_': (0x917b9, 30),
    'mix_mono_to_mono_unsigned_8_': (0x917d7, 35),
    'mix_mono_to_mono_signed_16_': (0x917fa, 31),
    'mix_mono_to_mono_unsigned_16_': (0x91819, 36),
    'mix_mono_to_stereo_signed_8_': (0x9183d, 33),
    'mix_mono_to_stereo_unsigned_8_': (0x9185e, 38),
    'mix_mono_to_stereo_signed_16_': (0x91884, 34),
    'mix_mono_to_stereo_unsigned_16_': (0x918a6, 39),
    'mix_stereo_to_mono_signed_8_': (0x918cd, 33),
    'mix_stereo_to_mono_unsigned_8_': (0x918ee, 44),
    'mix_stereo_to_mono_signed_16_': (0x9191a, 35),
    'mix_stereo_to_mono_unsigned_16_': (0x9193d, 46),
    'mix_stereo_to_stereo_signed_8_': (0x9196b, 39),
    'mix_stereo_to_stereo_unsigned_8_': (0x91992, 50),
    'mix_stereo_to_stereo_signed_16_': (0x919c4, 41),
    'mix_stereo_to_stereo_unsigned_16_': (0x919ed, 52),
    'resample_mono_to_mono_signed_8_': (0x91a21, 39),
    'resample_mono_to_mono_unsigned_8_': (0x91a48, 44),
    'resample_mono_to_mono_signed_16_': (0x91a74, 45),
    'resample_mono_to_mono_unsigned_16_': (0x91aa1, 50),
    'resample_mono_to_stereo_signed_8_': (0x91ad3, 42),
    'resample_mono_to_stereo_unsigned_8_': (0x91afd, 47),
    'resample_mono_to_stereo_signed_16_': (0x91b2c, 48),
    'resample_mono_to_stereo_unsigned_16_': (0x91b5c, 53),
    'resample_stereo_to_mono_signed_8_': (0x91b91, 47),
    'resample_stereo_to_mono_unsigned_8_': (0x91bc0, 58),
    'resample_stereo_to_mono_signed_16_': (0x91bfa, 49),
    'resample_stereo_to_mono_unsigned_16_': (0x91c2b, 60),
    'resample_stereo_to_stereo_signed_8_': (0x91c67, 53),
    'resample_stereo_to_stereo_unsigned_8_': (0x91c9c, 64),
    'resample_stereo_to_stereo_signed_16_': (0x91cdc, 55),
    'resample_stereo_to_stereo_unsigned_16_': (0x91d13, 66),
    'mix_scaled_mono_to_mono_signed_8_': (0x91d55, 42),
    'mix_scaled_mono_to_mono_unsigned_8_': (0x91d7f, 47),
    'mix_scaled_mono_to_mono_signed_16_': (0x91dae, 43),
    'mix_scaled_mono_to_mono_unsigned_16_': (0x91dd9, 48),
    'mix_scaled_mono_to_stereo_signed_8_': (0x91e09, 62),
    'mix_scaled_mono_to_stereo_unsigned_8_': (0x91e47, 67),
    'mix_scaled_mono_to_stereo_signed_16_': (0x91e8a, 63),
    'mix_scaled_mono_to_stereo_unsigned_16_': (0x91ec9, 68),
    'mix_scaled_stereo_to_mono_signed_8_': (0x91f0d, 45),
    'mix_scaled_stereo_to_mono_unsigned_8_': (0x91f3a, 56),
    'mix_scaled_stereo_to_mono_signed_16_': (0x91f72, 47),
    'mix_scaled_stereo_to_mono_unsigned_16_': (0x91fa1, 58),
    'mix_scaled_stereo_to_stereo_signed_8_': (0x91fdb, 63),
    'mix_scaled_stereo_to_stereo_unsigned_8_': (0x9201a, 74),
    'mix_scaled_stereo_to_stereo_signed_16_': (0x92064, 65),
    'mix_scaled_stereo_to_stereo_unsigned_16_': (0x920a5, 76),
    'resample_scaled_mono_to_mono_signed_8_': (0x920f1, 51),
    'resample_scaled_mono_to_mono_unsigned_8_': (0x92124, 56),
    'resample_scaled_mono_to_mono_signed_16_': (0x9215c, 57),
    'resample_scaled_mono_to_mono_unsigned_16_': (0x92195, 62),
    'resample_scaled_mono_to_stereo_signed_8_': (0x921d3, 71),
    'resample_scaled_mono_to_stereo_unsigned_8_': (0x9221a, 76),
    'resample_scaled_mono_to_stereo_signed_16_': (0x92266, 77),
    'resample_scaled_mono_to_stereo_unsigned_16_': (0x922b3, 82),
    'resample_scaled_stereo_to_mono_signed_8_': (0x92305, 59),
    'resample_scaled_stereo_to_mono_unsigned_8_': (0x92340, 70),
    'resample_scaled_stereo_to_mono_signed_16_': (0x92386, 61),
    'resample_scaled_stereo_to_mono_unsigned_16_': (0x923c3, 72),
    'resample_scaled_stereo_to_stereo_signed_8_': (0x9240b, 77),
    'resample_scaled_stereo_to_stereo_unsigned_8_': (0x92458, 88),
    'resample_scaled_stereo_to_stereo_signed_16_': (0x924b0, 79),
    'resample_scaled_stereo_to_stereo_unsigned_16_': (0x924ff, 90),
    'mix_swapped_mono_to_mono_signed_8_': (0x92559, 30),
    'mix_swapped_mono_to_mono_unsigned_8_': (0x92577, 35),
    'mix_swapped_mono_to_mono_signed_16_': (0x9259a, 31),
    'mix_swapped_mono_to_mono_unsigned_16_': (0x925b9, 36),
    'mix_swapped_mono_to_stereo_signed_8_': (0x925dd, 33),
    'mix_swapped_mono_to_stereo_unsigned_8_': (0x925fe, 38),
    'mix_swapped_mono_to_stereo_signed_16_': (0x92624, 34),
    'mix_swapped_mono_to_stereo_unsigned_16_': (0x92646, 39),
    'mix_swapped_stereo_to_mono_signed_8_': (0x9266d, 33),
    'mix_swapped_stereo_to_mono_unsigned_8_': (0x9268e, 44),
    'mix_swapped_stereo_to_mono_signed_16_': (0x926ba, 35),
    'mix_swapped_stereo_to_mono_unsigned_16_': (0x926dd, 46),
    'mix_swapped_stereo_to_stereo_signed_8_': (0x9270b, 39),
    'mix_swapped_stereo_to_stereo_unsigned_8_': (0x92732, 50),
    'mix_swapped_stereo_to_stereo_signed_16_': (0x92764, 41),
    'mix_swapped_stereo_to_stereo_unsigned_16_': (0x9278d, 52),
    'resample_swapped_mono_to_mono_signed_8_': (0x927c1, 39),
    'resample_swapped_mono_to_mono_unsigned_8_': (0x927e8, 44),
    'resample_swapped_mono_to_mono_signed_16_': (0x92814, 45),
    'resample_swapped_mono_to_mono_unsigned_16_': (0x92841, 50),
    'resample_swapped_mono_to_stereo_signed_8_': (0x92873, 42),
    'resample_swapped_mono_to_stereo_unsigned_8_': (0x9289d, 47),
    'resample_swapped_mono_to_stereo_signed_16_': (0x928cc, 48),
    'resample_swapped_mono_to_stereo_unsigned_16_': (0x928fc, 53),
    'resample_swapped_stereo_to_mono_signed_8_': (0x92931, 47),
    'resample_swapped_stereo_to_mono_unsigned_8_': (0x92960, 58),
    'resample_swapped_stereo_to_mono_signed_16_': (0x9299a, 49),
    'resample_swapped_stereo_to_mono_unsigned_16_': (0x929cb, 60),
    'resample_swapped_stereo_to_stereo_signed_8_': (0x92a07, 53),
    'resample_swapped_stereo_to_stereo_unsigned_8_': (0x92a3c, 64),
    'resample_swapped_stereo_to_stereo_signed_16_': (0x92a7c, 55),
    'resample_swapped_stereo_to_stereo_unsigned_16_': (0x92ab3, 66),
    'mix_scaled_swapped_mono_to_mono_signed_8_': (0x92af5, 42),
    'mix_scaled_swapped_mono_to_mono_unsigned_8_': (0x92b1f, 47),
    'mix_scaled_swapped_mono_to_mono_signed_16_': (0x92b4e, 43),
    'mix_scaled_swapped_mono_to_mono_unsigned_16_': (0x92b79, 48),
    'mix_scaled_swapped_mono_to_stereo_signed_8_': (0x92ba9, 62),
    'mix_scaled_swapped_mono_to_stereo_unsigned_8_': (0x92be7, 67),
    'mix_scaled_swapped_mono_to_stereo_signed_16_': (0x92c2a, 63),
    'mix_scaled_swapped_mono_to_stereo_unsigned_16_': (0x92c69, 68),
    'mix_scaled_swapped_stereo_to_mono_signed_8_': (0x92cad, 45),
    'mix_scaled_swapped_stereo_to_mono_unsigned_8_': (0x92cda, 56),
    'mix_scaled_swapped_stereo_to_mono_signed_16_': (0x92d12, 47),
    'mix_scaled_swapped_stereo_to_mono_unsigned_16_': (0x92d41, 58),
    'mix_scaled_swapped_stereo_to_stereo_signed_8_': (0x92d7b, 63),
    'mix_scaled_swapped_stereo_to_stereo_unsigned_8_': (0x92dba, 74),
    'mix_scaled_swapped_stereo_to_stereo_signed_16_': (0x92e04, 65),
    'mix_scaled_swapped_stereo_to_stereo_unsigned_16_': (0x92e45, 76),
    'resample_scaled_swapped_mono_to_mono_signed_8_': (0x92e91, 51),
    'resample_scaled_swapped_mono_to_mono_unsigned_8_': (0x92ec4, 56),
    'resample_scaled_swapped_mono_to_mono_signed_16_': (0x92efc, 57),
    'resample_scaled_swapped_mono_to_mono_unsigned_16_': (0x92f35, 62),
    'resample_scaled_swapped_mono_to_stereo_signed_8_': (0x92f73, 71),
    'resample_scaled_swapped_mono_to_stereo_unsigned_8_': (0x92fba, 76),
    'resample_scaled_swapped_mono_to_stereo_signed_16_': (0x93006, 77),
    'resample_scaled_swapped_mono_to_stereo_unsigned_16_': (0x93053, 82),
    'resample_scaled_swapped_stereo_to_mono_signed_8_': (0x930a5, 59),
    'resample_scaled_swapped_stereo_to_mono_unsigned_8_': (0x930e0, 70),
    'resample_scaled_swapped_stereo_to_mono_signed_16_': (0x93126, 61),
    'resample_scaled_swapped_stereo_to_mono_unsigned_16_': (0x93163, 72),
    'resample_scaled_swapped_stereo_to_stereo_signed_8_': (0x931ab, 77),
    'resample_scaled_swapped_stereo_to_stereo_unsigned_8_': (0x931f8, 88),
    'resample_scaled_swapped_stereo_to_stereo_signed_16_': (0x93250, 79),
    'resample_scaled_swapped_stereo_to_stereo_unsigned_16_': (0x9329f, 90),
    'settransnormal_': (0x999d0, 127),
    'settransreverse_': (0x99a50, 127),
    'nsqrt_': (0x7206e, 60),
    'uninitmultiplayers_': (0x66c4f, 69),
    'deletespritesect_': (0x7601d, 211),
    'deletespritestat_': (0x760f0, 211),
    'insertspritesect_': (0x75ecd, 158),
    'insertspritestat_': (0x75f6b, 158),
    'tolower_': (0x89c7b, 14),
    'float_positive_zero_': (0x995da, 3),
    'float_largest_finite_': (0x995dd, 11),
})

LEAVES['wait_vertical_retrace_'] = (0x66182, 23)
LEAVES['bios_print_screen_'] = (0x79a68, 3)
LEAVES['save_fpu_state_'] = (0x89bf7, 5)
LEAVES['restore_fpu_state_'] = (0x89bfc, 4)
LEAVES['or_masked_byte_'] = (0x991a5, 6)
LEAVES['xor_masked_byte_'] = (0x991bb, 6)
LEAVES['step_planar_left_'] = (0x9783a, 7)
LEAVES['step_planar_right_'] = (0x97833, 7)
LEAVES['step_interleaved_up_'] = (0x977f7, 18)
LEAVES['step_interleaved_down_'] = (0x97809, 18)
LEAVES['scan_two_planes_left_'] = (0x97c42, 4)
LEAVES['scan_two_planes_right_'] = (0x97cf5, 4)
LEAVES['get_audio_data_selector_'] = (0x8c16b, 4)
LEAVES['get_audio_code_selector_'] = (0x8c16f, 4)

LEAVES.update({'main_menu_resume_guard_': (0x5f8f3, 13),
               'main_menu_save_': (0x5f748, 17), 'main_menu_tick_': (0x5f759, 6),
               'main_menu_zero_': (0x5f75f, 2), 'main_menu_initialize_': (0x5f761, 16),
               'main_menu_loop_': (0x5f788, 212),
               'main_menu_actions_': (0x5f884, 111),
               'main_menu_exit_': (0x5f902, 67)})

LEAVES.update({'main_menu_caption_': (0x5f85c, 40), 'main_menu_selection_': (0x5f771, 23)})
DATA_OFFSETS.update({'_loading_caption_columns': 0x12df8, '_loading_caption': 0xd7c,
                     '_game_in_progress': 0x772b8, '_main_menu_selection': 0x1740ec,
                     '_menu_dispatch_active': 0x77118})
FUNCTION_ADDRESSES.update({'draw_menu_text_': 0x386d3, 'main_menu_select_': 0x3a171})

# Consecutive phases of the board-three puzzle; no private context bytes linked.
LEAVES.update({'puzzle_tile_solution_': (0x430ea, 410),
               'puzzle_activate_walls_': (0x43284, 64),
               'puzzle_key_effect_exit_': (0x432c4, 458)})
LEAF_CODE_SLICES.update({
    'puzzle_tile_solution_': ('update_level_sector_puzzle_', 0, 0x19a, 933),
    'puzzle_activate_walls_': ('puzzle_activation_context_', 0x19a, 0x1da, 929),
    'puzzle_key_effect_exit_': ('update_level_sector_puzzle_', 0x1db, 0x3a5, 933),
})
LEAF_SECTION_BRANCHES['update_level_sector_puzzle_'] = (933, 932, {
    0x00d: (bytes.fromhex('0f85'), 0x1db, 0x1da),
    0x12b: (bytes.fromhex('0f8e'), 0x1db, 0x1da),
    0x17c: (bytes.fromhex('75'), 0x1db, 0x1da),
    0x18a: (bytes.fromhex('75'), 0x1db, 0x1da),
    0x198: (bytes.fromhex('75'), 0x1db, 0x1da),
})
DATA_OFFSETS.update({'_sprite_tile': 2113710,
 '_player_x': 372124,
 '_player_y': 372060,
 '_last_tile_step': 75752,
 '_puzzle_solved': 75756,
 '_key_sprite_consumed': 75760,
 '_game_clock': 2653832,
 '_previous_effect_active': 545172,
 '_effect_active': 545176,
 '_effect_x': 545180,
 '_effect_y': 545184,
 '_sector_14_lotag': 2606578,
 '_sector_15_lotag': 2606618,
 '_sector_30_lotag': 2607218,
 '_sector_30_wall_start': 2607184,
 '_sector_30_wall_count': 2607186,
 '_sector_floor_tile': 2606008,
 '_sector_107_floor_tile': 2610288,
 '_sector_108_floor_tile': 2610328,
 '_sector_109_floor_tile': 2610368,
 '_trigger_count': 15334,
 '_trigger_sprite': 487716,
 '_trigger_target': 487718,
 '_wall_tile': 2329584,
 '_transition_marker': 515822,
 '_destination_level': 8256,
 '_destination_x': 502168,
 '_destination_y': 502172})
FUNCTION_ADDRESSES.update({'absolute_long_': 393923,
 'activate_sector_': 165648,
 'remove_sprite_': 69535,
 'spawn_level_effect_': 79698,
 'update_level_sector_puzzle_': 121578,
 'puzzle_activation_context_': 121578})

LEAVES['level_encounter_exit_'] = (0x4390b, 261)
LEAF_CODE_SLICES['level_encounter_exit_'] = ('encounter_exit_context_', 0x3b8, 0x4bd, 1225)
LEAF_CONTEXT_SUFFIXES['encounter_exit_context_'] = bytes.fromhex('81c4b80000005f5e5a595bc3')
LEAF_CONTEXT_LITERALS['encounter_exit_context_'] = (160, '4e2264519143a5033cec5947e5fd0649fd21c0189d3ad8c6ad08a90360a51142', {19: 0, 38: 128}, 0xde8e)
DATA_OFFSETS.update({'_board4_sector_events': 484764, '_ticks_per_step': 502164, '_first_trigger_state': 75764, '_second_trigger_state': 75766, '_encounter_sequence': 75768, '_exit_scan_initialized': 75782, '_exit_sequence': 75784, '_encounter_clock': 75796, '_rotating_sector_count': 515776, '_encounter_position': 469472, '_first_trigger_sprite': 477518, '_second_trigger_sprite': 477520, '_encounter_sprite_index': 514870, '_first_actor_state': 516907, '_second_actor_state': 516908, '_first_actor_kind': 520414, '_second_actor_kind': 520415, '_first_actor_mode': 521917, '_second_actor_mode': 521918, '_exit_scan_index': 545192})
FUNCTION_ADDRESSES.update({'near_encounter_position_': 67088, 'update_sprite_sequence_state_': 66611})

LEAVES.update({'encounter_latch_': (0x437b0, 119),
               'encounter_latch_index_': (0x43827, 10),
               'encounter_latch_zero_': (0x43831, 2),
               'encounter_latch_tag_': (0x43833, 7),
               'encounter_update_second_actor_': (0x43899, 114)})
LEAF_CODE_SLICES.update({
    'encounter_latch_': ('encounter_latch_context_', 0x26e, 0x2e5, 1249),
    'encounter_latch_index_': ('encounter_latch_context_', 0x2e7, 0x2f1, 1249),
    'encounter_latch_zero_': ('encounter_latch_context_', 0x2e5, 0x2e7, 1249),
    'encounter_latch_tag_': ('encounter_latch_context_', 0x2f1, 0x2f8, 1249),
    'encounter_update_second_actor_': ('encounter_latch_context_', 0x35e, 0x3d0, 1249),
})
LEAF_CONTEXT_LITERALS['encounter_latch_context_'] = LEAF_CONTEXT_LITERALS['encounter_exit_context_'][:3]
LEAF_CONTEXT_SUFFIXES['encounter_latch_context_'] = LEAF_CONTEXT_SUFFIXES['encounter_exit_context_']

LEAVES.update({'encounter_entry_save_': (0x4352e, 5),
               'encounter_initialize_': (0x43534, 39),
               'encounter_release_frame_': (0x43a10, 6),
               'encounter_restore_return_': (0x43a17, 6)})
LEAF_CODE_SLICES.update({
    'encounter_entry_save_': ('encounter_exit_context_', 0, 5, 1225),
    'encounter_initialize_': ('encounter_exit_context_', 5, 44, 1225),
    'encounter_release_frame_': ('encounter_exit_context_', 1213, 1219, 1225),
    'encounter_restore_return_': ('encounter_exit_context_', 1219, 1225, 1225),
})

LEAVES['drawmasks_projection_'] = (0x7228a, 0x167)
LEAF_CODE_SLICES['drawmasks_projection_'] = ('drawmasks_', 0, 0x167, 1259)
DATA_OFFSETS.update({
    '_vidoption': 0x14004, '_spritesortcnt': 0x287e84, '_globalposx': 0x286ad0,
    '_globalposy': 0x286ad4, '_globalposz': 0x286ad8, '_cosviewingrangeglobalang': 0x286ac8,
    '_sinviewingrangeglobalang': 0x286af8, '_cosglobalang': 0x286ac8, '_singlobalang': 0x286af8,
    '_xdimen': 0x140b5, '_spritesx': 0x19c6e0, '_spritesy': 0x19d6e0,
    '_tsprite': 0x2710a0, '_tempsprite': 0x27c048, '_maskwall': 0x19b6e0,
    '_maskwallcnt': 0x28914c, '_thewall': 0x1c2160, '_xb1': 0x1c5160,
    '_xb2': 0x1c3160,
})
FUNCTION_ADDRESSES.update({'spritewallfront_': 0x45527, 'drawsprite_': 0x4d6ca, 'drawmaskwall_': 0x4d193})

LEAVES.update({'capture_header_mode_': (0x71a0f, 154),
               'capture_header_planar_': (0x71aab, 100)})
LEAF_CODE_SLICES.update({
    'capture_header_mode_': ('capture_header_', 1, 0x9b, 259),
    'capture_header_planar_': ('capture_header_', 0x9d, 0x101, 259),
})
DATA_OFFSETS['_pcx_header'] = 0x140d5

LEAVES.update({'capture_open_body_': (0x71976, 140),
               'capture_close_success_': (0x71e71, 22)})
LEAF_CODE_SLICES.update({
    'capture_open_body_': ('capture_open_', 5, 0x91, 149),
    'capture_close_success_': ('capture_close_', 1, 0x17, 25),
})
LEAVES.update({'capture_palette_compare_': (0x71dfd, 6),
               'capture_palette_color_': (0x71e05, 15),
               'capture_palette_zero_': (0x71e16, 8)})
LEAF_CODE_SLICES.update({
    'capture_palette_compare_': ('capture_planar_palette_', 2, 8, 39),
    'capture_palette_color_': ('capture_planar_palette_', 0xa, 0x19, 39),
    'capture_palette_zero_': ('capture_planar_palette_', 0x1c, 0x24, 39),
})
DATA_OFFSETS.update({'_capture_buffer': 0x1dda60, '_capture_palette16': 0x14155})
DATA_OFFSETS['_capture_sequence'] = 0x140d3
FUNCTION_ADDRESSES['_open'] = 0x61368

LEAVES.update({'setgamemode_init_save_': (0x7064e, 2),
               'setgamemode_init_body_': (0x70652, 235)})
LEAF_CODE_SLICES.update({
    'setgamemode_init_save_': ('setgamemode_init_context_', 0, 2, 240),
    'setgamemode_init_body_': ('setgamemode_init_context_', 2, 237, 240),
})
DATA_OFFSETS.update({
    '_setmode_vidoption': 0x2891db,
    '_out_of_memory_message': 0x1af9,
    '_horizlookup2': 0x286aec,
    '_parallaxyoffs': 0x286b88,
    '_parallaxyscale': 0x286b8c,
    '_searchx': 0x289122,
    '_searchit': 0x28912a,
    '_xyaspect': 0x286bac,
    '_pskyoff': 0x1ed1a0,
    '_pskybits_fate': 0x289150,
    '_parallaxtype': 0x2891da,
    '_showinvisibility': 0x2891d9,
    '_paletteloaded': 0x140c2,
})
FUNCTION_ADDRESSES.update({
    'initialize_video_backend_': 0x4a294,
    '_print_diagnostic': 0x40bb4,
})

LEAVES['setgamemode_backend_dispatch_setup_'] = (0x707d9, 18)
LEAF_CODE_SLICES['setgamemode_backend_dispatch_setup_'] = ('setgamemode_dispatch_context_', 6, 24, 458)
LEAVES['setgamemode_backend_dispatch_jump_'] = (0x707eb, 8)
LEAF_CODE_SLICES['setgamemode_backend_dispatch_jump_'] = ('setgamemode_dispatch_context_', 0x21, 0x29, 458)

LEAVES['setgamemode_save_tail_'] = (0x70650, 2)
LEAF_CODE_SLICES['setgamemode_save_tail_'] = ('setgamemode_display_context_', 2, 4, 851)
LEAVES['setgamemode_backend_guard_'] = (0x707d1, 8)
LEAF_CODE_SLICES['setgamemode_backend_guard_'] = ('setgamemode_display_context_', 0x183, 0x18b, 851)
LEAVES['setgamemode_stereo_join_'] = (0x7091e, 2)
LEAF_CODE_SLICES['setgamemode_stereo_join_'] = ('setgamemode_display_context_', 0x2e2, 0x2e4, 851)

LEAVES['setgamemode_padded_width_'] = (0x70875, 5)
LEAF_CODE_SLICES['setgamemode_padded_width_'] = ('setgamemode_display_context_', 0x226, 0x22b, 851)
LEAVES['setgamemode_finish_return_'] = (0x70986, 10)
LEAF_CODE_SLICES['setgamemode_finish_return_'] = ('setgamemode_display_context_', 0x349, 0x353, 851)

LEAVES['setgamemode_allocate_planar_'] = (0x70832, 67)
LEAF_CODE_SLICES['setgamemode_allocate_planar_'] = ('setgamemode_display_context_', 0x1e3, 0x226, 851)
LEAVES['setgamemode_allocate_padded_'] = (0x7087a, 27)
LEAF_CODE_SLICES['setgamemode_allocate_padded_'] = ('setgamemode_display_context_', 0x231, 0x24c, 851)
LEAVES['setgamemode_allocate_linear_'] = (0x70895, 21)
LEAF_CODE_SLICES['setgamemode_allocate_linear_'] = ('setgamemode_display_context_', 0x258, 0x26d, 851)
LEAVES['setgamemode_direct_frame_'] = (0x708aa, 15)
LEAF_CODE_SLICES['setgamemode_direct_frame_'] = ('setgamemode_display_context_', 0x26d, 0x27c, 851)
LEAVES['setgamemode_allocate_stereo_'] = (0x708b9, 39)
LEAF_CODE_SLICES['setgamemode_allocate_stereo_'] = ('setgamemode_display_context_', 0x27c, 0x2a3, 851)
LEAVES['setgamemode_allocate_stereo_double_'] = (0x70920, 39)
LEAF_CODE_SLICES['setgamemode_allocate_stereo_double_'] = ('setgamemode_display_context_', 0x2e4, 0x30b, 851)

LEAVES['setgamemode_backend_geometry_'] = (0x707f3, 63)
LEAF_CODE_SLICES['setgamemode_backend_geometry_'] = ('setgamemode_display_context_', 0x1a4, 0x1e3, 851)

LEAVES['palette_lookup_'] = (0x7073d, 19)
LEAF_CODE_SLICES['palette_lookup_'] = ('palette_lookup_', 0, 19, 20)

LEAVES['setgamemode_display_reset_'] = (0x70750, 129)
LEAF_CODE_SLICES['setgamemode_display_reset_'] = ('setgamemode_display_context_', 0x102, 0x183, 851)

from bind_setgamemode_stereo import PHASES as STEREO_PHASES, CONTEXTS as STEREO_CONTEXTS, DATA as STEREO_DATA
for _symbol, (_public, _start, _size, _address) in STEREO_PHASES.items():
    LEAVES[_symbol] = (_address + 0x25600, _size)
    LEAF_CODE_SLICES[_symbol] = (_public, _start, _start + _size,
                               STEREO_CONTEXTS[_public][1])
DATA_OFFSETS.update(STEREO_DATA)

# One compiler body implements the four original stencil sums in place.
for _name, _raw in (
        ('ripple_sum_first_', 0x543b0), ('ripple_sum_second_', 0x543db),
        ('ripple_sum_third_', 0x54417), ('ripple_sum_fourth_', 0x5444a)):
    LEAVES[_name] = (_raw, 38)
    LEAF_CODE_SLICES[_name] = ('ripple_neighbor_sum_', 0, 38, 39)
LEAF_CONTEXT_SUFFIXES['ripple_neighbor_sum_'] = b'\xc3'
FUNCTION_ADDRESSES['ripple_neighbor_sum_'] = 0x2edb0

LEAVES['ripple_spawn_limit_phase_'] = (0x54162, 22)
LEAF_CODE_SLICES['ripple_spawn_limit_phase_'] = ('ripple_spawn_limit_', 0, 22, 23)
LEAVES['ripple_mask_row_phase_'] = (0x542c8, 32)
LEAF_CODE_SLICES['ripple_mask_row_phase_'] = ('ripple_mask_row_', 0, 32, 33)
LEAF_CONTEXT_SUFFIXES['ripple_spawn_limit_'] = b'\xc3'
LEAF_CONTEXT_SUFFIXES['ripple_mask_row_'] = b'\xc3'
FUNCTION_ADDRESSES.update({'ripple_spawn_limit_': 0x2eb62, 'ripple_mask_row_': 0x2ecc8})
LEAF_SECTION_BRANCHES['ripple_spawn_limit_'] = (23, 23, {15: (b'\x7c', 22, 22)})
LEAF_SECTION_BRANCHES['ripple_mask_row_'] = (33, 33, {
    5: (b'\xeb', 23, 23), 28: (b'\x7f', 7, 7)})

LEAVES['ripple_border_initialize_'] = (0x542f1, 2)
LEAF_CODE_SLICES['ripple_border_initialize_'] = ('ripple_border_columns_', 3, 5, 47)
LEAVES['ripple_border_loop_'] = (0x542f3, 38)
LEAF_CODE_SLICES['ripple_border_loop_'] = ('ripple_border_columns_', 7, 45, 47)
LEAF_CONTEXT_SUFFIXES['ripple_border_columns_'] = bytes.fromhex('5ec3')
# The loop is placed two bytes earlier after omitting the identity copy.
FUNCTION_ADDRESSES['ripple_border_columns_'] = 0x2ecec
DATA_OFFSETS['_ripple_buffer'] = 0x6331c
LEAF_SECTION_BRANCHES['ripple_border_columns_'] = (47, 47, {
    7: (b'\xeb', 37, 37), 43: (b'\x7c', 9, 9)})

for _alias, _raw, _length, _public in (
        ('ripple_store_y_phase_', 0x541a4, 33, 'ripple_store_y_slot_'),
        ('ripple_floor_phase_', 0x54250, 14, 'ripple_floor_pixel_'),
        ('ripple_advance_radius_phase_', 0x54266, 73, 'ripple_advance_radius_')):
    LEAVES[_alias] = (_raw, _length)
    LEAF_CODE_SLICES[_alias] = (_public, 0, _length, _length + 1)
    LEAF_CONTEXT_SUFFIXES[_public] = b'\xc3'
    FUNCTION_ADDRESSES[_public] = _raw - 0x25600
DATA_OFFSETS.update({'_ripple_origin_y': 0x6773c, '_ripple_origin_x': 0x677bc,
                     '_ripple_radius': 0x62fcc})
LEAF_SECTION_BRANCHES['ripple_floor_pixel_'] = (15, 15, {9: (b'\x7d', 14, 14)})
LEAF_SECTION_BRANCHES['ripple_advance_radius_'] = (74, 74, {19: (b'\x7e', 73, 73)})

for _alias, _raw, _begin, _end in (
        ('ripple_x_draw_', 0x54187, 0, 2),
        ('ripple_x_index_', 0x5418b, 2, 10),
        ('ripple_x_store_', 0x54195, 10, 17)):
    LEAVES[_alias] = (_raw, _end - _begin)
    LEAF_CODE_SLICES[_alias] = ('ripple_store_x_slot_', _begin, _end, 18)
LEAF_CONTEXT_SUFFIXES['ripple_store_x_slot_'] = b'\xc3'
FUNCTION_ADDRESSES['ripple_store_x_slot_'] = 0x2eb87
for _alias, _raw, _begin, _end in (
        ('ripple_corners_load_', 0x54354, 0, 38),
        ('ripple_corners_mask_', 0x5437c, 38, 40),
        ('ripple_corners_store_', 0x54380, 40, 45)):
    LEAVES[_alias] = (_raw, _end - _begin)
    LEAF_CODE_SLICES[_alias] = ('ripple_border_corners_', _begin, _end, 46)
LEAF_CONTEXT_SUFFIXES['ripple_border_corners_'] = b'\xc3'
FUNCTION_ADDRESSES['ripple_border_corners_'] = 0x2ed54

LEAVES['ripple_radial_setup_phase_'] = (0x541dc, 55)
LEAF_CODE_SLICES['ripple_radial_setup_phase_'] = ('ripple_radial_setup_', 0, 55, 56)
LEAF_CONTEXT_SUFFIXES['ripple_radial_setup_'] = b'\xc3'
LEAVES['ripple_radial_sample_phase_'] = (0x5421c, 52)
LEAF_CODE_SLICES['ripple_radial_sample_phase_'] = ('ripple_radial_sample_', 0, 52, 53)
LEAF_CONTEXT_SUFFIXES['ripple_radial_sample_'] = b'\xc3'
LEAVES['ripple_pack_two_bits_'] = (0x54401, 17)
LEAF_CODE_SLICES['ripple_pack_two_bits_'] = ('ripple_pack_two_', 0, 17, 20)
LEAF_CONTEXT_SUFFIXES['ripple_pack_two_'] = b'\xc3'
LEAVES['ripple_pack_two_add_'] = (0x54415, 2)
LEAF_CODE_SLICES['ripple_pack_two_add_'] = ('ripple_pack_two_', 17, 19, 20)
LEAF_CONTEXT_SUFFIXES['ripple_pack_two_'] = b'\xc3'
LEAVES['ripple_pack_third_bits_'] = (0x5443d, 8)
LEAF_CODE_SLICES['ripple_pack_third_bits_'] = ('ripple_pack_third_', 0, 8, 11)
LEAF_CONTEXT_SUFFIXES['ripple_pack_third_'] = b'\xc3'
LEAVES['ripple_pack_third_add_'] = (0x54448, 2)
LEAF_CODE_SLICES['ripple_pack_third_add_'] = ('ripple_pack_third_', 8, 10, 11)
LEAF_CONTEXT_SUFFIXES['ripple_pack_third_'] = b'\xc3'
LEAVES['ripple_pack_fourth_phase_'] = (0x54470, 15)
LEAF_CODE_SLICES['ripple_pack_fourth_phase_'] = ('ripple_pack_fourth_', 0, 15, 16)
LEAF_CONTEXT_SUFFIXES['ripple_pack_fourth_'] = b'\xc3'
DATA_OFFSETS['_ripple_speed'] = 0x630fc

LEAVES['ripple_vertical_head_phase_'] = (0x5431d, 11)
LEAF_CODE_SLICES['ripple_vertical_head_phase_'] = ('ripple_vertical_head_', 0, 11, 12)
LEAF_CONTEXT_SUFFIXES['ripple_vertical_head_'] = b'\xc3'
LEAVES['ripple_vertical_tail_phase_'] = (0x54329, 35)
LEAF_CODE_SLICES['ripple_vertical_tail_phase_'] = ('ripple_vertical_tail_', 0, 35, 36)
LEAF_CONTEXT_SUFFIXES['ripple_vertical_tail_'] = b'\xc3'
LEAVES['ripple_output_row_phase_'] = (0x5438a, 31)
LEAF_CODE_SLICES['ripple_output_row_phase_'] = ('ripple_output_row_', 0, 31, 32)
LEAF_CONTEXT_SUFFIXES['ripple_output_row_'] = b'\xc3'
LEAVES['ripple_store_output_phase_'] = (0x5447f, 8)
LEAF_CODE_SLICES['ripple_store_output_phase_'] = ('ripple_store_output_', 0, 8, 9)
LEAF_CONTEXT_SUFFIXES['ripple_store_output_'] = b'\xc3'

FUNCTION_ADDRESSES['ripple_output_more_words_'] = 0x2edae
FUNCTION_ADDRESSES['ripple_output_more_rows_'] = 0x2ed8a
LEAVES['ripple_mask_begin_phase_'] = (0x542bd, 7)
LEAF_CODE_SLICES['ripple_mask_begin_phase_'] = ('ripple_mask_begin_', 0, 7, 8)
LEAF_CONTEXT_SUFFIXES['ripple_mask_begin_'] = b'\xc3'
LEAVES['ripple_output_word_guard_phase_'] = (0x54487, 10)
LEAF_CODE_SLICES['ripple_output_word_guard_phase_'] = ('ripple_output_word_guard_', 0, 10, 11)
LEAF_CONTEXT_SUFFIXES['ripple_output_word_guard_'] = b'\xc3'
LEAVES['ripple_output_row_increment_phase_'] = (0x54491, 1)
LEAF_CODE_SLICES['ripple_output_row_increment_phase_'] = ('ripple_output_row_increment_', 0, 1, 2)
LEAF_CONTEXT_SUFFIXES['ripple_output_row_increment_'] = b'\xc3'
LEAVES['ripple_mask_row_increment_phase_'] = (0x542e8, 1)
LEAF_CODE_SLICES['ripple_mask_row_increment_phase_'] = ('ripple_output_row_increment_', 0, 1, 2)
LEAVES['ripple_vertical_row_increment_phase_'] = (0x54328, 1)
LEAF_CODE_SLICES['ripple_vertical_row_increment_phase_'] = ('ripple_output_row_increment_', 0, 1, 2)
LEAVES['ripple_output_row_guard_phase_'] = (0x54492, 18)
LEAF_CODE_SLICES['ripple_output_row_guard_phase_'] = ('ripple_output_row_guard_', 0, 18, 19)
LEAF_CONTEXT_SUFFIXES['ripple_output_row_guard_'] = b'\xc3'

LEAVES['ripple_spawn_count_copy_phase_'] = (0x54189, 2)
LEAF_CODE_SLICES['ripple_spawn_count_copy_phase_'] = ('ripple_spawn_countdown_', 0, 2, 5)
LEAF_CONTEXT_SUFFIXES['ripple_spawn_countdown_'] = b'\xc3'
LEAVES['ripple_spawn_count_step_phase_'] = (0x54193, 2)
LEAF_CODE_SLICES['ripple_spawn_count_step_phase_'] = ('ripple_spawn_countdown_', 2, 4, 5)
LEAF_CONTEXT_SUFFIXES['ripple_spawn_countdown_'] = b'\xc3'
LEAVES['ripple_radial_set_slot_phase_'] = (0x541da, 2)
LEAF_CODE_SLICES['ripple_radial_set_slot_phase_'] = ('ripple_radial_set_slot_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_radial_set_slot_'] = b'\xc3'
LEAVES['ripple_radial_load_y_phase_'] = (0x54213, 7)
LEAF_CODE_SLICES['ripple_radial_load_y_phase_'] = ('ripple_radial_load_y_', 0, 7, 8)
LEAF_CONTEXT_SUFFIXES['ripple_radial_load_y_'] = b'\xc3'
LEAVES['ripple_mask_row_reset_phase_'] = (0x542c4, 2)
LEAF_CODE_SLICES['ripple_mask_row_reset_phase_'] = ('ripple_row_reset_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_row_reset_'] = b'\xc3'
LEAVES['ripple_vertical_row_reset_phase_'] = (0x54319, 2)
LEAF_CODE_SLICES['ripple_vertical_row_reset_phase_'] = ('ripple_row_reset_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_row_reset_'] = b'\xc3'
LEAVES['ripple_output_row_reset_phase_'] = (0x5437e, 2)
LEAF_CODE_SLICES['ripple_output_row_reset_phase_'] = ('ripple_row_reset_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_row_reset_'] = b'\xc3'
LEAVES['ripple_tile_register_phase_'] = (0x54160, 2)
LEAF_CODE_SLICES['ripple_tile_register_phase_'] = ('ripple_tile_register_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_tile_register_'] = b'\xc3'
LEAVES['ripple_spawn_step_phase_'] = (0x54178, 5)
LEAF_CODE_SLICES['ripple_spawn_step_phase_'] = ('ripple_spawn_step_', 0, 5, 6)
LEAF_CONTEXT_SUFFIXES['ripple_spawn_step_'] = b'\xc3'
LEAVES['ripple_output_tile_phase_'] = (0x5437a, 2)
LEAF_CODE_SLICES['ripple_output_tile_phase_'] = ('ripple_output_tile_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_output_tile_'] = b'\xc3'
LEAVES['ripple_stencil_center_phase_'] = (0x543ae, 2)
LEAF_CODE_SLICES['ripple_stencil_center_phase_'] = ('ripple_stencil_center_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_stencil_center_'] = b'\xc3'
LEAVES['ripple_stencil_next1_phase_'] = (0x543d6, 3)
LEAF_CODE_SLICES['ripple_stencil_next1_phase_'] = ('ripple_stencil_next1_', 0, 3, 4)
LEAF_CONTEXT_SUFFIXES['ripple_stencil_next1_'] = b'\xc3'
LEAVES['ripple_first_lane_phase_'] = (0x543d9, 2)
LEAF_CODE_SLICES['ripple_first_lane_phase_'] = ('ripple_first_lane_', 0, 2, 3)
LEAF_CONTEXT_SUFFIXES['ripple_first_lane_'] = b'\xc3'
LEAVES['ripple_stencil_next2_phase_'] = (0x54412, 3)
LEAF_CODE_SLICES['ripple_stencil_next2_phase_'] = ('ripple_stencil_next2_', 0, 3, 4)
LEAF_CONTEXT_SUFFIXES['ripple_stencil_next2_'] = b'\xc3'
LEAVES['ripple_stencil_next3_phase_'] = (0x54445, 3)
LEAF_CODE_SLICES['ripple_stencil_next3_phase_'] = ('ripple_stencil_next3_', 0, 3, 4)
LEAF_CONTEXT_SUFFIXES['ripple_stencil_next3_'] = b'\xc3'

FUNCTION_ADDRESSES.update({'ripple_particle_continue_': 0x2ebda, 'ripple_sample_continue_': 0x2ec1c, 'ripple_spawn_continue_': 0x2eb82})
LEAVES['ripple_frame_allocate_phase_'] = (0x5415d, 3)
LEAF_CODE_SLICES['ripple_frame_allocate_phase_'] = ('ripple_seed_and_read_ecx_', 0, 3, 13)
LEAVES['ripple_index_seed_phase_'] = (0x5417d, 3)
LEAF_CODE_SLICES['ripple_index_seed_phase_'] = ('ripple_seed_and_read_ecx_', 3, 6, 13)
LEAVES['ripple_index_commit_phase_'] = (0x541a1, 3)
LEAF_CODE_SLICES['ripple_index_commit_phase_'] = ('ripple_commit_and_read_eax_', 3, 6, 13)
LEAVES['ripple_index_spawn_read_phase_'] = (0x541c5, 3)
LEAF_CODE_SLICES['ripple_index_spawn_read_phase_'] = ('ripple_seed_and_read_ecx_', 6, 9, 13)
LEAVES['ripple_index_radial_seed_phase_'] = (0x541d2, 3)
LEAF_CODE_SLICES['ripple_index_radial_seed_phase_'] = ('ripple_seed_and_read_ecx_', 3, 6, 13)
LEAVES['ripple_index_floor_read_phase_'] = (0x54263, 3)
LEAF_CODE_SLICES['ripple_index_floor_read_phase_'] = ('ripple_commit_and_read_eax_', 6, 9, 13)
LEAVES['ripple_index_step_phase_'] = (0x542af, 3)
LEAF_CODE_SLICES['ripple_index_step_phase_'] = ('ripple_step_and_read_eax_', 6, 9, 11)
LEAVES['ripple_index_radial_read_phase_'] = (0x542b2, 3)
LEAF_CODE_SLICES['ripple_index_radial_read_phase_'] = ('ripple_commit_and_read_eax_', 6, 9, 13)
LEAVES['ripple_frame_release_phase_'] = (0x544a4, 3)
LEAF_CODE_SLICES['ripple_frame_release_phase_'] = ('ripple_seed_and_read_ecx_', 9, 12, 13)
LEAVES['ripple_frame_return_phase_'] = (0x544ad, 1)
LEAF_CODE_SLICES['ripple_frame_return_phase_'] = ('ripple_seed_and_read_ecx_', 12, 13, 13)
LEAVES['ripple_particle_guard_phase_'] = (0x542b5, 8)
LEAF_CODE_SLICES['ripple_particle_guard_phase_'] = ('ripple_particle_guard_', 0, 8, 9)
LEAVES['ripple_sample_step_phase_'] = (0x5425e, 1)
LEAF_CODE_SLICES['ripple_sample_step_phase_'] = ('ripple_sample_step_', 0, 1, 2)
LEAVES['ripple_sample_test_phase_'] = (0x5425f, 2)
LEAF_CODE_SLICES['ripple_sample_test_phase_'] = ('ripple_sample_guard_', 0, 2, 9)
LEAVES['ripple_spawn_test_phase_'] = (0x541c8, 2)
LEAF_CODE_SLICES['ripple_spawn_test_phase_'] = ('ripple_spawn_guard_', 0, 2, 9)
LEAVES['ripple_last_slot_phase_'] = (0x541cc, 6)
LEAF_CODE_SLICES['ripple_last_slot_phase_'] = ('ripple_last_slot_', 0, 6, 7)
LEAVES['ripple_random_x_call_phase_'] = (0x54182, 5)
LEAF_CODE_SLICES['ripple_random_x_call_phase_'] = ('ripple_random_draw_', 0, 5, 8)
LEAVES['ripple_random_y_call_phase_'] = (0x5419c, 5)
LEAF_CODE_SLICES['ripple_random_y_call_phase_'] = ('ripple_random_draw_', 0, 5, 8)
LEAVES['ripple_mask_guard_compare_phase_'] = (0x542e9, 6)
LEAF_CODE_SLICES['ripple_mask_guard_compare_phase_'] = ('ripple_output_row_guard_', 0, 6, 19)
LEAVES['ripple_vertical_guard_compare_phase_'] = (0x5434c, 6)
LEAF_CODE_SLICES['ripple_vertical_guard_compare_phase_'] = ('ripple_output_row_guard_', 0, 6, 19)
LEAF_CONTEXT_BYTES['ripple_seed_and_read_ecx_'] = bytes.fromhex('83ec148904248b0c2483c414c3')
LEAF_CONTEXT_FIXUPS['ripple_seed_and_read_ecx_'] = {}
LEAF_CONTEXT_BYTES['ripple_commit_and_read_eax_'] = bytes.fromhex('83ec14892c248b042483c414c3')
LEAF_CONTEXT_FIXUPS['ripple_commit_and_read_eax_'] = {}
LEAF_CONTEXT_BYTES['ripple_step_and_read_eax_'] = bytes.fromhex('83ec14890424ff0c24ebee')
LEAF_CONTEXT_FIXUPS['ripple_step_and_read_eax_'] = {}
LEAF_CONTEXT_SUFFIXES['ripple_particle_guard_'] = bytes.fromhex('c3')
LEAF_CONTEXT_SUFFIXES['ripple_sample_step_'] = bytes.fromhex('c3')
LEAF_CONTEXT_SUFFIXES['ripple_sample_guard_'] = bytes.fromhex('7cfbe900000000')
LEAF_CONTEXT_SUFFIXES['ripple_spawn_guard_'] = bytes.fromhex('7cf2e900000000')
LEAF_CONTEXT_SUFFIXES['ripple_last_slot_'] = bytes.fromhex('c3')
LEAF_CONTEXT_SUFFIXES['ripple_random_draw_'] = bytes.fromhex('89c3c3')
LEAF_CONTEXT_FIXUPS['ripple_particle_guard_'] = {4: ('ripple_particle_continue_', True)}
LEAF_CONTEXT_FIXUPS['ripple_sample_guard_'] = {5: ('ripple_sample_continue_', True)}
LEAF_CONTEXT_FIXUPS['ripple_spawn_guard_'] = {5: ('ripple_spawn_continue_', True)}
LEAF_CONTEXT_FIXUPS['ripple_last_slot_'] = {1: ('_ripple_count', False)}
LEAF_CONTEXT_FIXUPS['ripple_random_draw_'] = {1: ('random_value_', True)}

FUNCTION_ADDRESSES['ripple_flow_context_'] = 0x2eb57
LEAVES['ripple_control_saved_registers_phase_'] = (0x54157, 6)
LEAF_CODE_SLICES['ripple_control_saved_registers_phase_'] = ('ripple_flow_context_', 0, 6, 865)
LEAVES['ripple_control_branch_2eb80_phase_'] = (0x54180, 2)
LEAF_CODE_SLICES['ripple_control_branch_2eb80_phase_'] = ('ripple_flow_context_', 47, 49, 865)
LEAVES['ripple_control_branch_2ebca_phase_'] = (0x541ca, 2)
LEAF_CODE_SLICES['ripple_control_branch_2ebca_phase_'] = ('ripple_flow_context_', 117, 119, 865)
LEAVES['ripple_control_branch_2ebd5_phase_'] = (0x541d5, 5)
LEAF_CODE_SLICES['ripple_control_branch_2ebd5_phase_'] = ('ripple_flow_context_', 128, 133, 865)
LEAVES['ripple_control_branch_2ec1a_phase_'] = (0x5421a, 2)
LEAF_CODE_SLICES['ripple_control_branch_2ec1a_phase_'] = ('ripple_flow_context_', 195, 197, 865)
LEAVES['ripple_control_branch_2ec61_phase_'] = (0x54261, 2)
LEAF_CODE_SLICES['ripple_control_branch_2ec61_phase_'] = ('ripple_flow_context_', 260, 262, 865)
LEAVES['ripple_control_branch_2ecc6_phase_'] = (0x542c6, 2)
LEAF_CODE_SLICES['ripple_control_branch_2ecc6_phase_'] = ('ripple_flow_context_', 365, 367, 865)
LEAVES['ripple_control_branch_2ecef_phase_'] = (0x542ef, 2)
LEAF_CODE_SLICES['ripple_control_branch_2ecef_phase_'] = ('ripple_flow_context_', 406, 408, 865)
LEAVES['ripple_control_branch_2ed1b_phase_'] = (0x5431b, 2)
LEAF_CODE_SLICES['ripple_control_branch_2ed1b_phase_'] = ('ripple_flow_context_', 450, 452, 865)
LEAVES['ripple_control_branch_2ed52_phase_'] = (0x54352, 2)
LEAF_CODE_SLICES['ripple_control_branch_2ed52_phase_'] = ('ripple_flow_context_', 506, 508, 865)
LEAVES['ripple_control_branch_2ed85_phase_'] = (0x54385, 5)
LEAF_CODE_SLICES['ripple_control_branch_2ed85_phase_'] = ('ripple_flow_context_', 560, 565, 865)
LEAVES['ripple_control_branch_2eda9_phase_'] = (0x543a9, 5)
LEAF_CODE_SLICES['ripple_control_branch_2eda9_phase_'] = ('ripple_flow_context_', 595, 600, 865)
LEAVES['ripple_control_restored_registers_phase_'] = (0x544a7, 6)
LEAF_CODE_SLICES['ripple_control_restored_registers_phase_'] = ('ripple_flow_context_', 858, 864, 865)
LEAF_CONTEXT_SHA256['ripple_flow_context_'] = 'c0078b4844f0f1b673fface7613e70ce1b16493b64bdf03b0d8473702665305b'
LEAF_CONTEXT_SUFFIXES['ripple_flow_context_'] = b'\xc3'
LEAF_CONTEXT_FIXUPS['ripple_flow_context_'] = {20: ('_ripple_count', False, 0), 50: ('random_value_', True, 0), 57: ('_ripple_count', False, 0), 69: ('_ripple_origin_x', False, 0), 74: ('random_value_', True, 0), 84: ('_ripple_count', False, 0), 94: ('_ripple_origin_y', False, 0), 101: ('_ripple_radius', False, 0), 108: ('_ripple_count', False, 0), 120: ('_ripple_count', False, 0), 136: ('_ripple_radius', False, 0), 148: ('_ripple_speed', False, 0), 159: ('_ripple_radius', False, 0), 166: ('_radial_sample_count', False, 0), 180: ('_ripple_origin_x', False, 0), 191: ('_ripple_origin_y', False, 0), 215: ('_radial_x_offsets', False, 0), 223: ('_radial_y_offsets', False, 0), 270: ('_ripple_radius', False, 0), 277: ('_ripple_radius', False, 0), 288: ('_ripple_count', False, 0), 296: ('_ripple_origin_x', False, 0), 303: ('_ripple_radius', False, 0), 310: ('_ripple_origin_y', False, 0), 316: ('_ripple_count', False, 0), 322: ('_ripple_origin_x', False, 0), 328: ('_ripple_radius', False, 0), 334: ('_ripple_origin_y', False, 0), 355: ('_ripple_buffer', False, 133), 424: ('_ripple_buffer', False, 1), 436: ('_ripple_buffer', False, 17028), 485: ('_ripple_buffer', False, 0), 496: ('_ripple_buffer', False, 129), 517: ('_ripple_buffer', False, 0), 530: ('_ripple_buffer', False, 129), 540: ('_ripple_buffer', False, 17028), 556: ('_ripple_buffer', False, 17159), 579: ('_ripple_buffer', False, 0), 851: ('_ripple_frame', False, 0)}
LEAF_SECTION_BRANCHES['ripple_flow_context_'] = (865, 855, {47: (b'\xeb', 112, 110), 117: (b'}', 49, 43), 128: (b'\xe9', 341, 347), 195: (b'\xeb', 258, 264), 260: (b'}', 197, 197), 365: (b'\xeb', 400, 402), 406: (b'|', 367, 369), 450: (b'\xeb', 500, 501), 506: (b'|', 452, 454), 560: (b'\xe9', 837, 827), 595: (b'\xe9', 826, 816)})

# Fixed-size game-state I/O fields, audited against the pinned save format.
SAVE_FIELD_LAYOUT = json.loads((Path(__file__).parent/'data/save-field-layout.json').read_text(encoding='utf-8'))
SAVE_BYTE_LAYOUT = json.loads((Path(__file__).parent/'data/save-byte-layout.json').read_text(encoding='utf-8'))
SAVE_IO_ROUTINES = SAVE_FIELD_LAYOUT['routines'] + SAVE_BYTE_LAYOUT['routines']
DATA_OFFSETS['_save_data_image'] = 0
for _routine in SAVE_IO_ROUTINES:
    _target = 'fread_' if _routine['symbol'] == 'read_game_data' else 'fwrite_'
    for _run in _routine['runs']:
        _public, _phase = _run['public'], _run['phase']
        _start, _size = _run['body_start'], _run['body_size']
        LEAVES[_phase] = (_run['start_file_offset'], _size)
        LEAF_CODE_SLICES[_phase] = (_public, _start, _start+_size, _run['public_size'])
        LEAF_CONTEXT_SHA256[_public] = _run['context_sha256']
        LEAF_CONTEXT_SUFFIXES[_public] = bytes.fromhex(_run['private_suffix'])
        _refs = {int(site): tuple(spec) for site, spec in _run['private_fixups'].items()}
        _stride = _run.get('record_bytes', 22)
        _buffer_site, _call_site = (6, 15) if _stride == 19 else (11, 18)
        for _index, _field in enumerate(_run['records']):
            _refs[_start+_stride*_index+_buffer_site] = ('_save_data_image', False, _field['data_offset'])
            _refs[_start+_stride*_index+_call_site] = (_target, True)
        LEAF_CONTEXT_FIXUPS[_public] = _refs

# Dynamic records and unsigned pointer restoration in the same save format.
SAVE_DYNAMIC_LAYOUT = json.loads((Path(__file__).parent/'data/save-dynamic-layout.json').read_text(encoding='utf-8'))
FUNCTION_ADDRESSES.update({'sprintf_': 0x601f3, 'strcat_': 0x60223,
                           'fopen_': 0x605a2, 'fclose_': 0x60802,
                           'read_crusher_state_': 0x40354, 'write_crusher_state_': 0x4032e})
DATA_OFFSETS.update({'_save_restore_words': 0x1a234, '_save_status_length': 0x7f874,
                     '_save_status_clock': 0x287e88, '_save_status_expiration': 0x7709c,
                     '_save_loaded_status': 0x7aa70, '_save_saved_status': 0x7aa70,
                     '_save_loaded_message': 0x5ef, '_save_saved_message': 0x60f,
                     '_load_slot_format': 0x5dc, '_save_slot_format': 0x5fc,
                     '_load_basename': 0x5e3, '_save_basename': 0x603,
                     '_load_mode': 0x5ec, '_save_mode': 0x60c,
                     '_player_count': 0x13ce0, '_local_player': 0x13ce2,
                     '_first_player': 0x19028a, '_next_player': 0x18fd78,
                     '_player_x': 0x5ad9c, '_player_y': 0x5ad5c})
CONTROLLER_PREFIX_LAYOUT = json.loads((Path(__file__).parent/'data/controller-prefix-layout.json').read_text(encoding='utf-8'))
COMPILER_CONTEXT_OBJECTS = SAVE_DYNAMIC_LAYOUT['objects'] + CONTROLLER_PREFIX_LAYOUT['objects']
COMPILER_CONTEXT_PHASES = SAVE_DYNAMIC_LAYOUT['phases'] + CONTROLLER_PREFIX_LAYOUT['phases']
for _object in COMPILER_CONTEXT_OBJECTS:
    for _context in _object['contexts']:
        LEAF_CONTEXT_SHA256[_context['public']] = _context['sha256']
        LEAF_CONTEXT_FIXUPS[_context['public']] = {int(site): tuple(spec) for site, spec in _context['fixups'].items()}
        if 'branches' in _context:
            _branch = _context['branches']
            FUNCTION_ADDRESSES[_context['public']] = _branch['public_address']
            LEAF_SECTION_BRANCHES[_context['public']] = (_branch['compiler_size'], _branch['placed_size'],
                {int(site): (bytes.fromhex(spec[0]), spec[1], spec[2]) for site, spec in _branch['sites'].items()})
for _phase in COMPILER_CONTEXT_PHASES:
    _context = next(row for obj in COMPILER_CONTEXT_OBJECTS for row in obj['contexts'] if row['public'] == _phase['public'])
    LEAVES[_phase['phase']] = (_phase['address']+0x25600, _phase['end']-_phase['begin'])
    LEAF_CODE_SLICES[_phase['phase']] = (_phase['public'], _phase['begin'], _phase['end'], _context['size'])

# Sound callback/flags phase; private RET is guarded but not linked.
LEAVES['sound_playback_options_'] = (0x5a778, 80)
LEAF_CODE_SLICES['sound_playback_options_'] = ('playback_options_', 0, 80, 81)
LEAF_CONTEXT_SHA256['playback_options_'] = '187e536ea0de2158507674aa90c0fb641d394cd9f3f0daa9defbbf8cb4151bca'
LEAF_CONTEXT_FIXUPS['playback_options_'] = {3: ('sound_sample_done_offset_', False, 0), 10: ('sound_callback_return_offset_', False, 0), 17: ('sound_callback_return_offset_', False, 0), 34: ('_frame_state_17160f', False, 0), 41: ('_sound_slots', False, 0)}
DATA_OFFSETS.update({'_frame_state_17160f': 0x17160f, '_sound_slots': 0x854dc})
CODE_OFFSETS.update({'sound_callback_return_offset_': 0x24c35, 'sound_sample_done_offset_': 0x24c36})

LEAVES['sound_playback_description_'] = (0x5a6f1, 69)
LEAF_CODE_SLICES['sound_playback_description_'] = ('playback_description_', 0, 69, 72)
LEAF_CONTEXT_SHA256['playback_description_'] = '9e87370ca8904b9697f8489998705ed0c17ecf36b639f1a9f95f0b23463c683a'
LEAF_CONTEXT_FIXUPS['playback_description_'] = {5: ('_frame_state_16fb18', False, 4), 23: ('_frame_state_17160f', False, 0)}
DATA_OFFSETS['_frame_state_16fb18'] = 0x16fb18

_encounter_records = json.loads((Path(__file__).parent/'data/encounter-context-guard.json').read_text(encoding='utf-8'))
LEAF_CONTEXT_RECORDS['encounter_latch_context_'] = _encounter_records
LEAF_CONTEXT_SHA256['encounter_latch_context_'] = '3d6f7b03608f602e3564e13a0da0ade0ac82172da09867a768376cc5e8041f2f'

FUNCTION_ADDRESSES['encounter_latch_context_'] = 0x1df2e
LEAF_SECTION_BRANCHES['encounter_latch_context_'] = (1249, 0x4ef, {772: (b'u', 862, 875), 814: (b'u', 837, 853), 826: (b't', 837, 853), 831: (b'\x0f\x85', 976, 989), 857: (b'\xe9', 976, 989)})
LEAVES['encounter_actor_load_'] = (276538, 7)
LEAF_CODE_SLICES['encounter_actor_load_'] = ('encounter_latch_context_', 760, 767, 1249)
LEAVES['encounter_actor_condition_'] = (276545, 43)
LEAF_CODE_SLICES['encounter_actor_condition_'] = ('encounter_latch_context_', 769, 812, 1249)
LEAVES['encounter_actor_kind_'] = (276588, 25)
LEAF_CODE_SLICES['encounter_actor_kind_'] = ('encounter_latch_context_', 814, 839, 1249)
LEAVES['encounter_actor_kind_store_'] = (276613, 6)
LEAF_CODE_SLICES['encounter_actor_kind_store_'] = ('encounter_latch_context_', 844, 850, 1249)
LEAVES['encounter_actor_continue_'] = (276628, 5)
LEAF_CODE_SLICES['encounter_actor_continue_'] = ('encounter_latch_context_', 857, 862, 1249)
LEAVES['encounter_actor_reset_'] = (0x4388b, 9)
LEAF_CODE_SLICES['encounter_actor_reset_'] = ('reset_second_trigger_', 0, 9, 10)
LEAF_CONTEXT_SHA256['reset_second_trigger_'] = '92637b0bb7cc2e23db8e02d6f67634a5a04394bc0cfc84dffb5f46c40a2855f5'
LEAF_CONTEXT_FIXUPS['reset_second_trigger_'] = {3: ('_second_trigger_state', False, 0)}

LEAVES['sound_playback_position_'] = (0x5a736, 66)
LEAF_CODE_SLICES['sound_playback_position_'] = ('playback_position_', 0, 66, 76)
LEAF_CONTEXT_SHA256['playback_position_'] = 'bd5c2684b8e6d13b85be36e29dbae1c7c909081c57b1817a5da64ab358e271a6'
LEAF_CONTEXT_FIXUPS['playback_position_'] = {31: ('audio_pan_', True, 0), 59: ('audio_volume_', True, 0), 69: ('sound_sample_done_offset_', False, 0)}
FUNCTION_ADDRESSES.update({'audio_pan_': 0x34e77, 'audio_volume_': 0x34e1b})

LEAF_CONTEXT_SHA256['playback_queue_'] = 'c4087085c6829ff0952f12575e41c2b52fda1db1d1f7c8000bc820676e81fd97'
LEAF_CONTEXT_FIXUPS['playback_queue_'] = {1: ('_frame_state_17160f', False, 0), 8: ('_sound_slots', False, 0), 16: ('_frame_state_17160f', False, 0), 23: ('_sound_slots', False, 0), 31: ('_frame_state_17160f', False, 0), 38: ('_sound_slots', False, 0), 50: ('_frame_state_17160f', False, 0), 57: ('_sound_slots', False, 0), 67: ('_audio_driver', False, 0), 72: ('queue_audio_sample_', True, 0), 79: ('_frame_state_17160f', False, 0), 86: ('_sound_slots', False, 0), 93: ('_frame_state_17160f', False, 0), 100: ('_sound_slots', False, 0), 112: ('_frame_state_17160f', False, 0), 119: ('_sound_slots', False, 0), 130: ('_frame_state_17160f', False, 0), 137: ('_sound_slots', False, 0), 154: ('_frame_state_17160f', False, 0)}
FUNCTION_ADDRESSES['queue_audio_sample_'] = 0x621b4
DATA_OFFSETS['_audio_driver'] = 0x12cd0
LEAVES['sound_queue_metadata_'] = (370632, 61)
LEAF_CODE_SLICES['sound_queue_metadata_'] = ('playback_queue_', 0, 61, 161)
LEAVES['sound_queue_y_'] = (370693, 3)
LEAF_CODE_SLICES['sound_queue_y_'] = ('playback_queue_', 63, 66, 161)
LEAVES['sound_queue_descriptor_'] = (370696, 2)
LEAF_CODE_SLICES['sound_queue_descriptor_'] = ('playback_queue_', 61, 63, 161)
LEAVES['sound_queue_compare_'] = (370698, 43)
LEAF_CODE_SLICES['sound_queue_compare_'] = ('playback_queue_', 66, 109, 161)

FUNCTION_ADDRESSES['playback_queue_'] = 0x351c8
LEAF_SECTION_BRANCHES['playback_queue_'] = (161, 164, {109: (b'\x75', 153, 152)})
LEAVES['sound_queue_cleanup_'] = (0x5a835, 41)
LEAF_CODE_SLICES['sound_queue_cleanup_'] = ('playback_queue_', 109, 150, 161)
LEAVES['sound_queue_success_'] = (0x5a860, 5)
LEAF_CODE_SLICES['sound_queue_success_'] = ('playback_queue_', 153, 158, 161)

# Archive I/O borrows the playback frame's scratch dword. Both failure
# continuations are compiler-generated near Jcc fixups, with no pushed word.
LEAVES['sound_playback_archive_'] = (0x5a67b, 118)
LEAF_CODE_SLICES['sound_playback_archive_'] = ('playback_archive_', 3, 121, 125)
LEAF_CONTEXT_SHA256['playback_archive_'] = '882298bdcd3ad38f666c36a9762f82c3bd76fd03506e7088e4c8a6cc673c3496'
LEAF_CONTEXT_FIXUPS['playback_archive_'] = {5: ('_frame_state_17160f', False, 0), 12: ('playback_archive_failure_', True, 0), 26: ('_frame_state_16fb18', False, 4), 36: ('_sound_archive_handle', False, 0), 41: ('lseek_', True, 0), 50: ('_frame_state_16fb18', False, 4), 58: ('_frame_state_17160f', False, 0), 65: ('_frame_state_16fdac', False, 0), 70: ('_sound_archive_handle', False, 0), 75: ('read_', True, 0), 84: ('_frame_state_16fb18', False, 4), 89: ('_frame_state_12cec', False, 0), 98: ('playback_archive_failure_', True, 0), 103: ('_frame_state_17160f', False, 0), 110: ('_frame_state_16fdac', False, 4), 117: ('_frame_state_16fdac', False, 0)}
LEAF_CONTEXT_RECORDS['playback_archive_'] = json.loads((Path(__file__).parent/'data/sound-archive-context-guard.json').read_text(encoding='utf-8'))
DATA_OFFSETS.update({'_frame_state_16fdac': 0x16fdac, '_sound_archive_handle': 0x1714e0, '_frame_state_12cec': 0x12cec})
FUNCTION_ADDRESSES.update({'playback_archive_failure_': 0x34f90, 'lseek_': 0x615b6, 'read_': 0x615f7})

# The private RET lies at the original archive entry. Both miss paths
# reach that C phase after cropping; no extra transfer is inserted.
LEAVES['sound_playback_cache_'] = (0x5a62d, 78)
LEAF_CODE_SLICES['sound_playback_cache_'] = ('playback_cache_lookup_', 0, 78, 79)
LEAF_CONTEXT_SHA256['playback_cache_lookup_'] = '774bbecd8a0a997bad7e18048090715ea3754ebc8c8ae2df92769da0e83e5e08'
LEAF_CONTEXT_FIXUPS['playback_cache_lookup_'] = {2: ('_frame_state_17160f', False, 0), 11: ('playback_archive_failure_', True, 0), 18: ('_frame_state_16fdac', False, 4), 29: ('_frame_state_17160b', False, 0), 34: ('_frame_state_17160b', False, 0), 43: ('_frame_state_16fdac', False, 4), 51: ('_frame_state_16fdac', False, 0), 56: ('playback_cached_sample_', True, 0), 62: ('_frame_state_17160b', False, 0), 69: ('_frame_state_17160b', False, 0)}
LEAF_CONTEXT_RECORDS['playback_cache_lookup_'] = json.loads((Path(__file__).parent/'data/sound-cache-context-guard.json').read_text(encoding='utf-8'))
DATA_OFFSETS['_frame_state_17160b'] = 0x17160b
FUNCTION_ADDRESSES['playback_cached_sample_'] = 0x350f1

# Slot scan shares its successor with the existing cache phase. Pin the
# excluded cache load/guard and private RET as part of the complete context.
LEAVES['sound_playback_slots_'] = (0x5a5d0, 93)
LEAF_CODE_SLICES['sound_playback_slots_'] = ('playback_slot_scan_', 0, 93, 109)
LEAF_CONTEXT_SHA256['playback_slot_scan_'] = '5c782774cdb11b115334028a83d6ca054595df22d06d9f815d847867384a3fc3'
LEAF_CONTEXT_FIXUPS['playback_slot_scan_'] = {3: ('_frame_state_17160f', False, 0), 8: ('_frame_state_17160f', False, 0), 15: ('_sound_slots', False, 0), 26: ('_frame_state_17160f', False, 0), 38: ('_frame_state_1705dc', False, 0), 57: ('memset_', True, 0), 73: ('playback_archive_failure_', True, 0), 78: ('_frame_state_17160f', False, 0), 84: ('_frame_state_17160f', False, 0), 95: ('_frame_state_17160f', False, 0), 104: ('playback_archive_failure_', True, 0)}
LEAF_CONTEXT_RECORDS['playback_slot_scan_'] = json.loads((Path(__file__).parent/'data/sound-slots-context-guard.json').read_text(encoding='utf-8'))
DATA_OFFSETS['_frame_state_1705dc'] = 0x1705dc

# Complete valid playback context: exclude an idempotent EAX copy and
# select a separate signed predicate for the original EDI comparison.
LEAVES['sound_frame_prologue_'] = (370041, 8)
LEAF_CODE_SLICES['sound_frame_prologue_'] = ('playback_complete_context_', 0, 8, 760)
LEAVES['sound_frame_guard_'] = (370049, 43)
LEAF_CODE_SLICES['sound_frame_guard_'] = ('playback_complete_context_', 10, 53, 760)
LEAVES['sound_frame_invalid_'] = (370098, 30)
LEAF_CODE_SLICES['sound_frame_invalid_'] = ('playback_complete_context_', 58, 88, 760)
LEAVES['sound_frame_return_jump_'] = (370782, 2)
LEAF_CODE_SLICES['sound_frame_return_jump_'] = ('playback_complete_context_', 746, 748, 760)
LEAVES['sound_frame_epilogue_'] = (370789, 7)
LEAF_CODE_SLICES['sound_frame_epilogue_'] = ('playback_complete_context_', 753, 760, 760)
LEAF_CONTEXT_SHA256['playback_complete_context_'] = 'bbaed09c58cfbc7063ac2d8626156d201f1f36fb55a8a266cd0d547d15fcf24c'
LEAF_CONTEXT_FIXUPS['playback_complete_context_'] = {18: ('_audio_enabled', False, 0), 37: ('_frame_state_12cd4', False, 0), 46: ('_frame_state_12cd8', False, 0), 61: ('_invalid_sound_number', False, 0), 66: ('_error_buffer', False, 0), 71: ('sprintf_', True, 0), 91: ('_frame_state_17160f', False, 0), 96: ('_frame_state_17160f', False, 0), 103: ('_sound_slots', False, 0), 114: ('_frame_state_17160f', False, 0), 126: ('_frame_state_1705dc', False, 0), 145: ('memset_', True, 0), 166: ('_frame_state_17160f', False, 0), 172: ('_frame_state_17160f', False, 0), 182: ('_frame_state_17160f', False, 0), 198: ('_frame_state_16fdac', False, 4), 209: ('_frame_state_17160b', False, 0), 214: ('_frame_state_17160b', False, 0), 223: ('_frame_state_16fdac', False, 4), 231: ('_frame_state_16fdac', False, 0), 241: ('_frame_state_17160b', False, 0), 247: ('_frame_state_17160b', False, 0), 258: ('_frame_state_17160f', False, 0), 282: ('_frame_state_16fb18', False, 4), 292: ('_sound_archive_handle', False, 0), 297: ('lseek_', True, 0), 306: ('_frame_state_16fb18', False, 4), 314: ('_frame_state_17160f', False, 0), 321: ('_frame_state_16fdac', False, 0), 326: ('_sound_archive_handle', False, 0), 331: ('read_', True, 0), 342: ('_frame_state_16fb18', False, 4), 348: ('_frame_state_12cec', False, 0), 362: ('_frame_state_17160f', False, 0), 369: ('_frame_state_16fdac', False, 4), 376: ('_frame_state_16fdac', False, 0), 385: ('_frame_state_16fb18', False, 4), 403: ('_frame_state_17160f', False, 0), 479: ('audio_pan_', True, 0), 507: ('audio_volume_', True, 0), 517: ('sound_sample_done_offset_', False, 0), 524: ('sound_callback_return_offset_', False, 0), 531: ('sound_callback_return_offset_', False, 0), 548: ('_frame_state_17160f', False, 0), 555: ('_sound_slots', False, 0), 595: ('_frame_state_17160f', False, 0), 602: ('_sound_slots', False, 0), 610: ('_frame_state_17160f', False, 0), 617: ('_sound_slots', False, 0), 625: ('_frame_state_17160f', False, 0), 632: ('_sound_slots', False, 0), 646: ('_frame_state_17160f', False, 0), 653: ('_sound_slots', False, 0), 663: ('_audio_driver', False, 0), 668: ('queue_audio_sample_', True, 0), 675: ('_frame_state_17160f', False, 0), 682: ('_sound_slots', False, 0), 689: ('_frame_state_17160f', False, 0), 696: ('_sound_slots', False, 0), 708: ('_frame_state_17160f', False, 0), 715: ('_sound_slots', False, 0), 726: ('_frame_state_17160f', False, 0), 733: ('_sound_slots', False, 0), 749: ('_frame_state_17160f', False, 0)}
LEAF_CONTEXT_RECORDS['playback_complete_context_'] = json.loads((Path(__file__).parent/'data/sound-frame-context-guard.json').read_text(encoding='utf-8'))
LEAF_SECTION_BRANCHES['playback_complete_context_'] = (760, 755, {30: (b'\xe9', 753, 748), 83: (b'\xe9', 753, 748)})
FUNCTION_ADDRESSES['playback_complete_context_'] = 0x34f79
LEAVES['sound_frame_limit_'] = (0x5a5ac, 6)
LEAF_CODE_SLICES['sound_frame_limit_'] = ('playback_sound_limit_', 0, 6, 15)
LEAF_CONTEXT_SHA256['playback_sound_limit_'] = '45741204fb099dbfba6257d1a5a40d5c04376f4f1f2ab84873dc17a830023908'
LEAF_CONTEXT_FIXUPS['playback_sound_limit_'] = {}
LEAF_CONTEXT_RECORDS['playback_sound_limit_'] = {'flat_groups': [2], 'fixups': []}
DATA_OFFSETS.update({'_audio_enabled': 0x171602, '_frame_state_12cd4': 0x12cd4, '_frame_state_12cd8': 0x12cd8, '_invalid_sound_number': 0x936, '_error_buffer': 0x67e3c})

# Complete compiler context and relocation records for the encounter spawn splice.
ENCOUNTER_SPAWN_LAYOUT = json.loads((Path(__file__).parent/'data/encounter-spawn-layout.json').read_text(encoding='utf-8'))
for _context in ENCOUNTER_SPAWN_LAYOUT['contexts']:
    _public = _context['public']
    LEAF_CONTEXT_SHA256[_public] = _context['sha256']
    LEAF_CONTEXT_RECORDS[_public] = _context['records']
    if 'literal_sha256' in _context:
        LEAF_CONTEXT_LITERALS[_public] = (_context.get('prefix', 160), _context['literal_sha256'], {int(k): v for k, v in _context['literal_sites'].items()})
    if _context['branches']:
        FUNCTION_ADDRESSES[_public] = 0x1df2e
        LEAF_SECTION_BRANCHES[_public] = (_context['size'], 0x4ef, {int(k): (bytes.fromhex(v[0]), v[1], v[2]) for k, v in _context['branches'].items()})
for _phase in ENCOUNTER_SPAWN_LAYOUT['phases']:
    _size = next(c['size'] for c in ENCOUNTER_SPAWN_LAYOUT['contexts'] if c['public'] == _phase['public'])
    LEAVES[_phase['symbol']] = (_phase['address']+0x25600, _phase['end']-_phase['begin'])
    LEAF_CODE_SLICES[_phase['symbol']] = (_phase['public'], _phase['begin'], _phase['end'], _size)

# Weapon animation phases retain the full private context and every OMF record.
WEAPON_ANIMATION_LAYOUT = json.loads((Path(__file__).parent/'data/weapon-animation-layout.json').read_text(encoding='utf-8'))
for _name, _offset in WEAPON_ANIMATION_LAYOUT['DATA'].items():
    if _name in DATA_OFFSETS and DATA_OFFSETS[_name] != _offset:
        raise ValueError('Conflicting weapon DATA binding: '+_name)
    DATA_OFFSETS[_name] = _offset
FUNCTION_ADDRESSES.update(WEAPON_ANIMATION_LAYOUT['functions'])
for _weapon_context in WEAPON_ANIMATION_LAYOUT['contexts']:
    _weapon_public = _weapon_context['public']
    FUNCTION_ADDRESSES[_weapon_public] = _weapon_context['address']
    LEAF_CONTEXT_SHA256[_weapon_public] = _weapon_context['sha256']
    LEAF_CONTEXT_LITERALS[_weapon_public] = (0, _weapon_context['literal_sha256'], {})
    LEAF_CONTEXT_RECORDS[_weapon_public] = _weapon_context['records']
    LEAF_CONTEXT_FIXUPS[_weapon_public] = {int(k): tuple(v) for k,v in _weapon_context['fixups'].items()}
    LEAF_SECTION_BRANCHES[_weapon_public] = (_weapon_context['size'], WEAPON_ANIMATION_LAYOUT['original_size'], {int(k): (bytes.fromhex(v[0]),v[1],v[2]) for k,v in _weapon_context['branches'].items()})
for _phase in WEAPON_ANIMATION_LAYOUT['phases']:
    _weapon_context = next(c for c in WEAPON_ANIMATION_LAYOUT['contexts'] if c['public'] == _phase['public'])
    LEAVES[_phase['symbol']] = (_phase['address']+0x25600, _phase['end']-_phase['begin'])
    LEAF_CODE_SLICES[_phase['symbol']] = (_phase['public'], _phase['begin'], _phase['end'], _weapon_context['size'])

from bind_board_actor import LAYOUT as BOARD_ACTOR_LAYOUT, INDEXED_LAYOUT as BOARD_ACTOR_INDEXED_LAYOUT, DESTINATION_LAYOUT as BOARD_ACTOR_DESTINATION_LAYOUT, CONFIGURATION_LAYOUTS as BOARD_ACTOR_CONFIGURATION_LAYOUTS, PLACEMENT_LAYOUTS as BOARD_ACTOR_PLACEMENT_LAYOUTS
for _name, _offset in BOARD_ACTOR_LAYOUT['DATA'].items():
    if _name in DATA_OFFSETS and DATA_OFFSETS[_name] != _offset:
        raise ValueError('Conflicting board actor DATA binding: '+_name)
    DATA_OFFSETS[_name] = _offset
for _phase in BOARD_ACTOR_LAYOUT['phases']:
    _public = _phase['public']
    LEAVES[_phase['symbol']] = (_phase['address']+0x25600, _phase['end']-_phase['begin'])
    LEAF_CODE_SLICES[_phase['symbol']] = (_public, _phase['begin'], _phase['end'], _phase['context_size'])
    LEAF_CONTEXT_SHA256[_public] = _phase['context_sha256']
    LEAF_CONTEXT_RECORDS[_public] = BOARD_ACTOR_LAYOUT['records']
    LEAF_CONTEXT_FIXUPS[_public] = {int(k): tuple(v) for k,v in _phase['fixups'].items()}

for _actor_layout in BOARD_ACTOR_PLACEMENT_LAYOUTS:
    _actor_context = _actor_layout['context']; _actor_public = _actor_context['public']
    for _name, _offset in _actor_layout['DATA'].items():
        if _name in DATA_OFFSETS and DATA_OFFSETS[_name] != _offset:
            raise ValueError('Conflicting indexed actor DATA binding: '+_name)
        DATA_OFFSETS[_name] = _offset
    LEAF_CONTEXT_SHA256[_actor_public] = _actor_context['sha256']
    LEAF_CONTEXT_LITERALS[_actor_public] = (0, hashlib.sha256(b'').hexdigest(), {})
    LEAF_CONTEXT_RECORDS[_actor_public] = _actor_context['records']
    LEAF_CONTEXT_FIXUPS[_actor_public] = {int(k): tuple(v) for k,v in _actor_context['fixups'].items()}
    for _phase in _actor_layout['phases']:
        LEAVES[_phase['symbol']] = (_phase['address']+0x25600, _phase['end']-_phase['begin'])
        LEAF_CODE_SLICES[_phase['symbol']] = (_actor_public, _phase['begin'], _phase['end'], _actor_context['size'])

from bind_input_selection import LAYOUT as INPUT_SELECTION_LAYOUT, CURSOR_LAYOUT as INPUT_CURSOR_LAYOUT, ACTIONS_LAYOUT as INPUT_ACTIONS_LAYOUT, FIFO_LAYOUT as INPUT_FIFO_LAYOUT, CLAMP_LAYOUT as INPUT_CLAMP_LAYOUT, PLACEMENT_LAYOUTS as INPUT_PLACEMENT_LAYOUTS
for _input_layout in INPUT_PLACEMENT_LAYOUTS:
    _input_context = _input_layout['context']; _input_public = _input_context['public']
    for _name, _address in _input_layout['CODE'].items():
        if _name not in LEAVES or LEAVES[_name][0]-0x25600 != _address:
            raise ValueError('Input call target differs from restored routine: '+_name)
        if _name in FUNCTION_ADDRESSES and FUNCTION_ADDRESSES[_name] != _address:
            raise ValueError('Conflicting input call target: '+_name)
        FUNCTION_ADDRESSES[_name] = _address
    for _name, _offset in _input_layout['DATA'].items():
        if _name in DATA_OFFSETS and DATA_OFFSETS[_name] != _offset:
            raise ValueError('Conflicting input selection DATA binding: '+_name)
        DATA_OFFSETS[_name] = _offset
    LEAF_CONTEXT_SHA256[_input_public] = _input_context['sha256']
    LEAF_CONTEXT_LITERALS[_input_public] = (0, hashlib.sha256(b'').hexdigest(), {})
    LEAF_CONTEXT_RECORDS[_input_public] = _input_context['records']
    LEAF_CONTEXT_FIXUPS[_input_public] = {int(k): tuple(v) for k,v in _input_context['fixups'].items()}
    FUNCTION_ADDRESSES[_input_public] = _input_layout['original_address']
    LEAF_SECTION_BRANCHES[_input_public] = (_input_context['size'],_input_layout['original_size'],{int(k):(bytes.fromhex(v[0]),v[1],v[2]) for k,v in _input_layout['branches'].items()})
    for _phase in _input_layout['phases']:
        LEAVES[_phase['symbol']] = (_phase['address']+0x25600,_phase['end']-_phase['begin'])
        LEAF_CODE_SLICES[_phase['symbol']] = (_input_public,_phase['begin'],_phase['end'],_input_context['size'])

LEAVES.update({
    'capture_flush_test_': (0x71e51, 2),
    'capture_flush_buffer_': (0x71e55, 5),
    'capture_flush_write_': (0x71e5e, 9),
    'capture_flush_error_': (0x71d2a, 10),
})
LEAF_CODE_SLICES.update({
    'capture_flush_test_': ('capture_flush_', 5, 7, 47),
    'capture_flush_buffer_': ('capture_flush_', 9, 14, 47),
    'capture_flush_write_': ('capture_flush_', 14, 23, 47),
    'capture_flush_error_': ('capture_flush_', 27, 37, 47),
})
LEAF_CONTEXT_SHA256['capture_flush_'] = '69f7d6b5c65a64efbf1e915d2c58c6209f184cb66ec4d89bec6401af956c476a'
LEAF_CONTEXT_FIXUPS['capture_flush_'] = {10: ('_capture_buffer', False, 0), 17: ('write_', True, 0), 28: ('close_', True, 0)}
LEAF_CONTEXT_RECORDS['capture_flush_'] = {
    'flat_groups': [2],
    'fixups': [
        [1, 10, 4, 9, False, [1, 2], [2, 1], 0, '_capture_buffer'],
        [1, 17, 4, 9, True, [1, 2], [2, 2], 0, 'write_'],
        [1, 28, 4, 9, True, [1, 2], [2, 3], 0, 'close_'],
    ],
}

LEAVES.update({
    'masked_wall_tile_': (0x728cb, 36),
    'masked_wall_panning_': (0x728ef, 35),
    'masked_wall_shade_': (0x7292e, 9),
    'masked_wall_palette_': (0x72964, 10),
})
LEAF_CODE_SLICES.update({
    'masked_wall_tile_': ('masked_wall_guard_context_', 0x2, 0x26, 123),
    'masked_wall_panning_': ('masked_wall_guard_context_', 0x26, 0x49, 123),
    'masked_wall_shade_': ('masked_wall_guard_context_', 0x65, 0x6e, 123),
    'masked_wall_palette_': ('masked_wall_guard_context_', 0x6e, 0x78, 123),
})
LEAF_CONTEXT_SHA256['masked_wall_guard_context_'] = '7b77ae082a95e3606dd46c6c3c0dbeb080b52255bb6ac1c22bc861d6f59c043c'
LEAF_CONTEXT_FIXUPS['masked_wall_guard_context_'] = {
    0x7: ('_orientation', False, 0),
    0x11: ('_picnum', False, 0),
    0x22: ('_picnum', False, 0),
    0x2c: ('_xpanning', False, 0),
    0x36: ('_ypanning', False, 0),
    0x3d: ('_picnum', False, 0),
    0x44: ('_picanm', False, 0),
    0x4f: ('_scan_wall', False, 0),
    0x5a: ('animateoffs_', True, 0),
    0x61: ('_picnum', False, 0),
    0x6a: ('_shade', False, 0),
    0x74: ('_pal', False, 0),
}
LEAF_CONTEXT_RECORDS['masked_wall_guard_context_'] = {
    'flat_groups': [2],
    'fixups': [
        [1, 7, 4, 9, False, [1, 2], [2, 1], 0, '_orientation'],
        [1, 17, 4, 9, False, [1, 2], [2, 2], 0, '_picnum'],
        [1, 34, 4, 9, False, [1, 2], [2, 2], 0, '_picnum'],
        [1, 44, 4, 9, False, [1, 2], [2, 3], 0, '_xpanning'],
        [1, 54, 4, 9, False, [1, 2], [2, 4], 0, '_ypanning'],
        [1, 61, 4, 9, False, [1, 2], [2, 2], 0, '_picnum'],
        [1, 68, 4, 9, False, [1, 2], [2, 5], 0, '_picanm'],
        [1, 79, 4, 9, False, [1, 2], [2, 6], 0, '_scan_wall'],
        [1, 90, 4, 9, True, [1, 2], [2, 7], 0, 'animateoffs_'],
        [1, 97, 4, 9, False, [1, 2], [2, 2], 0, '_picnum'],
        [1, 106, 4, 9, False, [1, 2], [2, 8], 0, '_shade'],
        [1, 116, 4, 9, False, [1, 2], [2, 9], 0, '_pal'],
    ],
}
DATA_OFFSETS.update({
    '_orientation': 0x286a84,
    '_xpanning': 0x286abc,
    '_ypanning': 0x286ac0,
    '_shade': 0x286a88,
    '_pal': 0x286adc,
    '_picnum': 0x289144,
    '_scan_wall': 0x1c2160,
})

LEAVES['masked_wall_depth_body_'] = (0x72a04, 67)
LEAF_CODE_SLICES['masked_wall_depth_body_'] = ('masked_wall_depth_', 3, 70, 74)
DATA_OFFSETS.update({
    '_masked_depth': 0x286a8c, '_masked_yscale': 0x286ab4,
    '_masked_ypanning': 0x286ac0, '_masked_vertical_flip': 0x286a85,
})
LEAF_CONTEXT_SHA256['masked_wall_depth_'] = '06a0f94f2a148721f0ba13fb502aa53df7793e70f47a3a1ad5fccd2233fa5e3b'
LEAF_CONTEXT_FIXUPS['masked_wall_depth_'] = {
    0x7: ('_masked_depth', False, 0),
    0xc: ('_masked_ypanning', False, 0),
    0x12: ('_masked_depth', False, 0),
    0x1d: ('_masked_depth', False, 0),
    0x23: ('_masked_vertical_flip', False, 0),
    0x2c: ('_masked_yscale', False, 0),
    0x32: ('_masked_depth', False, 0),
    0x3c: ('_masked_yscale', False, 0),
    0x42: ('_masked_depth', False, 0),
}
LEAF_CONTEXT_RECORDS['masked_wall_depth_'] = {
    'flat_groups': [2],
    'fixups': [
        [1, 7, 4, 9, False, [1, 2], [2, 1], 0, '_masked_depth'],
        [1, 12, 4, 9, False, [1, 2], [2, 2], 0, '_masked_ypanning'],
        [1, 18, 4, 9, False, [1, 2], [2, 1], 0, '_masked_depth'],
        [1, 29, 4, 9, False, [1, 2], [2, 1], 0, '_masked_depth'],
        [1, 35, 4, 9, False, [1, 2], [2, 3], 0, '_masked_vertical_flip'],
        [1, 44, 4, 9, False, [1, 2], [2, 4], 0, '_masked_yscale'],
        [1, 50, 4, 9, False, [1, 2], [2, 1], 0, '_masked_depth'],
        [1, 60, 4, 9, False, [1, 2], [2, 4], 0, '_masked_yscale'],
        [1, 66, 4, 9, False, [1, 2], [2, 1], 0, '_masked_depth'],
    ],
}

LEAVES['masked_wall_picking_checks_'] = (0x72bf6, 63)
LEAF_CODE_SLICES['masked_wall_picking_checks_'] = ('masked_wall_pick_registers_', 4, 0x43, 117)
FUNCTION_ADDRESSES['masked_wall_pick_registers_'] = 0x4d5f6
# Five short exits target the original continuation after the result stores.
LEAF_SECTION_BRANCHES['masked_wall_pick_registers_'] = (
    117, 0x6f, {
        0xe: (b'\x7c', 0x72, 0x6e),
        0x1b: (b'\x7c', 0x72, 0x6e),
        0x23: (b'\x7f', 0x72, 0x6e),
        0x36: (b'\x7f', 0x72, 0x6e),
        0x41: (b'\x7c', 0x72, 0x6e),
    })
DATA_OFFSETS.update({
    '_picking_state': 0x28912a,
    '_selected_sector': 0x289124,
    '_selected_wall': 0x289128,
    '_selected_kind': 0x289122,
    '_picking_x': 0x14187,
    '_picking_y': 0x2863cc,
    '_left_bound': 0x1c5160,
    '_right_bound': 0x1c3160,
    '_upper_bound': 0x19aa60,
    '_lower_bound': 0x1a63e0,
})
LEAF_CONTEXT_SHA256['masked_wall_pick_registers_'] = 'c5ece93927f8ca8097421ca1a2e60eb65b3f6dea7363ecec7390697dbe9acef3'
LEAF_CONTEXT_FIXUPS['masked_wall_pick_registers_'] = {
    0x7: ('_picking_state', False, 0),
    0x11: ('_picking_x', False, 0),
    0x17: ('_left_bound', False, 0),
    0x1f: ('_right_bound', False, 0),
    0x29: ('_picking_y', False, 0),
    0x30: ('_upper_bound', False, 0),
    0x3b: ('_lower_bound', False, 0),
    0x52: ('_selected_sector', False, 0),
    0x59: ('_selected_kind', False, 0),
    0x61: ('_scan_wall', False, 0),
    0x68: ('_picking_state', False, 0),
    0x6e: ('_selected_wall', False, 0),
}
LEAF_CONTEXT_RECORDS['masked_wall_pick_registers_'] = {
    'flat_groups': [2],
    'fixups': [
        [1, 7, 4, 9, False, [1, 2], [2, 1], 0, '_picking_state'],
        [1, 17, 4, 9, False, [1, 2], [2, 2], 0, '_picking_x'],
        [1, 23, 4, 9, False, [1, 2], [2, 3], 0, '_left_bound'],
        [1, 31, 4, 9, False, [1, 2], [2, 4], 0, '_right_bound'],
        [1, 41, 4, 9, False, [1, 2], [2, 5], 0, '_picking_y'],
        [1, 48, 4, 9, False, [1, 2], [2, 6], 0, '_upper_bound'],
        [1, 59, 4, 9, False, [1, 2], [2, 7], 0, '_lower_bound'],
        [1, 82, 4, 9, False, [1, 2], [2, 8], 0, '_selected_sector'],
        [1, 89, 4, 9, False, [1, 2], [2, 9], 0, '_selected_kind'],
        [1, 97, 4, 9, False, [1, 2], [2, 10], 0, '_scan_wall'],
        [1, 104, 4, 9, False, [1, 2], [2, 1], 0, '_picking_state'],
        [1, 110, 4, 9, False, [1, 2], [2, 11], 0, '_selected_wall'],
    ],
}

DATA_OFFSETS.update({
    '_clip_profile': 0x1a8960,
    '_masked_upper_read': 0x19aa60,
    '_masked_upper_write': 0x19aa60,
    '_masked_lower_read': 0x1a63e0,
    '_masked_lower_write': 0x1a63e0,
})
LEAVES['masked_wall_upper_merge_'] = (0x72b88, 36)
LEAF_CODE_SLICES['masked_wall_upper_merge_'] = ('merge_masked_wall_upper_', 5, 0x29, 45)
LEAF_CONTEXT_SHA256['merge_masked_wall_upper_'] = '273f46f19f65bb3e0fccce574edfcb8a1fdf99e1b4769dd500fa59e68781b042'
LEAF_CONTEXT_FIXUPS['merge_masked_wall_upper_'] = {
    0xd: ('_clip_profile', False, 0),
    0x17: ('_masked_upper_read', False, 0),
    0x20: ('_masked_upper_write', False, 0),
}
LEAF_CONTEXT_RECORDS['merge_masked_wall_upper_'] = {
    'flat_groups': [2],
    'fixups': [
        [1, 13, 4, 9, False, [1, 2], [2, 1], 0, '_clip_profile'],
        [1, 23, 4, 9, False, [1, 2], [2, 2], 0, '_masked_upper_read'],
        [1, 32, 4, 9, False, [1, 2], [2, 3], 0, '_masked_upper_write'],
    ],
}
LEAVES['masked_wall_lower_merge_'] = (0x72bbd, 36)
LEAF_CODE_SLICES['masked_wall_lower_merge_'] = ('merge_masked_wall_lower_', 5, 0x29, 45)
LEAF_CONTEXT_SHA256['merge_masked_wall_lower_'] = '8d0a20357415f1fa099c3a6dfc2361818566ee510fba7666c03ca4f8499b5bae'
LEAF_CONTEXT_FIXUPS['merge_masked_wall_lower_'] = {
    0xd: ('_clip_profile', False, 0),
    0x17: ('_masked_lower_read', False, 0),
    0x20: ('_masked_lower_write', False, 0),
}
LEAF_CONTEXT_RECORDS['merge_masked_wall_lower_'] = {
    'flat_groups': [2],
    'fixups': [
        [1, 13, 4, 9, False, [1, 2], [2, 1], 0, '_clip_profile'],
        [1, 23, 4, 9, False, [1, 2], [2, 2], 0, '_masked_lower_read'],
        [1, 32, 4, 9, False, [1, 2], [2, 3], 0, '_masked_lower_write'],
    ],
}

LEAVES.update({'masked_wall_overlap_left_': (0x72a56, 24),
               'masked_wall_overlap_right_': (0x72a74, 12)})
LEAF_CODE_SLICES.update({
    'masked_wall_overlap_left_': ('overlap_scan_', 3, 0x1b, 65),
    'masked_wall_overlap_right_': ('overlap_scan_', 0x26, 0x32, 65),
})
DATA_OFFSETS.update({
    '_occluder_scan': 0x1d5560,
})
LEAF_CONTEXT_SHA256['overlap_scan_'] = 'f968ebe163aa1eccc482a7d3bd60b02fd40a46367bad5c37b7a071a2de204913'
LEAF_CONTEXT_FIXUPS['overlap_scan_'] = {
    0x6: ('_occluder_scan', False, 0),
    0x11: ('_right_bound', False, 0),
    0x17: ('_left_bound', False, 0),
    0x28: ('_right_bound', False, 0),
    0x2e: ('_left_bound', False, 0),
    0x39: ('wallfront_', True, 0),
}
LEAF_CONTEXT_RECORDS['overlap_scan_'] = {
    'flat_groups': [2],
    'fixups': [
        [1, 6, 4, 9, False, [1, 2], [2, 1], 0, '_occluder_scan'],
        [1, 17, 4, 9, False, [1, 2], [2, 2], 0, '_right_bound'],
        [1, 23, 4, 9, False, [1, 2], [2, 3], 0, '_left_bound'],
        [1, 40, 4, 9, False, [1, 2], [2, 2], 0, '_right_bound'],
        [1, 46, 4, 9, False, [1, 2], [2, 3], 0, '_left_bound'],
        [1, 57, 4, 9, True, [1, 2], [2, 4], 0, 'wallfront_'],
    ],
}

LEAVES.update({
    'masked_wall_intersection_left_': (0x72a97, 18),
    'masked_wall_intersection_right_': (0x72ab3, 14),
})
LEAF_CODE_SLICES.update({
    'masked_wall_intersection_left_': ('intersection_left_', 1, 0x13, 21),
    'masked_wall_intersection_right_': ('intersection_right_', 2, 0x10, 25),
})
LEAF_CONTEXT_SHA256.update({
    'intersection_left_': '6732f45146ae9b608936a360c062411db8c1789e7b428e1358f366c541dedfcd',
    'intersection_right_': '7afa959e5944e6a5aef93cacde4a7d39d2f914601dd3fab203970c5e363af92b',
})
LEAF_CONTEXT_FIXUPS.update({
    'intersection_left_': {3: ('_left_bound', False, 0), 9: ('_left_bound', False, 0)},
    'intersection_right_': {4: ('_right_bound', False, 0), 10: ('_right_bound', False, 0)},
})
intersection_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 3, 4, 9, False, [1, 2], [2, 1], 0, '_left_bound'],
        [1, 9, 4, 9, False, [1, 2], [2, 1], 0, '_left_bound'],
        [1, 25, 4, 9, False, [1, 2], [2, 2], 0, '_right_bound'],
        [1, 31, 4, 9, False, [1, 2], [2, 2], 0, '_right_bound'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys(('intersection_left_', 'intersection_right_'), intersection_records))

LEAVES.update({
    'masked_wall_clip_kind_': (0x72acd, 6),
    'masked_wall_clip_left_coverage_': (0x72b0f, 6),
    'masked_wall_clip_right_coverage_': (0x72b17, 6),
    'masked_wall_clip_clear_setup_': (0x72b23, 20),
    'masked_wall_clip_upper_delta_': (0x72b79, 13),
    'masked_wall_clip_lower_delta_': (0x72bae, 13),
})
LEAF_CODE_SLICES.update({
    'masked_wall_clip_kind_': ('clip_kind_', 0, 6, 7),
    'masked_wall_clip_left_coverage_': ('covers_scan_', 0, 6, 25),
    'masked_wall_clip_right_coverage_': ('covers_scan_', 8, 14, 25),
    'masked_wall_clip_clear_setup_': ('clip_clear_setup_', 1, 21, 23),
    'masked_wall_clip_upper_delta_': ('clip_profile_delta_', 0, 13, 14),
    'masked_wall_clip_lower_delta_': ('clip_profile_delta_', 0, 13, 14),
})
DATA_OFFSETS.update({'_occluder_kind': 0x1db5e0, '_profile_offset': 0x1da560})
LEAF_CONTEXT_SHA256.update({
    'clip_kind_': '050ac3936994044bacf96b30ab2492e7d5eb7f25cd453cab3c703a3dcd7f695b',
    'covers_scan_': '87f3482711931bc850a7cf0c7c14c95f6ea22350eb5f3833f3a30749c594e7a3',
    'clip_clear_setup_': '80c66792ee68a453ff2cff602dbed61e949056265b77e2d789e2540eac246768',
    'clip_profile_delta_': '4e1a504815baa42c1461e1b7b586a6497ad216969f24ba49d1d7bcae7ffe25b5',
})
LEAF_CONTEXT_FIXUPS.update({
    'clip_kind_': {2: ('_occluder_kind', False, 0)},
    'covers_scan_': {2: ('_left_bound', False, 0), 10: ('_right_bound', False, 0)},
    'clip_clear_setup_': {6: ('_lower_bound', False, 0)},
    'clip_profile_delta_': {3: ('_profile_offset', False, 0), 9: ('_left_bound', False, 0)},
})
masked_wall_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 2, 4, 9, False, [1, 2], [2, 1], 0, '_occluder_kind'],
        [1, 9, 4, 9, False, [1, 2], [2, 2], 0, '_left_bound'],
        [1, 17, 4, 9, False, [1, 2], [2, 3], 0, '_right_bound'],
        [1, 38, 4, 9, False, [1, 2], [2, 4], 0, '_lower_bound'],
        [1, 58, 4, 9, False, [1, 2], [2, 5], 0, '_profile_offset'],
        [1, 64, 4, 9, False, [1, 2], [2, 2], 0, '_left_bound'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'clip_kind_', 'covers_scan_', 'clip_clear_setup_', 'clip_profile_delta_',
), masked_wall_clip_records))


LEAVES.update({
    'masked_wall_portal_ceiling_': (0x727f0, 12),
    'masked_wall_portal_floor_': (0x72803, 8),
    'masked_wall_portal_next_sector_offset_': (0x727d9, 14),
    'masked_wall_portal_next_sector_address_': (0x727eb, 5),
    'masked_wall_portal_scan_sector_': (0x727a7, 8),
    'masked_wall_portal_scan_wall_': (0x727b8, 8),
    'masked_wall_portal_upper_loop_': (0x7283b, 49),
    'masked_wall_portal_lower_loop_': (0x72896, 44),
})
LEAF_CODE_SLICES.update({
    'masked_wall_portal_ceiling_': ('portal_ceiling_', 1, 13, 15),
    'masked_wall_portal_floor_': ('portal_floor_', 1, 9, 15),
    'masked_wall_portal_next_sector_offset_': ('portal_next_sector_', 1, 15, 22),
    'masked_wall_portal_next_sector_address_': ('portal_next_sector_', 15, 20, 22),
    'masked_wall_portal_scan_sector_': ('masked_scan_sector_', 0, 8, 9),
    'masked_wall_portal_scan_wall_': ('masked_scan_wall_', 0, 8, 9),
    'masked_wall_portal_upper_loop_': ('merge_portal_upper_', 3, 52, 56),
    'masked_wall_portal_lower_loop_': ('merge_portal_lower_', 2, 46, 49),
})
DATA_OFFSETS.update({
    '_sectors': 0x27c3a0,
    '_scan_sector': 0x1dbde0,
    '_portal_upper_sample': 0x1a3e60,
    '_portal_upper_read': 0x19aa60,
    '_portal_upper_write': 0x19aa60,
    '_portal_lower_sample': 0x19f360,
    '_portal_lower_read': 0x1a63e0,
    '_portal_lower_write': 0x1a63e0,
})
LEAF_CONTEXT_SHA256.update({
    'portal_ceiling_': '51009bfba1c645cebf47aaa6d9a2a659bb8f2d41ecf74acb4f4e6c757ad0789f',
    'portal_floor_': '6779c3b1ca8cc0b60d2df3c735870ad4c8aa4abb214db97e46fc5c737c47b2f2',
    'portal_next_sector_': '44a4611d1a90af63e961f7c5d6647a4f359b73d1c8ade509e8fed9969d43d1a6',
    'masked_scan_sector_': 'd2efbb36da2b2c0510d061fa8f1edd89a33403ccb580c75e3eb1836085faa6aa',
    'masked_scan_wall_': 'fdc28ea4c77855eee78e56a5e9f8c61bd15f6ff1064e421fb1258401eb4a885b',
    'merge_portal_upper_': '8af2883f5c7f28d0af7689388d2496414cf58ea44cb428aa83013aff7734d228',
    'merge_portal_lower_': 'ea7e2c8138468cd68c7a9c1102badc0ed78c55c4431cf88ee1a816e11377ef62',
})
LEAF_CONTEXT_FIXUPS.update({
    'portal_next_sector_': {16: ('_sectors', False, 0)},
    'masked_scan_sector_': {4: ('_scan_sector', False, 0)},
    'masked_scan_wall_': {4: ('_scan_wall', False, 0)},
    'merge_portal_upper_': {6: ('_left_bound', False, 0), 18: ('_portal_upper_sample', False, 0), 25: ('_portal_upper_read', False, 0), 34: ('_portal_upper_write', False, 0), 46: ('_right_bound', False, 0)},
    'merge_portal_lower_': {4: ('_left_bound', False, 0), 16: ('_portal_lower_sample', False, 0), 23: ('_portal_lower_read', False, 0), 32: ('_portal_lower_write', False, 0), 40: ('_right_bound', False, 0)},
})
masked_wall_portal_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 46, 4, 9, False, [1, 2], [2, 1], 0, '_sectors'],
        [1, 56, 4, 9, False, [1, 2], [2, 2], 0, '_scan_sector'],
        [1, 65, 4, 9, False, [1, 2], [2, 3], 0, '_scan_wall'],
        [1, 76, 4, 9, False, [1, 2], [2, 4], 0, '_left_bound'],
        [1, 88, 4, 9, False, [1, 2], [2, 5], 0, '_portal_upper_sample'],
        [1, 95, 4, 9, False, [1, 2], [2, 6], 0, '_portal_upper_read'],
        [1, 104, 4, 9, False, [1, 2], [2, 7], 0, '_portal_upper_write'],
        [1, 116, 4, 9, False, [1, 2], [2, 8], 0, '_right_bound'],
        [1, 130, 4, 9, False, [1, 2], [2, 4], 0, '_left_bound'],
        [1, 142, 4, 9, False, [1, 2], [2, 9], 0, '_portal_lower_sample'],
        [1, 149, 4, 9, False, [1, 2], [2, 10], 0, '_portal_lower_read'],
        [1, 158, 4, 9, False, [1, 2], [2, 11], 0, '_portal_lower_write'],
        [1, 166, 4, 9, False, [1, 2], [2, 8], 0, '_right_bound'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'portal_ceiling_',
    'portal_floor_',
    'portal_next_sector_',
    'masked_scan_sector_',
    'masked_scan_wall_',
    'merge_portal_upper_',
    'merge_portal_lower_',
), masked_wall_portal_records))


LEAVES.update({
    'masked_wall_raster_picking_': (0x72c39, 43),
    'masked_wall_raster_flag_': (0x72c64, 7),
    'masked_wall_raster_flag_recheck_': (0x72c96, 2),
    'masked_wall_raster_opaque_texture_': (0x72c6d, 5),
    'masked_wall_raster_opaque_clip_buffers_': (0x72c72, 10),
    'masked_wall_raster_opaque_depth_and_bounds_': (0x72c7c, 19),
    'masked_wall_raster_opaque_call_': (0x72c8f, 5),
    'masked_wall_raster_translucent_': (0x72c9a, 40),
})
LEAF_CODE_SLICES.update({
    'masked_wall_raster_picking_': ('record_wall_pick_', 1, 44, 46),
    'masked_wall_raster_flag_': ('draw_raster_', 0, 7, 9),
    'masked_wall_raster_flag_recheck_': ('draw_raster_', 5, 7, 9),
    'masked_wall_raster_opaque_texture_': ('draw_opaque_', 5, 10, 50),
    'masked_wall_raster_opaque_clip_buffers_': ('draw_opaque_', 29, 39, 50),
    'masked_wall_raster_opaque_depth_and_bounds_': ('draw_opaque_', 10, 29, 50),
    'masked_wall_raster_opaque_call_': ('draw_opaque_', 39, 44, 50),
    'masked_wall_raster_translucent_': ('draw_transparency_', 5, 45, 47),
})
DATA_OFFSETS.update({
    '_pick_sector': 0x289124,
    '_pick_wall': 0x289128,
    '_pick_type': 0x289122,
    '_pick_state': 0x28912a,
    '_orientation_high': 0x286a85,
    '_upper_clip': 0x19aa60,
    '_lower_clip': 0x1a63e0,
    '_wall_texture': 0x199150,
    '_wall_depth': 0x1a18e0,
})
FUNCTION_ADDRESSES.update({
    'maskwallscan_': 0x49190,
    'transmaskwallscan_': 0x49dd1,
    'settransreverse_': 0x74450,
    'settransnormal_': 0x743d0,
})
LEAF_CONTEXT_SHA256.update({
    'record_wall_pick_': '3eaeacf426c27deaad8b6988568502e8633ba354cc62d4a510ccfc71c09f402b',
    'draw_transparency_': '7265510cc5882e6040d1eb82fd380235a1dd5fabdac9c7a9b1a733888494e312',
    'draw_raster_': '41b60831c07d6f0406d77eac7005c30847503a6ef086235ed29ee9d5bdf3d55e',
    'draw_opaque_': '29bbcccc42c6629f1c9ab65660171f24a4d9b12c09b5f14ce7a7b4e5860838a3',
})
LEAF_CONTEXT_FIXUPS.update({
    'record_wall_pick_': {
        0x3: ('_pick_sector', False, 0),
        0xb: ('_scan_wall', False, 0),
        0x16: ('_pick_wall', False, 0),
        0x22: ('_pick_type', False, 0),
        0x28: ('_pick_state', False, 0),
    },
    'draw_transparency_': {
        0x7: ('_orientation_high', False, 0),
        0xf: ('settransreverse_', True, 0),
        0x16: ('settransnormal_', True, 0),
        0x1d: ('_right_bound', False, 0),
        0x24: ('_left_bound', False, 0),
        0x29: ('transmaskwallscan_', True, 0),
    },
    'draw_raster_': {
        0x1: ('_orientation', False, 0),
    },
    'draw_opaque_': {
        0x6: ('_wall_texture', False, 0),
        0xb: ('_wall_depth', False, 0),
        0x12: ('_right_bound', False, 0),
        0x19: ('_left_bound', False, 0),
        0x1e: ('_lower_clip', False, 0),
        0x23: ('_upper_clip', False, 0),
        0x28: ('maskwallscan_', True, 0),
    },
})
masked_wall_raster_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 3, 4, 9, False, [1, 2], [2, 1], 0, '_pick_sector'],
        [1, 11, 4, 9, False, [1, 2], [2, 2], 0, '_scan_wall'],
        [1, 22, 4, 9, False, [1, 2], [2, 3], 0, '_pick_wall'],
        [1, 34, 4, 9, False, [1, 2], [2, 4], 0, '_pick_type'],
        [1, 40, 4, 9, False, [1, 2], [2, 5], 0, '_pick_state'],
        [1, 53, 4, 9, False, [1, 2], [2, 6], 0, '_orientation_high'],
        [1, 61, 4, 9, True, [1, 2], [2, 7], 0, 'settransreverse_'],
        [1, 68, 4, 9, True, [1, 2], [2, 8], 0, 'settransnormal_'],
        [1, 75, 4, 9, False, [1, 2], [2, 9], 0, '_right_bound'],
        [1, 82, 4, 9, False, [1, 2], [2, 10], 0, '_left_bound'],
        [1, 87, 4, 9, True, [1, 2], [2, 11], 0, 'transmaskwallscan_'],
        [1, 94, 4, 9, False, [1, 2], [2, 12], 0, '_orientation'],
        [1, 108, 4, 9, False, [1, 2], [2, 13], 0, '_wall_texture'],
        [1, 113, 4, 9, False, [1, 2], [2, 14], 0, '_wall_depth'],
        [1, 120, 4, 9, False, [1, 2], [2, 9], 0, '_right_bound'],
        [1, 127, 4, 9, False, [1, 2], [2, 10], 0, '_left_bound'],
        [1, 132, 4, 9, False, [1, 2], [2, 15], 0, '_lower_clip'],
        [1, 137, 4, 9, False, [1, 2], [2, 16], 0, '_upper_clip'],
        [1, 142, 4, 9, True, [1, 2], [2, 17], 0, 'maskwallscan_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'record_wall_pick_',
    'draw_transparency_',
    'draw_raster_',
    'draw_opaque_',
), masked_wall_raster_records))


LEAVES.update({
    'masked_wall_scale_visibility_base_': (0x72937, 5),
    'masked_wall_scale_visibility_init_': (0x7293c, 5),
    'masked_wall_scale_visibility_sample_': (0x72945, 5),
    'masked_wall_scale_visibility_bias_': (0x7294c, 8),
    'masked_wall_scale_visibility_load_': (0x72954, 5),
    'masked_wall_scale_visibility_store_': (0x7295f, 5),
    'masked_wall_scale_exponent_': (0x7296e, 56),
    'masked_wall_scale_inverted_exponent_': (0x729a6, 20),
    'masked_wall_scale_repeat_': (0x729ba, 15),
    'masked_wall_scale_yscale_': (0x729c9, 16),
    'masked_wall_scale_ceiling_product_': (0x729de, 16),
    'masked_wall_scale_floor_product_': (0x729f4, 16),
})
LEAF_CODE_SLICES.update({
    'masked_wall_scale_visibility_base_': ('masked_visibility_base_', 0, 5, 5),
    'masked_wall_scale_visibility_init_': ('wall_visibility_store_', 0, 5, 6),
    'masked_wall_scale_visibility_sample_': ('wall_visibility_sample_', 1, 6, 16),
    'masked_wall_scale_visibility_bias_': ('wall_visibility_bias_', 1, 9, 11),
    'masked_wall_scale_visibility_load_': ('wall_visibility_value_', 0, 5, 6),
    'masked_wall_scale_visibility_store_': ('wall_visibility_store_', 0, 5, 6),
    'masked_wall_scale_exponent_': ('scale_tile_', 1, 57, 59),
    'masked_wall_scale_inverted_exponent_': ('invert_shift_', 1, 21, 23),
    'masked_wall_scale_repeat_': ('compute_vertical_scale_', 1, 16, 45),
    'masked_wall_scale_yscale_': ('compute_vertical_scale_', 19, 35, 45),
    'masked_wall_scale_ceiling_product_': ('masked_ceiling_product_', 1, 17, 19),
    'masked_wall_scale_floor_product_': ('masked_floor_product_', 1, 17, 19),
})
DATA_OFFSETS.update({
    '_picture': 0x289144,
    '_wall_shift': 0x289146,
    '_picture_size': 0x1e5fe0,
    '_tile_height': 0x1f4020,
    '_masked_view_z': 0x286ad8,
    '_base_visibility': 0x286a9c,
    '_wall_visibility': 0x286ab8,
})
LEAF_CONTEXT_SHA256.update({
    'scale_tile_': '50621f6e02f61136093856ece1c21e4fd81971709c005822a3710bbe9e2e699e',
    'masked_ceiling_product_': 'a833fd0d2db8d3b7e9b0ad896f90a2e58f1bb36ce5e2fb3e4f23f0d72ba28b50',
    'masked_floor_product_': 'a152d93724e7eb7de112fc32b4f080dabb4b0be5f1e39ed3d3276068e6ab079a',
    'masked_visibility_base_': '099b9f350b9a35fae15a8e9f256c8262744def93dd9d9ba8ab6e51c26cc39a8e',
    'wall_visibility_store_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'invert_shift_': '9f2100d28a4f78367a521e56df8a03339033f2dbd644652545c123b5e0114268',
    'compute_vertical_scale_': '707bffe9b58e2711aabc16faa205f2d76b7181a48ab79fdd714eb46f79ca1557',
    'wall_visibility_sample_': '615bad6215c1ba6b7a6e2ee98341ccdc7d39cd95a8daf4e2d5e9526bfa08e8ef',
    'wall_visibility_bias_': '8ac0d7732d1d7fc120d83a58d58414595c9677702be2fb4cf50927c4051ae54e',
    'wall_visibility_value_': '76811197299fd7215ff45276752d25eaa8889353ee70ada1fd839c8a55d34ffc',
})
LEAF_CONTEXT_FIXUPS.update({
    'scale_tile_': {
        0x4: ('_picture', False, 0),
        0xc: ('_picture_size', False, 0),
        0x16: ('_wall_shift', False, 0),
        0x1e: ('_tile_height', False, 0),
        0x25: ('_wall_shift', False, 0),
        0x2c: ('_pow2long', False, 0),
        0x35: ('_wall_shift', False, 0),
    },
    'masked_ceiling_product_': {
        0x2: ('_masked_view_z', False, 0),
        0x8: ('_masked_yscale', False, 0),
    },
    'masked_floor_product_': {
        0x2: ('_masked_view_z', False, 0),
        0x8: ('_masked_yscale', False, 0),
    },
    'masked_visibility_base_': {
        0x1: ('_base_visibility', False, 0),
    },
    'wall_visibility_store_': {
        0x1: ('_wall_visibility', False, 0),
    },
    'invert_shift_': {
        0x9: ('_wall_shift', False, 0),
        0x11: ('_wall_shift', False, 0),
    },
    'compute_vertical_scale_': {
        0x4: ('_wall_shift', False, 0),
        0x17: ('_orientation', False, 0),
        0x1c: ('_masked_yscale', False, 0),
    },
    'wall_visibility_value_': {
        0x1: ('_wall_visibility', False, 0),
    },
})
masked_wall_scale_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 4, 4, 9, False, [1, 2], [2, 1], 0, '_picture'],
        [1, 12, 4, 9, False, [1, 2], [2, 2], 0, '_picture_size'],
        [1, 22, 4, 9, False, [1, 2], [2, 3], 0, '_wall_shift'],
        [1, 30, 4, 9, False, [1, 2], [2, 4], 0, '_tile_height'],
        [1, 37, 4, 9, False, [1, 2], [2, 3], 0, '_wall_shift'],
        [1, 44, 4, 9, False, [1, 2], [2, 5], 0, '_pow2long'],
        [1, 53, 4, 9, False, [1, 2], [2, 3], 0, '_wall_shift'],
        [1, 61, 4, 9, False, [1, 2], [2, 6], 0, '_masked_view_z'],
        [1, 67, 4, 9, False, [1, 2], [2, 7], 0, '_masked_yscale'],
        [1, 80, 4, 9, False, [1, 2], [2, 6], 0, '_masked_view_z'],
        [1, 86, 4, 9, False, [1, 2], [2, 7], 0, '_masked_yscale'],
        [1, 98, 4, 9, False, [1, 2], [2, 8], 0, '_base_visibility'],
        [1, 103, 4, 9, False, [1, 2], [2, 9], 0, '_wall_visibility'],
        [1, 117, 4, 9, False, [1, 2], [2, 3], 0, '_wall_shift'],
        [1, 125, 4, 9, False, [1, 2], [2, 3], 0, '_wall_shift'],
        [1, 135, 4, 9, False, [1, 2], [2, 3], 0, '_wall_shift'],
        [1, 154, 4, 9, False, [1, 2], [2, 10], 0, '_orientation'],
        [1, 159, 4, 9, False, [1, 2], [2, 7], 0, '_masked_yscale'],
        [1, 204, 4, 9, False, [1, 2], [2, 9], 0, '_wall_visibility'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'scale_tile_',
    'masked_ceiling_product_',
    'masked_floor_product_',
    'masked_visibility_base_',
    'wall_visibility_store_',
    'invert_shift_',
    'compute_vertical_scale_',
    'wall_visibility_sample_',
    'wall_visibility_bias_',
    'wall_visibility_value_',
), masked_wall_scale_records))


LEAVES.update({
    'masked_wall_service_sector_scale_': (0x727b3, 5),
    'masked_wall_service_sector_sum_': (0x727c0, 2),
    'masked_wall_service_sector_base_': (0x727c2, 8),
    'masked_wall_service_wall_scale_': (0x727ca, 3),
    'masked_wall_service_address_finish_': (0x727cd, 8),
    'masked_wall_service_upper_front_regs_': (0x7281b, 4),
    'masked_wall_service_upper_front_buffer_': (0x7281f, 5),
    'masked_wall_service_upper_front_call_': (0x72824, 5),
    'masked_wall_service_upper_back_': (0x72829, 18),
    'masked_wall_service_lower_front_mode_': (0x7286c, 5),
    'masked_wall_service_lower_front_regs_': (0x72875, 7),
    'masked_wall_service_lower_front_call_': (0x7287c, 5),
    'masked_wall_service_lower_back_regs_': (0x72881, 16),
    'masked_wall_service_lower_back_call_': (0x72891, 5),
    'masked_wall_service_prepwall_': (0x728c2, 9),
    'masked_wall_service_intersection_offsets_': (0x72aa9, 10),
    'masked_wall_service_allocate_frame_': (0x72799, 3),
    'masked_wall_service_start_occlusion_': (0x72a47, 10),
    'masked_wall_service_advance_slot_': (0x72be1, 4),
    'masked_wall_service_check_slot_': (0x72be5, 11),
    'masked_wall_service_release_frame_': (0x72cc2, 3),
})
LEAF_CODE_SLICES.update({
    'masked_wall_service_sector_scale_': ('portal_addresses_', 1, 6, 29),
    'masked_wall_service_sector_sum_': ('portal_addresses_', 6, 8, 29),
    'masked_wall_service_sector_base_': ('portal_addresses_', 11, 19, 29),
    'masked_wall_service_wall_scale_': ('portal_addresses_', 8, 11, 29),
    'masked_wall_service_address_finish_': ('portal_addresses_', 19, 27, 29),
    'masked_wall_service_upper_front_regs_': ('project_front_upper_', 9, 13, 23),
    'masked_wall_service_upper_front_buffer_': ('project_front_upper_', 4, 9, 23),
    'masked_wall_service_upper_front_call_': ('project_front_upper_', 13, 18, 23),
    'masked_wall_service_upper_back_': ('project_back_upper_', 4, 22, 27),
    'masked_wall_service_lower_front_mode_': ('project_front_lower_', 4, 9, 18),
    'masked_wall_service_lower_front_regs_': ('project_front_lower_', 9, 16, 18),
    'masked_wall_service_lower_front_call_': ('project_front_upper_', 13, 18, 23),
    'masked_wall_service_lower_back_regs_': ('project_back_lower_', 4, 20, 22),
    'masked_wall_service_lower_back_call_': ('project_back_upper_', 17, 22, 27),
    'masked_wall_service_prepwall_': ('portal_prep_', 4, 13, 18),
    'masked_wall_service_intersection_offsets_': ('interval_offsets_', 2, 12, 15),
    'masked_wall_service_allocate_frame_': ('run_occlusion_', 2, 5, 42),
    'masked_wall_service_start_occlusion_': ('run_occlusion_', 7, 17, 42),
    'masked_wall_service_advance_slot_': ('run_occlusion_', 30, 34, 42),
    'masked_wall_service_check_slot_': ('run_occlusion_', 17, 28, 42),
    'masked_wall_service_release_frame_': ('run_occlusion_', 36, 39, 42),
})
DATA_OFFSETS.update({
    '_walls': 0x2310a0,
    '_occluder_count': 0x140b1,
    '_upper_sample': 0x1a3e60,
    '_lower_sample': 0x19f360,
})
FUNCTION_ADDRESSES['prepwall_'] = 0x4751e
LEAF_CONTEXT_SHA256.update({
    'portal_prep_': '4bb08574f783bc6f3d712b9d19e5e84ac69be297f01e7ae65d488e4b56eefc6a',
    'project_front_upper_': '931e8f4b44e69af6d5c37ee87a9dc5cc7977ed1e55b6a07be66a197667c92fbc',
    'project_back_upper_': '0fe1df487d4b4eb57ee88bfa7a4b3d0abf089c4af8a128cd44d8630eecd13107',
    'project_front_lower_': '19b2aa94c3145831dc0af9793a51621f9283adbd7057a88cf66127b85c3ccfcf',
    'project_back_lower_': '9a4bd4205e1d6bbb46f7b6d7198fa17cde93c32443b4bc37a2933febde390a3c',
    'portal_addresses_': '2743559aa4044c94fdf674e31c27c96927138271bf3dd7f9c1ef684fe2834019',
    'interval_offsets_': 'f6da87d4d9db5996521d3370bf8dc15e7931cc5f7050a20b03157fdc1104cb14',
    'run_occlusion_': '8e9b8777c0941e9cc1aae4ce67d5260a677d23ff6c1bb82cce1f075261025f63',
})
LEAF_CONTEXT_FIXUPS.update({
    'portal_prep_': {
        0x9: ('prepwall_', True, 0),
    },
    'project_front_upper_': {
        0x5: ('_upper_clip', False, 0),
        0xe: ('wallmost_', True, 0),
    },
    'project_back_upper_': {
        0x5: ('_upper_sample', False, 0),
        0x12: ('wallmost_', True, 0),
    },
    'project_front_lower_': {
        0xa: ('_lower_clip', False, 0),
    },
    'project_back_lower_': {
        0xa: ('_lower_sample', False, 0),
    },
    'portal_addresses_': {
        0xc: ('_sectors', False, 0),
        0x17: ('_walls', False, 0),
    },
    'run_occlusion_': {
        0x8: ('_occluder_count', False, 0),
    },
})
masked_wall_service_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 9, 4, 9, True, [1, 2], [2, 1], 0, 'prepwall_'],
        [1, 23, 4, 9, False, [1, 2], [2, 2], 0, '_upper_clip'],
        [1, 32, 4, 9, True, [1, 2], [2, 3], 0, 'wallmost_'],
        [1, 46, 4, 9, False, [1, 2], [2, 4], 0, '_upper_sample'],
        [1, 59, 4, 9, True, [1, 2], [2, 3], 0, 'wallmost_'],
        [1, 78, 4, 9, False, [1, 2], [2, 5], 0, '_lower_clip'],
        [1, 96, 4, 9, False, [1, 2], [2, 6], 0, '_lower_sample'],
        [1, 120, 4, 9, False, [1, 2], [2, 7], 0, '_sectors'],
        [1, 131, 4, 9, False, [1, 2], [2, 8], 0, '_walls'],
        [1, 160, 4, 9, False, [1, 2], [2, 9], 0, '_occluder_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'portal_prep_',
    'project_front_upper_',
    'project_back_upper_',
    'project_front_lower_',
    'project_back_lower_',
    'portal_addresses_',
    'interval_offsets_',
    'run_occlusion_',
), masked_wall_service_records))


LEAVES.update({
    'masked_wall_dispatch_mask_slot_': (0x7279c, 3),
    'masked_wall_dispatch_scan_lookup_': (0x7279f, 8),
    'masked_wall_dispatch_wallfront_current_': (0x72a86, 2),
    'masked_wall_dispatch_wallfront_other_': (0x72a88, 2),
    'masked_wall_dispatch_wallfront_test_': (0x72a8a, 7),
    'masked_wall_dispatch_load_mode_slot_': (0x72ac9, 4),
    'masked_wall_dispatch_zero_compare_': (0x72ad3, 5),
    'masked_wall_dispatch_profile_offsets_': (0x72ada, 9),
    'masked_wall_dispatch_upper_compare_': (0x72ae3, 3),
    'masked_wall_dispatch_lower_compare_': (0x72aec, 3),
    'masked_wall_dispatch_zero_test_': (0x72afa, 2),
    'masked_wall_dispatch_intersection_order_': (0x72b02, 2),
    'masked_wall_dispatch_current_offset_': (0x72b0a, 5),
    'masked_wall_dispatch_save_sector_': (0x727af, 4),
    'masked_wall_dispatch_save_front_': (0x727d5, 4),
    'masked_wall_dispatch_restore_front_': (0x727e7, 4),
    'masked_wall_dispatch_save_ceiling_': (0x727fc, 7),
    'masked_wall_dispatch_upper_sector_': (0x72813, 4),
    'masked_wall_dispatch_save_floor_': (0x72817, 4),
    'masked_wall_dispatch_lower_sector_': (0x72871, 4),
    'masked_wall_dispatch_visibility_sector_': (0x72941, 4),
    'masked_wall_dispatch_ceiling_z_': (0x729db, 3),
    'masked_wall_dispatch_floor_z_': (0x729f0, 4),
    'masked_wall_dispatch_pick_sector_': (0x72c35, 4),
})
LEAF_CODE_SLICES.update({
    'masked_wall_dispatch_mask_slot_': ('masked_scan_ax_', 0, 3, 4),
    'masked_wall_dispatch_scan_lookup_': ('masked_scan_lookup_', 0, 8, 9),
    'masked_wall_dispatch_wallfront_current_': ('reject_not_in_front_', 4, 6, 24),
    'masked_wall_dispatch_wallfront_other_': ('reject_not_in_front_', 2, 4, 24),
    'masked_wall_dispatch_wallfront_test_': ('reject_not_in_front_', 6, 13, 24),
    'masked_wall_dispatch_load_mode_slot_': ('load_clip_kind_', 10, 14, 25),
    'masked_wall_dispatch_zero_compare_': ('skip_profile_', 1, 6, 16),
    'masked_wall_dispatch_profile_offsets_': ('profile_offsets_', 11, 20, 26),
    'masked_wall_dispatch_upper_compare_': ('is_upper_profile_', 0, 3, 8),
    'masked_wall_dispatch_lower_compare_': ('is_lower_profile_', 0, 3, 12),
    'masked_wall_dispatch_zero_test_': ('is_zero_profile_', 0, 2, 4),
    'masked_wall_dispatch_intersection_order_': ('intersection_nonempty_', 0, 2, 7),
    'masked_wall_dispatch_current_offset_': ('current_scan_bytes_', 0, 5, 6),
    'masked_wall_dispatch_save_sector_': ('portal_frame_init_', 6, 10, 19),
    'masked_wall_dispatch_save_front_': ('portal_frame_init_', 10, 14, 19),
    'masked_wall_dispatch_restore_front_': ('frame_front_ebx_', 10, 14, 19),
    'masked_wall_dispatch_save_ceiling_': ('frame_height_ceiling_', 10, 17, 22),
    'masked_wall_dispatch_upper_sector_': ('frame_sector_ebx_', 10, 14, 19),
    'masked_wall_dispatch_save_floor_': ('frame_height_floor_', 6, 10, 15),
    'masked_wall_dispatch_lower_sector_': ('frame_sector_ebx_', 10, 14, 19),
    'masked_wall_dispatch_visibility_sector_': ('frame_front_eax_', 10, 14, 19),
    'masked_wall_dispatch_ceiling_z_': ('frame_load_ceiling_', 9, 12, 17),
    'masked_wall_dispatch_floor_z_': ('frame_load_floor_', 10, 14, 19),
    'masked_wall_dispatch_pick_sector_': ('frame_sector_eax_', 10, 14, 19),
})
LEAF_CONTEXT_SHA256.update({
    'reject_not_in_front_': '672277c816316a9813266144710842ecaacb90bfb2cf1073533ff652d0a29c19',
    'current_scan_bytes_': '63ddb9a3ffbe505f0fc41007681a68d14974ec823c5fa5def9892a64d44d36b9',
    'skip_profile_': '4ce8eac704a396cb5f870e789ea21d54e3772da45c908acd0d99ba3dea113039',
    'is_upper_profile_': '5b0edefe921ab56a55ac72745bc8c3c004afd9ffbe5da49c4dce03190a17f37d',
    'is_lower_profile_': 'fc4525174137bc89205ac5f9566720ac40bb99cc784281b95b4bec3ce51f2f32',
    'is_zero_profile_': 'e18b2924544472f7385c9d2cb4fa54f22dd3572d725426e8c58c0265aee958b0',
    'intersection_nonempty_': '57675dc170cab6903a1e6a67040a45c4edd3bf141c6ce797f399cbb22f516a8c',
    'load_clip_kind_': '802a1be9e7f0e17905197d734660eec2bb25699212d8ee792241e0bb7b0bf376',
    'profile_offsets_': '46b855434f31004eaadf70ac46ab19b81f5e16c1fd34b1783b57f016f7a03c6e',
    'masked_scan_ax_': 'd2dc17c390edcb0e55e55f2fc9583f7bc78fbfff7a9305136793d9d6d76d1e8f',
    'masked_scan_lookup_': 'd7756979507a4325f397f430572e7d477c1ad07573df747d824aa5f2b7a9d26e',
    'portal_frame_init_': '3ecdd9472ce2f3489f2d9a2a6c8a78948a039d401bd09c6bb1667814ec65f2cb',
    'frame_front_ebx_': '94c0f3a25316ce052f969c053799655ff663f381061837cfd6549fee591eb1ba',
    'frame_front_eax_': '7db484c879d1ef3b7b2d41134ca8722f1b260163c484431033a56d967847792e',
    'frame_sector_ebx_': 'f2fb0c72d3bb9bf554e54bc4b676eff3ac1af9ba15f249a2912e728c41d08e38',
    'frame_sector_eax_': 'fc4badff0ed6ab24ffcfe316b5ad8b679790c3e1e9e12ed932b73b2ffae87c5c',
    'frame_height_ceiling_': '95a12dbcb5571ffdb428b2764031d7a030de53819b650e717b6948b5c114e029',
    'frame_height_floor_': '39e8cd2c23241c685af74c4444f004d74cbf8d201d680e145c6039e58444e3a6',
    'frame_load_ceiling_': '460138cdcc9fd025fb1c42028a7a7b898c3c8421f706611ea4788ee81458cade',
    'frame_load_floor_': '132505bdbb4a1b562ade199ba8b2664880e78a218670b7baeb7a0581b03d61e7',
})
LEAF_CONTEXT_FIXUPS.update({
    'reject_not_in_front_': {7: ('wallfront_', True, 0)},
    'load_clip_kind_': {16: ('_occluder_kind', False, 0)},
    'masked_scan_lookup_': {4: ('_maskwall', False, 0)},
})
masked_wall_dispatch_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 7, 4, 9, True, [1, 2], [2, 1], 0, 'wallfront_'],
        [1, 93, 4, 9, False, [1, 2], [2, 2], 0, '_occluder_kind'],
        [1, 136, 4, 9, False, [1, 2], [2, 3], 0, '_maskwall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'reject_not_in_front_',
    'current_scan_bytes_',
    'skip_profile_',
    'is_upper_profile_',
    'is_lower_profile_',
    'is_zero_profile_',
    'intersection_nonempty_',
    'load_clip_kind_',
    'profile_offsets_',
    'masked_scan_ax_',
    'masked_scan_lookup_',
    'portal_frame_init_',
    'frame_front_ebx_',
    'frame_front_eax_',
    'frame_sector_ebx_',
    'frame_sector_eax_',
    'frame_height_ceiling_',
    'frame_height_floor_',
    'frame_load_ceiling_',
    'frame_load_floor_',
), masked_wall_dispatch_records))


LEAVES.update({
    'masked_wall_tail_animate_': (0x72914, 26),
    'masked_wall_tail_short_count_': (0x72b37, 3),
    'masked_wall_tail_odd_byte_': (0x72b3c, 3),
    'masked_wall_tail_word_count_': (0x72b42, 2),
    'masked_wall_tail_after_byte_': (0x72b52, 1),
    'masked_wall_tail_after_word_': (0x72b5d, 3),
    'masked_wall_tail_split_count_': (0x72b60, 5),
    'masked_wall_tail_tail_word_': (0x72b67, 3),
    'masked_wall_tail_tail_byte_': (0x72b6e, 3),
})
LEAF_CODE_SLICES.update({
    'masked_wall_tail_animate_': ('animate_wall_tile_', 2, 28, 31),
    'masked_wall_tail_short_count_': ('short_clear_', 0, 3, 8),
    'masked_wall_tail_odd_byte_': ('odd_short_clear_', 0, 3, 12),
    'masked_wall_tail_word_count_': ('half_clear_', 0, 2, 3),
    'masked_wall_tail_after_byte_': ('less_byte_', 0, 1, 2),
    'masked_wall_tail_after_word_': ('less_word_', 0, 3, 4),
    'masked_wall_tail_split_count_': ('remaining_lengths_', 1, 6, 8),
    'masked_wall_tail_tail_word_': ('has_tail_word_', 0, 3, 5),
    'masked_wall_tail_tail_byte_': ('has_tail_byte_', 0, 3, 5),
})
LEAF_CONTEXT_SHA256.update({
    'animate_wall_tile_': '1edd217e09e0c4b09f1c0b744bb0483057a74f73da508d2b7f13f58e561cd096',
    'short_clear_': 'b4a2b65dbece25d902700bd67f92d26f329707b7997ca5d4a9fb01d1123ec6ed',
    'odd_short_clear_': 'dc93a292457de2f9798e4f26f0de5f1385d009817c9ef7e81d6b668e8da1be6f',
    'half_clear_': '9d51bdbe25ae5ac791759cc55bc76d8b14a810cd87f24fa15cfff79bd1817f61',
    'less_byte_': '868421533a8403e00d45b9d3f858ff7ed76268f56184a07ff6264f0059765328',
    'less_word_': 'fdb7fb46a02bf6c1064a3656be3b090f60a1d45eebc709c47021a6340015f613',
    'remaining_lengths_': 'dc70a2272ecaa5e9e9091db92cd8b7a50273088072ecde9f43e43d66cdbc4d50',
    'has_tail_word_': 'dd091e13423c92c5cff26993a1a79e9e19a65b74c4fd65f5361f7df6381722e1',
    'has_tail_byte_': 'ec234ffbe38f0418fd76a219393390a4484d7dcc64c7f98c8c02d75577b6da84',
})
LEAF_CONTEXT_FIXUPS.update({
    'animate_wall_tile_': {6: ('_scan_wall', False, 0), 17: ('animateoffs_', True, 0), 24: ('_picture', False, 0)},
})
masked_wall_tail_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 6, 4, 9, False, [1, 2], [2, 1], 0, '_scan_wall'],
        [1, 17, 4, 9, True, [1, 2], [2, 2], 0, 'animateoffs_'],
        [1, 24, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'animate_wall_tile_',
    'short_clear_',
    'odd_short_clear_',
    'half_clear_',
    'less_byte_',
    'less_word_',
    'remaining_lengths_',
    'has_tail_word_',
    'has_tail_byte_',
), masked_wall_tail_records))


LEAVES.update({
    'drawsprite_entry_frame_': (0x72cd0, 6),
    'drawsprite_entry_sprite_address_': (0x72cd6, 12),
    'drawsprite_entry_restore_index_': (0x72ce2, 2),
    'drawsprite_entry_save_sprite_': (0x72ce4, 4),
    'drawsprite_entry_projected_inputs_': (0x72ce8, 18),
})
LEAF_CODE_SLICES.update({
    'drawsprite_entry_frame_': ('stage_sprite_entry_', 3, 9, 57),
    'drawsprite_entry_sprite_address_': ('stage_sprite_entry_', 11, 23, 57),
    'drawsprite_entry_restore_index_': ('stage_sprite_entry_', 27, 29, 57),
    'drawsprite_entry_save_sprite_': ('stage_sprite_entry_', 23, 27, 57),
    'drawsprite_entry_projected_inputs_': ('stage_sprite_entry_', 29, 47, 57),
})
DATA_OFFSETS.update({
    '_projected_sprites': 0x2710a0,
    '_sprite_screen_x': 0x19c6e0,
    '_sprite_depth': 0x19d6e0,
})
LEAF_CONTEXT_SHA256.update({
    'stage_sprite_entry_': '1fe64747086ea67b419f0d535a551f59a9827d530add20ddee3ab878bb36480c',
})
LEAF_CONTEXT_FIXUPS.update({
    'stage_sprite_entry_': {17: ('_projected_sprites', False, 0), 32: ('_sprite_screen_x', False, 0), 39: ('_sprite_depth', False, 0)},
})
drawsprite_entry_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 17, 4, 9, False, [1, 2], [2, 1], 0, '_projected_sprites'],
        [1, 32, 4, 9, False, [1, 2], [2, 2], 0, '_sprite_screen_x'],
        [1, 39, 4, 9, False, [1, 2], [2, 3], 0, '_sprite_depth'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'stage_sprite_entry_',
), drawsprite_entry_records))


LEAVES.update({
    'drawsprite_material_sample_tile_': (0x72cfa, 8),
    'drawsprite_material_save_inputs_': (0x72d02, 14),
    'drawsprite_material_owner_sprite_': (0x72d10, 4),
    'drawsprite_material_signed_tile_': (0x72d14, 8),
    'drawsprite_material_sample_owner_': (0x72d1c, 4),
    'drawsprite_material_animation_flags_': (0x72d20, 7),
    'drawsprite_material_save_owner_and_test_': (0x72d27, 10),
    'drawsprite_material_animate_': (0x72d33, 23),
    'drawsprite_material_width_': (0x72d4a, 18),
    'drawsprite_material_height_': (0x72d62, 8),
    'drawsprite_material_owner_': (0x72d70, 9),
    'drawsprite_material_x_repeat_': (0x72d7f, 8),
    'drawsprite_material_y_repeat_': (0x72d8d, 4),
    'drawsprite_material_sector_': (0x72d97, 43),
    'drawsprite_material_color_': (0x72dc2, 55),
})
LEAF_CODE_SLICES.update({
    'drawsprite_material_sample_tile_': ('read_sprite_tile_word_', 13, 21, 26),
    'drawsprite_material_save_inputs_': ('sprite_inputs_ready_', 9, 23, 28),
    'drawsprite_material_owner_sprite_': ('read_sprite_tile_word_', 13, 17, 26),
    'drawsprite_material_signed_tile_': ('sprite_signed_tile_', 16, 24, 29),
    'drawsprite_material_sample_owner_': ('read_sprite_owner_word_', 0, 4, 5),
    'drawsprite_material_animation_flags_': ('load_sprite_animation_', 0, 7, 8),
    'drawsprite_material_save_owner_and_test_': ('queue_animation_', 21, 31, 41),
    'drawsprite_material_animate_': ('animate_sprite_tile_', 17, 40, 42),
    'drawsprite_material_width_': ('sprite_has_dimensions_', 27, 45, 101),
    'drawsprite_material_height_': ('sprite_has_dimensions_', 47, 55, 101),
    'drawsprite_material_owner_': ('sprite_has_dimensions_', 57, 66, 101),
    'drawsprite_material_x_repeat_': ('sprite_has_dimensions_', 68, 76, 101),
    'drawsprite_material_y_repeat_': ('sprite_has_dimensions_', 78, 82, 101),
    'drawsprite_material_sector_': ('prepare_sprite_sector_', 14, 57, 66),
    'drawsprite_material_color_': ('set_sprite_color_', 14, 69, 78),
})
DATA_OFFSETS.update({
    '_tile_width': 0x1f2020,
    '_sprite_palette': 0x286adc,
    '_sprite_shade': 0x286a88,
    '_sprite_sectors': 0x27c3a0,
    '_sprite_animation': 0x1ed3a0,
})
LEAF_CONTEXT_SHA256.update({
    'sprite_has_dimensions_': '2eeacda613b4b9b81433491d2a8dba14c952a23ca67f6105aea3b050ca6b55ec',
    'set_sprite_color_': 'f0b3f61feafbbb5d18f2ed672041d07e04cdfcaf2dd7a983bd3ebe2ef0648130',
    'prepare_sprite_sector_': 'cef75dfaa18597038f172a448f35a412d69edf4e3c28460b6ec2b0c501a1c1a3',
    'animate_sprite_tile_': '925951dee0caa0feccbee5c33bd9bb4b2cf90976549a5bf3eef04412477264e6',
    'queue_animation_': '953f3d4577380851af724283338a5425a12d9c95bc536cc670e18b0db9e2f820',
    'read_sprite_tile_word_': 'a865a4b69362d4b53e88e22bf00482d3153ec643e7100a68cbafd44d5a76b867',
    'read_sprite_owner_word_': '41dcfb5e9a33857b9875dc39d7385baa66d774623c3463a5518950bf399edb79',
    'sprite_signed_tile_': '1a27e4fe254adb7850da9822b699f2b8e6599c4f5b5e6e477d8c0f734fe653df',
    'sprite_inputs_ready_': 'd85a6357600bd6a31625764bd9ec900987e316c1ee77cffb69583183cf8c3c0c',
    'load_sprite_animation_': '962feea714ed6dd34ff18fe6c12206a252bcc216af4edd841102d4a0e41af5d5',
})
LEAF_CONTEXT_FIXUPS.update({
    'sprite_has_dimensions_': {40: ('_tile_width', False, 0), 50: ('_tile_height', False, 0)},
    'set_sprite_color_': {28: ('_sprite_palette', False, 0), 41: ('_sprite_shade', False, 0), 58: ('settransreverse_', True, 0), 65: ('settransnormal_', True, 0)},
    'prepare_sprite_sector_': {33: ('_sprite_sectors', False, 0)},
    'animate_sprite_tile_': {29: ('animateoffs_', True, 0)},
    'queue_animation_': {17: ('_sprite_animation', False, 0)},
    'load_sprite_animation_': {3: ('_sprite_animation', False, 0)},
})
drawsprite_material_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 40, 4, 9, False, [1, 2], [2, 1], 0, '_tile_width'],
        [1, 50, 4, 9, False, [1, 2], [2, 2], 0, '_tile_height'],
        [1, 129, 4, 9, False, [1, 2], [2, 3], 0, '_sprite_palette'],
        [1, 142, 4, 9, False, [1, 2], [2, 4], 0, '_sprite_shade'],
        [1, 159, 4, 9, True, [1, 2], [2, 5], 0, 'settransreverse_'],
        [1, 166, 4, 9, True, [1, 2], [2, 6], 0, 'settransnormal_'],
        [1, 212, 4, 9, False, [1, 2], [2, 7], 0, '_sprite_sectors'],
        [1, 274, 4, 9, True, [1, 2], [2, 8], 0, 'animateoffs_'],
        [1, 304, 4, 9, False, [1, 2], [2, 9], 0, '_sprite_animation'],
        [1, 419, 4, 9, False, [1, 2], [2, 9], 0, '_sprite_animation'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'sprite_has_dimensions_',
    'set_sprite_color_',
    'prepare_sprite_sector_',
    'animate_sprite_tile_',
    'queue_animation_',
    'read_sprite_tile_word_',
    'read_sprite_owner_word_',
    'sprite_signed_tile_',
    'sprite_inputs_ready_',
    'load_sprite_animation_',
), drawsprite_material_records))


LEAVES.update({
    'drawsprite_projection_packed_offsets_': (0x72df9, 31),
    'drawsprite_projection_signed_x_': (0x72e18, 3),
    'drawsprite_projection_sprite_x_pointer_': (0x72e1b, 4),
    'drawsprite_projection_y_shift_': (0x72e1f, 3),
    'drawsprite_projection_sprite_x_sample_': (0x72e22, 4),
    'drawsprite_projection_y_mask_': (0x72e26, 5),
    'drawsprite_projection_x_offset_': (0x72e2b, 3),
    'drawsprite_projection_signed_y_': (0x72e2e, 3),
    'drawsprite_projection_y_offset_': (0x72e31, 24),
    'drawsprite_projection_orientation_': (0x72e4b, 10),
    'drawsprite_projection_depth_': (0x72e5b, 10),
    'drawsprite_projection_projection_base_': (0x72e6b, 5),
    'drawsprite_projection_projection_divisor_': (0x72e70, 2),
    'drawsprite_projection_projection_numerator_': (0x72e72, 8),
    'drawsprite_projection_x_factor_': (0x72e7c, 28),
    'drawsprite_projection_x_scale_': (0x72e9e, 2),
    'drawsprite_projection_tile_dimensions_': (0x72ea0, 20),
    'drawsprite_projection_width_scale_': (0x72eb4, 2),
    'drawsprite_projection_tile_height_': (0x72eb6, 7),
    'drawsprite_projection_scaled_width_': (0x72ebd, 5),
    'drawsprite_projection_width_quotient_': (0x72ec2, 2),
    'drawsprite_projection_save_width_': (0x72eca, 14),
    'drawsprite_projection_scaled_height_': (0x72ed8, 19),
    'drawsprite_projection_height_quotient_': (0x72eeb, 2),
    'drawsprite_projection_save_half_height_': (0x72ef3, 9),
    'drawsprite_projection_reread_width_': (0x72efc, 8),
    'drawsprite_projection_width_guard_': (0x72f04, 12),
    'drawsprite_projection_height_guard_': (0x72f16, 13),
    'drawsprite_projection_center_': (0x72f29, 24),
    'drawsprite_projection_odd_width_scale_': (0x72f43, 2),
    'drawsprite_projection_odd_width_quotient_': (0x72f45, 2),
    'drawsprite_projection_odd_width_adjust_': (0x72f4d, 4),
    'drawsprite_projection_offset_scale_': (0x72f51, 2),
    'drawsprite_projection_scaled_x_offset_': (0x72f53, 3),
    'drawsprite_projection_offset_quotient_': (0x72f56, 2),
    'drawsprite_projection_offset_flags_': (0x72f58, 4),
    'drawsprite_projection_offset_flip_': (0x72f62, 3),
    'drawsprite_projection_subtract_offset_': (0x72f67, 4),
    'drawsprite_projection_add_offset_': (0x72f6d, 4),
})
LEAF_CODE_SLICES.update({
    'drawsprite_projection_packed_offsets_': ('sample_sprite_offsets_', 17, 48, 57),
    'drawsprite_projection_signed_x_': ('signed_animation_x_', 0, 3, 4),
    'drawsprite_projection_sprite_x_pointer_': ('sprite_x_extra_', 13, 17, 23),
    'drawsprite_projection_y_shift_': ('extract_animation_y_', 0, 3, 9),
    'drawsprite_projection_sprite_x_sample_': ('sprite_x_extra_', 17, 21, 23),
    'drawsprite_projection_y_mask_': ('extract_animation_y_', 3, 8, 9),
    'drawsprite_projection_x_offset_': ('sprite_x_offset_', 0, 3, 4),
    'drawsprite_projection_signed_y_': ('signed_animation_y_', 0, 3, 4),
    'drawsprite_projection_y_offset_': ('finish_sprite_y_', 18, 42, 59),
    'drawsprite_projection_orientation_': ('sprite_type_not_floor_', 13, 23, 39),
    'drawsprite_projection_depth_': ('sprite_visible_depth_', 13, 23, 28),
    'drawsprite_projection_projection_base_': ('projection_numerator_', 4, 9, 20),
    'drawsprite_projection_projection_divisor_': ('projection_numerator_', 2, 4, 20),
    'drawsprite_projection_projection_numerator_': ('projection_numerator_', 9, 17, 20),
    'drawsprite_projection_x_factor_': ('first_x_factor_', 22, 50, 60),
    'drawsprite_projection_x_scale_': ('frame_tile_dimensions_', 10, 12, 50),
    'drawsprite_projection_tile_dimensions_': ('frame_tile_dimensions_', 14, 34, 50),
    'drawsprite_projection_width_scale_': ('projection_scale_in_ebx_', 0, 2, 3),
    'drawsprite_projection_tile_height_': ('frame_tile_dimensions_', 34, 41, 50),
    'drawsprite_projection_scaled_width_': ('multiply_width_', 13, 18, 23),
    'drawsprite_projection_width_quotient_': ('quotient_in_eax_', 0, 2, 3),
    'drawsprite_projection_save_width_': ('save_sprite_width_', 9, 23, 28),
    'drawsprite_projection_scaled_height_': ('repeat_height_', 20, 39, 44),
    'drawsprite_projection_height_quotient_': ('quotient_in_eax_', 0, 2, 3),
    'drawsprite_projection_save_half_height_': ('save_half_height_', 10, 19, 24),
    'drawsprite_projection_reread_width_': ('frame_tile_dimensions_', 14, 22, 50),
    'drawsprite_projection_width_guard_': ('width_drawable_', 27, 39, 52),
    'drawsprite_projection_height_guard_': ('height_drawable_', 17, 30, 38),
    'drawsprite_projection_center_': ('sprite_center_', 21, 45, 53),
    'drawsprite_projection_odd_width_scale_': ('projection_scale_in_ebx_', 0, 2, 3),
    'drawsprite_projection_odd_width_quotient_': ('quotient_in_eax_', 0, 2, 3),
    'drawsprite_projection_odd_width_adjust_': ('sprite_add_offset_', 13, 17, 22),
    'drawsprite_projection_offset_scale_': ('projection_scale_in_ebx_', 0, 2, 3),
    'drawsprite_projection_scaled_x_offset_': ('project_x_offset_', 0, 3, 4),
    'drawsprite_projection_offset_quotient_': ('quotient_in_eax_', 0, 2, 3),
    'drawsprite_projection_offset_flags_': ('finish_sprite_y_', 28, 32, 59),
    'drawsprite_projection_offset_flip_': ('reverse_x_offset_', 0, 3, 11),
    'drawsprite_projection_subtract_offset_': ('sprite_sub_offset_', 13, 17, 22),
    'drawsprite_projection_add_offset_': ('sprite_add_offset_', 13, 17, 22),
})
DATA_OFFSETS.update({
    '_packed_animation': 0x1ed3a0,
    '_projection': 0x286b00,
    '_projection_aspect': 0x286bac,
    '_sprite_tile_width': 0x1f2020,
    '_sprite_tile_height': 0x1f4020,
})
LEAF_CONTEXT_SHA256.update({
    'sample_sprite_offsets_': 'ebb5c50d27cf94cd7563cf0c03769694d5eac4c99d2ed074c4bfaa4a37ca76b4',
    'signed_animation_x_': 'eb8ee113c3469439cb1c982111f9084640f1f9c5592ab6816734dbc37ca1e181',
    'signed_animation_y_': 'f1628e8c3a1df4ef70d6c9df07be87f3e7f010849197c6566d9a8b72bb665d2c',
    'sprite_x_offset_': '7b9bb33b70b6a010a76c35f9ae4e62f88771e3c22c8d747356304330977fde03',
    'sprite_x_extra_': 'c224143a59cc74574216e0a351d66355d14079c43ccf02ccde32ec0605a3f5fc',
    'finish_sprite_y_': 'b0bd25545c192629356d3e58cdb39db812b0ebe70f3033f5d4297e2c94ff46ee',
    'extract_animation_y_': 'd895654b9c7c0174f1e20dd7f669bb348e5aec57bcbad49e36c4464d982e144e',
    'sprite_type_not_floor_': '79c026fb63f196a452381470eba503c9905f6aedd81c00007adf8f260ecbf626',
    'sprite_visible_depth_': '174f548e8d015aada90096fe7eca0a1e6eca4254bcc0e858a1f095a824fc3cec',
    'projection_numerator_': '7c4b5f07228e18e1cfcbd5e8cf434f7cb85ef896e5b9939920fb53472b8f33b6',
    'first_x_factor_': '83b878efe950440f56f7954cc0163ac39ba9751fe1e642cabebeeb5b0c42d63e',
    'frame_tile_dimensions_': 'c4071bd838a98d7938a0b8160a85088e671d213ac577666c56df483af2ff747a',
    'save_sprite_width_': 'c65f937fd222601bc9d951d079caba7181c3530de175c60cfb98a0828f97f501',
    'projection_scale_in_ebx_': '32ec31129ba77a5b4609b648bd2bb3ff9f616371cd34a34462fe7862dd7e3648',
    'multiply_width_': '59f8ab8b337abe244c5f305dc34e8afe909b3ed09a0f70d34c887e35708288be',
    'quotient_in_eax_': '6267489afee44585439e98e113cdf5af84f10bb932fb9b863bfcb4030c6fb863',
    'repeat_height_': 'dad1abdd1c070034bfe0beb7c0aff59829494d973bcfcaf4a5c556df65d109e3',
    'save_half_height_': 'ddbb87efa3980859bf17b39613c61566a429cab21c6d86ffe572986c575bab97',
    'width_drawable_': 'c7c4f9d5a85055d141fdd45b52522df6e719c9b2cb71256e7d22f041ca5fed57',
    'height_drawable_': '88c8a8458570a2e3839f327278de5597734d9efc239678c3b65349b4819b8f99',
    'sprite_center_': '011196af070961cb1564b4664219af564c54803efabff221b8da2bb4691c9525',
    'sprite_add_offset_': '817938a6741088e820d73fc85ccaf6e8edbb133236509d3eeff3b6e7dd6a1838',
    'sprite_sub_offset_': 'c5ae72437377a1c5bd69ea484a3491aff2c24b92e47136fff3cdf0abd873a002',
    'project_x_offset_': '74a5d234579981fb1487f9b9bd5d4c4ac989cc583ca4245cfc650db43ea0dc11',
    'reverse_x_offset_': '36a4d15761652647921be01f61e038fea8ca57027f3669f28f3689b432321dc7',
})
LEAF_CONTEXT_FIXUPS.update({
    'sample_sprite_offsets_': {28: ('_packed_animation', False, 0), 44: ('_packed_animation', False, 0)},
    'projection_numerator_': {5: ('_projection', False, 0)},
    'first_x_factor_': {35: ('_projection_aspect', False, 0)},
    'frame_tile_dimensions_': {18: ('_sprite_tile_width', False, 0), 30: ('_sprite_tile_height', False, 0)},
    'width_drawable_': {23: ('_sprite_tile_width', False, 0)},
})
drawsprite_projection_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 28, 4, 9, False, [1, 2], [2, 1], 0, '_packed_animation'],
        [1, 44, 4, 9, False, [1, 2], [2, 1], 0, '_packed_animation'],
        [1, 232, 4, 9, False, [1, 2], [2, 2], 0, '_projection'],
        [1, 282, 4, 9, False, [1, 2], [2, 3], 0, '_projection_aspect'],
        [1, 325, 4, 9, False, [1, 2], [2, 4], 0, '_sprite_tile_width'],
        [1, 337, 4, 9, False, [1, 2], [2, 5], 0, '_sprite_tile_height'],
        [1, 505, 4, 9, False, [1, 2], [2, 4], 0, '_sprite_tile_width'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'sample_sprite_offsets_',
    'signed_animation_x_',
    'signed_animation_y_',
    'sprite_x_offset_',
    'sprite_x_extra_',
    'finish_sprite_y_',
    'extract_animation_y_',
    'sprite_type_not_floor_',
    'sprite_visible_depth_',
    'projection_numerator_',
    'first_x_factor_',
    'frame_tile_dimensions_',
    'save_sprite_width_',
    'projection_scale_in_ebx_',
    'multiply_width_',
    'quotient_in_eax_',
    'repeat_height_',
    'save_half_height_',
    'width_drawable_',
    'height_drawable_',
    'sprite_center_',
    'sprite_add_offset_',
    'sprite_sub_offset_',
    'project_x_offset_',
    'reverse_x_offset_',
), drawsprite_projection_records))


LEAVES.update({
    'drawsprite_vertical_z_camera_difference_': (0x72f71, 13),
    'drawsprite_vertical_z_scale_': (0x72f7e, 2),
    'drawsprite_vertical_z_delta_': (0x72f80, 2),
    'drawsprite_vertical_projected_z_': (0x72f88, 2),
    'drawsprite_vertical_y_repeat_inputs_': (0x72f8a, 6),
    'drawsprite_vertical_y_offset_': (0x72f90, 7),
    'drawsprite_vertical_y_repeat_': (0x72f97, 3),
    'drawsprite_vertical_y_repeat_product_': (0x72f9a, 3),
    'drawsprite_vertical_y_scale_': (0x72f9d, 2),
    'drawsprite_vertical_top_': (0x72fa5, 36),
    'drawsprite_vertical_center_top_': (0x72fcb, 21),
    'drawsprite_vertical_odd_height_repeat_': (0x72fe2, 11),
    'drawsprite_vertical_odd_height_scale_': (0x72fed, 2),
    'drawsprite_vertical_odd_height_top_': (0x72ff5, 7),
    'drawsprite_vertical_endpoints_': (0x72ffc, 45),
    'drawsprite_vertical_first_and_last_columns_': (0x7302f, 41),
    'drawsprite_vertical_last_visible_column_': (0x7305a, 7),
    'drawsprite_vertical_column_range_': (0x73061, 8),
    'drawsprite_vertical_height_divide_inputs_': (0x7306f, 16),
})
LEAF_CODE_SLICES.update({
    'drawsprite_vertical_z_camera_difference_': ('vertical_z_product_', 16, 29, 40),
    'drawsprite_vertical_z_scale_': ('vertical_z_product_', 8, 10, 40),
    'drawsprite_vertical_z_delta_': ('vertical_z_product_', 29, 31, 40),
    'drawsprite_vertical_projected_z_': ('z_in_ecx_', 0, 2, 3),
    'drawsprite_vertical_y_repeat_inputs_': ('vertical_offset_factor_', 20, 26, 41),
    'drawsprite_vertical_y_offset_': ('y_offset_in_ebp_', 16, 23, 28),
    'drawsprite_vertical_y_repeat_': ('vertical_offset_factor_', 33, 36, 41),
    'drawsprite_vertical_y_repeat_product_': ('multiply_vertical_repeat_', 0, 3, 4),
    'drawsprite_vertical_y_scale_': ('vertical_quotient_', 0, 2, 3),
    'drawsprite_vertical_top_': ('choose_top_', 20, 56, 72),
    'drawsprite_vertical_center_top_': ('center_top_', 17, 38, 55),
    'drawsprite_vertical_odd_height_repeat_': ('odd_height_repeat_', 13, 24, 29),
    'drawsprite_vertical_odd_height_scale_': ('vertical_quotient_', 0, 2, 3),
    'drawsprite_vertical_odd_height_top_': ('finish_center_top_', 9, 16, 18),
    'drawsprite_vertical_endpoints_': ('projected_endpoints_', 31, 76, 84),
    'drawsprite_vertical_first_and_last_columns_': ('clamp_columns_', 18, 59, 79),
    'drawsprite_vertical_last_visible_column_': ('last_visible_column_', 9, 16, 24),
    'drawsprite_vertical_column_range_': ('clamp_columns_', 66, 74, 79),
    'drawsprite_vertical_height_divide_inputs_': ('prepare_height_divide_', 24, 40, 45),
})
DATA_OFFSETS.update({
    '_view_z': 0x286ad8,
    '_screen_horizon': 0x286ae4,
    '_viewport_width': 0x140b5,
})
LEAF_CONTEXT_SHA256.update({
    'vertical_z_product_': 'd4175d3bc66c6dadd6be07b6257d95fc136be1ea194616564d1f3df86d763ac2',
    'vertical_offset_factor_': 'f3d4c0aad86b9c9c9d8a96a51e41e77f0c699a37ececbad61313b0d91ccf7307',
    'choose_top_': '17546e415009e4666e235c2295fb033582c53c47efde150a9906f6e693400820',
    'center_top_': '58cfe1e523323184659c9472a36ec2221be6a304e24309423ef3cb1bbec361b7',
    'finish_center_top_': '200c74d2b8eb143423758507c4c79d804af4b552dfd7a7c9364847f50d587d82',
    'clamp_columns_': '15445b12fd995d3ba1ebdffc62b066f3565f40609c5cda8f46ab9eec57c7777d',
    'y_offset_in_ebp_': '006da3c9b3bcb89c5f601a61e5a857f200e036b6499cf99289ee4de21b24d1a5',
    'multiply_vertical_repeat_': '74a5d234579981fb1487f9b9bd5d4c4ac989cc583ca4245cfc650db43ea0dc11',
    'z_in_ecx_': '4dc3333a6f98661c75742ac632b43746a3f472e9459b55e3a9ce27936cfc7127',
    'vertical_quotient_': '6267489afee44585439e98e113cdf5af84f10bb932fb9b863bfcb4030c6fb863',
    'odd_height_repeat_': '1af935dd6b453b712549f0a47b664c4eaea97063f8753ba3ec4a9f027dd20cee',
    'last_visible_column_': '6c4ff8aa335d73806bdd9edc86c314597aea82630c36302c1492f2e62219dc34',
    'projected_endpoints_': '11504a2d64f9c7c8bb0d88ad5b952f778c22d95fc00cf38082d1bb4566076e83',
    'prepare_height_divide_': '7c5b053d7025b26712af780a59809b5a5c0b9949b7400b79267517b99570bec9',
})
LEAF_CONTEXT_FIXUPS.update({
    'vertical_z_product_': {22: ('_view_z', False, 0)},
    'choose_top_': {23: ('_screen_horizon', False, 0)},
    'clamp_columns_': {49: ('_viewport_width', False, 0)},
})
drawsprite_vertical_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 22, 4, 9, False, [1, 2], [2, 1], 0, '_view_z'],
        [1, 104, 4, 9, False, [1, 2], [2, 2], 0, '_screen_horizon'],
        [1, 275, 4, 9, False, [1, 2], [2, 3], 0, '_viewport_width'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'vertical_z_product_',
    'vertical_offset_factor_',
    'choose_top_',
    'center_top_',
    'finish_center_top_',
    'clamp_columns_',
    'y_offset_in_ebp_',
    'multiply_vertical_repeat_',
    'z_in_ecx_',
    'vertical_quotient_',
    'odd_height_repeat_',
    'last_visible_column_',
    'projected_endpoints_',
    'prepare_height_divide_',
), drawsprite_vertical_records))


LEAVES.update({
    'drawsprite_sector_clip_ceiling_flags_': (0x73081, 18),
    'drawsprite_sector_clip_ceiling_plane_': (0x73095, 16),
    'drawsprite_sector_clip_ceiling_scale_': (0x730a5, 2),
    'drawsprite_sector_clip_ceiling_delta_': (0x730a7, 2),
    'drawsprite_sector_clip_project_ceiling_': (0x730af, 9),
    'drawsprite_sector_clip_default_ceiling_': (0x730ba, 2),
    'drawsprite_sector_clip_floor_flags_': (0x730bc, 11),
    'drawsprite_sector_clip_floor_flag_mask_': (0x730c7, 7),
    'drawsprite_sector_clip_floor_plane_': (0x730d0, 16),
    'drawsprite_sector_clip_floor_scale_': (0x730e0, 2),
    'drawsprite_sector_clip_floor_delta_': (0x730e2, 2),
    'drawsprite_sector_clip_project_floor_': (0x730ea, 9),
    'drawsprite_sector_clip_default_floor_': (0x730f5, 5),
    'drawsprite_sector_clip_clamp_rows_': (0x730fa, 54),
})
LEAF_CODE_SLICES.update({
    'drawsprite_sector_clip_ceiling_flags_': ('ceiling_clip_flags_', 16, 34, 58),
    'drawsprite_sector_clip_ceiling_plane_': ('ceiling_plane_factor_', 19, 35, 46),
    'drawsprite_sector_clip_ceiling_scale_': ('ceiling_plane_factor_', 8, 10, 46),
    'drawsprite_sector_clip_ceiling_delta_': ('ceiling_plane_factor_', 35, 37, 46),
    'drawsprite_sector_clip_project_ceiling_': ('finish_ceiling_', 0, 9, 10),
    'drawsprite_sector_clip_default_ceiling_': ('ceiling_clip_default_', 0, 2, 3),
    'drawsprite_sector_clip_floor_flags_': ('floor_clip_flags_', 16, 27, 29),
    'drawsprite_sector_clip_floor_flag_mask_': ('ceiling_clip_flags_', 27, 34, 58),
    'drawsprite_sector_clip_floor_plane_': ('floor_plane_factor_', 19, 35, 39),
    'drawsprite_sector_clip_floor_scale_': ('floor_plane_factor_', 8, 10, 39),
    'drawsprite_sector_clip_floor_delta_': ('floor_plane_factor_', 35, 37, 39),
    'drawsprite_sector_clip_project_floor_': ('finish_floor_', 0, 9, 10),
    'drawsprite_sector_clip_default_floor_': ('floor_clip_default_', 0, 5, 6),
    'drawsprite_sector_clip_clamp_rows_': ('clamp_sector_bounds_', 17, 71, 87),
})
LEAF_CONTEXT_SHA256.update({
    'clamp_sector_bounds_': 'dbb5b7e9faa06e5cafea9fd6942fc4d37788d4d3a8bd0c5036c3cdd13add870f',
    'ceiling_plane_factor_': '6f73720cd710d5f164b53441a612ac6995b85fa753074654c3b8a5dbafb9c09e',
    'floor_plane_factor_': '187e3fd8a87b32fb528ca3380018159433189cf645dcfbb482fea31b5324c65a',
    'finish_ceiling_': '769d10df8a8a98c464390e0790764206dda9724db44a53303a3618b5708b70d3',
    'finish_floor_': '1704fc5a5edf3126d5d52f3ab57773ead7d974980c220b59b70a69febc121a81',
    'ceiling_clip_default_': 'f2f448ea8407f5bbb2c20c7df1c2a4226ed02efccfd738624b5fc3e86c0da23a',
    'floor_clip_default_': '3dfc9bd97367159354bdd674f428429e8d1c885bb05273e3e1a669a2f2fe1382',
    'ceiling_clip_flags_': '24b6244dc5cea55693b096b2db89cf119e8ee99024d0d8ef186ba447159356bf',
    'floor_clip_flags_': '77c8ba717afeff495b137b90537aa36912a1dffd88d7ea34c49e71922f355ee2',
})
LEAF_CONTEXT_FIXUPS.update({
    'ceiling_plane_factor_': {28: ('_view_z', False, 0)},
    'floor_plane_factor_': {28: ('_view_z', False, 0)},
    'finish_ceiling_': {2: ('_screen_horizon', False, 0)},
    'finish_floor_': {2: ('_screen_horizon', False, 0)},
})
drawsprite_sector_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 115, 4, 9, False, [1, 2], [2, 1], 0, '_view_z'],
        [1, 161, 4, 9, False, [1, 2], [2, 1], 0, '_view_z'],
        [1, 174, 4, 9, False, [1, 2], [2, 2], 0, '_screen_horizon'],
        [1, 184, 4, 9, False, [1, 2], [2, 2], 0, '_screen_horizon'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'clamp_sector_bounds_',
    'ceiling_plane_factor_',
    'floor_plane_factor_',
    'finish_ceiling_',
    'finish_floor_',
    'ceiling_clip_default_',
    'floor_clip_default_',
    'ceiling_clip_flags_',
    'floor_clip_flags_',
), drawsprite_sector_clip_records))

LEAVES.update({
    'drawsprite_columns_clip_upper_edge_': (0x731ca, 24),
    'drawsprite_columns_clip_upper_clamp_': (0x731e2, 6),
    'drawsprite_columns_clip_upper_store_': (0x731e8, 8),
    'drawsprite_columns_clip_lower_edge_': (0x731f0, 20),
    'drawsprite_columns_clip_lower_clamp_': (0x73204, 6),
    'drawsprite_columns_clip_advance_': (0x7320a, 1),
    'drawsprite_columns_clip_lower_store_': (0x7320b, 8),
    'drawsprite_columns_clip_compare_': (0x73213, 2),
})
LEAF_CODE_SLICES.update({
    'drawsprite_columns_clip_upper_edge_': ('upper_sprite_column_', 1, 25, 27),
    'drawsprite_columns_clip_upper_clamp_': ('keep_upper_bound_', 0, 6, 7),
    'drawsprite_columns_clip_upper_store_': ('save_upper_bound_', 0, 8, 9),
    'drawsprite_columns_clip_lower_edge_': ('lower_sprite_clip_', 1, 21, 23),
    'drawsprite_columns_clip_lower_clamp_': ('keep_lower_bound_', 0, 6, 7),
    'drawsprite_columns_clip_advance_': ('advance_column_', 0, 1, 2),
    'drawsprite_columns_clip_lower_store_': ('save_lower_bound_', 0, 8, 9),
    'drawsprite_columns_clip_compare_': ('more_columns_', 0, 2, 11),
})
LEAF_CONTEXT_SHA256.update({
    'upper_sprite_column_': '261aed9dbd5b91c52b0379c4e39a5397faa70cc798d601def1c1a5534d9b944d',
    'lower_sprite_clip_': '2b262c4868fa6db69bc6685fd6dfe7e37274660dc07a8422b5dd0a7b500117bf',
    'advance_column_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
    'save_lower_bound_': 'a75929fc5e91213242f63f0a65f62fbd1bb3048177802ae7bb9a945f5ca9fc3e',
    'keep_upper_bound_': '8d19ffc2e208c610ee8aa55d078f72044dfc587e0bb0138b96b293ce954e0f2d',
    'keep_lower_bound_': '908d42c0a5464e90f638d18aefe77a541dac4f24f112bb3d319a878b85ff2015',
    'save_upper_bound_': 'a75929fc5e91213242f63f0a65f62fbd1bb3048177802ae7bb9a945f5ca9fc3e',
    'more_columns_': '8c5c6b60ed31d53213aceac47dae022d6a62019ad1e38921575985524c965f22',
})
LEAF_CONTEXT_FIXUPS.update({
    'upper_sprite_column_': {2: ('_view_left', False, 0), 12: ('_upper_window', False, 0), 18: ('_view_top', False, 0)},
    'lower_sprite_clip_': {2: ('_view_left', False, 0), 12: ('_lower_window', False, 0)},
    'save_lower_bound_': {4: ('_lower_wall_previous', False, 0)},
    'save_upper_bound_': {4: ('_upper_wall', False, 0)},
})
drawsprite_columns_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 2, 4, 9, False, [1, 2], [2, 1], 0, '_view_left'],
        [1, 12, 4, 9, False, [1, 2], [2, 2], 0, '_upper_window'],
        [1, 18, 4, 9, False, [1, 2], [2, 3], 0, '_view_top'],
        [1, 29, 4, 9, False, [1, 2], [2, 1], 0, '_view_left'],
        [1, 39, 4, 9, False, [1, 2], [2, 4], 0, '_lower_window'],
        [1, 56, 4, 9, False, [1, 2], [2, 5], 0, '_lower_wall_previous'],
        [1, 79, 4, 9, False, [1, 2], [2, 6], 0, '_upper_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'upper_sprite_column_',
    'lower_sprite_clip_',
    'advance_column_',
    'save_lower_bound_',
    'keep_upper_bound_',
    'keep_lower_bound_',
    'save_upper_bound_',
    'more_columns_',
), drawsprite_columns_clip_records))

DATA_OFFSETS.update({
    '_view_left': 0x286b9c,
    '_view_top': 0x286b94,
    '_upper_window': 0x1f13a0,
    '_lower_window': 0x1f8020,
    '_upper_wall': 0x19aa60,
    '_lower_wall_previous': 0x1a63de,
})

LEAVES.update({
    'drawsprite_texture_first_column_': (0x73136, 14),
    'drawsprite_texture_left_divide_inputs_': (0x73146, 19),
    'drawsprite_texture_left_delta_': (0x7315b, 15),
    'drawsprite_texture_left_step_': (0x7316a, 2),
    'drawsprite_texture_left_delta_eax_': (0x7316c, 2),
    'drawsprite_texture_right_divide_inputs_': (0x73170, 19),
    'drawsprite_texture_right_delta_': (0x73185, 31),
    'drawsprite_texture_mode_': (0x731aa, 16),
    'drawsprite_texture_column_in_ebp_': (0x731ba, 4),
    'drawsprite_texture_last_column_': (0x731be, 4),
    'drawsprite_texture_window_top_': (0x731c2, 6),
    'drawsprite_texture_clipping_count_': (0x73217, 10),
})
LEAF_CODE_SLICES.update({
    'drawsprite_texture_first_column_': ('first_texture_column_', 18, 32, 49),
    'drawsprite_texture_left_divide_inputs_': ('prepare_texture_divide_', 21, 40, 49),
    'drawsprite_texture_left_delta_': ('texture_from_left_', 17, 32, 46),
    'drawsprite_texture_left_step_': ('texture_step_in_ebx_', 0, 2, 3),
    'drawsprite_texture_left_delta_eax_': ('texture_from_left_', 32, 34, 46),
    'drawsprite_texture_right_divide_inputs_': ('prepare_texture_divide_', 21, 40, 49),
    'drawsprite_texture_right_delta_': ('texture_from_right_', 14, 45, 54),
    'drawsprite_texture_mode_': ('texture_mode_', 13, 29, 45),
    'drawsprite_texture_column_in_ebp_': ('first_column_in_ebp_', 13, 17, 25),
    'drawsprite_texture_last_column_': ('setup_clip_window_', 15, 19, 37),
    'drawsprite_texture_window_top_': ('setup_clip_window_', 21, 27, 37),
    'drawsprite_texture_clipping_count_': ('save_clipping_count_', 9, 19, 27),
})
DATA_OFFSETS.update({
    '_window_top': 0x286b94,
    '_clipping_record_count': 0x140b1,
})
LEAF_CONTEXT_SHA256.update({
    'first_texture_column_': '51dca065a2cbfcb1642bedcc9c634c918bd1a73a267cbd1da3c6a60340440056',
    'prepare_texture_divide_': '8e80cf3064111a6b642e11682ae4b06584fadad6b556abce816bafa7327bc4a0',
    'texture_from_left_': '5a8d949942c95cb3f101ed8462c22c4a7c2a88dbf343a66b841d7d10a0d5bc7a',
    'texture_from_right_': '476e8dbb72c268b2dd41276320e6a7794f63f88ba6c6210920169cd1cbd276ca',
    'texture_mode_': '0925d4741a38bc0c6a950fddc094d1f24119e726e9a3fc131fb5d0f86f3c0220',
    'first_column_in_ebp_': '07afb90ec9a5228e8e486a262172bc91058e3eb8c3e5466b4a67156d74e0943b',
    'setup_clip_window_': 'f13fa7407e68e9d8969ed06c874c6d82391e2c4a7b53e4d13bf5379973c78cc5',
    'save_clipping_count_': 'f22f993a83e8283d4a9da4a1746400c2e68b3f3a8bbce5e646c73ad694a6cb56',
    'texture_step_in_ebx_': 'db6d9c678d081a2db3ffe7de9502e4792892ae19c13f655f66a9e17366cdbcd8',
})
LEAF_CONTEXT_FIXUPS.update({
    'setup_clip_window_': {23: ('_window_top', False, 0)},
    'save_clipping_count_': {10: ('_clipping_record_count', False, 0)},
})
drawsprite_texture_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 291, 4, 9, False, [1, 2], [2, 1], 0, '_window_top'],
        [1, 315, 4, 9, False, [1, 2], [2, 2], 0, '_clipping_record_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'first_texture_column_',
    'prepare_texture_divide_',
    'texture_from_left_',
    'texture_from_right_',
    'texture_mode_',
    'first_column_in_ebp_',
    'setup_clip_window_',
    'save_clipping_count_',
    'texture_step_in_ebx_',
), drawsprite_texture_records))

LEAVES.update({
    'drawsprite_occlusion_first_overlap_': (0x73226, 24),
    'drawsprite_occlusion_last_overlap_': (0x73244, 10),
    'drawsprite_occlusion_depth_last_': (0x73254, 10),
    'drawsprite_occlusion_depth_first_': (0x73260, 6),
    'drawsprite_occlusion_facing_check_': (0x7326c, 23),
    'drawsprite_occlusion_facing_depth_last_': (0x73285, 17),
    'drawsprite_occlusion_facing_depth_first_': (0x7329c, 6),
    'drawsprite_occlusion_first_bound_': (0x732a8, 19),
    'drawsprite_occlusion_wall_first_': (0x732bd, 2),
    'drawsprite_occlusion_sprite_first_': (0x732c1, 2),
    'drawsprite_occlusion_save_first_': (0x732c3, 4),
    'drawsprite_occlusion_last_record_': (0x732c7, 7),
    'drawsprite_occlusion_last_in_ebp_': (0x732ce, 4),
    'drawsprite_occlusion_wall_last_load_': (0x732d2, 6),
    'drawsprite_occlusion_last_compare_': (0x732d8, 2),
    'drawsprite_occlusion_wall_last_': (0x732dc, 2),
    'drawsprite_occlusion_sprite_last_': (0x732e0, 2),
    'drawsprite_occlusion_finish_range_': (0x732e2, 17),
})
LEAF_CODE_SLICES.update({
    'drawsprite_occlusion_first_overlap_': ('first_overlap_', 11, 35, 49),
    'drawsprite_occlusion_last_overlap_': ('last_overlap_', 11, 21, 35),
    'drawsprite_occlusion_depth_last_': ('occlusion_depth_', 10, 20, 47),
    'drawsprite_occlusion_depth_first_': ('occlusion_depth_', 22, 28, 47),
    'drawsprite_occlusion_facing_check_': ('facing_occluder_', 14, 37, 50),
    'drawsprite_occlusion_facing_depth_last_': ('repeated_depth_', 14, 31, 58),
    'drawsprite_occlusion_facing_depth_first_': ('repeated_depth_', 33, 39, 58),
    'drawsprite_occlusion_first_bound_': ('clipped_first_column_', 15, 34, 45),
    'drawsprite_occlusion_wall_first_': ('clipped_column_in_eax_', 0, 2, 3),
    'drawsprite_occlusion_sprite_first_': ('clipped_first_column_', 38, 40, 45),
    'drawsprite_occlusion_save_first_': ('save_occlusion_first_', 6, 10, 15),
    'drawsprite_occlusion_last_record_': ('clipped_last_column_', 15, 22, 46),
    'drawsprite_occlusion_last_in_ebp_': ('sprite_last_in_ebp_', 10, 14, 19),
    'drawsprite_occlusion_wall_last_load_': ('clipped_last_column_', 26, 32, 46),
    'drawsprite_occlusion_last_compare_': ('compare_wall_last_', 0, 2, 11),
    'drawsprite_occlusion_wall_last_': ('clipped_column_in_eax_', 0, 2, 3),
    'drawsprite_occlusion_sprite_last_': ('last_column_in_eax_', 0, 2, 3),
    'drawsprite_occlusion_finish_range_': ('finish_occlusion_range_', 10, 27, 35),
})
LEAF_CONTEXT_SHA256.update({
    'first_overlap_': '448592b47591ffbd4b00b3ce56d90d3bd097504d28d1107565ea31c03833b0b8',
    'last_overlap_': '1a75ed734a8f4ad431d8b335a7d580dc0a8c7906805dd706ae2638e1a173036a',
    'occlusion_depth_': '5e765ac38cb4988dcb27e6144d8b5f46f10c65ca90be1ff760093905fe81f43e',
    'facing_occluder_': '34f87532efaf1e6cc135e24cb36066cd1f254ad5ac7083635b53146311401236',
    'repeated_depth_': 'fe61a10a036e60a50a204bb91c869287d824d40a429797abe5f9bb97f4f62e9f',
    'clipped_first_column_': '3265ebda8259361358e66b3dda6285a4bdd8cf10ab67d1cd078c1261dd14b4d7',
    'clipped_last_column_': 'b4730185b21f520c0a6cd9804ce888e3df25cb24721bf227d9e1cd63ba99334e',
    'save_occlusion_first_': 'a48a7025269253e1c78bf86b7e4609a857c76342cacc35eb3a313d2c0058744a',
    'finish_occlusion_range_': '7476d42d0a3abf7298497aabd0404dfdf13de8e7bd8ea80168f475a3ab138186',
    'sprite_last_in_ebp_': 'bbccd56109bf70c0336ca8bbca6bfda5bc76aecab41dcd91afd19d7a023225db',
    'compare_wall_last_': '8b8092a55bd9e3a8d26739e8b9d20dbee7776a170c0b55ae0dd93e07c3dcb81a',
    'clipped_column_in_eax_': '9dbdd75a2520874388427ea903f2a414435e178f0eb872d390d8b5369b840f91',
    'last_column_in_eax_': 'b056ca5ed9c914d6460e03fd092a3105dd69c46b2417859ae6ca28b80de67d32',
})
LEAF_CONTEXT_FIXUPS.update({
    'first_overlap_': {14: ('_occlusion_order', False, 0), 31: ('_occlusion_first', False, 0)},
    'last_overlap_': {17: ('_occlusion_last', False, 0)},
    'occlusion_depth_': {16: ('_depth_at_last', False, 0), 24: ('_depth_at_first', False, 0)},
    'facing_occluder_': {26: ('_occluding_wall', False, 0), 31: ('spritewallfront_', True, 0)},
    'repeated_depth_': {27: ('_depth_at_last', False, 0), 35: ('_depth_at_first', False, 0)},
    'clipped_first_column_': {28: ('_occlusion_first', False, 0)},
    'clipped_last_column_': {28: ('_occlusion_last', False, 0)},
    'finish_occlusion_range_': {16: ('_occlusion_type', False, 0)},
})
drawsprite_occlusion_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 14, 4, 9, False, [1, 2], [2, 1], 0, '_occlusion_order'],
        [1, 31, 4, 9, False, [1, 2], [2, 2], 0, '_occlusion_first'],
        [1, 66, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_last'],
        [1, 100, 4, 9, False, [1, 2], [2, 4], 0, '_depth_at_last'],
        [1, 108, 4, 9, False, [1, 2], [2, 5], 0, '_depth_at_first'],
        [1, 157, 4, 9, False, [1, 2], [2, 6], 0, '_occluding_wall'],
        [1, 162, 4, 9, True, [1, 2], [2, 7], 0, 'spritewallfront_'],
        [1, 208, 4, 9, False, [1, 2], [2, 4], 0, '_depth_at_last'],
        [1, 216, 4, 9, False, [1, 2], [2, 5], 0, '_depth_at_first'],
        [1, 267, 4, 9, False, [1, 2], [2, 2], 0, '_occlusion_first'],
        [1, 312, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_last'],
        [1, 361, 4, 9, False, [1, 2], [2, 8], 0, '_occlusion_type'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'first_overlap_',
    'last_overlap_',
    'occlusion_depth_',
    'facing_occluder_',
    'repeated_depth_',
    'clipped_first_column_',
    'clipped_last_column_',
    'save_occlusion_first_',
    'finish_occlusion_range_',
    'sprite_last_in_ebp_',
    'compare_wall_last_',
    'clipped_column_in_eax_',
    'last_column_in_eax_',
), drawsprite_occlusion_records))

LEAVES.update({
    'drawsprite_occlusion_rows_upper_base_': (0x7339a, 13),
    'drawsprite_occlusion_rows_upper_first_': (0x733a7, 4),
    'drawsprite_occlusion_rows_upper_delta_': (0x733ab, 2),
    'drawsprite_occlusion_rows_upper_offsets_': (0x733af, 9),
    'drawsprite_occlusion_rows_upper_read_': (0x733b8, 7),
    'drawsprite_occlusion_rows_upper_cmp_': (0x733bf, 7),
    'drawsprite_occlusion_rows_upper_write_': (0x733c8, 7),
    'drawsprite_occlusion_rows_upper_next_': (0x733cf, 1),
    'drawsprite_occlusion_rows_upper_continue_': (0x733d0, 4),
    'drawsprite_occlusion_rows_lower_base_': (0x733d8, 13),
    'drawsprite_occlusion_rows_lower_first_': (0x733e5, 4),
    'drawsprite_occlusion_rows_lower_delta_': (0x733e9, 2),
    'drawsprite_occlusion_rows_lower_offsets_': (0x733ed, 9),
    'drawsprite_occlusion_rows_lower_read_': (0x733f6, 7),
    'drawsprite_occlusion_rows_lower_cmp_': (0x733fd, 7),
    'drawsprite_occlusion_rows_lower_write_': (0x73406, 7),
    'drawsprite_occlusion_rows_lower_next_': (0x7340d, 1),
    'drawsprite_occlusion_rows_lower_continue_': (0x7340e, 4),
    'drawsprite_occlusion_rows_next_record_': (0x73414, 8),
})
LEAF_CODE_SLICES.update({
    'drawsprite_occlusion_rows_upper_base_': ('setup_upper_base_', 1, 14, 18),
    'drawsprite_occlusion_rows_upper_first_': ('load_first_column_', 10, 14, 19),
    'drawsprite_occlusion_rows_upper_delta_': ('setup_upper_base_', 14, 16, 18),
    'drawsprite_occlusion_rows_upper_offsets_': ('clip_column_offsets_', 2, 11, 14),
    'drawsprite_occlusion_rows_upper_read_': ('read_clip_row_', 1, 8, 10),
    'drawsprite_occlusion_rows_upper_cmp_': ('upper_clip_needed_', 0, 7, 16),
    'drawsprite_occlusion_rows_upper_write_': ('store_upper_clip_', 0, 7, 8),
    'drawsprite_occlusion_rows_upper_next_': ('advance_clipped_column_', 0, 1, 2),
    'drawsprite_occlusion_rows_upper_continue_': ('apply_clip_predicate_', 10, 14, 27),
    'drawsprite_occlusion_rows_lower_base_': ('setup_lower_base_', 1, 14, 18),
    'drawsprite_occlusion_rows_lower_first_': ('load_first_column_', 10, 14, 19),
    'drawsprite_occlusion_rows_lower_delta_': ('setup_lower_base_', 14, 16, 18),
    'drawsprite_occlusion_rows_lower_offsets_': ('clip_column_offsets_', 2, 11, 14),
    'drawsprite_occlusion_rows_lower_read_': ('read_clip_row_', 1, 8, 10),
    'drawsprite_occlusion_rows_lower_cmp_': ('lower_clip_needed_', 0, 7, 12),
    'drawsprite_occlusion_rows_lower_write_': ('store_lower_clip_', 0, 7, 8),
    'drawsprite_occlusion_rows_lower_next_': ('advance_clipped_column_', 0, 1, 2),
    'drawsprite_occlusion_rows_lower_continue_': ('apply_clip_predicate_', 10, 14, 27),
    'drawsprite_occlusion_rows_next_record_': ('decrement_clip_list_', 9, 17, 21),
})
LEAF_CONTEXT_SHA256.update({
    'clip_column_offsets_': 'f49ca77e0502afa0253ccf639e788cd2ab485c9d81a69e6838168b7a12e78d8d',
    'read_clip_row_': '8758eadc8e829f6a4cd3d78283c0bf254f807bc1352e631d64c9f6cf3dead76d',
    'upper_clip_needed_': '1f1d550cd15f4920fdb4e2b70e7d5aad37480a9e90a7cfcb22cc15259cf3512b',
    'lower_clip_needed_': 'beb237fd2a56e8575422e6408136d3575e7e169d4d2271068ab8d0d50e45b9ae',
    'store_upper_clip_': 'ed564dd208baf3aa155bf212386dfe540ac458e0864588ca46e9add63ad2b006',
    'store_lower_clip_': 'ed564dd208baf3aa155bf212386dfe540ac458e0864588ca46e9add63ad2b006',
    'setup_upper_base_': 'e0efc94f853a0904cc0315e95932684cf07dbafedd2e184b999bf2e55b1216a4',
    'setup_lower_base_': 'cdd06fe5492b9c8a9493b43f900553ff2607f30008975a864e804f7e2872aa99',
    'load_first_column_': '86d585b51a00fc2ee26791af64d6c0d28cce4958f5485361059309d6db85238f',
    'apply_clip_predicate_': '54d983bdb8a13fd78aab6efd4dc8712b32dcf3d36991727c77b0620b40f2bfda',
    'decrement_clip_list_': '4edd8994362c1414aa95dd9ba804a02493f499fa31311cf9fd913bf05df85f3b',
    'advance_clipped_column_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
})
LEAF_CONTEXT_FIXUPS.update({
    'read_clip_row_': {4: ('_occlusion_rows', False, 0)},
    'upper_clip_needed_': {3: ('_upper_wall', False, 0)},
    'lower_clip_needed_': {3: ('_lower_wall', False, 0)},
    'store_upper_clip_': {3: ('_upper_wall', False, 0)},
    'store_lower_clip_': {3: ('_lower_wall', False, 0)},
    'setup_upper_base_': {4: ('_occlusion_offsets', False, 0), 10: ('_occlusion_first', False, 0)},
    'setup_lower_base_': {4: ('_occlusion_offsets', False, 0), 10: ('_occlusion_first', False, 0)},
})
drawsprite_occlusion_rows_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 18, 4, 9, False, [1, 2], [2, 1], 0, '_occlusion_rows'],
        [1, 27, 4, 9, False, [1, 2], [2, 2], 0, '_upper_wall'],
        [1, 43, 4, 9, False, [1, 2], [2, 3], 0, '_lower_wall'],
        [1, 55, 4, 9, False, [1, 2], [2, 2], 0, '_upper_wall'],
        [1, 63, 4, 9, False, [1, 2], [2, 3], 0, '_lower_wall'],
        [1, 72, 4, 9, False, [1, 2], [2, 4], 0, '_occlusion_offsets'],
        [1, 78, 4, 9, False, [1, 2], [2, 5], 0, '_occlusion_first'],
        [1, 90, 4, 9, False, [1, 2], [2, 4], 0, '_occlusion_offsets'],
        [1, 96, 4, 9, False, [1, 2], [2, 5], 0, '_occlusion_first'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'clip_column_offsets_',
    'read_clip_row_',
    'upper_clip_needed_',
    'lower_clip_needed_',
    'store_upper_clip_',
    'store_lower_clip_',
    'setup_upper_base_',
    'setup_lower_base_',
    'load_first_column_',
    'apply_clip_predicate_',
    'decrement_clip_list_',
    'advance_clipped_column_',
), drawsprite_occlusion_rows_records))

DATA_OFFSETS.update({
    '_occlusion_order': 0x1d5560,
    '_occlusion_first': 0x1c5160,
    '_occlusion_last': 0x1c3160,
    '_depth_at_last': 0x1c9160,
    '_depth_at_first': 0x1c7160,
    '_occluding_wall': 0x1c2160,
    '_occlusion_type': 0x1db5e0,
    '_occlusion_rows': 0x1a8960,
    '_lower_wall': 0x1a63e0,
    '_occlusion_offsets': 0x1da560,
})

LEAVES.update({
    'drawsprite_clip_dispatch_clip_record_': (0x732f5, 4),
    'drawsprite_clip_dispatch_clip_index_': (0x732f9, 4),
    'drawsprite_clip_dispatch_scale_record_': (0x732fd, 3),
    'drawsprite_clip_dispatch_scale_index_': (0x73300, 2),
    'drawsprite_clip_dispatch_upper_type_': (0x73302, 3),
    'drawsprite_clip_dispatch_lower_type_': (0x7330b, 3),
    'drawsprite_clip_dispatch_solid_type_': (0x73319, 2),
    'drawsprite_clip_dispatch_non_empty_': (0x73321, 6),
    'drawsprite_clip_dispatch_partial_first_': (0x7332d, 4),
    'drawsprite_clip_dispatch_partial_last_': (0x73333, 4),
    'drawsprite_clip_dispatch_fill_end_': (0x7333d, 4),
    'drawsprite_clip_dispatch_fill_start_': (0x73341, 4),
    'drawsprite_clip_dispatch_fill_setup_': (0x73345, 19),
})
LEAF_CODE_SLICES.update({
    'drawsprite_clip_dispatch_clip_record_': ('load_clip_record_', 10, 14, 19),
    'drawsprite_clip_dispatch_clip_index_': ('load_clip_index_', 10, 14, 19),
    'drawsprite_clip_dispatch_scale_record_': ('scale_clip_record_', 0, 3, 4),
    'drawsprite_clip_dispatch_scale_index_': ('scale_clip_index_', 0, 2, 3),
    'drawsprite_clip_dispatch_upper_type_': ('upper_clip_case_', 0, 3, 8),
    'drawsprite_clip_dispatch_lower_type_': ('lower_clip_case_', 0, 3, 12),
    'drawsprite_clip_dispatch_solid_type_': ('solid_clip_case_', 0, 2, 4),
    'drawsprite_clip_dispatch_non_empty_': ('non_empty_clip_', 11, 17, 31),
    'drawsprite_clip_dispatch_partial_first_': ('first_clip_partial_', 10, 14, 27),
    'drawsprite_clip_dispatch_partial_last_': ('last_clip_partial_', 10, 14, 16),
    'drawsprite_clip_dispatch_fill_end_': ('clear_clip_end_', 10, 14, 19),
    'drawsprite_clip_dispatch_fill_start_': ('clear_clip_start_', 10, 14, 19),
    'drawsprite_clip_dispatch_fill_setup_': ('prepare_clip_fill_', 1, 20, 22),
})
LEAF_CONTEXT_SHA256.update({
    'load_clip_record_': 'ac2702ca8f156095adbb912fbe27939dae9a8c51a69d97fe9a51aa0137ac0066',
    'scale_clip_record_': 'fc454e18e75a997fd39e746e55dbcc2742e80d2d0c0951ea22de164994da796f',
    'load_clip_index_': '8322f36adb75b71bbd3d8e7e00a33f43d5f28c65da8dea589f97c1f6707c2842',
    'scale_clip_index_': 'bab53e3412bc0dd7cdb9f8e81073e207d3e1fc8e6a19a7a354275042832ba0c8',
    'upper_clip_case_': '5b0edefe921ab56a55ac72745bc8c3c004afd9ffbe5da49c4dce03190a17f37d',
    'lower_clip_case_': 'fc4525174137bc89205ac5f9566720ac40bb99cc784281b95b4bec3ce51f2f32',
    'solid_clip_case_': 'e18b2924544472f7385c9d2cb4fa54f22dd3572d725426e8c58c0265aee958b0',
    'non_empty_clip_': '1d38555580de3f685f92ed04c25b7c827ee46d30b48571c851dcc49f77e7c99f',
    'first_clip_partial_': 'e6b31608f53562244e24c5baa8025132868f5b2133c9c0a12dfd32efe2cdb9f3',
    'last_clip_partial_': '936572da27cbb7c8821c2f7b1c27d05692e96cb8247112f7764eda34878e76a0',
    'clear_clip_end_': 'baeb46deabb8424a0a22c9e466d3eb81f1c20b8d506bbf3eefc924b2d6016aa7',
    'clear_clip_start_': '8786263f26043c1102dd92853eb8bba14cd0062c4fa009ad7ab971986041c459',
    'prepare_clip_fill_': '101f04045fd9fba25e5fe6f57a9d65b7af08c8a0fcf85c9ac56052544d18c560',
})
LEAF_CONTEXT_FIXUPS.update({
    'prepare_clip_fill_': {16: ('_lower_wall', False, 0)},
})
drawsprite_clip_dispatch_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 197, 4, 9, False, [1, 2], [2, 1], 0, '_lower_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'load_clip_record_',
    'scale_clip_record_',
    'load_clip_index_',
    'scale_clip_index_',
    'upper_clip_case_',
    'lower_clip_case_',
    'solid_clip_case_',
    'non_empty_clip_',
    'first_clip_partial_',
    'last_clip_partial_',
    'clear_clip_end_',
    'clear_clip_start_',
    'prepare_clip_fill_',
), drawsprite_clip_dispatch_records))

LEAVES.update({
    'drawsprite_picking_end_column_visibility_': (0x73424, 20),
    'drawsprite_picking_scan_first_': (0x7343a, 4),
    'drawsprite_picking_scan_last_': (0x7343e, 4),
    'drawsprite_picking_scan_visibility_': (0x73444, 16),
    'drawsprite_picking_scan_advance_': (0x73456, 1),
    'drawsprite_picking_scan_more_': (0x73457, 2),
    'drawsprite_picking_scan_done_': (0x7345b, 4),
    'drawsprite_picking_picking_gate_': (0x73465, 10),
    'drawsprite_picking_left_bound_': (0x73471, 11),
    'drawsprite_picking_right_bound_': (0x7347e, 4),
    'drawsprite_picking_upper_bound_': (0x73484, 18),
    'drawsprite_picking_lower_bound_': (0x73498, 9),
    'drawsprite_picking_save_picking_result_': (0x734a3, 50),
})
LEAF_CODE_SLICES.update({
    'drawsprite_picking_end_column_visibility_': ('final_column_visible_', 14, 34, 51),
    'drawsprite_picking_scan_first_': ('visibility_scan_first_', 13, 17, 25),
    'drawsprite_picking_scan_last_': ('last_column_ready_', 13, 17, 19),
    'drawsprite_picking_scan_visibility_': ('another_column_visible_', 1, 17, 27),
    'drawsprite_picking_scan_advance_': ('visibility_advance_', 0, 1, 2),
    'drawsprite_picking_scan_more_': ('visibility_scan_more_', 0, 2, 11),
    'drawsprite_picking_scan_done_': ('visibility_scan_finished_', 13, 17, 27),
    'drawsprite_picking_picking_gate_': ('can_pick_sprite_', 0, 10, 15),
    'drawsprite_picking_left_bound_': ('pick_column_', 18, 29, 55),
    'drawsprite_picking_right_bound_': ('pick_column_', 31, 35, 55),
    'drawsprite_picking_upper_bound_': ('pick_row_', 2, 20, 47),
    'drawsprite_picking_lower_bound_': ('pick_row_', 27, 36, 47),
    'drawsprite_picking_save_picking_result_': ('record_sprite_pick_', 28, 78, 89),
})
LEAF_CONTEXT_SHA256.update({
    'final_column_visible_': '3ac536accdc0097bc5e434204687d1d449c380e7e33438547062a36670c8c95c',
    'another_column_visible_': '2f37fd9e352abd943ea6826ad6fa8c8a8bd9e3687762948d4f9847500edaf52d',
    'visibility_scan_first_': '0b5555fb428a3e7d87c8c2877645ffd84f8cd463e7244cce572bfa680a5822ff',
    'last_column_ready_': 'f5606734fb355a41278808bb1e046a5baaec5557cdaa8956d9fcb3e45303a552',
    'visibility_scan_more_': '15b19fd761c6d5caffbe93ef70bc5b18f3da14984eb4a1db56ae77c72d39e3f0',
    'visibility_scan_finished_': '5e3a48a747c20f79117cb8ba63e489ecb7ed237f93b1daad26dcf68fc142ec3c',
    'can_pick_sprite_': '9c7a6ed75f5cec07cca9d2f56af9667e3cc89613d9ea15af30bae31ebcfab699',
    'pick_column_': '5cfbf1f5f5707278d06d5342d4a40f72570a54ad0e57b13249d589ee57828400',
    'pick_row_': 'e34c72839171c28a04a97ab20ce1353fdda3fee651d3e6d6a04d2fb0fc56055c',
    'record_sprite_pick_': 'e7f130d4e2c66421612c16c68c55e343fc7b8557099180f129e6201debc727c5',
    'visibility_advance_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
})
LEAF_CONTEXT_FIXUPS.update({
    'final_column_visible_': {22: ('_upper_wall', False, 0), 30: ('_lower_wall', False, 0)},
    'another_column_visible_': {5: ('_upper_wall', False, 0), 13: ('_lower_wall', False, 0)},
    'can_pick_sprite_': {3: ('_picking_state', False, 0)},
    'pick_column_': {23: ('_picking_x', False, 0)},
    'pick_row_': {7: ('_picking_y', False, 0), 14: ('_upper_wall', False, 0), 30: ('_lower_wall', False, 0)},
    'record_sprite_pick_': {47: ('_selected_sector', False, 0), 54: ('_selected_kind', False, 0), 68: ('_picking_state', False, 0), 74: ('_selected_wall', False, 0)},
})
drawsprite_picking_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 22, 4, 9, False, [1, 2], [2, 1], 0, '_upper_wall'],
        [1, 30, 4, 9, False, [1, 2], [2, 2], 0, '_lower_wall'],
        [1, 56, 4, 9, False, [1, 2], [2, 1], 0, '_upper_wall'],
        [1, 64, 4, 9, False, [1, 2], [2, 2], 0, '_lower_wall'],
        [1, 163, 4, 9, False, [1, 2], [2, 3], 0, '_picking_state'],
        [1, 198, 4, 9, False, [1, 2], [2, 4], 0, '_picking_x'],
        [1, 237, 4, 9, False, [1, 2], [2, 5], 0, '_picking_y'],
        [1, 244, 4, 9, False, [1, 2], [2, 1], 0, '_upper_wall'],
        [1, 260, 4, 9, False, [1, 2], [2, 2], 0, '_lower_wall'],
        [1, 324, 4, 9, False, [1, 2], [2, 6], 0, '_selected_sector'],
        [1, 331, 4, 9, False, [1, 2], [2, 7], 0, '_selected_kind'],
        [1, 345, 4, 9, False, [1, 2], [2, 3], 0, '_picking_state'],
        [1, 351, 4, 9, False, [1, 2], [2, 8], 0, '_selected_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'final_column_visible_',
    'another_column_visible_',
    'visibility_scan_first_',
    'last_column_ready_',
    'visibility_scan_more_',
    'visibility_scan_finished_',
    'can_pick_sprite_',
    'pick_column_',
    'pick_row_',
    'record_sprite_pick_',
    'visibility_advance_',
), drawsprite_picking_records))

# These count and shift operations use the existing masked-wall compiler contexts.
LEAVES['drawsprite_clear_short_count_'] = (0x73358, 3)
LEAF_CODE_SLICES['drawsprite_clear_short_count_'] = LEAF_CODE_SLICES['masked_wall_tail_short_count_']
LEAVES['drawsprite_clear_odd_byte_'] = (0x7335d, 3)
LEAF_CODE_SLICES['drawsprite_clear_odd_byte_'] = LEAF_CODE_SLICES['masked_wall_tail_odd_byte_']
LEAVES['drawsprite_clear_word_count_'] = (0x73363, 2)
LEAF_CODE_SLICES['drawsprite_clear_word_count_'] = LEAF_CODE_SLICES['masked_wall_tail_word_count_']
LEAVES['drawsprite_clear_after_byte_'] = (0x73373, 1)
LEAF_CODE_SLICES['drawsprite_clear_after_byte_'] = LEAF_CODE_SLICES['masked_wall_tail_after_byte_']
LEAVES['drawsprite_clear_after_word_'] = (0x7337e, 3)
LEAF_CODE_SLICES['drawsprite_clear_after_word_'] = LEAF_CODE_SLICES['masked_wall_tail_after_word_']
LEAVES['drawsprite_clear_split_count_'] = (0x73381, 5)
LEAF_CODE_SLICES['drawsprite_clear_split_count_'] = LEAF_CODE_SLICES['masked_wall_tail_split_count_']
LEAVES['drawsprite_clear_tail_word_'] = (0x73388, 3)
LEAF_CODE_SLICES['drawsprite_clear_tail_word_'] = LEAF_CODE_SLICES['masked_wall_tail_tail_word_']
LEAVES['drawsprite_clear_tail_byte_'] = (0x7338f, 3)
LEAF_CODE_SLICES['drawsprite_clear_tail_byte_'] = LEAF_CODE_SLICES['masked_wall_tail_tail_byte_']

LEAVES.update({
    'drawsprite_raster_state_repeat_height_': (0x7351a, 20),
    'drawsprite_raster_state_bottom_origin_': (0x7352e, 2),
    'drawsprite_raster_state_clear_orientation_value_': (0x73530, 2),
    'drawsprite_raster_state_bottom_and_picture_': (0x73532, 31),
    'drawsprite_raster_state_invalid_picture_': (0x73553, 8),
    'drawsprite_raster_state_visibility_base_': (0x7355b, 36),
    'drawsprite_raster_state_visibility_factor_': (0x73581, 13),
    'drawsprite_raster_state_store_adjusted_visibility_': (0x73594, 5),
    'drawsprite_raster_state_height_exponent_': (0x73599, 47),
    'drawsprite_raster_state_round_height_exponent_': (0x735ca, 7),
})
LEAF_CODE_SLICES.update({
    'drawsprite_raster_state_repeat_height_': ('raster_tile_', 31, 51, 104),
    'drawsprite_raster_state_bottom_origin_': ('raster_tile_', 53, 55, 104),
    'drawsprite_raster_state_clear_orientation_value_': ('raster_tile_', 51, 53, 104),
    'drawsprite_raster_state_bottom_and_picture_': ('raster_tile_', 55, 86, 104),
    'drawsprite_raster_state_invalid_picture_': ('reset_raster_picture_', 0, 8, 9),
    'drawsprite_raster_state_visibility_base_': ('raster_visibility_base_', 17, 53, 70),
    'drawsprite_raster_state_visibility_factor_': ('visibility_factor_', 1, 14, 16),
    'drawsprite_raster_state_store_adjusted_visibility_': ('save_visibility_', 0, 5, 6),
    'drawsprite_raster_state_height_exponent_': ('tile_exponent_', 1, 48, 58),
    'drawsprite_raster_state_round_height_exponent_': ('increase_exponent_', 0, 7, 8),
})
LEAF_CONTEXT_SHA256.update({
    'raster_tile_': '62f5898351b2c348758f46ab0b5bbe51ff0c4c0f32f23dbac02ca777b2cd5e49',
    'reset_raster_picture_': 'a2a959fad6cb59954ad597df7f51a4c894ff3e3f6745784eb957d430fef56754',
    'raster_visibility_base_': '98cd7353c3f0d0eb41b7383d6cf5938d4a92e33f476b29888f85b02919b7cfcd',
    'visibility_factor_': 'd5f752beba2ddffe109957244a9d37738e60ae17a2445657310944f302b10b1a',
    'save_visibility_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'tile_exponent_': '5d22c20bbf27e34b285d02c6fcfea88dcba5678567027ffe9570b8c9f48b1d74',
    'increase_exponent_': 'f96e680ebd6c4c5a940c97544cdd0b1a29d7e0b3d47c4e32543a62d92c29a4ab',
})
LEAF_CONTEXT_FIXUPS.update({
    'raster_tile_': {66: ('_global_orientation', False, 0), 72: ('_picture', False, 0)},
    'reset_raster_picture_': {4: ('_picture', False, 0)},
    'raster_visibility_base_': {18: ('_base_visibility', False, 0), 25: ('_global_visibility', False, 0), 38: ('_global_x_pan', False, 0), 44: ('_global_y_pan', False, 0)},
    'visibility_factor_': {10: ('_global_visibility', False, 0)},
    'save_visibility_': {1: ('_global_visibility', False, 0)},
    'tile_exponent_': {4: ('_picture', False, 0), 12: ('_packed_tile_size', False, 0), 22: ('_height_bits', False, 0), 30: ('_tile_heights', False, 0), 37: ('_height_bits', False, 0), 44: ('_power_of_two', False, 0)},
    'increase_exponent_': {3: ('_height_bits', False, 0)},
})
drawsprite_raster_state_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 66, 4, 9, False, [1, 2], [2, 1], 0, '_global_orientation'],
        [1, 72, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 108, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 131, 4, 9, False, [1, 2], [2, 3], 0, '_base_visibility'],
        [1, 138, 4, 9, False, [1, 2], [2, 4], 0, '_global_visibility'],
        [1, 151, 4, 9, False, [1, 2], [2, 5], 0, '_global_x_pan'],
        [1, 157, 4, 9, False, [1, 2], [2, 6], 0, '_global_y_pan'],
        [1, 193, 4, 9, False, [1, 2], [2, 4], 0, '_global_visibility'],
        [1, 200, 4, 9, False, [1, 2], [2, 4], 0, '_global_visibility'],
        [1, 209, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 217, 4, 9, False, [1, 2], [2, 7], 0, '_packed_tile_size'],
        [1, 227, 4, 9, False, [1, 2], [2, 8], 0, '_height_bits'],
        [1, 235, 4, 9, False, [1, 2], [2, 9], 0, '_tile_heights'],
        [1, 242, 4, 9, False, [1, 2], [2, 8], 0, '_height_bits'],
        [1, 249, 4, 9, False, [1, 2], [2, 10], 0, '_power_of_two'],
        [1, 266, 4, 9, False, [1, 2], [2, 8], 0, '_height_bits'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'raster_tile_',
    'reset_raster_picture_',
    'raster_visibility_base_',
    'visibility_factor_',
    'save_visibility_',
    'tile_exponent_',
    'increase_exponent_',
), drawsprite_raster_state_records))

LEAVES.update({
    'drawsprite_y_scale_origin_inputs_': (0x734d5, 6),
    'drawsprite_y_scale_origin_y_offset_': (0x734db, 7),
    'drawsprite_y_scale_origin_repeat_': (0x734e2, 3),
    'drawsprite_y_scale_repeat_product_': (0x734e5, 3),
    'drawsprite_y_scale_sprite_z_': (0x734e8, 3),
    'drawsprite_y_scale_origin_units_': (0x734eb, 3),
    'drawsprite_y_scale_adjust_origin_': (0x734ee, 2),
    'drawsprite_y_scale_center_flag_': (0x734f0, 4),
    'drawsprite_y_scale_origin_in_ebp_': (0x734f4, 2),
    'drawsprite_y_scale_test_center_flag_': (0x734f6, 3),
    'drawsprite_y_scale_center_offset_': (0x734fb, 12),
    'drawsprite_y_scale_center_height_': (0x73507, 7),
    'drawsprite_y_scale_apply_center_': (0x7350e, 2),
    'drawsprite_y_scale_test_center_height_': (0x73510, 3),
    'drawsprite_y_scale_odd_center_offset_': (0x73515, 3),
    'drawsprite_y_scale_apply_odd_center_': (0x73518, 2),
    'drawsprite_y_scale_projection_exponent_': (0x735d1, 23),
    'drawsprite_y_scale_inputs_': (0x735e8, 21),
    'drawsprite_y_scale_scale_': (0x73605, 29),
    'drawsprite_y_scale_vertical_flip_flag_': (0x73622, 9),
    'drawsprite_y_scale_flip_vertical_scale_': (0x7362d, 28),
})
LEAF_CODE_SLICES.update({
    'drawsprite_y_scale_origin_inputs_': ('origin_inputs_', 13, 19, 24),
    'drawsprite_y_scale_origin_y_offset_': ('raster_y_offset_in_ebp_', 16, 23, 31),
    'drawsprite_y_scale_origin_repeat_': ('origin_inputs_', 19, 22, 24),
    'drawsprite_y_scale_repeat_product_': ('origin_repeat_product_', 0, 3, 4),
    'drawsprite_y_scale_sprite_z_': ('sprite_origin_', 0, 3, 8),
    'drawsprite_y_scale_origin_units_': ('origin_to_world_units_', 0, 3, 4),
    'drawsprite_y_scale_adjust_origin_': ('sprite_origin_', 3, 5, 8),
    'drawsprite_y_scale_center_flag_': ('center_flag_', 14, 18, 38),
    'drawsprite_y_scale_origin_in_ebp_': ('sprite_origin_', 5, 7, 8),
    'drawsprite_y_scale_test_center_flag_': ('center_flag_', 18, 21, 38),
    'drawsprite_y_scale_center_offset_': ('centered_origin_delta_', 16, 28, 33),
    'drawsprite_y_scale_center_height_': ('odd_tile_height_', 17, 24, 32),
    'drawsprite_y_scale_apply_center_': ('add_origin_delta_', 0, 2, 3),
    'drawsprite_y_scale_test_center_height_': ('odd_tile_height_', 24, 27, 32),
    'drawsprite_y_scale_odd_center_offset_': ('odd_tile_center_offset_', 0, 3, 4),
    'drawsprite_y_scale_apply_odd_center_': ('add_origin_delta_', 0, 2, 3),
    'drawsprite_y_scale_projection_exponent_': ('projection_exponent_', 1, 24, 26),
    'drawsprite_y_scale_inputs_': ('y_scale_inputs_', 14, 35, 44),
    'drawsprite_y_scale_scale_': ('vertical_scale_', 14, 43, 45),
    'drawsprite_y_scale_vertical_flip_flag_': ('vertical_flip_flag_', 13, 22, 35),
    'drawsprite_y_scale_flip_vertical_scale_': ('flip_vertical_scale_', 1, 29, 31),
})
LEAF_CONTEXT_SHA256.update({
    'raster_y_offset_in_ebp_': 'a55f0ba9c02ad1437bf91edcae28ad63834a46c77be23bd65efc6fa4f4b0177f',
    'origin_inputs_': 'd7f7223efc242fe3ed35527b29a46da5bbfb2b557bb64600e2d0df59ac57ae59',
    'origin_repeat_product_': '9cb1ccaaabb6a548d9d9da84d528ab14acd370ffa3163eb533c4c3e18d71dde1',
    'origin_to_world_units_': 'fc454e18e75a997fd39e746e55dbcc2742e80d2d0c0951ea22de164994da796f',
    'sprite_origin_': '663eb05a7a623ce8344dc3c9b624df512e81cfb08f2b89a11a25277cfce04e6d',
    'center_flag_': 'eb917980f2f765af676271d0dbdcb8878361dc97f919879a4ca954dcd9c30b7f',
    'projection_exponent_': 'd76b67e1a17571ff6dd7095fd58f60c67680fb1a86442771b412721d0896f858',
    'y_scale_inputs_': '531f0830717371ee63579083d56dd21f13c0f8d3d94207a07aa2085a95a40414',
    'vertical_scale_': '3107fe9c554493c2c5ceb9636947b50f6034c2a2b236c9e2372005a89b30ae8c',
    'vertical_flip_flag_': 'b89943df945c8631f2ae476784128d29d6c4248bedfd41a606f39dd5e8973836',
    'flip_vertical_scale_': '0be20c29cff7d133931053100a5a75a8c1682860b51e1b7020251c4bc3352a2a',
    'centered_origin_delta_': '2f6b0f3a36958efadf7cebc4728ff7bbd123de77ee01f4ae0d772bb2db74c5af',
    'add_origin_delta_': 'b4b8983a37f0fdd285cebf25e4ba5d2cee1b87c2642de3710f03843e8e564a8a',
    'odd_tile_height_': '7531d349f8c6b62342556d62e9b9ce2d19a653766c295b662d2d9b7bb63aa514',
    'odd_tile_center_offset_': '808a2b150478d567850d3a364d253ae297fa505874f068ef4c7da802ba3199dd',
})
LEAF_CONTEXT_FIXUPS.update({
    'projection_exponent_': {9: ('_height_bits', False, 0), 17: ('_height_bits', False, 0)},
    'vertical_scale_': {21: ('_raster_y_scale', False, 0), 26: ('_view_z', False, 0), 39: ('_raster_z_delta', False, 0)},
    'flip_vertical_scale_': {4: ('_view_z', False, 0), 20: ('_raster_y_scale', False, 0), 25: ('_raster_z_delta', False, 0)},
})
drawsprite_y_scale_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 118, 4, 9, False, [1, 2], [2, 1], 0, '_height_bits'],
        [1, 126, 4, 9, False, [1, 2], [2, 1], 0, '_height_bits'],
        [1, 200, 4, 9, False, [1, 2], [2, 2], 0, '_raster_y_scale'],
        [1, 205, 4, 9, False, [1, 2], [2, 3], 0, '_view_z'],
        [1, 218, 4, 9, False, [1, 2], [2, 4], 0, '_raster_z_delta'],
        [1, 263, 4, 9, False, [1, 2], [2, 3], 0, '_view_z'],
        [1, 279, 4, 9, False, [1, 2], [2, 2], 0, '_raster_y_scale'],
        [1, 284, 4, 9, False, [1, 2], [2, 4], 0, '_raster_z_delta'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'raster_y_offset_in_ebp_',
    'origin_inputs_',
    'origin_repeat_product_',
    'origin_to_world_units_',
    'sprite_origin_',
    'center_flag_',
    'projection_exponent_',
    'y_scale_inputs_',
    'vertical_scale_',
    'vertical_flip_flag_',
    'flip_vertical_scale_',
    'centered_origin_delta_',
    'add_origin_delta_',
    'odd_tile_height_',
    'odd_tile_center_offset_',
), drawsprite_y_scale_records))

DATA_OFFSETS.update({
    '_global_orientation': 0x286a84,
    '_global_visibility': 0x286ab8,
    '_global_x_pan': 0x286abc,
    '_global_y_pan': 0x286ac0,
    '_packed_tile_size': 0x1e5fe0,
    '_height_bits': 0x289146,
    '_tile_heights': 0x1f4020,
    '_power_of_two': 0x14031,
    '_raster_y_scale': 0x286ab4,
    '_raster_z_delta': 0x286a8c,
})

LEAVES.update({
    'drawsprite_face_columns_last_column_': (0x73649, 4),
    'drawsprite_face_columns_first_and_step_': (0x7364d, 11),
    'drawsprite_face_columns_column_to_eax_': (0x73658, 2),
    'drawsprite_face_columns_column_distance_': (0x7365a, 2),
    'drawsprite_face_columns_column_offset_': (0x7365c, 3),
    'drawsprite_face_columns_column_count_': (0x7365f, 1),
    'drawsprite_face_columns_save_column_offset_': (0x73660, 4),
    'drawsprite_face_columns_texture_destination_': (0x73664, 13),
    'drawsprite_face_columns_texture_phase_': (0x73671, 7),
    'drawsprite_face_columns_texture_full_count_': (0x73678, 2),
    'drawsprite_face_columns_texture_pair_count_': (0x7367a, 2),
    'drawsprite_face_columns_texture_pairs_': (0x7367e, 23),
    'drawsprite_face_columns_texture_tail_': (0x7369d, 5),
    'drawsprite_face_columns_depth_inputs_': (0x736a2, 15),
    'drawsprite_face_columns_depth_fill_': (0x736b7, 8),
    'drawsprite_face_columns_translucency_': (0x736c1, 5),
    'drawsprite_face_columns_opaque_texture_': (0x736c8, 5),
    'drawsprite_face_columns_opaque_clip_bounds_': (0x736cd, 10),
    'drawsprite_face_columns_opaque_depth_': (0x736d7, 5),
    'drawsprite_face_columns_opaque_last_': (0x736dc, 4),
    'drawsprite_face_columns_opaque_first_': (0x736e0, 4),
    'drawsprite_face_columns_opaque_call_': (0x736e4, 5),
    'drawsprite_face_columns_translucent_call_': (0x736eb, 13),
    'drawsprite_face_columns_mark_gate_': (0x736f8, 10),
    'drawsprite_face_columns_mark_visible_': (0x73708, 38),
})
LEAF_CODE_SLICES.update({
    'drawsprite_face_columns_last_column_': ('face_last_column_', 13, 17, 25),
    'drawsprite_face_columns_first_and_step_': ('face_first_and_step_', 21, 32, 41),
    'drawsprite_face_columns_column_to_eax_': ('column_byte_offset_', 7, 9, 20),
    'drawsprite_face_columns_column_distance_': ('face_column_count_', 0, 2, 4),
    'drawsprite_face_columns_column_offset_': ('column_byte_offset_', 11, 14, 20),
    'drawsprite_face_columns_column_count_': ('face_column_count_', 2, 3, 4),
    'drawsprite_face_columns_save_column_offset_': ('column_byte_offset_', 14, 18, 20),
    'drawsprite_face_columns_texture_destination_': ('texture_fill_inputs_', 21, 34, 54),
    'drawsprite_face_columns_texture_phase_': ('texture_fill_inputs_', 36, 43, 54),
    'drawsprite_face_columns_texture_full_count_': ('face_count_in_ebx_', 0, 2, 3),
    'drawsprite_face_columns_texture_pair_count_': ('texture_fill_inputs_', 43, 45, 54),
    'drawsprite_face_columns_texture_pairs_': ('fill_texture_pair_', 1, 24, 26),
    'drawsprite_face_columns_texture_tail_': ('emit_texture_tail_', 0, 5, 6),
    'drawsprite_face_columns_depth_inputs_': ('face_depth_inputs_', 14, 29, 34),
    'drawsprite_face_columns_depth_fill_': ('face_depth_fill_', 15, 23, 33),
    'drawsprite_face_columns_translucency_': ('face_translucent_flag_', 13, 18, 31),
    'drawsprite_face_columns_opaque_texture_': ('face_opaque_draw_', 20, 25, 64),
    'drawsprite_face_columns_opaque_clip_bounds_': ('face_opaque_draw_', 38, 48, 64),
    'drawsprite_face_columns_opaque_depth_': ('face_opaque_draw_', 29, 34, 64),
    'drawsprite_face_columns_opaque_last_': ('opaque_last_column_', 10, 14, 19),
    'drawsprite_face_columns_opaque_first_': ('face_opaque_draw_', 34, 38, 64),
    'drawsprite_face_columns_opaque_call_': ('face_opaque_draw_', 48, 53, 64),
    'drawsprite_face_columns_translucent_call_': ('face_translucent_draw_', 20, 33, 35),
    'drawsprite_face_columns_mark_gate_': ('should_mark_sprite_', 0, 10, 19),
    'drawsprite_face_columns_mark_visible_': ('mark_visible_sprite_', 17, 55, 64),
})
DATA_OFFSETS.update({
    '_texture_columns': 0x199150,
    '_depth_columns': 0x1a18e0,
    '_viewing_range': 0x286b14,
    '_mark_sprite_mode': 0x2891d8,
    '_visibility_bit': 0x14029,
})
LEAF_CONTEXT_SHA256.update({
    'face_last_column_': '692387f64794c0c1b4a754e19af3c726cf6f7a58cb8a9e7047aec76ef6958905',
    'face_first_and_step_': '15c6ec3219be673ccadcd8b0281d640f616d308ab840dc7609d4b07546599245',
    'face_column_count_': 'a8006e525ff9814931e9e5af55fc9e07001bb0e6916f6036f8a4ab5826154599',
    'column_byte_offset_': '9e10926b6aabc5bedc87ae04087aaf59eb1e470abc6489831e42145f7d37fb03',
    'texture_fill_inputs_': 'ed1b5367fb552ea6b32c848d2bc6a8256801c47ab91e9ef5a9328e30c58bda04',
    'fill_texture_pair_': '2e530ca9d40acd8b72643937dcea5ec46305f3d9515ccc49523d0a19a55005de',
    'emit_texture_tail_': 'af36521c4ca335f4d0154b418eb909fc58b77c064f5dd917e85732751d18ebf6',
    'face_depth_inputs_': '3b4e366736b6b8b1beca6802b7edcdd120bf71959ed7058dc7fdfedc2e909e55',
    'face_depth_fill_': '93d6999c29bef43512e7962dbd63c6d5a7bd5e5413190eee9a3b826603bbe141',
    'face_translucent_flag_': '7047bb2978e14268d5e4bf867d47c7fab5f6dc944268195bd5687a65d4e131b1',
    'face_opaque_draw_': 'cd74d7d2cda1535aed6ac61d9c91eb483c1d85fa1748ad6b231c4129f9ae9137',
    'face_translucent_draw_': '9fa52deca9d1ca7a65e1ff96c4b6b626db9ae61f6ee8479f59b03aae753a495f',
    'should_mark_sprite_': 'e8de7049f8489887874254bbc1fa889783ad03ac1d70c832dae01099db819733',
    'mark_visible_sprite_': '35c1fabdf69916785a2bcbfa88228093805e54c67dbc1e535afda81895ea46d5',
    'face_count_in_ebx_': '893895e09a4b3955b9e6f386b5da3cb3b99ecb926d4e11f0d257729ae2382a91',
    'opaque_last_column_': '30abb6530e715e1b027dbffb8589649759b4180b9bdb1e90625ba9e3c2450337',
})
LEAF_CONTEXT_FIXUPS.update({
    'texture_fill_inputs_': {22: ('_texture_columns', False, 0)},
    'face_depth_inputs_': {20: ('_viewing_range', False, 0), 25: ('_depth_columns', False, 0)},
    'face_opaque_draw_': {21: ('_texture_columns', False, 0), 30: ('_depth_columns', False, 0), 39: ('_lower_clip', False, 0), 44: ('_upper_clip', False, 0), 49: ('maskwallscan_', True, 0)},
    'face_translucent_draw_': {29: ('transmaskwallscan_', True, 0)},
    'should_mark_sprite_': {3: ('_mark_sprite_mode', False, 0)},
    'mark_visible_sprite_': {45: ('_visibility_bit', False, 0), 51: ('_sprite_visibility', False, 0)},
})
drawsprite_face_columns_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 112, 4, 9, False, [1, 2], [2, 1], 0, '_texture_columns'],
        [1, 196, 4, 9, False, [1, 2], [2, 2], 0, '_viewing_range'],
        [1, 201, 4, 9, False, [1, 2], [2, 3], 0, '_depth_columns'],
        [1, 295, 4, 9, False, [1, 2], [2, 1], 0, '_texture_columns'],
        [1, 304, 4, 9, False, [1, 2], [2, 3], 0, '_depth_columns'],
        [1, 313, 4, 9, False, [1, 2], [2, 4], 0, '_lower_clip'],
        [1, 318, 4, 9, False, [1, 2], [2, 5], 0, '_upper_clip'],
        [1, 323, 4, 9, True, [1, 2], [2, 6], 0, 'maskwallscan_'],
        [1, 367, 4, 9, True, [1, 2], [2, 7], 0, 'transmaskwallscan_'],
        [1, 376, 4, 9, False, [1, 2], [2, 8], 0, '_mark_sprite_mode'],
        [1, 437, 4, 9, False, [1, 2], [2, 9], 0, '_visibility_bit'],
        [1, 443, 4, 9, False, [1, 2], [2, 10], 0, '_sprite_visibility'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'face_last_column_',
    'face_first_and_step_',
    'face_column_count_',
    'column_byte_offset_',
    'texture_fill_inputs_',
    'fill_texture_pair_',
    'emit_texture_tail_',
    'face_depth_inputs_',
    'face_depth_fill_',
    'face_translucent_flag_',
    'face_opaque_draw_',
    'face_translucent_draw_',
    'should_mark_sprite_',
    'mark_visible_sprite_',
    'face_count_in_ebx_',
    'opaque_last_column_',
), drawsprite_face_columns_records))

LEAVES.update({
    'drawsprite_wall_basis_orientation_': (0x73733, 3),
    'drawsprite_wall_basis_x_flip_flag_': (0x7373c, 9),
    'drawsprite_wall_basis_invert_x_': (0x73747, 2),
    'drawsprite_wall_basis_y_flip_flag_': (0x73749, 7),
    'drawsprite_wall_basis_y_flip_test_': (0x73750, 2),
    'drawsprite_wall_basis_invert_y_': (0x73754, 7),
    'drawsprite_wall_basis_tile_width_': (0x7375b, 20),
    'drawsprite_wall_basis_reset_repeat_': (0x7376f, 2),
    'drawsprite_wall_basis_store_width_': (0x73771, 4),
    'drawsprite_wall_basis_height_and_angle_': (0x73775, 23),
    'drawsprite_wall_basis_x_basis_': (0x7378c, 27),
    'drawsprite_wall_basis_y_basis_': (0x737a7, 22),
    'drawsprite_wall_basis_half_width_': (0x737bd, 6),
    'drawsprite_wall_basis_camera_x_': (0x737c3, 6),
    'drawsprite_wall_basis_center_offset_': (0x737c9, 2),
    'drawsprite_wall_basis_x_delta_': (0x737cb, 4),
    'drawsprite_wall_basis_offset_in_ebx_': (0x737cf, 2),
    'drawsprite_wall_basis_x_in_esi_': (0x737d1, 2),
    'drawsprite_wall_basis_x_basis_in_eax_': (0x737d3, 2),
    'drawsprite_wall_basis_first_endpoint_x_': (0x737db, 12),
    'drawsprite_wall_basis_last_endpoint_x_': (0x737ed, 24),
    'drawsprite_wall_basis_first_endpoint_y_': (0x7380b, 14),
    'drawsprite_wall_basis_last_endpoint_y_': (0x7381f, 23),
    'drawsprite_wall_basis_right_depth_inputs_': (0x73845, 30),
    'drawsprite_wall_basis_left_depth_gate_': (0x73872, 6),
    'drawsprite_wall_basis_right_depth_gate_': (0x7387a, 2),
    'drawsprite_wall_basis_left_side_inputs_': (0x73882, 22),
    'drawsprite_wall_basis_right_side_inputs_': (0x738a7, 26),
    'drawsprite_wall_basis_right_side_negate_': (0x738c1, 2),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_basis_orientation_': ('is_wall_sprite_', 0, 3, 12),
    'drawsprite_wall_basis_x_flip_flag_': ('wall_x_flip_', 13, 22, 38),
    'drawsprite_wall_basis_invert_x_': ('invert_wall_x_', 0, 2, 3),
    'drawsprite_wall_basis_y_flip_flag_': ('wall_y_flip_', 13, 20, 22),
    'drawsprite_wall_basis_y_flip_test_': ('wall_x_flip_', 20, 22, 38),
    'drawsprite_wall_basis_invert_y_': ('invert_wall_y_', 16, 23, 25),
    'drawsprite_wall_basis_tile_width_': ('wall_width_inputs_', 22, 42, 51),
    'drawsprite_wall_basis_reset_repeat_': ('clear_wall_repeat_', 0, 2, 3),
    'drawsprite_wall_basis_store_width_': ('store_wall_width_', 9, 13, 15),
    'drawsprite_wall_basis_height_and_angle_': ('wall_height_inputs_', 13, 36, 41),
    'drawsprite_wall_basis_x_basis_': ('wall_x_basis_', 2, 29, 32),
    'drawsprite_wall_basis_y_basis_': ('wall_y_basis_', 1, 23, 25),
    'drawsprite_wall_basis_half_width_': ('wall_half_width_', 13, 19, 27),
    'drawsprite_wall_basis_camera_x_': ('wall_view_x_', 1, 7, 13),
    'drawsprite_wall_basis_center_offset_': ('wall_center_offset_', 0, 2, 3),
    'drawsprite_wall_basis_x_delta_': ('wall_view_x_', 7, 11, 13),
    'drawsprite_wall_basis_offset_in_ebx_': ('wall_x_offset_in_ebx_', 0, 2, 3),
    'drawsprite_wall_basis_x_in_esi_': ('wall_x_delta_in_esi_', 0, 2, 3),
    'drawsprite_wall_basis_x_basis_in_eax_': ('wall_x_basis_in_eax_', 0, 2, 3),
    'drawsprite_wall_basis_first_endpoint_x_': ('wall_first_x_', 14, 26, 35),
    'drawsprite_wall_basis_last_endpoint_x_': ('wall_last_x_', 14, 38, 47),
    'drawsprite_wall_basis_first_endpoint_y_': ('wall_first_y_', 14, 28, 30),
    'drawsprite_wall_basis_last_endpoint_y_': ('wall_last_y_', 15, 38, 48),
    'drawsprite_wall_basis_right_depth_inputs_': ('wall_right_depth_', 19, 49, 51),
    'drawsprite_wall_basis_left_depth_gate_': ('wall_depth_gate_', 9, 15, 38),
    'drawsprite_wall_basis_right_depth_gate_': ('wall_depth_gate_', 17, 19, 38),
    'drawsprite_wall_basis_left_side_inputs_': ('wall_left_side_', 19, 41, 51),
    'drawsprite_wall_basis_right_side_inputs_': ('wall_right_side_', 19, 45, 47),
    'drawsprite_wall_basis_right_side_negate_': ('wall_left_side_', 39, 41, 51),
})
DATA_OFFSETS.update({
    '_tile_widths': 0x1f2020,
    '_sine_table': 0x2300a0,
    '_view_x': 0x286ad0,
    '_view_y': 0x286ad4,
})
LEAF_CONTEXT_SHA256.update({
    'is_wall_sprite_': '74d2bd7c24f22165ee8c0661cf4b81064a16dc5176fa560eeaae9a493ab6c805',
    'wall_x_flip_': '10ebe625f061598acecf3cb756abfc12b295d0e9839c58acaaedb8020b12d6db',
    'wall_y_flip_': 'd468825a14532d420725bfb164fbbac137af1e79401d2d39b6eb0a14bb12eedc',
    'invert_wall_x_': '9a1f68c6600bc1a5ca95881a289939a69f7b38fb2f044b03592f9416e51a7ba0',
    'invert_wall_y_': '0b4f6399565258d35bc586ec723323e864961a84ca66786bc119144fbe8cf82e',
    'wall_width_inputs_': '73391391a21915e4a71dc9d8c36cd28c0190fcddb3d410863c00596807dde893',
    'clear_wall_repeat_': 'f2f448ea8407f5bbb2c20c7df1c2a4226ed02efccfd738624b5fc3e86c0da23a',
    'store_wall_width_': '84890b5a9ab3ba72d14183d4797b8a15bfa97d6d738852a61233a4e54c48e6b9',
    'wall_height_inputs_': 'd9aced0dc7a5c8b2533753145f5ad29939da8a8f8f14414f7331484d745cf99c',
    'wall_x_basis_': 'e3efd594aee68998276a86f3dab382bec13e420e85690e7e745b1fc416306820',
    'wall_y_basis_': '01dd381dd2a70b33aff6e0d520cb7789ad8cf4ed3e30ab2404ef4299e340655a',
    'wall_half_width_': '1c2f6ca886090e7bab62351b6d6a8549947c6fdeccfa1d29c94bc3c4543e0b22',
    'wall_center_offset_': 'b4b8983a37f0fdd285cebf25e4ba5d2cee1b87c2642de3710f03843e8e564a8a',
    'wall_view_x_': '122e524c6092f0af7b1c62917c6ffe2facf2f1cd15d0f31e3b376e188555facd',
    'wall_x_offset_in_ebx_': 'cd7da1d38deb290eda581efc7f959a0327e17c5d1511ed9b91c397cb22467b02',
    'wall_x_delta_in_esi_': 'fd514a9c469c11bbc15aca7e1bee53382e509df1f84b6c78a46865273a57c6f7',
    'wall_x_basis_in_eax_': 'b7fe494801ddec5193193abd8d564874b127e17fa0864df0bc1698d4f17b3c54',
    'wall_first_x_': 'ecb42509e5c0ac8a56b0cb063f5a6c37d8715f5dcb6d47789e1610bba2397873',
    'wall_last_x_': 'b6ed719ff58a76927c544136b2d49ffb9d8350bf73a25e395f9b9f72bbd6d87f',
    'wall_first_y_': '8b9ae3a6a06c640e235d528558d81c7362ef935ad6ad3bd0e658455e83d7b33f',
    'wall_last_y_': 'b11de1687fe9ce25bc76b2506da6487b89c2e11a535b59edc3918ef6920acef0',
    'wall_right_depth_': 'b65fef946fd4d5a2a90ff7a29970e56ea17ff02770a8e0770b5ba261ad3dd373',
    'wall_depth_gate_': '3756f124c11520c199e1c422afd211dac6d06e7d683760f0c487bd77367bd802',
    'wall_left_side_': 'f4296372c2c6fa3e3fab08ec3a6cdc73c7b3d9e3b13d2e1daddd4ad29b777e74',
    'wall_right_side_': '43c55e52a5f17644a6d4ccd0071d49f0d25f5d30434dceebb84bc1282ef687f6',
})
LEAF_CONTEXT_FIXUPS.update({
    'wall_width_inputs_': {38: ('_tile_widths', False, 0)},
    'wall_height_inputs_': {21: ('_tile_heights', False, 0)},
    'wall_x_basis_': {22: ('_sine_table', False, 0)},
    'wall_y_basis_': {16: ('_sine_table', False, 0)},
    'wall_view_x_': {3: ('_view_x', False, 0)},
    'wall_last_x_': {16: ('_view_y', False, 0)},
    'wall_last_y_': {17: ('_view_ray_y', False, 0), 23: ('_view_ray_x', False, 0)},
    'wall_right_depth_': {25: ('_view_ray_y', False, 0), 31: ('_view_ray_x', False, 0)},
    'wall_left_side_': {29: ('_view_ray_y', False, 0), 35: ('_view_ray_x', False, 0)},
    'wall_right_side_': {25: ('_view_ray_y', False, 0), 31: ('_view_ray_x', False, 0)},
})
drawsprite_wall_basis_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 138, 4, 9, False, [1, 2], [2, 1], 0, '_tile_widths'],
        [1, 190, 4, 9, False, [1, 2], [2, 2], 0, '_tile_heights'],
        [1, 232, 4, 9, False, [1, 2], [2, 3], 0, '_sine_table'],
        [1, 258, 4, 9, False, [1, 2], [2, 3], 0, '_sine_table'],
        [1, 300, 4, 9, False, [1, 2], [2, 4], 0, '_view_x'],
        [1, 370, 4, 9, False, [1, 2], [2, 5], 0, '_view_y'],
        [1, 448, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_y'],
        [1, 454, 4, 9, False, [1, 2], [2, 7], 0, '_view_ray_x'],
        [1, 504, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_y'],
        [1, 510, 4, 9, False, [1, 2], [2, 7], 0, '_view_ray_x'],
        [1, 597, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_y'],
        [1, 603, 4, 9, False, [1, 2], [2, 7], 0, '_view_ray_x'],
        [1, 644, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_y'],
        [1, 650, 4, 9, False, [1, 2], [2, 7], 0, '_view_ray_x'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'is_wall_sprite_',
    'wall_x_flip_',
    'wall_y_flip_',
    'invert_wall_x_',
    'invert_wall_y_',
    'wall_width_inputs_',
    'clear_wall_repeat_',
    'store_wall_width_',
    'wall_height_inputs_',
    'wall_x_basis_',
    'wall_y_basis_',
    'wall_half_width_',
    'wall_center_offset_',
    'wall_view_x_',
    'wall_x_offset_in_ebx_',
    'wall_x_delta_in_esi_',
    'wall_x_basis_in_eax_',
    'wall_first_x_',
    'wall_last_x_',
    'wall_first_y_',
    'wall_last_y_',
    'wall_right_depth_',
    'wall_depth_gate_',
    'wall_left_side_',
    'wall_right_side_',
), drawsprite_wall_basis_records))

LEAVES.update({
    'drawsprite_wall_winding_load_endpoints_': (0x738d2, 12),
    'drawsprite_wall_winding_right_side_in_ebp_': (0x738de, 2),
    'drawsprite_wall_winding_publish_right_side_': (0x738e0, 15),
    'drawsprite_wall_winding_first_camera_y_': (0x738ef, 11),
    'drawsprite_wall_winding_clear_swap_byte_': (0x738fa, 2),
    'drawsprite_wall_winding_finish_rebase_': (0x738fc, 32),
    'drawsprite_wall_winding_winding_inputs_': (0x7391c, 15),
    'drawsprite_wall_winding_winding_test_': (0x73936, 2),
    'drawsprite_wall_winding_one_sided_test_': (0x7393a, 5),
    'drawsprite_wall_winding_swap_endpoint_pairs_': (0x73945, 81),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_winding_load_endpoints_': ('load_wall_endpoints_', 22, 34, 43),
    'drawsprite_wall_winding_right_side_in_ebp_': ('right_side_in_ebp_', 0, 2, 3),
    'drawsprite_wall_winding_publish_right_side_': ('rebase_first_wall_point_', 14, 29, 51),
    'drawsprite_wall_winding_first_camera_y_': ('rebase_first_wall_point_', 31, 42, 51),
    'drawsprite_wall_winding_clear_swap_byte_': ('clear_wall_swap_byte_', 0, 2, 3),
    'drawsprite_wall_winding_finish_rebase_': ('rebase_last_wall_point_', 13, 45, 55),
    'drawsprite_wall_winding_winding_inputs_': ('wall_cross_inputs_', 14, 29, 31),
    'drawsprite_wall_winding_winding_test_': ('wall_winding_gate_', 0, 2, 11),
    'drawsprite_wall_winding_one_sided_test_': ('wall_one_sided_', 13, 18, 28),
    'drawsprite_wall_winding_swap_endpoint_pairs_': ('swap_wall_endpoints_', 18, 99, 108),
})
LEAF_CONTEXT_SHA256.update({
    'load_wall_endpoints_': '5181252ab7efa3ee5554cf71a4509e1e3dd30ec15c4785725b0f259963a6a88a',
    'right_side_in_ebp_': '359e6298f21bf83748fc2ee332826794426d7ec0dc9005e4e437248c07bc7c66',
    'rebase_first_wall_point_': '23650c15e67e64a3b1c73d1c43b613840df600170a7e0036d29fd7d6a47a113c',
    'clear_wall_swap_byte_': '5b75636308adf78b341e093fa86abeec3bbad09c574e8c4b3883bd21f2619d23',
    'rebase_last_wall_point_': '32a51217acef622f997affaa2fbb1ee26ec3eae72e10c43db5295645553c83dd',
    'wall_cross_inputs_': 'ac04b7777539f7d8fa7956fd3b34aa25c940cc5e537514d5e91d971a09893c5f',
    'wall_winding_gate_': 'c3c40db58573f3e9cad961b04fb6f3dc2400a6728fdf9ea93f421f6529d97bd4',
    'wall_one_sided_': '5a30827f00bf14a88284631594ca62fff7bb1244428c8067e50941662d89ed2a',
    'swap_wall_endpoints_': 'a359e21d45b9a67b3e965dd6c483aedba0338667518f7f4e720d1e1004c0e1f0',
})
LEAF_CONTEXT_FIXUPS.update({
    'rebase_first_wall_point_': {19: ('_view_x', False, 0), 32: ('_view_y', False, 0)},
    'rebase_last_wall_point_': {14: ('_view_x', False, 0), 29: ('_view_y', False, 0)},
})
drawsprite_wall_winding_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 65, 4, 9, False, [1, 2], [2, 1], 0, '_view_x'],
        [1, 78, 4, 9, False, [1, 2], [2, 2], 0, '_view_y'],
        [1, 114, 4, 9, False, [1, 2], [2, 1], 0, '_view_x'],
        [1, 129, 4, 9, False, [1, 2], [2, 2], 0, '_view_y'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'load_wall_endpoints_',
    'right_side_in_ebp_',
    'rebase_first_wall_point_',
    'clear_wall_swap_byte_',
    'rebase_last_wall_point_',
    'wall_cross_inputs_',
    'wall_winding_gate_',
    'wall_one_sided_',
    'swap_wall_endpoints_',
), drawsprite_wall_winding_records))

LEAVES.update({
    'drawsprite_wall_left_left_depth_': (0x73996, 4),
    'drawsprite_wall_left_left_side_': (0x7399a, 4),
    'drawsprite_wall_left_left_edge_test_': (0x7399e, 4),
    'drawsprite_wall_left_left_inside_': (0x739a4, 6),
    'drawsprite_wall_left_left_nonzero_': (0x739b0, 2),
    'drawsprite_wall_left_project_left_inputs_': (0x739b8, 12),
    'drawsprite_wall_left_save_left_projection_': (0x739c8, 15),
    'drawsprite_wall_left_increment_left_projection_': (0x739d9, 9),
    'drawsprite_wall_left_load_left_projection_': (0x739e2, 5),
    'drawsprite_wall_left_viewport_width_': (0x739e7, 6),
    'drawsprite_wall_left_viewport_clamp_test_': (0x739ed, 2),
    'drawsprite_wall_left_clamp_left_projection_': (0x739f1, 8),
    'drawsprite_wall_left_remember_depth_': (0x739f9, 9),
    'drawsprite_wall_left_other_edge_test_': (0x73a04, 12),
    'drawsprite_wall_left_intercept_denominator_': (0x73a16, 26),
    'drawsprite_wall_left_intercept_inputs_': (0x73a36, 19),
    'drawsprite_wall_left_save_left_intersection_': (0x73a4d, 12),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_left_left_depth_': ('frustum_left_edge_', 10, 14, 31),
    'drawsprite_wall_left_left_side_': ('frustum_left_side_', 10, 14, 19),
    'drawsprite_wall_left_left_edge_test_': ('frustum_left_edge_', 14, 18, 31),
    'drawsprite_wall_left_left_inside_': ('frustum_left_inside_', 11, 17, 38),
    'drawsprite_wall_left_left_nonzero_': ('frustum_left_inside_', 19, 21, 38),
    'drawsprite_wall_left_project_left_inputs_': ('frustum_left_project_', 12, 24, 31),
    'drawsprite_wall_left_save_left_projection_': ('save_left_projection_', 1, 16, 26),
    'drawsprite_wall_left_increment_left_projection_': ('increment_left_projection_', 1, 10, 12),
    'drawsprite_wall_left_load_left_projection_': ('left_projection_outside_', 0, 5, 16),
    'drawsprite_wall_left_viewport_width_': ('read_left_projection_width_', 0, 6, 7),
    'drawsprite_wall_left_viewport_clamp_test_': ('left_projection_outside_', 5, 7, 16),
    'drawsprite_wall_left_clamp_left_projection_': ('clamp_left_projection_', 0, 8, 9),
    'drawsprite_wall_left_remember_depth_': ('remember_projected_depth_', 10, 19, 24),
    'drawsprite_wall_left_other_edge_test_': ('frustum_other_edge_', 14, 26, 31),
    'drawsprite_wall_left_intercept_denominator_': ('set_left_intersection_', 15, 41, 56),
    'drawsprite_wall_left_intercept_inputs_': ('left_intersection_inputs_', 15, 34, 39),
    'drawsprite_wall_left_save_left_intersection_': ('save_left_intersection_', 10, 22, 27),
})
LEAF_CONTEXT_SHA256.update({
    'frustum_left_side_': '3af62ba8046e30dee7823e11874ed082cae3eed8225d8c0785e8dc3b1bb1cf8f',
    'frustum_left_edge_': '7ed867bc804e7739cddf19cd6410034e15825369e3d6d30ecfe2364e3ae34243',
    'frustum_left_inside_': 'd9e71de21e67b91268cfb5365c9591f549b73da55e19e7855334128cc1ccd7e7',
    'frustum_left_project_': '27a11690792fa7495ba9483797a28922fa421ababfe15c5e765b4f9a4f50c881',
    'save_left_projection_': '960878ba862a30630d89bf5a2f3ca1ae86229de60459bdd9fb703abde7e0d98d',
    'increment_left_projection_': '5e3c8ebb75258a5576174b91f751e6eefcf8ad0da032955bb9e0b731a9914fee',
    'read_left_projection_width_': '3c401a2c3d927b4f2c7d4b888d039f576ea643ece2da3658be438954c753a3d5',
    'left_projection_outside_': '223b39843958409a21cb3cb221d51d873268a71863bc4f3996040d9ca66abf8e',
    'clamp_left_projection_': '84a0f2573a86a32e14c017591ab7735de2e83dd05227a4cdf1441297716367dd',
    'remember_projected_depth_': 'b09a5318e6e2b7f2b97a0b4540fc953dc258b016a26a772bdea118b7d00db488',
    'frustum_other_edge_': 'b2168ccf841db296f12c7f78aa5f745caa4907728eee33e17d42ddd8a155e7f4',
    'set_left_intersection_': '90a17f15250e530874fc08c520e4ea5ad9afc32f314bb8d4b5ed5789d99a27a6',
    'left_intersection_inputs_': '75429516fd3f32fa6478cbea34f5dafee30338f87e96e71749428dc9f4fac831',
    'save_left_intersection_': 'f33d163f2d5de8db887953bb22073e7bb0ee455d2a81e25df3265ddc6be9175a',
})
LEAF_CONTEXT_FIXUPS.update({
    'frustum_left_project_': {18: ('_half_view_width', False, 0)},
    'save_left_projection_': {3: ('_half_view_width', False, 0), 10: ('_left_screen', False, 0)},
    'increment_left_projection_': {6: ('_left_screen', False, 0)},
    'read_left_projection_width_': {2: ('_viewport_width', False, 0)},
    'left_projection_outside_': {1: ('_left_screen', False, 0)},
    'clamp_left_projection_': {4: ('_left_screen', False, 0)},
    'remember_projected_depth_': {15: ('_left_clip_depth', False, 0)},
    'set_left_intersection_': {31: ('_left_screen', False, 0)},
    'save_left_intersection_': {18: ('_left_clip_depth', False, 0)},
})
drawsprite_wall_left_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 106, 4, 9, False, [1, 2], [2, 1], 0, '_half_view_width'],
        [1, 122, 4, 9, False, [1, 2], [2, 1], 0, '_half_view_width'],
        [1, 129, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 151, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 159, 4, 9, False, [1, 2], [2, 3], 0, '_viewport_width'],
        [1, 165, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 184, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 204, 4, 9, False, [1, 2], [2, 4], 0, '_left_clip_depth'],
        [1, 275, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 357, 4, 9, False, [1, 2], [2, 4], 0, '_left_clip_depth'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'frustum_left_side_',
    'frustum_left_edge_',
    'frustum_left_inside_',
    'frustum_left_project_',
    'save_left_projection_',
    'increment_left_projection_',
    'read_left_projection_width_',
    'left_projection_outside_',
    'clamp_left_projection_',
    'remember_projected_depth_',
    'frustum_other_edge_',
    'set_left_intersection_',
    'left_intersection_inputs_',
    'save_left_intersection_',
), drawsprite_wall_left_records))

DATA_OFFSETS.update({'_left_screen': 0x1c715c, '_left_clip_depth': 0x1cb15c})

LEAVES.update({
    'drawsprite_wall_right_right_edge_gate_': (0x73a59, 10),
    'drawsprite_wall_right_right_outside_': (0x73a65, 10),
    'drawsprite_wall_right_right_nonzero_': (0x73a75, 2),
    'drawsprite_wall_right_right_project_inputs_': (0x73a7d, 12),
    'drawsprite_wall_right_save_right_project_': (0x73a8d, 18),
    'drawsprite_wall_right_round_right_project_': (0x73aa1, 3),
    'drawsprite_wall_right_save_rounded_right_': (0x73aa4, 6),
    'drawsprite_wall_right_right_clamp_test_': (0x73aaa, 13),
    'drawsprite_wall_right_clamp_right_': (0x73ab9, 8),
    'drawsprite_wall_right_save_right_depth_': (0x73ac1, 9),
    'drawsprite_wall_right_opposite_edge_': (0x73acc, 8),
    'drawsprite_wall_right_opposite_edge_compare_': (0x73ad4, 2),
    'drawsprite_wall_right_right_intercept_denominator_': (0x73adc, 29),
    'drawsprite_wall_right_right_intercept_inputs_': (0x73aff, 14),
    'drawsprite_wall_right_save_right_intercept_': (0x73b11, 12),
    'drawsprite_wall_right_left_depth_gate_': (0x73b1d, 10),
    'drawsprite_wall_right_right_depth_gate_': (0x73b2d, 10),
    'drawsprite_wall_right_visible_width_': (0x73b3d, 11),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_right_right_edge_gate_': ('enter_right_edge_', 14, 24, 37),
    'drawsprite_wall_right_right_outside_': ('test_right_edge_', 11, 21, 35),
    'drawsprite_wall_right_right_nonzero_': ('right_depth_nonzero_', 0, 2, 10),
    'drawsprite_wall_right_right_project_inputs_': ('load_right_project_', 12, 24, 31),
    'drawsprite_wall_right_save_right_project_': ('save_right_project_', 11, 29, 43),
    'drawsprite_wall_right_round_right_project_': ('increment_right_projection_', 0, 3, 4),
    'drawsprite_wall_right_save_rounded_right_': ('save_right_column_in_ebp_', 0, 6, 7),
    'drawsprite_wall_right_right_clamp_test_': ('check_right_clamp_', 1, 14, 24),
    'drawsprite_wall_right_clamp_right_': ('clamp_right_column_', 0, 8, 9),
    'drawsprite_wall_right_save_right_depth_': ('remember_right_depth_', 10, 19, 24),
    'drawsprite_wall_right_opposite_edge_': ('test_opposite_side_', 15, 23, 28),
    'drawsprite_wall_right_opposite_edge_compare_': ('test_right_edge_', 19, 21, 35),
    'drawsprite_wall_right_right_intercept_denominator_': ('right_edge_denominator_', 14, 43, 53),
    'drawsprite_wall_right_right_intercept_inputs_': ('right_edge_inputs_', 14, 28, 33),
    'drawsprite_wall_right_save_right_intercept_': ('save_right_edge_', 10, 22, 27),
    'drawsprite_wall_right_left_depth_gate_': ('far_enough_left_', 0, 10, 19),
    'drawsprite_wall_right_right_depth_gate_': ('far_enough_right_', 0, 10, 12),
    'drawsprite_wall_right_visible_width_': ('visible_wall_width_', 0, 11, 16),
})
LEAF_CONTEXT_SHA256.update({
    'enter_right_edge_': 'ac545ab33bdca972bc8b3a0902493741a5f5cd7410757381af5b69122bcc1a25',
    'test_right_edge_': '3901599291db5fa4d9c78a9e39a6335074d676d4d10b4069cc32e42d9026fa04',
    'right_depth_nonzero_': 'e04e87d20fdaff4f7cef4234bcc9e77419c771bfce4a79486a2b72afadb20e62',
    'load_right_project_': '99aa254a121a33865b5b85189df2007d00b6c6057a3ed65ea3e249ac1a414f87',
    'save_right_project_': 'a1f0025aeca49f04647b2a34b5b25c4efafe9119dc8cd79acd81e85772a787b8',
    'increment_right_projection_': 'd0a31170112a0477f23b720381dc16e35ceca28db4dfcd3d069cc56c5ffa8db0',
    'save_right_column_in_ebp_': '9cbc46d7394dc0ee5606c42e86ab0a0edb6901c0d8ebc24f23d8223ba921f841',
    'check_right_clamp_': '5acd626476c669bd89aee44dc9309352837de96fceb196a82fff1d2b7c304b32',
    'clamp_right_column_': 'ca42653bbcd0ee0b4470b58c0bac6ac7891e1f3a86480b56d517de1f3dec4d22',
    'remember_right_depth_': '0d56935d0a5a9e91bb7441706a6285d6bb028b3e095743fac24485a9b5808ec8',
    'test_opposite_side_': '0b96312e12a9cc3b83290c06f07f7f901ea4e52827a7ffa86bcc136f3d5dd7cc',
    'right_edge_denominator_': 'd3f805475c21d9b2fe4404c3246393e2800e2d3508407231312a17a2020aded1',
    'right_edge_inputs_': 'ce197096bc29b8d2e6a388348f336e7ea5beb77f0a28f6317591fc39d177fac2',
    'save_right_edge_': 'f33d163f2d5de8db887953bb22073e7bb0ee455d2a81e25df3265ddc6be9175a',
    'far_enough_left_': 'd6b8d4a8757dfdff174a37bdec8a45ac34f3581a7fdfa9cfc480ce2e0b677739',
    'far_enough_right_': 'fd8c921ee29b5dfa4dad3d33e1e5ecb26ec249aaa9328900eb32009681995eda',
    'visible_wall_width_': '327b6a44765b8710de6a409fc4100eeb883c9bf54229303a96aaf8272234acc5',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_right_project_': {18: ('_half_view_width', False, 0)},
    'save_right_project_': {13: ('_half_view_width', False, 0), 23: ('_right_screen', False, 0)},
    'save_right_column_in_ebp_': {2: ('_right_screen', False, 0)},
    'check_right_clamp_': {2: ('_right_screen', False, 0), 8: ('_viewport_width', False, 0)},
    'clamp_right_column_': {4: ('_right_screen', False, 0)},
    'remember_right_depth_': {15: ('_right_clip_depth', False, 0)},
    'right_edge_denominator_': {15: ('_viewport_width', False, 0), 25: ('_right_screen', False, 0)},
    'save_right_edge_': {18: ('_right_clip_depth', False, 0)},
    'far_enough_left_': {2: ('_left_clip_depth', False, 0)},
    'far_enough_right_': {2: ('_right_clip_depth', False, 0)},
    'visible_wall_width_': {1: ('_left_screen', False, 0), 7: ('_right_screen', False, 0)},
})
drawsprite_wall_right_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 100, 4, 9, False, [1, 2], [2, 1], 0, '_half_view_width'],
        [1, 126, 4, 9, False, [1, 2], [2, 1], 0, '_half_view_width'],
        [1, 136, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 162, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 169, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 175, 4, 9, False, [1, 2], [2, 3], 0, '_viewport_width'],
        [1, 195, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 215, 4, 9, False, [1, 2], [2, 4], 0, '_right_clip_depth'],
        [1, 267, 4, 9, False, [1, 2], [2, 3], 0, '_viewport_width'],
        [1, 277, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 356, 4, 9, False, [1, 2], [2, 4], 0, '_right_clip_depth'],
        [1, 367, 4, 9, False, [1, 2], [2, 5], 0, '_left_clip_depth'],
        [1, 386, 4, 9, False, [1, 2], [2, 4], 0, '_right_clip_depth'],
        [1, 397, 4, 9, False, [1, 2], [2, 6], 0, '_left_screen'],
        [1, 403, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'enter_right_edge_',
    'test_right_edge_',
    'right_depth_nonzero_',
    'load_right_project_',
    'save_right_project_',
    'increment_right_projection_',
    'save_right_column_in_ebp_',
    'check_right_clamp_',
    'clamp_right_column_',
    'remember_right_depth_',
    'test_opposite_side_',
    'right_edge_denominator_',
    'right_edge_inputs_',
    'save_right_edge_',
    'far_enough_left_',
    'far_enough_right_',
    'visible_wall_width_',
), drawsprite_wall_right_records))

LEAVES.update({
    'drawsprite_wall_interpolate_initial_interpolation_': (0x73b4e, 8),
    'drawsprite_wall_interpolate_project_left_side_': (0x73b5c, 19),
    'drawsprite_wall_interpolate_half_view_width_': (0x73b75, 6),
    'drawsprite_wall_interpolate_scaled_side_': (0x73b7b, 2),
    'drawsprite_wall_interpolate_left_column_delta_': (0x73b7d, 11),
    'drawsprite_wall_interpolate_subtract_left_projection_': (0x73b8e, 2),
    'drawsprite_wall_interpolate_numerator_and_depth_': (0x73b90, 23),
    'drawsprite_wall_interpolate_steps_and_side_delta_': (0x73ba7, 30),
    'drawsprite_wall_interpolate_second_left_delta_': (0x73bcb, 22),
    'drawsprite_wall_interpolate_end_column_and_reciprocal_': (0x73be7, 16),
    'drawsprite_wall_interpolate_store_reciprocal_': (0x73bf7, 5),
    'drawsprite_wall_interpolate_load_integer_': (0x73bfc, 6),
    'drawsprite_wall_interpolate_sign_carry_': (0x73c02, 2),
    'drawsprite_wall_interpolate_store_float_': (0x73c04, 6),
    'drawsprite_wall_interpolate_table_lookup_': (0x73c0c, 30),
    'drawsprite_wall_interpolate_table_shift_': (0x73c2a, 2),
    'drawsprite_wall_interpolate_sign_and_numerator_': (0x73c2c, 8),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_interpolate_initial_interpolation_': ('initial_wall_interpolation_', 17, 25, 33),
    'drawsprite_wall_interpolate_project_left_side_': ('project_wall_left_side_', 14, 33, 42),
    'drawsprite_wall_interpolate_half_view_width_': ('half_width_in_ebp_', 0, 6, 7),
    'drawsprite_wall_interpolate_scaled_side_': ('wall_left_column_delta_', 8, 10, 38),
    'drawsprite_wall_interpolate_left_column_delta_': ('wall_left_column_delta_', 18, 29, 38),
    'drawsprite_wall_interpolate_subtract_left_projection_': ('subtract_wall_delta_', 0, 2, 3),
    'drawsprite_wall_interpolate_numerator_and_depth_': ('wall_numerator_and_depth_', 27, 50, 60),
    'drawsprite_wall_interpolate_steps_and_side_delta_': ('wall_steps_and_side_delta_', 19, 49, 57),
    'drawsprite_wall_interpolate_second_left_delta_': ('second_left_column_delta_', 20, 42, 52),
    'drawsprite_wall_interpolate_end_column_and_reciprocal_': ('publish_reciprocal_', 10, 26, 37),
    'drawsprite_wall_interpolate_store_reciprocal_': ('store_reciprocal_', 0, 5, 6),
    'drawsprite_wall_interpolate_load_integer_': ('convert_reciprocal_', 0, 6, 13),
    'drawsprite_wall_interpolate_sign_carry_': ('reciprocal_sign_shift_', 0, 2, 3),
    'drawsprite_wall_interpolate_store_float_': ('convert_reciprocal_', 6, 12, 13),
    'drawsprite_wall_interpolate_table_lookup_': ('lookup_wall_reciprocal_', 1, 31, 33),
    'drawsprite_wall_interpolate_table_shift_': ('wall_reciprocal_shift_', 3, 5, 6),
    'drawsprite_wall_interpolate_sign_and_numerator_': ('reciprocal_sign_and_numerator_', 19, 27, 35),
})
LEAF_CONTEXT_SHA256.update({
    'initial_wall_interpolation_': '92b3f10f176970c23769e170f2c21197afa9056d1e3342303a35f925dd2c960f',
    'project_wall_left_side_': '03e4623c802e095ab6ea74814cf7c55336f5e028f1f8db63a18f9e605fe3f27b',
    'half_width_in_ebp_': '3c401a2c3d927b4f2c7d4b888d039f576ea643ece2da3658be438954c753a3d5',
    'wall_left_column_delta_': 'ce2446f5773a622f542c5f0d5bc87353b515fd0b4c59f3f29d64f619445deb11',
    'wall_numerator_and_depth_': '5e2952984d1c0b50a4d2549c71d2ec960bc279634d4a5f8bb9b11bf93527dfe1',
    'wall_steps_and_side_delta_': 'c1b242995c33c99dd3bdd00cce3a994567fae4e20ecc2815a4888ccf87ad1cad',
    'second_left_column_delta_': 'e5f981683c25f892b43c72050856cf015ea25c3fde9efd24ecb341d38bdbba06',
    'publish_reciprocal_': 'b6d9a0ff603a43d6a4f4a4139434bf5b322f8e09572ac51d334eb6938b01ddd0',
    'subtract_wall_delta_': '25076f1e4672050f969fc74f389a015a01a04ed6146a1577ccbcc84ff159c64f',
    'store_reciprocal_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'convert_reciprocal_': '86ad3dce95f34057373523d73eb1c73de7bb1204a750e97a10adbbd99ad0a679',
    'reciprocal_sign_shift_': 'bab53e3412bc0dd7cdb9f8e81073e207d3e1fc8e6a19a7a354275042832ba0c8',
    'lookup_wall_reciprocal_': '9b8d045c150c17d3d8fdccc80f33a6c6bda45ceaf450879f82374c553f2256dc',
    'reciprocal_sign_and_numerator_': '363758bf1926c9131aa7b02e5f0c67c67fd9dfb46008c125a29140ab13deb75d',
    'wall_reciprocal_shift_': 'b87ad900194d4b108e1ef06722f054c2217288e63c05e2caa54e379c6195ee08',
})
LEAF_CONTEXT_FIXUPS.update({
    'project_wall_left_side_': {16: ('_viewport_width', False, 0)},
    'half_width_in_ebp_': {2: ('_half_view_width', False, 0)},
    'wall_left_column_delta_': {19: ('_left_screen', False, 0)},
    'wall_steps_and_side_delta_': {36: ('_viewport_width', False, 0)},
    'second_left_column_delta_': {22: ('_half_view_width', False, 0), 29: ('_left_screen', False, 0)},
    'publish_reciprocal_': {13: ('_right_screen', False, 0), 28: ('_reciprocal_argument', False, 0)},
    'store_reciprocal_': {1: ('_reciprocal_argument', False, 0)},
    'convert_reciprocal_': {2: ('_reciprocal_argument', False, 0), 8: ('_reciprocal_argument', False, 0)},
    'lookup_wall_reciprocal_': {2: ('_reciprocal_argument', False, 0), 27: ('_wall_reciprocal_table', False, 0)},
})
drawsprite_wall_interpolate_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 49, 4, 9, False, [1, 2], [2, 1], 0, '_viewport_width'],
        [1, 77, 4, 9, False, [1, 2], [2, 2], 0, '_half_view_width'],
        [1, 101, 4, 9, False, [1, 2], [2, 3], 0, '_left_screen'],
        [1, 216, 4, 9, False, [1, 2], [2, 1], 0, '_viewport_width'],
        [1, 259, 4, 9, False, [1, 2], [2, 2], 0, '_half_view_width'],
        [1, 266, 4, 9, False, [1, 2], [2, 3], 0, '_left_screen'],
        [1, 302, 4, 9, False, [1, 2], [2, 4], 0, '_right_screen'],
        [1, 317, 4, 9, False, [1, 2], [2, 5], 0, '_reciprocal_argument'],
        [1, 330, 4, 9, False, [1, 2], [2, 5], 0, '_reciprocal_argument'],
        [1, 337, 4, 9, False, [1, 2], [2, 5], 0, '_reciprocal_argument'],
        [1, 343, 4, 9, False, [1, 2], [2, 5], 0, '_reciprocal_argument'],
        [1, 353, 4, 9, False, [1, 2], [2, 5], 0, '_reciprocal_argument'],
        [1, 378, 4, 9, False, [1, 2], [2, 6], 0, '_wall_reciprocal_table'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'initial_wall_interpolation_',
    'project_wall_left_side_',
    'half_width_in_ebp_',
    'wall_left_column_delta_',
    'wall_numerator_and_depth_',
    'wall_steps_and_side_delta_',
    'second_left_column_delta_',
    'publish_reciprocal_',
    'subtract_wall_delta_',
    'store_reciprocal_',
    'convert_reciprocal_',
    'reciprocal_sign_shift_',
    'lookup_wall_reciprocal_',
    'reciprocal_sign_and_numerator_',
    'wall_reciprocal_shift_',
), drawsprite_wall_interpolate_records))

DATA_OFFSETS.update({
    '_right_screen': 0x1c515c,
    '_right_clip_depth': 0x1c915c,
    '_reciprocal_argument': 0x286b20,
    '_wall_reciprocal_table': 0x1d3160,
})

LEAVES.update({
    'drawsprite_wall_column_loop_initial_sample_': (0x73c3a, 12),
    'drawsprite_wall_column_loop_first_group_end_': (0x73c46, 3),
    'drawsprite_wall_column_loop_first_texture_store_': (0x73c49, 7),
    'drawsprite_wall_column_loop_step_reciprocal_': (0x73c55, 22),
    'drawsprite_wall_column_loop_reciprocal_argument_': (0x73c6b, 2),
    'drawsprite_wall_column_loop_store_numerator_': (0x73ca6, 6),
    'drawsprite_wall_column_loop_fourth_column_': (0x73cb2, 15),
    'drawsprite_wall_column_loop_second_column_': (0x73cc1, 23),
    'drawsprite_wall_column_loop_midpoint_': (0x73cd8, 2),
    'drawsprite_wall_column_loop_first_column_': (0x73cda, 13),
    'drawsprite_wall_column_loop_third_column_inputs_': (0x73ce7, 9),
    'drawsprite_wall_column_loop_advance_four_': (0x73cf0, 3),
    'drawsprite_wall_column_loop_third_column_': (0x73cf3, 10),
    'drawsprite_wall_column_loop_loop_guard_': (0x73cfd, 4),
    'drawsprite_wall_column_loop_first_clamp_guard_': (0x73d07, 15),
    'drawsprite_wall_column_loop_clamp_first_': (0x73d18, 8),
    'drawsprite_wall_column_loop_last_clamp_guard_': (0x73d20, 19),
    'drawsprite_wall_column_loop_clamp_last_': (0x73d35, 9),
    'drawsprite_wall_column_loop_x_flip_bit_': (0x73d3e, 12),
    'drawsprite_wall_column_loop_mirror_predicate_': (0x73d4a, 21),
    'drawsprite_wall_column_loop_mirror_width_': (0x73d61, 4),
    'drawsprite_wall_column_loop_mirror_first_': (0x73d65, 6),
    'drawsprite_wall_column_loop_mirror_limit_': (0x73d6b, 11),
    'drawsprite_wall_column_loop_mirror_sample_': (0x73d78, 11),
    'drawsprite_wall_column_loop_mirror_advance_': (0x73d83, 1),
    'drawsprite_wall_column_loop_mirror_subtract_': (0x73d84, 2),
    'drawsprite_wall_column_loop_mirror_store_': (0x73d86, 7),
    'drawsprite_wall_column_loop_mirror_guard_': (0x73d8d, 2),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_column_loop_initial_sample_': ('first_texture_sample_', 2, 14, 24),
    'drawsprite_wall_column_loop_first_group_end_': ('first_four_column_end_', 0, 3, 4),
    'drawsprite_wall_column_loop_first_texture_store_': ('first_texture_sample_', 14, 21, 24),
    'drawsprite_wall_column_loop_step_reciprocal_': ('step_wall_reciprocal_', 30, 52, 61),
    'drawsprite_wall_column_loop_reciprocal_argument_': ('restore_reciprocal_argument_', 0, 2, 3),
    'drawsprite_wall_column_loop_store_numerator_': ('store_wall_numerator_', 9, 15, 23),
    'drawsprite_wall_column_loop_fourth_column_': ('store_fourth_column_', 10, 25, 34),
    'drawsprite_wall_column_loop_second_column_': ('store_second_interpolated_column_', 13, 36, 45),
    'drawsprite_wall_column_loop_midpoint_': ('load_midpoint_in_ebx_', 0, 2, 3),
    'drawsprite_wall_column_loop_first_column_': ('store_first_interpolated_column_', 12, 25, 33),
    'drawsprite_wall_column_loop_third_column_inputs_': ('prepare_third_interpolated_column_', 15, 24, 34),
    'drawsprite_wall_column_loop_advance_four_': ('advance_four_columns_', 0, 3, 4),
    'drawsprite_wall_column_loop_third_column_': ('store_third_interpolated_column_', 0, 10, 11),
    'drawsprite_wall_column_loop_loop_guard_': ('more_wall_columns_', 13, 17, 33),
    'drawsprite_wall_column_loop_first_clamp_guard_': ('first_column_in_range_', 0, 15, 24),
    'drawsprite_wall_column_loop_clamp_first_': ('clamp_first_wall_column_', 1, 9, 11),
    'drawsprite_wall_column_loop_last_clamp_guard_': ('last_column_in_range_', 14, 33, 50),
    'drawsprite_wall_column_loop_clamp_last_': ('clamp_last_wall_column_', 0, 9, 10),
    'drawsprite_wall_column_loop_x_flip_bit_': ('wall_x_flip_bit_', 13, 25, 30),
    'drawsprite_wall_column_loop_mirror_predicate_': ('wall_columns_mirrored_', 16, 37, 50),
    'drawsprite_wall_column_loop_mirror_width_': ('wall_mirror_limit_', 14, 18, 38),
    'drawsprite_wall_column_loop_mirror_first_': ('wall_mirror_first_column_', 0, 6, 7),
    'drawsprite_wall_column_loop_mirror_limit_': ('wall_mirror_limit_', 18, 29, 38),
    'drawsprite_wall_column_loop_mirror_sample_': ('reverse_wall_column_', 15, 26, 45),
    'drawsprite_wall_column_loop_mirror_advance_': ('wall_next_column_', 0, 1, 2),
    'drawsprite_wall_column_loop_mirror_subtract_': ('reverse_wall_column_', 26, 28, 45),
    'drawsprite_wall_column_loop_mirror_store_': ('store_reversed_wall_column_', 0, 7, 8),
    'drawsprite_wall_column_loop_mirror_guard_': ('finish_wall_mirror_', 0, 2, 10),
})
LEAF_CONTEXT_SHA256.update({
    'first_texture_sample_': '9420325923c1a1f397e951af1ef907bfdecbd19db0d7476adfebc82de0c0f047',
    'first_four_column_end_': 'f92a4d43dce0860ae2a23a9a4e0c8f50ab6e82854936e0998a9bf8f1a7b65424',
    'step_wall_reciprocal_': '8cfcd81ae6ef1ad4efd7c433e9615f8af69f2fbe23f3d62a5df57c62c54205e5',
    'store_wall_numerator_': 'cd733dd40dc6fa99607e55f7d5553dcb8aaf775304c8df1f9063d8f087c0e5c9',
    'store_fourth_column_': '5cd70d4d249d7b24dd39af7802073d7d173bec2a4eec9d9e39ab97ab4db14a5f',
    'store_second_interpolated_column_': '2c0830734bf9dcee5fed8ca8b5f776c7bf76194962898b35d42b09505c87bed6',
    'store_first_interpolated_column_': 'f499312fdcdaa793afad4f915f78130c5841d3563e37de6b067b1c97e04d9a8b',
    'prepare_third_interpolated_column_': '533412d6a8f7d509e4bacb106154a2d785401f79d58380bbdfba06c8968e7529',
    'advance_four_columns_': 'f80c8c9a5d523adc2c6ea369bbe317d09ce7cb1055eae4d9291e183a704f5e18',
    'store_third_interpolated_column_': '06709d9353aaf861ad9703bf75a8aa853c1abfc19c2aa007a70e6403e5da0517',
    'more_wall_columns_': 'e6200af408e77050ac2458a32a9fbc6d8463b1b71d16f128c4176e35ba093386',
    'first_column_in_range_': 'd4fe9b72add61db8e8265bb05f264c3cdb3b5d5c505d59257c2d30b02b85e12a',
    'clamp_first_wall_column_': '72a8e436324bf4c58727d2109f1e2ca0ab4efe973e5c8e46f5f4e29ed11f72f7',
    'last_column_in_range_': 'ec67f5cd1f64032f20d20e68708abc53e12345ff1ae2be957a582a2a70f24994',
    'clamp_last_wall_column_': 'e4878c5fbc8e6baa7031858893200fb2863ff3beb815a5306b7d490963f5e3e6',
    'wall_x_flip_bit_': '06281eb63beddb4316452a9bdacd4c56d3b55ea6e7111f533d477e937769b44e',
    'wall_columns_mirrored_': '4eed3d9044f8af02ed3b5c70b78e97e010b90ae12f04ea95654326101f4e653b',
    'wall_mirror_first_column_': '3c401a2c3d927b4f2c7d4b888d039f576ea643ece2da3658be438954c753a3d5',
    'wall_mirror_limit_': '7ba1aa5bf3201dd16154d2620f275af86adfe76709f9b14cfea78e5305ecb918',
    'reverse_wall_column_': '1bc397aee590209e5e7f3726d0e2c6b19a3294e1edb753ab0b5df44a25b6f1d8',
    'finish_wall_mirror_': 'a5348325024db2d72207f28a0bebc2ca5b20a01985b82fad975e6e82f1e10e84',
    'restore_reciprocal_argument_': 'b7fe494801ddec5193193abd8d564874b127e17fa0864df0bc1698d4f17b3c54',
    'wall_next_column_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
    'store_reversed_wall_column_': 'b521abc96080a1702d3b59e0bbb7dbb74a100ea24e298e2f03c468dc26579706',
    'load_midpoint_in_ebx_': '893895e09a4b3955b9e6f386b5da3cb3b99ecb926d4e11f0d257729ae2382a91',
})
LEAF_CONTEXT_FIXUPS.update({
    'first_texture_sample_': {7: ('_left_screen', False, 0), 17: ('_texture_columns', False, 0)},
    'store_fourth_column_': {21: ('_texture_columns', False, 0)},
    'store_second_interpolated_column_': {32: ('_texture_two_back', False, 0)},
    'store_first_interpolated_column_': {21: ('_texture_three_back', False, 0)},
    'store_third_interpolated_column_': {6: ('_texture_five_back', False, 0)},
    'first_column_in_range_': {1: ('_left_screen', False, 0), 10: ('_texture_columns', False, 0)},
    'clamp_first_wall_column_': {5: ('_texture_columns', False, 0)},
    'last_column_in_range_': {16: ('_right_screen', False, 0), 29: ('_texture_columns', False, 0)},
    'clamp_last_wall_column_': {5: ('_texture_columns', False, 0)},
    'wall_mirror_first_column_': {2: ('_left_screen', False, 0)},
    'wall_mirror_limit_': {21: ('_right_screen', False, 0)},
    'reverse_wall_column_': {22: ('_texture_columns', False, 0), 31: ('_texture_previous', False, 4)},
    'store_reversed_wall_column_': {3: ('_texture_previous', False, 0)},
})
drawsprite_wall_column_loop_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 7, 4, 9, False, [1, 2], [2, 1], 0, '_left_screen'],
        [1, 17, 4, 9, False, [1, 2], [2, 2], 0, '_texture_columns'],
        [1, 133, 4, 9, False, [1, 2], [2, 2], 0, '_texture_columns'],
        [1, 178, 4, 9, False, [1, 2], [2, 3], 0, '_texture_two_back'],
        [1, 212, 4, 9, False, [1, 2], [2, 4], 0, '_texture_three_back'],
        [1, 268, 4, 9, False, [1, 2], [2, 5], 0, '_texture_five_back'],
        [1, 307, 4, 9, False, [1, 2], [2, 1], 0, '_left_screen'],
        [1, 316, 4, 9, False, [1, 2], [2, 2], 0, '_texture_columns'],
        [1, 335, 4, 9, False, [1, 2], [2, 2], 0, '_texture_columns'],
        [1, 357, 4, 9, False, [1, 2], [2, 6], 0, '_right_screen'],
        [1, 370, 4, 9, False, [1, 2], [2, 2], 0, '_texture_columns'],
        [1, 396, 4, 9, False, [1, 2], [2, 2], 0, '_texture_columns'],
        [1, 483, 4, 9, False, [1, 2], [2, 1], 0, '_left_screen'],
        [1, 509, 4, 9, False, [1, 2], [2, 6], 0, '_right_screen'],
        [1, 548, 4, 9, False, [1, 2], [2, 2], 0, '_texture_columns'],
        [1, 557, 4, 9, False, [1, 2], [2, 7], 0, '_texture_previous'],
        [1, 589, 4, 9, False, [1, 2], [2, 7], 0, '_texture_previous'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'first_texture_sample_',
    'first_four_column_end_',
    'step_wall_reciprocal_',
    'store_wall_numerator_',
    'store_fourth_column_',
    'store_second_interpolated_column_',
    'store_first_interpolated_column_',
    'prepare_third_interpolated_column_',
    'advance_four_columns_',
    'store_third_interpolated_column_',
    'more_wall_columns_',
    'first_column_in_range_',
    'clamp_first_wall_column_',
    'last_column_in_range_',
    'clamp_last_wall_column_',
    'wall_x_flip_bit_',
    'wall_columns_mirrored_',
    'wall_mirror_first_column_',
    'wall_mirror_limit_',
    'reverse_wall_column_',
    'finish_wall_mirror_',
    'restore_reciprocal_argument_',
    'wall_next_column_',
    'store_reversed_wall_column_',
    'load_midpoint_in_ebx_',
), drawsprite_wall_column_loop_records))


# Reuse the checked reciprocal slices at the loop placement.
LEAVES['drawsprite_wall_loop_store_reciprocal_'] = (0x73c6d, 5)
LEAF_CODE_SLICES['drawsprite_wall_loop_store_reciprocal_'] = ('store_reciprocal_', 0, 5, 6)
LEAVES['drawsprite_wall_loop_load_integer_'] = (0x73c72, 6)
LEAF_CODE_SLICES['drawsprite_wall_loop_load_integer_'] = ('convert_reciprocal_', 0, 6, 13)
LEAVES['drawsprite_wall_loop_sign_carry_'] = (0x73c78, 2)
LEAF_CODE_SLICES['drawsprite_wall_loop_sign_carry_'] = ('reciprocal_sign_shift_', 0, 2, 3)
LEAVES['drawsprite_wall_loop_store_float_'] = (0x73c7a, 6)
LEAF_CODE_SLICES['drawsprite_wall_loop_store_float_'] = ('convert_reciprocal_', 6, 12, 13)
LEAVES['drawsprite_wall_loop_table_lookup_'] = (0x73c82, 30)
LEAF_CODE_SLICES['drawsprite_wall_loop_table_lookup_'] = ('lookup_wall_reciprocal_', 1, 31, 33)
LEAVES['drawsprite_wall_loop_table_shift_'] = (0x73ca0, 2)
LEAF_CODE_SLICES['drawsprite_wall_loop_table_shift_'] = ('wall_reciprocal_shift_', 3, 5, 6)
LEAVES['drawsprite_wall_loop_sign_and_numerator_'] = (0x73ca2, 4)
LEAF_CODE_SLICES['drawsprite_wall_loop_sign_and_numerator_'] = ('reciprocal_sign_and_numerator_', 19, 23, 35)
DATA_OFFSETS.update({
    '_texture_previous': 0x19914c,
    '_texture_two_back': 0x199148,
    '_texture_three_back': 0x199144,
    '_texture_five_back': 0x19913c,
})

LEAVES.update({
    'drawsprite_wall_vertical_publish_depths_': (0x73d91, 42),
    'drawsprite_wall_vertical_first_projection_numerator_': (0x73dbb, 13),
    'drawsprite_wall_vertical_second_clip_depth_': (0x73dca, 6),
    'drawsprite_wall_vertical_first_scale_ecx_': (0x73dd0, 2),
    'drawsprite_wall_vertical_first_scale_esi_': (0x73dd2, 2),
    'drawsprite_wall_vertical_second_projection_numerator_': (0x73dd4, 13),
    'drawsprite_wall_vertical_depth_step_': (0x73de3, 24),
    'drawsprite_wall_vertical_depth_step_edi_': (0x73dfd, 2),
    'drawsprite_wall_vertical_origin_inputs_': (0x73dff, 19),
    'drawsprite_wall_vertical_origin_sprite_ebp_': (0x73e12, 4),
    'drawsprite_wall_vertical_origin_z_ebp_': (0x73e16, 3),
    'drawsprite_wall_vertical_origin_units_': (0x73e19, 3),
    'drawsprite_wall_vertical_origin_offset_': (0x73e20, 2),
    'drawsprite_wall_vertical_bottom_ecx_': (0x73f31, 4),
    'drawsprite_wall_vertical_scale_edx_': (0x73f35, 2),
    'drawsprite_wall_vertical_normal_scale_': (0x73f37, 23),
    'drawsprite_wall_vertical_flipped_scale_': (0x73f59, 33),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_vertical_publish_depths_': ('publish_wall_depth_', 25, 67, 77),
    'drawsprite_wall_vertical_first_projection_numerator_': ('wall_projection_numerator_', 1, 14, 16),
    'drawsprite_wall_vertical_second_clip_depth_': ('stage_first_depth_result_', 3, 9, 17),
    'drawsprite_wall_vertical_first_scale_ecx_': ('stage_first_depth_result_', 11, 13, 17),
    'drawsprite_wall_vertical_first_scale_esi_': ('stage_first_depth_result_', 9, 11, 17),
    'drawsprite_wall_vertical_second_projection_numerator_': ('wall_projection_numerator_', 1, 14, 16),
    'drawsprite_wall_vertical_depth_step_': ('wall_depth_step_', 3, 27, 31),
    'drawsprite_wall_vertical_depth_step_edi_': ('wall_depth_step_in_edi_', 0, 2, 3),
    'drawsprite_wall_vertical_origin_inputs_': ('wall_z_origin_inputs_', 21, 40, 49),
    'drawsprite_wall_vertical_origin_sprite_ebp_': ('wall_origin_sprite_in_ebp_', 13, 17, 22),
    'drawsprite_wall_vertical_origin_z_ebp_': ('wall_origin_z_in_ebp_', 0, 3, 4),
    'drawsprite_wall_vertical_origin_units_': ('wall_z_units_', 0, 3, 4),
    'drawsprite_wall_vertical_origin_offset_': ('wall_subtract_z_offset_', 0, 2, 3),
    'drawsprite_wall_vertical_bottom_ecx_': ('wall_normal_z_scale_', 16, 20, 45),
    'drawsprite_wall_vertical_scale_edx_': ('wall_normal_z_scale_', 8, 10, 45),
    'drawsprite_wall_vertical_normal_scale_': ('wall_normal_z_scale_', 20, 43, 45),
    'drawsprite_wall_vertical_flipped_scale_': ('wall_flipped_z_scale_', 0, 33, 34),
})
LEAF_CONTEXT_SHA256.update({
    'publish_wall_depth_': '204cfe8e170d918cb20f5a4fffcebe6c93df6c3a8925b3b82e5b21ba6bb716f8',
    'wall_projection_numerator_': 'd982929935fec58a513536390fa6c590a38558da065c2b0212eb97b34367a156',
    'stage_first_depth_result_': 'dda97735e554d52872b1bf47e724c611de68da215655973f6f27e248c3a1a017',
    'wall_depth_step_': '1d6469fca20f4c5db39a98480de501408301ea45e0d5d38c572b92a11a53469d',
    'wall_depth_step_in_edi_': 'f956af82726d882245dba2e48eea377cfe74b989de44c5cf282d8f0a32bd441f',
    'wall_z_origin_inputs_': '7312b9b9533110535c2764c040fb836f98e5bea0fd60e6c499754aa343780613',
    'wall_origin_sprite_in_ebp_': 'ee06080923d3e139c393dac66b6d0e9f8609d6fa544fe08921e592097dd9f520',
    'wall_origin_z_in_ebp_': 'd0a71a20ccc995451e87ee8acb2d2003ee02e1aa14e6c65fcd6580a558835472',
    'wall_z_units_': '2555b45b8fb72cce234004f65528341264b65896aaed303978e078f278017175',
    'wall_subtract_z_offset_': '97ad442154d2e2f53aa402740397c161bdbc77b1480a75eb43531083c9655ef6',
    'wall_normal_z_scale_': '03cc85093f8cf178bbba37fc655653999a2a5548548ad0b15e5c160959520167',
    'wall_flipped_z_scale_': 'b2819968857370b948075dbe96856d0b2a0aacbed039c7bd8ecbad2a7832c7f6',
})
LEAF_CONTEXT_FIXUPS.update({
    'publish_wall_depth_': {30: ('_wall_first_side', False, 0), 39: ('_wall_first_depth', False, 0), 48: ('_wall_last_side', False, 0), 58: ('_left_clip_depth', False, 0), 63: ('_wall_last_depth', False, 0)},
    'wall_projection_numerator_': {2: ('_projection', False, 0)},
    'stage_first_depth_result_': {5: ('_right_clip_depth', False, 0)},
    'wall_depth_step_': {5: ('_right_screen', False, 0), 11: ('_left_screen', False, 0)},
    'wall_normal_z_scale_': {21: ('_raster_y_scale', False, 0), 26: ('_view_z', False, 0), 39: ('_raster_z_delta', False, 0)},
    'wall_flipped_z_scale_': {5: ('_raster_y_scale', False, 0), 10: ('_view_z', False, 0), 16: ('_raster_y_scale', False, 0), 29: ('_raster_z_delta', False, 0)},
})
drawsprite_wall_vertical_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 30, 4, 9, False, [1, 2], [2, 1], 0, '_wall_first_side'],
        [1, 39, 4, 9, False, [1, 2], [2, 2], 0, '_wall_first_depth'],
        [1, 48, 4, 9, False, [1, 2], [2, 3], 0, '_wall_last_side'],
        [1, 58, 4, 9, False, [1, 2], [2, 4], 0, '_left_clip_depth'],
        [1, 63, 4, 9, False, [1, 2], [2, 5], 0, '_wall_last_depth'],
        [1, 79, 4, 9, False, [1, 2], [2, 6], 0, '_projection'],
        [1, 98, 4, 9, False, [1, 2], [2, 7], 0, '_right_clip_depth'],
        [1, 115, 4, 9, False, [1, 2], [2, 8], 0, '_right_screen'],
        [1, 121, 4, 9, False, [1, 2], [2, 9], 0, '_left_screen'],
        [1, 247, 4, 9, False, [1, 2], [2, 10], 0, '_raster_y_scale'],
        [1, 252, 4, 9, False, [1, 2], [2, 11], 0, '_view_z'],
        [1, 265, 4, 9, False, [1, 2], [2, 12], 0, '_raster_z_delta'],
        [1, 276, 4, 9, False, [1, 2], [2, 10], 0, '_raster_y_scale'],
        [1, 281, 4, 9, False, [1, 2], [2, 11], 0, '_view_z'],
        [1, 287, 4, 9, False, [1, 2], [2, 10], 0, '_raster_y_scale'],
        [1, 300, 4, 9, False, [1, 2], [2, 12], 0, '_raster_z_delta'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'publish_wall_depth_',
    'wall_projection_numerator_',
    'stage_first_depth_result_',
    'wall_depth_step_',
    'wall_depth_step_in_edi_',
    'wall_z_origin_inputs_',
    'wall_origin_sprite_in_ebp_',
    'wall_origin_z_in_ebp_',
    'wall_z_units_',
    'wall_subtract_z_offset_',
    'wall_normal_z_scale_',
    'wall_flipped_z_scale_',
), drawsprite_wall_vertical_records))

LEAVES.update({
    'drawsprite_wall_bands_ceiling_flags_': (0x73f7a, 18),
    'drawsprite_wall_bands_ceiling_compare_': (0x73f8e, 16),
    'drawsprite_wall_bands_ceiling_bound_': (0x73fa0, 4),
    'drawsprite_wall_bands_floor_flags_': (0x73fa4, 11),
    'drawsprite_wall_bands_floor_flag_mask_': (0x73faf, 7),
    'drawsprite_wall_bands_floor_compare_': (0x73fb8, 12),
    'drawsprite_wall_bands_floor_bound_': (0x73fc6, 2),
    'drawsprite_wall_bands_ceiling_raster_call_': (0x73fc8, 26),
    'drawsprite_wall_bands_floor_raster_call_': (0x73fe2, 25),
    'drawsprite_wall_bands_first_depth_column_': (0x73ffb, 9),
    'drawsprite_wall_bands_reciprocal_sample_': (0x74006, 2),
    'drawsprite_wall_bands_store_depth_column_': (0x7403d, 27),
    'drawsprite_wall_bands_depth_column_guard_': (0x74058, 10),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_bands_ceiling_flags_': ('can_clamp_wall_ceiling_', 16, 34, 50),
    'drawsprite_wall_bands_ceiling_compare_': ('clamp_wall_ceiling_', 21, 37, 52),
    'drawsprite_wall_bands_ceiling_bound_': ('clamp_wall_ceiling_', 39, 43, 52),
    'drawsprite_wall_bands_floor_flags_': ('can_clamp_wall_floor_', 16, 27, 29),
    'drawsprite_wall_bands_floor_flag_mask_': ('can_clamp_wall_ceiling_', 27, 34, 50),
    'drawsprite_wall_bands_floor_compare_': ('clamp_wall_floor_', 17, 29, 42),
    'drawsprite_wall_bands_floor_bound_': ('clamp_wall_floor_', 31, 33, 42),
    'drawsprite_wall_bands_ceiling_raster_call_': ('wall_upper_bound_', 15, 41, 51),
    'drawsprite_wall_bands_floor_raster_call_': ('wall_lower_bound_', 2, 27, 30),
    'drawsprite_wall_bands_first_depth_column_': ('wall_start_depth_columns_', 9, 18, 23),
    'drawsprite_wall_bands_reciprocal_sample_': ('wall_reciprocal_sample_', 0, 2, 3),
    'drawsprite_wall_bands_store_depth_column_': ('store_wall_depth_column_', 14, 41, 50),
    'drawsprite_wall_bands_depth_column_guard_': ('more_wall_depth_columns_', 13, 23, 31),
})
LEAF_CONTEXT_SHA256.update({
    'can_clamp_wall_ceiling_': 'e56ec61b3571a05f2b85260405881fe4edd559d1e91c353318fe1a007ea86d7e',
    'can_clamp_wall_floor_': '592d949f2ccb4336dbbbadadb1271bbce77a21136ea7a6e9fd0aed8b1488462a',
    'clamp_wall_ceiling_': 'aeec1af621e8996f3e7384e7bb00c8f5fec87811560140b8d4f204117bd78852',
    'clamp_wall_floor_': 'cd1eae6b1a1f2acc078cd0840072876daaa43633298d8b47996016f0018af338',
    'wall_upper_bound_': '13fe97a21eb1631b1e79e14d0427bcd42767a419f00d425c84e1dc46d4453dd7',
    'wall_lower_bound_': '7d2469ac301a5ad7a41ef10e805194daa79da0b1a5700f24ebaf8b4e369a37cd',
    'wall_start_depth_columns_': '6e8cd0b5a438b6385b4437e33124b531476ebae9e9607f2b20b6ea377a98d770',
    'wall_reciprocal_sample_': '6267489afee44585439e98e113cdf5af84f10bb932fb9b863bfcb4030c6fb863',
    'store_wall_depth_column_': '66f5c69a4a4ecdffc3c9e4475fdd01c509b20f0dde753e0f24428bd3f4124ce9',
    'more_wall_depth_columns_': '6b5254e6e8d9682c0e7b619341db5dcdf608e7ec00d52d9c1906e057606703f5',
})
LEAF_CONTEXT_FIXUPS.update({
    'wall_upper_bound_': {20: ('_view_z', False, 0), 32: ('_upper_clip', False, 0), 37: ('owallmost_', True, 0)},
    'wall_lower_bound_': {4: ('_view_z', False, 0), 11: ('_lower_clip', False, 0), 23: ('owallmost_', True, 0)},
    'wall_start_depth_columns_': {10: ('_left_screen', False, 0)},
    'store_wall_depth_column_': {33: ('_depth_columns', False, 0)},
    'more_wall_depth_columns_': {19: ('_right_screen', False, 0)},
})
drawsprite_wall_bands_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 193, 4, 9, False, [1, 2], [2, 1], 0, '_view_z'],
        [1, 205, 4, 9, False, [1, 2], [2, 2], 0, '_upper_clip'],
        [1, 210, 4, 9, True, [1, 2], [2, 3], 0, 'owallmost_'],
        [1, 228, 4, 9, False, [1, 2], [2, 1], 0, '_view_z'],
        [1, 235, 4, 9, False, [1, 2], [2, 4], 0, '_lower_clip'],
        [1, 247, 4, 9, True, [1, 2], [2, 3], 0, 'owallmost_'],
        [1, 264, 4, 9, False, [1, 2], [2, 5], 0, '_left_screen'],
        [1, 313, 4, 9, False, [1, 2], [2, 6], 0, '_depth_columns'],
        [1, 349, 4, 9, False, [1, 2], [2, 7], 0, '_right_screen'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'can_clamp_wall_ceiling_',
    'can_clamp_wall_floor_',
    'clamp_wall_ceiling_',
    'clamp_wall_floor_',
    'wall_upper_bound_',
    'wall_lower_bound_',
    'wall_start_depth_columns_',
    'wall_reciprocal_sample_',
    'store_wall_depth_column_',
    'more_wall_depth_columns_',
), drawsprite_wall_bands_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_wall_vertical_reused_y_scale_center_flag_'] = (0x73e1c, 4)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_center_flag_'] = ('center_flag_', 14, 18, 38)
LEAVES['drawsprite_wall_vertical_reused_y_scale_test_center_flag_'] = (0x73e22, 3)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_test_center_flag_'] = ('center_flag_', 18, 21, 38)
LEAVES['drawsprite_wall_vertical_reused_y_scale_center_offset_'] = (0x73e27, 12)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_center_offset_'] = ('centered_origin_delta_', 16, 28, 33)
LEAVES['drawsprite_wall_vertical_reused_y_scale_center_height_'] = (0x73e33, 7)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_center_height_'] = ('odd_tile_height_', 17, 24, 32)
LEAVES['drawsprite_wall_vertical_reused_y_scale_apply_center_'] = (0x73e3a, 2)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_apply_center_'] = ('add_origin_delta_', 0, 2, 3)
LEAVES['drawsprite_wall_vertical_reused_y_scale_test_center_height_'] = (0x73e3c, 3)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_test_center_height_'] = ('odd_tile_height_', 24, 27, 32)
LEAVES['drawsprite_wall_vertical_reused_y_scale_odd_center_offset_'] = (0x73e41, 3)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_odd_center_offset_'] = ('odd_tile_center_offset_', 0, 3, 4)
LEAVES['drawsprite_wall_vertical_reused_y_scale_apply_odd_center_'] = (0x73e44, 2)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_apply_odd_center_'] = ('add_origin_delta_', 0, 2, 3)
LEAVES['drawsprite_wall_vertical_reused_raster_state_repeat_height_'] = (0x73e46, 20)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_repeat_height_'] = ('raster_tile_', 31, 51, 104)
LEAVES['drawsprite_wall_vertical_reused_raster_state_bottom_origin_'] = (0x73e5a, 2)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_bottom_origin_'] = ('raster_tile_', 53, 55, 104)
LEAVES['drawsprite_wall_vertical_reused_raster_state_clear_orientation_value_'] = (0x73e5c, 2)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_clear_orientation_value_'] = ('raster_tile_', 51, 53, 104)
LEAVES['drawsprite_wall_vertical_reused_raster_state_bottom_and_picture_'] = (0x73e5e, 31)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_bottom_and_picture_'] = ('raster_tile_', 55, 86, 104)
LEAVES['drawsprite_wall_vertical_reused_raster_state_invalid_picture_'] = (0x73e7f, 8)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_invalid_picture_'] = ('reset_raster_picture_', 0, 8, 9)
LEAVES['drawsprite_wall_vertical_reused_raster_state_visibility_base_'] = (0x73e87, 36)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_visibility_base_'] = ('raster_visibility_base_', 17, 53, 70)
LEAVES['drawsprite_wall_vertical_reused_raster_state_visibility_factor_'] = (0x73ead, 13)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_visibility_factor_'] = ('visibility_factor_', 1, 14, 16)
LEAVES['drawsprite_wall_vertical_reused_raster_state_store_adjusted_visibility_'] = (0x73ec0, 5)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_store_adjusted_visibility_'] = ('save_visibility_', 0, 5, 6)
LEAVES['drawsprite_wall_vertical_reused_raster_state_height_exponent_'] = (0x73ec5, 47)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_height_exponent_'] = ('tile_exponent_', 1, 48, 58)
LEAVES['drawsprite_wall_vertical_reused_raster_state_round_height_exponent_'] = (0x73ef6, 7)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_raster_state_round_height_exponent_'] = ('increase_exponent_', 0, 7, 8)
LEAVES['drawsprite_wall_vertical_reused_y_scale_projection_exponent_'] = (0x73efd, 23)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_projection_exponent_'] = ('projection_exponent_', 1, 24, 26)
LEAVES['drawsprite_wall_vertical_reused_y_scale_inputs_'] = (0x73f14, 21)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_inputs_'] = ('y_scale_inputs_', 14, 35, 44)
LEAVES['drawsprite_wall_vertical_reused_y_scale_vertical_flip_flag_'] = (0x73f4e, 9)
LEAF_CODE_SLICES['drawsprite_wall_vertical_reused_y_scale_vertical_flip_flag_'] = ('vertical_flip_flag_', 13, 22, 35)

# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_wall_bands_reused_wall_interpolate_store_reciprocal_'] = (0x74008, 5)
LEAF_CODE_SLICES['drawsprite_wall_bands_reused_wall_interpolate_store_reciprocal_'] = ('store_reciprocal_', 0, 5, 6)
LEAVES['drawsprite_wall_bands_reused_wall_interpolate_load_integer_'] = (0x7400d, 6)
LEAF_CODE_SLICES['drawsprite_wall_bands_reused_wall_interpolate_load_integer_'] = ('convert_reciprocal_', 0, 6, 13)
LEAVES['drawsprite_wall_bands_reused_wall_interpolate_sign_carry_'] = (0x74013, 2)
LEAF_CODE_SLICES['drawsprite_wall_bands_reused_wall_interpolate_sign_carry_'] = ('reciprocal_sign_shift_', 0, 2, 3)
LEAVES['drawsprite_wall_bands_reused_wall_interpolate_store_float_'] = (0x74015, 6)
LEAF_CODE_SLICES['drawsprite_wall_bands_reused_wall_interpolate_store_float_'] = ('convert_reciprocal_', 6, 12, 13)
LEAVES['drawsprite_wall_bands_reused_wall_interpolate_table_lookup_'] = (0x7401d, 30)
LEAF_CODE_SLICES['drawsprite_wall_bands_reused_wall_interpolate_table_lookup_'] = ('lookup_wall_reciprocal_', 1, 31, 33)
LEAVES['drawsprite_wall_bands_reused_wall_interpolate_table_shift_'] = (0x7403b, 2)
LEAF_CODE_SLICES['drawsprite_wall_bands_reused_wall_interpolate_table_shift_'] = ('wall_reciprocal_shift_', 3, 5, 6)
LEAVES['drawsprite_wall_bands_reused_texture_clipping_count_'] = (0x74064, 10)
LEAF_CODE_SLICES['drawsprite_wall_bands_reused_texture_clipping_count_'] = ('save_clipping_count_', 9, 19, 27)
DATA_OFFSETS.update({
    '_wall_first_side': 0x1cf15c,
    '_wall_first_depth': 0x1d315c,
    '_wall_last_side': 0x1cd15c,
    '_wall_last_depth': 0x1d115c,
})

LEAVES.update({
    'drawsprite_wall_occlude_overlap_right_': (0x74073, 26),
    'drawsprite_wall_occlude_overlap_left_': (0x74093, 12),
    'drawsprite_wall_occlude_clip_min_': (0x740a5, 42),
    'drawsprite_wall_occlude_load_far_': (0x740cf, 12),
    'drawsprite_wall_occlude_select_far_': (0x740db, 6),
    'drawsprite_wall_occlude_compare_far_': (0x740e1, 2),
    'drawsprite_wall_occlude_load_max_first_': (0x740e9, 13),
    'drawsprite_wall_occlude_load_max_second_': (0x740f6, 6),
    'drawsprite_wall_occlude_compare_max_': (0x740fc, 2),
    'drawsprite_wall_occlude_select_max_last_': (0x74100, 2),
    'drawsprite_wall_occlude_select_max_first_': (0x74104, 2),
    'drawsprite_wall_occlude_load_near_': (0x74106, 12),
    'drawsprite_wall_occlude_select_near_': (0x74112, 6),
    'drawsprite_wall_occlude_compare_near_': (0x74118, 2),
    'drawsprite_wall_occlude_set_depth_sentinel_': (0x7411c, 5),
    'drawsprite_wall_occlude_first_vertex_': (0x74126, 15),
    'drawsprite_wall_occlude_load_first_x_': (0x74135, 6),
    'drawsprite_wall_occlude_load_second_vertex_': (0x7413b, 7),
    'drawsprite_wall_occlude_stage_first_x_': (0x74142, 4),
    'drawsprite_wall_occlude_load_first_y_': (0x74146, 6),
    'drawsprite_wall_occlude_scale_second_vertex_': (0x7414c, 3),
    'drawsprite_wall_occlude_stage_first_y_': (0x7414f, 4),
    'drawsprite_wall_occlude_stage_second_x_': (0x74153, 14),
    'drawsprite_wall_occlude_stage_second_y_': (0x74161, 14),
    'drawsprite_wall_occlude_first_cross_product_': (0x7416f, 17),
    'drawsprite_wall_occlude_stage_first_cross_': (0x74180, 4),
    'drawsprite_wall_occlude_stage_first_vertex_x_': (0x74184, 4),
    'drawsprite_wall_occlude_finish_first_cross_': (0x74188, 17),
    'drawsprite_wall_occlude_second_cross_product_': (0x74199, 9),
    'drawsprite_wall_occlude_stage_second_sprite_x_': (0x741a2, 4),
    'drawsprite_wall_occlude_multiply_second_y_': (0x741a6, 7),
    'drawsprite_wall_occlude_finish_second_cross_': (0x741ad, 4),
    'drawsprite_wall_occlude_compare_cross_sign_': (0x741b1, 10),
    'drawsprite_wall_occlude_sum_cross_': (0x741bd, 2),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_occlude_overlap_right_': ('wall_occluder_right_overlap_', 7, 33, 47),
    'drawsprite_wall_occlude_overlap_left_': ('wall_occluder_left_overlap_', 1, 13, 23),
    'drawsprite_wall_occlude_clip_min_': ('wall_occluder_depth_min_', 8, 50, 57),
    'drawsprite_wall_occlude_load_far_': ('load_far_depths_', 2, 14, 17),
    'drawsprite_wall_occlude_select_far_': ('choose_far_depth_', 0, 6, 7),
    'drawsprite_wall_occlude_compare_far_': ('compare_occlusion_depth_', 0, 2, 11),
    'drawsprite_wall_occlude_load_max_first_': ('wall_occluder_max_first_', 10, 23, 28),
    'drawsprite_wall_occlude_load_max_second_': ('wall_occluder_max_second_', 0, 6, 7),
    'drawsprite_wall_occlude_compare_max_': ('wall_maximum_is_last_', 0, 2, 4),
    'drawsprite_wall_occlude_select_max_last_': ('last_depth_in_eax_', 0, 2, 3),
    'drawsprite_wall_occlude_select_max_first_': ('first_depth_in_eax_', 0, 2, 3),
    'drawsprite_wall_occlude_load_near_': ('load_near_depths_', 2, 14, 17),
    'drawsprite_wall_occlude_select_near_': ('choose_near_depth_', 0, 6, 7),
    'drawsprite_wall_occlude_compare_near_': ('compare_occlusion_depth_', 0, 2, 11),
    'drawsprite_wall_occlude_set_depth_sentinel_': ('wall_occluder_depth_sentinel_', 0, 5, 6),
    'drawsprite_wall_occlude_first_vertex_': ('wall_vertex_first_', 10, 25, 30),
    'drawsprite_wall_occlude_load_first_x_': ('read_wall_x_', 0, 6, 7),
    'drawsprite_wall_occlude_load_second_vertex_': ('wall_vertex_second_', 0, 7, 8),
    'drawsprite_wall_occlude_stage_first_x_': ('stage_wall_first_x_', 6, 10, 15),
    'drawsprite_wall_occlude_load_first_y_': ('read_wall_y_', 0, 6, 7),
    'drawsprite_wall_occlude_scale_second_vertex_': ('wall_vertex_second_offset_', 0, 3, 4),
    'drawsprite_wall_occlude_stage_first_y_': ('stage_wall_first_y_', 6, 10, 15),
    'drawsprite_wall_occlude_stage_second_x_': ('stage_wall_second_x_', 12, 26, 33),
    'drawsprite_wall_occlude_stage_second_y_': ('stage_wall_second_y_', 12, 26, 33),
    'drawsprite_wall_occlude_first_cross_product_': ('wall_cross_term_left_', 15, 32, 38),
    'drawsprite_wall_occlude_stage_first_cross_': ('wall_cross_first_endpoint_', 19, 23, 42),
    'drawsprite_wall_occlude_stage_first_vertex_x_': ('wall_first_vertex_x_in_ebp_', 10, 14, 19),
    'drawsprite_wall_occlude_finish_first_cross_': ('wall_cross_first_endpoint_', 23, 40, 42),
    'drawsprite_wall_occlude_second_cross_product_': ('wall_cross_second_x_', 10, 19, 24),
    'drawsprite_wall_occlude_stage_second_sprite_x_': ('wall_last_sprite_x_in_ebp_', 10, 14, 19),
    'drawsprite_wall_occlude_multiply_second_y_': ('wall_cross_second_y_', 14, 21, 26),
    'drawsprite_wall_occlude_finish_second_cross_': ('merge_wall_cross_', 0, 4, 5),
    'drawsprite_wall_occlude_compare_cross_sign_': ('compare_wall_cross_sign_', 7, 17, 22),
    'drawsprite_wall_occlude_sum_cross_': ('sum_wall_cross_', 0, 2, 3),
})
LEAF_CONTEXT_SHA256.update({
    'wall_occluder_right_overlap_': 'db849c5bdffeabd7b71374fd7a6eb6190e2167d3da55d0270c29babe24be9c05',
    'wall_occluder_left_overlap_': '032bcc5705fc3a734244ce7eb0edbfe5455b7be9a2fdbd01b8130db4b4143b7b',
    'wall_occluder_depth_min_': '98c2930d143e35e6c3a90802c748fad048eba52a6f1e1b5e33cfad49fbdfcc45',
    'load_far_depths_': '2b6617ecac2bc40bf594ef19d6c88757d9c332643b6e1804b669c65bcf9b6659',
    'load_near_depths_': 'fb7bc12c76351d642be7997096d7922a3733bcc3cea99aaa646b43e1cd68a5d7',
    'choose_far_depth_': 'f9126a281086afc7f4eaebadd662cf3e344c17fae8f61b87fe0a8223bb823178',
    'choose_near_depth_': 'ecd6418857e0759721c8b39b7185c3d56ae84792a0e7c116554caec331d5493b',
    'compare_occlusion_depth_': '5673ba895184df6a72ba868f579e6ad6a988cdc6e42b9d6b6d55727190189dd4',
    'wall_occluder_max_first_': '6e5bcb91335cf988355451cb32fc48f81f60fc8ff87dabd28128b4dcbfeb1be7',
    'wall_occluder_max_second_': 'aef06d78fa73bee1c6062248beddb3001cd587839fc753eddfe0794a1f47d99f',
    'wall_maximum_is_last_': '615e450ac33e96858ec809b75393a35270a7e359a27946f16ad79c148b8b7572',
    'last_depth_in_eax_': '9dbdd75a2520874388427ea903f2a414435e178f0eb872d390d8b5369b840f91',
    'first_depth_in_eax_': 'b056ca5ed9c914d6460e03fd092a3105dd69c46b2417859ae6ca28b80de67d32',
    'wall_occluder_depth_sentinel_': '24922702b3398592fc18842abad93112236170749c1fea152d0f85897b94f8ce',
    'wall_vertex_first_': '5c9c1b394709637666805f8579e6875de5fe775012a2c37d569cb87e242d5292',
    'wall_vertex_second_': 'e1b15b5241f8beb65c47cd47f3403faeeb84dd40c31ae4ca39fac74f080b3c7f',
    'wall_vertex_second_offset_': '67521ed46b9b4bba786df12c9b73c806f5e20f497216ff2e68a3443ef4d2fdee',
    'read_wall_x_': 'ba12498e3962baef6013b5ae2825c13edb3658d1e56a2e9b9ff096e92294cba7',
    'read_wall_y_': 'ba12498e3962baef6013b5ae2825c13edb3658d1e56a2e9b9ff096e92294cba7',
    'stage_wall_first_x_': '5dedd55e8b1702b3b489a013876e8210e2df8d76b3bc56638990dcd01e1b676c',
    'stage_wall_first_y_': '900a6695d5a3ec05634d1e7db551b7a3a1b6d37ef23e9431bc3e10d82595c884',
    'stage_wall_second_x_': 'afd6aefc0fe5d6bac2a1c9819f44c69a654c734f1bdb15d804f12b138351d991',
    'stage_wall_second_y_': 'ee4eaea45b1e132e1699c3a98efbe2a5eb3c3cf6abb0fc23e044ff4677711d73',
    'wall_cross_term_left_': 'ea402398201d3b9622d840d53a594613b49e034660fb7173114cd6f50da8d396',
    'wall_first_vertex_x_in_ebp_': 'ef1f9de1a73b0452340f5cabc15e0008245d5e2b981930caa77392607fe8651f',
    'wall_cross_first_endpoint_': 'e4f86ea1e6f8192f579ec2c69362ff3f7c674285eb9609c12449e1f011e03999',
    'wall_cross_second_x_': 'cfff20510f162a4d75037c809124ca018e20b1141cc8cdff19a2226cc8ecae95',
    'wall_last_sprite_x_in_ebp_': 'bb2d3cd9c26413cadc5bb8b46d69071d5472ccf0d4a3e44f88d35a1c17865f0b',
    'wall_cross_second_y_': '8844e4212376452f9ba24a30c9697a422ab883d4d11ccdeeb9b3ff1190afcdc5',
    'merge_wall_cross_': '95080d5ba1e76f792faca46fe38660b5ca2d481f685b11673be915c9f2cb024a',
    'compare_wall_cross_sign_': '017fbe87085446b7ec3201662d100c88e0e77b768b93c4ae951a6ee439a4090e',
    'sum_wall_cross_': 'ec053fb6b4163b00bc698b647429bdbe462402af1d215e6841680754cd4ca861',
})
LEAF_CONTEXT_FIXUPS.update({
    'wall_occluder_right_overlap_': {10: ('_occlusion_order', False, 0), 23: ('_right_screen', False, 0), 29: ('_occlusion_first', False, 0)},
    'wall_occluder_left_overlap_': {3: ('_left_screen', False, 0), 9: ('_occlusion_last', False, 0)},
    'wall_occluder_depth_min_': {10: ('_occlusion_first', False, 0), 20: ('_occlusion_last', False, 0), 26: ('_depth_at_first', False, 0), 36: ('_depth_at_last', False, 0)},
    'load_far_depths_': {4: ('_left_clip_depth', False, 0), 10: ('_right_clip_depth', False, 0)},
    'load_near_depths_': {4: ('_left_clip_depth', False, 0), 10: ('_right_clip_depth', False, 0)},
    'wall_occluder_max_first_': {19: ('_depth_at_last', False, 0)},
    'wall_occluder_max_second_': {2: ('_depth_at_first', False, 0)},
    'wall_vertex_first_': {18: ('_occluding_wall', False, 0)},
    'wall_vertex_second_': {3: ('_wall_point2', False, 0)},
    'read_wall_x_': {2: ('_wall_x', False, 0)},
    'read_wall_y_': {2: ('_wall_y', False, 0)},
    'stage_wall_second_x_': {14: ('_wall_x', False, 0)},
    'stage_wall_second_y_': {14: ('_wall_y', False, 0)},
})
drawsprite_wall_occlude_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 10, 4, 9, False, [1, 2], [2, 1], 0, '_occlusion_order'],
        [1, 23, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 29, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_first'],
        [1, 50, 4, 9, False, [1, 2], [2, 4], 0, '_left_screen'],
        [1, 56, 4, 9, False, [1, 2], [2, 5], 0, '_occlusion_last'],
        [1, 80, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_first'],
        [1, 90, 4, 9, False, [1, 2], [2, 5], 0, '_occlusion_last'],
        [1, 96, 4, 9, False, [1, 2], [2, 6], 0, '_depth_at_first'],
        [1, 106, 4, 9, False, [1, 2], [2, 7], 0, '_depth_at_last'],
        [1, 131, 4, 9, False, [1, 2], [2, 8], 0, '_left_clip_depth'],
        [1, 137, 4, 9, False, [1, 2], [2, 9], 0, '_right_clip_depth'],
        [1, 148, 4, 9, False, [1, 2], [2, 8], 0, '_left_clip_depth'],
        [1, 154, 4, 9, False, [1, 2], [2, 9], 0, '_right_clip_depth'],
        [1, 205, 4, 9, False, [1, 2], [2, 7], 0, '_depth_at_last'],
        [1, 216, 4, 9, False, [1, 2], [2, 6], 0, '_depth_at_first'],
        [1, 255, 4, 9, False, [1, 2], [2, 10], 0, '_occluding_wall'],
        [1, 270, 4, 9, False, [1, 2], [2, 11], 0, '_wall_point2'],
        [1, 281, 4, 9, False, [1, 2], [2, 12], 0, '_wall_x'],
        [1, 288, 4, 9, False, [1, 2], [2, 13], 0, '_wall_y'],
        [1, 337, 4, 9, False, [1, 2], [2, 12], 0, '_wall_x'],
        [1, 370, 4, 9, False, [1, 2], [2, 13], 0, '_wall_y'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'wall_occluder_right_overlap_',
    'wall_occluder_left_overlap_',
    'wall_occluder_depth_min_',
    'load_far_depths_',
    'load_near_depths_',
    'choose_far_depth_',
    'choose_near_depth_',
    'compare_occlusion_depth_',
    'wall_occluder_max_first_',
    'wall_occluder_max_second_',
    'wall_maximum_is_last_',
    'last_depth_in_eax_',
    'first_depth_in_eax_',
    'wall_occluder_depth_sentinel_',
    'wall_vertex_first_',
    'wall_vertex_second_',
    'wall_vertex_second_offset_',
    'read_wall_x_',
    'read_wall_y_',
    'stage_wall_first_x_',
    'stage_wall_first_y_',
    'stage_wall_second_x_',
    'stage_wall_second_y_',
    'wall_cross_term_left_',
    'wall_first_vertex_x_in_ebp_',
    'wall_cross_first_endpoint_',
    'wall_cross_second_x_',
    'wall_last_sprite_x_in_ebp_',
    'wall_cross_second_y_',
    'merge_wall_cross_',
    'compare_wall_cross_sign_',
    'sum_wall_cross_',
), drawsprite_wall_occlude_records))

DATA_OFFSETS.update({
    '_wall_x': 0x2310a0,
    '_wall_y': 0x2310a4,
    '_wall_point2': 0x2310a8,
})

LEAVES.update({
    'drawsprite_wall_cross_sprite_last_x_': (0x741c4, 4),
    'drawsprite_wall_cross_sprite_first_x_': (0x741c8, 4),
    'drawsprite_wall_cross_wall_first_y_': (0x741cc, 8),
    'drawsprite_wall_cross_first_segment_terms_': (0x741d4, 9),
    'drawsprite_wall_cross_sprite_y_pair_': (0x741dd, 8),
    'drawsprite_wall_cross_first_wall_determinant_': (0x741e5, 8),
    'drawsprite_wall_cross_sprite_y_difference_': (0x741ed, 2),
    'drawsprite_wall_cross_wall_x_factor_': (0x741ef, 7),
    'drawsprite_wall_cross_load_first_side_partial_': (0x741f6, 4),
    'drawsprite_wall_cross_first_side_difference_': (0x741fa, 2),
    'drawsprite_wall_cross_stage_first_side_': (0x741fc, 8),
    'drawsprite_wall_cross_second_y_factor_': (0x74204, 7),
    'drawsprite_wall_cross_reload_sprite_first_x_': (0x7420b, 4),
    'drawsprite_wall_cross_second_wall_x_': (0x7420f, 4),
    'drawsprite_wall_cross_second_x_factor_': (0x74213, 5),
    'drawsprite_wall_cross_stage_second_product_': (0x74218, 2),
    'drawsprite_wall_cross_load_first_side_': (0x7421a, 4),
    'drawsprite_wall_cross_second_side_difference_': (0x7421e, 2),
    'drawsprite_wall_cross_compare_side_signs_': (0x74220, 4),
    'drawsprite_wall_cross_negate_combined_sides_': (0x74226, 6),
    'drawsprite_wall_cross_sprite_origin_x_term_': (0x74231, 18),
    'drawsprite_wall_cross_sprite_origin_y_term_': (0x74243, 17),
    'drawsprite_wall_cross_stage_sprite_owner_': (0x74256, 4),
    'drawsprite_wall_cross_compare_wall_owner_': (0x74261, 4),
    'drawsprite_wall_cross_camera_x_and_wall_x_': (0x74270, 8),
    'drawsprite_wall_cross_stage_first_side_edi_': (0x74278, 4),
    'drawsprite_wall_cross_wall_relative_x_': (0x7427c, 2),
    'drawsprite_wall_cross_stage_first_side_ebx_': (0x7427e, 4),
    'drawsprite_wall_cross_intersection_denominator_': (0x74282, 2),
    'drawsprite_wall_cross_save_relative_x_': (0x74284, 4),
    'drawsprite_wall_cross_prepare_divide_x_': (0x74288, 4),
    'drawsprite_wall_cross_reload_relative_x_': (0x7428c, 4),
    'drawsprite_wall_cross_camera_y_': (0x74294, 6),
    'drawsprite_wall_cross_add_projected_x_': (0x7429a, 2),
    'drawsprite_wall_cross_wall_relative_y_': (0x7429c, 6),
    'drawsprite_wall_cross_save_relative_y_': (0x742a2, 4),
    'drawsprite_wall_cross_prepare_divide_y_': (0x742a6, 4),
    'drawsprite_wall_cross_reload_relative_y_': (0x742ae, 10),
    'drawsprite_wall_cross_add_interpolated_y_': (0x742b8, 2),
    'drawsprite_wall_cross_load_projected_ray_x_': (0x742ba, 6),
    'drawsprite_wall_cross_prepare_xy_projection_': (0x742c0, 8),
    'drawsprite_wall_cross_test_projected_depth_': (0x742d7, 4),
    'drawsprite_wall_cross_read_interpolated_y_': (0x742dd, 4),
    'drawsprite_wall_cross_prepare_horizontal_projection_': (0x742e1, 14),
    'drawsprite_wall_cross_negate_horizontal_x_': (0x742ef, 2),
    'drawsprite_wall_cross_load_half_width_': (0x74300, 8),
    'drawsprite_wall_cross_bias_projected_column_': (0x7430c, 8),
    'drawsprite_wall_cross_test_projected_horizontal_': (0x74314, 2),
    'drawsprite_wall_cross_increment_clip_column_': (0x74318, 1),
    'drawsprite_wall_cross_test_clip_side_': (0x74319, 5),
    'drawsprite_wall_cross_compare_first_column_': (0x74320, 4),
    'drawsprite_wall_cross_save_first_column_': (0x74326, 4),
    'drawsprite_wall_cross_clamp_last_column_': (0x7432c, 10),
    'drawsprite_wall_cross_near_intersection_sentinel_': (0x74336, 5),
    'drawsprite_wall_cross_far_intersection_sentinel_': (0x7433d, 5),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_cross_sprite_last_x_': ('stage_segment_first_pair_', 14, 18, 27),
    'drawsprite_wall_cross_sprite_first_x_': ('stage_segment_first_x_', 10, 14, 19),
    'drawsprite_wall_cross_wall_first_y_': ('stage_first_wall_y_', 14, 22, 29),
    'drawsprite_wall_cross_first_segment_terms_': ('segment_first_terms_', 0, 9, 10),
    'drawsprite_wall_cross_sprite_y_pair_': ('stage_sprite_y_pair_', 15, 23, 29),
    'drawsprite_wall_cross_first_wall_determinant_': ('stage_wall_determinant_', 10, 18, 28),
    'drawsprite_wall_cross_sprite_y_difference_': ('stage_sprite_vertical_delta_', 18, 20, 25),
    'drawsprite_wall_cross_wall_x_factor_': ('stored_wall_x_delta_', 10, 17, 22),
    'drawsprite_wall_cross_load_first_side_partial_': ('first_wall_side_partial_', 10, 14, 19),
    'drawsprite_wall_cross_first_side_difference_': ('finish_wall_side_difference_', 0, 2, 3),
    'drawsprite_wall_cross_stage_first_side_': ('finish_first_wall_side_', 19, 27, 33),
    'drawsprite_wall_cross_second_y_factor_': ('stored_wall_y_delta_', 10, 17, 22),
    'drawsprite_wall_cross_reload_sprite_first_x_': ('stage_segment_first_x_', 10, 14, 19),
    'drawsprite_wall_cross_second_wall_x_': ('stage_second_wall_x_', 11, 15, 19),
    'drawsprite_wall_cross_second_x_factor_': ('finish_wall_x_product_', 0, 5, 6),
    'drawsprite_wall_cross_stage_second_product_': ('move_wall_product_', 0, 2, 3),
    'drawsprite_wall_cross_load_first_side_': ('compare_segment_sides_', 13, 17, 37),
    'drawsprite_wall_cross_second_side_difference_': ('wall_endpoint_delta_', 0, 2, 3),
    'drawsprite_wall_cross_compare_side_signs_': ('segment_sides_share_sign_', 0, 4, 13),
    'drawsprite_wall_cross_negate_combined_sides_': ('sum_segment_sides_', 10, 16, 21),
    'drawsprite_wall_cross_sprite_origin_x_term_': ('sprite_origin_wall_x_term_', 15, 33, 39),
    'drawsprite_wall_cross_sprite_origin_y_term_': ('sprite_origin_wall_y_term_', 16, 33, 48),
    'drawsprite_wall_cross_stage_sprite_owner_': ('sprite_is_across_wall_', 10, 14, 40),
    'drawsprite_wall_cross_compare_wall_owner_': ('sprite_is_across_wall_', 23, 27, 40),
    'drawsprite_wall_cross_camera_x_and_wall_x_': ('wall_intersection_offset_x_', 1, 9, 13),
    'drawsprite_wall_cross_stage_first_side_edi_': ('stage_wall_sides_', 11, 15, 19),
    'drawsprite_wall_cross_wall_relative_x_': ('wall_intersection_offset_x_', 9, 11, 13),
    'drawsprite_wall_cross_stage_first_side_ebx_': ('compare_segment_sides_', 13, 17, 37),
    'drawsprite_wall_cross_intersection_denominator_': ('wall_side_denominator_', 0, 2, 3),
    'drawsprite_wall_cross_save_relative_x_': ('store_relative_component_', 6, 10, 15),
    'drawsprite_wall_cross_prepare_divide_x_': ('prepare_x_division_', 1, 5, 7),
    'drawsprite_wall_cross_reload_relative_x_': ('first_wall_side_partial_', 10, 14, 19),
    'drawsprite_wall_cross_camera_y_': ('wall_intersection_offset_y_', 11, 17, 28),
    'drawsprite_wall_cross_add_projected_x_': ('preserve_intersection_remainder_', 0, 2, 3),
    'drawsprite_wall_cross_wall_relative_y_': ('wall_intersection_offset_y_', 17, 23, 28),
    'drawsprite_wall_cross_save_relative_y_': ('store_relative_component_', 6, 10, 15),
    'drawsprite_wall_cross_prepare_divide_y_': ('prepare_y_division_', 1, 5, 7),
    'drawsprite_wall_cross_reload_relative_y_': ('prepare_y_projection_', 12, 22, 35),
    'drawsprite_wall_cross_add_interpolated_y_': ('prepare_y_projection_', 28, 30, 35),
    'drawsprite_wall_cross_load_projected_ray_x_': ('prepare_y_projection_', 22, 28, 35),
    'drawsprite_wall_cross_prepare_xy_projection_': ('stage_projection_xy_', 9, 17, 23),
    'drawsprite_wall_cross_test_projected_depth_': ('stage_projected_column_', 1, 5, 15),
    'drawsprite_wall_cross_read_interpolated_y_': ('read_interpolated_y_', 10, 14, 19),
    'drawsprite_wall_cross_prepare_horizontal_projection_': ('load_side_projection_', 3, 17, 21),
    'drawsprite_wall_cross_negate_horizontal_x_': ('negate_wall_projection_', 0, 2, 3),
    'drawsprite_wall_cross_load_half_width_': ('load_projection_half_width_', 2, 10, 13),
    'drawsprite_wall_cross_bias_projected_column_': ('clip_width_bias_', 0, 8, 9),
    'drawsprite_wall_cross_test_projected_horizontal_': ('test_horizontal_projection_', 0, 2, 7),
    'drawsprite_wall_cross_increment_clip_column_': ('increment_clipping_column_', 0, 1, 2),
    'drawsprite_wall_cross_test_clip_side_': ('clipping_side_switch_', 10, 15, 23),
    'drawsprite_wall_cross_compare_first_column_': ('clamp_first_intersection_', 10, 14, 25),
    'drawsprite_wall_cross_save_first_column_': ('clamp_first_intersection_', 16, 20, 25),
    'drawsprite_wall_cross_clamp_last_column_': ('clamp_last_intersection_', 10, 20, 25),
    'drawsprite_wall_cross_near_intersection_sentinel_': ('segment_near_sentinel_', 0, 5, 6),
    'drawsprite_wall_cross_far_intersection_sentinel_': ('segment_far_sentinel_', 0, 5, 6),
})
LEAF_CONTEXT_SHA256.update({
    'segment_first_terms_': '4e908cfa5c30b03c2a918db9dd3ca9d9490089d49a2c2f46d8c8f32539efe652',
    'stage_segment_first_pair_': 'e28787c191f20bfb465b8555f040d62ed1bbd1a93dd0f315e97083b300875b7d',
    'stage_segment_first_x_': '48ac42ce20db24e3ac06954aafc55b5054b7ef279d1c6783c0486a71f80d4a1d',
    'stage_first_wall_y_': '8e9ea510112ca905ad0714acd9f6895ca5ef4a6ff6045604121f705bfcd94d7c',
    'stage_sprite_vertical_delta_': 'd41128c0109f5f78422cf3fb95b2be66846437107d1b57d3cb4291caea477043',
    'stage_sprite_first_y_': '123fc14a206262dc6f8503b5c03f25d60532062016fd2d253f9f6878e3a9f285',
    'stage_wall_determinant_': '3f3a3c9554cede58fde5e6ac17e4157219ea0f200867a824b684df9399ac439e',
    'finish_first_wall_side_': 'e667a995314b3290f6225d9d8b165ae596adf4d3cc15fdcaad56677258cd5b6d',
    'finish_wall_y_product_': '9fc7cec8f34b933b6cecb5341dcbaa59ccbc01316aa07247b890140d53816c69',
    'finish_wall_x_product_': '188309177c4b5e87ca4340bc8cab0f4553a5e6e3247ed35f885011de8083383a',
    'sum_segment_sides_': '8622b7ede541bcca9a75cab9d923d64550e1ba44aac1d119006aef03c63eb73a',
    'segment_near_sentinel_': '12d9187d925910b5f089d2f677fd78c472db3ecbb6ea8645361851cb20baf09d',
    'segment_far_sentinel_': '5af8b8ff6442cd21e9ba691a07ee3d19caa5aed3bb64353b9de5f3d8d8dacfad',
    'stage_sprite_y_pair_': '8bb553fe86aebd983cdd861f7e13dfe5e344e61ec58c15d5a58410bf9eaf84fe',
    'stage_second_wall_x_': '48417b30cd6ca727ca6ad883e5a3794c4b02408a5ff5d194ec57fae11259987b',
    'stored_wall_x_delta_': 'e97d879aa2ead0800e29b7244cd31aaa8f6fb864dc5d121b34bd930e193ddce9',
    'stored_wall_y_delta_': 'f205e22e8a13f78aef73ff72ce0b8260f8965c95cd8e1477cb60adec764ee822',
    'compare_segment_sides_': '3dd190a053f8e055abd372522beac6470d9e7f65a839942b9e531deded1dc386',
    'move_wall_product_': 'e2a927b1e89a3e406c556d19f67ac6196185cb98b5e94d67b68c4d93a14c0226',
    'wall_endpoint_delta_': 'd885f0d09aa999caaa00065d77fbb7dd02681eabe81fd9f69e1e9ae04207b745',
    'segment_sides_share_sign_': '28157be696811bb60c643a2db67fccf63ebab4201ae757fd4b34437a1952a8d9',
    'first_wall_side_partial_': '7cb97e493ed4897a86b489409dbb3bd407b92cf8d8d00bad42d2218d49d93b01',
    'finish_wall_side_difference_': '59e186b3c35a150df15435f979e024d396e5be80349ed6e2bb1dceaedb30d1e9',
    'sprite_origin_wall_x_term_': 'e07017f792fc967984f9f2fa68dd43941e71d02ff31ce84299376ff3ec297580',
    'sprite_origin_wall_y_term_': '2aeee7462099bb04f078c5de2945afbd14a965e4194a4c93e9d0d3665993c96f',
    'sprite_is_across_wall_': '71b74b193dc347ae212269b256235f786337ced4d4a08159455631d58e88c420',
    'wall_intersection_offset_x_': 'a1f4f76873fdfd1bc564fe98258a1d7ec6e19a2ee3de576c6641da9acced7e5c',
    'wall_intersection_offset_y_': '90360315005376b60401aa94eccde41402cf930b6332d0485778ca504955bace',
    'preserve_intersection_remainder_': 'b4b8983a37f0fdd285cebf25e4ba5d2cee1b87c2642de3710f03843e8e564a8a',
    'clip_width_bias_': 'a56f5ff2edec94c9e4fb70fbf8104f774d298722809151333f50e423c4f0b45e',
    'stage_wall_sides_': '57a38369e8100c60e9864213adbb7e6d2afd39cc1aff8b5338c4514de356fe39',
    'wall_side_denominator_': '60235ef633f8d6e8da1b0c1b8e47ee1242fc629590c4b395828f58cf69a134a6',
    'store_relative_component_': 'a7db4d3be2c8ca9c44ab8880b542ffceded203e24b97ff24e6bfd0ba72b80765',
    'prepare_x_division_': '578b28fb136bf175532f57594fcb7995dff9baf7fdeacbacab1d330abaf1a77a',
    'prepare_y_division_': 'fd2935e5e5d839b3276c3d2e22151a6ba607cc29e6e247fdbf6a5bc4814bccc4',
    'prepare_y_projection_': '72e3bdb19dfbbb26ca19b527aa0e3d2c49c3898a24bb85bbe1c38fa9c9911cf7',
    'stage_projection_xy_': '77a76977270db898ea725546b9d5ae3147c56e00249ff427cf885c1846a056c9',
    'stage_projected_column_': '6aa987208ba194b99e18e4d5dd34f75928fa049f2133d79102388986a10cf1ef',
    'increment_clipping_column_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
    'clipping_side_switch_': '1d80f028cd2c6a4623b133e51bb499b9f55f3bcc6a80a3f978d0441ee9920656',
    'clamp_first_intersection_': '191f5ffe67d95483229ebf6d014895e5809f7699b0fdbb030969dd4c9cc9922a',
    'clamp_last_intersection_': '7f9cf95e212452db31bbc3718b09f260672a13600a6d5f2a4e9fd24d2c09133f',
    'test_horizontal_projection_': '7e62e073c9bc994b0c4766eb72cd5175f67a7e2511e63419511a09c109dac150',
    'read_interpolated_y_': '31226b9b0152fa9938417e2c489ad8faf42a88bbeb0f0815c2d178b7fda08f34',
    'load_side_projection_': '1db5897d29e6810b3f28bc268b90adb3482d4e25b8c9bc71e519a09be66562d7',
    'negate_wall_projection_': 'c91945c32771194a2b4c3157ed3aeb290cc46f93c6d5afa42c5c640f843e177d',
    'load_projection_half_width_': '4b88de752c8e5fa40ecc563c0ddc181a27f6ea37ee8f6f8421966e3bcff21a53',
})
LEAF_CONTEXT_FIXUPS.update({
    'sprite_is_across_wall_': {15: ('_wall_nextsector', False, 0)},
    'wall_intersection_offset_x_': {3: ('_globalposx', False, 0)},
    'wall_intersection_offset_y_': {13: ('_globalposy', False, 0)},
    'clip_width_bias_': {2: ('_half_view_width', False, 0)},
    'prepare_y_projection_': {18: ('_view_ray_y', False, 0), 24: ('_view_ray_x', False, 0)},
    'load_side_projection_': {5: ('_view_ray_y', False, 0), 13: ('_view_ray_x', False, 0)},
    'load_projection_half_width_': {4: ('_half_view_width', False, 0)},
})
drawsprite_wall_cross_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 531, 4, 9, False, [1, 2], [2, 1], 0, '_wall_nextsector'],
        [1, 559, 4, 9, False, [1, 2], [2, 2], 0, '_globalposx'],
        [1, 582, 4, 9, False, [1, 2], [2, 3], 0, '_globalposy'],
        [1, 602, 4, 9, False, [1, 2], [2, 4], 0, '_half_view_width'],
        [1, 678, 4, 9, False, [1, 2], [2, 5], 0, '_view_ray_y'],
        [1, 684, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_x'],
        [1, 839, 4, 9, False, [1, 2], [2, 5], 0, '_view_ray_y'],
        [1, 847, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_x'],
        [1, 862, 4, 9, False, [1, 2], [2, 4], 0, '_half_view_width'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'segment_first_terms_',
    'stage_segment_first_pair_',
    'stage_segment_first_x_',
    'stage_first_wall_y_',
    'stage_sprite_vertical_delta_',
    'stage_sprite_first_y_',
    'stage_wall_determinant_',
    'finish_first_wall_side_',
    'finish_wall_y_product_',
    'finish_wall_x_product_',
    'sum_segment_sides_',
    'segment_near_sentinel_',
    'segment_far_sentinel_',
    'stage_sprite_y_pair_',
    'stage_second_wall_x_',
    'stored_wall_x_delta_',
    'stored_wall_y_delta_',
    'compare_segment_sides_',
    'move_wall_product_',
    'wall_endpoint_delta_',
    'segment_sides_share_sign_',
    'first_wall_side_partial_',
    'finish_wall_side_difference_',
    'sprite_origin_wall_x_term_',
    'sprite_origin_wall_y_term_',
    'sprite_is_across_wall_',
    'wall_intersection_offset_x_',
    'wall_intersection_offset_y_',
    'preserve_intersection_remainder_',
    'clip_width_bias_',
    'stage_wall_sides_',
    'wall_side_denominator_',
    'store_relative_component_',
    'prepare_x_division_',
    'prepare_y_division_',
    'prepare_y_projection_',
    'stage_projection_xy_',
    'stage_projected_column_',
    'increment_clipping_column_',
    'clipping_side_switch_',
    'clamp_first_intersection_',
    'clamp_last_intersection_',
    'test_horizontal_projection_',
    'read_interpolated_y_',
    'load_side_projection_',
    'negate_wall_projection_',
    'load_projection_half_width_',
), drawsprite_wall_cross_records))

DATA_OFFSETS.update({
    '_wall_nextsector': 0x2310ac,
})

LEAVES.update({
    'drawsprite_wall_rows_check_visible_': (0x74342, 2),
    'drawsprite_wall_rows_clamp_first_': (0x7434a, 18),
    'drawsprite_wall_rows_clamp_last_': (0x7435c, 18),
    'drawsprite_wall_rows_load_clip_mode_': (0x7436e, 10),
    'drawsprite_wall_rows_load_mode_index_': (0x74381, 4),
    'drawsprite_wall_rows_scale_mode_index_': (0x74388, 2),
    'drawsprite_wall_rows_compare_solid_bounds_': (0x743a9, 10),
    'drawsprite_wall_rows_check_left_edge_': (0x743b9, 6),
    'drawsprite_wall_rows_check_right_edge_': (0x743c1, 6),
    'drawsprite_wall_rows_prepare_solid_fill_': (0x743cd, 24),
    'drawsprite_wall_rows_count_at_least_four_': (0x743e7, 3),
    'drawsprite_wall_rows_test_short_byte_tail_': (0x743ec, 3),
    'drawsprite_wall_rows_short_word_count_': (0x743f2, 2),
    'drawsprite_wall_rows_consume_byte_': (0x74402, 1),
    'drawsprite_wall_rows_consume_word_': (0x7440d, 3),
    'drawsprite_wall_rows_save_fill_tail_': (0x74410, 2),
    'drawsprite_wall_rows_dword_count_': (0x74412, 3),
    'drawsprite_wall_rows_test_word_tail_': (0x74417, 3),
    'drawsprite_wall_rows_test_byte_tail_': (0x7441e, 3),
    'drawsprite_wall_rows_upper_table_offset_': (0x74429, 7),
    'drawsprite_wall_rows_upper_clip_first_': (0x74430, 6),
    'drawsprite_wall_rows_upper_row_base_': (0x74436, 4),
    'drawsprite_wall_rows_lower_table_offset_': (0x74469, 7),
    'drawsprite_wall_rows_lower_clip_first_': (0x74470, 6),
    'drawsprite_wall_rows_stage_lower_row_base_': (0x74476, 2),
    'drawsprite_wall_rows_lower_row_base_': (0x7447c, 2),
    'drawsprite_wall_rows_load_lower_clip_last_': (0x7447e, 4),
    'drawsprite_wall_rows_next_lower_clip_column_': (0x744a5, 2),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_rows_check_visible_': ('wall_occluder_is_visible_', 0, 2, 10),
    'drawsprite_wall_rows_clamp_first_': ('clip_wall_first_', 11, 29, 35),
    'drawsprite_wall_rows_clamp_last_': ('clip_wall_last_', 11, 29, 35),
    'drawsprite_wall_rows_load_clip_mode_': ('wall_occlusion_mode_', 11, 21, 27),
    'drawsprite_wall_rows_load_mode_index_': ('read_wall_occlusion_index_', 10, 14, 19),
    'drawsprite_wall_rows_scale_mode_index_': ('scale_wall_occlusion_index_', 0, 2, 3),
    'drawsprite_wall_rows_compare_solid_bounds_': ('has_solid_wall_interval_', 14, 24, 37),
    'drawsprite_wall_rows_check_left_edge_': ('solid_wall_covers_left_edge_', 0, 6, 14),
    'drawsprite_wall_rows_check_right_edge_': ('solid_wall_covers_right_edge_', 0, 6, 16),
    'drawsprite_wall_rows_prepare_solid_fill_': ('solid_wall_fill_inputs_', 16, 40, 47),
    'drawsprite_wall_rows_count_at_least_four_': ('solid_fill_at_least_four_', 0, 3, 8),
    'drawsprite_wall_rows_test_short_byte_tail_': ('solid_fill_byte_tail_', 0, 3, 12),
    'drawsprite_wall_rows_short_word_count_': ('solid_fill_word_count_', 0, 2, 3),
    'drawsprite_wall_rows_consume_byte_': ('solid_fill_decrement_byte_', 0, 1, 2),
    'drawsprite_wall_rows_consume_word_': ('solid_fill_decrement_word_', 0, 3, 4),
    'drawsprite_wall_rows_save_fill_tail_': ('solid_fill_save_tail_', 0, 2, 3),
    'drawsprite_wall_rows_dword_count_': ('solid_fill_dword_count_', 0, 3, 4),
    'drawsprite_wall_rows_test_word_tail_': ('solid_fill_word_tail_', 0, 3, 5),
    'drawsprite_wall_rows_test_byte_tail_': ('solid_fill_byte_remainder_', 0, 3, 5),
    'drawsprite_wall_rows_upper_table_offset_': ('wall_occlusion_rows_offset_', 0, 7, 8),
    'drawsprite_wall_rows_upper_clip_first_': ('upper_wall_rows_first_', 0, 6, 7),
    'drawsprite_wall_rows_upper_row_base_': ('upper_wall_rows_base_', 0, 4, 5),
    'drawsprite_wall_rows_lower_table_offset_': ('wall_occlusion_rows_offset_', 0, 7, 8),
    'drawsprite_wall_rows_lower_clip_first_': ('lower_wall_rows_first_', 0, 6, 7),
    'drawsprite_wall_rows_stage_lower_row_base_': ('lower_wall_rows_base_', 0, 2, 5),
    'drawsprite_wall_rows_lower_row_base_': ('lower_wall_rows_base_', 2, 4, 5),
    'drawsprite_wall_rows_load_lower_clip_last_': ('read_last_wall_occlusion_column_', 10, 14, 19),
    'drawsprite_wall_rows_next_lower_clip_column_': ('more_lower_wall_occlusion_columns_', 0, 2, 7),
})
LEAF_CONTEXT_SHA256.update({
    'wall_occluder_is_visible_': '84c01f4a3af4a35f865cf16ac91be67d424034f797576a56c35263fda6d3ba62',
    'clip_wall_first_': '23d00476a56d39b9f6f77d530372846bdff4b30334f5b97828e01043b44bc403',
    'clip_wall_last_': 'dd86a7024ecaa5abc716c2d1d9b797ba48764f995fa0bee441f50e6f9784c2a4',
    'wall_occlusion_mode_': 'c64a7d820753a022aaf6d5db586315b869aa698db1f101e0e74a2d6226da80a5',
    'scale_wall_occlusion_index_': '3f0b2b266c2d337ddf3018d0449e75946764f1c259eccf1e2de1c5b180d7dc96',
    'read_wall_occlusion_index_': '5aefcfa7195ff715e451e84959abb492a66d539e61cbe1813c2e3d1891fc0b4f',
    'has_solid_wall_interval_': '0d328e1ce6f94897f04e7ac4afb4b031864ea8bc92c3e1f408dd90aae2e33f73',
    'solid_wall_covers_left_edge_': 'f1ba6bfb663ce13a899a00b56d3c3c8a5e8847048c114fc1fe9c3c240f35c815',
    'solid_wall_covers_right_edge_': '30555801a4c5aa15c4032202b50e49504588602eec484420ca75eeb057f88c69',
    'solid_wall_fill_inputs_': '9bd25e8c2febefc826c21994bd5c02a181835c21aa9cd95320a3e7b7d67b046c',
    'wall_occlusion_rows_offset_': '2a9366f5201a4bea21c7d463039c165981a8b08f6c95995216e84b230beb86fc',
    'upper_wall_rows_first_': 'aef06d78fa73bee1c6062248beddb3001cd587839fc753eddfe0794a1f47d99f',
    'upper_wall_rows_base_': 'db448a28629f0d54cac0617cf6aba7a1ce3bee5078d764dd143f9f45bee36924',
    'lower_wall_rows_first_': 'fa733f4472f00768be1873a713bd10c6a4de6c8dbfe9ecf16b2984438c0615de',
    'lower_wall_rows_base_': '2fb51a497d8fd5385c6678f87b6cfb2a3f5a0f222b5d1b4df188349bda13c59f',
    'read_last_wall_occlusion_column_': 'f6c33d832874453d0f1b5671dfa9b8d1a3af4b661a138549b118ae0b5b245987',
    'more_lower_wall_occlusion_columns_': '094f385fcd08770977b20de0d48b8493c6f4643a86a0e8fdb2afe64ad7810559',
    'solid_fill_at_least_four_': '790ebd92331819ae326af97a676de96ca8434689ff6dc95591c70ab87eeed52a',
    'solid_fill_byte_tail_': 'dc93a292457de2f9798e4f26f0de5f1385d009817c9ef7e81d6b668e8da1be6f',
    'solid_fill_decrement_byte_': '868421533a8403e00d45b9d3f858ff7ed76268f56184a07ff6264f0059765328',
    'solid_fill_decrement_word_': 'fdb7fb46a02bf6c1064a3656be3b090f60a1d45eebc709c47021a6340015f613',
    'solid_fill_word_count_': '9d51bdbe25ae5ac791759cc55bc76d8b14a810cd87f24fa15cfff79bd1817f61',
    'solid_fill_dword_count_': '8aa1a9e82c32781be657f62404564f61cafea47ced24c4c4faf673d79d82bed7',
    'solid_fill_save_tail_': '893895e09a4b3955b9e6f386b5da3cb3b99ecb926d4e11f0d257729ae2382a91',
    'solid_fill_word_tail_': '6ed301d1fa6294821e4787492dd6e2b9438f9f8956769da0dd7a539df4ffdba5',
    'solid_fill_byte_remainder_': '2b953a11e6c2269d05992ec1a1fee4c21d802bc46f42e88d4cd483df5fc085f1',
})
LEAF_CONTEXT_FIXUPS.update({
    'clip_wall_first_': {17: ('_left_screen', False, 0)},
    'clip_wall_last_': {17: ('_right_screen', False, 0)},
    'wall_occlusion_mode_': {17: ('_occlusion_type', False, 0)},
    'solid_wall_covers_left_edge_': {2: ('_left_screen', False, 0)},
    'solid_wall_covers_right_edge_': {2: ('_right_screen', False, 0)},
    'solid_wall_fill_inputs_': {36: ('_lower_wall', False, 0)},
    'wall_occlusion_rows_offset_': {3: ('_occlusion_offsets', False, 0)},
    'upper_wall_rows_first_': {2: ('_occlusion_first', False, 0)},
    'lower_wall_rows_first_': {2: ('_occlusion_first', False, 0)},
})
drawsprite_wall_rows_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 27, 4, 9, False, [1, 2], [2, 1], 0, '_left_screen'],
        [1, 62, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 97, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_type'],
        [1, 168, 4, 9, False, [1, 2], [2, 1], 0, '_left_screen'],
        [1, 182, 4, 9, False, [1, 2], [2, 2], 0, '_right_screen'],
        [1, 232, 4, 9, False, [1, 2], [2, 4], 0, '_lower_wall'],
        [1, 246, 4, 9, False, [1, 2], [2, 5], 0, '_occlusion_offsets'],
        [1, 253, 4, 9, False, [1, 2], [2, 6], 0, '_occlusion_first'],
        [1, 265, 4, 9, False, [1, 2], [2, 6], 0, '_occlusion_first'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'wall_occluder_is_visible_',
    'clip_wall_first_',
    'clip_wall_last_',
    'wall_occlusion_mode_',
    'scale_wall_occlusion_index_',
    'read_wall_occlusion_index_',
    'has_solid_wall_interval_',
    'solid_wall_covers_left_edge_',
    'solid_wall_covers_right_edge_',
    'solid_wall_fill_inputs_',
    'wall_occlusion_rows_offset_',
    'upper_wall_rows_first_',
    'upper_wall_rows_base_',
    'lower_wall_rows_first_',
    'lower_wall_rows_base_',
    'read_last_wall_occlusion_column_',
    'more_lower_wall_occlusion_columns_',
    'solid_fill_at_least_four_',
    'solid_fill_byte_tail_',
    'solid_fill_decrement_byte_',
    'solid_fill_decrement_word_',
    'solid_fill_word_count_',
    'solid_fill_dword_count_',
    'solid_fill_save_tail_',
    'solid_fill_word_tail_',
    'solid_fill_byte_remainder_',
), drawsprite_wall_rows_records))

# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_wall_rows_reused_mode_below_upper_'] = (0x74378, 3)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_mode_below_upper_'] = ('upper_clip_case_', 0, 3, 8)
LEAVES['drawsprite_wall_rows_reused_mode_is_upper_'] = (0x7438a, 3)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_mode_is_upper_'] = ('upper_clip_case_', 0, 3, 8)
LEAVES['drawsprite_wall_rows_reused_clip_dispatch_lower_type_'] = (0x74393, 3)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_clip_dispatch_lower_type_'] = ('lower_clip_case_', 0, 3, 12)
LEAVES['drawsprite_wall_rows_reused_clip_dispatch_solid_type_'] = (0x743a1, 2)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_clip_dispatch_solid_type_'] = ('solid_clip_case_', 0, 2, 4)
LEAVES['drawsprite_wall_rows_reused_clip_dispatch_fill_setup_'] = (0x743e5, 2)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_clip_dispatch_fill_setup_'] = ('prepare_clip_fill_', 3, 5, 22)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_upper_first_'] = (0x7443a, 4)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_upper_first_'] = ('load_first_column_', 10, 14, 19)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_upper_offsets_'] = (0x74440, 9)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_upper_offsets_'] = ('clip_column_offsets_', 2, 11, 14)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_upper_read_'] = (0x74449, 7)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_upper_read_'] = ('read_clip_row_', 1, 8, 10)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_upper_cmp_'] = (0x74450, 7)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_upper_cmp_'] = ('upper_clip_needed_', 0, 7, 16)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_upper_write_'] = (0x74459, 7)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_upper_write_'] = ('store_upper_clip_', 0, 7, 8)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_upper_next_'] = (0x74460, 1)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_upper_next_'] = ('advance_clipped_column_', 0, 1, 2)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_upper_continue_'] = (0x74461, 4)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_upper_continue_'] = ('apply_clip_predicate_', 10, 14, 27)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_lower_first_'] = (0x74478, 4)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_lower_first_'] = ('load_first_column_', 10, 14, 19)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_lower_offsets_'] = (0x74484, 9)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_lower_offsets_'] = ('clip_column_offsets_', 2, 11, 14)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_lower_read_'] = (0x7448d, 7)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_lower_read_'] = ('read_clip_row_', 1, 8, 10)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_lower_cmp_'] = (0x74494, 7)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_lower_cmp_'] = ('lower_clip_needed_', 0, 7, 12)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_lower_write_'] = (0x7449d, 7)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_lower_write_'] = ('store_lower_clip_', 0, 7, 8)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_lower_next_'] = (0x744a4, 1)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_lower_next_'] = ('advance_clipped_column_', 0, 1, 2)
LEAVES['drawsprite_wall_rows_reused_occlusion_rows_next_record_'] = (0x744a9, 4)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_occlusion_rows_next_record_'] = ('decrement_clip_list_', 9, 13, 21)
LEAVES['drawsprite_wall_rows_reused_load_record_index_'] = (0x7437d, 4)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_load_record_index_'] = ('wall_occluder_max_first_', 10, 14, 28)
LEAVES['drawsprite_wall_rows_reused_scale_record_index_'] = (0x74385, 3)
LEAF_CODE_SLICES['drawsprite_wall_rows_reused_scale_record_index_'] = ('wall_occluder_max_first_', 14, 17, 28)
DATA_OFFSETS.update({
})

LEAVES.update({
    'drawsprite_wall_pick_more_occluders_': (0x744ad, 6),
    'drawsprite_wall_pick_pick_state_': (0x744b9, 10),
    'drawsprite_wall_pick_left_edge_': (0x744c5, 11),
    'drawsprite_wall_pick_right_edge_': (0x744d2, 6),
    'drawsprite_wall_pick_row_offset_': (0x744da, 3),
    'drawsprite_wall_pick_pick_y_': (0x744dd, 6),
    'drawsprite_wall_pick_upper_row_': (0x744e3, 9),
    'drawsprite_wall_pick_lower_row_': (0x744ee, 9),
    'drawsprite_wall_pick_save_pick_': (0x744f9, 49),
    'drawsprite_wall_pick_translucency_flag_': (0x7452a, 5),
    'drawsprite_wall_pick_push_texture_cols_': (0x74531, 5),
    'drawsprite_wall_pick_lower_rows_': (0x74536, 5),
    'drawsprite_wall_pick_upper_rows_': (0x7453b, 5),
    'drawsprite_wall_pick_push_depth_cols_': (0x74540, 5),
    'drawsprite_wall_pick_right_column_': (0x74545, 6),
    'drawsprite_wall_pick_left_column_': (0x7454b, 5),
    'drawsprite_wall_pick_opaque_call_': (0x74550, 5),
    'drawsprite_wall_pick_translucent_call_': (0x7455a, 16),
})
LEAF_CODE_SLICES.update({
    'drawsprite_wall_pick_more_occluders_': ('more_wall_occluders_', 14, 20, 37),
    'drawsprite_wall_pick_pick_state_': ('can_pick_wall_sprite_', 0, 10, 15),
    'drawsprite_wall_pick_left_edge_': ('picking_inside_left_', 0, 11, 20),
    'drawsprite_wall_pick_right_edge_': ('picking_inside_right_', 0, 6, 11),
    'drawsprite_wall_pick_row_offset_': ('picking_row_offset_', 0, 3, 4),
    'drawsprite_wall_pick_pick_y_': ('read_wall_picking_y_', 0, 6, 7),
    'drawsprite_wall_pick_upper_row_': ('picking_inside_upper_', 1, 10, 19),
    'drawsprite_wall_pick_lower_row_': ('picking_inside_lower_', 0, 9, 11),
    'drawsprite_wall_pick_save_pick_': ('publish_wall_pick_', 29, 78, 88),
    'drawsprite_wall_pick_translucency_flag_': ('wall_sprite_is_translucent_', 13, 18, 34),
    'drawsprite_wall_pick_push_texture_cols_': ('raster_opaque_wall_sprite_', 5, 10, 47),
    'drawsprite_wall_pick_lower_rows_': ('raster_opaque_wall_sprite_', 26, 31, 47),
    'drawsprite_wall_pick_upper_rows_': ('raster_opaque_wall_sprite_', 31, 36, 47),
    'drawsprite_wall_pick_push_depth_cols_': ('raster_opaque_wall_sprite_', 16, 21, 47),
    'drawsprite_wall_pick_right_column_': ('raster_opaque_wall_sprite_', 10, 16, 47),
    'drawsprite_wall_pick_left_column_': ('raster_opaque_wall_sprite_', 21, 26, 47),
    'drawsprite_wall_pick_opaque_call_': ('raster_opaque_wall_sprite_', 36, 41, 47),
    'drawsprite_wall_pick_translucent_call_': ('raster_translucent_wall_sprite_', 5, 21, 23),
})
LEAF_CONTEXT_SHA256.update({
    'more_wall_occluders_': 'd78d006ea2755ee3c2dc75caf0d3f8808d08f901b0152484ccd34140ca1cbfb8',
    'picking_inside_left_': '7db0796fadd07ead32e4ccfa2b9e632166a7ff0b7a837ecbf37e06e0b6547e40',
    'picking_inside_right_': '3afb9ddf380aa28b95c5460e75dac36e881ec8de9b64dd0089b2fa42f9bff5db',
    'picking_row_offset_': 'a8ac2bbc457de7d3e02c9f22685456b9efb6bd1f508d32f24f82a8d072646b0f',
    'read_wall_picking_y_': '3c401a2c3d927b4f2c7d4b888d039f576ea643ece2da3658be438954c753a3d5',
    'picking_inside_upper_': 'e43803f1e9e1473e4775f574639f31de8fe3f57b231f8c19020739c215ce49ef',
    'picking_inside_lower_': '9deeba0fc65a5563b23fb6fb7e583a18d8987386528f4b2bfa07b45c9ba78dbf',
    'publish_wall_pick_': 'a192f3eab26b57ca090c6c164d500fef5d5b336622c1e221bf498cb50cd46ac1',
    'wall_sprite_is_translucent_': 'f6f97cd0597716965032e80075a89a226ee200b287b4e45c6bbc445cc2c601a2',
    'raster_opaque_wall_sprite_': 'c4f7b27ce9213fb1f9a70bf09f72b35e8f114c0c073f7bdb934486c53d5d154c',
    'raster_translucent_wall_sprite_': '55a889f4b771ff597f0422847cfce8d1c6e7391c933541dbf8a8a025ddf1053b',
    'can_pick_wall_sprite_': 'ebb21832d4417f12bc7578486a3bcfdbb35d501b806a5094d6d4fa853a195086',
})
LEAF_CONTEXT_FIXUPS.update({
    'picking_inside_left_': {1: ('_picking_x', False, 0), 7: ('_left_screen', False, 0)},
    'picking_inside_right_': {2: ('_right_screen', False, 0)},
    'read_wall_picking_y_': {2: ('_picking_y', False, 0)},
    'picking_inside_upper_': {4: ('_upper_wall', False, 0)},
    'picking_inside_lower_': {3: ('_lower_wall', False, 0)},
    'publish_wall_pick_': {38: ('_selected_sector', False, 0), 56: ('_selected_wall', False, 0), 68: ('_picking_state', False, 0), 74: ('_selected_kind', False, 0)},
    'raster_opaque_wall_sprite_': {6: ('_texture_columns', False, 0), 12: ('_right_screen', False, 0), 17: ('_depth_columns', False, 0), 22: ('_left_screen', False, 0), 27: ('_lower_wall', False, 0), 32: ('_upper_wall', False, 0), 37: ('maskwallscan_', True, 0)},
    'raster_translucent_wall_sprite_': {7: ('_right_screen', False, 0), 12: ('_left_screen', False, 0), 17: ('transmaskwallscan_', True, 0)},
    'can_pick_wall_sprite_': {3: ('_picking_state', False, 0)},
})
drawsprite_wall_pick_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 38, 4, 9, False, [1, 2], [2, 1], 0, '_picking_x'],
        [1, 44, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 59, 4, 9, False, [1, 2], [2, 3], 0, '_right_screen'],
        [1, 74, 4, 9, False, [1, 2], [2, 4], 0, '_picking_y'],
        [1, 83, 4, 9, False, [1, 2], [2, 5], 0, '_upper_wall'],
        [1, 101, 4, 9, False, [1, 2], [2, 6], 0, '_lower_wall'],
        [1, 147, 4, 9, False, [1, 2], [2, 7], 0, '_selected_sector'],
        [1, 165, 4, 9, False, [1, 2], [2, 8], 0, '_selected_wall'],
        [1, 177, 4, 9, False, [1, 2], [2, 9], 0, '_picking_state'],
        [1, 183, 4, 9, False, [1, 2], [2, 10], 0, '_selected_kind'],
        [1, 237, 4, 9, False, [1, 2], [2, 11], 0, '_texture_columns'],
        [1, 243, 4, 9, False, [1, 2], [2, 3], 0, '_right_screen'],
        [1, 248, 4, 9, False, [1, 2], [2, 12], 0, '_depth_columns'],
        [1, 253, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 258, 4, 9, False, [1, 2], [2, 6], 0, '_lower_wall'],
        [1, 263, 4, 9, False, [1, 2], [2, 5], 0, '_upper_wall'],
        [1, 268, 4, 9, True, [1, 2], [2, 13], 0, 'maskwallscan_'],
        [1, 285, 4, 9, False, [1, 2], [2, 3], 0, '_right_screen'],
        [1, 290, 4, 9, False, [1, 2], [2, 2], 0, '_left_screen'],
        [1, 295, 4, 9, True, [1, 2], [2, 14], 0, 'transmaskwallscan_'],
        [1, 304, 4, 9, False, [1, 2], [2, 9], 0, '_picking_state'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'more_wall_occluders_',
    'picking_inside_left_',
    'picking_inside_right_',
    'picking_row_offset_',
    'read_wall_picking_y_',
    'picking_inside_upper_',
    'picking_inside_lower_',
    'publish_wall_pick_',
    'wall_sprite_is_translucent_',
    'raster_opaque_wall_sprite_',
    'raster_translucent_wall_sprite_',
    'can_pick_wall_sprite_',
), drawsprite_wall_pick_records))
DATA_OFFSETS.update({
})

LEAVES.update({
    'drawsprite_floor_basis_floor_orientation_': (0x7456f, 3),
    'drawsprite_floor_basis_side_clip_flag_': (0x74578, 3),
    'drawsprite_floor_basis_camera_above_': (0x7457d, 15),
    'drawsprite_floor_basis_camera_side_bit_': (0x7458c, 8),
    'drawsprite_floor_basis_floor_clip_from_above_': (0x74594, 3),
    'drawsprite_floor_basis_set_blocked_side_': (0x74597, 3),
    'drawsprite_floor_basis_normalize_blocked_side_': (0x7459a, 5),
    'drawsprite_floor_basis_compare_blocked_side_': (0x7459f, 2),
    'drawsprite_floor_basis_tile_sizes_': (0x745c6, 28),
    'drawsprite_floor_basis_load_camera_x_': (0x745e2, 6),
    'drawsprite_floor_basis_store_tile_height_': (0x745e8, 7),
    'drawsprite_floor_basis_camera_relative_y_': (0x745ef, 17),
    'drawsprite_floor_basis_camera_relative_x_': (0x74600, 8),
    'drawsprite_floor_basis_depth_rotation_inputs_': (0x74608, 19),
    'drawsprite_floor_basis_horizontal_rotation_inputs_': (0x7462a, 24),
    'drawsprite_floor_basis_publish_horizontal_rotation_': (0x74651, 9),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_basis_floor_orientation_': ('is_floor_sprite_', 0, 3, 12),
    'drawsprite_floor_basis_side_clip_flag_': ('floor_sprite_has_side_clip_', 0, 3, 8),
    'drawsprite_floor_basis_camera_above_': ('camera_above_floor_sprite_', 14, 29, 43),
    'drawsprite_floor_basis_camera_side_bit_': ('camera_side_bit_', 0, 8, 9),
    'drawsprite_floor_basis_floor_clip_from_above_': ('floor_sprite_cull_above_', 0, 3, 5),
    'drawsprite_floor_basis_set_blocked_side_': ('is_floor_sprite_', 3, 6, 12),
    'drawsprite_floor_basis_normalize_blocked_side_': ('camera_above_floor_sprite_', 29, 34, 43),
    'drawsprite_floor_basis_compare_blocked_side_': ('cull_floor_from_this_side_', 0, 2, 7),
    'drawsprite_floor_basis_tile_sizes_': ('load_floor_tile_size_', 22, 50, 59),
    'drawsprite_floor_basis_load_camera_x_': ('read_camera_x_', 0, 6, 7),
    'drawsprite_floor_basis_store_tile_height_': ('floor_tile_height_', 9, 16, 24),
    'drawsprite_floor_basis_camera_relative_y_': ('load_basis_origin_', 14, 31, 54),
    'drawsprite_floor_basis_camera_relative_x_': ('load_basis_origin_', 37, 45, 54),
    'drawsprite_floor_basis_depth_rotation_inputs_': ('props_for_depth_rotation_', 15, 34, 44),
    'drawsprite_floor_basis_horizontal_rotation_inputs_': ('begin_floor_side_rotation_', 15, 39, 41),
    'drawsprite_floor_basis_publish_horizontal_rotation_': ('save_floor_side_', 13, 22, 27),
})
LEAF_CONTEXT_SHA256.update({
    'is_floor_sprite_': '0548eb6113f29ab2b4abd7bb152212896900f716a58aa68ad11c846596bacdfe',
    'floor_sprite_has_side_clip_': '2f13f14676e46f4c3c220332bd8c3f0008d0ccd0b435826dbcd4e445cd209a02',
    'camera_above_floor_sprite_': '2dd59854159b7d03256c5dc10c0e19a6f68da5c2111ec05ce7f20c28a2316f2a',
    'floor_sprite_cull_above_': '94a3cc910c8328c20e71a2544fb1cab5da5752a53f07c522ecbca3cd0335ac54',
    'load_floor_tile_size_': 'da2750ecf5a0e8f751f86cc655e28a8c79966305983d32d14b3299732f268d41',
    'read_camera_x_': 'cc3d289525f97341f1ae0ecf520652438d1cb5e29806742b4a00967a8fbc5eb1',
    'floor_tile_height_': '1e88b127fd509bb7fe9e60c119912fdc531004f8f2aa6ce17218a5b0b6696733',
    'load_basis_origin_': '9ac0909d9f9d3c89ce75fa5527f5085194cedb3d8470ae7f213947defd02424e',
    'props_for_depth_rotation_': 'c2676d7d850c40e45b17d6562130f51f542c46cf4df8b20a9c3332dcc3b56436',
    'camera_side_bit_': '453a5bef237612f3cacf9511bc057cc64cdac268739836906eae5b6e010f1bbf',
    'cull_floor_from_this_side_': 'ce9d5009d00dd283725e7cca229669866afd4323de9879f203b76c82f785a745',
    'begin_floor_side_rotation_': '118ee2d809d5dfb0b534c41eb4dcaee1ebda371e0d32912569fcdc753ca67280',
    'save_floor_side_': '4fcd298d86ed1a8c6b8fc2409fafa0e1431af0afc437f5be763e7d1625890941',
})
LEAF_CONTEXT_FIXUPS.update({
    'camera_above_floor_sprite_': {19: ('_globalposz', False, 0)},
    'load_floor_tile_size_': {38: ('_tile_widths', False, 0), 46: ('_tile_heights', False, 0)},
    'read_camera_x_': {2: ('_globalposx', False, 0)},
    'load_basis_origin_': {20: ('_globalposy', False, 0), 33: ('_globalposx', False, 0)},
    'props_for_depth_rotation_': {17: ('_view_ray_y', False, 0), 26: ('_view_ray_x', False, 0)},
    'begin_floor_side_rotation_': {21: ('_view_ray_y', False, 0), 26: ('_floor_depth', False, 0), 33: ('_view_ray_x', False, 0)},
    'save_floor_side_': {18: ('_floor_side', False, 0)},
})
drawsprite_floor_basis_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 39, 4, 9, False, [1, 2], [2, 1], 0, '_globalposz'],
        [1, 106, 4, 9, False, [1, 2], [2, 2], 0, '_tile_widths'],
        [1, 114, 4, 9, False, [1, 2], [2, 3], 0, '_tile_heights'],
        [1, 129, 4, 9, False, [1, 2], [2, 4], 0, '_globalposx'],
        [1, 178, 4, 9, False, [1, 2], [2, 5], 0, '_globalposy'],
        [1, 191, 4, 9, False, [1, 2], [2, 4], 0, '_globalposx'],
        [1, 229, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_y'],
        [1, 238, 4, 9, False, [1, 2], [2, 7], 0, '_view_ray_x'],
        [1, 293, 4, 9, False, [1, 2], [2, 6], 0, '_view_ray_y'],
        [1, 298, 4, 9, False, [1, 2], [2, 8], 0, '_floor_depth'],
        [1, 305, 4, 9, False, [1, 2], [2, 7], 0, '_view_ray_x'],
        [1, 331, 4, 9, False, [1, 2], [2, 9], 0, '_floor_side'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'is_floor_sprite_',
    'floor_sprite_has_side_clip_',
    'camera_above_floor_sprite_',
    'floor_sprite_cull_above_',
    'load_floor_tile_size_',
    'read_camera_x_',
    'floor_tile_height_',
    'load_basis_origin_',
    'props_for_depth_rotation_',
    'camera_side_bit_',
    'cull_floor_from_this_side_',
    'begin_floor_side_rotation_',
    'save_floor_side_',
), drawsprite_floor_basis_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_wall_floor_basis_reused_wall_basis_x_flip_flag_'] = (0x745a7, 9)
LEAF_CODE_SLICES['drawsprite_wall_floor_basis_reused_wall_basis_x_flip_flag_'] = ('wall_x_flip_', 13, 22, 38)
LEAVES['drawsprite_wall_floor_basis_reused_wall_basis_invert_x_'] = (0x745b2, 2)
LEAF_CODE_SLICES['drawsprite_wall_floor_basis_reused_wall_basis_invert_x_'] = ('invert_wall_x_', 0, 2, 3)
LEAVES['drawsprite_wall_floor_basis_reused_wall_basis_y_flip_flag_'] = (0x745b4, 7)
LEAF_CODE_SLICES['drawsprite_wall_floor_basis_reused_wall_basis_y_flip_flag_'] = ('wall_y_flip_', 13, 20, 22)
LEAVES['drawsprite_wall_floor_basis_reused_wall_basis_y_flip_test_'] = (0x745bb, 2)
LEAF_CODE_SLICES['drawsprite_wall_floor_basis_reused_wall_basis_y_flip_test_'] = ('wall_x_flip_', 20, 22, 38)
LEAVES['drawsprite_wall_floor_basis_reused_wall_basis_invert_y_'] = (0x745bf, 7)
LEAF_CODE_SLICES['drawsprite_wall_floor_basis_reused_wall_basis_invert_y_'] = ('invert_wall_y_', 16, 23, 25)
DATA_OFFSETS.update({
    '_floor_depth': 0x199130,
    '_floor_side': 0x1990b0,
})

LEAVES.update({
    'drawsprite_floor_angle_relative_angle_': (0x7465a, 25),
    'drawsprite_floor_angle_quarter_turn_': (0x74673, 15),
    'drawsprite_floor_angle_cosine_': (0x74682, 8),
    'drawsprite_floor_angle_store_cosine_': (0x7468a, 7),
    'drawsprite_floor_angle_sine_': (0x74691, 8),
    'drawsprite_floor_angle_store_sine_': (0x74699, 7),
    'drawsprite_floor_angle_half_width_': (0x746a0, 10),
    'drawsprite_floor_angle_x_origin_': (0x746aa, 3),
    'drawsprite_floor_angle_repeat_x_': (0x746ad, 5),
    'drawsprite_floor_angle_scale_x_': (0x746b2, 3),
    'drawsprite_floor_angle_zero_repeat_y_': (0x746b5, 2),
    'drawsprite_floor_angle_load_height_': (0x746b7, 7),
    'drawsprite_floor_angle_y_origin_': (0x746be, 7),
    'drawsprite_floor_angle_half_height_': (0x746c5, 2),
    'drawsprite_floor_angle_repeat_y_': (0x746c7, 3),
    'drawsprite_floor_angle_height_origin_': (0x746ca, 2),
    'drawsprite_floor_angle_scale_y_': (0x746cc, 3),
    'drawsprite_floor_angle_stage_pivot_depth_': (0x746cf, 22),
    'drawsprite_floor_angle_stage_pivot_side_': (0x746f4, 36),
    'drawsprite_floor_angle_apply_side_pivot_': (0x74727, 18),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_angle_relative_angle_': ('relative_floor_angle_', 1, 26, 28),
    'drawsprite_floor_angle_quarter_turn_': ('floor_quarter_turn_', 9, 24, 32),
    'drawsprite_floor_angle_cosine_': ('quick_floor_cosine_', 0, 8, 9),
    'drawsprite_floor_angle_store_cosine_': ('floor_read_cosine_', 19, 26, 28),
    'drawsprite_floor_angle_sine_': ('quick_floor_sine_', 0, 8, 9),
    'drawsprite_floor_angle_store_sine_': ('floor_read_sine_', 19, 26, 28),
    'drawsprite_floor_angle_half_width_': ('prepare_floor_x_offset_', 18, 28, 47),
    'drawsprite_floor_angle_x_origin_': ('apply_floor_width_origin_', 0, 3, 4),
    'drawsprite_floor_angle_repeat_x_': ('read_x_repeat_', 0, 5, 11),
    'drawsprite_floor_angle_scale_x_': ('multiply_floor_width_', 0, 3, 4),
    'drawsprite_floor_angle_zero_repeat_y_': ('read_y_repeat_', 0, 2, 12),
    'drawsprite_floor_angle_load_height_': ('floor_half_height_', 16, 23, 30),
    'drawsprite_floor_angle_y_origin_': ('load_floor_y_origin_', 16, 23, 28),
    'drawsprite_floor_angle_half_height_': ('floor_half_height_', 23, 25, 30),
    'drawsprite_floor_angle_repeat_y_': ('read_y_repeat_', 2, 5, 12),
    'drawsprite_floor_angle_height_origin_': ('add_floor_height_origin_', 0, 2, 3),
    'drawsprite_floor_angle_scale_y_': ('multiply_floor_height_', 0, 3, 4),
    'drawsprite_floor_angle_stage_pivot_depth_': ('stage_floor_pivot_depth_', 24, 46, 55),
    'drawsprite_floor_angle_stage_pivot_side_': ('stage_floor_pivot_side_', 28, 64, 66),
    'drawsprite_floor_angle_apply_side_pivot_': ('apply_floor_horizontal_pivot_', 14, 32, 37),
})
LEAF_CONTEXT_SHA256.update({
    'relative_floor_angle_': '4b797589e69e8f43f15ee0331a4ef6e52f2ed1ee4d033bed644448972e9ca2fb',
    'floor_quarter_turn_': '11b68049b0826ca85e9d4778837578706c259ebcda796e528f67c3be877030c7',
    'floor_read_cosine_': '56d94069bf061fb4a55ade00bac57833501b5dffd95e1bac79aefc96eba0cd67',
    'floor_read_sine_': 'd7408349d06f416bad79f2d7f3ccbe5bafe6987ff0e3d50c79dfe0881659d0bb',
    'prepare_floor_x_offset_': 'efea8c11c370011414971c4b7d59263e76c2efdae50b9b7b6118ac55a2a73908',
    'quick_floor_cosine_': '14b543aa1a5026be44cd41a90b690a19c637fb7deee5d8d8acebeb893c4cfe61',
    'quick_floor_sine_': '1b848b7e878cfc6bf6d9b338ef73e99315968a572b91c8fd0c4f46feb4b35840',
    'read_x_repeat_': 'b742e5686bf7ef6bb5c1ba8df3bc44c1e964a0e0365f56dc0448bf7d52f51ec5',
    'apply_floor_width_origin_': '9105c6ab680b17f8f37147599d9cf5d8748f2626596f57d096439ab1b8a7f369',
    'multiply_floor_width_': 'f3d0fa2515b78ede8f960948d15701e8d5fe2f57d33c0f5ce9af1786101692d2',
    'read_y_repeat_': '54611804581fb998cfda20df7f97fb2a182e46e34e605c84a9bb98e80d2a2118',
    'floor_half_height_': '2aa6fb0d54ae964954abeecda41907c70a1a2f0e3c82eb717b03ce9810b1c3be',
    'load_floor_y_origin_': '7cdd069f8c6ecd4abd9e5259cd4ad6c9e7f26e12b7f962ec0a332101101283e0',
    'add_floor_height_origin_': 'fe13546a1cf82c5f284cde9ee93c16573746d1689174906c443240aa25dcb420',
    'multiply_floor_height_': 'd50a2851a684d828eeb533e68f05936fd7823d2d6a7ea0394891da74072f406f',
    'stage_floor_pivot_depth_': '74ca4353c7b761382fea5426bd1ce2f1d81167d8ecbadcdd65d91fcf9d16e8ee',
    'stage_floor_pivot_side_': 'd5c1ace7e6b2d8d24c2a0a381d12a987ae55541987e1b5ceff7f1d6b5af3176b',
    'apply_floor_horizontal_pivot_': '61196270bb052e83c0b80656eb490689ce3d50a8aa378498f13bb561e566400a',
})
LEAF_CONTEXT_FIXUPS.update({
    'relative_floor_angle_': {8: ('_view_angle', False, 0)},
    'floor_read_cosine_': {15: ('_sine_table', False, 0)},
    'floor_read_sine_': {15: ('_sine_table', False, 0)},
    'quick_floor_cosine_': {4: ('_sine_table', False, 0)},
    'quick_floor_sine_': {4: ('_sine_table', False, 0)},
    'stage_floor_pivot_side_': {41: ('_floor_depth', False, 0), 60: ('_floor_depth', False, 0)},
    'apply_floor_horizontal_pivot_': {16: ('_floor_side', False, 0), 28: ('_floor_side', False, 0)},
})
drawsprite_floor_angle_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 8, 4, 9, False, [1, 2], [2, 1], 0, '_view_angle'],
        [1, 75, 4, 9, False, [1, 2], [2, 2], 0, '_sine_table'],
        [1, 103, 4, 9, False, [1, 2], [2, 2], 0, '_sine_table'],
        [1, 167, 4, 9, False, [1, 2], [2, 2], 0, '_sine_table'],
        [1, 176, 4, 9, False, [1, 2], [2, 2], 0, '_sine_table'],
        [1, 373, 4, 9, False, [1, 2], [2, 3], 0, '_floor_depth'],
        [1, 392, 4, 9, False, [1, 2], [2, 3], 0, '_floor_depth'],
        [1, 414, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 426, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'relative_floor_angle_',
    'floor_quarter_turn_',
    'floor_read_cosine_',
    'floor_read_sine_',
    'prepare_floor_x_offset_',
    'quick_floor_cosine_',
    'quick_floor_sine_',
    'read_x_repeat_',
    'apply_floor_width_origin_',
    'multiply_floor_width_',
    'read_y_repeat_',
    'floor_half_height_',
    'load_floor_y_origin_',
    'add_floor_height_origin_',
    'multiply_floor_height_',
    'stage_floor_pivot_depth_',
    'stage_floor_pivot_side_',
    'apply_floor_horizontal_pivot_',
), drawsprite_floor_angle_records))

DATA_OFFSETS.update({
    '_view_angle': 0x289148,
})

LEAVES.update({
    'drawsprite_floor_quad_width_repeat_': (0x74739, 5),
    'drawsprite_floor_quad_scale_tile_width_': (0x7473e, 7),
    'drawsprite_floor_quad_load_sprite_': (0x74745, 4),
    'drawsprite_floor_quad_clear_y_repeat_': (0x74749, 2),
    'drawsprite_floor_quad_save_width_in_ebx_': (0x7474b, 2),
    'drawsprite_floor_quad_load_y_repeat_': (0x7474d, 3),
    'drawsprite_floor_quad_load_width_sine_': (0x74750, 7),
    'drawsprite_floor_quad_save_width_': (0x74757, 4),
    'drawsprite_floor_quad_publish_first_depth_': (0x74761, 24),
    'drawsprite_floor_quad_load_width_cosine_': (0x74779, 7),
    'drawsprite_floor_quad_horizontal_from_pivot_': (0x74786, 8),
    'drawsprite_floor_quad_stage_height_': (0x7478e, 2),
    'drawsprite_floor_quad_save_near_side_': (0x74790, 5),
    'drawsprite_floor_quad_load_height_cosine_': (0x74795, 7),
    'drawsprite_floor_quad_stage_other_corners_': (0x747a2, 15),
    'drawsprite_floor_quad_publish_far_corners_': (0x747b7, 57),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_quad_width_repeat_': ('quad_x_repeat_', 0, 5, 11),
    'drawsprite_floor_quad_scale_tile_width_': ('quad_x_extent_', 13, 20, 28),
    'drawsprite_floor_quad_load_sprite_': ('quad_sprite_ptr_', 13, 17, 22),
    'drawsprite_floor_quad_clear_y_repeat_': ('quad_y_repeat_', 0, 2, 12),
    'drawsprite_floor_quad_save_width_in_ebx_': ('quad_width_in_ebx_', 0, 2, 3),
    'drawsprite_floor_quad_load_y_repeat_': ('quad_y_repeat_', 2, 5, 12),
    'drawsprite_floor_quad_load_width_sine_': ('quad_sine_', 16, 23, 28),
    'drawsprite_floor_quad_save_width_': ('stash_quad_x_extent_', 9, 13, 15),
    'drawsprite_floor_quad_publish_first_depth_': ('quad_top_edge_', 17, 41, 50),
    'drawsprite_floor_quad_load_width_cosine_': ('quad_cosine_', 16, 23, 28),
    'drawsprite_floor_quad_horizontal_from_pivot_': ('quad_far_top_corner_', 4, 12, 20),
    'drawsprite_floor_quad_stage_height_': ('quad_height_in_ebx_', 0, 2, 3),
    'drawsprite_floor_quad_save_near_side_': ('quad_far_top_corner_', 12, 17, 20),
    'drawsprite_floor_quad_load_height_cosine_': ('quad_cosine_', 16, 23, 28),
    'drawsprite_floor_quad_stage_other_corners_': ('quad_stage_far_edge_', 16, 31, 36),
    'drawsprite_floor_quad_publish_far_corners_': ('quad_finish_corners_', 14, 71, 80),
})
LEAF_CONTEXT_SHA256.update({
    'quad_x_repeat_': 'eb9b38df954e974f85b42cff962488547018aa2507efd496f4a2f1d7ddd36d35',
    'quad_x_extent_': '64146c5004e345c8382d60508b7629ad0e03359964564dfe054217f74853eafd',
    'quad_y_repeat_': '522846df9dbc9d99495ae9e2bf672ba23835da38830099b88e752f78291e523e',
    'stash_quad_x_extent_': '1c0529ecf4ea18d97abf0036400946268176a6583c6382a0739a17bd13924286',
    'quad_top_edge_': 'ff38e9350b33920b6169fd731628acae8cc7486bd868e08fd9284a237e6d4ddc',
    'quad_far_top_corner_': 'ac1486fe9f602323bfc5ac5a376ed84f1ffd195263ff2975bd5a15ef60398dc0',
    'quad_stage_far_edge_': '3855993bb252186edf0b4d227e80303f8462e618bac5186a3813194a52f066ba',
    'quad_finish_corners_': 'e4c2693b4586ccdac378bcd637dbd050fdf013622a5be13576c6216d3755ddcc',
    'quad_sprite_ptr_': '5676ff6d08163291956fc6c02e514a91cd33455efb6a400156b7c56897a0b9e8',
    'quad_width_in_ebx_': 'd2e2d41b1525fab87b3076558705aa4d59de37e3140524c4fe3564cf9db24275',
    'quad_height_in_ebx_': '893895e09a4b3955b9e6f386b5da3cb3b99ecb926d4e11f0d257729ae2382a91',
    'quad_sine_': 'ecb3e0775f6033f1d1fe0f20d52451cfe168826b9691ac56949b8da4abda5623',
    'quad_cosine_': '8af13b91eef1bdcb90c3b0b8cb8af148e8b4b892134619067dccb9de3a69bf5f',
})
LEAF_CONTEXT_FIXUPS.update({
    'quad_top_edge_': {19: ('_floor_depth', False, 0), 34: ('_floor_depth', False, 4)},
    'quad_far_top_corner_': {6: ('_floor_side', False, 0), 13: ('_floor_side', False, 4)},
    'quad_finish_corners_': {17: ('_floor_depth', False, 4), 26: ('_floor_depth', False, 8), 31: ('_floor_side', False, 4), 38: ('_floor_side', False, 8), 43: ('_floor_depth', False, 0), 50: ('_floor_depth', False, 12), 55: ('_floor_side', False, 0), 67: ('_floor_side', False, 12)},
})
drawsprite_floor_quad_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 85, 4, 9, False, [1, 2], [2, 1], 0, '_floor_depth'],
        [1, 100, 4, 9, False, [1, 2], [2, 1], 0, '_floor_depth'],
        [1, 122, 4, 9, False, [1, 2], [2, 2], 0, '_floor_side'],
        [1, 129, 4, 9, False, [1, 2], [2, 2], 0, '_floor_side'],
        [1, 189, 4, 9, False, [1, 2], [2, 1], 0, '_floor_depth'],
        [1, 198, 4, 9, False, [1, 2], [2, 1], 0, '_floor_depth'],
        [1, 203, 4, 9, False, [1, 2], [2, 2], 0, '_floor_side'],
        [1, 210, 4, 9, False, [1, 2], [2, 2], 0, '_floor_side'],
        [1, 215, 4, 9, False, [1, 2], [2, 1], 0, '_floor_depth'],
        [1, 222, 4, 9, False, [1, 2], [2, 1], 0, '_floor_depth'],
        [1, 227, 4, 9, False, [1, 2], [2, 2], 0, '_floor_side'],
        [1, 239, 4, 9, False, [1, 2], [2, 2], 0, '_floor_side'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'quad_x_repeat_',
    'quad_x_extent_',
    'quad_y_repeat_',
    'stash_quad_x_extent_',
    'quad_top_edge_',
    'quad_far_top_corner_',
    'quad_stage_far_edge_',
    'quad_finish_corners_',
    'quad_sprite_ptr_',
    'quad_width_in_ebx_',
    'quad_height_in_ebx_',
    'quad_sine_',
    'quad_cosine_',
), drawsprite_floor_quad_records))

DATA_OFFSETS.update({
})

LEAVES.update({
    'drawsprite_floor_axis_height_ratio_inputs_': (0x747f0, 22),
    'drawsprite_floor_axis_preserve_depth_delta_': (0x74806, 4),
    'drawsprite_floor_axis_test_eye_height_': (0x7480e, 7),
    'drawsprite_floor_axis_mapping_flags_': (0x7481b, 4),
    'drawsprite_floor_axis_broadcast_eye_height_': (0x7481f, 18),
    'drawsprite_floor_axis_normal_second_corner_': (0x74833, 5),
    'drawsprite_floor_axis_normal_mapping_': (0x74838, 11),
    'drawsprite_floor_axis_select_flipped_corner_': (0x74845, 7),
    'drawsprite_floor_axis_select_flipped_end_': (0x7484c, 5),
    'drawsprite_floor_axis_save_flipped_second_': (0x74851, 4),
    'drawsprite_floor_axis_publish_base_': (0x74855, 45),
    'drawsprite_floor_axis_stage_axis_indices_': (0x74882, 17),
    'drawsprite_floor_axis_read_end_depth_': (0x74893, 7),
    'drawsprite_floor_axis_depth_delta_and_start_side_': (0x7489a, 8),
    'drawsprite_floor_axis_read_end_side_': (0x748a2, 7),
    'drawsprite_floor_axis_finish_axis_deltas_': (0x748a9, 14),
    'drawsprite_floor_axis_save_length_4f2c6_': (0x748c6, 2),
    'drawsprite_floor_axis_load_x_guard_4f2c6_': (0x748c8, 4),
    'drawsprite_floor_axis_test_x_guard_4f2c6_': (0x748cc, 2),
    'drawsprite_floor_axis_check_x_guard_4f2c6_': (0x748d0, 7),
    'drawsprite_floor_axis_load_y_guard_4f2c6_': (0x748dd, 2),
    'drawsprite_floor_axis_test_y_guard_4f2c6_': (0x748df, 2),
    'drawsprite_floor_axis_check_y_guard_4f2c6_': (0x748e3, 7),
    'drawsprite_floor_axis_read_x_axis_4f2c6_': (0x748f0, 4),
    'drawsprite_floor_axis_set_denominator_4f2c6_': (0x748f4, 2),
    'drawsprite_floor_axis_scale_x_axis_4f2c6_': (0x748f6, 8),
    'drawsprite_floor_axis_write_column_x_': (0x74900, 5),
    'drawsprite_floor_axis_load_column_y_': (0x74905, 2),
    'drawsprite_floor_axis_scale_column_y_': (0x74907, 8),
    'drawsprite_floor_axis_load_mapping_start_': (0x74911, 7),
    'drawsprite_floor_axis_write_column_y_': (0x74918, 5),
    'drawsprite_floor_axis_row_end_side_': (0x7491d, 7),
    'drawsprite_floor_axis_row_end_depth_': (0x74924, 7),
    'drawsprite_floor_axis_row_start_depth_': (0x7492b, 6),
    'drawsprite_floor_axis_row_start_side_': (0x74931, 6),
    'drawsprite_floor_axis_stage_row_axis_': (0x74937, 14),
    'drawsprite_floor_axis_save_length_4f354_': (0x74954, 2),
    'drawsprite_floor_axis_load_x_guard_4f354_': (0x74956, 4),
    'drawsprite_floor_axis_test_x_guard_4f354_': (0x7495a, 2),
    'drawsprite_floor_axis_check_x_guard_4f354_': (0x7495e, 7),
    'drawsprite_floor_axis_load_y_guard_4f354_': (0x7496b, 2),
    'drawsprite_floor_axis_test_y_guard_4f354_': (0x7496d, 2),
    'drawsprite_floor_axis_check_y_guard_4f354_': (0x74971, 7),
    'drawsprite_floor_axis_read_x_axis_4f354_': (0x7497e, 4),
    'drawsprite_floor_axis_set_denominator_4f354_': (0x74982, 2),
    'drawsprite_floor_axis_scale_x_axis_4f354_': (0x74984, 8),
    'drawsprite_floor_axis_write_row_x_': (0x7498e, 5),
    'drawsprite_floor_axis_load_row_y_': (0x74993, 2),
    'drawsprite_floor_axis_scale_row_y_': (0x74995, 8),
    'drawsprite_floor_axis_write_row_y_': (0x7499f, 5),
    'drawsprite_floor_axis_check_floor_back_face_': (0x749a4, 7),
    'drawsprite_floor_axis_swap_corner_winding_': (0x749ad, 56),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_axis_height_ratio_inputs_': ('floor_height_ratio_inputs_', 13, 35, 49),
    'drawsprite_floor_axis_preserve_depth_delta_': ('save_height_delta_', 9, 13, 21),
    'drawsprite_floor_axis_test_eye_height_': ('floor_height_visible_', 0, 7, 15),
    'drawsprite_floor_axis_mapping_flags_': ('load_floor_mapping_flags_', 13, 17, 25),
    'drawsprite_floor_axis_broadcast_eye_height_': ('publish_floor_height_', 0, 18, 26),
    'drawsprite_floor_axis_normal_second_corner_': ('normal_second_corner_', 0, 5, 6),
    'drawsprite_floor_axis_normal_mapping_': ('record_normal_second_corner_', 10, 21, 30),
    'drawsprite_floor_axis_select_flipped_corner_': ('record_flipped_second_corner_', 11, 18, 37),
    'drawsprite_floor_axis_select_flipped_end_': ('record_flipped_second_corner_', 22, 27, 37),
    'drawsprite_floor_axis_save_flipped_second_': ('record_flipped_second_corner_', 18, 22, 37),
    'drawsprite_floor_axis_publish_base_': ('publish_floor_mapping_base_', 0, 45, 46),
    'drawsprite_floor_axis_stage_axis_indices_': ('floor_axis_deltas_', 16, 33, 83),
    'drawsprite_floor_axis_read_end_depth_': ('get_other_floor_depth_', 0, 7, 8),
    'drawsprite_floor_axis_depth_delta_and_start_side_': ('floor_axis_deltas_', 44, 52, 83),
    'drawsprite_floor_axis_read_end_side_': ('get_other_floor_side_', 0, 7, 8),
    'drawsprite_floor_axis_finish_axis_deltas_': ('floor_axis_deltas_', 58, 72, 83),
    'drawsprite_floor_axis_save_length_4f2c6_': ('save_floor_length_', 0, 2, 3),
    'drawsprite_floor_axis_load_x_guard_4f2c6_': ('get_axis_numerator_', 13, 17, 22),
    'drawsprite_floor_axis_test_x_guard_4f2c6_': ('floor_axis_non_degenerate_', 0, 2, 20),
    'drawsprite_floor_axis_check_x_guard_4f2c6_': ('floor_axis_non_degenerate_', 4, 11, 20),
    'drawsprite_floor_axis_load_y_guard_4f2c6_': ('transfer_axis_side_', 0, 2, 3),
    'drawsprite_floor_axis_test_y_guard_4f2c6_': ('floor_axis_non_degenerate_', 0, 2, 20),
    'drawsprite_floor_axis_check_y_guard_4f2c6_': ('floor_axis_non_degenerate_', 4, 11, 20),
    'drawsprite_floor_axis_read_x_axis_4f2c6_': ('get_axis_numerator_', 13, 17, 22),
    'drawsprite_floor_axis_set_denominator_4f2c6_': ('stage_axis_denominator_', 0, 2, 3),
    'drawsprite_floor_axis_scale_x_axis_4f2c6_': ('stage_axis_numerator_', 1, 9, 11),
    'drawsprite_floor_axis_write_column_x_': ('set_floor_map_column_x_', 0, 5, 6),
    'drawsprite_floor_axis_load_column_y_': ('transfer_axis_side_', 0, 2, 3),
    'drawsprite_floor_axis_scale_column_y_': ('stage_axis_numerator_', 1, 9, 11),
    'drawsprite_floor_axis_load_mapping_start_': ('load_axis_corner_slot_', 16, 23, 28),
    'drawsprite_floor_axis_write_column_y_': ('set_floor_map_column_y_', 0, 5, 6),
    'drawsprite_floor_axis_row_end_side_': ('get_row_end_side_', 0, 7, 8),
    'drawsprite_floor_axis_row_end_depth_': ('get_row_end_depth_', 0, 7, 8),
    'drawsprite_floor_axis_row_start_depth_': ('get_row_start_depth_', 0, 6, 7),
    'drawsprite_floor_axis_row_start_side_': ('get_row_start_side_', 0, 6, 7),
    'drawsprite_floor_axis_stage_row_axis_': ('stage_row_axis_', 11, 25, 35),
    'drawsprite_floor_axis_save_length_4f354_': ('save_floor_length_', 0, 2, 3),
    'drawsprite_floor_axis_load_x_guard_4f354_': ('get_axis_numerator_', 13, 17, 22),
    'drawsprite_floor_axis_test_x_guard_4f354_': ('floor_axis_non_degenerate_', 0, 2, 20),
    'drawsprite_floor_axis_check_x_guard_4f354_': ('floor_axis_non_degenerate_', 4, 11, 20),
    'drawsprite_floor_axis_load_y_guard_4f354_': ('transfer_axis_side_', 0, 2, 3),
    'drawsprite_floor_axis_test_y_guard_4f354_': ('floor_axis_non_degenerate_', 0, 2, 20),
    'drawsprite_floor_axis_check_y_guard_4f354_': ('floor_axis_non_degenerate_', 4, 11, 20),
    'drawsprite_floor_axis_read_x_axis_4f354_': ('get_axis_numerator_', 13, 17, 22),
    'drawsprite_floor_axis_set_denominator_4f354_': ('stage_axis_denominator_', 0, 2, 3),
    'drawsprite_floor_axis_scale_x_axis_4f354_': ('stage_axis_numerator_', 1, 9, 11),
    'drawsprite_floor_axis_write_row_x_': ('set_floor_map_row_x_', 0, 5, 6),
    'drawsprite_floor_axis_load_row_y_': ('transfer_axis_side_', 0, 2, 3),
    'drawsprite_floor_axis_scale_row_y_': ('stage_axis_numerator_', 1, 9, 11),
    'drawsprite_floor_axis_write_row_y_': ('set_floor_map_row_y_', 0, 5, 6),
    'drawsprite_floor_axis_check_floor_back_face_': ('floor_back_face_', 0, 7, 12),
    'drawsprite_floor_axis_swap_corner_winding_': ('reverse_floor_corners_', 13, 69, 74),
})
LEAF_CONTEXT_SHA256.update({
    'floor_height_ratio_inputs_': '6d5f575657faf80fab4f9db5e216b12deee34151ce207a5883d5b3707cde8ca2',
    'floor_height_visible_': 'faae83326ee87de058fb0daeaeb6dc1bcc0b740b6d0d3225c69ed30f1c735ecb',
    'load_floor_mapping_flags_': 'ceb7b07cd5f338cd2557704603a3c49315826e24bae86f3cf4d98a5811db1dae',
    'publish_floor_height_': '654dc156644298183136c9672f8de6e2702ad0a7f2d96db0d132754fe943a77a',
    'publish_floor_mapping_base_': '0385b6c7a177a2ffcacd501e4bffe8b32b68a553f7ce9673297e98f7f0660174',
    'save_height_delta_': 'deccc7c3c997eace722841c4cf9a1680ff2bebf8ef47849deba74c83c6d2b2a7',
    'normal_second_corner_': '887c8e7a39a7d06135a4d55a0d03f440d4bf635b4497afcd4ae310c0dc79c448',
    'record_normal_second_corner_': '34d1bf4b9c50410258a2eaf61248cad9b46c93fb2261fb2e534dfc2f0536521f',
    'record_flipped_second_corner_': '2bd4dd165f53aa2ccc391a9003afe796b3f5959567883003cf5ffa28e500795e',
    'floor_axis_deltas_': '801375cbeabf483a3b44ada393cf8a30218b5f1025d1b898988117f7c52d8e35',
    'get_other_floor_depth_': 'b12c44ba0c6b0dc276c28ee543f0f959ee08ddbb4311366f9458fb0bd012fb31',
    'get_other_floor_side_': '83f8363d3ca44c14624c1af9eeb9bd56479a3850c096aa8bfe73cec7e3358825',
    'floor_axis_non_degenerate_': 'f62dcd40352d48b90ddcf99e0f5020dd4d7866e26fb1dbe980e51bf7012cace9',
    'save_floor_length_': 'fd514a9c469c11bbc15aca7e1bee53382e509df1f84b6c78a46865273a57c6f7',
    'get_axis_numerator_': 'eaacf23b32da949368936978382ddd0c14045558e1ff91e641031a02b4618da7',
    'stage_axis_denominator_': 'e93e4e160540a3379756c59f1c1b779ce758b5b547f68685fdf17de27c611591',
    'stage_axis_numerator_': 'da7248aab048754fedeebedb1630ac4df3eac39405a2f627b506472f2d322932',
    'transfer_axis_side_': '0312cd9d2c05dd6fb9cc4d9354b2ced50b66abb0ffd5a311e6685411813ee8ce',
    'set_floor_map_column_x_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'set_floor_map_column_y_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'set_floor_map_row_x_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'set_floor_map_row_y_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'load_axis_corner_slot_': 'ff78aca1b26f23c8c53ec6c7f719c5e9ed370a07c4dda91de299d2c29854e77e',
    'get_row_end_side_': '57c437e8c10b47089f6f908ee5219c108927e9f496849d0d3a916d86d17113f4',
    'get_row_end_depth_': '8bbcdeee2d1c04e700a4e497c6848b720a65aacd3b61d3f154073150d9982a62',
    'get_row_start_depth_': '9774e7e6da85df0fd45543044842ebd4ccddb5c58bc77280e0c5c140bb4fec77',
    'get_row_start_side_': 'f88c4b0a9351e38692ae5938a6a5c62b53f114ed7dc7684f2252f7900319d0fc',
    'stage_row_axis_': '2d8fb024406342601adf02009cb88886e2cd5ea7361991b3b9022395a7963957',
    'floor_back_face_': 'baefe4095a9938534e84f41cc4ff989b8811f42565082be009ec4a88bed5aa30',
    'reverse_floor_corners_': '76106f5c649890c38d41a2d791a4be1779753409aeca2132bf3d9dcc3b22565b',
})
LEAF_CONTEXT_FIXUPS.update({
    'floor_height_ratio_inputs_': {15: ('_globalposz', False, 0), 24: ('_floor_z_scale', False, 0)},
    'floor_height_visible_': {1: ('_floor_eye_height', False, 0)},
    'publish_floor_height_': {1: ('_floor_eye_height', False, 4), 6: ('_floor_eye_height', False, 8), 11: ('_floor_eye_height', False, 12)},
    'publish_floor_mapping_base_': {5: ('_floor_side', False, 0), 13: ('_mapped_floor_side', False, 0), 19: ('_floor_depth', False, 0), 27: ('_mapped_floor_depth', False, 0), 33: ('_floor_eye_height', False, 0), 41: ('_mapped_floor_height', False, 0)},
    'floor_axis_deltas_': {29: ('_floor_depth', False, 0), 40: ('_floor_depth', False, 0), 46: ('_floor_side', False, 0), 54: ('_floor_side', False, 0)},
    'get_other_floor_depth_': {3: ('_floor_depth', False, 0)},
    'get_other_floor_side_': {3: ('_floor_side', False, 0)},
    'set_floor_map_column_x_': {1: ('_floor_map_column_x', False, 0)},
    'set_floor_map_column_y_': {1: ('_floor_map_column_y', False, 0)},
    'set_floor_map_row_x_': {1: ('_floor_map_row_x', False, 0)},
    'set_floor_map_row_y_': {1: ('_floor_map_row_y', False, 0)},
    'get_row_end_side_': {3: ('_floor_side', False, 0)},
    'get_row_end_depth_': {3: ('_floor_depth', False, 0)},
    'get_row_start_depth_': {2: ('_floor_depth', False, 0)},
    'get_row_start_side_': {2: ('_floor_side', False, 0)},
    'floor_back_face_': {2: ('_floor_eye_height', False, 0)},
    'reverse_floor_corners_': {14: ('_floor_side', False, 4), 23: ('_floor_side', False, 12), 28: ('_floor_side', False, 4), 37: ('_floor_side', False, 12), 42: ('_floor_depth', False, 4), 51: ('_floor_depth', False, 12), 56: ('_floor_depth', False, 4), 65: ('_floor_depth', False, 12)},
})
drawsprite_floor_axis_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 15, 4, 9, False, [1, 2], [2, 1], 0, '_globalposz'],
        [1, 24, 4, 9, False, [1, 2], [2, 2], 0, '_floor_z_scale'],
        [1, 50, 4, 9, False, [1, 2], [2, 3], 0, '_floor_eye_height'],
        [1, 90, 4, 9, False, [1, 2], [2, 3], 0, '_floor_eye_height'],
        [1, 95, 4, 9, False, [1, 2], [2, 3], 0, '_floor_eye_height'],
        [1, 100, 4, 9, False, [1, 2], [2, 3], 0, '_floor_eye_height'],
        [1, 120, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 128, 4, 9, False, [1, 2], [2, 5], 0, '_mapped_floor_side'],
        [1, 134, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 142, 4, 9, False, [1, 2], [2, 7], 0, '_mapped_floor_depth'],
        [1, 148, 4, 9, False, [1, 2], [2, 3], 0, '_floor_eye_height'],
        [1, 156, 4, 9, False, [1, 2], [2, 8], 0, '_mapped_floor_height'],
        [1, 284, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 295, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 301, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 309, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 341, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 349, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 417, 4, 9, False, [1, 2], [2, 9], 0, '_floor_map_column_x'],
        [1, 423, 4, 9, False, [1, 2], [2, 10], 0, '_floor_map_column_y'],
        [1, 429, 4, 9, False, [1, 2], [2, 11], 0, '_floor_map_row_x'],
        [1, 435, 4, 9, False, [1, 2], [2, 12], 0, '_floor_map_row_y'],
        [1, 471, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 479, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 486, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 493, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 535, 4, 9, False, [1, 2], [2, 3], 0, '_floor_eye_height'],
        [1, 559, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 568, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 573, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 582, 4, 9, False, [1, 2], [2, 4], 0, '_floor_side'],
        [1, 587, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 596, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 601, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 610, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'floor_height_ratio_inputs_',
    'floor_height_visible_',
    'load_floor_mapping_flags_',
    'publish_floor_height_',
    'publish_floor_mapping_base_',
    'save_height_delta_',
    'normal_second_corner_',
    'record_normal_second_corner_',
    'record_flipped_second_corner_',
    'floor_axis_deltas_',
    'get_other_floor_depth_',
    'get_other_floor_side_',
    'floor_axis_non_degenerate_',
    'save_floor_length_',
    'get_axis_numerator_',
    'stage_axis_denominator_',
    'stage_axis_numerator_',
    'transfer_axis_side_',
    'set_floor_map_column_x_',
    'set_floor_map_column_y_',
    'set_floor_map_row_x_',
    'set_floor_map_row_y_',
    'load_axis_corner_slot_',
    'get_row_end_side_',
    'get_row_end_depth_',
    'get_row_start_depth_',
    'get_row_start_side_',
    'stage_row_axis_',
    'floor_back_face_',
    'reverse_floor_corners_',
), drawsprite_floor_axis_records))
DATA_OFFSETS.update({
    '_floor_eye_height': 0x199110,
    '_floor_z_scale': 0x287e7c,
    '_mapped_floor_side': 0x286abc,
    '_mapped_floor_depth': 0x286ac0,
    '_mapped_floor_height': 0x286a8c,
    '_floor_map_column_x': 0x286a80,
    '_floor_map_column_y': 0x286a4c,
    '_floor_map_row_x': 0x286a50,
    '_floor_map_row_y': 0x286a58,
})

LEAVES.update({
    'drawsprite_floor_clip_four_input_vertices_': (0x749e5, 5),
    'drawsprite_floor_clip_init_first_plane_': (0x749ea, 18),
    'drawsprite_floor_clip_next_index_': (0x74a01, 6),
    'drawsprite_floor_clip_loop_wrap_test_': (0x74a07, 2),
    'drawsprite_floor_clip_wrap_index_': (0x74a0b, 5),
    'drawsprite_floor_clip_stage_relations_': (0x74a10, 5),
    'drawsprite_floor_clip_read_next_left_relation_': (0x74a15, 14),
    'drawsprite_floor_clip_test_visible_vertex_': (0x74a23, 2),
    'drawsprite_floor_clip_scale_vertex_offsets_': (0x74a27, 18),
    'drawsprite_floor_clip_emit_visible_vertex_': (0x74a39, 53),
    'drawsprite_floor_clip_test_crossing_': (0x74a6e, 6),
    'drawsprite_floor_clip_fraction_numerator_': (0x74a7a, 12),
    'drawsprite_floor_clip_save_fraction_': (0x74a88, 13),
    'drawsprite_floor_clip_stage_side_delta_': (0x74a95, 26),
    'drawsprite_floor_clip_scale_side_delta_': (0x74aaf, 8),
    'drawsprite_floor_clip_emit_side_intersection_': (0x74abd, 23),
    'drawsprite_floor_clip_load_height_end_': (0x74ad4, 4),
    'drawsprite_floor_clip_save_out_offset_': (0x74ad8, 4),
    'drawsprite_floor_clip_stage_height_delta_': (0x74adc, 24),
    'drawsprite_floor_clip_emit_height_intersection_': (0x74afa, 22),
    'drawsprite_floor_clip_stage_depth_delta_': (0x74b10, 20),
    'drawsprite_floor_clip_scale_depth_delta_': (0x74b24, 8),
    'drawsprite_floor_clip_emit_depth_intersection_': (0x74b32, 23),
    'drawsprite_floor_clip_advance_plane_edge_': (0x74b49, 1),
    'drawsprite_floor_clip_test_plane_end_': (0x74b4a, 2),
    'drawsprite_floor_clip_test_output_count_': (0x74b52, 3),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_clip_four_input_vertices_': ('quad_input_count_', 0, 5, 6),
    'drawsprite_floor_clip_init_first_plane_': ('first_left_relation_', 3, 21, 25),
    'drawsprite_floor_clip_next_index_': ('set_next_clip_index_', 9, 15, 20),
    'drawsprite_floor_clip_loop_wrap_test_': ('next_clip_is_past_end_', 0, 2, 11),
    'drawsprite_floor_clip_wrap_index_': ('wrap_next_clip_index_', 10, 15, 24),
    'drawsprite_floor_clip_stage_relations_': ('stage_clip_relations_', 13, 18, 20),
    'drawsprite_floor_clip_read_next_left_relation_': ('next_left_relation_', 0, 14, 15),
    'drawsprite_floor_clip_test_visible_vertex_': ('clip_vertex_is_left_visible_', 0, 2, 7),
    'drawsprite_floor_clip_scale_vertex_offsets_': ('stage_left_clip_offsets_', 10, 28, 30),
    'drawsprite_floor_clip_emit_visible_vertex_': ('emit_left_visible_vertex_', 20, 73, 82),
    'drawsprite_floor_clip_test_crossing_': ('edge_crosses_plane_', 1, 7, 17),
    'drawsprite_floor_clip_fraction_numerator_': ('prepare_clip_fraction_', 2, 14, 17),
    'drawsprite_floor_clip_save_fraction_': ('save_clip_fraction_', 9, 22, 27),
    'drawsprite_floor_clip_stage_side_delta_': ('prepare_left_x_delta_', 20, 46, 50),
    'drawsprite_floor_clip_scale_side_delta_': ('prepare_left_y_delta_', 41, 49, 57),
    'drawsprite_floor_clip_emit_side_intersection_': ('emit_left_cross_side_', 13, 36, 38),
    'drawsprite_floor_clip_load_height_end_': ('prepare_left_y_delta_', 21, 25, 57),
    'drawsprite_floor_clip_save_out_offset_': ('save_cross_output_', 9, 13, 15),
    'drawsprite_floor_clip_stage_height_delta_': ('prepare_left_y_delta_', 25, 49, 57),
    'drawsprite_floor_clip_emit_height_intersection_': ('emit_left_cross_height_', 17, 39, 41),
    'drawsprite_floor_clip_stage_depth_delta_': ('prepare_left_z_delta_', 21, 41, 43),
    'drawsprite_floor_clip_scale_depth_delta_': ('prepare_left_y_delta_', 41, 49, 57),
    'drawsprite_floor_clip_emit_depth_intersection_': ('emit_left_cross_depth_', 18, 41, 46),
    'drawsprite_floor_clip_advance_plane_edge_': ('next_left_clip_edge_', 0, 1, 2),
    'drawsprite_floor_clip_test_plane_end_': ('finish_left_clip_plane_', 0, 2, 10),
    'drawsprite_floor_clip_test_output_count_': ('enough_left_clip_vertices_', 0, 3, 11),
})
LEAF_CONTEXT_SHA256.update({
    'quad_input_count_': 'd7e1310d37518fb714faefec89b95a39c2d0b5a58f91ee2a3bb8c3d90ca15a68',
    'first_left_relation_': '024c83510954eb1f398a9566a43391e8df78830d901cda3d75e1962c871c340e',
    'set_next_clip_index_': '10f4e1bc40628eddbc9e87716c3f27b9895d5d9a68c806a1f26070f0e4e8407d',
    'next_clip_is_past_end_': 'c183ac27513652136c7ad6d12b6e6f2d4ba6f326da46572042baea95c13f02f4',
    'wrap_next_clip_index_': '0786ac62f3858f0f9abedd943a0d1bbd9868ee634a03c83bd2a01fb457da34d8',
    'stage_clip_relations_': '475057bd8aacfd5743fe46a2d031d035af86cd5f77728857624cdfd0bfd03fb7',
    'next_left_relation_': '5a9d978cc0167bdae05fc94e48f1077737e48ca434398ed5aedf68a6bff3b4d2',
    'clip_vertex_is_left_visible_': '8f87771c2b9112a9b07b0be8e839bc33586b176994edfdcdb54a8d78113bced2',
    'stage_left_clip_offsets_': '57b8205cb4c2ab2330ab3d3de35825f1363ec403cdba04437fe25c9da5eae741',
    'emit_left_visible_vertex_': '44d67d333485acd358e5f1f118af87a1dc8ac809b572c1e51e7a555ff848bbf0',
    'edge_crosses_plane_': '1b5556f12a6c7b5dfebca3bdfe94b0ffa9beda59602e94e82d06dcc1a848a087',
    'prepare_clip_fraction_': '4c0446d0184c344d322ff4a2624b1d27fcb33a960899651f5037ee300178e4fe',
    'save_clip_fraction_': '8ce2ff82e34233acf3af69efea110074aabd4f0d66b524d83f12130ccccff472',
    'next_left_clip_edge_': 'e3638fa6b6183d014ad96b16f970a8034c15d8f43db4249bfcd7a5464af3b118',
    'finish_left_clip_plane_': '375ce5d11ebd00034c20b2938268c85f216d5144434042c2ab911b9f40e92394',
    'enough_left_clip_vertices_': '0ae4190bbcd80093201e6a6e1f5bb71caad7017529292ee53a4c6281eaf07cc4',
    'prepare_left_x_delta_': '153a5f7ea7df90d8404663c64ac57d74f29ef35c670784a27f74f99785669317',
    'emit_left_cross_side_': '83c01728eb014a87627a3117104a3d26f983b46475a560f9d07681b0fd6bf937',
    'prepare_left_y_delta_': '13588cc9c2a9b66bbb1a21552f75c3c887965812cd6dcc6f738dc1e20fb5cd40',
    'prepare_left_z_delta_': '65bcd266e0cb573fdb7372a859c9b8de8d734dedce791fb99863f8edc52ad506',
    'save_cross_output_': '0529a9cb708911fe9996f4a0eef940e0cbcdc1781c419bddf23986873de0579b',
    'emit_left_cross_height_': '7d052f53f25061c4504ff834ec3f2328e0e4b72b22aedff66f34eafe47891d23',
    'emit_left_cross_depth_': 'a43b5d8b5a3020701d61df811a4cfb4ca0e0b065248343bd749f96beac8cbec1',
})
LEAF_CONTEXT_FIXUPS.update({
    'first_left_relation_': {5: ('_floor_side', False, 0), 11: ('_floor_depth', False, 0)},
    'next_left_relation_': {3: ('_floor_side', False, 0), 10: ('_floor_depth', False, 0)},
    'emit_left_visible_vertex_': {30: ('_floor_side', False, 0), 36: ('_staged_side', False, 0), 46: ('_floor_eye_height', False, 0), 52: ('_staged_height', False, 0), 62: ('_floor_depth', False, 0), 69: ('_staged_depth', False, 0)},
    'prepare_left_x_delta_': {32: ('_floor_side', False, 0), 42: ('_floor_side', False, 0)},
    'emit_left_cross_side_': {19: ('_floor_side', False, 0), 32: ('_staged_side', False, 0)},
    'prepare_left_y_delta_': {31: ('_floor_eye_height', False, 0), 37: ('_floor_eye_height', False, 0)},
    'prepare_left_z_delta_': {31: ('_floor_depth', False, 0), 37: ('_floor_depth', False, 0)},
    'emit_left_cross_height_': {23: ('_floor_eye_height', False, 0), 35: ('_staged_height', False, 0)},
    'emit_left_cross_depth_': {24: ('_floor_depth', False, 0), 37: ('_staged_depth', False, 0)},
})
drawsprite_floor_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 11, 4, 9, False, [1, 2], [2, 1], 0, '_floor_side'],
        [1, 17, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 109, 4, 9, False, [1, 2], [2, 1], 0, '_floor_side'],
        [1, 116, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 188, 4, 9, False, [1, 2], [2, 1], 0, '_floor_side'],
        [1, 194, 4, 9, False, [1, 2], [2, 3], 0, '_staged_side'],
        [1, 204, 4, 9, False, [1, 2], [2, 4], 0, '_floor_eye_height'],
        [1, 210, 4, 9, False, [1, 2], [2, 5], 0, '_staged_height'],
        [1, 220, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 227, 4, 9, False, [1, 2], [2, 6], 0, '_staged_depth'],
        [1, 356, 4, 9, False, [1, 2], [2, 1], 0, '_floor_side'],
        [1, 366, 4, 9, False, [1, 2], [2, 1], 0, '_floor_side'],
        [1, 393, 4, 9, False, [1, 2], [2, 1], 0, '_floor_side'],
        [1, 406, 4, 9, False, [1, 2], [2, 3], 0, '_staged_side'],
        [1, 443, 4, 9, False, [1, 2], [2, 4], 0, '_floor_eye_height'],
        [1, 449, 4, 9, False, [1, 2], [2, 4], 0, '_floor_eye_height'],
        [1, 500, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 506, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 550, 4, 9, False, [1, 2], [2, 4], 0, '_floor_eye_height'],
        [1, 562, 4, 9, False, [1, 2], [2, 5], 0, '_staged_height'],
        [1, 592, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 605, 4, 9, False, [1, 2], [2, 6], 0, '_staged_depth'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'quad_input_count_',
    'first_left_relation_',
    'set_next_clip_index_',
    'next_clip_is_past_end_',
    'wrap_next_clip_index_',
    'stage_clip_relations_',
    'next_left_relation_',
    'clip_vertex_is_left_visible_',
    'stage_left_clip_offsets_',
    'emit_left_visible_vertex_',
    'edge_crosses_plane_',
    'prepare_clip_fraction_',
    'save_clip_fraction_',
    'next_left_clip_edge_',
    'finish_left_clip_plane_',
    'enough_left_clip_vertices_',
    'prepare_left_x_delta_',
    'emit_left_cross_side_',
    'prepare_left_y_delta_',
    'prepare_left_z_delta_',
    'save_cross_output_',
    'emit_left_cross_height_',
    'emit_left_cross_depth_',
), drawsprite_floor_clip_records))

DATA_OFFSETS.update({
    '_staged_side': 0x199050,
    '_staged_height': 0x199070,
    '_staged_depth': 0x199090,
})

LEAVES.update({
    'drawsprite_floor_right_first_plane_coordinates_': (0x74b5b, 12),
    'drawsprite_floor_right_reset_output_count_': (0x74b67, 2),
    'drawsprite_floor_right_first_right_relation_': (0x74b69, 2),
    'drawsprite_floor_right_reset_edge_cursor_': (0x74b6b, 2),
    'drawsprite_floor_right_test_wrap_': (0x74b78, 2),
    'drawsprite_floor_right_next_right_relation_': (0x74b86, 14),
    'drawsprite_floor_right_scale_vertex_offsets_': (0x74b98, 18),
    'drawsprite_floor_right_copy_visible_vertex_': (0x74baa, 46),
    'drawsprite_floor_right_advance_visible_output_': (0x74bd8, 1),
    'drawsprite_floor_right_publish_visible_depth_': (0x74bd9, 6),
    'drawsprite_floor_right_stage_side_delta_': (0x74c06, 26),
    'drawsprite_floor_right_emit_side_intersection_': (0x74c2e, 23),
    'drawsprite_floor_right_stage_height_delta_': (0x74c4d, 24),
    'drawsprite_floor_right_emit_height_intersection_': (0x74c6b, 22),
    'drawsprite_floor_right_stage_depth_delta_': (0x74c81, 20),
    'drawsprite_floor_right_emit_depth_intersection_': (0x74ca3, 16),
    'drawsprite_floor_right_advance_crossing_output_': (0x74cb3, 1),
    'drawsprite_floor_right_publish_intersection_depth_': (0x74cb4, 6),
    'drawsprite_floor_right_test_plane_end_': (0x74cbb, 2),
    'drawsprite_floor_right_test_output_count_': (0x74cc3, 3),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_right_first_plane_coordinates_': ('first_right_relation_', 1, 13, 17),
    'drawsprite_floor_right_reset_output_count_': ('clear_right_output_', 0, 2, 3),
    'drawsprite_floor_right_first_right_relation_': ('first_right_relation_', 13, 15, 17),
    'drawsprite_floor_right_reset_edge_cursor_': ('clear_clip_edge_index_', 0, 2, 3),
    'drawsprite_floor_right_test_wrap_': ('right_clip_is_past_end_', 0, 2, 11),
    'drawsprite_floor_right_next_right_relation_': ('next_right_relation_', 0, 14, 15),
    'drawsprite_floor_right_scale_vertex_offsets_': ('stage_right_clip_offsets_', 10, 28, 37),
    'drawsprite_floor_right_copy_visible_vertex_': ('emit_right_visible_vertex_', 19, 65, 76),
    'drawsprite_floor_right_advance_visible_output_': ('advance_right_clip_output_', 0, 1, 2),
    'drawsprite_floor_right_publish_visible_depth_': ('emit_right_visible_vertex_', 65, 71, 76),
    'drawsprite_floor_right_stage_side_delta_': ('prepare_right_x_delta_', 20, 46, 50),
    'drawsprite_floor_right_emit_side_intersection_': ('emit_right_cross_side_', 13, 36, 38),
    'drawsprite_floor_right_stage_height_delta_': ('prepare_right_y_delta_', 25, 49, 57),
    'drawsprite_floor_right_emit_height_intersection_': ('emit_right_cross_height_', 17, 39, 41),
    'drawsprite_floor_right_stage_depth_delta_': ('prepare_right_z_delta_', 21, 41, 43),
    'drawsprite_floor_right_emit_depth_intersection_': ('emit_right_cross_depth_', 17, 33, 44),
    'drawsprite_floor_right_advance_crossing_output_': ('advance_right_clip_output_', 0, 1, 2),
    'drawsprite_floor_right_publish_intersection_depth_': ('emit_right_cross_depth_', 33, 39, 44),
    'drawsprite_floor_right_test_plane_end_': ('right_clip_loop_', 0, 2, 10),
    'drawsprite_floor_right_test_output_count_': ('enough_right_clip_vertices_', 0, 3, 11),
})
LEAF_CONTEXT_SHA256.update({
    'first_right_relation_': 'da8269e91e2d2a17781043d328b790ba5dcbe1aa38b3186f1f42994de0df5dd4',
    'right_clip_is_past_end_': '5c7683d5b326c0d0f92cf622124cad258cc22a93dedf3f6a7ecc02c74016eeaa',
    'next_right_relation_': '78b7e3ee8cd9e3511f0ecc8194107cd9968a57ddd0a9d86e6ebcf38e3d23a15e',
    'clip_vertex_is_right_visible_': '67f6a7018fd6d72cd2ac5fe1505f5f085080b7c855a2b3034cb59e6bfcf820fd',
    'stage_right_clip_offsets_': 'a116db34c1f967150584058927c695304b9cde98f48f872e92709cd6bb59762d',
    'emit_right_visible_vertex_': 'f11d39bb8ea5470c517291da725c29a0f0828fdc374bd47620a4cff95684f07d',
    'prepare_right_x_delta_': '153a5f7ea7df90d8404663c64ac57d74f29ef35c670784a27f74f99785669317',
    'emit_right_cross_side_': '4234c841e938ce65789f04d6b64a15de3af4d300211dc3923d56c7a101460616',
    'prepare_right_y_delta_': '13588cc9c2a9b66bbb1a21552f75c3c887965812cd6dcc6f738dc1e20fb5cd40',
    'prepare_right_z_delta_': '65bcd266e0cb573fdb7372a859c9b8de8d734dedce791fb99863f8edc52ad506',
    'emit_right_cross_height_': '7d82aa6b16316ad2ec1d451f70d7f6332484175cd54f7cc76ac9b047f3f1760e',
    'emit_right_cross_depth_': 'b22519c46107c83d7906773c71e46ed14f5ab1ac03b4a5e947722b6477f70587',
    'advance_right_clip_output_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
    'enough_right_clip_vertices_': 'ce1793cef3e8522951a68648d5b52669d30d53358c618e69a176a131113c0d27',
    'right_clip_loop_': '9e533435b7ee206e5743a49b565623aa53c35d6c9da70aea31b2a115233c57fb',
    'clear_right_output_': '15065b7610712cd0b403dac923355a2bc6cf60e13cb33b60f924704fbfb51f86',
    'clear_clip_edge_index_': 'c6f3ff3d47d676591a8edb018246e3af1bbdc2648576af29cb709ce1d2f30901',
})
LEAF_CONTEXT_FIXUPS.update({
    'first_right_relation_': {3: ('_staged_side', False, 0), 9: ('_staged_depth', False, 0)},
    'next_right_relation_': {3: ('_staged_side', False, 0), 10: ('_staged_depth', False, 0)},
    'emit_right_visible_vertex_': {29: ('_staged_side', False, 0), 35: ('_floor_side', False, 0), 45: ('_staged_height', False, 0), 51: ('_floor_eye_height', False, 0), 61: ('_staged_depth', False, 0), 67: ('_floor_depth', False, 0)},
    'prepare_right_x_delta_': {32: ('_staged_side', False, 0), 42: ('_staged_side', False, 0)},
    'emit_right_cross_side_': {19: ('_staged_side', False, 0), 32: ('_floor_side', False, 0)},
    'prepare_right_y_delta_': {31: ('_staged_height', False, 0), 37: ('_staged_height', False, 0)},
    'prepare_right_z_delta_': {31: ('_staged_depth', False, 0), 37: ('_staged_depth', False, 0)},
    'emit_right_cross_height_': {23: ('_staged_height', False, 0), 35: ('_floor_eye_height', False, 0)},
    'emit_right_cross_depth_': {23: ('_staged_depth', False, 0), 35: ('_floor_depth', False, 0)},
})
drawsprite_floor_right_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 3, 4, 9, False, [1, 2], [2, 1], 0, '_staged_side'],
        [1, 9, 4, 9, False, [1, 2], [2, 2], 0, '_staged_depth'],
        [1, 31, 4, 9, False, [1, 2], [2, 1], 0, '_staged_side'],
        [1, 38, 4, 9, False, [1, 2], [2, 2], 0, '_staged_depth'],
        [1, 116, 4, 9, False, [1, 2], [2, 1], 0, '_staged_side'],
        [1, 122, 4, 9, False, [1, 2], [2, 3], 0, '_floor_side'],
        [1, 132, 4, 9, False, [1, 2], [2, 4], 0, '_staged_height'],
        [1, 138, 4, 9, False, [1, 2], [2, 5], 0, '_floor_eye_height'],
        [1, 148, 4, 9, False, [1, 2], [2, 2], 0, '_staged_depth'],
        [1, 154, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
        [1, 195, 4, 9, False, [1, 2], [2, 1], 0, '_staged_side'],
        [1, 205, 4, 9, False, [1, 2], [2, 1], 0, '_staged_side'],
        [1, 232, 4, 9, False, [1, 2], [2, 1], 0, '_staged_side'],
        [1, 245, 4, 9, False, [1, 2], [2, 3], 0, '_floor_side'],
        [1, 282, 4, 9, False, [1, 2], [2, 4], 0, '_staged_height'],
        [1, 288, 4, 9, False, [1, 2], [2, 4], 0, '_staged_height'],
        [1, 339, 4, 9, False, [1, 2], [2, 2], 0, '_staged_depth'],
        [1, 345, 4, 9, False, [1, 2], [2, 2], 0, '_staged_depth'],
        [1, 374, 4, 9, False, [1, 2], [2, 4], 0, '_staged_height'],
        [1, 386, 4, 9, False, [1, 2], [2, 5], 0, '_floor_eye_height'],
        [1, 415, 4, 9, False, [1, 2], [2, 2], 0, '_staged_depth'],
        [1, 427, 4, 9, False, [1, 2], [2, 6], 0, '_floor_depth'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'first_right_relation_',
    'right_clip_is_past_end_',
    'next_right_relation_',
    'clip_vertex_is_right_visible_',
    'stage_right_clip_offsets_',
    'emit_right_visible_vertex_',
    'prepare_right_x_delta_',
    'emit_right_cross_side_',
    'prepare_right_y_delta_',
    'prepare_right_z_delta_',
    'emit_right_cross_height_',
    'emit_right_cross_depth_',
    'advance_right_clip_output_',
    'enough_right_clip_vertices_',
    'right_clip_loop_',
    'clear_right_output_',
    'clear_clip_edge_index_',
), drawsprite_floor_right_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_right_reused_floor_clip_next_index_'] = (0x74b72, 6)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_next_index_'] = ('set_next_clip_index_', 9, 15, 20)
LEAVES['drawsprite_floor_right_reused_floor_clip_wrap_index_'] = (0x74b7c, 5)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_wrap_index_'] = ('wrap_next_clip_index_', 10, 15, 24)
LEAVES['drawsprite_floor_right_reused_floor_clip_stage_relations_'] = (0x74b81, 5)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_stage_relations_'] = ('stage_clip_relations_', 13, 18, 20)
LEAVES['drawsprite_floor_right_reused_floor_clip_test_visible_vertex_'] = (0x74b94, 2)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_test_visible_vertex_'] = ('clip_vertex_is_left_visible_', 0, 2, 7)
LEAVES['drawsprite_floor_right_reused_floor_clip_test_crossing_'] = (0x74bdf, 6)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_test_crossing_'] = ('edge_crosses_plane_', 1, 7, 17)
LEAVES['drawsprite_floor_right_reused_floor_clip_fraction_numerator_'] = (0x74beb, 12)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_fraction_numerator_'] = ('prepare_clip_fraction_', 2, 14, 17)
LEAVES['drawsprite_floor_right_reused_floor_clip_save_fraction_'] = (0x74bf9, 13)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_save_fraction_'] = ('save_clip_fraction_', 9, 22, 27)
LEAVES['drawsprite_floor_right_reused_floor_clip_scale_side_delta_'] = (0x74c20, 8)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_scale_side_delta_'] = ('prepare_left_y_delta_', 41, 49, 57)
LEAVES['drawsprite_floor_right_reused_floor_clip_load_height_end_'] = (0x74c45, 4)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_load_height_end_'] = ('prepare_left_y_delta_', 21, 25, 57)
LEAVES['drawsprite_floor_right_reused_floor_clip_save_out_offset_'] = (0x74c49, 4)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_save_out_offset_'] = ('save_cross_output_', 9, 13, 15)
LEAVES['drawsprite_floor_right_reused_floor_clip_scale_depth_delta_'] = (0x74c95, 8)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_scale_depth_delta_'] = ('prepare_left_y_delta_', 41, 49, 57)
LEAVES['drawsprite_floor_right_reused_floor_clip_advance_plane_edge_'] = (0x74cba, 1)
LEAF_CODE_SLICES['drawsprite_floor_right_reused_floor_clip_advance_plane_edge_'] = ('next_left_clip_edge_', 0, 1, 2)
DATA_OFFSETS.update({
})

LEAVES.update({
    'drawsprite_floor_height_clip_start_top_plane_': (0x74ccc, 34),
    'drawsprite_floor_height_clip_top_end_point_': (0x74d07, 33),
    'drawsprite_floor_height_clip_start_bottom_plane_': (0x74e60, 34),
    'drawsprite_floor_height_clip_initial_bottom_relation_': (0x74e84, 4),
    'drawsprite_floor_height_clip_wrap_bottom_index_': (0x74e97, 5),
    'drawsprite_floor_height_clip_load_bottom_end_': (0x74e9c, 19),
    'drawsprite_floor_height_clip_bottom_end_depth_': (0x74eaf, 8),
    'drawsprite_floor_height_clip_bottom_end_height_': (0x74eb7, 17),
    'drawsprite_floor_height_clip_save_bottom_fraction_': (0x74f2d, 13),
    'drawsprite_floor_height_clip_stage_bottom_side_delta_': (0x74f3a, 26),
    'drawsprite_floor_height_clip_scale_bottom_side_delta_': (0x74f54, 8),
    'drawsprite_floor_height_clip_emit_bottom_side_': (0x74f62, 23),
    'drawsprite_floor_height_clip_load_bottom_height_end_': (0x74f79, 4),
    'drawsprite_floor_height_clip_save_bottom_out_offset_': (0x74f7d, 4),
    'drawsprite_floor_height_clip_stage_bottom_height_delta_': (0x74f81, 24),
    'drawsprite_floor_height_clip_emit_bottom_height_': (0x74f9f, 22),
    'drawsprite_floor_height_clip_stage_bottom_depth_delta_': (0x74fb5, 20),
    'drawsprite_floor_height_clip_scale_bottom_depth_delta_': (0x74fc9, 8),
    'drawsprite_floor_height_clip_stage_bottom_depth_output_': (0x74fd7, 16),
    'drawsprite_floor_height_clip_emit_bottom_depth_': (0x74fe8, 6),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_height_clip_start_top_plane_': ('start_top_clip_', 3, 37, 41),
    'drawsprite_floor_height_clip_top_end_point_': ('next_top_clip_', 1, 34, 36),
    'drawsprite_floor_height_clip_start_bottom_plane_': ('start_bottom_clip_', 2, 36, 43),
    'drawsprite_floor_height_clip_initial_bottom_relation_': ('start_bottom_clip_', 36, 40, 43),
    'drawsprite_floor_height_clip_wrap_bottom_index_': ('wrap_bottom_clip_index_', 7, 12, 18),
    'drawsprite_floor_height_clip_load_bottom_end_': ('stage_bottom_clip_', 11, 30, 64),
    'drawsprite_floor_height_clip_bottom_end_depth_': ('stage_bottom_clip_', 32, 40, 64),
    'drawsprite_floor_height_clip_bottom_end_height_': ('next_bottom_clip_height_', 0, 17, 18),
    'drawsprite_floor_height_clip_save_bottom_fraction_': ('save_bottom_fraction_', 9, 22, 27),
    'drawsprite_floor_height_clip_stage_bottom_side_delta_': ('prepare_bottom_x_delta_', 20, 46, 50),
    'drawsprite_floor_height_clip_scale_bottom_side_delta_': ('prepare_bottom_y_delta_', 41, 49, 57),
    'drawsprite_floor_height_clip_emit_bottom_side_': ('emit_bottom_cross_side_', 13, 36, 38),
    'drawsprite_floor_height_clip_load_bottom_height_end_': ('prepare_bottom_y_delta_', 21, 25, 57),
    'drawsprite_floor_height_clip_save_bottom_out_offset_': ('save_bottom_output_', 9, 13, 18),
    'drawsprite_floor_height_clip_stage_bottom_height_delta_': ('prepare_bottom_y_delta_', 25, 49, 57),
    'drawsprite_floor_height_clip_emit_bottom_height_': ('emit_bottom_cross_height_', 17, 39, 41),
    'drawsprite_floor_height_clip_stage_bottom_depth_delta_': ('prepare_bottom_z_delta_', 21, 41, 43),
    'drawsprite_floor_height_clip_scale_bottom_depth_delta_': ('prepare_bottom_y_delta_', 41, 49, 57),
    'drawsprite_floor_height_clip_stage_bottom_depth_output_': ('emit_bottom_cross_depth_', 17, 33, 44),
    'drawsprite_floor_height_clip_emit_bottom_depth_': ('emit_bottom_cross_depth_', 33, 39, 44),
})
LEAF_CONTEXT_SHA256.update({
    'start_top_clip_': '5a6cd7daeee0fb6e79fd5de167a302c8218d5f8ac3c709f664ec234ff786d673',
    'next_top_clip_': 'a585aefc0d1ff165b4652e58c6e3544051cb5b35851241d9a9c0cf8cecc06a86',
    'start_bottom_clip_': 'a01f1fb3c259703241471ec6d0b398fa02a878112a6a9aba66c812aab568c342',
    'wrap_bottom_clip_index_': '8f54edccd470a70cf1346fc937a126a7514a22803260cea97b1fed653c163fef',
    'stage_bottom_clip_': '1471af1a47ee1416afe3f2b500ae7894418962ee80790e70d543048f37d14c30',
    'next_bottom_clip_height_': '015afd38db628b5d8860c52c13e32930300cf2f6de06d35e4f4c810679ab73ac',
    'save_bottom_fraction_': '8e87bfeb9256abf338e827fd672d8b084158416381f5c355533e3ae4426f7600',
    'save_bottom_output_': 'fab3279774d091346e3ed3c80828d3ebe7555663f98fcba0ad4f3f2d0ac4023e',
    'prepare_bottom_x_delta_': '3626dd2a8c698152c3904de2c631838d52a150e9fa50d8fe6519785d7527036e',
    'emit_bottom_cross_side_': '213ec8fd98ba939f058d4264977756cf2c8625e207132e1a70d99a583fb9610e',
    'prepare_bottom_y_delta_': 'd93d819dcd7e04859d5e1a48a140f2bef1ae9b87d2bd0297bc8789e5bc1aaf36',
    'prepare_bottom_z_delta_': '58e32e6125dc7742eb5030e95499d3e925a161be559aa273d7b5f1c66525c554',
    'emit_bottom_cross_height_': '66242981456acd793692df2aab1993685b112b3bb0253ce29b6606745692ede2',
    'emit_bottom_cross_depth_': 'cb216b976688fc32b3729a4e80294d49c1a03a00da769cae49e79882f6b4c326',
})
LEAF_CONTEXT_FIXUPS.update({
    'start_top_clip_': {4: ('_floor_eye_height', False, 0), 10: ('_half_view_width', False, 0), 19: ('_view_horizon', False, 0), 24: ('_floor_depth', False, 0)},
    'next_top_clip_': {3: ('_half_view_width', False, 0), 10: ('_floor_eye_height', False, 0), 20: ('_floor_depth', False, 0), 27: ('_view_horizon', False, 0)},
    'start_bottom_clip_': {3: ('_view_horizon', False, 0), 9: ('_view_height', False, 0), 15: ('_staged_depth', False, 0), 24: ('_half_view_width', False, 0), 29: ('_staged_height', False, 0)},
    'stage_bottom_clip_': {13: ('_view_horizon', False, 0), 21: ('_view_height', False, 0), 36: ('_staged_depth', False, 0), 43: ('_staged_height', False, 0), 50: ('_half_view_width', False, 0)},
    'next_bottom_clip_height_': {3: ('_staged_height', False, 0), 10: ('_half_view_width', False, 0)},
    'prepare_bottom_x_delta_': {32: ('_staged_side', False, 0), 42: ('_staged_side', False, 0)},
    'emit_bottom_cross_side_': {19: ('_staged_side', False, 0), 32: ('_floor_side', False, 0)},
    'prepare_bottom_y_delta_': {31: ('_staged_height', False, 0), 37: ('_staged_height', False, 0)},
    'prepare_bottom_z_delta_': {31: ('_staged_depth', False, 0), 37: ('_staged_depth', False, 0)},
    'emit_bottom_cross_height_': {23: ('_staged_height', False, 0), 35: ('_floor_eye_height', False, 0)},
    'emit_bottom_cross_depth_': {23: ('_staged_depth', False, 0), 35: ('_floor_depth', False, 0)},
})
drawsprite_floor_height_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 4, 4, 9, False, [1, 2], [2, 1], 0, '_floor_eye_height'],
        [1, 10, 4, 9, False, [1, 2], [2, 2], 0, '_half_view_width'],
        [1, 19, 4, 9, False, [1, 2], [2, 3], 0, '_view_horizon'],
        [1, 24, 4, 9, False, [1, 2], [2, 4], 0, '_floor_depth'],
        [1, 44, 4, 9, False, [1, 2], [2, 2], 0, '_half_view_width'],
        [1, 51, 4, 9, False, [1, 2], [2, 1], 0, '_floor_eye_height'],
        [1, 61, 4, 9, False, [1, 2], [2, 4], 0, '_floor_depth'],
        [1, 68, 4, 9, False, [1, 2], [2, 3], 0, '_view_horizon'],
        [1, 80, 4, 9, False, [1, 2], [2, 3], 0, '_view_horizon'],
        [1, 86, 4, 9, False, [1, 2], [2, 5], 0, '_view_height'],
        [1, 92, 4, 9, False, [1, 2], [2, 6], 0, '_staged_depth'],
        [1, 101, 4, 9, False, [1, 2], [2, 2], 0, '_half_view_width'],
        [1, 106, 4, 9, False, [1, 2], [2, 7], 0, '_staged_height'],
        [1, 151, 4, 9, False, [1, 2], [2, 3], 0, '_view_horizon'],
        [1, 159, 4, 9, False, [1, 2], [2, 5], 0, '_view_height'],
        [1, 174, 4, 9, False, [1, 2], [2, 6], 0, '_staged_depth'],
        [1, 181, 4, 9, False, [1, 2], [2, 7], 0, '_staged_height'],
        [1, 188, 4, 9, False, [1, 2], [2, 2], 0, '_half_view_width'],
        [1, 205, 4, 9, False, [1, 2], [2, 7], 0, '_staged_height'],
        [1, 212, 4, 9, False, [1, 2], [2, 2], 0, '_half_view_width'],
        [1, 297, 4, 9, False, [1, 2], [2, 8], 0, '_staged_side'],
        [1, 307, 4, 9, False, [1, 2], [2, 8], 0, '_staged_side'],
        [1, 334, 4, 9, False, [1, 2], [2, 8], 0, '_staged_side'],
        [1, 347, 4, 9, False, [1, 2], [2, 9], 0, '_floor_side'],
        [1, 384, 4, 9, False, [1, 2], [2, 7], 0, '_staged_height'],
        [1, 390, 4, 9, False, [1, 2], [2, 7], 0, '_staged_height'],
        [1, 441, 4, 9, False, [1, 2], [2, 6], 0, '_staged_depth'],
        [1, 447, 4, 9, False, [1, 2], [2, 6], 0, '_staged_depth'],
        [1, 476, 4, 9, False, [1, 2], [2, 7], 0, '_staged_height'],
        [1, 488, 4, 9, False, [1, 2], [2, 1], 0, '_floor_eye_height'],
        [1, 517, 4, 9, False, [1, 2], [2, 6], 0, '_staged_depth'],
        [1, 529, 4, 9, False, [1, 2], [2, 4], 0, '_floor_depth'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'start_top_clip_',
    'next_top_clip_',
    'start_bottom_clip_',
    'wrap_bottom_clip_index_',
    'stage_bottom_clip_',
    'next_bottom_clip_height_',
    'save_bottom_fraction_',
    'save_bottom_output_',
    'prepare_bottom_x_delta_',
    'emit_bottom_cross_side_',
    'prepare_bottom_y_delta_',
    'prepare_bottom_z_delta_',
    'emit_bottom_cross_height_',
    'emit_bottom_cross_depth_',
), drawsprite_floor_height_clip_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_height_clip_reused_floor_right_reset_output_count_4f882_'] = (0x74e82, 2)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_reset_output_count_4f882_'] = ('clear_right_output_', 0, 2, 3)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_advance_crossing_output_4f9e7_'] = (0x74fe7, 1)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_advance_crossing_output_4f9e7_'] = ('advance_right_clip_output_', 0, 1, 2)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_next_index_4f6f3_'] = (0x74cf3, 6)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_next_index_4f6f3_'] = ('set_next_clip_index_', 9, 15, 20)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_loop_wrap_test_4f6f9_'] = (0x74cf9, 2)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_loop_wrap_test_4f6f9_'] = ('next_clip_is_past_end_', 0, 2, 11)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_wrap_index_4f6fd_'] = (0x74cfd, 5)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_wrap_index_4f6fd_'] = ('wrap_next_clip_index_', 10, 15, 24)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_stage_relations_4f702_'] = (0x74d02, 5)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_stage_relations_4f702_'] = ('stage_clip_relations_', 13, 18, 20)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_test_visible_vertex_4f728_'] = (0x74d28, 2)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_test_visible_vertex_4f728_'] = ('clip_vertex_is_left_visible_', 0, 2, 7)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_scale_vertex_offsets_4f72c_'] = (0x74d2c, 18)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_scale_vertex_offsets_4f72c_'] = ('stage_left_clip_offsets_', 10, 28, 30)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_emit_visible_vertex_4f73e_'] = (0x74d3e, 53)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_emit_visible_vertex_4f73e_'] = ('emit_left_visible_vertex_', 20, 73, 82)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_test_crossing_4f773_'] = (0x74d73, 6)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_test_crossing_4f773_'] = ('edge_crosses_plane_', 1, 7, 17)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_fraction_numerator_4f77f_'] = (0x74d7f, 12)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_fraction_numerator_4f77f_'] = ('prepare_clip_fraction_', 2, 14, 17)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_save_fraction_4f78d_'] = (0x74d8d, 13)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_save_fraction_4f78d_'] = ('save_clip_fraction_', 9, 22, 27)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_stage_side_delta_4f79a_'] = (0x74d9a, 26)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_stage_side_delta_4f79a_'] = ('prepare_left_x_delta_', 20, 46, 50)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_scale_side_delta_4f7b4_'] = (0x74db4, 8)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_scale_side_delta_4f7b4_'] = ('prepare_left_y_delta_', 41, 49, 57)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_emit_side_intersection_4f7c2_'] = (0x74dc2, 23)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_emit_side_intersection_4f7c2_'] = ('emit_left_cross_side_', 13, 36, 38)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_load_height_end_4f7d9_'] = (0x74dd9, 4)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_load_height_end_4f7d9_'] = ('prepare_left_y_delta_', 21, 25, 57)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_save_out_offset_4f7dd_'] = (0x74ddd, 4)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_save_out_offset_4f7dd_'] = ('save_cross_output_', 9, 13, 15)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_stage_height_delta_4f7e1_'] = (0x74de1, 24)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_stage_height_delta_4f7e1_'] = ('prepare_left_y_delta_', 25, 49, 57)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_emit_height_intersection_4f7ff_'] = (0x74dff, 22)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_emit_height_intersection_4f7ff_'] = ('emit_left_cross_height_', 17, 39, 41)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_stage_depth_delta_4f815_'] = (0x74e15, 20)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_stage_depth_delta_4f815_'] = ('prepare_left_z_delta_', 21, 41, 43)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_scale_depth_delta_4f829_'] = (0x74e29, 8)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_scale_depth_delta_4f829_'] = ('prepare_left_y_delta_', 41, 49, 57)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_emit_depth_intersection_4f837_'] = (0x74e37, 23)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_emit_depth_intersection_4f837_'] = ('emit_left_cross_depth_', 18, 41, 46)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_advance_plane_edge_4f84e_'] = (0x74e4e, 1)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_advance_plane_edge_4f84e_'] = ('next_left_clip_edge_', 0, 1, 2)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_test_plane_end_4f84f_'] = (0x74e4f, 2)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_test_plane_end_4f84f_'] = ('finish_left_clip_plane_', 0, 2, 10)
LEAVES['drawsprite_floor_height_clip_reused_floor_clip_test_output_count_4f857_'] = (0x74e57, 3)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_clip_test_output_count_4f857_'] = ('enough_left_clip_vertices_', 0, 3, 11)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_test_wrap_4f893_'] = (0x74e93, 2)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_test_wrap_4f893_'] = ('right_clip_is_past_end_', 0, 2, 11)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_next_index_4f88d_'] = (0x74e8d, 6)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_next_index_4f88d_'] = ('set_next_clip_index_', 9, 15, 20)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_scale_vertex_offsets_4f8cc_'] = (0x74ecc, 18)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_scale_vertex_offsets_4f8cc_'] = ('stage_right_clip_offsets_', 10, 28, 37)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_copy_visible_vertex_4f8de_'] = (0x74ede, 46)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_copy_visible_vertex_4f8de_'] = ('emit_right_visible_vertex_', 19, 65, 76)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_advance_visible_output_4f90c_'] = (0x74f0c, 1)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_advance_visible_output_4f90c_'] = ('advance_right_clip_output_', 0, 1, 2)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_publish_visible_depth_4f90d_'] = (0x74f0d, 6)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_publish_visible_depth_4f90d_'] = ('emit_right_visible_vertex_', 65, 71, 76)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_test_visible_vertex_4f8c8_'] = (0x74ec8, 2)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_test_visible_vertex_4f8c8_'] = ('clip_vertex_is_left_visible_', 0, 2, 7)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_test_crossing_4f913_'] = (0x74f13, 6)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_test_crossing_4f913_'] = ('edge_crosses_plane_', 1, 7, 17)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_fraction_numerator_4f91f_'] = (0x74f1f, 12)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_fraction_numerator_4f91f_'] = ('prepare_clip_fraction_', 2, 14, 17)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_test_plane_end_4f9ef_'] = (0x74fef, 2)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_test_plane_end_4f9ef_'] = ('right_clip_loop_', 0, 2, 10)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_test_output_count_4f9f7_'] = (0x74ff7, 3)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_test_output_count_4f9f7_'] = ('enough_right_clip_vertices_', 0, 3, 11)
LEAVES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_advance_plane_edge_4f9ee_'] = (0x74fee, 1)
LEAF_CODE_SLICES['drawsprite_floor_height_clip_reused_floor_right_reused_floor_clip_advance_plane_edge_4f9ee_'] = ('next_left_clip_edge_', 0, 1, 2)
DATA_OFFSETS.update({
    '_view_horizon': 0x286ae4,
    '_view_height': 0x286af4,
})

LEAVES.update({
    'drawsprite_floor_project_initialize_extrema_': (0x75000, 33),
    'drawsprite_floor_project_stage_horizontal_projection_': (0x75026, 26),
    'drawsprite_floor_project_stage_vertical_projection_': (0x75044, 29),
    'drawsprite_floor_project_publish_vertical_projection_': (0x75065, 25),
    'drawsprite_floor_project_clip_x_minimum_': (0x75080, 8),
    'drawsprite_floor_project_clip_x_maximum_': (0x75088, 28),
    'drawsprite_floor_project_clip_y_minimum_': (0x750a4, 22),
    'drawsprite_floor_project_clip_y_maximum_': (0x750ba, 28),
    'drawsprite_floor_project_scale_left_index_': (0x750d6, 5),
    'drawsprite_floor_project_track_projected_left_': (0x750db, 22),
    'drawsprite_floor_project_scale_right_index_': (0x750f1, 5),
    'drawsprite_floor_project_track_projected_right_': (0x750f6, 22),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_project_initialize_extrema_': ('initialize_floor_screen_extrema_', 8, 41, 48),
    'drawsprite_floor_project_stage_horizontal_projection_': ('stage_floor_x_projection_', 3, 29, 33),
    'drawsprite_floor_project_stage_vertical_projection_': ('stage_floor_y_projection_', 2, 31, 34),
    'drawsprite_floor_project_publish_vertical_projection_': ('publish_floor_projected_y_', 2, 27, 38),
    'drawsprite_floor_project_clip_x_minimum_': ('clear_floor_negative_x_', 0, 8, 9),
    'drawsprite_floor_project_clip_x_maximum_': ('clip_floor_screen_x_maximum_', 1, 29, 31),
    'drawsprite_floor_project_clip_y_minimum_': ('clip_floor_screen_y_minimum_', 1, 23, 25),
    'drawsprite_floor_project_clip_y_maximum_': ('clip_floor_screen_y_maximum_', 1, 29, 31),
    'drawsprite_floor_project_scale_left_index_': ('track_floor_screen_left_', 8, 13, 48),
    'drawsprite_floor_project_track_projected_left_': ('track_floor_screen_left_', 19, 41, 48),
    'drawsprite_floor_project_scale_right_index_': ('track_floor_screen_right_', 8, 13, 48),
    'drawsprite_floor_project_track_projected_right_': ('track_floor_screen_right_', 19, 41, 48),
})
LEAF_CONTEXT_SHA256.update({
    'initialize_floor_screen_extrema_': 'fefb0779d7ab5d96e8fcc8552fd5b7007c4284ca349d27d9b7fd1cc7e5cf1465',
    'stage_floor_x_projection_': 'c683e9f059bc31b0c8476bb745028aafadbcd91b72051784052732194fde6e06',
    'stage_floor_y_projection_': '5652198d1a8a19b1b7f8ff930ce4acfe14c7a15556ac5db3a85be16ab35b5713',
    'publish_floor_projected_y_': '334f9405a64655f78090c04e03e33122953a4a34129bf2723127e64a7b0eaba1',
    'clip_floor_screen_y_minimum_': 'b718ef8a96e6ba12eff78632faa53d9a95355e7a988efb9c4fe7dd816b39c3f2',
    'clip_floor_screen_x_maximum_': 'ae08bd50fb19bf48274eab563860b395a039ff0e8de3580ad94fbe7886fb0fa1',
    'clip_floor_screen_y_maximum_': 'ae08bd50fb19bf48274eab563860b395a039ff0e8de3580ad94fbe7886fb0fa1',
    'track_floor_screen_left_': 'af73e19a819ac110505271488c1c49185b2925d3a296931c6d0a7ded3d6a7829',
    'track_floor_screen_right_': '11011dcd7fbf2717015f73c28a3337674859cae293b2cb16e109eaddf81385e2',
    'clear_floor_negative_x_': 'd65b30c630f80b7ac0152dcacf329bbeb8dd933163a17238fec95b9f0b8fc749',
})
LEAF_CONTEXT_FIXUPS.update({
    'stage_floor_x_projection_': {7: ('_viewport_width', False, 0), 19: ('_floor_depth', False, 0), 25: ('_floor_side', False, 0)},
    'stage_floor_y_projection_': {4: ('_viewport_width', False, 0), 15: ('_floor_depth', False, 0), 21: ('_floor_screen_x', False, 0), 27: ('_floor_eye_height', False, 0)},
    'publish_floor_projected_y_': {4: ('_view_horizon', False, 0), 15: ('_floor_screen_x', False, 0), 21: ('_floor_screen_y', False, 0)},
    'clip_floor_screen_y_minimum_': {8: ('_floor_screen_y', False, 0), 19: ('_floor_screen_y', False, 0)},
    'clip_floor_screen_x_maximum_': {5: ('_viewport_width', False, 0), 17: ('_floor_screen_x', False, 0), 25: ('_floor_screen_x', False, 0)},
    'clip_floor_screen_y_maximum_': {5: ('_view_height', False, 0), 17: ('_floor_screen_y', False, 0), 25: ('_floor_screen_y', False, 0)},
    'track_floor_screen_left_': {25: ('_floor_screen_x', False, 0)},
    'track_floor_screen_right_': {25: ('_floor_screen_x', False, 0)},
    'clear_floor_negative_x_': {4: ('_floor_screen_x', False, 0)},
})
drawsprite_floor_project_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 55, 4, 9, False, [1, 2], [2, 1], 0, '_viewport_width'],
        [1, 67, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 73, 4, 9, False, [1, 2], [2, 3], 0, '_floor_side'],
        [1, 85, 4, 9, False, [1, 2], [2, 1], 0, '_viewport_width'],
        [1, 96, 4, 9, False, [1, 2], [2, 2], 0, '_floor_depth'],
        [1, 102, 4, 9, False, [1, 2], [2, 4], 0, '_floor_screen_x'],
        [1, 108, 4, 9, False, [1, 2], [2, 5], 0, '_floor_eye_height'],
        [1, 119, 4, 9, False, [1, 2], [2, 6], 0, '_view_horizon'],
        [1, 130, 4, 9, False, [1, 2], [2, 4], 0, '_floor_screen_x'],
        [1, 136, 4, 9, False, [1, 2], [2, 7], 0, '_floor_screen_y'],
        [1, 161, 4, 9, False, [1, 2], [2, 7], 0, '_floor_screen_y'],
        [1, 172, 4, 9, False, [1, 2], [2, 7], 0, '_floor_screen_y'],
        [1, 183, 4, 9, False, [1, 2], [2, 1], 0, '_viewport_width'],
        [1, 195, 4, 9, False, [1, 2], [2, 4], 0, '_floor_screen_x'],
        [1, 203, 4, 9, False, [1, 2], [2, 4], 0, '_floor_screen_x'],
        [1, 214, 4, 9, False, [1, 2], [2, 8], 0, '_view_height'],
        [1, 226, 4, 9, False, [1, 2], [2, 7], 0, '_floor_screen_y'],
        [1, 234, 4, 9, False, [1, 2], [2, 7], 0, '_floor_screen_y'],
        [1, 265, 4, 9, False, [1, 2], [2, 4], 0, '_floor_screen_x'],
        [1, 313, 4, 9, False, [1, 2], [2, 4], 0, '_floor_screen_x'],
        [1, 340, 4, 9, False, [1, 2], [2, 4], 0, '_floor_screen_x'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'initialize_floor_screen_extrema_',
    'stage_floor_x_projection_',
    'stage_floor_y_projection_',
    'publish_floor_projected_y_',
    'clip_floor_screen_y_minimum_',
    'clip_floor_screen_x_maximum_',
    'clip_floor_screen_y_maximum_',
    'track_floor_screen_left_',
    'track_floor_screen_right_',
    'clear_floor_negative_x_',
), drawsprite_floor_project_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_project_reused_floor_clip_advance_plane_edge_'] = (0x7510c, 1)
LEAF_CODE_SLICES['drawsprite_floor_project_reused_floor_clip_advance_plane_edge_'] = ('next_left_clip_edge_', 0, 1, 2)
LEAVES['drawsprite_floor_project_reused_floor_clip_test_plane_end_'] = (0x7510d, 2)
LEAF_CODE_SLICES['drawsprite_floor_project_reused_floor_clip_test_plane_end_'] = ('finish_left_clip_plane_', 0, 2, 10)
DATA_OFFSETS.update({
    '_floor_screen_x': 0x1990d0,
    '_floor_screen_y': 0x1990f0,
})

LEAVES.update({
    'drawsprite_floor_edge_first_vertex_': (0x75115, 4),
    'drawsprite_floor_edge_scale_vertex_indices_': (0x7512d, 9),
    'drawsprite_floor_edge_test_edge_column_interval_': (0x75136, 36),
    'drawsprite_floor_edge_prepare_edge_slope_': (0x75160, 38),
    'drawsprite_floor_edge_preserve_slope_': (0x75188, 2),
    'drawsprite_floor_edge_stage_sample_delta_': (0x7518a, 11),
    'drawsprite_floor_edge_save_slope_': (0x75195, 2),
    'drawsprite_floor_edge_subtract_base_x_': (0x75197, 2),
    'drawsprite_floor_edge_prepare_scanline_store_': (0x7519f, 33),
    'drawsprite_floor_edge_test_sample_count_': (0x751c0, 2),
    'drawsprite_floor_edge_test_upper_alignment_': (0x751c4, 2),
    'drawsprite_floor_edge_unaligned_first_sample_': (0x751c8, 14),
    'drawsprite_floor_edge_reserve_first_pair_': (0x751d8, 3),
    'drawsprite_floor_edge_start_row_pair_': (0x751dd, 9),
    'drawsprite_floor_edge_commit_row_pair_': (0x751ec, 6),
    'drawsprite_floor_edge_advance_pair_pointer_': (0x751f2, 3),
    'drawsprite_floor_edge_reserve_next_pair_': (0x751f5, 3),
    'drawsprite_floor_edge_test_odd_tail_': (0x751fa, 3),
    'drawsprite_floor_edge_store_tail_sample_': (0x751ff, 8),
    'drawsprite_floor_edge_next_vertex_': (0x75207, 3),
    'drawsprite_floor_edge_test_last_vertex_': (0x7520a, 4),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_edge_first_vertex_': ('first_upper_vertex_', 10, 14, 19),
    'drawsprite_floor_edge_scale_vertex_indices_': ('scale_upper_indices_', 10, 19, 25),
    'drawsprite_floor_edge_test_edge_column_interval_': ('upper_edge_has_columns_', 8, 44, 59),
    'drawsprite_floor_edge_prepare_edge_slope_': ('prepare_upper_edge_slope_', 3, 41, 45),
    'drawsprite_floor_edge_preserve_slope_': ('prepare_upper_sample_', 3, 5, 24),
    'drawsprite_floor_edge_stage_sample_delta_': ('prepare_upper_sample_', 7, 18, 24),
    'drawsprite_floor_edge_save_slope_': ('save_upper_slope_', 0, 2, 3),
    'drawsprite_floor_edge_subtract_base_x_': ('prepare_upper_sample_', 18, 20, 24),
    'drawsprite_floor_edge_prepare_scanline_store_': ('begin_upper_row_loop_', 14, 47, 54),
    'drawsprite_floor_edge_test_sample_count_': ('upper_has_samples_', 0, 2, 4),
    'drawsprite_floor_edge_test_upper_alignment_': ('upper_needs_alignment_', 0, 2, 11),
    'drawsprite_floor_edge_unaligned_first_sample_': ('store_odd_upper_row_', 1, 15, 17),
    'drawsprite_floor_edge_reserve_first_pair_': ('reserve_upper_row_pair_', 0, 3, 4),
    'drawsprite_floor_edge_start_row_pair_': ('fill_upper_row_pair_', 2, 11, 29),
    'drawsprite_floor_edge_commit_row_pair_': ('fill_upper_row_pair_', 14, 20, 29),
    'drawsprite_floor_edge_advance_pair_pointer_': ('advance_upper_pair_pointer_', 0, 3, 4),
    'drawsprite_floor_edge_reserve_next_pair_': ('reserve_upper_row_pair_', 0, 3, 4),
    'drawsprite_floor_edge_test_odd_tail_': ('upper_has_odd_tail_', 0, 3, 5),
    'drawsprite_floor_edge_store_tail_sample_': ('store_last_upper_row_', 1, 9, 11),
    'drawsprite_floor_edge_next_vertex_': ('next_upper_vertex_', 9, 12, 17),
    'drawsprite_floor_edge_test_last_vertex_': ('last_upper_vertex_', 10, 14, 27),
})
LEAF_CONTEXT_SHA256.update({
    'first_upper_vertex_': '95b9e2112de2bf595aff1b622bf968821a3c93872bbad58187330e37b69d8167',
    'scale_upper_indices_': 'b7d9cbe8a6f7c7133a33ca6960a305608283235dbb2c96c362b008c6f0723064',
    'upper_edge_has_columns_': 'bdc35b585ca2430ca8eb5b7b62b1eb8b03652f6b70b657bcfabcf7db9a827055',
    'prepare_upper_edge_slope_': 'f5e4635e82bb372d325a5a35ee2c49e4c45a58b50b941c14ec1f044d4622f6e9',
    'prepare_upper_sample_': '546262dacb4de9244b35e8035d7010d3a62eeb062bf4dbc186e32f6780057af8',
    'begin_upper_row_loop_': 'a32ae5a815edcff671262f4935f8cc20e971c928b75d1c004d6cb4fe68e923ca',
    'fill_upper_row_pair_': '2cc527f2ee93b7916a203222f810a8ad75f7fb6edf2107a7b0ddb498ae4ac974',
    'store_odd_upper_row_': '31a37de44c0f6a3dd7d4cbb86b45dd59d3d25d88d752cc2bf7adf2d6c67a7bd4',
    'store_last_upper_row_': 'adaf4c1851ab2588b8099043f152e770fdc0209f590ce0ee65af9e0476fe4905',
    'reserve_upper_row_pair_': 'fdb7fb46a02bf6c1064a3656be3b090f60a1d45eebc709c47021a6340015f613',
    'advance_upper_pair_pointer_': 'd96df78307da59468a356dca5b199bd1cc716b260a039e24c82e77edba093b89',
    'upper_needs_alignment_': 'dcb8bfa18fb45037d46a4c639e25ba879e76ecb043b7a3b3466150f8aa9d48a2',
    'upper_has_odd_tail_': 'b537c220d7f5712c269d50148bda4a5e10345b07943f5f0e8383eca4197f9335',
    'upper_has_samples_': '3630c79b91861e48346354003a647a4b786b0908e89f074415b89f83480a9897',
    'save_upper_slope_': '893895e09a4b3955b9e6f386b5da3cb3b99ecb926d4e11f0d257729ae2382a91',
    'next_upper_vertex_': '918ae90a7bc4ca5a3661c71c05f6ec33103dca8114b17b23d3d48c8dc757f903',
    'last_upper_vertex_': 'e7ec2ede20703a385e3ed114148e4cbe60edfc97aec7d50d55049c5f420dd5d7',
})
LEAF_CONTEXT_FIXUPS.update({
    'upper_edge_has_columns_': {10: ('_floor_screen_x', False, 0), 16: ('_floor_screen_x', False, 0)},
    'prepare_upper_edge_slope_': {5: ('_floor_screen_x', False, 0), 11: ('_floor_screen_x', False, 0), 17: ('_floor_screen_y', False, 0), 25: ('_floor_screen_y', False, 0)},
    'prepare_upper_sample_': {11: ('_floor_screen_x', False, 0)},
    'begin_upper_row_loop_': {16: ('_floor_screen_y', False, 0), 35: ('_upper_wall', False, 0)},
})
drawsprite_floor_edge_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 54, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 60, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 108, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 114, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 120, 4, 9, False, [1, 2], [2, 2], 0, '_floor_screen_y'],
        [1, 128, 4, 9, False, [1, 2], [2, 2], 0, '_floor_screen_y'],
        [1, 159, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 188, 4, 9, False, [1, 2], [2, 2], 0, '_floor_screen_y'],
        [1, 207, 4, 9, False, [1, 2], [2, 3], 0, '_upper_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'first_upper_vertex_',
    'scale_upper_indices_',
    'upper_edge_has_columns_',
    'prepare_upper_edge_slope_',
    'prepare_upper_sample_',
    'begin_upper_row_loop_',
    'fill_upper_row_pair_',
    'store_odd_upper_row_',
    'store_last_upper_row_',
    'reserve_upper_row_pair_',
    'advance_upper_pair_pointer_',
    'upper_needs_alignment_',
    'upper_has_odd_tail_',
    'upper_has_samples_',
    'save_upper_slope_',
    'next_upper_vertex_',
    'last_upper_vertex_',
), drawsprite_floor_edge_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_edge_reused_floor_clip_next_index_'] = (0x7511e, 6)
LEAF_CODE_SLICES['drawsprite_floor_edge_reused_floor_clip_next_index_'] = ('set_next_clip_index_', 9, 15, 20)
LEAVES['drawsprite_floor_edge_reused_floor_clip_loop_wrap_test_'] = (0x75124, 2)
LEAF_CODE_SLICES['drawsprite_floor_edge_reused_floor_clip_loop_wrap_test_'] = ('next_clip_is_past_end_', 0, 2, 11)
LEAVES['drawsprite_floor_edge_reused_floor_height_clip_wrap_bottom_index_'] = (0x75128, 5)
LEAF_CODE_SLICES['drawsprite_floor_edge_reused_floor_height_clip_wrap_bottom_index_'] = ('wrap_bottom_clip_index_', 7, 12, 18)
DATA_OFFSETS.update({
})

LEAVES.update({
    'drawsprite_floor_lower_wrap_index_': (0x75223, 5),
    'drawsprite_floor_lower_scale_vertex_offsets_': (0x75228, 9),
    'drawsprite_floor_lower_test_column_interval_': (0x75231, 35),
    'drawsprite_floor_lower_stage_lower_slope_': (0x7525a, 20),
    'drawsprite_floor_lower_subtract_start_y_': (0x7526e, 6),
    'drawsprite_floor_lower_scale_slope_numerator_': (0x75274, 8),
    'drawsprite_floor_lower_stage_first_sample_': (0x7527e, 17),
    'drawsprite_floor_lower_prepare_sample_run_': (0x75295, 26),
    'drawsprite_floor_lower_test_end_vertex_': (0x752f9, 4),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_lower_wrap_index_': ('wrap_lower_index_', 7, 12, 18),
    'drawsprite_floor_lower_scale_vertex_offsets_': ('get_lower_edge_offsets_', 11, 20, 27),
    'drawsprite_floor_lower_test_column_interval_': ('lower_edge_has_columns_', 7, 42, 52),
    'drawsprite_floor_lower_stage_lower_slope_': ('prepare_lower_slope_', 2, 22, 41),
    'drawsprite_floor_lower_subtract_start_y_': ('subtract_lower_start_y_', 0, 6, 7),
    'drawsprite_floor_lower_scale_slope_numerator_': ('prepare_lower_slope_', 30, 38, 41),
    'drawsprite_floor_lower_stage_first_sample_': ('prepare_lower_sample_', 2, 19, 22),
    'drawsprite_floor_lower_prepare_sample_run_': ('begin_lower_row_loop_', 10, 36, 41),
    'drawsprite_floor_lower_test_end_vertex_': ('last_lower_vertex_', 10, 14, 27),
})
LEAF_CONTEXT_SHA256.update({
    'wrap_lower_index_': 'c3ca844811fb72a11c5a2c011e27d31ad0ace1be68f0498e930c931d55244fe7',
    'get_lower_edge_offsets_': '243aa1b8fca77a1ee74d2f7646a153fe7f8d712750922256c5897a9c77cdd373',
    'lower_edge_has_columns_': 'fd56b220d9cf801846e9cd9e4376564b454325710800d26ede892c0c5fdb7897',
    'prepare_lower_slope_': '6405a403a2f69afbfe50b89b7b20da935ffa64d734a1e6d1aac468d1300241db',
    'prepare_lower_sample_': '205cf086eb902f26afbad38e5469261bac1745189c0fd10976751bdcbd34070a',
    'begin_lower_row_loop_': 'f88b7b8b8cc615ea3823ee5f4a489b0447ec76a8b1a91c5044f69413252cb028',
    'last_lower_vertex_': '17c2c893326be05098479b89412871864506d1c3f29c78e03f116d29504cab39',
    'subtract_lower_start_y_': '1f4b6af076a0045ec37690e32190171b0027841d1f7ac73e6567d15faafe46ba',
})
LEAF_CONTEXT_FIXUPS.update({
    'lower_edge_has_columns_': {9: ('_floor_screen_x', False, 0), 15: ('_floor_screen_x', False, 0)},
    'prepare_lower_slope_': {4: ('_floor_screen_x', False, 0), 10: ('_floor_screen_x', False, 0), 16: ('_floor_screen_y', False, 0), 24: ('_floor_screen_y', False, 0)},
    'prepare_lower_sample_': {8: ('_floor_screen_x', False, 0)},
    'begin_lower_row_loop_': {12: ('_floor_screen_y', False, 0), 28: ('_lower_wall', False, 0)},
    'subtract_lower_start_y_': {2: ('_floor_screen_y', False, 0)},
})
drawsprite_floor_lower_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 54, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 60, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 101, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 107, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 113, 4, 9, False, [1, 2], [2, 2], 0, '_floor_screen_y'],
        [1, 121, 4, 9, False, [1, 2], [2, 2], 0, '_floor_screen_y'],
        [1, 146, 4, 9, False, [1, 2], [2, 1], 0, '_floor_screen_x'],
        [1, 172, 4, 9, False, [1, 2], [2, 2], 0, '_floor_screen_y'],
        [1, 188, 4, 9, False, [1, 2], [2, 3], 0, '_lower_wall'],
        [1, 230, 4, 9, False, [1, 2], [2, 2], 0, '_floor_screen_y'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'wrap_lower_index_',
    'get_lower_edge_offsets_',
    'lower_edge_has_columns_',
    'prepare_lower_slope_',
    'prepare_lower_sample_',
    'begin_lower_row_loop_',
    'last_lower_vertex_',
    'subtract_lower_start_y_',
), drawsprite_floor_lower_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_lower_reused_floor_clip_next_index_'] = (0x75219, 6)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_clip_next_index_'] = ('set_next_clip_index_', 9, 15, 20)
LEAVES['drawsprite_floor_lower_reused_floor_clip_loop_wrap_test_'] = (0x7521f, 2)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_clip_loop_wrap_test_'] = ('next_clip_is_past_end_', 0, 2, 11)
LEAVES['drawsprite_floor_lower_reused_floor_edge_test_sample_count_'] = (0x752af, 2)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_test_sample_count_'] = ('upper_has_samples_', 0, 2, 4)
LEAVES['drawsprite_floor_lower_reused_floor_edge_test_upper_alignment_'] = (0x752b3, 2)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_test_upper_alignment_'] = ('upper_needs_alignment_', 0, 2, 11)
LEAVES['drawsprite_floor_lower_reused_floor_edge_unaligned_first_sample_'] = (0x752b7, 14)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_unaligned_first_sample_'] = ('store_odd_upper_row_', 1, 15, 17)
LEAVES['drawsprite_floor_lower_reused_floor_edge_reserve_first_pair_'] = (0x752c7, 3)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_reserve_first_pair_'] = ('reserve_upper_row_pair_', 0, 3, 4)
LEAVES['drawsprite_floor_lower_reused_floor_edge_start_row_pair_'] = (0x752cc, 9)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_start_row_pair_'] = ('fill_upper_row_pair_', 2, 11, 29)
LEAVES['drawsprite_floor_lower_reused_floor_edge_commit_row_pair_'] = (0x752db, 6)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_commit_row_pair_'] = ('fill_upper_row_pair_', 14, 20, 29)
LEAVES['drawsprite_floor_lower_reused_floor_edge_advance_pair_pointer_'] = (0x752e1, 3)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_advance_pair_pointer_'] = ('advance_upper_pair_pointer_', 0, 3, 4)
LEAVES['drawsprite_floor_lower_reused_floor_edge_reserve_next_pair_'] = (0x752e4, 3)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_reserve_next_pair_'] = ('reserve_upper_row_pair_', 0, 3, 4)
LEAVES['drawsprite_floor_lower_reused_floor_edge_test_odd_tail_'] = (0x752e9, 3)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_test_odd_tail_'] = ('upper_has_odd_tail_', 0, 3, 5)
LEAVES['drawsprite_floor_lower_reused_floor_edge_store_tail_sample_'] = (0x752ee, 8)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_store_tail_sample_'] = ('store_last_upper_row_', 1, 9, 11)
LEAVES['drawsprite_floor_lower_reused_floor_edge_next_vertex_'] = (0x752f6, 3)
LEAF_CODE_SLICES['drawsprite_floor_lower_reused_floor_edge_next_vertex_'] = ('next_upper_vertex_', 9, 12, 17)
DATA_OFFSETS.update({
})

LEAVES.update({
    'drawsprite_floor_window_round_left_edge_': (0x75303, 16),
    'drawsprite_floor_window_round_right_edge_': (0x75313, 28),
    'drawsprite_floor_window_first_column_': (0x7532f, 4),
    'drawsprite_floor_window_last_column_': (0x75333, 4),
    'drawsprite_floor_window_clip_upper_row_': (0x75339, 31),
    'drawsprite_floor_window_clip_lower_row_': (0x75358, 40),
    'drawsprite_floor_window_write_lower_row_': (0x75381, 8),
    'drawsprite_floor_window_test_viewport_loop_': (0x75389, 2),
    'drawsprite_floor_window_read_occluder_count_': (0x7538d, 10),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_window_round_left_edge_': ('setup_floor_left_window_', 10, 26, 31),
    'drawsprite_floor_window_round_right_edge_': ('setup_floor_right_window_', 12, 40, 47),
    'drawsprite_floor_window_first_column_': ('first_window_column_', 10, 14, 19),
    'drawsprite_floor_window_last_column_': ('last_window_column_', 10, 14, 19),
    'drawsprite_floor_window_clip_upper_row_': ('floor_window_upper_', 1, 32, 34),
    'drawsprite_floor_window_clip_lower_row_': ('floor_window_lower_', 3, 43, 45),
    'drawsprite_floor_window_write_lower_row_': ('publish_clamped_floor_lower_', 0, 8, 9),
    'drawsprite_floor_window_test_viewport_loop_': ('floor_window_has_columns_', 0, 2, 11),
    'drawsprite_floor_window_read_occluder_count_': ('start_floor_occluder_loop_', 6, 16, 21),
})
LEAF_CONTEXT_SHA256.update({
    'setup_floor_left_window_': '715c0e7f0c55000e1e67c9c1ea9a860655aefbcae0d27f6ef3f5bcef359b9009',
    'setup_floor_right_window_': '1ce4e0f289151a59074d4c17b528a64f3c76b3b07f5ee18f07c213742b30d8c8',
    'first_window_column_': '403590b8081dea77fd0560ef96eed4929a4c32bbd358282294594cff0b7c3be5',
    'last_window_column_': 'aac1328a30f104cae2436d4128d8736444bc8fce22058bd648571757e85ab300',
    'floor_window_upper_': '9a08c8e7a1665cab8e4ac3955a241652ff6172e38b9af31caf0005c795cf2ca7',
    'floor_window_lower_': 'd58595c44f78631f511523c79f3c6a34b8028040f94d135af771918167680ec8',
    'publish_clamped_floor_lower_': '0dff408ec92b310c78ec8e129f78d664668208a48ba5600693f75c42d25574de',
    'floor_window_has_columns_': 'ee1bc99e05bbc3e74ca4126da9937780098d34fea588049295b6ef5475ae8d9e',
    'start_floor_occluder_loop_': '84cc2b78fdfa8a70a2131d5b0e30a97455625792b395f2ec8fc90e4ff063fc98',
})
LEAF_CONTEXT_FIXUPS.update({
    'setup_floor_right_window_': {23: ('_window_y', False, 0), 32: ('_window_y', False, 0)},
    'floor_window_upper_': {2: ('_window_x', False, 0), 12: ('_start_upper', False, 0), 20: ('_upper_wall', False, 0)},
    'floor_window_lower_': {5: ('_window_x', False, 0), 15: ('_upper_wall', False, 0), 23: ('_start_lower', False, 0), 31: ('_lower_wall', False, 0)},
    'publish_clamped_floor_lower_': {4: ('_lower_wall', False, 4294967294)},
    'start_floor_occluder_loop_': {7: ('_occlusion_count', False, 0)},
})
drawsprite_floor_window_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 54, 4, 9, False, [1, 2], [2, 1], 0, '_window_y'],
        [1, 63, 4, 9, False, [1, 2], [2, 1], 0, '_window_y'],
        [1, 118, 4, 9, False, [1, 2], [2, 2], 0, '_window_x'],
        [1, 128, 4, 9, False, [1, 2], [2, 3], 0, '_start_upper'],
        [1, 136, 4, 9, False, [1, 2], [2, 4], 0, '_upper_wall'],
        [1, 155, 4, 9, False, [1, 2], [2, 2], 0, '_window_x'],
        [1, 165, 4, 9, False, [1, 2], [2, 4], 0, '_upper_wall'],
        [1, 173, 4, 9, False, [1, 2], [2, 5], 0, '_start_lower'],
        [1, 181, 4, 9, False, [1, 2], [2, 6], 0, '_lower_wall'],
        [1, 199, 4, 9, False, [1, 2], [2, 6], 0, '_lower_wall'],
        [1, 222, 4, 9, False, [1, 2], [2, 7], 0, '_occlusion_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'setup_floor_left_window_',
    'setup_floor_right_window_',
    'first_window_column_',
    'last_window_column_',
    'floor_window_upper_',
    'floor_window_lower_',
    'publish_clamped_floor_lower_',
    'floor_window_has_columns_',
    'start_floor_occluder_loop_',
), drawsprite_floor_window_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_window_reused_floor_right_advance_crossing_output_'] = (0x75380, 1)
LEAF_CODE_SLICES['drawsprite_floor_window_reused_floor_right_advance_crossing_output_'] = ('advance_right_clip_output_', 0, 1, 2)
DATA_OFFSETS.update({
    '_window_x': 0x286b9c,
    '_window_y': 0x286b94,
    '_start_upper': 0x1f13a0,
    '_start_lower': 0x1f8020,
    '_occlusion_count': 0x140b1,
})

LEAVES.update({
    'drawsprite_floor_occ_right_overlap_': (0x7539c, 24),
    'drawsprite_floor_occ_left_overlap_': (0x753ba, 10),
    'drawsprite_floor_occ_first_depth_pair_': (0x753ca, 10),
    'drawsprite_floor_occ_remaining_depth_': (0x753d6, 6),
    'drawsprite_floor_occ_load_wall_record_': (0x753e2, 4),
    'drawsprite_floor_occ_wall_record_offset_': (0x753e6, 11),
    'drawsprite_floor_occ_wall_first_x_': (0x753f1, 10),
    'drawsprite_floor_occ_wall_first_y_': (0x753fb, 6),
    'drawsprite_floor_occ_next_wall_segment_': (0x75401, 10),
    'drawsprite_floor_occ_save_wall_first_y_': (0x7540b, 4),
    'drawsprite_floor_occ_stage_second_vertex_': (0x7540f, 24),
    'drawsprite_floor_occ_load_point_and_y_': (0x75427, 8),
    'drawsprite_floor_occ_load_wall_second_x_': (0x7542f, 4),
    'drawsprite_floor_occ_load_sprite_y_': (0x75433, 3),
    'drawsprite_floor_occ_wall_delta_x_': (0x75436, 2),
    'drawsprite_floor_occ_sprite_delta_y_': (0x75438, 2),
    'drawsprite_floor_occ_x_cross_product_': (0x7543a, 3),
    'drawsprite_floor_occ_y_cross_product_': (0x7543d, 23),
    'drawsprite_floor_occ_depth_record_offset_': (0x75454, 7),
    'drawsprite_floor_occ_reload_near_depth_': (0x7545b, 10),
    'drawsprite_floor_occ_reload_far_depth_': (0x75467, 6),
    'drawsprite_floor_occ_front_wall_sentinel_': (0x7546f, 5),
    'drawsprite_floor_occ_test_wall_sign_': (0x75474, 2),
    'drawsprite_floor_occ_load_sector_wall_': (0x7547e, 12),
    'drawsprite_floor_occ_reload_sprite_': (0x7548a, 4),
    'drawsprite_floor_occ_scale_sector_wall_': (0x7548e, 3),
    'drawsprite_floor_occ_read_sprite_sector_': (0x75491, 4),
    'drawsprite_floor_occ_compare_wall_sector_': (0x75495, 7),
    'drawsprite_floor_occ_rec_for_first_bound_': (0x754a2, 7),
    'drawsprite_floor_occ_first_bound_': (0x754a9, 10),
    'drawsprite_floor_occ_compare_first_bound_': (0x754b3, 2),
    'drawsprite_floor_occ_wall_first_to_eax_': (0x754b7, 2),
    'drawsprite_floor_occ_sprite_first_to_eax_': (0x754bb, 2),
    'drawsprite_floor_occ_store_first_bound_': (0x754bd, 4),
    'drawsprite_floor_occ_rec_for_last_bound_': (0x754c1, 7),
    'drawsprite_floor_occ_last_bound_': (0x754c8, 10),
    'drawsprite_floor_occ_compare_last_bound_': (0x754d2, 2),
    'drawsprite_floor_occ_wall_last_to_eax_': (0x754d6, 2),
    'drawsprite_floor_occ_sprite_last_to_eax_': (0x754da, 2),
    'drawsprite_floor_occ_stage_dispatch_mode_': (0x754dc, 17),
    'drawsprite_floor_occ_solid_interval_': (0x7551b, 6),
    'drawsprite_floor_occ_solid_first_edge_': (0x75527, 4),
    'drawsprite_floor_occ_solid_last_edge_': (0x7552d, 4),
    'drawsprite_floor_occ_prepare_solid_fill_': (0x75537, 26),
    'drawsprite_floor_occ_lower_row_addresses_': (0x755ee, 9),
    'drawsprite_floor_occ_read_lower_row_': (0x755f7, 7),
    'drawsprite_floor_occ_compare_lower_row_': (0x755fe, 7),
    'drawsprite_floor_occ_write_lower_row_': (0x75607, 7),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_occ_right_overlap_': ('floor_occluder_overlaps_right_', 10, 34, 42),
    'drawsprite_floor_occ_left_overlap_': ('floor_occluder_overlaps_left_', 11, 21, 35),
    'drawsprite_floor_occ_first_depth_pair_': ('floor_occluder_near_depth_', 10, 20, 28),
    'drawsprite_floor_occ_remaining_depth_': ('floor_occluder_far_depth_', 0, 6, 14),
    'drawsprite_floor_occ_load_wall_record_': ('floor_occluder_record_in_ebp_', 10, 14, 19),
    'drawsprite_floor_occ_wall_record_offset_': ('floor_occluder_wall_index_', 0, 11, 12),
    'drawsprite_floor_occ_wall_first_x_': ('save_floor_first_wall_x_', 6, 16, 21),
    'drawsprite_floor_occ_wall_first_y_': ('read_floor_first_wall_y_', 0, 6, 7),
    'drawsprite_floor_occ_next_wall_segment_': ('floor_occluder_next_wall_', 0, 10, 11),
    'drawsprite_floor_occ_save_wall_first_y_': ('save_floor_first_wall_y_', 6, 10, 15),
    'drawsprite_floor_occ_stage_second_vertex_': ('save_floor_second_vertex_', 11, 35, 41),
    'drawsprite_floor_occ_load_point_and_y_': ('stage_perpendicular_x_', 18, 26, 35),
    'drawsprite_floor_occ_load_wall_second_x_': ('second_wall_x_in_ebp_', 10, 14, 19),
    'drawsprite_floor_occ_load_sprite_y_': ('load_sprite_y_for_perpendicular_', 0, 3, 4),
    'drawsprite_floor_occ_wall_delta_x_': ('perpendicular_along_x_', 2, 4, 8),
    'drawsprite_floor_occ_sprite_delta_y_': ('perpendicular_along_x_', 0, 2, 8),
    'drawsprite_floor_occ_x_cross_product_': ('perpendicular_along_x_', 4, 7, 8),
    'drawsprite_floor_occ_y_cross_product_': ('floor_occluder_perpendicular_y_', 19, 42, 47),
    'drawsprite_floor_occ_depth_record_offset_': ('floor_occluder_record_offset_', 10, 17, 22),
    'drawsprite_floor_occ_reload_near_depth_': ('floor_occluder_near_depth_', 10, 20, 28),
    'drawsprite_floor_occ_reload_far_depth_': ('floor_occluder_far_depth_', 0, 6, 14),
    'drawsprite_floor_occ_front_wall_sentinel_': ('all_occluder_depths_before_floor_', 0, 5, 6),
    'drawsprite_floor_occ_test_wall_sign_': ('floor_occluder_is_in_front_', 0, 2, 11),
    'drawsprite_floor_occ_load_sector_wall_': ('floor_occluder_sector_wall_', 10, 22, 30),
    'drawsprite_floor_occ_reload_sprite_': ('floor_occluder_perpendicular_y_', 19, 23, 47),
    'drawsprite_floor_occ_scale_sector_wall_': ('floor_occluder_sector_wall_', 22, 25, 30),
    'drawsprite_floor_occ_read_sprite_sector_': ('floor_occluder_sprite_sector_', 0, 4, 5),
    'drawsprite_floor_occ_compare_wall_sector_': ('floor_occluder_sector_matches_', 0, 7, 12),
    'drawsprite_floor_occ_rec_for_first_bound_': ('floor_occluder_record_offset_', 10, 17, 22),
    'drawsprite_floor_occ_first_bound_': ('clamp_floor_clip_first_', 11, 21, 35),
    'drawsprite_floor_occ_compare_first_bound_': ('clamp_floor_clip_first_', 23, 25, 35),
    'drawsprite_floor_occ_wall_first_to_eax_': ('clamp_floor_clip_first_', 21, 23, 35),
    'drawsprite_floor_occ_sprite_first_to_eax_': ('clamp_floor_clip_first_', 27, 29, 35),
    'drawsprite_floor_occ_store_first_bound_': ('save_floor_clip_first_', 6, 10, 15),
    'drawsprite_floor_occ_rec_for_last_bound_': ('floor_occluder_record_offset_', 10, 17, 22),
    'drawsprite_floor_occ_last_bound_': ('clamp_floor_clip_last_', 11, 21, 38),
    'drawsprite_floor_occ_compare_last_bound_': ('clamp_floor_clip_last_', 23, 25, 38),
    'drawsprite_floor_occ_wall_last_to_eax_': ('clamp_floor_clip_last_', 21, 23, 38),
    'drawsprite_floor_occ_sprite_last_to_eax_': ('clamp_floor_clip_last_', 31, 33, 38),
    'drawsprite_floor_occ_stage_dispatch_mode_': ('stage_floor_clip_mode_', 10, 27, 32),
    'drawsprite_floor_occ_solid_interval_': ('floor_solid_has_columns_', 10, 16, 28),
    'drawsprite_floor_occ_solid_first_edge_': ('floor_solid_first_edge_', 10, 14, 27),
    'drawsprite_floor_occ_solid_last_edge_': ('floor_solid_last_edge_', 10, 14, 16),
    'drawsprite_floor_occ_prepare_solid_fill_': ('prepare_floor_solid_fill_', 16, 42, 49),
    'drawsprite_floor_occ_lower_row_addresses_': ('floor_lower_row_addresses_', 2, 11, 14),
    'drawsprite_floor_occ_read_lower_row_': ('read_floor_lower_occluder_', 1, 8, 10),
    'drawsprite_floor_occ_compare_lower_row_': ('floor_lower_occluder_needed_', 0, 7, 12),
    'drawsprite_floor_occ_write_lower_row_': ('apply_floor_lower_occluder_', 0, 7, 8),
})
LEAF_CONTEXT_SHA256.update({
    'floor_occluder_overlaps_right_': 'db929f4e3e5255a09055c6d8a73c3acb3ca8fd0a6d6f28c4a480daa324a079fa',
    'floor_occluder_overlaps_left_': '46963b3cdb73f9954adfd34c0dffd5ea216e18152d0006e00097ae134682d813',
    'floor_occluder_near_depth_': 'af58b3ceefa0a071b093b415159da96153885c80d9b80b3826571a0ea677663d',
    'floor_occluder_far_depth_': 'f7c085a7678e9db00a8c75e8d476cc5c4e73cca86fd69ae69bc8938647fe26d9',
    'save_floor_first_wall_x_': '8ab477feda80b3fb59c643abb8cdaa72e69cc09f1de479e6848890ae24263b84',
    'read_floor_first_wall_y_': '557c0ef889db714aea35ffab4f9a67875f42851d291f8aaef7d9c90f8ecc245f',
    'floor_occluder_next_wall_': '703e9a8a60833153e1e2bcd95405defff27cd651f004ab396d96f20e98b3965f',
    'save_floor_first_wall_y_': '05e00d9ea5ae4c127074d3f8b4f7d44088a69e5ef79c1be331651bab0bd4c016',
    'save_floor_second_vertex_': '3823ab9304c02ed75161a4e69195a64fde03a1da38104cd984efad76d8dd068d',
    'floor_occluder_perpendicular_y_': '52baf5251596d8e60a1f89e8663aeb6ed8471f65756cca2f9507ceec3b70f2fa',
    'floor_occluder_record_in_ebp_': 'e7c9d80de144f25fa2182892953e22be52f10bd700d01817ba683ec3ed84fba8',
    'floor_occluder_wall_index_': '4f2aec7ac2c6203aeb88134f1af55af797561debb50a7419d3971846194ce651',
    'stage_perpendicular_x_': '820d3182c8cfa8cb0dfcbf5ab962204dd935553b3f776cb0f2355d1bd6eca43e',
    'second_wall_x_in_ebp_': 'fcd5c6973278ce86bd0c2a490fb819b4c00fca3454e0ea6f094b814ea1847dca',
    'perpendicular_along_x_': '075b875fbe0035e3d79d8e70cd9f6e9ce03f1e1e6934c3f9f79849c21bb6d809',
    'load_sprite_y_for_perpendicular_': '0c8ac313e7ca7a0625cd5bf5acef15732353176c9b3fb5902b78bb07726b6cd5',
    'all_occluder_depths_before_floor_': '5c1f9b5655d840223bbe8d14f4e421fadbcb004294a132e9fe34dc40ef7fc416',
    'floor_occluder_is_in_front_': '7f4b35cdab13131656ded79ccae87bb784a15963621a34df0580d9adafa80140',
    'floor_occluder_record_offset_': 'c5752d7e077ec53b31cda64b0ba6e32b457b2edd9836106cd61dee2d8e7225f8',
    'floor_occluder_sector_wall_': '5b494417e8350a6a2ff5225ecda20bc4d8067bd125aeef19474ed63400fdd12a',
    'floor_occluder_sprite_sector_': 'bcb94261652f48347b4ac44a4fddf007acad50eb15b80bf89ee5748b648559c8',
    'floor_occluder_sector_matches_': '85167eb585ff6a7aef2434ad53539e919486119eca9dc2feaf5ad34a98217d6a',
    'clamp_floor_clip_first_': 'd2ed0e2f49fde05f1da53cbf8a9be0f98aa6cf74239abafe940464c89313bc16',
    'clamp_floor_clip_last_': 'd3652bbb3d95da82ba22ef5913ee477cd5d7c2dab7b575f9ca5c81b37353c83a',
    'save_floor_clip_first_': '04c2b2b55dce2fa9163a237206047cd9eb1301d73dad9fae3d953dd2b3b6f5f0',
    'stage_floor_clip_mode_': '2b37c6ea2526b657cbb531edbc5e824db6ce29c04de1bf9682fc99c6f4fb2d94',
    'floor_solid_has_columns_': 'da173a835514142ec6a0d87b6f782289426500fa96cf8ac7e90a90ef292dfa46',
    'floor_solid_first_edge_': '56d3938f26ee9cafac3658ec271f66b8d258066e03ef42d6e2b84b148651f881',
    'floor_solid_last_edge_': '4e5d0dc63cf357eb73e4cc119989dc3fb30b8d07250726d09ccac19b0515a2e1',
    'prepare_floor_solid_fill_': 'bca613b22ac28f29f577a62e34bd8bd43194c0a236d0b502ae85a271b78a6e49',
    'floor_lower_row_addresses_': '240c5052f843b5710246f6367ac44b2ce1ec0b1d307d2b478ece6273eabe7dca',
    'read_floor_lower_occluder_': 'fa597cf0acaba3f6399f44e84acb80141a1730aecee8aa0e76912a1a5a03769a',
    'floor_lower_occluder_needed_': '9d5b099b31304b3d9e1be1945a24f7fc3f1c32c4cd4ef7c1e53c14c74940965f',
    'apply_floor_lower_occluder_': 'c1248dc783cea8fd1e22f5894302bb439d5d348c5c74439f994ea7ec77c5944d',
})
LEAF_CONTEXT_FIXUPS.update({
    'floor_occluder_overlaps_right_': {13: ('_occlusion_order', False, 0), 30: ('_occlusion_first', False, 0)},
    'floor_occluder_overlaps_left_': {17: ('_occlusion_last', False, 0)},
    'floor_occluder_near_depth_': {16: ('_depth_at_last', False, 0)},
    'floor_occluder_far_depth_': {2: ('_depth_at_first', False, 0)},
    'save_floor_first_wall_x_': {8: ('_wall_x', False, 0)},
    'read_floor_first_wall_y_': {2: ('_wall_y', False, 0)},
    'floor_occluder_next_wall_': {3: ('_wall_point2', False, 0)},
    'save_floor_second_vertex_': {13: ('_wall_x', False, 0), 23: ('_wall_y', False, 0)},
    'floor_occluder_wall_index_': {4: ('_occluding_wall', False, 0)},
    'floor_occluder_sector_wall_': {18: ('_occluding_wall', False, 0)},
    'floor_occluder_sector_matches_': {3: ('_wall_nextsector', False, 0)},
    'clamp_floor_clip_first_': {17: ('_occlusion_first', False, 0)},
    'clamp_floor_clip_last_': {17: ('_occlusion_last', False, 0)},
    'stage_floor_clip_mode_': {16: ('_occlusion_type', False, 0)},
    'prepare_floor_solid_fill_': {38: ('_lower_wall', False, 0)},
    'read_floor_lower_occluder_': {4: ('_occlusion_rows', False, 0)},
    'floor_lower_occluder_needed_': {3: ('_lower_wall', False, 0)},
    'apply_floor_lower_occluder_': {3: ('_lower_wall', False, 0)},
})
drawsprite_floor_occ_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 13, 4, 9, False, [1, 2], [2, 1], 0, '_occlusion_order'],
        [1, 30, 4, 9, False, [1, 2], [2, 2], 0, '_occlusion_first'],
        [1, 59, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_last'],
        [1, 93, 4, 9, False, [1, 2], [2, 4], 0, '_depth_at_last'],
        [1, 107, 4, 9, False, [1, 2], [2, 5], 0, '_depth_at_first'],
        [1, 127, 4, 9, False, [1, 2], [2, 6], 0, '_wall_x'],
        [1, 142, 4, 9, False, [1, 2], [2, 7], 0, '_wall_y'],
        [1, 150, 4, 9, False, [1, 2], [2, 8], 0, '_wall_point2'],
        [1, 186, 4, 9, False, [1, 2], [2, 6], 0, '_wall_x'],
        [1, 196, 4, 9, False, [1, 2], [2, 7], 0, '_wall_y'],
        [1, 284, 4, 9, False, [1, 2], [2, 9], 0, '_occluding_wall'],
        [1, 415, 4, 9, False, [1, 2], [2, 9], 0, '_occluding_wall'],
        [1, 435, 4, 9, False, [1, 2], [2, 10], 0, '_wall_nextsector'],
        [1, 461, 4, 9, False, [1, 2], [2, 2], 0, '_occlusion_first'],
        [1, 496, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_last'],
        [1, 548, 4, 9, False, [1, 2], [2, 11], 0, '_occlusion_type'],
        [1, 673, 4, 9, False, [1, 2], [2, 12], 0, '_lower_wall'],
        [1, 702, 4, 9, False, [1, 2], [2, 13], 0, '_occlusion_rows'],
        [1, 711, 4, 9, False, [1, 2], [2, 12], 0, '_lower_wall'],
        [1, 723, 4, 9, False, [1, 2], [2, 12], 0, '_lower_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'floor_occluder_overlaps_right_',
    'floor_occluder_overlaps_left_',
    'floor_occluder_near_depth_',
    'floor_occluder_far_depth_',
    'save_floor_first_wall_x_',
    'read_floor_first_wall_y_',
    'floor_occluder_next_wall_',
    'save_floor_first_wall_y_',
    'save_floor_second_vertex_',
    'floor_occluder_perpendicular_y_',
    'floor_occluder_record_in_ebp_',
    'floor_occluder_wall_index_',
    'stage_perpendicular_x_',
    'second_wall_x_in_ebp_',
    'perpendicular_along_x_',
    'load_sprite_y_for_perpendicular_',
    'all_occluder_depths_before_floor_',
    'floor_occluder_is_in_front_',
    'floor_occluder_record_offset_',
    'floor_occluder_sector_wall_',
    'floor_occluder_sprite_sector_',
    'floor_occluder_sector_matches_',
    'clamp_floor_clip_first_',
    'clamp_floor_clip_last_',
    'save_floor_clip_first_',
    'stage_floor_clip_mode_',
    'floor_solid_has_columns_',
    'floor_solid_first_edge_',
    'floor_solid_last_edge_',
    'prepare_floor_solid_fill_',
    'floor_lower_row_addresses_',
    'read_floor_lower_occluder_',
    'floor_lower_occluder_needed_',
    'apply_floor_lower_occluder_',
), drawsprite_floor_occ_records))

# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_occ_reused_wall_rows_load_mode_index_'] = (0x754f3, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_load_mode_index_'] = ('read_wall_occlusion_index_', 10, 14, 19)
LEAVES['drawsprite_floor_occ_reused_wall_rows_scale_mode_index_'] = (0x754fa, 2)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_scale_mode_index_'] = ('scale_wall_occlusion_index_', 0, 2, 3)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_mode_is_upper_'] = (0x754fc, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_mode_is_upper_'] = ('upper_clip_case_', 0, 3, 8)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_load_record_index_'] = (0x754ef, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_load_record_index_'] = ('wall_occluder_max_first_', 10, 14, 28)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_scale_record_index_'] = (0x754f7, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_scale_record_index_'] = ('wall_occluder_max_first_', 14, 17, 28)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_clip_dispatch_lower_type_'] = (0x75505, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_clip_dispatch_lower_type_'] = ('lower_clip_case_', 0, 3, 12)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_clip_dispatch_solid_type_'] = (0x75513, 2)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_clip_dispatch_solid_type_'] = ('solid_clip_case_', 0, 2, 4)
LEAVES['drawsprite_floor_occ_reused_wall_rows_count_at_least_four_'] = (0x75551, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_count_at_least_four_'] = ('solid_fill_at_least_four_', 0, 3, 8)
LEAVES['drawsprite_floor_occ_reused_wall_rows_test_short_byte_tail_'] = (0x75556, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_test_short_byte_tail_'] = ('solid_fill_byte_tail_', 0, 3, 12)
LEAVES['drawsprite_floor_occ_reused_wall_rows_short_word_count_'] = (0x7555c, 2)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_short_word_count_'] = ('solid_fill_word_count_', 0, 2, 3)
LEAVES['drawsprite_floor_occ_reused_wall_rows_consume_byte_'] = (0x7556c, 1)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_consume_byte_'] = ('solid_fill_decrement_byte_', 0, 1, 2)
LEAVES['drawsprite_floor_occ_reused_wall_rows_consume_word_'] = (0x75577, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_consume_word_'] = ('solid_fill_decrement_word_', 0, 3, 4)
LEAVES['drawsprite_floor_occ_reused_wall_rows_save_fill_tail_'] = (0x7557a, 2)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_save_fill_tail_'] = ('solid_fill_save_tail_', 0, 2, 3)
LEAVES['drawsprite_floor_occ_reused_wall_rows_dword_count_'] = (0x7557c, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_dword_count_'] = ('solid_fill_dword_count_', 0, 3, 4)
LEAVES['drawsprite_floor_occ_reused_wall_rows_test_word_tail_'] = (0x75581, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_test_word_tail_'] = ('solid_fill_word_tail_', 0, 3, 5)
LEAVES['drawsprite_floor_occ_reused_wall_rows_test_byte_tail_'] = (0x75588, 3)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_test_byte_tail_'] = ('solid_fill_byte_remainder_', 0, 3, 5)
LEAVES['drawsprite_floor_occ_reused_wall_rows_upper_table_offset_'] = (0x75593, 7)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_upper_table_offset_'] = ('wall_occlusion_rows_offset_', 0, 7, 8)
LEAVES['drawsprite_floor_occ_reused_wall_rows_upper_clip_first_'] = (0x7559a, 6)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_upper_clip_first_'] = ('upper_wall_rows_first_', 0, 6, 7)
LEAVES['drawsprite_floor_occ_reused_wall_rows_upper_row_base_'] = (0x755a0, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_upper_row_base_'] = ('upper_wall_rows_base_', 0, 4, 5)
LEAVES['drawsprite_floor_occ_reused_wall_rows_lower_table_offset_'] = (0x755d3, 7)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_lower_table_offset_'] = ('wall_occlusion_rows_offset_', 0, 7, 8)
LEAVES['drawsprite_floor_occ_reused_wall_rows_lower_clip_first_'] = (0x755da, 6)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_lower_clip_first_'] = ('lower_wall_rows_first_', 0, 6, 7)
LEAVES['drawsprite_floor_occ_reused_wall_rows_stage_lower_row_base_'] = (0x755e0, 2)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_stage_lower_row_base_'] = ('lower_wall_rows_base_', 0, 2, 5)
LEAVES['drawsprite_floor_occ_reused_wall_rows_lower_row_base_'] = (0x755e6, 2)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_lower_row_base_'] = ('lower_wall_rows_base_', 2, 4, 5)
LEAVES['drawsprite_floor_occ_reused_wall_rows_load_lower_clip_last_'] = (0x755e8, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_load_lower_clip_last_'] = ('read_last_wall_occlusion_column_', 10, 14, 19)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_first_'] = (0x755a4, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_first_'] = ('load_first_column_', 10, 14, 19)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_offsets_'] = (0x755aa, 9)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_offsets_'] = ('clip_column_offsets_', 2, 11, 14)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_read_'] = (0x755b3, 7)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_read_'] = ('read_clip_row_', 1, 8, 10)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_cmp_'] = (0x755ba, 7)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_cmp_'] = ('upper_clip_needed_', 0, 7, 16)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_write_'] = (0x755c3, 7)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_write_'] = ('store_upper_clip_', 0, 7, 8)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_next_'] = (0x755ca, 1)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_next_'] = ('advance_clipped_column_', 0, 1, 2)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_continue_'] = (0x755cb, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_upper_continue_'] = ('apply_clip_predicate_', 10, 14, 27)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_lower_first_'] = (0x755e2, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_lower_first_'] = ('load_first_column_', 10, 14, 19)
LEAVES['drawsprite_floor_occ_reused_wall_rows_next_lower_clip_column_'] = (0x7560f, 2)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_next_lower_clip_column_'] = ('more_lower_wall_occlusion_columns_', 0, 2, 7)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_lower_next_'] = (0x7560e, 1)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_lower_next_'] = ('advance_clipped_column_', 0, 1, 2)
LEAVES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_next_record_'] = (0x75613, 4)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_rows_reused_occlusion_rows_next_record_'] = ('decrement_clip_list_', 9, 13, 21)
LEAVES['drawsprite_floor_occ_reused_wall_pick_more_occluders_'] = (0x75617, 6)
LEAF_CODE_SLICES['drawsprite_floor_occ_reused_wall_pick_more_occluders_'] = ('more_wall_occluders_', 14, 20, 37)
DATA_OFFSETS.update({
})

LEAVES.update({
    'drawsprite_floor_material_left_pick_bound_': (0x7562f, 11),
    'drawsprite_floor_material_right_pick_bound_': (0x7563c, 4),
    'drawsprite_floor_material_publish_material_pick_': (0x75661, 50),
    'drawsprite_floor_material_set_orientation_': (0x75693, 9),
    'drawsprite_floor_material_normalize_picture_': (0x7569c, 19),
    'drawsprite_floor_material_fallback_picture_': (0x756b1, 9),
    'drawsprite_floor_material_check_cache_': (0x756ba, 15),
    'drawsprite_floor_material_load_tile_': (0x756cb, 7),
    'drawsprite_floor_material_tile_lock_': (0x756d2, 25),
    'drawsprite_floor_material_mark_tile_': (0x756eb, 26),
    'drawsprite_floor_material_publish_texture_': (0x75705, 24),
    'drawsprite_floor_material_seed_floor_visibility_': (0x7571d, 5),
    'drawsprite_floor_material_test_sector_visibility_': (0x75722, 12),
    'drawsprite_floor_material_sector_visibility_factor_': (0x75730, 13),
    'drawsprite_floor_material_publish_sector_visibility_': (0x75743, 5),
    'drawsprite_floor_material_tile_index_': (0x75748, 7),
    'drawsprite_floor_material_packed_tile_bits_': (0x7574f, 7),
    'drawsprite_floor_material_tile_height_shift_': (0x75756, 5),
    'drawsprite_floor_material_tile_width_mask_': (0x7575b, 3),
    'drawsprite_floor_material_tile_height_mask_': (0x7575e, 3),
    'drawsprite_floor_material_read_original_tile_width_': (0x75761, 4),
    'drawsprite_floor_material_save_floor_y_shift_': (0x75765, 4),
    'drawsprite_floor_material_test_nominal_floor_width_': (0x75769, 7),
    'drawsprite_floor_material_width_for_scale_': (0x75772, 4),
    'drawsprite_floor_material_floor_width_scale_shift_': (0x75776, 1),
    'drawsprite_floor_material_column_x_scale_inputs_': (0x75777, 7),
    'drawsprite_floor_material_publish_scaled_column_x_': (0x75783, 5),
    'drawsprite_floor_material_column_y_scale_input_': (0x75788, 5),
    'drawsprite_floor_material_publish_scaled_column_y_': (0x75792, 5),
    'drawsprite_floor_material_load_floor_origin_': (0x75797, 11),
    'drawsprite_floor_material_stage_origin_for_column_y_': (0x757a2, 10),
    'drawsprite_floor_material_depth_in_ebx_': (0x757ac, 2),
    'drawsprite_floor_material_stage_origin_for_column_x_': (0x757ae, 9),
    'drawsprite_floor_material_stage_row_origin_': (0x757c6, 28),
    'drawsprite_floor_material_publish_final_mapping_': (0x757f1, 77),
    'drawsprite_floor_material_opaque_line_shift_': (0x75840, 11),
    'drawsprite_floor_material_translucent_line_shift_': (0x7584d, 11),
    'drawsprite_floor_material_scanline_rasterizer_': (0x75858, 14),
    'drawsprite_floor_material_release_sprite_frame_': (0x75866, 6),
})
LEAF_CODE_SLICES.update({
    'drawsprite_floor_material_left_pick_bound_': ('floor_pick_after_first_', 14, 25, 42),
    'drawsprite_floor_material_right_pick_bound_': ('floor_pick_before_last_', 13, 17, 33),
    'drawsprite_floor_material_publish_material_pick_': ('record_floor_material_pick_', 28, 78, 89),
    'drawsprite_floor_material_set_orientation_': ('set_floor_orientation_', 13, 22, 24),
    'drawsprite_floor_material_normalize_picture_': ('bounded_floor_picture_', 19, 38, 55),
    'drawsprite_floor_material_fallback_picture_': ('use_floor_picture_zero_', 1, 10, 12),
    'drawsprite_floor_material_check_cache_': ('floor_picture_cached_', 1, 16, 26),
    'drawsprite_floor_material_load_tile_': ('load_floor_picture_', 4, 11, 16),
    'drawsprite_floor_material_tile_lock_': ('touch_floor_picture_', 1, 26, 28),
    'drawsprite_floor_material_mark_tile_': ('mark_floor_picture_', 1, 27, 29),
    'drawsprite_floor_material_publish_texture_': ('publish_floor_texture_', 0, 24, 24),
    'drawsprite_floor_material_seed_floor_visibility_': ('publish_floor_visibility_', 0, 5, 6),
    'drawsprite_floor_material_test_sector_visibility_': ('floor_sector_has_visibility_', 17, 29, 46),
    'drawsprite_floor_material_sector_visibility_factor_': ('floor_visibility_factor_', 1, 14, 16),
    'drawsprite_floor_material_publish_sector_visibility_': ('publish_floor_visibility_', 0, 5, 6),
    'drawsprite_floor_material_tile_index_': ('read_floor_picture_in_ebp_', 0, 7, 8),
    'drawsprite_floor_material_packed_tile_bits_': ('read_floor_tile_bits_', 0, 7, 8),
    'drawsprite_floor_material_tile_height_shift_': ('floor_tile_height_bits_', 0, 5, 9),
    'drawsprite_floor_material_tile_width_mask_': ('floor_tile_width_bits_', 0, 3, 4),
    'drawsprite_floor_material_tile_height_mask_': ('floor_tile_height_bits_', 5, 8, 9),
    'drawsprite_floor_material_read_original_tile_width_': ('compare_original_floor_width_', 13, 17, 22),
    'drawsprite_floor_material_save_floor_y_shift_': ('save_floor_shift_', 9, 13, 18),
    'drawsprite_floor_material_test_nominal_floor_width_': ('floor_nominal_width_', 0, 7, 16),
    'drawsprite_floor_material_width_for_scale_': ('read_floor_tile_width_', 13, 17, 22),
    'drawsprite_floor_material_floor_width_scale_shift_': ('floor_next_width_shift_', 0, 1, 2),
    'drawsprite_floor_material_column_x_scale_inputs_': ('scale_floor_column_x_', 1, 8, 10),
    'drawsprite_floor_material_publish_scaled_column_x_': ('publish_floor_column_x_', 0, 5, 6),
    'drawsprite_floor_material_column_y_scale_input_': ('read_floor_column_y_', 0, 5, 6),
    'drawsprite_floor_material_publish_scaled_column_y_': ('publish_floor_column_y_', 0, 5, 6),
    'drawsprite_floor_material_load_floor_origin_': ('floor_column_origin_inputs_', 12, 23, 49),
    'drawsprite_floor_material_stage_origin_for_column_y_': ('floor_column_origin_inputs_', 25, 35, 49),
    'drawsprite_floor_material_depth_in_ebx_': ('floor_column_origin_inputs_', 23, 25, 49),
    'drawsprite_floor_material_stage_origin_for_column_x_': ('floor_column_origin_inputs_', 35, 44, 49),
    'drawsprite_floor_material_stage_row_origin_': ('floor_row_origin_inputs_', 2, 30, 33),
    'drawsprite_floor_material_publish_final_mapping_': ('finalize_floor_mapping_', 17, 94, 112),
    'drawsprite_floor_material_opaque_line_shift_': ('setup_opaque_floor_line_', 16, 27, 38),
    'drawsprite_floor_material_translucent_line_shift_': ('setup_translucent_floor_line_', 16, 27, 29),
    'drawsprite_floor_material_scanline_rasterizer_': ('scan_floor_sprite_', 20, 34, 39),
    'drawsprite_floor_material_release_sprite_frame_': ('release_drawsprite_frame_', 9, 15, 17),
})
LEAF_CONTEXT_SHA256.update({
    'floor_pick_after_first_': 'b81d1cd21bcf4001f8c378204d23294f6137e46b029f5f5c05effd05232a9959',
    'floor_pick_before_last_': '85a1a2a3817600d6ad4bfbaee358afcc7e92dbbb6d03adf4c313dc07cda68cb8',
    'record_floor_material_pick_': '70658aa0e09c60014a7001811414b7398800a25694d7d71b2267838923078886',
    'set_floor_orientation_': '36dcca9e86893e2a8d8ca1c9bfd6cb0f8196e18c9f4bd471ef070bc88b3a70c4',
    'bounded_floor_picture_': '043c9a4ab4a59e0c3abbefc814a2f6a1cff1074bd6b1c1524217b28f5aaad58f',
    'use_floor_picture_zero_': '5ddcd01e3d82060f413be6d300229806120d14f4ec9d055f645f244e9b69c6d3',
    'floor_picture_cached_': 'dbf8f401aece13bf59ad02bb6fb6f92185bd593c99b89dbd20fd630dced15d58',
    'load_floor_picture_': 'fb2baa8bb69fd1305f1ad92964963a6431860ced5d2920ef95f3bb3a58d8be85',
    'touch_floor_picture_': '87f56579a3463055666f6ca26c1c662fe5c63a1890e3fb3253f964088e85f25a',
    'mark_floor_picture_': '156189b0e0ce689fa75f55947bf81697c1045c2ad3f3566f0c3956d347f4a048',
    'publish_floor_texture_': 'ae272af0479a91c7440d878ddc4f5941be4f07b4b7a017ad4fa9376a5257a2e6',
    'publish_floor_visibility_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'floor_sector_has_visibility_': '58b89a7230d660b75e418515dc897090ad3dcc3f435fc824ca8992acf1015fbd',
    'floor_visibility_factor_': 'da99566495e496de8ea41e25c3973ae659a6c38ac52c67f1042f5acf0d267681',
    'setup_opaque_floor_line_': '11720a135b3288b04713862fc9a3b60190cfee6d4acae1bc4e130382bea8fb36',
    'setup_translucent_floor_line_': '544991ee4be272c3c448d2f59b45a9a92fe5ce87e79d7221941ad3628958952d',
    'scan_floor_sprite_': '971d751f285cff2ea3fd1b1928b75fc8c1f544ba9d9a61030951e9460fae8edd',
    'read_floor_picture_in_ebp_': '4d7ff691a0e88266297c2555e32f2e5790b8b185aa2ac24c2ae8b2acff20b9e6',
    'read_floor_tile_bits_': '6cbb3703991249042513fccb0d4ae08b94a80a8810fcf67302fafa2ee27ce752',
    'floor_tile_height_bits_': '4fe9dedf105bda8ce4f0ee898f2a742793d6007c295527f6c876b58ca0409085',
    'floor_tile_width_bits_': '5b24b9df7f7282d6273cf9883de9f42a676339f3f1c9d624e737fef29c6a4bcf',
    'save_floor_shift_': '1643674378b1609e46549f46acf740f4b7c19bcd4d45b69282a9808a09238826',
    'floor_nominal_width_': '29506d594e4849f62f125640aed77f44a5e2c73fbb910009af13e00caf4a760d',
    'read_floor_tile_width_': 'b4b3d5ac96eaea5ebfc74084a6e5e75631304197b0eb83cbefe5c8b9397cbc7c',
    'floor_next_width_shift_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
    'scale_floor_column_x_': '9fa5fabd2bcf3b63546e4c3eb81d1dceb2fa7700457d7ecc38332a172648ec27',
    'publish_floor_column_x_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'read_floor_column_y_': '76811197299fd7215ff45276752d25eaa8889353ee70ada1fd839c8a55d34ffc',
    'publish_floor_column_y_': '18b4e75adec44b6915dc0a046efe5033f57dfdcc1098b1872e346846add88bed',
    'floor_column_origin_inputs_': '7b1a4573c437e7ec7bcc689861fab02c61d25cbf1e24afe85711ec4b134bc5f6',
    'floor_row_origin_inputs_': 'b19ebc389fdcb9c43772dd3090246129f002e9adb116bcaed7a203e7c217192f',
    'finalize_floor_mapping_': 'd1f4c466622463f467f17d87f2ac9efd6b9228a4c6a0245880b5940fcb6ba31e',
    'compare_original_floor_width_': '859c5cb1dbf3da6d7e00854d39643d31a9dd95645d314bac82d359a7c5e1dc7d',
    'release_drawsprite_frame_': '60fa922cce93a4dd76cf04cff34ef037590e3d81098df9d52e887daf105f8bca',
})
LEAF_CONTEXT_FIXUPS.update({
    'floor_pick_after_first_': {19: ('_picking_x', False, 0)},
    'record_floor_material_pick_': {47: ('_selected_sector', False, 0), 54: ('_selected_kind', False, 0), 68: ('_picking_state', False, 0), 74: ('_selected_wall', False, 0)},
    'set_floor_orientation_': {18: ('_globalorientation', False, 0)},
    'bounded_floor_picture_': {28: ('_globalpicnum', False, 0)},
    'use_floor_picture_zero_': {6: ('_globalpicnum', False, 0)},
    'floor_picture_cached_': {4: ('_globalpicnum', False, 0), 11: ('_waloff', False, 0)},
    'load_floor_picture_': {7: ('loadtile_', True, 0)},
    'touch_floor_picture_': {3: ('_globalpicnum', False, 0), 12: ('_walock', False, 0), 21: ('_walock', False, 0)},
    'mark_floor_picture_': {9: ('_gotpic', False, 0), 15: ('_pow2char', False, 0), 23: ('_gotpic', False, 0)},
    'publish_floor_texture_': {3: ('_globalpicnum', False, 0), 10: ('_waloff', False, 0), 15: ('_globalbufplc', False, 0), 20: ('_globalvis', False, 0)},
    'publish_floor_visibility_': {1: ('_globalhisvis', False, 0)},
    'floor_visibility_factor_': {10: ('_globalhisvis', False, 0)},
    'setup_opaque_floor_line_': {23: ('msethlineshift_', True, 0)},
    'setup_translucent_floor_line_': {23: ('tsethlineshift_', True, 0)},
    'scan_floor_sprite_': {30: ('ceilspritescan_', True, 0)},
    'read_floor_picture_in_ebp_': {3: ('_globalpicnum', False, 0)},
    'read_floor_tile_bits_': {3: ('_picsiz', False, 0)},
    'floor_nominal_width_': {3: ('_pow2long', False, 0)},
    'scale_floor_column_x_': {2: ('_floor_map_column_x', False, 0)},
    'publish_floor_column_x_': {1: ('_floor_map_column_x', False, 0)},
    'read_floor_column_y_': {1: ('_floor_map_column_y', False, 0)},
    'publish_floor_column_y_': {1: ('_floor_map_column_y', False, 0)},
    'floor_column_origin_inputs_': {13: ('_mapped_floor_side', False, 0), 19: ('_mapped_floor_depth', False, 0), 27: ('_floor_map_column_y', False, 0), 40: ('_floor_map_column_x', False, 0)},
    'floor_row_origin_inputs_': {3: ('_mapped_floor_side', False, 0), 14: ('_floor_map_row_x', False, 0), 20: ('_mapped_floor_side', False, 0), 26: ('_floor_map_row_y', False, 0)},
    'finalize_floor_mapping_': {19: ('_floor_map_column_y', False, 0), 24: ('_mapped_floor_depth', False, 0), 31: ('_floor_map_column_x', False, 0), 40: ('_half_view_width', False, 0), 49: ('_floor_map_row_y', False, 0), 54: ('_floor_map_row_x', False, 0), 60: ('_floor_map_column_x', False, 0), 66: ('_half_view_width', False, 0), 78: ('_floor_map_row_x', False, 0), 88: ('_mapped_floor_depth', False, 0)},
})
drawsprite_floor_material_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 19, 4, 9, False, [1, 2], [2, 1], 0, '_picking_x'],
        [1, 122, 4, 9, False, [1, 2], [2, 2], 0, '_selected_sector'],
        [1, 129, 4, 9, False, [1, 2], [2, 3], 0, '_selected_kind'],
        [1, 143, 4, 9, False, [1, 2], [2, 4], 0, '_picking_state'],
        [1, 149, 4, 9, False, [1, 2], [2, 5], 0, '_selected_wall'],
        [1, 182, 4, 9, False, [1, 2], [2, 6], 0, '_globalorientation'],
        [1, 216, 4, 9, False, [1, 2], [2, 7], 0, '_globalpicnum'],
        [1, 249, 4, 9, False, [1, 2], [2, 7], 0, '_globalpicnum'],
        [1, 259, 4, 9, False, [1, 2], [2, 7], 0, '_globalpicnum'],
        [1, 266, 4, 9, False, [1, 2], [2, 8], 0, '_waloff'],
        [1, 288, 4, 9, True, [1, 2], [2, 9], 0, 'loadtile_'],
        [1, 300, 4, 9, False, [1, 2], [2, 7], 0, '_globalpicnum'],
        [1, 309, 4, 9, False, [1, 2], [2, 10], 0, '_walock'],
        [1, 318, 4, 9, False, [1, 2], [2, 10], 0, '_walock'],
        [1, 334, 4, 9, False, [1, 2], [2, 11], 0, '_gotpic'],
        [1, 340, 4, 9, False, [1, 2], [2, 12], 0, '_pow2char'],
        [1, 348, 4, 9, False, [1, 2], [2, 11], 0, '_gotpic'],
        [1, 357, 4, 9, False, [1, 2], [2, 7], 0, '_globalpicnum'],
        [1, 364, 4, 9, False, [1, 2], [2, 8], 0, '_waloff'],
        [1, 369, 4, 9, False, [1, 2], [2, 13], 0, '_globalbufplc'],
        [1, 374, 4, 9, False, [1, 2], [2, 14], 0, '_globalvis'],
        [1, 379, 4, 9, False, [1, 2], [2, 15], 0, '_globalhisvis'],
        [1, 440, 4, 9, False, [1, 2], [2, 15], 0, '_globalhisvis'],
        [1, 469, 4, 9, True, [1, 2], [2, 16], 0, 'msethlineshift_'],
        [1, 507, 4, 9, True, [1, 2], [2, 17], 0, 'tsethlineshift_'],
        [1, 543, 4, 9, True, [1, 2], [2, 18], 0, 'ceilspritescan_'],
        [1, 555, 4, 9, False, [1, 2], [2, 7], 0, '_globalpicnum'],
        [1, 563, 4, 9, False, [1, 2], [2, 19], 0, '_picsiz'],
        [1, 602, 4, 9, False, [1, 2], [2, 20], 0, '_pow2long'],
        [1, 641, 4, 9, False, [1, 2], [2, 21], 0, '_floor_map_column_x'],
        [1, 650, 4, 9, False, [1, 2], [2, 21], 0, '_floor_map_column_x'],
        [1, 656, 4, 9, False, [1, 2], [2, 22], 0, '_floor_map_column_y'],
        [1, 662, 4, 9, False, [1, 2], [2, 22], 0, '_floor_map_column_y'],
        [1, 680, 4, 9, False, [1, 2], [2, 23], 0, '_mapped_floor_side'],
        [1, 686, 4, 9, False, [1, 2], [2, 24], 0, '_mapped_floor_depth'],
        [1, 694, 4, 9, False, [1, 2], [2, 22], 0, '_floor_map_column_y'],
        [1, 707, 4, 9, False, [1, 2], [2, 21], 0, '_floor_map_column_x'],
        [1, 719, 4, 9, False, [1, 2], [2, 23], 0, '_mapped_floor_side'],
        [1, 730, 4, 9, False, [1, 2], [2, 25], 0, '_floor_map_row_x'],
        [1, 736, 4, 9, False, [1, 2], [2, 23], 0, '_mapped_floor_side'],
        [1, 742, 4, 9, False, [1, 2], [2, 26], 0, '_floor_map_row_y'],
        [1, 768, 4, 9, False, [1, 2], [2, 22], 0, '_floor_map_column_y'],
        [1, 773, 4, 9, False, [1, 2], [2, 24], 0, '_mapped_floor_depth'],
        [1, 780, 4, 9, False, [1, 2], [2, 21], 0, '_floor_map_column_x'],
        [1, 789, 4, 9, False, [1, 2], [2, 27], 0, '_half_view_width'],
        [1, 798, 4, 9, False, [1, 2], [2, 26], 0, '_floor_map_row_y'],
        [1, 803, 4, 9, False, [1, 2], [2, 25], 0, '_floor_map_row_x'],
        [1, 809, 4, 9, False, [1, 2], [2, 21], 0, '_floor_map_column_x'],
        [1, 815, 4, 9, False, [1, 2], [2, 27], 0, '_half_view_width'],
        [1, 827, 4, 9, False, [1, 2], [2, 25], 0, '_floor_map_row_x'],
        [1, 837, 4, 9, False, [1, 2], [2, 24], 0, '_mapped_floor_depth'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'floor_pick_after_first_',
    'floor_pick_before_last_',
    'record_floor_material_pick_',
    'set_floor_orientation_',
    'bounded_floor_picture_',
    'use_floor_picture_zero_',
    'floor_picture_cached_',
    'load_floor_picture_',
    'touch_floor_picture_',
    'mark_floor_picture_',
    'publish_floor_texture_',
    'publish_floor_visibility_',
    'floor_sector_has_visibility_',
    'floor_visibility_factor_',
    'setup_opaque_floor_line_',
    'setup_translucent_floor_line_',
    'scan_floor_sprite_',
    'read_floor_picture_in_ebp_',
    'read_floor_tile_bits_',
    'floor_tile_height_bits_',
    'floor_tile_width_bits_',
    'save_floor_shift_',
    'floor_nominal_width_',
    'read_floor_tile_width_',
    'floor_next_width_shift_',
    'scale_floor_column_x_',
    'publish_floor_column_x_',
    'read_floor_column_y_',
    'publish_floor_column_y_',
    'floor_column_origin_inputs_',
    'floor_row_origin_inputs_',
    'finalize_floor_mapping_',
    'compare_original_floor_width_',
    'release_drawsprite_frame_',
), drawsprite_floor_material_records))


# Reuse previously checked C contexts at the wall-sprite placements.
LEAVES['drawsprite_floor_material_reused_wall_pick_pick_state_'] = (0x75623, 10)
LEAF_CODE_SLICES['drawsprite_floor_material_reused_wall_pick_pick_state_'] = ('can_pick_wall_sprite_', 0, 10, 15)
LEAVES['drawsprite_floor_material_reused_wall_pick_row_offset_'] = (0x75642, 3)
LEAF_CODE_SLICES['drawsprite_floor_material_reused_wall_pick_row_offset_'] = ('picking_row_offset_', 0, 3, 4)
LEAVES['drawsprite_floor_material_reused_wall_pick_pick_y_'] = (0x75645, 6)
LEAF_CODE_SLICES['drawsprite_floor_material_reused_wall_pick_pick_y_'] = ('read_wall_picking_y_', 0, 6, 7)
LEAVES['drawsprite_floor_material_reused_wall_pick_upper_row_'] = (0x7564b, 9)
LEAF_CODE_SLICES['drawsprite_floor_material_reused_wall_pick_upper_row_'] = ('picking_inside_upper_', 1, 10, 19)
LEAVES['drawsprite_floor_material_reused_wall_pick_lower_row_'] = (0x75656, 9)
LEAF_CODE_SLICES['drawsprite_floor_material_reused_wall_pick_lower_row_'] = ('picking_inside_lower_', 0, 9, 11)
DATA_OFFSETS.update({
    '_globalvis': 0x286a98,
    '_globalhisvis': 0x286ab8,
})

FUNCTION_ADDRESSES.update({
    'msethlineshift_': 0x74a50,
    'tsethlineshift_': 0x74bc0,
    'ceilspritescan_': 0x50271,
})

LEAVES.update({
    'maskwallscan_save_entry_registers_': (0x6e790, 2),
    'maskwallscan_reserve_scan_frame_': (0x6e793, 3),
    'maskwallscan_stage_scan_arguments_': (0x6e796, 14),
    'maskwallscan_load_tile_dimensions_': (0x6e7a4, 27),
    'maskwallscan_save_width_': (0x6e7c6, 4),
    'maskwallscan_test_tile_width_': (0x6e7f6, 5),
    'maskwallscan_test_tile_height_': (0x6e7fd, 5),
    'maskwallscan_upper_first_inputs_': (0x6e804, 6),
    'maskwallscan_test_first_upper_endpoint_': (0x6e80c, 13),
    'maskwallscan_test_last_upper_endpoint_': (0x6e81b, 13),
    'maskwallscan_test_first_lower_endpoint_': (0x6e82e, 13),
    'maskwallscan_test_last_lower_endpoint_': (0x6e83d, 12),
    'maskwallscan_read_tile_for_cache_': (0x6e84f, 7),
    'maskwallscan_test_tile_cache_': (0x6e856, 8),
    'maskwallscan_load_tile_call_': (0x6e860, 5),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_save_entry_registers_': ('maskwall_stage_inputs_', 0, 2, 27),
    'maskwallscan_reserve_scan_frame_': ('maskwall_stage_inputs_', 2, 5, 27),
    'maskwallscan_stage_scan_arguments_': ('maskwall_stage_inputs_', 7, 21, 27),
    'maskwallscan_load_tile_dimensions_': ('maskwall_dimensions_', 7, 34, 44),
    'maskwallscan_save_width_': ('save_maskwall_width_', 6, 10, 15),
    'maskwallscan_test_tile_width_': ('maskwall_width_positive_', 10, 15, 28),
    'maskwallscan_test_tile_height_': ('maskwall_height_positive_', 10, 15, 17),
    'maskwallscan_upper_first_inputs_': ('maskwall_upper_first_', 11, 17, 47),
    'maskwallscan_test_first_upper_endpoint_': ('maskwall_upper_first_', 20, 33, 47),
    'maskwallscan_test_last_upper_endpoint_': ('maskwall_upper_last_', 10, 23, 28),
    'maskwallscan_test_first_lower_endpoint_': ('maskwall_lower_first_', 11, 24, 38),
    'maskwallscan_test_last_lower_endpoint_': ('maskwall_lower_last_', 10, 22, 30),
    'maskwallscan_read_tile_for_cache_': ('maskwall_dimensions_', 7, 14, 44),
    'maskwallscan_test_tile_cache_': ('maskwall_is_cached_', 0, 8, 17),
    'maskwallscan_load_tile_call_': ('load_maskwall_picture_', 5, 10, 16),
})
LEAF_CONTEXT_SHA256.update({
    'maskwall_stage_inputs_': '97fdb196e5624ddd86420317f16c5bddae77d8917fd834845ff9fc82ccbeacf0',
    'maskwall_dimensions_': 'ac25b7178b4f1cee0b9d8c24128d96bb1d802d027df22bccf8cf5ecb53f432d6',
    'maskwall_width_positive_': 'b0571cff0fa3fcb677cec7e35af96a327809673b37621457d329e7d3690f571d',
    'maskwall_height_positive_': 'ab879c5b344445524c28dcd77560be94c97fc960c2a3bac0ea86bc7b481930c6',
    'maskwall_upper_first_': '8643709ab1810b6a46e29fe0729d5070e97b8d1d93b3eba65d7736f21eac93b4',
    'maskwall_upper_last_': '5e45a46baa17f2d85d7f9658d2747138d915b074a7b05a5061de1c5591509f0e',
    'maskwall_lower_first_': 'd056d958de016bf19f2226faadee3c267cfcecabef5eeca99a65b8f889d88a7d',
    'maskwall_lower_last_': 'ad333c850d5c3a7d1075aac74a8bc6df1c1c9d9058ab7ca5d1ca663b4ba47998',
    'save_maskwall_width_': 'd8b22041140275528cae6d325b4a9b8970b14e058bc58b3335ee21426e31e724',
    'maskwall_is_cached_': 'e0157fafaa66a88e113be4874dc372bdd41115898519da5a4f01fb440339e3f1',
    'load_maskwall_picture_': 'a7535867b4434f99b0744b30bd12cd10237032fbe1621dc5d7677cbbfb35a266',
})
LEAF_CONTEXT_FIXUPS.update({
    'maskwall_dimensions_': {10: ('_globalpicnum', False, 0), 18: ('_tilesizx', False, 0), 26: ('_tilesizy', False, 0)},
    'maskwall_upper_first_': {24: ('_viewport_height', False, 0)},
    'maskwall_is_cached_': {3: ('_waloff', False, 0)},
    'load_maskwall_picture_': {6: ('loadtile_', True, 0)},
})
maskwallscan_entry_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 37, 4, 9, False, [1, 2], [2, 1], 0, '_globalpicnum'],
        [1, 45, 4, 9, False, [1, 2], [2, 2], 0, '_tilesizx'],
        [1, 53, 4, 9, False, [1, 2], [2, 3], 0, '_tilesizy'],
        [1, 140, 4, 9, False, [1, 2], [2, 4], 0, '_viewport_height'],
        [1, 277, 4, 9, False, [1, 2], [2, 5], 0, '_waloff'],
        [1, 297, 4, 9, True, [1, 2], [2, 6], 0, 'loadtile_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'maskwall_stage_inputs_',
    'maskwall_dimensions_',
    'maskwall_width_positive_',
    'maskwall_height_positive_',
    'maskwall_upper_first_',
    'maskwall_upper_last_',
    'maskwall_lower_first_',
    'maskwall_lower_last_',
    'save_maskwall_width_',
    'maskwall_is_cached_',
    'load_maskwall_picture_',
), maskwallscan_entry_records))

# Shared cache and index operations also occur at these masked-wall placements.
LEAVES['maskwallscan_lock_tile_index_'] = (0x6e7bf, 7)
LEAF_CODE_SLICES['maskwallscan_lock_tile_index_'] = ('touch_floor_picture_', 1, 8, 28)
LEAVES['maskwallscan_touch_tile_cache_'] = (0x6e7ca, 18)
LEAF_CODE_SLICES['maskwallscan_touch_tile_cache_'] = ('touch_floor_picture_', 8, 26, 28)
LEAVES['maskwallscan_mark_tile_used_'] = (0x6e7dc, 26)
LEAF_CODE_SLICES['maskwallscan_mark_tile_used_'] = ('mark_floor_picture_', 1, 27, 29)
LEAVES['maskwallscan_double_first_index_'] = (0x6e80a, 2)
LEAF_CODE_SLICES['maskwallscan_double_first_index_'] = ('scale_clip_index_', 0, 2, 3)
DATA_OFFSETS['_viewport_height'] = 0x286af4


LEAVES.update({
    'maskwallscan_check_planar_mode_': (0x6e865, 7),
    'maskwallscan_configure_planar_lanes_': (0x6e86e, 50),
    'maskwallscan_calculate_final_planar_lane_': (0x6e8a2, 24),
    'maskwallscan_linear_step_': (0x6e8c8, 5),
    'maskwallscan_configure_linear_lanes_': (0x6e8cd, 13),
    'maskwallscan_classify_texture_width_': (0x6e8da, 49),
    'maskwallscan_prepare_texture_column_mask_': (0x6e90d, 7),
    'maskwallscan_read_packed_texture_height_': (0x6e914, 21),
    'maskwallscan_read_actual_texture_height_': (0x6e929, 4),
    'maskwallscan_classify_texture_height_': (0x6e92d, 21),
    'maskwallscan_prepare_texture_row_shift_': (0x6e944, 25),
    'maskwallscan_configure_masked_rasterizer_': (0x6e95d, 28),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_check_planar_mode_': ('planar_columns_', 0, 7, 16),
    'maskwallscan_configure_planar_lanes_': ('setup_planar_columns_', 8, 58, 73),
    'maskwallscan_calculate_final_planar_lane_': ('setup_final_planar_lane_', 6, 30, 35),
    'maskwallscan_linear_step_': ('linear_column_step_', 0, 5, 6),
    'maskwallscan_configure_linear_lanes_': ('setup_linear_columns_', 6, 19, 24),
    'maskwallscan_classify_texture_width_': ('setup_texture_width_', 7, 56, 62),
    'maskwallscan_prepare_texture_column_mask_': ('setup_column_mask_', 7, 14, 20),
    'maskwallscan_read_packed_texture_height_': ('setup_texture_height_', 6, 27, 53),
    'maskwallscan_read_actual_texture_height_': ('read_texture_height_', 6, 10, 15),
    'maskwallscan_classify_texture_height_': ('setup_texture_height_', 27, 48, 53),
    'maskwallscan_prepare_texture_row_shift_': ('setup_texture_shift_', 6, 31, 36),
    'maskwallscan_configure_masked_rasterizer_': ('setup_masked_rasterizer_', 10, 38, 47),
})
LEAF_CONTEXT_SHA256.update({
    'planar_columns_': 'dabb0e258c3b206d8eb9c0eba3f8cbc9c960c8e1abe58217196808f4d3819f89',
    'linear_column_step_': '887c8e7a39a7d06135a4d55a0d03f440d4bf635b4497afcd4ae310c0dc79c448',
    'setup_linear_columns_': '921e66391ef0e4b47d6453977b2860ac4c8289e98e7d90c720c39245210ddd46',
    'setup_planar_columns_': '566fabcc26b83fd41aeef83909c5f84221cd9f4dcb573df3b420e3b1ca1f0978',
    'setup_final_planar_lane_': '58a9c0978544e7311a0cd7ac9555bcf3043819251d6279e7e9df4910f77183ff',
    'setup_texture_width_': 'd428dc50d88f4b9a64cc3fc0c534f7a4ad60f1e24948c8338119a156ab120218',
    'setup_column_mask_': '4a88e8298d94d787855dc8a86947f0cbbdfa92146cce113d8a1cecd84a00cf0c',
    'read_texture_height_': 'f3c9e781e776702e8ebd9b8878e7db75dcfe687b7dc14eabb499b6fd27c8327b',
    'setup_texture_height_': 'c3b0ceb579234cbcb556fb6194dabcbcb0389d52f905cf1df0b32baf0af27343',
    'setup_texture_shift_': '6948af4e20b5ae7ff9755879137442456e0f6719cf667b30d8f05d1921dfee5c',
    'setup_masked_rasterizer_': 'e372c4aa0745aedd5f686dad13a7bfa4efe4630f02da928429c244d9e0139d33',
})
LEAF_CONTEXT_FIXUPS.update({
    'planar_columns_': {2: ('_chainstat', False, 0)},
    'setup_planar_columns_': {9: ('_viewoffset', False, 0), 25: ('_pow2char', False, 0)},
    'setup_final_planar_lane_': {12: ('_viewoffset', False, 0), 22: ('_pow2char', False, 0)},
    'setup_texture_width_': {10: ('_globalpicnum', False, 0), 16: ('_picsiz', False, 0), 38: ('_pow2long', False, 0)},
    'setup_texture_height_': {9: ('_globalpicnum', False, 0), 15: ('_picsiz', False, 0), 30: ('_pow2long', False, 0)},
    'setup_texture_shift_': {9: ('_globalpicnum', False, 0), 15: ('_picsiz', False, 0)},
    'setup_masked_rasterizer_': {11: ('_globalpal', False, 0), 18: ('_palookup', False, 0), 29: ('_masked_y_shift', False, 0), 34: ('setupmvlineasm_', True, 0)},
})
maskwallscan_setup_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 2, 4, 9, False, [1, 2], [2, 1], 0, '_chainstat'],
        [1, 55, 4, 9, False, [1, 2], [2, 2], 0, '_viewoffset'],
        [1, 71, 4, 9, False, [1, 2], [2, 3], 0, '_pow2char'],
        [1, 131, 4, 9, False, [1, 2], [2, 2], 0, '_viewoffset'],
        [1, 141, 4, 9, False, [1, 2], [2, 3], 0, '_pow2char'],
        [1, 164, 4, 9, False, [1, 2], [2, 4], 0, '_globalpicnum'],
        [1, 170, 4, 9, False, [1, 2], [2, 5], 0, '_picsiz'],
        [1, 192, 4, 9, False, [1, 2], [2, 6], 0, '_pow2long'],
        [1, 260, 4, 9, False, [1, 2], [2, 4], 0, '_globalpicnum'],
        [1, 266, 4, 9, False, [1, 2], [2, 5], 0, '_picsiz'],
        [1, 281, 4, 9, False, [1, 2], [2, 6], 0, '_pow2long'],
        [1, 313, 4, 9, False, [1, 2], [2, 4], 0, '_globalpicnum'],
        [1, 319, 4, 9, False, [1, 2], [2, 5], 0, '_picsiz'],
        [1, 351, 4, 9, False, [1, 2], [2, 7], 0, '_globalpal'],
        [1, 358, 4, 9, False, [1, 2], [2, 8], 0, '_palookup'],
        [1, 369, 4, 9, False, [1, 2], [2, 9], 0, '_masked_y_shift'],
        [1, 374, 4, 9, True, [1, 2], [2, 10], 0, 'setupmvlineasm_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'planar_columns_',
    'linear_column_step_',
    'setup_linear_columns_',
    'setup_planar_columns_',
    'setup_final_planar_lane_',
    'setup_texture_width_',
    'setup_column_mask_',
    'read_texture_height_',
    'setup_texture_height_',
    'setup_texture_shift_',
    'setup_masked_rasterizer_',
), maskwallscan_setup_records))

DATA_OFFSETS['_masked_y_shift'] = 0x289146
FUNCTION_ADDRESSES['setupmvlineasm_'] = 0x742f0


LEAVES.update({
    'maskwallscan_seed_first_column_': (0x6e979, 12),
    'maskwallscan_compare_viewport_clip_rows_': (0x6e985, 26),
    'maskwallscan_test_last_column_': (0x6e9a1, 4),
    'maskwallscan_advance_clipped_column_': (0x6e9a7, 8),
    'maskwallscan_locate_planar_column_': (0x6e9ba, 19),
    'maskwallscan_publish_column_destination_': (0x6e9cd, 6),
    'maskwallscan_locate_linear_column_': (0x6e9d8, 18),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_seed_first_column_': ('trim_wall_start_column_scan_', 7, 19, 25),
    'maskwallscan_compare_viewport_clip_rows_': ('trim_wall_column_is_open_', 7, 33, 47),
    'maskwallscan_test_last_column_': ('trim_wall_passed_last_column_', 6, 10, 23),
    'maskwallscan_advance_clipped_column_': ('trim_wall_advance_column_', 6, 14, 19),
    'maskwallscan_locate_planar_column_': ('trim_wall_locate_planar_column_', 7, 26, 34),
    'maskwallscan_publish_column_destination_': ('trim_wall_store_column_destination_', 6, 12, 17),
    'maskwallscan_locate_linear_column_': ('trim_wall_locate_linear_column_', 8, 26, 33),
})
LEAF_CONTEXT_SHA256.update({
    'trim_wall_start_column_scan_': '10daf7fe1675e967754c1a64ad0ce072f75640eec98fafcc06de3829c12ddc61',
    'trim_wall_column_is_open_': '4e328bb8b70f3bd7041d9c74a649278a8ee1c2e1ae17295bc47eb50e1a94ddf9',
    'trim_wall_passed_last_column_': '07e2719847fc34451f1bb913787720af7b96fbffe62cf5c5cdd32b7e5c45e8c0',
    'trim_wall_advance_column_': '8e420a77fe3a1ff59bf2fe931cfe0bd32e13cbf19376bb2125fdfd167254d4b5',
    'trim_wall_locate_planar_column_': '3c9f497f7f7648f4ec20e5118366b29fed2bee4d9c29077b941fba9cb9d7119d',
    'trim_wall_locate_linear_column_': 'e03b98c183c32bccd9b8b624afee7e0feb06e862909696479e3dd95aa40a4c72',
    'trim_wall_store_column_destination_': '6a1d1fc4d0419bb18961a67456295406b959a281490b5db9b45844cd1679a2be',
})
LEAF_CONTEXT_FIXUPS.update({
    'trim_wall_column_is_open_': {13: ('_windowx1', False, 0), 21: ('_startumost', False, 0), 29: ('_startdmost', False, 0)},
    'trim_wall_locate_planar_column_': {13: ('_viewoffset', False, 0), 19: ('_chainplace', False, 0)},
    'trim_wall_locate_linear_column_': {14: ('_frameplace', False, 0), 20: ('_viewoffset', False, 0)},
})
maskwallscan_trim_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 38, 4, 9, False, [1, 2], [2, 1], 0, '_windowx1'],
        [1, 46, 4, 9, False, [1, 2], [2, 2], 0, '_startumost'],
        [1, 54, 4, 9, False, [1, 2], [2, 3], 0, '_startdmost'],
        [1, 127, 4, 9, False, [1, 2], [2, 4], 0, '_viewoffset'],
        [1, 133, 4, 9, False, [1, 2], [2, 5], 0, '_chainplace'],
        [1, 162, 4, 9, False, [1, 2], [2, 6], 0, '_frameplace'],
        [1, 168, 4, 9, False, [1, 2], [2, 4], 0, '_viewoffset'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'trim_wall_start_column_scan_',
    'trim_wall_column_is_open_',
    'trim_wall_passed_last_column_',
    'trim_wall_advance_column_',
    'trim_wall_locate_planar_column_',
    'trim_wall_locate_linear_column_',
    'trim_wall_store_column_destination_',
), maskwallscan_trim_records))

# The same planar-mode check selects the framebuffer address.
LEAVES['maskwallscan_check_planar_destination_'] = (0x6e9b1, 7)
LEAF_CODE_SLICES['maskwallscan_check_planar_destination_'] = ('planar_columns_', 0, 7, 16)


LEAVES.update({
    'maskwallscan_compare_upper_clip_': (0x6e9ec, 41),
    'maskwallscan_choose_sprite_top_': (0x6ea17, 2),
    'maskwallscan_stage_lower_clip_': (0x6ea19, 27),
    'maskwallscan_read_lower_rows_': (0x6ea34, 4),
    'maskwallscan_compare_lower_clip_': (0x6ea38, 17),
    'maskwallscan_choose_viewport_bottom_': (0x6ea4b, 2),
    'maskwallscan_compare_column_bounds_': (0x6ea4d, 9),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_compare_upper_clip_': ('compare_upper_clip_', 9, 50, 66),
    'maskwallscan_choose_sprite_top_': ('select_clamped_bound_', 0, 2, 3),
    'maskwallscan_stage_lower_clip_': ('compare_lower_clip_', 9, 36, 69),
    'maskwallscan_read_lower_rows_': ('read_lower_rows_', 6, 10, 15),
    'maskwallscan_compare_lower_clip_': ('compare_lower_clip_', 36, 53, 69),
    'maskwallscan_choose_viewport_bottom_': ('select_clamped_bound_', 0, 2, 3),
    'maskwallscan_compare_column_bounds_': ('compare_column_bounds_', 7, 16, 30),
})
LEAF_CONTEXT_SHA256.update({
    'compare_upper_clip_': '02e37b0d4acb0644f97ecf3e59610042f54dc1b5671e506d26716efcb3cdf76d',
    'select_clamped_bound_': '9dbdd75a2520874388427ea903f2a414435e178f0eb872d390d8b5369b840f91',
    'read_lower_rows_': '6e7a9f313970856a562537b7e1a13ae8d72a0f889dda06299b34fd83c3d20a4e',
    'compare_lower_clip_': '3adfad9a3099b55f8d741de0c9caf749ba91abecc146cf4460957a087cf6cfee',
    'compare_column_bounds_': '27a29643ce8944efc39372e90c22ca62dc7548e30f2a437afd058711067f111c',
})
LEAF_CONTEXT_FIXUPS.update({
    'compare_upper_clip_': {11: ('_windowx1', False, 0), 27: ('_windowy1', False, 0), 37: ('_startumost', False, 0)},
    'compare_lower_clip_': {11: ('_windowx1', False, 0), 28: ('_startdmost', False, 0), 40: ('_windowy1', False, 0)},
})
maskwallscan_column_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 11, 4, 9, False, [1, 2], [2, 1], 0, '_windowx1'],
        [1, 27, 4, 9, False, [1, 2], [2, 2], 0, '_windowy1'],
        [1, 37, 4, 9, False, [1, 2], [2, 3], 0, '_startumost'],
        [1, 95, 4, 9, False, [1, 2], [2, 1], 0, '_windowx1'],
        [1, 112, 4, 9, False, [1, 2], [2, 4], 0, '_startdmost'],
        [1, 124, 4, 9, False, [1, 2], [2, 2], 0, '_windowy1'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'compare_upper_clip_',
    'select_clamped_bound_',
    'read_lower_rows_',
    'compare_lower_clip_',
    'compare_column_bounds_',
), maskwallscan_column_clip_records))



LEAVES.update({
    'maskwallscan_read_depth_and_shade_': (0x6ea5c, 26),
    'maskwallscan_shade_palette_': (0x6ea7c, 7),
    'maskwallscan_column_texture_inputs_': (0x6ea83, 42),
    'maskwallscan_test_texture_mask_': (0x6eaaf, 5),
    'maskwallscan_sign_extend_texture_column_': (0x6eab6, 5),
    'maskwallscan_publish_column_remainder_': (0x6eabd, 6),
    'maskwallscan_wrap_column_mask_': (0x6eac5, 4),
    'maskwallscan_publish_wrapped_column_': (0x6eac9, 6),
    'maskwallscan_test_texture_row_shift_': (0x6eacf, 5),
    'maskwallscan_multiply_texture_offset_': (0x6ead6, 17),
    'maskwallscan_read_row_shift_count_': (0x6eae9, 4),
    'maskwallscan_shift_texture_offset_': (0x6eaed, 6),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_read_depth_and_shade_': ('maskwall_read_depth_', 9, 35, 43),
    'maskwallscan_shade_palette_': ('maskwall_shade_palette_', 1, 8, 10),
    'maskwallscan_column_texture_inputs_': ('maskwall_column_texture_', 10, 52, 69),
    'maskwallscan_test_texture_mask_': ('maskwall_column_uses_mask_', 6, 11, 24),
    'maskwallscan_sign_extend_texture_column_': ('maskwall_texture_dividend_high_', 0, 5, 6),
    'maskwallscan_publish_column_remainder_': ('maskwall_publish_column_remainder_', 0, 6, 7),
    'maskwallscan_wrap_column_mask_': ('maskwall_wrap_column_', 0, 4, 5),
    'maskwallscan_publish_wrapped_column_': ('maskwall_publish_wrapped_column_', 0, 6, 7),
    'maskwallscan_test_texture_row_shift_': ('maskwall_row_uses_shift_', 6, 11, 13),
    'maskwallscan_multiply_texture_offset_': ('maskwall_scale_texture_column_', 7, 24, 30),
    'maskwallscan_read_row_shift_count_': ('maskwall_shift_texture_column_', 7, 11, 25),
    'maskwallscan_shift_texture_offset_': ('maskwall_shift_texture_column_', 17, 23, 25),
})
LEAF_CONTEXT_SHA256.update({
    'maskwall_read_depth_': '68df4841b860d1b99883ab3a480c98b4a5e24bcecf1c3727c8b5bc64088674c4',
    'maskwall_shade_palette_': '080578e50cc7484e803ce91ce4ac1ee5fcacc9c27a501d4378b19b3ad67e3cd2',
    'maskwall_column_texture_': 'cd68eee4489e5a5a4a44eae0e1ffe8cbac5f8e335e64442f70fcdaed25a0758d',
    'maskwall_column_uses_mask_': '5a585b472c42b74d2cec3fb6882a632cc1e13cbfe350db499e133ad87979835d',
    'maskwall_texture_dividend_high_': 'c3d3c0a204d5ccb11abbb0be9b81e9dcf11e19a4178d3aa4f5a6db391d3622a1',
    'maskwall_publish_column_remainder_': '3e063c84bb02a05d728033f0880ef02855ad5566717cbc8bcc05f32418ecaced',
    'maskwall_wrap_column_': '4d7a3e59885abe5b1e8cf2048fc3ee530d831a1d250e1618762eab8e2e0ad927',
    'maskwall_publish_wrapped_column_': '9cbc46d7394dc0ee5606c42e86ab0a0edb6901c0d8ebc24f23d8223ba921f841',
    'maskwall_row_uses_shift_': 'feb6368d79f3e92c53184161e76d916b0b71c041f6803cafc63f5a7c9bb396ae',
    'maskwall_scale_texture_column_': 'cfbaec01bcac533b0a946e2a2cd77393ad978143e66aad5e0440087e96483c62',
    'maskwall_shift_texture_column_': '185c13005384611cb58c67eb281c67cca4bb64b7276c981d42da7743bc766ac3',
})
LEAF_CONTEXT_FIXUPS.update({
    'maskwall_read_depth_': {22: ('_globvis', False, 0), 31: ('_globalshade', False, 0)},
    'maskwall_shade_palette_': {4: ('getpalookup_', True, 0)},
    'maskwall_column_texture_': {27: ('_raster_palette', False, 0), 33: ('_globalxpanning', False, 0), 46: ('_raster_texture_offset', False, 0)},
    'maskwall_publish_column_remainder_': {2: ('_raster_texture_offset', False, 0)},
    'maskwall_publish_wrapped_column_': {2: ('_raster_texture_offset', False, 0)},
    'maskwall_scale_texture_column_': {12: ('_raster_texture_offset', False, 0), 20: ('_raster_texture_offset', False, 0)},
    'maskwall_shift_texture_column_': {19: ('_raster_texture_offset', False, 0)},
})
maskwallscan_column_material_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 22, 4, 9, False, [1, 2], [2, 1], 0, '_globvis'],
        [1, 31, 4, 9, False, [1, 2], [2, 2], 0, '_globalshade'],
        [1, 47, 4, 9, True, [1, 2], [2, 3], 0, 'getpalookup_'],
        [1, 80, 4, 9, False, [1, 2], [2, 4], 0, '_raster_palette'],
        [1, 86, 4, 9, False, [1, 2], [2, 5], 0, '_globalxpanning'],
        [1, 99, 4, 9, False, [1, 2], [2, 6], 0, '_raster_texture_offset'],
        [1, 154, 4, 9, False, [1, 2], [2, 6], 0, '_raster_texture_offset'],
        [1, 166, 4, 9, False, [1, 2], [2, 6], 0, '_raster_texture_offset'],
        [1, 196, 4, 9, False, [1, 2], [2, 6], 0, '_raster_texture_offset'],
        [1, 204, 4, 9, False, [1, 2], [2, 6], 0, '_raster_texture_offset'],
        [1, 233, 4, 9, False, [1, 2], [2, 6], 0, '_raster_texture_offset'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'maskwall_read_depth_',
    'maskwall_shade_palette_',
    'maskwall_column_texture_',
    'maskwall_column_uses_mask_',
    'maskwall_texture_dividend_high_',
    'maskwall_publish_column_remainder_',
    'maskwall_wrap_column_',
    'maskwall_publish_wrapped_column_',
    'maskwall_row_uses_shift_',
    'maskwall_scale_texture_column_',
    'maskwall_shift_texture_column_',
), maskwallscan_column_material_records))

DATA_OFFSETS.update({'_raster_palette': 0x199010, '_raster_texture_offset': 0x199040})


LEAVES.update({
    'maskwallscan_read_raster_column_': (0x6eaf3, 4),
    'maskwallscan_read_depth_table_': (0x6eaf7, 4),
    'maskwallscan_record_vstep_': (0x6eafb, 27),
    'maskwallscan_record_start_texel_': (0x6eb16, 49),
    'maskwallscan_read_first_raster_row_': (0x6eb47, 3),
    'maskwallscan_read_texture_base_': (0x6eb4a, 7),
    'maskwallscan_draw_single_column_': (0x6eb51, 36),
    'maskwallscan_advance_single_column_': (0x6eb75, 23),
    'maskwallscan_test_single_scan_done_': (0x6eb8c, 8),
    'maskwallscan_test_single_scan_unaligned_': (0x6eb9a, 5),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_read_raster_column_': ('maskwall_read_raster_column_', 6, 10, 15),
    'maskwallscan_read_depth_table_': ('maskwall_read_column_depth_table_', 6, 10, 15),
    'maskwallscan_record_vstep_': ('maskwall_record_vstep_', 2, 29, 32),
    'maskwallscan_record_start_texel_': ('maskwall_record_start_texel_', 9, 58, 66),
    'maskwallscan_read_first_raster_row_': ('maskwall_read_first_raster_row_', 6, 9, 14),
    'maskwallscan_read_texture_base_': ('maskwall_read_texture_base_', 0, 7, 8),
    'maskwallscan_draw_single_column_': ('maskwall_draw_single_column_', 5, 41, 47),
    'maskwallscan_advance_single_column_': ('maskwall_advance_single_column_', 7, 30, 36),
    'maskwallscan_test_single_scan_done_': ('maskwall_single_scan_done_', 6, 14, 27),
    'maskwallscan_test_single_scan_unaligned_': ('maskwall_single_scan_unaligned_', 6, 11, 16),
})
LEAF_CONTEXT_SHA256.update({
    'maskwall_read_column_depth_table_': '65c6ec82538aca4747a574e54893d9eb8fd4d2981d3c72fc19f51cccf0f75f99',
    'maskwall_record_vstep_': '696a7c188399fd6c25bebd00e37733769d7496d9c6faa50ded51b9af1793dfe1',
    'maskwall_read_raster_column_': '46ec7a3a86e16eb1f2350c83ddbd137faf46b5368e701f9ba6e4efa52eeee4f4',
    'maskwall_record_start_texel_': '4019f9a44395cb82e9a837f092b5fe4785ad6b844a0f0113f4585ed1eb943f9f',
    'maskwall_read_texture_base_': '4db7d111156a5130f59707a6bf4a9321832d463a69ff24711e57181be55e2e04',
    'maskwall_read_first_raster_row_': '50c0797d81f3e5c5ec32c10ae987487531e5c41d550b13521ee276a7673ade19',
    'maskwall_draw_single_column_': '20fe23cb557172a917a3a51c8037c90611d34a31a5b157e9297fbd1ba95ac9ed',
    'maskwall_advance_single_column_': 'bdaf087c4c5bffe847ea5b1049a9f0200d16c2d2f6596a95a669ccb0184795c5',
    'maskwall_single_scan_done_': '2b691faeb698d082292506f98eee121f4a3fed317ab2c38de1493222d19ef02d',
    'maskwall_single_scan_unaligned_': '1bd266d806627181e1d9976a192053dbd5cd38360729293d4717128001ccdfe2',
})
LEAF_CONTEXT_FIXUPS.update({
    'maskwall_record_vstep_': {9: ('_globalyscale', False, 0), 20: ('_globalhoriz', False, 0), 25: ('_raster_increment', False, 0)},
    'maskwall_record_start_texel_': {16: ('_raster_increment', False, 0), 30: ('_globalzd', False, 0), 36: ('_raster_palette', False, 0), 49: ('_globalpicnum', False, 0), 54: ('_raster_position', False, 0)},
    'maskwall_read_texture_base_': {3: ('_waloff', False, 0)},
    'maskwall_draw_single_column_': {7: ('_raster_position', False, 0), 14: ('_row_offset', False, 0), 21: ('_raster_increment', False, 0), 29: ('_raster_texture_offset', False, 0), 37: ('mvlineasm1_', True, 0)},
})
maskwallscan_column_raster_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 24, 4, 9, False, [1, 2], [2, 1], 0, '_globalyscale'],
        [1, 35, 4, 9, False, [1, 2], [2, 2], 0, '_globalhoriz'],
        [1, 40, 4, 9, False, [1, 2], [2, 3], 0, '_raster_increment'],
        [1, 78, 4, 9, False, [1, 2], [2, 3], 0, '_raster_increment'],
        [1, 92, 4, 9, False, [1, 2], [2, 4], 0, '_globalzd'],
        [1, 98, 4, 9, False, [1, 2], [2, 5], 0, '_raster_palette'],
        [1, 111, 4, 9, False, [1, 2], [2, 6], 0, '_globalpicnum'],
        [1, 116, 4, 9, False, [1, 2], [2, 7], 0, '_raster_position'],
        [1, 131, 4, 9, False, [1, 2], [2, 8], 0, '_waloff'],
        [1, 157, 4, 9, False, [1, 2], [2, 7], 0, '_raster_position'],
        [1, 164, 4, 9, False, [1, 2], [2, 9], 0, '_row_offset'],
        [1, 171, 4, 9, False, [1, 2], [2, 3], 0, '_raster_increment'],
        [1, 179, 4, 9, False, [1, 2], [2, 10], 0, '_raster_texture_offset'],
        [1, 187, 4, 9, True, [1, 2], [2, 11], 0, 'mvlineasm1_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'maskwall_read_column_depth_table_',
    'maskwall_record_vstep_',
    'maskwall_read_raster_column_',
    'maskwall_record_start_texel_',
    'maskwall_read_texture_base_',
    'maskwall_read_first_raster_row_',
    'maskwall_draw_single_column_',
    'maskwall_advance_single_column_',
    'maskwall_single_scan_done_',
    'maskwall_single_scan_unaligned_',
), maskwallscan_column_raster_records))

DATA_OFFSETS.update({'_raster_increment': 0x199020, '_raster_position': 0x199030, '_row_offset': 0x286bb0})
FUNCTION_ADDRESSES['mvlineasm1_'] = 0x74370


LEAVES.update({
    'maskwallscan_clear_group_mask_': (0x6ebaa, 2),
    'maskwallscan_prepare_group_lanes_': (0x6ebac, 9),
    'maskwallscan_group_last_x_': (0x6ebb5, 3),
    'maskwallscan_read_group_viewport_top_': (0x6ebbd, 15),
    'maskwallscan_group_relative_viewport_top_': (0x6ebcc, 11),
    'maskwallscan_compare_group_upper_rows_': (0x6ebd7, 10),
    'maskwallscan_select_group_viewport_top_': (0x6ebe3, 2),
    'maskwallscan_save_group_top_': (0x6ebe5, 3),
    'maskwallscan_read_group_viewport_bottom_': (0x6ebe8, 19),
    'maskwallscan_group_relative_viewport_bottom_': (0x6ebfb, 13),
    'maskwallscan_compare_group_lower_rows_': (0x6ec08, 5),
    'maskwallscan_select_group_sprite_bottom_': (0x6ec0f, 2),
    'maskwallscan_group_bottom_inclusive_': (0x6ec11, 1),
    'maskwallscan_publish_group_bottom_': (0x6ec12, 9),
    'maskwallscan_mark_group_lane_invisible_': (0x6ec1d, 16),
    'maskwallscan_read_group_step_': (0x6ecd8, 4),
    'maskwallscan_group_decrement_lane_': (0x6ecdc, 1),
    'maskwallscan_advance_group_column_': (0x6ecdd, 2),
    'maskwallscan_more_group_lanes_': (0x6ecdf, 2),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_clear_group_mask_': ('clear_group_mask_', 0, 2, 3),
    'maskwallscan_prepare_group_lanes_': ('prepare_group_lanes_', 7, 16, 22),
    'maskwallscan_group_last_x_': ('group_last_x_', 0, 3, 4),
    'maskwallscan_read_group_viewport_top_': ('read_group_viewport_top_', 1, 16, 18),
    'maskwallscan_group_relative_viewport_top_': ('group_relative_viewport_top_', 8, 19, 26),
    'maskwallscan_compare_group_upper_rows_': ('compare_group_upper_rows_', 0, 10, 15),
    'maskwallscan_select_group_viewport_top_': ('select_group_viewport_top_', 0, 2, 3),
    'maskwallscan_save_group_top_': ('save_group_top_', 6, 9, 14),
    'maskwallscan_read_group_viewport_bottom_': ('read_group_viewport_bottom_', 8, 27, 34),
    'maskwallscan_group_relative_viewport_bottom_': ('group_relative_viewport_bottom_', 2, 15, 18),
    'maskwallscan_compare_group_lower_rows_': ('compare_group_lower_rows_', 0, 5, 14),
    'maskwallscan_select_group_sprite_bottom_': ('select_group_sprite_bottom_', 0, 2, 3),
    'maskwallscan_group_bottom_inclusive_': ('group_bottom_inclusive_', 0, 1, 2),
    'maskwallscan_publish_group_bottom_': ('publish_group_bottom_', 7, 16, 30),
    'maskwallscan_mark_group_lane_invisible_': ('mark_group_lane_invisible_', 7, 23, 25),
    'maskwallscan_read_group_step_': ('advance_group_column_', 7, 11, 19),
    'maskwallscan_group_decrement_lane_': ('group_decrement_lane_', 0, 1, 2),
    'maskwallscan_advance_group_column_': ('advance_group_column_', 11, 13, 19),
    'maskwallscan_more_group_lanes_': ('more_group_lanes_', 0, 2, 4),
})
LEAF_CONTEXT_SHA256.update({
    'clear_group_mask_': '33baa9577038a5c7be47baf145e68c3ffbd202f463a755379800ff5f662f1fa7',
    'prepare_group_lanes_': '70308ff2355367944643762307519a35a5681bd4ba1dc127b67c10db8b999b09',
    'group_last_x_': '9d6c2dbc2cafb1a0cee87c177072b750cf9eb05b8a3479f6f9901d44068b2a28',
    'read_group_viewport_top_': '61242ddea076979d69a03c6e2cfb414b78f070e3c074124ed64ea165b77608fd',
    'group_relative_viewport_top_': 'c0d163e2b649c174bc2e5d162379afcde0ab6a637026e45d975058a8159f263f',
    'compare_group_upper_rows_': '883b86934d2622ad56a660b7d6f4452e2a013e76242d1585b36d5277bcc0b8ff',
    'select_group_viewport_top_': 'b056ca5ed9c914d6460e03fd092a3105dd69c46b2417859ae6ca28b80de67d32',
    'save_group_top_': 'cf3a7b0d859857033c3132ed280e2ca04b3071cc66af525b3da4a4a98d229a49',
    'read_group_viewport_bottom_': 'b3db4974fced0ac55111c48571b29cd34b0da365f888ff71b3ff1c19eb248dd0',
    'group_relative_viewport_bottom_': '351d55cf80db85c7cf2774552dfd4aae48ac792c53af9f024140eb7192a9f0ab',
    'compare_group_lower_rows_': 'b0ba6babebe8d34763ba715066634d8acec5bfaf8a4cc2efe2b0eda11036f44e',
    'select_group_sprite_bottom_': '359e6298f21bf83748fc2ee332826794426d7ec0dc9005e4e437248c07bc7c66',
    'group_bottom_inclusive_': 'f738d94e6736c8afae565537c2a9d07824945b680d6c31b30c77feac83b78da3',
    'publish_group_bottom_': '1fa4d0c171fa0661034c3b254d79311f487f0b89e3ca8ac3f37457657943ad54',
    'mark_group_lane_invisible_': '886b1b06db69aba470dedd7c48c423306a8823474684ec097593a6eea490842e',
    'group_decrement_lane_': '27734124079121cebdc1987ba1e20ae2b1dc40dade10ee98160c6dbfcc6771a3',
    'advance_group_column_': '5c4a0456b60bab9a12e7a87fcb59302e80fb72820dcdd071392aeb410a0cd49d',
    'more_group_lanes_': '1121d5dcd5f94e2e3e8a43958a3053053ab648263f62dae9a682aab5c76e3664',
})
LEAF_CONTEXT_FIXUPS.update({
    'read_group_viewport_top_': {2: ('_windowx1', False, 0), 12: ('_startumost', False, 0)},
    'group_relative_viewport_top_': {9: ('_windowy1', False, 0)},
    'read_group_viewport_bottom_': {9: ('_windowx1', False, 0), 23: ('_startdmost', False, 0)},
    'group_relative_viewport_bottom_': {7: ('_windowy1', False, 0)},
    'mark_group_lane_invisible_': {13: ('_pow2char', False, 0)},
})
maskwallscan_group_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 31, 4, 9, False, [1, 2], [2, 1], 0, '_windowx1'],
        [1, 41, 4, 9, False, [1, 2], [2, 2], 0, '_startumost'],
        [1, 56, 4, 9, False, [1, 2], [2, 3], 0, '_windowy1'],
        [1, 114, 4, 9, False, [1, 2], [2, 1], 0, '_windowx1'],
        [1, 128, 4, 9, False, [1, 2], [2, 4], 0, '_startdmost'],
        [1, 146, 4, 9, False, [1, 2], [2, 3], 0, '_windowy1'],
        [1, 219, 4, 9, False, [1, 2], [2, 5], 0, '_pow2char'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'clear_group_mask_',
    'prepare_group_lanes_',
    'group_last_x_',
    'read_group_viewport_top_',
    'group_relative_viewport_top_',
    'compare_group_upper_rows_',
    'select_group_viewport_top_',
    'save_group_top_',
    'read_group_viewport_bottom_',
    'group_relative_viewport_bottom_',
    'compare_group_lower_rows_',
    'select_group_sprite_bottom_',
    'group_bottom_inclusive_',
    'publish_group_bottom_',
    'mark_group_lane_invisible_',
    'group_decrement_lane_',
    'advance_group_column_',
    'more_group_lanes_',
), maskwallscan_group_clip_records))

LEAVES.update({
    'maskwallscan_take_group_texture_column_': (0x6ec32, 2),
    'maskwallscan_read_group_texture_table_': (0x6ec34, 4),
    'maskwallscan_scale_group_texture_column_index_': (0x6ec38, 3),
    'maskwallscan_index_group_texture_table_': (0x6ec3b, 2),
    'maskwallscan_read_group_texture_column_': (0x6ec3d, 9),
    'maskwallscan_pan_group_texture_column_': (0x6ec46, 6),
    'maskwallscan_group_column_within_width_': (0x6ec4c, 2),
    'maskwallscan_prepare_group_texture_division_': (0x6ec57, 11),
    'maskwallscan_group_texture_remainder_': (0x6ec64, 2),
    'maskwallscan_mask_group_texture_column_': (0x6ec68, 2),
    'maskwallscan_multiply_group_texture_offset_': (0x6ec71, 5),
    'maskwallscan_read_group_texture_shift_': (0x6ec78, 4),
    'maskwallscan_shift_group_texture_offset_': (0x6ec7c, 2),
    'maskwallscan_group_texture_base_': (0x6ec7e, 16),
    'maskwallscan_save_group_texture_pointer_': (0x6ec8e, 7),
    'maskwallscan_take_group_depth_column_': (0x6ec95, 2),
    'maskwallscan_read_group_depth_table_': (0x6ec97, 4),
    'maskwallscan_scale_group_depth_column_index_': (0x6ec9b, 3),
    'maskwallscan_index_group_depth_table_': (0x6ec9e, 2),
    'maskwallscan_read_group_depth_': (0x6eca0, 9),
    'maskwallscan_scale_group_depth_': (0x6eca9, 3),
    'maskwallscan_save_group_vertical_step_': (0x6ecac, 13),
    'maskwallscan_group_vertical_origin_': (0x6ecb9, 5),
    'maskwallscan_scale_group_vertical_origin_': (0x6ecbe, 11),
    'maskwallscan_offset_group_vertical_origin_': (0x6ecc9, 8),
    'maskwallscan_save_group_vertical_origin_': (0x6ecd1, 7),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_take_group_texture_column_': ('take_group_column_', 0, 2, 3),
    'maskwallscan_read_group_texture_table_': ('read_group_texture_table_', 7, 11, 17),
    'maskwallscan_scale_group_texture_column_index_': ('scale_group_column_index_', 0, 3, 4),
    'maskwallscan_index_group_texture_table_': ('index_group_texture_table_', 0, 2, 3),
    'maskwallscan_read_group_texture_column_': ('read_group_texture_column_', 1, 10, 12),
    'maskwallscan_pan_group_texture_column_': ('pan_group_texture_column_', 7, 13, 19),
    'maskwallscan_group_column_within_width_': ('group_column_within_width_', 0, 2, 11),
    'maskwallscan_prepare_group_texture_division_': ('prepare_group_texture_division_', 8, 19, 26),
    'maskwallscan_group_texture_remainder_': ('group_texture_remainder_', 0, 2, 3),
    'maskwallscan_mask_group_texture_column_': ('mask_group_texture_column_', 0, 2, 3),
    'maskwallscan_multiply_group_texture_offset_': ('multiply_group_texture_offset_', 6, 11, 16),
    'maskwallscan_read_group_texture_shift_': ('shift_group_texture_offset_', 7, 11, 21),
    'maskwallscan_shift_group_texture_offset_': ('shift_group_texture_offset_', 17, 19, 21),
    'maskwallscan_group_texture_base_': ('group_texture_base_', 2, 18, 21),
    'maskwallscan_save_group_texture_pointer_': ('save_group_texture_pointer_', 0, 7, 8),
    'maskwallscan_take_group_depth_column_': ('take_group_column_', 0, 2, 3),
    'maskwallscan_read_group_depth_table_': ('read_group_depth_table_', 7, 11, 17),
    'maskwallscan_scale_group_depth_column_index_': ('scale_group_column_index_', 0, 3, 4),
    'maskwallscan_index_group_depth_table_': ('index_group_depth_table_', 0, 2, 3),
    'maskwallscan_read_group_depth_': ('read_group_depth_', 1, 10, 12),
    'maskwallscan_scale_group_depth_': ('scale_group_depth_', 0, 3, 4),
    'maskwallscan_save_group_vertical_step_': ('save_group_vertical_step_', 1, 14, 16),
    'maskwallscan_group_vertical_origin_': ('group_vertical_origin_', 6, 11, 16),
    'maskwallscan_scale_group_vertical_origin_': ('scale_group_vertical_origin_', 1, 12, 14),
    'maskwallscan_offset_group_vertical_origin_': ('offset_group_vertical_origin_', 1, 9, 11),
    'maskwallscan_save_group_vertical_origin_': ('save_group_vertical_origin_', 0, 7, 8),
})
LEAF_CONTEXT_SHA256.update({
    'take_group_column_': 'e2a927b1e89a3e406c556d19f67ac6196185cb98b5e94d67b68c4d93a14c0226',
    'read_group_texture_table_': 'bf16c9b1e108576b38116e4b7e0a910f3ea7ff6ddbf48be8b4b34b616b7e8f73',
    'scale_group_column_index_': 'fc454e18e75a997fd39e746e55dbcc2742e80d2d0c0951ea22de164994da796f',
    'index_group_texture_table_': 'ec053fb6b4163b00bc698b647429bdbe462402af1d215e6841680754cd4ca861',
    'read_group_texture_column_': '90f6a6a46260d14a86ae25e8bc3cb0e93d94931746fb935587e976e1881c01fb',
    'pan_group_texture_column_': '9e39662814eaffeec8ddbbcfe41aee56a6dbe7154c61bc8bc66516c5a7d9b688',
    'group_column_within_width_': '15b19fd761c6d5caffbe93ef70bc5b18f3da14984eb4a1db56ae77c72d39e3f0',
    'prepare_group_texture_division_': '0b5667c5573e762453ac0c846c57e0c1b94ddb6cc59fc4da210d5391496865ed',
    'group_texture_remainder_': 'c89c41f9fabf4aab80a146a5267f6b9ffcf0ed61fc996391e7c54a601d48dd63',
    'mask_group_texture_column_': '8cdad56fb2be6255f9fa0ce808ac4ada562359d71533cda81645741ce49ae988',
    'multiply_group_texture_offset_': '80d3b5104a2e792b9df390b7b36fcb6085fbc9e2a58f19ab9869cb9a23dde879',
    'shift_group_texture_offset_': '5725d7def9b5c987a33fbc04af83894a65d6b42960aa1fa155fde34ee0df8180',
    'group_texture_base_': 'a18be81ff5a2c33b5cb48a9e0469b50d151907fe5e8b1bd20f81eb9a0a08f2e9',
    'save_group_texture_pointer_': '7be2ebc262ef7fcae9b1af3f616d8945711e6e7c4c978dec138ceb5f83ccd429',
    'read_group_depth_table_': '1093e8e812e9de4b98788f35a0573c6acb8f26cb5180ebecc574e32bf61afa41',
    'index_group_depth_table_': '465a60ff8a93507394b2225655373fa76fba347474ab8582e963eec2df7bfb04',
    'read_group_depth_': '70aa3152387aafc8aedcb26b2160689b9613575f590527b814469b378308332c',
    'scale_group_depth_': '9cb1ccaaabb6a548d9d9da84d528ab14acd370ffa3163eb533c4c3e18d71dde1',
    'save_group_vertical_step_': '9bbf14ec71cacac57244d7c6f66cb4101f2706c6d6d57b4756004ecbdb469217',
    'group_vertical_origin_': 'a09ff09e97390105e0d796d89d58e1b77928818f6a409539d546db0db5242b22',
    'scale_group_vertical_origin_': 'aeee8ede6bcfd99c52e1713ee5740e384b0d69ad740147f837276482cdb3999a',
    'offset_group_vertical_origin_': '02233b7dd77cf71bc74b413afa01718213b1f2f8fd22d810362d1f28d1a5ed8c',
    'save_group_vertical_origin_': '7be2ebc262ef7fcae9b1af3f616d8945711e6e7c4c978dec138ceb5f83ccd429',
})
LEAF_CONTEXT_FIXUPS.update({
    'read_group_texture_column_': {3: ('_globalxpanning', False, 0)},
    'group_texture_base_': {5: ('_globalpicnum', False, 0), 12: ('_waloff', False, 0)},
    'save_group_texture_pointer_': {3: ('_raster_group_texture_offsets', False, 0)},
    'read_group_depth_': {3: ('_globalyscale', False, 0)},
    'save_group_vertical_step_': {3: ('_globalhoriz', False, 0), 10: ('_raster_group_increments', False, 0)},
    'scale_group_vertical_origin_': {4: ('_raster_group_increments', False, 0)},
    'offset_group_vertical_origin_': {3: ('_globalzd', False, 0)},
    'save_group_vertical_origin_': {3: ('_raster_group_positions', False, 0)},
})
maskwallscan_group_texture_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 30, 4, 9, False, [1, 2], [2, 1], 0, '_globalxpanning'],
        [1, 143, 4, 9, False, [1, 2], [2, 2], 0, '_globalpicnum'],
        [1, 150, 4, 9, False, [1, 2], [2, 3], 0, '_waloff'],
        [1, 162, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_texture_offsets'],
        [1, 190, 4, 9, False, [1, 2], [2, 5], 0, '_globalyscale'],
        [1, 206, 4, 9, False, [1, 2], [2, 6], 0, '_globalhoriz'],
        [1, 213, 4, 9, False, [1, 2], [2, 7], 0, '_raster_group_increments'],
        [1, 239, 4, 9, False, [1, 2], [2, 7], 0, '_raster_group_increments'],
        [1, 252, 4, 9, False, [1, 2], [2, 8], 0, '_globalzd'],
        [1, 263, 4, 9, False, [1, 2], [2, 9], 0, '_raster_group_positions'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'take_group_column_',
    'read_group_texture_table_',
    'scale_group_column_index_',
    'index_group_texture_table_',
    'read_group_texture_column_',
    'pan_group_texture_column_',
    'group_column_within_width_',
    'prepare_group_texture_division_',
    'group_texture_remainder_',
    'mask_group_texture_column_',
    'multiply_group_texture_offset_',
    'shift_group_texture_offset_',
    'group_texture_base_',
    'save_group_texture_pointer_',
    'read_group_depth_table_',
    'index_group_depth_table_',
    'read_group_depth_',
    'scale_group_depth_',
    'save_group_vertical_step_',
    'group_vertical_origin_',
    'scale_group_vertical_origin_',
    'offset_group_vertical_origin_',
    'save_group_vertical_origin_',
), maskwallscan_group_texture_records))

DATA_OFFSETS.update({'_raster_group_texture_offsets': 0x199040,
                     '_raster_group_increments': 0x199020,
                     '_raster_group_positions': 0x199030})
LEAVES['maskwallscan_test_group_texture_mask_'] = (0x6ec50, 5)
LEAF_CODE_SLICES['maskwallscan_test_group_texture_mask_'] = ('maskwall_column_uses_mask_', 6, 11, 24)
LEAVES['maskwallscan_test_group_texture_row_shift_'] = (0x6ec6a, 5)
LEAF_CODE_SLICES['maskwallscan_test_group_texture_row_shift_'] = ('maskwall_row_uses_shift_', 6, 11, 13)


LEAVES.update({
    'maskwallscan_clear_group_mask_high_': (0x6ece7, 2),
    'maskwallscan_check_all_group_lanes_clipped_': (0x6ece9, 7),
    'maskwallscan_stage_group_shade_first_column_': (0x6ecf6, 13),
    'maskwallscan_read_first_group_shade_': (0x6ed03, 14),
    'maskwallscan_publish_left_group_shade_': (0x6ed1e, 30),
    'maskwallscan_read_last_group_shade_': (0x6ed3c, 14),
    'maskwallscan_compare_outer_group_shades_': (0x6ed57, 22),
    'maskwallscan_group_edges_clipped_': (0x6ed6f, 6),
    'maskwallscan_normalize_group_edge_mask_': (0x6ed75, 5),
    'maskwallscan_share_group_shade_': (0x6ed7c, 15),
    'maskwallscan_stage_group_first_inner_column_': (0x6ed8d, 19),
    'maskwallscan_read_first_inner_group_shade_': (0x6eda0, 14),
    'maskwallscan_scale_first_inner_group_shade_': (0x6edbb, 7),
    'maskwallscan_read_group_shade_first_column_': (0x6edc2, 4),
    'maskwallscan_stage_second_group_inner_shade_': (0x6edc6, 18),
    'maskwallscan_read_second_inner_group_shade_': (0x6edd8, 14),
    'maskwallscan_publish_second_group_inner_shade_': (0x6edf3, 15),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_clear_group_mask_high_': ('clear_group_mask_high_', 0, 2, 3),
    'maskwallscan_check_all_group_lanes_clipped_': ('group_is_fully_clipped_', 6, 13, 26),
    'maskwallscan_stage_group_shade_first_column_': ('stage_group_shade_first_column_', 7, 20, 26),
    'maskwallscan_read_first_group_shade_': ('sample_group_shade_column_', 2, 16, 19),
    'maskwallscan_publish_left_group_shade_': ('publish_left_group_shade_', 8, 38, 45),
    'maskwallscan_read_last_group_shade_': ('sample_group_shade_column_', 2, 16, 19),
    'maskwallscan_compare_outer_group_shades_': ('compare_outer_group_shades_', 7, 29, 43),
    'maskwallscan_group_edges_clipped_': ('group_edges_clipped_', 6, 12, 17),
    'maskwallscan_normalize_group_edge_mask_': ('group_is_fully_clipped_', 16, 21, 26),
    'maskwallscan_share_group_shade_': ('share_group_shade_', 0, 15, 16),
    'maskwallscan_stage_group_first_inner_column_': ('stage_group_shade_inner_column_', 8, 27, 34),
    'maskwallscan_read_first_inner_group_shade_': ('sample_group_shade_column_', 2, 16, 19),
    'maskwallscan_scale_first_inner_group_shade_': ('stage_second_group_inner_shade_', 7, 14, 34),
    'maskwallscan_read_group_shade_first_column_': ('read_group_shade_first_', 6, 10, 15),
    'maskwallscan_stage_second_group_inner_shade_': ('stage_second_group_inner_shade_', 14, 32, 34),
    'maskwallscan_read_second_inner_group_shade_': ('sample_group_shade_column_', 2, 16, 19),
    'maskwallscan_publish_second_group_inner_shade_': ('publish_second_group_inner_shade_', 7, 22, 27),
})
LEAF_CONTEXT_SHA256.update({
    'clear_group_mask_high_': '251447ee91a9067dcd6ab96703133f617565974cd6c4819021760c4688c91abf',
    'group_is_fully_clipped_': '64ff5f07c970039c6e3b909e7adbe1b256c507a252ada2e91b0453443e374727',
    'stage_group_shade_first_column_': '4249245a718ff97df467c71ad20ed8c08d0724204c80f9cba7600f8c219bd6e5',
    'sample_group_shade_column_': 'e95cc962065c120a4183f2ba1028b23c680fa070272aca27b9fa8b085d9c8901',
    'publish_left_group_shade_': '3b8c6b0fde9bf517b36304fa3548050b5bd79d436f74992a0d7ff3dcc28e5917',
    'compare_outer_group_shades_': 'b585b0607ed5f6561f99a89b66b5e113a1b14ece85e3f5950a43f0e806e55a25',
    'group_edges_clipped_': '1b985fc16b01629f32af8e2016cd3b7f47e6fcd804f50273fb0c0754ef493e05',
    'share_group_shade_': '367e93be89c1cfe6596c5088491dd699b590359fd5fc97178372553482eb5f06',
    'stage_group_shade_inner_column_': '4fd7903ee4ca56dc22b429e368048400eaec1f304c416b9bf811b44809bae6a3',
    'read_group_shade_first_': 'a0d9d773f13351367e06505f048b64bcad7f12006ac1df072550ccdbf9f6a3a9',
    'stage_second_group_inner_shade_': '94600888b6010fb40bd93f911a24df690f6e4a8eef8e3ac4b6894c20e2cf4748',
    'publish_second_group_inner_shade_': '0623090e0090848964b9b3a100157df831ba34e98319d9be9076f5a8a6b3a4cd',
})
LEAF_CONTEXT_FIXUPS.update({
    'sample_group_shade_column_': {4: ('_globvis', False, 0), 12: ('_globalshade', False, 0)},
    'publish_left_group_shade_': {34: ('_raster_palette', False, 0)},
    'compare_outer_group_shades_': {17: ('_raster_palette', False, 0), 23: ('_group_palette_3', False, 0)},
    'share_group_shade_': {1: ('_raster_palette', False, 0), 6: ('_group_palette_1', False, 0), 11: ('_group_palette_2', False, 0)},
    'stage_second_group_inner_shade_': {28: ('_group_palette_1', False, 0)},
    'publish_second_group_inner_shade_': {18: ('_group_palette_2', False, 0)},
})
maskwallscan_group_shade_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 59, 4, 9, False, [1, 2], [2, 1], 0, '_globvis'],
        [1, 67, 4, 9, False, [1, 2], [2, 2], 0, '_globalshade'],
        [1, 108, 4, 9, False, [1, 2], [2, 3], 0, '_raster_palette'],
        [1, 136, 4, 9, False, [1, 2], [2, 3], 0, '_raster_palette'],
        [1, 142, 4, 9, False, [1, 2], [2, 4], 0, '_group_palette_3'],
        [1, 180, 4, 9, False, [1, 2], [2, 3], 0, '_raster_palette'],
        [1, 185, 4, 9, False, [1, 2], [2, 5], 0, '_group_palette_1'],
        [1, 190, 4, 9, False, [1, 2], [2, 6], 0, '_group_palette_2'],
        [1, 272, 4, 9, False, [1, 2], [2, 5], 0, '_group_palette_1'],
        [1, 296, 4, 9, False, [1, 2], [2, 6], 0, '_group_palette_2'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'clear_group_mask_high_',
    'group_is_fully_clipped_',
    'stage_group_shade_first_column_',
    'sample_group_shade_column_',
    'publish_left_group_shade_',
    'compare_outer_group_shades_',
    'group_edges_clipped_',
    'share_group_shade_',
    'stage_group_shade_inner_column_',
    'read_group_shade_first_',
    'stage_second_group_inner_shade_',
    'publish_second_group_inner_shade_',
), maskwallscan_group_shade_records))

DATA_OFFSETS.update({'_group_palette_1':0x199014, '_group_palette_2':0x199018, '_group_palette_3':0x19901c})
LEAVES['maskwallscan_lookup_left_group_shade_'] = (0x6ed17, 7)
LEAF_CODE_SLICES['maskwallscan_lookup_left_group_shade_'] = ('maskwall_shade_palette_', 1, 8, 10)
LEAVES['maskwallscan_lookup_right_group_shade_'] = (0x6ed50, 7)
LEAF_CODE_SLICES['maskwallscan_lookup_right_group_shade_'] = ('maskwall_shade_palette_', 1, 8, 10)
LEAVES['maskwallscan_lookup_first_inner_group_shade_'] = (0x6edb4, 7)
LEAF_CODE_SLICES['maskwallscan_lookup_first_inner_group_shade_'] = ('maskwall_shade_palette_', 1, 8, 10)
LEAVES['maskwallscan_lookup_second_inner_group_shade_'] = (0x6edec, 7)
LEAF_CODE_SLICES['maskwallscan_lookup_second_inner_group_shade_'] = ('maskwall_shade_palette_', 1, 8, 10)


LEAVES.update({
    'maskwallscan_top_trailing_compare_': (0x6ee02, 10),
    'maskwallscan_choose_first_trailing_top_': (0x6ee0e, 2),
    'maskwallscan_choose_second_trailing_top_': (0x6ee12, 2),
    'maskwallscan_top_leading_compare_': (0x6ee14, 9),
    'maskwallscan_choose_second_leading_top_': (0x6ee1f, 2),
    'maskwallscan_compare_leading_trailing_top_': (0x6ee21, 2),
    'maskwallscan_select_common_leading_top_': (0x6ee25, 9),
    'maskwallscan_choose_second_common_leading_top_': (0x6ee30, 2),
    'maskwallscan_select_common_trailing_top_': (0x6ee34, 10),
    'maskwallscan_choose_second_common_trailing_top_': (0x6ee40, 2),
    'maskwallscan_read_last_bottom_': (0x6ee42, 4),
    'maskwallscan_retain_common_top_': (0x6ee46, 2),
    'maskwallscan_compare_trailing_bottom_': (0x6ee48, 6),
    'maskwallscan_choose_first_trailing_bottom_': (0x6ee50, 2),
    'maskwallscan_bottom_leading_compare_': (0x6ee52, 10),
    'maskwallscan_choose_second_leading_bottom_': (0x6ee5e, 2),
    'maskwallscan_compare_leading_trailing_bottom_': (0x6ee60, 2),
    'maskwallscan_select_common_leading_bottom_': (0x6ee64, 10),
    'maskwallscan_choose_second_common_leading_bottom_': (0x6ee70, 2),
    'maskwallscan_select_common_trailing_bottom_': (0x6ee74, 10),
    'maskwallscan_choose_second_common_trailing_bottom_': (0x6ee80, 2),
    'maskwallscan_publish_common_bottom_': (0x6ee82, 10),
    'maskwallscan_test_shared_rows_': (0x6ee8e, 2),
    'maskwallscan_read_group_lane_0_clip_bit_': (0x6ee96, 6),
    'maskwallscan_normalize_group_lane_0_clip_bit_': (0x6ee9c, 5),
    'maskwallscan_draw_fallback_lane_0_': (0x6eea3, 50),
    'maskwallscan_read_group_lane_1_clip_bit_': (0x6eed5, 6),
    'maskwallscan_normalize_group_lane_1_clip_bit_': (0x6eedb, 5),
    'maskwallscan_draw_fallback_lane_1_': (0x6eee2, 51),
    'maskwallscan_read_group_lane_2_clip_bit_': (0x6ef1a, 6),
    'maskwallscan_normalize_group_lane_2_clip_bit_': (0x6ef20, 5),
    'maskwallscan_draw_fallback_lane_2_': (0x6ef27, 49),
    'maskwallscan_read_group_lane_3_clip_bit_': (0x6ef5d, 6),
    'maskwallscan_normalize_group_lane_3_clip_bit_': (0x6ef63, 5),
    'maskwallscan_draw_fallback_lane_3_': (0x6ef6e, 53),
    'maskwallscan_draw_fallback_lane_1_call_': (0x6ef15, 5),
    'maskwallscan_draw_fallback_lane_2_call_': (0x6ef58, 5),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_top_trailing_compare_': ('group_top_trailing_pair_', 6, 16, 29),
    'maskwallscan_choose_first_trailing_top_': ('choose_group_row_eax_', 0, 2, 3),
    'maskwallscan_choose_second_trailing_top_': ('choose_group_row_ebx_', 0, 2, 3),
    'maskwallscan_top_leading_compare_': ('group_top_leading_pair_', 7, 16, 30),
    'maskwallscan_choose_second_leading_top_': ('group_row_ecx_', 0, 2, 3),
    'maskwallscan_compare_leading_trailing_top_': ('leading_rows_before_trailing_', 0, 2, 11),
    'maskwallscan_select_common_leading_top_': ('group_top_leading_selected_', 7, 16, 30),
    'maskwallscan_choose_second_common_leading_top_': ('group_row_edi_', 0, 2, 3),
    'maskwallscan_select_common_trailing_top_': ('group_top_trailing_selected_', 7, 17, 31),
    'maskwallscan_choose_second_common_trailing_top_': ('group_row_esi_', 0, 2, 3),
    'maskwallscan_read_last_bottom_': ('read_last_group_bottom_', 7, 11, 17),
    'maskwallscan_retain_common_top_': ('common_group_top_', 0, 2, 3),
    'maskwallscan_compare_trailing_bottom_': ('compare_last_group_bottom_', 6, 12, 20),
    'maskwallscan_choose_first_trailing_bottom_': ('choose_group_row_eax_', 0, 2, 3),
    'maskwallscan_bottom_leading_compare_': ('group_bottom_leading_pair_', 6, 16, 21),
    'maskwallscan_choose_second_leading_bottom_': ('group_row_ebx_', 0, 2, 3),
    'maskwallscan_compare_leading_trailing_bottom_': ('leading_rows_before_trailing_', 0, 2, 11),
    'maskwallscan_select_common_leading_bottom_': ('group_bottom_leading_selected_', 7, 17, 22),
    'maskwallscan_choose_second_common_leading_bottom_': ('group_row_esi_', 0, 2, 3),
    'maskwallscan_select_common_trailing_bottom_': ('group_bottom_trailing_selected_', 7, 17, 25),
    'maskwallscan_choose_second_common_trailing_bottom_': ('group_row_ecx_', 0, 2, 3),
    'maskwallscan_publish_common_bottom_': ('common_group_bottom_', 7, 17, 27),
    'maskwallscan_test_shared_rows_': ('group_has_shared_rows_', 0, 2, 7),
    'maskwallscan_read_group_lane_0_clip_bit_': ('group_lane_0_clipped_', 6, 12, 17),
    'maskwallscan_normalize_group_lane_0_clip_bit_': ('group_top_trailing_pair_', 19, 24, 29),
    'maskwallscan_draw_fallback_lane_0_': ('draw_group_lane_0_', 10, 60, 69),
    'maskwallscan_read_group_lane_1_clip_bit_': ('group_lane_1_clipped_', 6, 12, 17),
    'maskwallscan_normalize_group_lane_1_clip_bit_': ('group_top_trailing_pair_', 19, 24, 29),
    'maskwallscan_draw_fallback_lane_1_': ('draw_group_lane_1_', 10, 61, 63),
    'maskwallscan_read_group_lane_2_clip_bit_': ('group_lane_2_clipped_', 6, 12, 17),
    'maskwallscan_normalize_group_lane_2_clip_bit_': ('group_top_trailing_pair_', 19, 24, 29),
    'maskwallscan_draw_fallback_lane_2_': ('draw_group_lane_2_', 10, 59, 64),
    'maskwallscan_read_group_lane_3_clip_bit_': ('group_lane_3_clipped_', 6, 12, 17),
    'maskwallscan_normalize_group_lane_3_clip_bit_': ('group_top_trailing_pair_', 19, 24, 29),
    'maskwallscan_draw_fallback_lane_3_': ('draw_group_lane_3_', 10, 63, 68),
    'maskwallscan_draw_fallback_lane_1_call_': ('draw_group_lane_0_', 55, 60, 69),
    'maskwallscan_draw_fallback_lane_2_call_': ('draw_group_lane_0_', 55, 60, 69),
})
LEAF_CONTEXT_SHA256.update({
    'group_top_trailing_pair_': '7ce5eab1ec7d6827a8a5e585da244d5daeba3a3d20987a88104525183ce44f97',
    'group_top_leading_pair_': 'e3214cea9496b10de9b3cf4a346b3fc11df4283793420d283231540d47c01ad9',
    'group_top_leading_selected_': 'b89b4d5468b84b46e93d57248d04b3b4637d277ecc6cc750d849d620f7cc6e4b',
    'group_top_trailing_selected_': 'b0299fce3885cd760b6650d4421b5487bfae62088cddbfc8750de723b5747d33',
    'group_bottom_leading_pair_': 'bb1f303029595f924f6213534a99ef49910b53b5fcf764af0ec73f25be741418',
    'group_bottom_leading_selected_': '06ac154bdb6d7869781870a241a169d207413e9c3e3eeec1b58d502afb3141a9',
    'group_bottom_trailing_selected_': '53058556e38759d434007b6eb3e0392e1fdd4d256fd7a8d6455cbf0f176e498d',
    'common_group_top_': '359e6298f21bf83748fc2ee332826794426d7ec0dc9005e4e437248c07bc7c66',
    'read_last_group_bottom_': '0a1f4d4532cd1e3500735f7a86acb2c899089ad21876fc866aee982947dc1052',
    'compare_last_group_bottom_': '4a4923ce9c93a82f333ae768b4c12850d56752373b04326fe44ba0929acc58b7',
    'leading_rows_before_trailing_': 'ada318f470c106854d980c9444eefc335b228145c47dc97992916b6a80ddd58d',
    'common_group_bottom_': 'b80699b45fa08f89505c80d3671de73ca06cf59a95eb1f81bdcd9025bc00ccff',
    'group_has_shared_rows_': '14524f930e93006bbd133186dbda38022a7ea021a86a5fd7b38b70b058232560',
    'choose_group_row_eax_': 'a5e0eb09aa3198648d5fea598b1999cb86e7507f57bbca6c8280b59eef0714db',
    'choose_group_row_ebx_': '50026da6c66bb670707f9af0f3c77b9a528f08de88604f9020c340eb89d0d3b4',
    'group_row_ecx_': '0312cd9d2c05dd6fb9cc4d9354b2ced50b66abb0ffd5a311e6685411813ee8ce',
    'group_row_ebx_': '93b5600a402a472f2004a7f9f6e9816519fe2bab72db90614cb375bb822d6324',
    'group_row_esi_': '6267489afee44585439e98e113cdf5af84f10bb932fb9b863bfcb4030c6fb863',
    'group_row_edi_': 'b7fe494801ddec5193193abd8d564874b127e17fa0864df0bc1698d4f17b3c54',
    'group_lane_0_clipped_': 'ade6bf6fe23ce43ade85ca5c048281c5086fa7a2293280788914ca60a7ee3fb9',
    'group_lane_1_clipped_': '52ad42e532d31230345d777ad91605b613c38a9ba0441af370afb42578ce1496',
    'group_lane_2_clipped_': '2f91ab7f9bc6b99ba828510ddf6d02e035b5ea8b5983faff980dcc4c5feebcb8',
    'group_lane_3_clipped_': 'a51be70e8bd3b7120599fd60224b91976318757eca1eb0fc139ba965daa757b4',
    'draw_group_lane_0_': 'a9e4d4515c54e71bdd62a7f6809a00b4487b830b9ee6ed11b00c10652ba9139e',
    'draw_group_lane_1_': '310cde30e2db3ca6dc1dfaf31458cce31cb56d413ac70520d1f892cda2e051a9',
    'draw_group_lane_3_': '47ee47b345257e87456c0153f4a2c5852d720f3fda553ce7a20a92ff04afa65a',
    'draw_group_lane_2_': '1a7c164a5efe1f2d1d409e4d011f8f58aa876891c27b4252704e200b177d61d0',
})
LEAF_CONTEXT_FIXUPS.update({
    'draw_group_lane_0_': {19: ('_raster_group_texture_offsets', False, 0), 26: ('_row_offset', False, 0), 32: ('_raster_group_positions', False, 0), 44: ('_raster_group_palettes', False, 0), 51: ('_raster_group_increments', False, 0), 56: ('mvlineasm1_', True, 0)},
    'draw_group_lane_1_': {24: ('_raster_group_texture_offsets', False, 4), 30: ('_raster_group_positions', False, 4), 37: ('_row_offset', False, 0), 49: ('_raster_group_palettes', False, 4), 56: ('_raster_group_increments', False, 4)},
    'draw_group_lane_3_': {24: ('_raster_group_texture_offsets', False, 12), 30: ('_raster_group_positions', False, 12), 37: ('_row_offset', False, 0), 49: ('_raster_group_palettes', False, 12), 56: ('_raster_group_increments', False, 12)},
    'draw_group_lane_2_': {20: ('_raster_group_texture_offsets', False, 8), 26: ('_raster_group_positions', False, 8), 33: ('_row_offset', False, 0), 39: ('_raster_group_palettes', False, 8), 55: ('_raster_group_increments', False, 8)},
})
maskwallscan_group_bounds_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 378, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 385, 4, 9, False, [1, 2], [2, 2], 0, '_row_offset'],
        [1, 391, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 403, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 410, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 415, 4, 9, True, [1, 2], [2, 6], 0, 'mvlineasm1_'],
        [1, 452, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 458, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 465, 4, 9, False, [1, 2], [2, 2], 0, '_row_offset'],
        [1, 477, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 484, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 515, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 521, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 528, 4, 9, False, [1, 2], [2, 2], 0, '_row_offset'],
        [1, 540, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 547, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 579, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 585, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 592, 4, 9, False, [1, 2], [2, 2], 0, '_row_offset'],
        [1, 598, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 614, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'group_top_trailing_pair_',
    'group_top_leading_pair_',
    'group_top_leading_selected_',
    'group_top_trailing_selected_',
    'group_bottom_leading_pair_',
    'group_bottom_leading_selected_',
    'group_bottom_trailing_selected_',
    'common_group_top_',
    'read_last_group_bottom_',
    'compare_last_group_bottom_',
    'leading_rows_before_trailing_',
    'common_group_bottom_',
    'group_has_shared_rows_',
    'choose_group_row_eax_',
    'choose_group_row_ebx_',
    'group_row_ecx_',
    'group_row_ebx_',
    'group_row_esi_',
    'group_row_edi_',
    'group_lane_0_clipped_',
    'group_lane_1_clipped_',
    'group_lane_2_clipped_',
    'group_lane_3_clipped_',
    'draw_group_lane_0_',
    'draw_group_lane_1_',
    'draw_group_lane_3_',
    'draw_group_lane_2_',
), maskwallscan_group_bounds_records))

DATA_OFFSETS['_raster_group_palettes'] = 0x199010


LEAVES.update({
    'maskwallscan_test_group_leading_lane_0_': (0x6efa8, 5),
    'maskwallscan_draw_group_leading_lane_0_': (0x6efaf, 54),
    'maskwallscan_test_group_leading_lane_1_': (0x6efe5, 6),
    'maskwallscan_draw_group_leading_lane_1_': (0x6efed, 54),
    'maskwallscan_test_group_leading_lane_2_': (0x6f023, 6),
    'maskwallscan_draw_group_leading_lane_2_': (0x6f02b, 56),
    'maskwallscan_read_group_leading_lane_3_': (0x6f063, 4),
    'maskwallscan_test_group_leading_lane_3_': (0x6f067, 2),
    'maskwallscan_draw_group_leading_lane_3_': (0x6f06b, 56),
    'maskwallscan_read_shared_band_bottom_': (0x6f0a3, 4),
    'maskwallscan_test_shared_band_rows_': (0x6f0a7, 2),
    'maskwallscan_draw_shared_wall_band_': (0x6f0ab, 23),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_test_group_leading_lane_0_': ('test_group_leading_lane_0_', 7, 12, 26),
    'maskwallscan_draw_group_leading_lane_0_': ('draw_group_leading_lane_0_', 10, 64, 73),
    'maskwallscan_test_group_leading_lane_1_': ('test_group_leading_lane_1_', 7, 13, 27),
    'maskwallscan_draw_group_leading_lane_1_': ('draw_group_leading_lane_1_', 10, 64, 66),
    'maskwallscan_test_group_leading_lane_2_': ('test_group_leading_lane_2_', 7, 13, 27),
    'maskwallscan_draw_group_leading_lane_2_': ('draw_group_leading_lane_2_', 10, 66, 71),
    'maskwallscan_read_group_leading_lane_3_': ('test_group_leading_lane_3_', 7, 11, 13),
    'maskwallscan_test_group_leading_lane_3_': ('test_group_leading_lane_2_', 11, 13, 27),
    'maskwallscan_draw_group_leading_lane_3_': ('draw_group_leading_lane_3_', 10, 66, 71),
    'maskwallscan_read_shared_band_bottom_': ('shared_band_has_rows_', 7, 11, 16),
    'maskwallscan_test_shared_band_rows_': ('test_group_leading_lane_2_', 11, 13, 27),
    'maskwallscan_draw_shared_wall_band_': ('draw_shared_wall_band_', 10, 33, 38),
})
LEAF_CONTEXT_SHA256.update({
    'test_group_leading_lane_0_': '60c5ffb4517441854f04c403b2720043ab0a4572d2ddc0cf048fe244dc1245e9',
    'test_group_leading_lane_1_': 'fc77a94f4e3dce8c13612157beb5428025b02d3c118be000ed2807a9f3fee963',
    'test_group_leading_lane_2_': '32408b6d5f4f774762c3a2a3f5979e2922cfa145e264912f66636d6adeb4a1d1',
    'test_group_leading_lane_3_': 'a76177d5031fb9eb3c7076644005d38353487f84ab313b8c7f5d9959b20f3bc6',
    'draw_group_leading_lane_0_': '512d8439a975cd1bd1b551d83f4b726ee5447d413ea6f718c9e2251b144bb422',
    'draw_group_leading_lane_1_': '2928bd03e39630741a78df595f9a95cff6785225c9fac0024fe98bb69b11925a',
    'draw_group_leading_lane_2_': '7f1de6a3399f0079480506439f783f718a13760b9ba89905c3b5b90e99842895',
    'draw_group_leading_lane_3_': 'ddb9547f248587df26dd82aa0d905c652a741c8e5854a2a18351d942156d35fa',
    'shared_band_has_rows_': '0bdfd6dfc3047135feee53974295c6a72ff7e12f3c052c49738b4ad1709184d9',
    'draw_shared_wall_band_': 'efae9d447bbff5d23cb4fd9f37cfe4733ed1fee7f50f9dbc867f6e0c79b7a549',
})
LEAF_CONTEXT_FIXUPS.update({
    'draw_group_leading_lane_0_': {19: ('_raster_group_texture_offsets', False, 0), 25: ('_raster_group_positions', False, 0), 32: ('_row_offset', False, 0), 44: ('_raster_group_palettes', False, 0), 49: ('_raster_group_increments', False, 0), 55: ('mvlineasm1_', True, 0), 60: ('_raster_group_positions', False, 0)},
    'draw_group_leading_lane_1_': {16: ('_raster_group_positions', False, 4), 22: ('_raster_group_palettes', False, 4), 31: ('_row_offset', False, 0), 41: ('_raster_group_texture_offsets', False, 4), 49: ('_raster_group_increments', False, 4), 55: ('mvlineasm1_', True, 0), 60: ('_raster_group_positions', False, 4)},
    'draw_group_leading_lane_2_': {16: ('_raster_group_texture_offsets', False, 8), 27: ('_row_offset', False, 0), 33: ('_raster_group_positions', False, 8), 43: ('_raster_group_palettes', False, 8), 48: ('_raster_group_increments', False, 8), 57: ('mvlineasm1_', True, 0), 62: ('_raster_group_positions', False, 8)},
    'draw_group_leading_lane_3_': {16: ('_raster_group_texture_offsets', False, 12), 27: ('_row_offset', False, 0), 33: ('_raster_group_positions', False, 12), 43: ('_raster_group_palettes', False, 12), 48: ('_raster_group_increments', False, 12), 57: ('mvlineasm1_', True, 0), 62: ('_raster_group_positions', False, 12)},
    'draw_shared_wall_band_': {19: ('_row_offset', False, 0), 29: ('mvlineasm4_', True, 0)},
})
maskwallscan_group_shared_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 112, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 118, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 125, 4, 9, False, [1, 2], [2, 3], 0, '_row_offset'],
        [1, 137, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 142, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 148, 4, 9, True, [1, 2], [2, 6], 0, 'mvlineasm1_'],
        [1, 153, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 182, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 188, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 197, 4, 9, False, [1, 2], [2, 3], 0, '_row_offset'],
        [1, 207, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 215, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 221, 4, 9, True, [1, 2], [2, 6], 0, 'mvlineasm1_'],
        [1, 226, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 248, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 259, 4, 9, False, [1, 2], [2, 3], 0, '_row_offset'],
        [1, 265, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 275, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 280, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 289, 4, 9, True, [1, 2], [2, 6], 0, 'mvlineasm1_'],
        [1, 294, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 319, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 330, 4, 9, False, [1, 2], [2, 3], 0, '_row_offset'],
        [1, 336, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 346, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 351, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 360, 4, 9, True, [1, 2], [2, 6], 0, 'mvlineasm1_'],
        [1, 365, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_positions'],
        [1, 409, 4, 9, False, [1, 2], [2, 3], 0, '_row_offset'],
        [1, 419, 4, 9, True, [1, 2], [2, 7], 0, 'mvlineasm4_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'test_group_leading_lane_0_',
    'test_group_leading_lane_1_',
    'test_group_leading_lane_2_',
    'test_group_leading_lane_3_',
    'draw_group_leading_lane_0_',
    'draw_group_leading_lane_1_',
    'draw_group_leading_lane_2_',
    'draw_group_leading_lane_3_',
    'shared_band_has_rows_',
    'draw_shared_wall_band_',
), maskwallscan_group_shared_records))

FUNCTION_ADDRESSES['mvlineasm4_'] = 0x74660


LEAVES.update({
    'maskwallscan_read_trailing_band_bottom_': (0x6f0c2, 4),
    'maskwallscan_read_trailing_band_destination_': (0x6f0c6, 4),
    'maskwallscan_stage_first_trailing_lane_': (0x6f0ca, 15),
    'maskwallscan_place_trailing_row_destination_': (0x6f0d9, 2),
    'maskwallscan_trailing_first_lane_has_rows_': (0x6f0db, 2),
    'maskwallscan_draw_first_trailing_lane_': (0x6f0df, 34),
    'maskwallscan_draw_first_trailing_lane_call_': (0x6f101, 5),
    'maskwallscan_test_trailing_lane_1_': (0x6f106, 8),
    'maskwallscan_draw_trailing_lane_1_': (0x6f110, 40),
    'maskwallscan_read_trailing_lane_2_bottom_': (0x6f138, 4),
    'maskwallscan_test_trailing_lane_2_': (0x6f13c, 4),
    'maskwallscan_draw_trailing_lane_2_': (0x6f142, 34),
    'maskwallscan_draw_trailing_lane_2_call_': (0x6f164, 6),
    'maskwallscan_read_trailing_lane_3_bottom_': (0x6f16a, 4),
    'maskwallscan_test_trailing_lane_3_': (0x6f16e, 4),
    'maskwallscan_draw_trailing_lane_3_': (0x6f174, 34),
    'maskwallscan_draw_trailing_lane_3_call_': (0x6f196, 6),
    'maskwallscan_advance_masked_group_': (0x6f19c, 28),
    'maskwallscan_fits_masked_group_': (0x6f1b8, 16),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_read_trailing_band_bottom_': ('read_trailing_band_bottom_', 6, 10, 15),
    'maskwallscan_read_trailing_band_destination_': ('read_trailing_band_destination_', 6, 10, 15),
    'maskwallscan_stage_first_trailing_lane_': ('stage_first_trailing_lane_', 8, 23, 30),
    'maskwallscan_place_trailing_row_destination_': ('place_trailing_row_destination_', 0, 2, 3),
    'maskwallscan_trailing_first_lane_has_rows_': ('trailing_first_lane_has_rows_', 0, 2, 11),
    'maskwallscan_draw_first_trailing_lane_': ('draw_first_trailing_lane_', 10, 44, 46),
    'maskwallscan_draw_first_trailing_lane_call_': ('draw_trailing_lane_1_', 45, 50, 59),
    'maskwallscan_test_trailing_lane_1_': ('test_trailing_lane_1_', 6, 14, 27),
    'maskwallscan_draw_trailing_lane_1_': ('draw_trailing_lane_1_', 10, 50, 59),
    'maskwallscan_read_trailing_lane_2_bottom_': ('test_trailing_lane_2_', 6, 10, 12),
    'maskwallscan_test_trailing_lane_2_': ('test_trailing_lane_1_', 10, 14, 27),
    'maskwallscan_draw_trailing_lane_2_': ('draw_trailing_lane_2_', 10, 44, 46),
    'maskwallscan_draw_trailing_lane_2_call_': ('draw_trailing_lane_1_', 44, 50, 59),
    'maskwallscan_read_trailing_lane_3_bottom_': ('test_trailing_lane_3_', 6, 10, 12),
    'maskwallscan_test_trailing_lane_3_': ('test_trailing_lane_1_', 10, 14, 27),
    'maskwallscan_draw_trailing_lane_3_': ('draw_trailing_lane_3_', 10, 44, 46),
    'maskwallscan_draw_trailing_lane_3_call_': ('draw_trailing_lane_1_', 44, 50, 59),
    'maskwallscan_advance_masked_group_': ('advance_masked_group_', 8, 36, 41),
    'maskwallscan_fits_masked_group_': ('fits_masked_group_', 8, 24, 37),
})
LEAF_CONTEXT_SHA256.update({
    'read_trailing_band_bottom_': '4f64472f6a2bdb08302f6e5c89d3e1fcf20fcfe9bdf22da054882590205c3242',
    'read_trailing_band_destination_': '13e107c2489e6a24cf8bdcf5dd39a01124e088066f78c1be5ee85ee04d966a7d',
    'stage_first_trailing_lane_': 'ddd4ff90feab0b0550942f2a47af6b91475d5bee0048becd909cfb222ca057e4',
    'place_trailing_row_destination_': 'ec053fb6b4163b00bc698b647429bdbe462402af1d215e6841680754cd4ca861',
    'trailing_first_lane_has_rows_': '218bd0192832d8a638829a31012163c869a54c874ecedfbe847a5c4d87c104a6',
    'draw_first_trailing_lane_': '37ea57b29c418fc8f6e244935609286d30438a2d6de49eb6a627a7bafd1d3381',
    'test_trailing_lane_1_': 'bf14004bdf4d282550489f0f4d2695460a1a7d16c207aa7ea26e7e54cd3c8d07',
    'test_trailing_lane_2_': '879f82bec2666ac3172d54b8d8dd6658cdc3bfad868d66f8dda6ae69729d7568',
    'test_trailing_lane_3_': '5186b846a2ab1e62153a1340a516065b54c4e6a8491905317e86b1ccaef9f17a',
    'draw_trailing_lane_1_': '39d58b28f6b63f4e698432812016d7d54e901446529bf27b6ca50c6c7fa404a7',
    'draw_trailing_lane_3_': 'beefadf42306601314827e8d71a1850634e47ff9089f6b6c8515f8a8bf3b2d5f',
    'draw_trailing_lane_2_': '844d59ce1b6e09949a8dc4bc829d6c1e0c76bdef84090a17c19e51363df3f694',
    'advance_masked_group_': 'c23c1b99a11146ff65336205dabb7f0b3e3bb3d662cd5620dce10837724a87c6',
    'fits_masked_group_': '1ba0f8dc116c5aa9584dbd7ab7c519070380a535ca04c6eafe778f9f3e93c488',
})
LEAF_CONTEXT_FIXUPS.update({
    'stage_first_trailing_lane_': {15: ('_row_offset', False, 4)},
    'draw_first_trailing_lane_': {16: ('_raster_group_texture_offsets', False, 0), 22: ('_raster_group_positions', False, 0), 30: ('_raster_group_palettes', False, 0), 37: ('_raster_group_increments', False, 0)},
    'draw_trailing_lane_1_': {16: ('_raster_group_texture_offsets', False, 4), 22: ('_raster_group_positions', False, 4), 32: ('_raster_group_increments', False, 4), 40: ('_raster_group_palettes', False, 4), 46: ('mvlineasm1_', True, 0)},
    'draw_trailing_lane_3_': {16: ('_raster_group_texture_offsets', False, 12), 22: ('_raster_group_positions', False, 12), 32: ('_raster_group_increments', False, 12), 40: ('_raster_group_palettes', False, 12)},
    'draw_trailing_lane_2_': {12: ('_raster_group_texture_offsets', False, 8), 18: ('_raster_group_positions', False, 8), 24: ('_raster_group_palettes', False, 8), 40: ('_raster_group_increments', False, 8)},
})
maskwallscan_group_trailing_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 45, 4, 9, False, [1, 2], [2, 1], 0, '_row_offset'],
        [1, 90, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_texture_offsets'],
        [1, 96, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 104, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 111, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 187, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_texture_offsets'],
        [1, 193, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 203, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 211, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 217, 4, 9, True, [1, 2], [2, 6], 0, 'mvlineasm1_'],
        [1, 246, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_texture_offsets'],
        [1, 252, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 262, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
        [1, 270, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 288, 4, 9, False, [1, 2], [2, 2], 0, '_raster_group_texture_offsets'],
        [1, 294, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_positions'],
        [1, 300, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_palettes'],
        [1, 316, 4, 9, False, [1, 2], [2, 5], 0, '_raster_group_increments'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'read_trailing_band_bottom_',
    'read_trailing_band_destination_',
    'stage_first_trailing_lane_',
    'place_trailing_row_destination_',
    'trailing_first_lane_has_rows_',
    'draw_first_trailing_lane_',
    'test_trailing_lane_1_',
    'test_trailing_lane_2_',
    'test_trailing_lane_3_',
    'draw_trailing_lane_1_',
    'draw_trailing_lane_3_',
    'draw_trailing_lane_2_',
    'advance_masked_group_',
    'fits_masked_group_',
), maskwallscan_group_trailing_records))



LEAVES.update({
    'maskwallscan_read_final_viewport_top_': (0x6f1d3, 14),
    'maskwallscan_read_final_upper_rows_': (0x6f1e5, 4),
    'maskwallscan_stage_final_viewport_bottom_': (0x6f1fe, 23),
    'maskwallscan_compare_final_lower_rows_': (0x6f215, 25),
    'maskwallscan_publish_final_clip_': (0x6f232, 9),
    'maskwallscan_read_final_depth_and_shade_': (0x6f241, 23),
    'maskwallscan_lookup_final_shade_': (0x6f25e, 7),
    'maskwallscan_publish_final_palette_': (0x6f26e, 10),
    'maskwallscan_read_final_texture_column_': (0x6f278, 11),
    'maskwallscan_read_final_texture_width_': (0x6f283, 4),
    'maskwallscan_publish_final_texture_column_': (0x6f287, 7),
    'maskwallscan_read_final_texture_offset_': (0x6f297, 5),
    'maskwallscan_mask_final_texture_column_': (0x6f2ab, 6),
    'maskwallscan_prepare_final_vertical_position_': (0x6f2f8, 19),
    'maskwallscan_retain_final_first_row_': (0x6f30b, 3),
    'maskwallscan_publish_final_raster_position_': (0x6f30e, 26),
    'maskwallscan_draw_final_masked_column_': (0x6f328, 48),
    'maskwallscan_read_wall_lane_mask_': (0x6f386, 4),
    'maskwallscan_copy_doubled_wall_lane_': (0x6f38c, 8),
    'maskwallscan_test_final_wall_lane_wrap_': (0x6f394, 3),
    'maskwallscan_read_wall_plane_port_': (0x6f39e, 5),
    'maskwallscan_advance_wall_lane_start_': (0x6f3a5, 9),
    'maskwallscan_save_wall_lane_start_': (0x6f3af, 4),
    'maskwallscan_test_wall_planar_step_': (0x6f3b3, 5),
    'maskwallscan_test_wall_last_planar_lane_': (0x6f3be, 8),
    'maskwallscan_combine_final_palette_address_': (0x6f26c, 2),
})
LEAF_CODE_SLICES.update({
    'maskwallscan_read_final_viewport_top_': ('read_final_viewport_top_', 1, 15, 17),
    'maskwallscan_read_final_upper_rows_': ('read_final_upper_rows_', 6, 10, 15),
    'maskwallscan_stage_final_viewport_bottom_': ('stage_final_viewport_bottom_', 7, 30, 36),
    'maskwallscan_compare_final_lower_rows_': ('compare_final_lower_rows_', 8, 33, 48),
    'maskwallscan_publish_final_clip_': ('publish_final_clip_', 7, 16, 30),
    'maskwallscan_read_final_depth_and_shade_': ('read_final_depth_and_shade_', 8, 31, 38),
    'maskwallscan_lookup_final_shade_': ('lookup_final_shade_', 1, 8, 10),
    'maskwallscan_publish_final_palette_': ('publish_final_palette_', 6, 16, 21),
    'maskwallscan_read_final_texture_column_': ('read_final_texture_column_', 1, 12, 14),
    'maskwallscan_read_final_texture_width_': ('read_remainder_texture_width_', 6, 10, 15),
    'maskwallscan_publish_final_texture_column_': ('publish_final_texture_column_', 0, 7, 16),
    'maskwallscan_read_final_texture_offset_': ('read_final_texture_offset_', 0, 5, 6),
    'maskwallscan_mask_final_texture_column_': ('mask_final_texture_column_', 0, 6, 7),
    'maskwallscan_prepare_final_vertical_position_': ('prepare_final_vertical_position_', 8, 27, 34),
    'maskwallscan_retain_final_first_row_': ('retain_final_first_row_', 6, 9, 14),
    'maskwallscan_publish_final_raster_position_': ('publish_final_raster_position_', 2, 28, 31),
    'maskwallscan_draw_final_masked_column_': ('draw_final_masked_column_', 10, 58, 67),
    'maskwallscan_read_wall_lane_mask_': ('read_wall_lane_mask_', 7, 11, 17),
    'maskwallscan_copy_doubled_wall_lane_': ('copy_doubled_wall_lane_', 7, 15, 17),
    'maskwallscan_test_final_wall_lane_wrap_': ('final_wall_lane_wraps_', 0, 3, 11),
    'maskwallscan_read_wall_plane_port_': ('wall_plane_port_', 0, 5, 6),
    'maskwallscan_advance_wall_lane_start_': ('advance_wall_lane_start_', 6, 15, 20),
    'maskwallscan_save_wall_lane_start_': ('save_wall_lane_start_', 6, 10, 15),
    'maskwallscan_test_wall_planar_step_': ('wall_has_planar_step_', 6, 11, 24),
    'maskwallscan_test_wall_last_planar_lane_': ('wall_reached_last_lane_', 6, 14, 16),
    'maskwallscan_combine_final_palette_address_': ('combine_final_palette_address_', 0, 2, 3),
})
LEAF_CONTEXT_SHA256.update({
    'read_final_viewport_top_': 'bf53443926c11ac5b2473377d2c1c30aa28cee2eb46402dddf24f6364ab34bad',
    'read_final_upper_rows_': 'ed3fb9671d423daff8982383c1c39f64a98017c7367ea06c6dbc2cd79cc68416',
    'stage_final_viewport_bottom_': '2767a5e2e34ecff6ecb41cc3a59393e47a7dfab74c7a6daa297ef679f249bb48',
    'compare_final_lower_rows_': '02512a4c9b074a34ba4ac6e6799899940ee68c2740d12afcf435c1467bc3b5aa',
    'publish_final_clip_': 'f6f41a3984a8de488f0176421a8e66ba9bbbc591a1374b42bd26da0769b835c2',
    'read_final_depth_and_shade_': '3b7881587f5d4d47b088fe35232afd3b584b427cefef08d2efdfeedfd58a6ee7',
    'lookup_final_shade_': '4351ba50739e924e8c0d4630d611c555b2c705e6aa82b85593fc9c3f1b9965e5',
    'publish_final_palette_': 'b82484397c6c3813089f2bf5f03e6e6e378c260d66e636aeb270af814e2b6212',
    'read_final_texture_column_': '525def933c70780d4b0916ecb35c2fdf9ad2595feb082fccb9139c7f538f71d6',
    'read_remainder_texture_width_': '4a10727fd1ba5a46bc2c9a8750c2f483e0c07243f067baca82ccaa02c9c64692',
    'publish_final_texture_column_': '066ab709a41a28f36513b56a9eb91bfa3651fac8bab1c17ae7aa5127fc307f36',
    'read_final_texture_offset_': '76811197299fd7215ff45276752d25eaa8889353ee70ada1fd839c8a55d34ffc',
    'mask_final_texture_column_': 'a022faa7bf0684647767d0b12401c6558bde62b3a8d9caf6a7e39a88ead9ecde',
    'prepare_final_vertical_position_': '144d1c741117f51fbbf5fc28f208647fd1981025cd0f2f5c1bed806150a95436',
    'retain_final_first_row_': '95a7acb402c60569970e2b524fee6e79a73fc8fccf0d5dce4c1223d0c475973e',
    'publish_final_raster_position_': 'cd966b103905b52f95deb37ba5251d2afa1ff41b6570b970c042d1b7adbbdb1e',
    'draw_final_masked_column_': '70242df01f1e7d66f2f96cc766b3115c5b3f7b37c48f74f6209e63805d4fb03d',
    'read_wall_lane_mask_': 'f21092c5d0e94857fac4af70134af45d6ad8a87168e3fa9e28e4c366b98819c4',
    'copy_doubled_wall_lane_': '86fb2ffea951c9c2f148fcda7da735a807038355f61f76d5d9376603adb4e7c1',
    'final_wall_lane_wraps_': 'd1a9bfd834c833e198541d28b622875bcc7725a6bc75399b14f01b8fa9026d5a',
    'wall_plane_port_': 'a66a0725e1c9df34f2585c9bc54f82b6e4f8a97bae4ae21c43911d8bccc66c19',
    'advance_wall_lane_start_': 'de8dcc64ac9c3a372bd4e4ce967fdff214ff57b95320fbdda97d8f7c65f7c32b',
    'save_wall_lane_start_': 'cc365f559e822483a21f929d8a932368eed9260226001a0491235b251841c6bd',
    'wall_has_planar_step_': '1970bf25eec13706978937501b8fec60a892eb78d5de507645b07f3578117730',
    'wall_reached_last_lane_': '7fef42fd2ec63cba4bca8ca6ac00ced357d3181211141efb3970f61832e2c04a',
    'combine_final_palette_address_': '094badbfb20c4415bbc583d8db096630c7fe1d20f796a94e3c6307bc510b35bc',
})
LEAF_CONTEXT_FIXUPS.update({
    'read_final_viewport_top_': {3: ('_windowx1', False, 0), 11: ('_startumost', False, 0)},
    'stage_final_viewport_bottom_': {9: ('_windowx1', False, 0), 26: ('_startdmost', False, 0)},
    'compare_final_lower_rows_': {20: ('_windowy1', False, 0)},
    'read_final_depth_and_shade_': {18: ('_globvis', False, 0), 27: ('_globalshade', False, 0)},
    'lookup_final_shade_': {4: ('getpalookup_', True, 0)},
    'publish_final_palette_': {12: ('_raster_palette', False, 0)},
    'read_final_texture_column_': {3: ('_globalxpanning', False, 0)},
    'publish_final_texture_column_': {1: ('_raster_texture_offset', False, 0)},
    'read_final_texture_offset_': {1: ('_raster_texture_offset', False, 0)},
    'mask_final_texture_column_': {2: ('_raster_texture_offset', False, 0)},
    'prepare_final_vertical_position_': {15: ('_raster_increment', False, 0)},
    'publish_final_raster_position_': {3: ('_globalzd', False, 0), 10: ('_globalpicnum', False, 0), 19: ('_waloff', False, 0), 24: ('_raster_position', False, 0)},
    'draw_final_masked_column_': {15: ('_raster_palette', False, 0), 21: ('_raster_position', False, 0), 28: ('_row_offset', False, 0), 33: ('_raster_texture_offset', False, 0), 48: ('_raster_increment', False, 0), 54: ('mvlineasm1_', True, 0)},
})
maskwallscan_remainder_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 3, 4, 9, False, [1, 2], [2, 1], 0, '_windowx1'],
        [1, 11, 4, 9, False, [1, 2], [2, 2], 0, '_startumost'],
        [1, 41, 4, 9, False, [1, 2], [2, 1], 0, '_windowx1'],
        [1, 58, 4, 9, False, [1, 2], [2, 3], 0, '_startdmost'],
        [1, 88, 4, 9, False, [1, 2], [2, 4], 0, '_windowy1'],
        [1, 164, 4, 9, False, [1, 2], [2, 5], 0, '_globvis'],
        [1, 173, 4, 9, False, [1, 2], [2, 6], 0, '_globalshade'],
        [1, 188, 4, 9, True, [1, 2], [2, 7], 0, 'getpalookup_'],
        [1, 206, 4, 9, False, [1, 2], [2, 8], 0, '_raster_palette'],
        [1, 218, 4, 9, False, [1, 2], [2, 9], 0, '_globalxpanning'],
        [1, 245, 4, 9, False, [1, 2], [2, 10], 0, '_raster_texture_offset'],
        [1, 261, 4, 9, False, [1, 2], [2, 10], 0, '_raster_texture_offset'],
        [1, 268, 4, 9, False, [1, 2], [2, 10], 0, '_raster_texture_offset'],
        [1, 288, 4, 9, False, [1, 2], [2, 11], 0, '_raster_increment'],
        [1, 324, 4, 9, False, [1, 2], [2, 12], 0, '_globalzd'],
        [1, 331, 4, 9, False, [1, 2], [2, 13], 0, '_globalpicnum'],
        [1, 340, 4, 9, False, [1, 2], [2, 14], 0, '_waloff'],
        [1, 345, 4, 9, False, [1, 2], [2, 15], 0, '_raster_position'],
        [1, 367, 4, 9, False, [1, 2], [2, 8], 0, '_raster_palette'],
        [1, 373, 4, 9, False, [1, 2], [2, 15], 0, '_raster_position'],
        [1, 380, 4, 9, False, [1, 2], [2, 16], 0, '_row_offset'],
        [1, 385, 4, 9, False, [1, 2], [2, 10], 0, '_raster_texture_offset'],
        [1, 400, 4, 9, False, [1, 2], [2, 11], 0, '_raster_increment'],
        [1, 406, 4, 9, True, [1, 2], [2, 17], 0, 'mvlineasm1_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'read_final_viewport_top_',
    'read_final_upper_rows_',
    'stage_final_viewport_bottom_',
    'compare_final_lower_rows_',
    'publish_final_clip_',
    'read_final_depth_and_shade_',
    'lookup_final_shade_',
    'publish_final_palette_',
    'read_final_texture_column_',
    'read_remainder_texture_width_',
    'publish_final_texture_column_',
    'read_final_texture_offset_',
    'mask_final_texture_column_',
    'prepare_final_vertical_position_',
    'retain_final_first_row_',
    'publish_final_raster_position_',
    'draw_final_masked_column_',
    'read_wall_lane_mask_',
    'copy_doubled_wall_lane_',
    'final_wall_lane_wraps_',
    'wall_plane_port_',
    'advance_wall_lane_start_',
    'save_wall_lane_start_',
    'wall_has_planar_step_',
    'wall_reached_last_lane_',
    'combine_final_palette_address_',
), maskwallscan_remainder_records))

LEAVES['maskwallscan_remainder_reuse_49be1_'] = (0x6f1e1, 4)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49be1_'] = ('maskwall_read_raster_column_', 6, 10, 15)
LEAVES['maskwallscan_remainder_reuse_49be9_'] = (0x6f1e9, 17)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49be9_'] = ('compare_lower_clip_', 36, 53, 69)
LEAVES['maskwallscan_remainder_reuse_49c65_'] = (0x6f265, 7)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49c65_'] = ('stage_second_group_inner_shade_', 7, 14, 34)
LEAVES['maskwallscan_remainder_reuse_49c90_'] = (0x6f290, 5)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49c90_'] = ('maskwall_column_uses_mask_', 6, 11, 24)
LEAVES['maskwallscan_remainder_reuse_49c9c_'] = (0x6f29c, 5)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49c9c_'] = ('maskwall_texture_dividend_high_', 0, 5, 6)
LEAVES['maskwallscan_remainder_reuse_49ca3_'] = (0x6f2a3, 6)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49ca3_'] = ('maskwall_publish_column_remainder_', 0, 6, 7)
LEAVES['maskwallscan_remainder_reuse_49cb1_'] = (0x6f2b1, 5)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49cb1_'] = ('maskwall_row_uses_shift_', 6, 11, 13)
LEAVES['maskwallscan_remainder_reuse_49cb8_'] = (0x6f2b8, 17)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49cb8_'] = ('maskwall_scale_texture_column_', 7, 24, 30)
LEAVES['maskwallscan_remainder_reuse_49ccb_'] = (0x6f2cb, 4)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49ccb_'] = ('shift_group_texture_offset_', 7, 11, 21)
LEAVES['maskwallscan_remainder_reuse_49ccf_'] = (0x6f2cf, 6)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49ccf_'] = ('maskwall_shift_texture_column_', 17, 23, 25)
LEAVES['maskwallscan_remainder_reuse_49cd5_'] = (0x6f2d5, 4)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49cd5_'] = ('maskwall_read_raster_column_', 6, 10, 15)
LEAVES['maskwallscan_remainder_reuse_49cd9_'] = (0x6f2d9, 4)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49cd9_'] = ('maskwall_read_column_depth_table_', 6, 10, 15)
LEAVES['maskwallscan_remainder_reuse_49cdd_'] = (0x6f2dd, 27)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49cdd_'] = ('maskwall_record_vstep_', 2, 29, 32)
LEAVES['maskwallscan_remainder_reuse_49d58_'] = (0x6f358, 23)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49d58_'] = ('maskwall_advance_single_column_', 7, 30, 36)
LEAVES['maskwallscan_remainder_reuse_49d6f_'] = (0x6f36f, 8)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49d6f_'] = ('maskwall_single_scan_done_', 6, 14, 27)
LEAVES['maskwallscan_remainder_reuse_49d7d_'] = (0x6f37d, 7)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49d7d_'] = ('planar_columns_', 0, 7, 16)
LEAVES['maskwallscan_remainder_reuse_49bfc_'] = (0x6f1fc, 2)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49bfc_'] = ('select_clamped_bound_', 0, 2, 3)
LEAVES['maskwallscan_remainder_reuse_49c30_'] = (0x6f230, 2)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49c30_'] = ('select_clamped_bound_', 0, 2, 3)
LEAVES['maskwallscan_remainder_reuse_49d8a_'] = (0x6f38a, 2)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49d8a_'] = ('clear_group_mask_high_', 0, 2, 3)
LEAVES['maskwallscan_remainder_reuse_49da3_'] = (0x6f3a3, 2)
LEAF_CODE_SLICES['maskwallscan_remainder_reuse_49da3_'] = ('clear_group_mask_high_', 0, 2, 3)


# Opaque-wall placements of compiler code shared with the masked renderer.
WALLSCAN_SHARED_C = {
    'wallscan_shared_48586_': (0x6db86, 'maskwallscan_save_entry_registers_'),
    'wallscan_shared_48589_': (0x6db89, 'maskwallscan_reserve_scan_frame_'),
    'wallscan_shared_4858c_': (0x6db8c, 'maskwallscan_stage_scan_arguments_'),
    'wallscan_shared_4859a_': (0x6db9a, 'maskwallscan_load_tile_dimensions_'),
    'wallscan_shared_485b5_': (0x6dbb5, 'maskwallscan_lock_tile_index_'),
    'wallscan_shared_485bc_': (0x6dbbc, 'maskwallscan_save_width_'),
    'wallscan_shared_485c0_': (0x6dbc0, 'maskwallscan_touch_tile_cache_'),
    'wallscan_shared_485d2_': (0x6dbd2, 'maskwallscan_mark_tile_used_'),
    'wallscan_shared_485ec_': (0x6dbec, 'maskwallscan_test_tile_width_'),
    'wallscan_shared_485f7_': (0x6dbf7, 'maskwallscan_test_tile_height_'),
    'wallscan_shared_48602_': (0x6dc02, 'maskwallscan_upper_first_inputs_'),
    'wallscan_shared_48608_': (0x6dc08, 'maskwallscan_double_first_index_'),
    'wallscan_shared_4860a_': (0x6dc0a, 'maskwallscan_test_first_upper_endpoint_'),
    'wallscan_shared_48619_': (0x6dc19, 'maskwallscan_test_last_upper_endpoint_'),
    'wallscan_shared_4862c_': (0x6dc2c, 'maskwallscan_test_first_lower_endpoint_'),
    'wallscan_shared_4863b_': (0x6dc3b, 'maskwallscan_test_last_lower_endpoint_'),
    'wallscan_shared_4864d_': (0x6dc4d, 'maskwallscan_read_tile_for_cache_'),
    'wallscan_shared_48654_': (0x6dc54, 'maskwallscan_test_tile_cache_'),
    'wallscan_shared_4865e_': (0x6dc5e, 'maskwallscan_load_tile_call_'),
    'wallscan_shared_48663_': (0x6dc63, 'maskwallscan_check_planar_mode_'),
    'wallscan_shared_4869c_': (0x6dc9c, 'maskwallscan_compare_leading_trailing_top_'),
    'wallscan_shared_486a0_': (0x6dca0, 'maskwallscan_calculate_final_planar_lane_'),
    'wallscan_shared_486b8_': (0x6dcb8, 'maskwallscan_clear_group_mask_high_'),
    'wallscan_shared_486ba_': (0x6dcba, 'maskwallscan_read_wall_plane_port_'),
    'wallscan_shared_486c6_': (0x6dcc6, 'maskwallscan_linear_step_'),
    'wallscan_shared_486cb_': (0x6dccb, 'maskwallscan_configure_linear_lanes_'),
    'wallscan_shared_486d8_': (0x6dcd8, 'maskwallscan_classify_texture_width_'),
    'wallscan_shared_4870b_': (0x6dd0b, 'maskwallscan_prepare_texture_column_mask_'),
    'wallscan_shared_48712_': (0x6dd12, 'maskwallscan_read_packed_texture_height_'),
    'wallscan_shared_48727_': (0x6dd27, 'maskwallscan_read_actual_texture_height_'),
    'wallscan_shared_4872b_': (0x6dd2b, 'maskwallscan_classify_texture_height_'),
    'wallscan_shared_48742_': (0x6dd42, 'maskwallscan_prepare_texture_row_shift_'),
    'wallscan_shared_4877f_': (0x6dd7f, 'maskwallscan_read_raster_column_'),
    'wallscan_shared_4879b_': (0x6dd9b, 'maskwallscan_advance_clipped_column_'),
    'wallscan_shared_487a5_': (0x6dda5, 'maskwallscan_check_planar_destination_'),
    'wallscan_shared_487ae_': (0x6ddae, 'maskwallscan_locate_planar_column_'),
    'wallscan_shared_487c1_': (0x6ddc1, 'maskwallscan_publish_column_destination_'),
    'wallscan_shared_487cc_': (0x6ddcc, 'maskwallscan_read_raster_column_'),
    'wallscan_shared_487e4_': (0x6dde4, 'maskwallscan_double_first_index_'),
    'wallscan_shared_487f7_': (0x6ddf7, 'maskwallscan_choose_sprite_top_'),
    'wallscan_shared_487fb_': (0x6ddfb, 'maskwallscan_choose_second_common_trailing_top_'),
    'wallscan_shared_48801_': (0x6de01, 'maskwallscan_read_raster_column_'),
    'wallscan_shared_48809_': (0x6de09, 'maskwallscan_double_first_index_'),
    'wallscan_shared_4881c_': (0x6de1c, 'maskwallscan_choose_sprite_top_'),
    'wallscan_shared_48820_': (0x6de20, 'maskwallscan_choose_second_common_leading_top_'),
    'wallscan_shared_48823_': (0x6de23, 'maskwallscan_retain_final_first_row_'),
    'wallscan_shared_4884f_': (0x6de4f, 'maskwallscan_shade_palette_'),
    'wallscan_shared_48856_': (0x6de56, 'maskwallscan_scale_first_inner_group_shade_'),
    'wallscan_shared_4885d_': (0x6de5d, 'maskwallscan_combine_final_palette_address_'),
    'wallscan_shared_4885f_': (0x6de5f, 'maskwallscan_publish_final_palette_'),
    'wallscan_shared_48881_': (0x6de81, 'maskwallscan_test_texture_mask_'),
    'wallscan_shared_48888_': (0x6de88, 'maskwallscan_sign_extend_texture_column_'),
    'wallscan_shared_4888f_': (0x6de8f, 'maskwallscan_publish_column_remainder_'),
    'wallscan_shared_488a1_': (0x6dea1, 'maskwallscan_test_texture_row_shift_'),
    'wallscan_shared_488ac_': (0x6deac, 'maskwallscan_read_final_texture_offset_'),
    'wallscan_shared_488bb_': (0x6debb, 'maskwallscan_read_row_shift_count_'),
    'wallscan_shared_488bf_': (0x6debf, 'maskwallscan_shift_texture_offset_'),
    'wallscan_shared_488c5_': (0x6dec5, 'maskwallscan_read_raster_column_'),
    'wallscan_shared_488e8_': (0x6dee8, 'maskwallscan_read_first_raster_row_'),
    'wallscan_shared_48919_': (0x6df19, 'maskwallscan_read_first_raster_row_'),
    'wallscan_shared_48947_': (0x6df47, 'maskwallscan_advance_single_column_'),
    'wallscan_shared_4895e_': (0x6df5e, 'maskwallscan_test_single_scan_done_'),
    'wallscan_shared_4896c_': (0x6df6c, 'maskwallscan_test_single_scan_unaligned_'),
    'wallscan_shared_4897c_': (0x6df7c, 'maskwallscan_clear_group_mask_'),
    'wallscan_shared_4898f_': (0x6df8f, 'maskwallscan_read_final_upper_rows_'),
    'wallscan_shared_489a8_': (0x6dfa8, 'maskwallscan_choose_viewport_bottom_'),
    'wallscan_shared_489ac_': (0x6dfac, 'maskwallscan_choose_second_leading_top_'),
    'wallscan_shared_489b7_': (0x6dfb7, 'maskwallscan_read_lower_rows_'),
    'wallscan_shared_489cd_': (0x6dfcd, 'maskwallscan_choose_viewport_bottom_'),
    'wallscan_shared_489d1_': (0x6dfd1, 'maskwallscan_choose_second_common_trailing_top_'),
    'wallscan_shared_489de_': (0x6dfde, 'maskwallscan_test_group_leading_lane_3_'),
    'wallscan_shared_489f9_': (0x6dff9, 'maskwallscan_read_group_texture_table_'),
    'wallscan_shared_489fd_': (0x6dffd, 'maskwallscan_scale_group_texture_column_index_'),
    'wallscan_shared_48a00_': (0x6e000, 'maskwallscan_index_group_texture_table_'),
    'wallscan_shared_48a02_': (0x6e002, 'maskwallscan_read_group_texture_column_'),
    'wallscan_shared_48a0b_': (0x6e00b, 'maskwallscan_pan_group_texture_column_'),
    'wallscan_shared_48a11_': (0x6e011, 'maskwallscan_group_column_within_width_'),
    'wallscan_shared_48a15_': (0x6e015, 'maskwallscan_test_group_texture_mask_'),
    'wallscan_shared_48a1c_': (0x6e01c, 'maskwallscan_prepare_group_texture_division_'),
    'wallscan_shared_48a29_': (0x6e029, 'maskwallscan_group_texture_remainder_'),
    'wallscan_shared_48a2d_': (0x6e02d, 'maskwallscan_mask_group_texture_column_'),
    'wallscan_shared_48a2f_': (0x6e02f, 'maskwallscan_test_group_texture_row_shift_'),
    'wallscan_shared_48a36_': (0x6e036, 'maskwallscan_multiply_group_texture_offset_'),
    'wallscan_shared_48a3d_': (0x6e03d, 'maskwallscan_read_group_texture_shift_'),
    'wallscan_shared_48a41_': (0x6e041, 'maskwallscan_shift_group_texture_offset_'),
    'wallscan_shared_48a43_': (0x6e043, 'maskwallscan_group_texture_base_'),
    'wallscan_shared_48a5c_': (0x6e05c, 'maskwallscan_read_group_depth_table_'),
    'wallscan_shared_48a60_': (0x6e060, 'maskwallscan_scale_group_depth_column_index_'),
    'wallscan_shared_48a63_': (0x6e063, 'maskwallscan_index_group_depth_table_'),
    'wallscan_shared_48a65_': (0x6e065, 'maskwallscan_read_group_depth_'),
    'wallscan_shared_48a6e_': (0x6e06e, 'maskwallscan_scale_group_depth_'),
    'wallscan_shared_48a8e_': (0x6e08e, 'maskwallscan_offset_group_vertical_origin_'),
    'wallscan_shared_48a9d_': (0x6e09d, 'maskwallscan_read_group_step_'),
    'wallscan_shared_48aac_': (0x6e0ac, 'maskwallscan_clear_group_mask_high_'),
    'wallscan_shared_48abb_': (0x6e0bb, 'maskwallscan_read_raster_column_'),
    'wallscan_shared_48ac8_': (0x6e0c8, 'maskwallscan_read_first_group_shade_'),
    'wallscan_shared_48adc_': (0x6e0dc, 'maskwallscan_lookup_left_group_shade_'),
    'wallscan_shared_48ae3_': (0x6e0e3, 'maskwallscan_scale_first_inner_group_shade_'),
    'wallscan_shared_48aee_': (0x6e0ee, 'maskwallscan_combine_final_palette_address_'),
    'wallscan_shared_48af0_': (0x6e0f0, 'maskwallscan_read_raster_column_'),
    'wallscan_shared_48b05_': (0x6e105, 'maskwallscan_read_first_group_shade_'),
    'wallscan_shared_48b19_': (0x6e119, 'maskwallscan_lookup_left_group_shade_'),
    'wallscan_shared_48b20_': (0x6e120, 'maskwallscan_compare_outer_group_shades_'),
    'wallscan_shared_48b3e_': (0x6e13e, 'maskwallscan_normalize_group_edge_mask_'),
    'wallscan_shared_48b45_': (0x6e145, 'maskwallscan_share_group_shade_'),
    'wallscan_shared_48b56_': (0x6e156, 'maskwallscan_read_raster_column_'),
    'wallscan_shared_48b5e_': (0x6e15e, 'maskwallscan_read_group_depth_table_'),
    'wallscan_shared_48b67_': (0x6e167, 'maskwallscan_read_first_inner_group_shade_'),
    'wallscan_shared_48b7b_': (0x6e17b, 'maskwallscan_lookup_first_inner_group_shade_'),
    'wallscan_shared_48b82_': (0x6e182, 'maskwallscan_scale_first_inner_group_shade_'),
    'wallscan_shared_48b89_': (0x6e189, 'maskwallscan_combine_final_palette_address_'),
    'wallscan_shared_48b93_': (0x6e193, 'maskwallscan_double_first_index_'),
    'wallscan_shared_48ba2_': (0x6e1a2, 'maskwallscan_read_first_inner_group_shade_'),
    'wallscan_shared_48bb6_': (0x6e1b6, 'maskwallscan_lookup_first_inner_group_shade_'),
    'wallscan_shared_48bbd_': (0x6e1bd, 'maskwallscan_publish_second_group_inner_shade_'),
    'wallscan_shared_48bd0_': (0x6e1d0, 'maskwallscan_read_group_leading_lane_3_'),
    'wallscan_shared_48bd4_': (0x6e1d4, 'maskwallscan_compare_leading_trailing_top_'),
    'wallscan_shared_48bd8_': (0x6e1d8, 'maskwallscan_choose_first_trailing_top_'),
    'wallscan_shared_48bda_': (0x6e1da, 'maskwallscan_read_first_raster_row_'),
    'wallscan_shared_48be5_': (0x6e1e5, 'maskwallscan_choose_second_leading_bottom_'),
    'wallscan_shared_48be7_': (0x6e1e7, 'maskwallscan_compare_leading_trailing_top_'),
    'wallscan_shared_48beb_': (0x6e1eb, 'maskwallscan_read_first_raster_row_'),
    'wallscan_shared_48bf2_': (0x6e1f2, 'maskwallscan_trailing_first_lane_has_rows_'),
    'wallscan_shared_48bf6_': (0x6e1f6, 'maskwallscan_choose_second_common_trailing_top_'),
    'wallscan_shared_48c06_': (0x6e206, 'maskwallscan_choose_second_leading_top_'),
    'wallscan_shared_48c0c_': (0x6e20c, 'maskwallscan_retain_common_top_'),
    'wallscan_shared_48c0e_': (0x6e20e, 'maskwallscan_read_trailing_lane_2_bottom_'),
    'wallscan_shared_48c16_': (0x6e216, 'maskwallscan_choose_first_trailing_top_'),
    'wallscan_shared_48c1c_': (0x6e21c, 'maskwallscan_bottom_leading_compare_'),
    'wallscan_shared_48c28_': (0x6e228, 'maskwallscan_choose_second_leading_bottom_'),
    'wallscan_shared_48c2a_': (0x6e22a, 'maskwallscan_compare_leading_trailing_top_'),
    'wallscan_shared_48c2e_': (0x6e22e, 'maskwallscan_select_common_leading_bottom_'),
    'wallscan_shared_48c3a_': (0x6e23a, 'maskwallscan_choose_second_common_trailing_top_'),
    'wallscan_shared_48c3e_': (0x6e23e, 'maskwallscan_select_common_trailing_bottom_'),
    'wallscan_shared_48c4a_': (0x6e24a, 'maskwallscan_choose_second_common_trailing_bottom_'),
    'wallscan_shared_48c58_': (0x6e258, 'maskwallscan_test_shared_rows_'),
    'wallscan_shared_48c66_': (0x6e266, 'maskwallscan_normalize_group_lane_0_clip_bit_'),
    'wallscan_shared_48c6d_': (0x6e26d, 'maskwallscan_read_first_raster_row_'),
    'wallscan_shared_48ca5_': (0x6e2a5, 'maskwallscan_normalize_group_lane_0_clip_bit_'),
    'wallscan_shared_48cac_': (0x6e2ac, 'maskwallscan_draw_fallback_lane_1_'),
    'wallscan_shared_48cea_': (0x6e2ea, 'maskwallscan_normalize_group_lane_1_clip_bit_'),
    'wallscan_shared_48cf1_': (0x6e2f1, 'maskwallscan_draw_fallback_lane_2_'),
    'wallscan_shared_48d2d_': (0x6e32d, 'maskwallscan_normalize_group_lane_2_clip_bit_'),
    'wallscan_shared_48d38_': (0x6e338, 'maskwallscan_draw_fallback_lane_3_'),
    'wallscan_shared_48d72_': (0x6e372, 'maskwallscan_test_group_leading_lane_0_'),
    'wallscan_shared_48daf_': (0x6e3af, 'maskwallscan_test_group_leading_lane_1_'),
    'wallscan_shared_48dc7_': (0x6e3c7, 'maskwallscan_choose_second_common_trailing_bottom_'),
    'wallscan_shared_48ded_': (0x6e3ed, 'maskwallscan_test_group_leading_lane_2_'),
    'wallscan_shared_48dff_': (0x6e3ff, 'maskwallscan_remainder_reuse_49bfc_'),
    'wallscan_shared_48e2d_': (0x6e42d, 'maskwallscan_read_group_leading_lane_3_'),
    'wallscan_shared_48e31_': (0x6e431, 'maskwallscan_test_group_leading_lane_3_'),
    'wallscan_shared_48e3f_': (0x6e43f, 'maskwallscan_remainder_reuse_49bfc_'),
    'wallscan_shared_48e6d_': (0x6e46d, 'maskwallscan_read_shared_band_bottom_'),
    'wallscan_shared_48e71_': (0x6e471, 'maskwallscan_test_group_leading_lane_3_'),
    'wallscan_shared_48e8c_': (0x6e48c, 'maskwallscan_read_trailing_band_bottom_'),
    'wallscan_shared_48e90_': (0x6e490, 'maskwallscan_read_trailing_band_destination_'),
    'wallscan_shared_48e94_': (0x6e494, 'maskwallscan_stage_first_trailing_lane_'),
    'wallscan_shared_48ea3_': (0x6e4a3, 'maskwallscan_place_trailing_row_destination_'),
    'wallscan_shared_48ea5_': (0x6e4a5, 'maskwallscan_trailing_first_lane_has_rows_'),
    'wallscan_shared_48ea9_': (0x6e4a9, 'maskwallscan_draw_first_trailing_lane_'),
    'wallscan_shared_48ed0_': (0x6e4d0, 'maskwallscan_test_trailing_lane_1_'),
    'wallscan_shared_48f02_': (0x6e502, 'maskwallscan_read_trailing_lane_2_bottom_'),
    'wallscan_shared_48f06_': (0x6e506, 'maskwallscan_test_trailing_lane_2_'),
    'wallscan_shared_48f0c_': (0x6e50c, 'maskwallscan_draw_trailing_lane_2_'),
    'wallscan_shared_48f34_': (0x6e534, 'maskwallscan_read_trailing_lane_3_bottom_'),
    'wallscan_shared_48f38_': (0x6e538, 'maskwallscan_test_trailing_lane_2_'),
    'wallscan_shared_48f3e_': (0x6e53e, 'maskwallscan_draw_trailing_lane_3_'),
    'wallscan_shared_48f66_': (0x6e566, 'maskwallscan_advance_masked_group_'),
    'wallscan_shared_48f82_': (0x6e582, 'maskwallscan_fits_masked_group_'),
    'wallscan_shared_48fa1_': (0x6e5a1, 'maskwallscan_double_first_index_'),
    'wallscan_shared_48fb4_': (0x6e5b4, 'maskwallscan_remainder_reuse_49bfc_'),
    'wallscan_shared_48fb8_': (0x6e5b8, 'maskwallscan_choose_second_common_trailing_bottom_'),
    'wallscan_shared_48fbe_': (0x6e5be, 'maskwallscan_remainder_reuse_49be1_'),
    'wallscan_shared_48fc6_': (0x6e5c6, 'maskwallscan_double_first_index_'),
    'wallscan_shared_48fd9_': (0x6e5d9, 'maskwallscan_remainder_reuse_49bfc_'),
    'wallscan_shared_48fdd_': (0x6e5dd, 'maskwallscan_choose_second_common_leading_bottom_'),
    'wallscan_shared_48fe0_': (0x6e5e0, 'maskwallscan_publish_final_clip_'),
    'wallscan_shared_4900f_': (0x6e60f, 'maskwallscan_lookup_final_shade_'),
    'wallscan_shared_49016_': (0x6e616, 'maskwallscan_remainder_reuse_49c65_'),
    'wallscan_shared_49021_': (0x6e621, 'maskwallscan_combine_final_palette_address_'),
    'wallscan_shared_4903e_': (0x6e63e, 'maskwallscan_compare_leading_trailing_bottom_'),
    'wallscan_shared_49042_': (0x6e642, 'maskwallscan_remainder_reuse_49c90_'),
    'wallscan_shared_49049_': (0x6e649, 'maskwallscan_choose_first_trailing_bottom_'),
    'wallscan_shared_49054_': (0x6e654, 'maskwallscan_remainder_reuse_49ca3_'),
    'wallscan_shared_49066_': (0x6e666, 'maskwallscan_remainder_reuse_49cb1_'),
    'wallscan_shared_49071_': (0x6e671, 'maskwallscan_read_final_texture_offset_'),
    'wallscan_shared_49080_': (0x6e680, 'maskwallscan_remainder_reuse_49ccb_'),
    'wallscan_shared_49084_': (0x6e684, 'maskwallscan_remainder_reuse_49ccf_'),
    'wallscan_shared_4908a_': (0x6e68a, 'maskwallscan_remainder_reuse_49cd5_'),
    'wallscan_shared_490ad_': (0x6e6ad, 'maskwallscan_read_first_raster_row_'),
    'wallscan_shared_490dd_': (0x6e6dd, 'maskwallscan_read_first_raster_row_'),
    'wallscan_shared_490f4_': (0x6e6f4, 'maskwallscan_read_final_texture_offset_'),
    'wallscan_shared_4910b_': (0x6e70b, 'maskwallscan_select_group_viewport_top_'),
    'wallscan_shared_4911a_': (0x6e71a, 'maskwallscan_read_trailing_band_destination_'),
    'wallscan_shared_49129_': (0x6e729, 'maskwallscan_remainder_reuse_49d6f_'),
    'wallscan_shared_49137_': (0x6e737, 'maskwallscan_remainder_reuse_49d7d_'),
    'wallscan_shared_49144_': (0x6e744, 'maskwallscan_remainder_reuse_49d8a_'),
    'wallscan_shared_4914e_': (0x6e74e, 'maskwallscan_test_final_wall_lane_wrap_'),
    'wallscan_shared_49158_': (0x6e758, 'maskwallscan_read_wall_plane_port_'),
    'wallscan_shared_4915d_': (0x6e75d, 'maskwallscan_remainder_reuse_49d8a_'),
    'wallscan_shared_49169_': (0x6e769, 'maskwallscan_save_wall_lane_start_'),
    'wallscan_shared_4916d_': (0x6e76d, 'maskwallscan_test_wall_planar_step_'),
}
for _wall_name, (_wall_raw, _mask_name) in WALLSCAN_SHARED_C.items():
    LEAVES[_wall_name] = (_wall_raw, LEAVES[_mask_name][1])
    LEAF_CODE_SLICES[_wall_name] = LEAF_CODE_SLICES[_mask_name]


# Additional opaque-wall placements within verified masked-wall C slices.
WALLSCAN_SHARED_C_SUBSLICES = {
    'wallscan_shared_4866c_': (0x6dc6c, 'maskwallscan_configure_planar_lanes_', 0, 26),
    'wallscan_shared_4868a_': (0x6dc8a, 'maskwallscan_configure_planar_lanes_', 30, 18),
    'wallscan_shared_4875b_': (0x6dd5b, 'maskwallscan_configure_masked_rasterizer_', 0, 23),
    'wallscan_shared_48836_': (0x6de36, 'maskwallscan_read_final_depth_and_shade_', 4, 10),
    'wallscan_shared_4890b_': (0x6df0b, 'maskwallscan_record_start_texel_', 35, 14),
    'wallscan_shared_48934_': (0x6df34, 'maskwallscan_draw_group_leading_lane_0_', 32, 12),
    'wallscan_shared_48af4_': (0x6e0f4, 'maskwallscan_stage_group_first_inner_column_', 8, 11),
    'wallscan_shared_48b95_': (0x6e195, 'maskwallscan_publish_left_group_shade_', 17, 7),
    'wallscan_shared_48c70_': (0x6e270, 'maskwallscan_draw_fallback_lane_0_', 3, 42),
    'wallscan_shared_48d79_': (0x6e379, 'maskwallscan_draw_group_leading_lane_0_', 0, 44),
    'wallscan_shared_48db7_': (0x6e3b7, 'maskwallscan_draw_group_leading_lane_1_', 0, 16),
    'wallscan_shared_48dc9_': (0x6e3c9, 'maskwallscan_draw_group_leading_lane_1_', 18, 26),
    'wallscan_shared_48df5_': (0x6e3f5, 'maskwallscan_draw_group_leading_lane_2_', 0, 10),
    'wallscan_shared_48e01_': (0x6e401, 'maskwallscan_draw_group_leading_lane_2_', 12, 34),
    'wallscan_shared_48e35_': (0x6e435, 'maskwallscan_draw_group_leading_lane_3_', 0, 10),
    'wallscan_shared_48e41_': (0x6e441, 'maskwallscan_draw_group_leading_lane_3_', 12, 34),
    'wallscan_shared_48e75_': (0x6e475, 'maskwallscan_draw_shared_wall_band_', 0, 18),
    'wallscan_shared_48eda_': (0x6e4da, 'maskwallscan_draw_trailing_lane_1_', 0, 35),
    'wallscan_shared_48fef_': (0x6e5ef, 'maskwallscan_read_final_depth_and_shade_', 0, 8),
    'wallscan_shared_490b2_': (0x6e6b2, 'maskwallscan_prepare_final_vertical_position_', 5, 10),
    'wallscan_shared_490cf_': (0x6e6cf, 'maskwallscan_record_start_texel_', 35, 14),
}
for _wall_name, (_wall_raw, _mask_name, _wall_offset, _wall_size) in WALLSCAN_SHARED_C_SUBSLICES.items():
    _wall_public, _wall_begin, _wall_end, _wall_total = LEAF_CODE_SLICES[_mask_name]
    _wall_begin += _wall_offset
    LEAVES[_wall_name] = (_wall_raw, _wall_size)
    LEAF_CODE_SLICES[_wall_name] = (_wall_public, _wall_begin, _wall_begin + _wall_size, _wall_total)
FUNCTION_ADDRESSES["setupvlineasm_"] = 0x742d0
LEAVES.update({
    'wallscan_save_planar_lane_': (0x6dc86, 4),
    'wallscan_read_planar_lane_': (0x6dcbf, 4),
    'wallscan_setup_opaque_rasterizer_': (0x6dd72, 5),
})
LEAF_CODE_SLICES.update({
    'wallscan_save_planar_lane_': ('save_opaque_first_lane_', 6, 10, 15),
    'wallscan_read_planar_lane_': ('read_opaque_first_lane_', 6, 10, 15),
    'wallscan_setup_opaque_rasterizer_': ('setup_opaque_wall_columns_', 5, 10, 16),
})
LEAF_CONTEXT_SHA256.update({
    'save_opaque_first_lane_': '38dee8a48bba98c265fe978df2082b3138d73a33decdbb4cd4a08522ed6c0173',
    'read_opaque_first_lane_': '7b791eb2b151a62314a085e109d15c88cec4fc96f069907e3fa2527e787af564',
    'setup_opaque_wall_columns_': 'a7535867b4434f99b0744b30bd12cd10237032fbe1621dc5d7677cbbfb35a266',
})
LEAF_CONTEXT_FIXUPS.update({
    'setup_opaque_wall_columns_': {6: ('setupvlineasm_', True, 0)},
})
opaque_wall_setup_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 36, 4, 9, True, [1, 2], [2, 1], 0, 'setupvlineasm_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'save_opaque_first_lane_',
    'read_opaque_first_lane_',
    'setup_opaque_wall_columns_',
), opaque_wall_setup_records))


FUNCTION_ADDRESSES.update({"vlineasm1_": 0x74340, "prevlineasm1_": 0x74320, "vlineasm4_": 0x74510})
LEAVES.update({
    'wallscan_reset_clip_column_': (0x6dd77, 8),
    'wallscan_clip_column_open_': (0x6dd83, 16),
    'wallscan_clip_column_in_range_': (0x6dd95, 4),
    'wallscan_linear_column_address_': (0x6ddd0, 14),
    'wallscan_initial_top_row_': (0x6dde6, 15),
    'wallscan_sign_initial_top_row_': (0x6ddfd, 1),
    'wallscan_initial_bottom_row_': (0x6de0b, 15),
    'wallscan_sign_initial_bottom_row_': (0x6de22, 1),
    'wallscan_save_initial_bottom_': (0x6de26, 6),
    'wallscan_first_group_column_': (0x6df7e, 3),
    'wallscan_reset_group_mask_': (0x6df81, 9),
    'wallscan_group_top_pointer_': (0x6df93, 5),
    'wallscan_read_group_top_': (0x6df98, 14),
    'wallscan_sign_group_top_': (0x6dfae, 3),
    'wallscan_group_bottom_column_': (0x6dfb1, 3),
    'wallscan_group_bottom_pointer_': (0x6dfbb, 2),
    'wallscan_read_group_bottom_': (0x6dfbd, 14),
    'wallscan_sign_group_bottom_': (0x6dfd3, 3),
    'wallscan_mark_group_lane_hidden_': (0x6dfe2, 16),
    'wallscan_test_group_lanes_': (0x6e0a4, 2),
    'wallscan_remainder_top_row_': (0x6e5a3, 15),
    'wallscan_sign_remainder_top_row_': (0x6e5ba, 1),
    'wallscan_remainder_bottom_row_': (0x6e5c8, 15),
    'wallscan_sign_remainder_bottom_row_': (0x6e5df, 1),
})
LEAF_CODE_SLICES.update({
    'wallscan_reset_clip_column_': ('reset_opaque_clip_column_', 6, 14, 19),
    'wallscan_clip_column_open_': ('opaque_viewport_column_open_', 1, 17, 27),
    'wallscan_clip_column_in_range_': ('opaque_clip_column_in_range_', 6, 10, 23),
    'wallscan_linear_column_address_': ('locate_opaque_linear_column_', 2, 16, 19),
    'wallscan_initial_top_row_': ('opaque_single_top_', 3, 18, 30),
    'wallscan_sign_initial_top_row_': ('sign_opaque_clip_row_', 0, 1, 2),
    'wallscan_initial_bottom_row_': ('opaque_single_bottom_', 3, 18, 30),
    'wallscan_sign_initial_bottom_row_': ('sign_opaque_clip_row_', 0, 1, 2),
    'wallscan_save_initial_bottom_': ('save_single_opaque_bottom_', 6, 12, 17),
    'wallscan_first_group_column_': ('first_opaque_group_column_', 0, 3, 4),
    'wallscan_reset_group_mask_': ('reset_opaque_group_mask_', 7, 16, 22),
    'wallscan_group_top_pointer_': ('opaque_group_row_pointer_', 1, 6, 8),
    'wallscan_read_group_top_': ('read_opaque_group_top_', 2, 16, 27),
    'wallscan_sign_group_top_': ('stage_group_clip_row_', 0, 3, 4),
    'wallscan_group_bottom_column_': ('opaque_group_row_pointer_', 1, 4, 8),
    'wallscan_group_bottom_pointer_': ('move_opaque_group_row_pointer_', 0, 2, 3),
    'wallscan_read_group_bottom_': ('read_opaque_group_bottom_', 2, 16, 27),
    'wallscan_sign_group_bottom_': ('stage_group_clip_row_', 0, 3, 4),
    'wallscan_mark_group_lane_hidden_': ('mark_opaque_group_lane_hidden_', 7, 23, 29),
    'wallscan_test_group_lanes_': ('opaque_group_has_lanes_', 0, 2, 11),
    'wallscan_remainder_top_row_': ('opaque_remaining_top_', 3, 18, 30),
    'wallscan_sign_remainder_top_row_': ('sign_opaque_clip_row_', 0, 1, 2),
    'wallscan_remainder_bottom_row_': ('opaque_remaining_bottom_', 3, 18, 23),
    'wallscan_sign_remainder_bottom_row_': ('sign_opaque_clip_row_', 0, 1, 2),
})
LEAF_CONTEXT_SHA256.update({
    'reset_opaque_clip_column_': 'd19cec413f6c0a84c903f7c93c968f001b614e757b52f8a642df627fdaee0dd0',
    'opaque_viewport_column_open_': '508b75f202cbf7d66b833b1f1d74d314ab3a1789b152fbab5aa12569077c1eb1',
    'opaque_clip_column_in_range_': '280b5a427504b8fc267fc7afa684cb9e0361facbb1075693629599e2a19cfb0a',
    'locate_opaque_linear_column_': '0b491e64cbe7d62b5898ae15137d5b0d97cd79d35d89de4fab7764a839bb2171',
    'opaque_single_top_': 'b271170ebd26f2b1b0c92b08790c96f1466a34fef741be4aa560d1e2dd7c5e9e',
    'opaque_single_bottom_': '4ddfaa4e516a1a07def2959b4d3ac77e08dc0dded0d2b7c785e7ff6e5a717a34',
    'opaque_remaining_top_': '648dc45a7f5443ec31a6a0c6f86d29feb8337ac5d2d47c2cb6f9dcfd8454db77',
    'opaque_remaining_bottom_': '75f5a64be6fba248d371d1ed15bb2f5b433d7e81c1f695c771e290a21ffdc705',
    'sign_opaque_clip_row_': '2e1de1c225c33e424eaa39eef551d8cfafc77487cae0597511055b9ab4f65410',
    'save_single_opaque_bottom_': '9dcac9a0b788f06ef39257ec01a79c43b98cd52eefd6e47c711f033eddcab080',
    'first_opaque_group_column_': '9bf2356009bcb0c7c10a2497731f2ccea55af337cc5333413d7df2b8d252da3a',
    'reset_opaque_group_mask_': '2fc132d2c8d46d7b5e34918e0ce8695353267a2d3cf698b4f050cded70f53221',
    'opaque_group_row_pointer_': '90c831afb362cec32341b5981595ff8c3023a3bd35f3128513fe3a09854dafa3',
    'move_opaque_group_row_pointer_': 'b4b8983a37f0fdd285cebf25e4ba5d2cee1b87c2642de3710f03843e8e564a8a',
    'read_opaque_group_top_': '869ad94d2bab70aaaa50e18e522c1a66fe50122a35faeff6380d100379a8abf9',
    'read_opaque_group_bottom_': '26a2cb78e84ddb0809c9502b5e067fdf01c6934d80207f22d03262436deceae7',
    'stage_group_clip_row_': 'd2dc17c390edcb0e55e55f2fc9583f7bc78fbfff7a9305136793d9d6d76d1e8f',
    'mark_opaque_group_lane_hidden_': '7a574df44ea618407261e791be340fca283163f05d4fecaaddd9b747218d553f',
    'opaque_group_has_lanes_': 'a6b5d09fb042ee136d82aca51c4a02aab9233992a41b058222c71fb45125ae2a',
})
LEAF_CONTEXT_FIXUPS.update({
    'opaque_viewport_column_open_': {5: ('_upper_plane_edge', False, 0), 13: ('_lower_clip_edge', False, 0)},
    'locate_opaque_linear_column_': {4: ('_frameplace', False, 0), 10: ('_viewoffset', False, 0)},
    'opaque_single_top_': {8: ('_upper_plane_edge', False, 0)},
    'opaque_single_bottom_': {8: ('_lower_clip_edge', False, 0)},
    'opaque_remaining_top_': {8: ('_upper_plane_edge', False, 0)},
    'opaque_remaining_bottom_': {8: ('_lower_clip_edge', False, 0)},
    'read_opaque_group_top_': {5: ('_upper_plane_edge', False, 0)},
    'read_opaque_group_bottom_': {5: ('_lower_clip_edge', False, 0)},
    'mark_opaque_group_lane_hidden_': {13: ('_pow2char', False, 0)},
})
opaque_wall_clip_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 24, 4, 9, False, [1, 2], [2, 1], 0, '_upper_plane_edge'],
        [1, 32, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 73, 4, 9, False, [1, 2], [2, 3], 0, '_frameplace'],
        [1, 79, 4, 9, False, [1, 2], [2, 4], 0, '_viewoffset'],
        [1, 96, 4, 9, False, [1, 2], [2, 1], 0, '_upper_plane_edge'],
        [1, 126, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 156, 4, 9, False, [1, 2], [2, 1], 0, '_upper_plane_edge'],
        [1, 186, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 262, 4, 9, False, [1, 2], [2, 1], 0, '_upper_plane_edge'],
        [1, 289, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 328, 4, 9, False, [1, 2], [2, 5], 0, '_pow2char'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'reset_opaque_clip_column_',
    'opaque_viewport_column_open_',
    'opaque_clip_column_in_range_',
    'locate_opaque_linear_column_',
    'opaque_single_top_',
    'opaque_single_bottom_',
    'opaque_remaining_top_',
    'opaque_remaining_bottom_',
    'sign_opaque_clip_row_',
    'save_single_opaque_bottom_',
    'first_opaque_group_column_',
    'reset_opaque_group_mask_',
    'opaque_group_row_pointer_',
    'move_opaque_group_row_pointer_',
    'read_opaque_group_top_',
    'read_opaque_group_bottom_',
    'stage_group_clip_row_',
    'mark_opaque_group_lane_hidden_',
    'opaque_group_has_lanes_',
), opaque_wall_clip_records))
LEAVES.update({
    'wallscan_read_column_shade_': (0x6de40, 9),
    'wallscan_stage_texture_x_': (0x6de69, 22),
    'wallscan_wrap_texture_x_': (0x6de97, 10),
    'wallscan_scale_texture_offset_': (0x6deb1, 8),
    'wallscan_record_vertical_step_': (0x6dec9, 31),
    'wallscan_stage_vertical_position_': (0x6deeb, 32),
    'wallscan_read_texture_base_': (0x6df1c, 13),
    'wallscan_read_raster_row_offset_': (0x6df29, 7),
    'wallscan_add_texture_base_': (0x6df30, 2),
    'wallscan_wrap_remainder_texture_x_': (0x6e65c, 10),
    'wallscan_scale_remainder_texture_offset_': (0x6e676, 8),
    'wallscan_record_remainder_vertical_step_': (0x6e68e, 31),
    'wallscan_draw_first_opaque_column_': (0x6df42, 5),
    'wallscan_draw_remainder_opaque_column_': (0x6e70d, 5),
    'wallscan_draw_fallback_0_short_opaque_column_': (0x6e29a, 5),
    'wallscan_draw_fallback_1_short_opaque_column_': (0x6e2df, 5),
    'wallscan_draw_fallback_2_short_opaque_column_': (0x6e322, 5),
    'wallscan_draw_trailing_0_short_opaque_column_': (0x6e4cb, 5),
    'wallscan_draw_trailing_1_short_opaque_column_': (0x6e4fd, 5),
    'wallscan_draw_trailing_2_short_opaque_column_': (0x6e52f, 5),
    'wallscan_draw_trailing_3_short_opaque_column_': (0x6e561, 5),
    'wallscan_draw_leading_opaque_lane_0_': (0x6e3a5, 10),
    'wallscan_draw_leading_opaque_lane_1_': (0x6e3e3, 10),
    'wallscan_draw_leading_opaque_lane_2_': (0x6e423, 10),
    'wallscan_draw_leading_opaque_lane_3_': (0x6e463, 10),
    'wallscan_draw_shared_opaque_rows_': (0x6e487, 5),
})
LEAF_CODE_SLICES.update({
    'wallscan_read_column_shade_': ('read_opaque_column_shade_', 1, 10, 12),
    'wallscan_stage_texture_x_': ('stage_opaque_texture_x_', 8, 30, 45),
    'wallscan_wrap_texture_x_': ('wrap_opaque_texture_x_', 1, 11, 13),
    'wallscan_scale_texture_offset_': ('scale_opaque_texture_offset_', 0, 8, 9),
    'wallscan_record_vertical_step_': ('record_opaque_vertical_step_', 9, 40, 48),
    'wallscan_stage_vertical_position_': ('stage_opaque_raster_position_', 10, 42, 51),
    'wallscan_read_texture_base_': ('stage_opaque_texture_base_', 3, 16, 22),
    'wallscan_read_raster_row_offset_': ('opaque_row_screen_offset_', 0, 7, 8),
    'wallscan_add_texture_base_': ('stage_opaque_texture_base_', 16, 18, 22),
    'wallscan_wrap_remainder_texture_x_': ('wrap_opaque_remainder_texture_x_', 1, 11, 13),
    'wallscan_scale_remainder_texture_offset_': ('scale_opaque_texture_offset_', 0, 8, 9),
    'wallscan_record_remainder_vertical_step_': ('record_opaque_vertical_step_', 9, 40, 48),
    'wallscan_draw_first_opaque_column_': ('draw_opaque_column_', 4, 9, 14),
    'wallscan_draw_remainder_opaque_column_': ('draw_opaque_column_', 4, 9, 14),
    'wallscan_draw_fallback_0_short_opaque_column_': ('draw_short_opaque_column_', 4, 9, 14),
    'wallscan_draw_fallback_1_short_opaque_column_': ('draw_short_opaque_column_', 4, 9, 14),
    'wallscan_draw_fallback_2_short_opaque_column_': ('draw_short_opaque_column_', 4, 9, 14),
    'wallscan_draw_trailing_0_short_opaque_column_': ('draw_short_opaque_column_', 4, 9, 14),
    'wallscan_draw_trailing_1_short_opaque_column_': ('draw_short_opaque_column_', 4, 9, 14),
    'wallscan_draw_trailing_2_short_opaque_column_': ('draw_short_opaque_column_', 4, 9, 14),
    'wallscan_draw_trailing_3_short_opaque_column_': ('draw_short_opaque_column_', 4, 9, 14),
    'wallscan_draw_leading_opaque_lane_0_': ('draw_opaque_leading_lane_0_', 4, 14, 19),
    'wallscan_draw_leading_opaque_lane_1_': ('draw_opaque_leading_lane_1_', 4, 14, 19),
    'wallscan_draw_leading_opaque_lane_2_': ('draw_opaque_leading_lane_2_', 4, 14, 19),
    'wallscan_draw_leading_opaque_lane_3_': ('draw_opaque_leading_lane_3_', 4, 14, 19),
    'wallscan_draw_shared_opaque_rows_': ('draw_opaque_shared_rows_', 5, 10, 15),
})
LEAF_CONTEXT_SHA256.update({
    'read_opaque_column_shade_': 'cf7df99f558596ed1bd980d2b280b2498f094d2c607ff09eb1e626fc9e2d37f6',
    'stage_opaque_texture_x_': '4fb2e95d5700a04eff4a5bb32626029028780387f488efaedd86ffa5cd5c3c59',
    'wrap_opaque_texture_x_': '3a318c4b8f2d012592f0653b87575fcf735175c0059fec1fa629a038fd2d552d',
    'wrap_opaque_remainder_texture_x_': '6fb45f91da052d2cf546ce7543a20e42824ef4edc2b88e2e1ca4b4ef05aa4fca',
    'scale_opaque_texture_offset_': 'ad8e17b93716ef99fbc37725b8bd5a3d5e619c8b95e23a47498cc923ed29ad8a',
    'record_opaque_vertical_step_': 'c502ddd4ba0329a21032ac3b0f35023304fe00f03cf786d780668a0321dd6af6',
    'stage_opaque_raster_position_': 'cfbaaaed3b33250c3e3af03e582512e93a2a7d2ad6b5d6c302768b8de51112ba',
    'opaque_row_screen_offset_': '3da6b8850295476f978ef50215aff21a6df73c91a5464c046d3f77177cf11b71',
    'stage_opaque_texture_base_': 'dbddb1b0acf7057f0349938beddb1879aee55c9db79fd900636ea4fba94b9630',
    'draw_opaque_column_': '214da7f5c56f1c1faddab6834c72244c1299b37a67121780b25b8d7f5919631b',
    'draw_short_opaque_column_': '214da7f5c56f1c1faddab6834c72244c1299b37a67121780b25b8d7f5919631b',
    'draw_opaque_leading_lane_0_': 'b616ba24105dfc86bfc28879fbd5e8e09e1dbf391e470635f5e17f8de4c59108',
    'draw_opaque_leading_lane_1_': '563c99463aadf14b919e0de456d1de66f1cb07bd74e60075eab0f0c3538b380e',
    'draw_opaque_leading_lane_2_': 'e30e4a2bf0307f71863da42c8877712c3c389ca277d9672c08669e7950d842d9',
    'draw_opaque_leading_lane_3_': 'c5052082c696c8146c49f0c702ead87522b2471dc7ed10c6544d640cc5fce80c',
    'draw_opaque_shared_rows_': 'f4ebc764607f1101883915b24771ee1cab773392439516f848375afa1c2b9d1b',
})
LEAF_CONTEXT_FIXUPS.update({
    'read_opaque_column_shade_': {6: ('_globalshade', False, 0)},
    'stage_opaque_texture_x_': {10: ('_globalxpanning', False, 0), 24: ('_raster_texture_offset', False, 0)},
    'wrap_opaque_texture_x_': {7: ('_raster_texture_offset', False, 0)},
    'wrap_opaque_remainder_texture_x_': {7: ('_raster_texture_offset', False, 0)},
    'scale_opaque_texture_offset_': {4: ('_raster_texture_offset', False, 0)},
    'record_opaque_vertical_step_': {20: ('_globalyscale', False, 0), 31: ('_globalhoriz', False, 0), 36: ('_raster_increment', False, 0)},
    'stage_opaque_raster_position_': {14: ('_raster_increment', False, 0), 24: ('_globalzd', False, 0), 34: ('_raster_texture_offset', False, 0)},
    'opaque_row_screen_offset_': {3: ('_row_offset', False, 0)},
    'stage_opaque_texture_base_': {6: ('_waloff', False, 0), 12: ('_raster_position', False, 0)},
    'draw_opaque_column_': {5: ('vlineasm1_', True, 0)},
    'draw_short_opaque_column_': {5: ('prevlineasm1_', True, 0)},
    'draw_opaque_leading_lane_0_': {5: ('prevlineasm1_', True, 0), 10: ('_raster_group_positions', False, 0)},
    'draw_opaque_leading_lane_1_': {5: ('prevlineasm1_', True, 0), 10: ('_raster_group_positions', False, 4)},
    'draw_opaque_leading_lane_2_': {5: ('prevlineasm1_', True, 0), 10: ('_raster_group_positions', False, 8)},
    'draw_opaque_leading_lane_3_': {5: ('prevlineasm1_', True, 0), 10: ('_raster_group_positions', False, 12)},
    'draw_opaque_shared_rows_': {6: ('vlineasm4_', True, 0)},
})
opaque_wall_raster_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 6, 4, 9, False, [1, 2], [2, 1], 0, '_globalshade'],
        [1, 22, 4, 9, False, [1, 2], [2, 2], 0, '_globalxpanning'],
        [1, 36, 4, 9, False, [1, 2], [2, 3], 0, '_raster_texture_offset'],
        [1, 64, 4, 9, False, [1, 2], [2, 3], 0, '_raster_texture_offset'],
        [1, 77, 4, 9, False, [1, 2], [2, 3], 0, '_raster_texture_offset'],
        [1, 87, 4, 9, False, [1, 2], [2, 3], 0, '_raster_texture_offset'],
        [1, 112, 4, 9, False, [1, 2], [2, 4], 0, '_globalyscale'],
        [1, 123, 4, 9, False, [1, 2], [2, 5], 0, '_globalhoriz'],
        [1, 128, 4, 9, False, [1, 2], [2, 6], 0, '_raster_increment'],
        [1, 154, 4, 9, False, [1, 2], [2, 6], 0, '_raster_increment'],
        [1, 164, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 174, 4, 9, False, [1, 2], [2, 3], 0, '_raster_texture_offset'],
        [1, 194, 4, 9, False, [1, 2], [2, 8], 0, '_row_offset'],
        [1, 205, 4, 9, False, [1, 2], [2, 9], 0, '_waloff'],
        [1, 211, 4, 9, False, [1, 2], [2, 10], 0, '_raster_position'],
        [1, 226, 4, 9, True, [1, 2], [2, 11], 0, 'vlineasm1_'],
        [1, 240, 4, 9, True, [1, 2], [2, 12], 0, 'prevlineasm1_'],
        [1, 254, 4, 9, True, [1, 2], [2, 12], 0, 'prevlineasm1_'],
        [1, 259, 4, 9, False, [1, 2], [2, 13], 0, '_raster_group_positions'],
        [1, 273, 4, 9, True, [1, 2], [2, 12], 0, 'prevlineasm1_'],
        [1, 278, 4, 9, False, [1, 2], [2, 13], 0, '_raster_group_positions'],
        [1, 292, 4, 9, True, [1, 2], [2, 12], 0, 'prevlineasm1_'],
        [1, 297, 4, 9, False, [1, 2], [2, 13], 0, '_raster_group_positions'],
        [1, 311, 4, 9, True, [1, 2], [2, 12], 0, 'prevlineasm1_'],
        [1, 316, 4, 9, False, [1, 2], [2, 13], 0, '_raster_group_positions'],
        [1, 331, 4, 9, True, [1, 2], [2, 14], 0, 'vlineasm4_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'read_opaque_column_shade_',
    'stage_opaque_texture_x_',
    'wrap_opaque_texture_x_',
    'wrap_opaque_remainder_texture_x_',
    'scale_opaque_texture_offset_',
    'record_opaque_vertical_step_',
    'stage_opaque_raster_position_',
    'opaque_row_screen_offset_',
    'stage_opaque_texture_base_',
    'draw_opaque_column_',
    'draw_short_opaque_column_',
    'draw_opaque_leading_lane_0_',
    'draw_opaque_leading_lane_1_',
    'draw_opaque_leading_lane_2_',
    'draw_opaque_leading_lane_3_',
    'draw_opaque_shared_rows_',
), opaque_wall_raster_records))


LEAVES.update({
    'wallscan_save_opaque_group_top_': (0x6dfb4, 3),
    'wallscan_make_opaque_group_bottom_inclusive_': (0x6dfd6, 1),
    'wallscan_save_opaque_group_bottom_': (0x6dfd7, 7),
    'wallscan_take_group_texture_column_': (0x6dff7, 2),
    'wallscan_store_group_texture_': (0x6e053, 7),
    'wallscan_take_group_depth_column_': (0x6e05a, 2),
    'wallscan_save_group_vertical_step_': (0x6e071, 13),
    'wallscan_read_relative_group_top_': (0x6e07e, 5),
    'wallscan_project_group_top_': (0x6e083, 11),
    'wallscan_publish_group_texel_position_': (0x6e096, 7),
    'wallscan_next_group_lane_': (0x6e0a1, 1),
    'wallscan_previous_group_column_': (0x6e0a2, 2),
    'wallscan_test_group_clip_mask_': (0x6e0ae, 7),
    'wallscan_index_first_group_depth_': (0x6e0bf, 9),
    'wallscan_read_group_distance_': (0x6e0ea, 4),
    'wallscan_store_left_palette_': (0x6e0ff, 6),
    'wallscan_test_group_outer_lanes_': (0x6e138, 6),
    'wallscan_index_first_inner_depth_': (0x6e15a, 4),
    'wallscan_offset_first_inner_depth_': (0x6e162, 5),
    'wallscan_read_second_inner_column_': (0x6e18b, 8),
    'wallscan_publish_first_inner_palette_': (0x6e19c, 6),
    'wallscan_publish_group_bottom_': (0x6e24c, 10),
    'wallscan_test_lane_zero_clipped_': (0x6e260, 6),
    'wallscan_test_lane_one_clipped_': (0x6e29f, 6),
    'wallscan_test_lane_two_clipped_': (0x6e2e4, 6),
    'wallscan_test_lane_three_clipped_': (0x6e327, 6),
})
LEAF_CODE_SLICES.update({
    'wallscan_save_opaque_group_top_': ('save_opaque_group_top_', 6, 9, 14),
    'wallscan_make_opaque_group_bottom_inclusive_': ('inclusive_opaque_group_bottom_', 0, 1, 2),
    'wallscan_save_opaque_group_bottom_': ('save_opaque_group_bottom_', 6, 13, 28),
    'wallscan_take_group_texture_column_': ('opaque_group_wall_column_', 0, 2, 3),
    'wallscan_store_group_texture_': ('record_opaque_group_texture_', 0, 7, 8),
    'wallscan_take_group_depth_column_': ('opaque_group_wall_column_', 0, 2, 3),
    'wallscan_save_group_vertical_step_': ('record_opaque_group_step_', 1, 14, 16),
    'wallscan_read_relative_group_top_': ('opaque_group_top_relative_', 6, 11, 16),
    'wallscan_project_group_top_': ('opaque_group_project_top_', 1, 12, 14),
    'wallscan_publish_group_texel_position_': ('save_opaque_group_position_', 0, 7, 8),
    'wallscan_next_group_lane_': ('opaque_group_next_lane_', 0, 1, 2),
    'wallscan_previous_group_column_': ('opaque_group_previous_column_', 0, 2, 3),
    'wallscan_test_group_clip_mask_': ('opaque_all_group_lanes_clipped_', 6, 13, 18),
    'wallscan_index_first_group_depth_': ('find_opaque_first_group_depth_', 6, 15, 20),
    'wallscan_read_group_distance_': ('read_opaque_group_distance_', 7, 11, 17),
    'wallscan_store_left_palette_': ('save_opaque_group_left_palette_', 0, 6, 7),
    'wallscan_test_group_outer_lanes_': ('opaque_group_outer_lanes_clipped_', 6, 12, 17),
    'wallscan_index_first_inner_depth_': ('find_opaque_first_inner_depth_', 6, 10, 15),
    'wallscan_offset_first_inner_depth_': ('scale_opaque_inner_depth_offset_', 0, 5, 6),
    'wallscan_read_second_inner_column_': ('read_opaque_group_second_inner_column_', 7, 15, 21),
    'wallscan_publish_first_inner_palette_': ('save_opaque_group_first_inner_palette_', 0, 6, 7),
    'wallscan_publish_group_bottom_': ('publish_opaque_group_bottom_', 6, 16, 24),
    'wallscan_test_lane_zero_clipped_': ('opaque_lane_zero_clipped_', 6, 12, 17),
    'wallscan_test_lane_one_clipped_': ('opaque_lane_one_clipped_', 6, 12, 17),
    'wallscan_test_lane_two_clipped_': ('opaque_lane_two_clipped_', 6, 12, 17),
    'wallscan_test_lane_three_clipped_': ('opaque_lane_three_clipped_', 6, 12, 17),
})
LEAF_CONTEXT_SHA256.update({
    'save_opaque_group_top_': '7507a4b8bb0708c5a57547eeacbdb0c6457c3c2cdfbfaddc754abb60e067e5a4',
    'inclusive_opaque_group_bottom_': 'f738d94e6736c8afae565537c2a9d07824945b680d6c31b30c77feac83b78da3',
    'save_opaque_group_bottom_': 'eb413bc9d25c1799c909448e240507b6c9afac1481f71d0e7a8dcc34288c9c02',
    'opaque_group_wall_column_': '06e6bed006ffacbb13e44f547975c0e04fe70fdd471a73df7f82e7702a90e7f0',
    'record_opaque_group_texture_': '00cd335d720c442bc392ca0df13c6ff31f98108b28dbdac5bf734b53dc5f3a38',
    'record_opaque_group_step_': '19cf5c8d026a1cce74b6610558a2d9ba55091d52ab978bf795a89ce9d5219fc3',
    'opaque_group_top_relative_': '3d52166de170b5c5dbfe25e2aa93cf159d22b61a6ec13367cf13dc5ea92e3f07',
    'opaque_group_project_top_': 'c4895daec15d36f7d53daa9b18d7616a92c231f84e8e301b481d0faa66498f5a',
    'save_opaque_group_position_': '00cd335d720c442bc392ca0df13c6ff31f98108b28dbdac5bf734b53dc5f3a38',
    'opaque_group_next_lane_': '8e0d56acfe8b3850825ca7d451eca48d2f0d58ead22882ef511f92cee5019aac',
    'opaque_group_previous_column_': 'c1e549cfdd8edb77d9fe26c7d9f8aabdc2d3810962ef08b71f21cdf11a97b284',
    'opaque_all_group_lanes_clipped_': '39e2ad8ef3f3dc9fac825b22a818bd335593ac3185355c5b424c6fc6ff06a56e',
    'find_opaque_first_group_depth_': '60064dc735e7e0b830c3c0b074aa22f1a98bd38f4b2ce764b57f597bdf61f847',
    'read_opaque_group_distance_': 'f512942ea27762172ef6886899cd0fcf084d77963c7e7f643bfaa480d694e57a',
    'save_opaque_group_left_palette_': '3e063c84bb02a05d728033f0880ef02855ad5566717cbc8bcc05f32418ecaced',
    'opaque_group_outer_lanes_clipped_': 'f6c48b77a25d849be0cb5f90fdaae4bd2478bf868d4be3f9c19994b25a23fa5a',
    'opaque_lane_zero_clipped_': '4424f0ccc65788561d72534f5c5d6fee91170e6e5e53fb75939eca87c925465b',
    'opaque_lane_one_clipped_': '977f4630c4fadbb92132f22e8fe804f12bef13cb21d0d5491fe4f4623f093536',
    'opaque_lane_two_clipped_': '69f61e3f290121b5711da2ad26f2ef0162d11999185eee079020f061e056176b',
    'opaque_lane_three_clipped_': 'bc569acc15767e17a157a3a910409e41783886e69e0ad98235caeb71d1f4657a',
    'find_opaque_first_inner_depth_': 'f45268187795ec848741a6cfadc78314272b3b16e61d20bfdebbcc546691c5a6',
    'scale_opaque_inner_depth_offset_': '6cd9181334073677fa943429c0703f2326fa5ffba355a31778d378bae6deb889',
    'read_opaque_group_second_inner_column_': 'f41587890f40fa60249a40d357805976b325c29ffaea16da132f52485576dcc8',
    'save_opaque_group_first_inner_palette_': '3e063c84bb02a05d728033f0880ef02855ad5566717cbc8bcc05f32418ecaced',
    'publish_opaque_group_bottom_': '36e4758e8455527d233f9ca41654d0292fb7cc4c503e55826bd01e31fe6a94de',
})
LEAF_CONTEXT_FIXUPS.update({
    'record_opaque_group_texture_': {3: ('_raster_group_texture_offsets', False, 0)},
    'record_opaque_group_step_': {3: ('_globalhoriz', False, 0), 10: ('_raster_group_increments', False, 0)},
    'opaque_group_project_top_': {4: ('_raster_group_increments', False, 0)},
    'save_opaque_group_position_': {3: ('_raster_group_positions', False, 0)},
    'save_opaque_group_left_palette_': {2: ('_raster_palette', False, 0)},
    'save_opaque_group_first_inner_palette_': {2: ('_group_palette_1', False, 0)},
})
opaque_wall_group_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 50, 4, 9, False, [1, 2], [2, 1], 0, '_raster_group_texture_offsets'],
        [1, 58, 4, 9, False, [1, 2], [2, 2], 0, '_globalhoriz'],
        [1, 65, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_increments'],
        [1, 91, 4, 9, False, [1, 2], [2, 3], 0, '_raster_group_increments'],
        [1, 104, 4, 9, False, [1, 2], [2, 4], 0, '_raster_group_positions'],
        [1, 171, 4, 9, False, [1, 2], [2, 5], 0, '_raster_palette'],
        [1, 305, 4, 9, False, [1, 2], [2, 6], 0, '_group_palette_1'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'save_opaque_group_top_',
    'inclusive_opaque_group_bottom_',
    'save_opaque_group_bottom_',
    'opaque_group_wall_column_',
    'record_opaque_group_texture_',
    'record_opaque_group_step_',
    'opaque_group_top_relative_',
    'opaque_group_project_top_',
    'save_opaque_group_position_',
    'opaque_group_next_lane_',
    'opaque_group_previous_column_',
    'opaque_all_group_lanes_clipped_',
    'find_opaque_first_group_depth_',
    'read_opaque_group_distance_',
    'save_opaque_group_left_palette_',
    'opaque_group_outer_lanes_clipped_',
    'opaque_lane_zero_clipped_',
    'opaque_lane_one_clipped_',
    'opaque_lane_two_clipped_',
    'opaque_lane_three_clipped_',
    'find_opaque_first_inner_depth_',
    'scale_opaque_inner_depth_offset_',
    'read_opaque_group_second_inner_column_',
    'save_opaque_group_first_inner_palette_',
    'publish_opaque_group_bottom_',
), opaque_wall_group_records))
LEAVES.update({
    'wallscan_save_remainder_top_': (0x6e5bb, 3),
    'wallscan_load_remainder_lower_': (0x6e5c2, 4),
    'wallscan_stage_remainder_depth_': (0x6e5f7, 18),
    'wallscan_load_remainder_texture_columns_': (0x6e61d, 4),
    'wallscan_apply_remainder_palette_': (0x6e623, 8),
    'wallscan_load_remainder_panning_': (0x6e62b, 6),
    'wallscan_save_remainder_texture_': (0x6e631, 13),
    'wallscan_load_remainder_divisor_': (0x6e64b, 4),
    'wallscan_subtract_remainder_horizon_': (0x6e6b0, 2),
    'wallscan_prepare_remainder_draw_': (0x6e6bc, 19),
    'wallscan_load_remainder_step_': (0x6e6fb, 6),
    'wallscan_stage_remainder_raster_': (0x6e701, 10),
    'wallscan_load_remainder_advance_': (0x6e712, 8),
    'wallscan_advance_remainder_column_': (0x6e71e, 2),
    'wallscan_advance_remainder_destination_': (0x6e720, 1),
    'wallscan_save_remainder_location_': (0x6e721, 8),
    'wallscan_load_planar_bit_': (0x6e740, 4),
    'wallscan_advance_planar_bit_': (0x6e746, 8),
    'wallscan_load_planar_first_column_': (0x6e75f, 9),
    'wallscan_test_last_plane_': (0x6e774, 8),
    'wallscan_call_timer_and_release_frame_': (0x6e782, 14),
})
LEAF_CODE_SLICES.update({
    'wallscan_save_remainder_top_': ('save_opaque_remainder_top_', 6, 9, 14),
    'wallscan_load_remainder_lower_': ('load_opaque_remainder_lower_', 7, 11, 17),
    'wallscan_stage_remainder_depth_': ('stage_opaque_remainder_depth_', 3, 21, 25),
    'wallscan_load_remainder_texture_columns_': ('load_opaque_texture_columns_', 6, 10, 15),
    'wallscan_apply_remainder_palette_': ('apply_opaque_remainder_palette_', 1, 9, 11),
    'wallscan_load_remainder_panning_': ('load_opaque_remainder_panning_', 0, 6, 7),
    'wallscan_save_remainder_texture_': ('save_opaque_remainder_texture_x_', 7, 20, 26),
    'wallscan_load_remainder_divisor_': ('load_opaque_remainder_divisor_', 7, 11, 17),
    'wallscan_subtract_remainder_horizon_': ('opaque_remainder_subtract_horizon_', 0, 2, 3),
    'wallscan_prepare_remainder_draw_': ('prepare_opaque_remainder_draw_', 8, 27, 34),
    'wallscan_load_remainder_step_': ('load_opaque_remainder_step_', 0, 6, 7),
    'wallscan_stage_remainder_raster_': ('stage_opaque_remainder_raster_', 2, 12, 15),
    'wallscan_load_remainder_advance_': ('advance_opaque_remainder_', 6, 14, 21),
    'wallscan_advance_remainder_column_': ('advance_opaque_remainder_', 14, 16, 21),
    'wallscan_advance_remainder_destination_': ('advance_opaque_destination_', 0, 1, 2),
    'wallscan_save_remainder_location_': ('save_opaque_remainder_location_', 6, 14, 19),
    'wallscan_load_planar_bit_': ('load_opaque_plane_bit_', 7, 11, 17),
    'wallscan_advance_planar_bit_': ('advance_opaque_plane_bit_', 7, 15, 17),
    'wallscan_load_planar_first_column_': ('load_opaque_plane_first_column_', 7, 16, 21),
    'wallscan_test_last_plane_': ('is_opaque_last_plane_', 6, 14, 27),
    'wallscan_call_timer_and_release_frame_': ('release_opaque_scan_frame_', 35, 49, 49),
})
LEAF_CONTEXT_SHA256.update({
    'save_opaque_remainder_top_': '6dc9b17dc516b2a323cd9d72a5c8a3ae05c49b02266d1a651861c5426c4f38e4',
    'load_opaque_remainder_lower_': '51757a5796e95332fe2501fa455464921e723421fdf5f0abbf2fc59f4e08bf80',
    'stage_opaque_remainder_depth_': '51a691cfb14c0932349fbfc93e383b4b22f032fd91801df8d5b86e6168016ea7',
    'load_opaque_texture_columns_': '1669ccf3872ca284f9c04732f50d3cf74e3bd9ac26cc66fec17d24d89a522e30',
    'apply_opaque_remainder_palette_': '89ebadd8a52b5b83b880f3ca9cbad4eae64c4f0c4f4456c673c79b2c10c3f840',
    'load_opaque_remainder_panning_': '3c401a2c3d927b4f2c7d4b888d039f576ea643ece2da3658be438954c753a3d5',
    'save_opaque_remainder_texture_x_': '50bf0cdd9c0a52918e6b26df91388c96f67974bb7ea5005d732752b4056bdb55',
    'load_opaque_remainder_divisor_': 'd1d21b92614c62f7bbdf81ba40f979791c4de21a3dc6f81cb8dbeedeeeddafe9',
    'opaque_remainder_subtract_horizon_': '01fc0e9c5b24f7738f35033cfa00646c62972d8839d9d4bebbdafa21153057d8',
    'prepare_opaque_remainder_draw_': 'ebdb68adc8e0720a46385eeacc297d32521eca10581a267f02a37b2d9d68cf96',
    'load_opaque_remainder_step_': '3c401a2c3d927b4f2c7d4b888d039f576ea643ece2da3658be438954c753a3d5',
    'stage_opaque_remainder_raster_': '6dbcb08179c216ecbd211193d38d872268c4a1ecb05eed71a9bdb3d4341f2a08',
    'advance_opaque_remainder_': '274f38f243b41703749bc89402c185035ecec5c395e8b78848233b819700ab9c',
    'advance_opaque_destination_': '2a505e6ac162db609042c431e9f36fea80157abd42beadb8573f3062d6fa13f9',
    'save_opaque_remainder_location_': '5c5d5ecb4f16c4182ddc07aea0743e577b07b123d1ec08f17c6528320a1dad56',
    'load_opaque_plane_bit_': '5959576319cc557a66e0135abb33128cd9fe2e95bb61002cd0cffa95b3077d28',
    'advance_opaque_plane_bit_': '4556cfbf1f0bb955f96a9b6f1f147421be734f14ae4f693ba6395ccf502032b0',
    'load_opaque_plane_first_column_': 'b7c3d9adb711d3db842e5536238d42335c31c16f0d1dcda4701ffd3b13fff495',
    'is_opaque_last_plane_': 'fe828071f0a4d54e5a77eb4cf09425cfd58a6c635b1082b074522b09230d9f92',
    'release_opaque_scan_frame_': '0ca0ac160cb7f8f1d0dcde72e82120cec9e2faf28d36c2f8b9d05ce76ef3f6c5',
})
LEAF_CONTEXT_FIXUPS.update({
    'stage_opaque_remainder_depth_': {8: ('_globvis', False, 0), 17: ('_globalshade', False, 0)},
    'apply_opaque_remainder_palette_': {5: ('_raster_palette', False, 0)},
    'load_opaque_remainder_panning_': {2: ('_globalxpanning', False, 0)},
    'save_opaque_remainder_texture_x_': {16: ('_raster_texture_offset', False, 0)},
    'prepare_opaque_remainder_draw_': {22: ('_globalzd', False, 0)},
    'load_opaque_remainder_step_': {2: ('_raster_increment', False, 0)},
    'stage_opaque_remainder_raster_': {6: ('_raster_palette', False, 0)},
    'release_opaque_scan_frame_': {18: ('_viewport_height', False, 0), 27: ('loadtile_', True, 0), 36: ('faketimerhandler_', True, 0)},
})
opaque_wall_remainder_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 39, 4, 9, False, [1, 2], [2, 1], 0, '_globvis'],
        [1, 48, 4, 9, False, [1, 2], [2, 2], 0, '_globalshade'],
        [1, 76, 4, 9, False, [1, 2], [2, 3], 0, '_raster_palette'],
        [1, 84, 4, 9, False, [1, 2], [2, 4], 0, '_globalxpanning'],
        [1, 105, 4, 9, False, [1, 2], [2, 5], 0, '_raster_texture_offset'],
        [1, 157, 4, 9, False, [1, 2], [2, 6], 0, '_globalzd'],
        [1, 171, 4, 9, False, [1, 2], [2, 7], 0, '_raster_increment'],
        [1, 182, 4, 9, False, [1, 2], [2, 3], 0, '_raster_palette'],
        [1, 333, 4, 9, False, [1, 2], [2, 8], 0, '_viewport_height'],
        [1, 342, 4, 9, True, [1, 2], [2, 9], 0, 'loadtile_'],
        [1, 351, 4, 9, True, [1, 2], [2, 10], 0, 'faketimerhandler_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'save_opaque_remainder_top_',
    'load_opaque_remainder_lower_',
    'stage_opaque_remainder_depth_',
    'load_opaque_texture_columns_',
    'apply_opaque_remainder_palette_',
    'load_opaque_remainder_panning_',
    'save_opaque_remainder_texture_x_',
    'load_opaque_remainder_divisor_',
    'opaque_remainder_subtract_horizon_',
    'prepare_opaque_remainder_draw_',
    'load_opaque_remainder_step_',
    'stage_opaque_remainder_raster_',
    'advance_opaque_remainder_',
    'advance_opaque_destination_',
    'save_opaque_remainder_location_',
    'load_opaque_plane_bit_',
    'advance_opaque_plane_bit_',
    'load_opaque_plane_first_column_',
    'is_opaque_last_plane_',
    'release_opaque_scan_frame_',
), opaque_wall_remainder_records))
LEAVES['wallscan_remainder_texture_pointer_'] = (0x6e6e0, 13)
LEAF_CODE_SLICES['wallscan_remainder_texture_pointer_'] = LEAF_CODE_SLICES['wallscan_read_texture_base_']
LEAVES['wallscan_remainder_row_offset_'] = (0x6e6ed, 7)
LEAF_CODE_SLICES['wallscan_remainder_row_offset_'] = LEAF_CODE_SLICES['wallscan_read_raster_row_offset_']


DATA_OFFSETS.update({"_scan_next":0x1d8560,"_bunchlast":0x1d9560,"_xb1":0x1c5160,"_xb2":0x1c3160})
FUNCTION_ADDRESSES.update({"wallmost_":0x5e824,"grouscan_":0x5f1f8,"ceilscan_":0x478b5,"florscan_":0x47f0c})
LEAVES.update({
    'drawalls_initialize_bunch_scan_': (0x6ac1a, 24),
    'drawalls_bunch_sector_pointer_': (0x6ac32, 17),
    'drawalls_initialize_plane_state_': (0x6ac43, 28),
    'drawalls_project_ceiling_sector_': (0x6ac61, 4),
    'drawalls_project_ceiling_target_': (0x6ac65, 5),
    'drawalls_project_ceiling_direction_': (0x6ac6a, 2),
    'drawalls_project_ceiling_call_': (0x6ac6c, 5),
    'drawalls_project_floor_inputs_': (0x6ac71, 28),
    'drawalls_project_floor_call_': (0x6ac8d, 5),
    'drawalls_fold_floor_mask_': (0x6ac92, 26),
    'drawalls_test_next_plane_scan_': (0x6acac, 6),
    'drawalls_test_ceiling_clipped_': (0x6acb4, 14),
})
LEAF_CODE_SLICES.update({
    'drawalls_initialize_bunch_scan_': ('initialize_bunch_scan_', 6, 30, 35),
    'drawalls_bunch_sector_pointer_': ('bunch_sector_pointer_', 0, 17, 18),
    'drawalls_initialize_plane_state_': ('initialize_bunch_plane_state_', 6, 34, 39),
    'drawalls_project_ceiling_sector_': ('project_bunch_ceiling_', 10, 14, 35),
    'drawalls_project_ceiling_target_': ('project_bunch_ceiling_', 16, 21, 35),
    'drawalls_project_ceiling_direction_': ('project_bunch_ceiling_', 14, 16, 35),
    'drawalls_project_ceiling_call_': ('project_bunch_ceiling_', 21, 26, 35),
    'drawalls_project_floor_inputs_': ('project_bunch_floor_', 10, 38, 40),
    'drawalls_project_floor_call_': ('project_bunch_ceiling_', 21, 26, 35),
    'drawalls_fold_floor_mask_': ('fold_bunch_floor_mask_', 7, 33, 39),
    'drawalls_test_next_plane_scan_': ('bunch_has_next_plane_scan_', 7, 13, 27),
    'drawalls_test_ceiling_clipped_': ('bunch_ceiling_is_clipped_', 6, 20, 33),
})
LEAF_CONTEXT_SHA256.update({
    'initialize_bunch_scan_': '8c50963554ce79fa894e686b7737c3c9ff699931b22cc2ee90dc961ebf6dab85',
    'bunch_sector_pointer_': '3ac252126d618456ae03a34351776646449f7d06df060da02d87a0bc8e64adfa',
    'initialize_bunch_plane_state_': '62d6ec1226b4e3455d374c49d5e91e87ce4d66f339d34d50075cbc710593a91d',
    'project_bunch_ceiling_': 'e6ae456a57ee6bbe798b3a83af8a99eba01cc9c87cd669dd49c4b98ea69c25f4',
    'project_bunch_floor_': 'afa7b203375265059317d4bccf8b7de187936cc4165c9e955d7d8c6d20041b0a',
    'fold_bunch_floor_mask_': '1dabb3ce7fc44d084a33600c08a09643ef5658559dbdf20a69199bc84ba20eb9',
    'bunch_has_next_plane_scan_': 'a5f76182c1e4ac653f1f21fcbe858a0ee9948432b4d936cf6dd9a03ca8c1597f',
    'bunch_ceiling_is_clipped_': '7d622d40d23fdd723f7b2efe865bc8678f73ff3346903f4fcc9c6a183e1869f9',
})
LEAF_CONTEXT_FIXUPS.update({
    'initialize_bunch_scan_': {10: ('_bunchfirst', False, 0), 22: ('_scan_sector', False, 0)},
    'bunch_sector_pointer_': {8: ('_sector', False, 0)},
    'project_bunch_ceiling_': {17: ('_upper_clip_edge', False, 0), 22: ('wallmost_', True, 0)},
    'project_bunch_floor_': {25: ('_lower_plane_edge', False, 0)},
    'fold_bunch_floor_mask_': {21: ('_scan_next', False, 0)},
})
drawalls_entry_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 10, 4, 9, False, [1, 2], [2, 1], 0, '_bunchfirst'],
        [1, 22, 4, 9, False, [1, 2], [2, 2], 0, '_scan_sector'],
        [1, 43, 4, 9, False, [1, 2], [2, 3], 0, '_sector'],
        [1, 109, 4, 9, False, [1, 2], [2, 4], 0, '_upper_clip_edge'],
        [1, 114, 4, 9, True, [1, 2], [2, 5], 0, 'wallmost_'],
        [1, 152, 4, 9, False, [1, 2], [2, 6], 0, '_lower_plane_edge'],
        [1, 188, 4, 9, False, [1, 2], [2, 7], 0, '_scan_next'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'initialize_bunch_scan_',
    'bunch_sector_pointer_',
    'initialize_bunch_plane_state_',
    'project_bunch_ceiling_',
    'project_bunch_floor_',
    'fold_bunch_floor_mask_',
    'bunch_has_next_plane_scan_',
    'bunch_ceiling_is_clipped_',
), drawalls_entry_records))
LEAVES.update({
    'drawalls_choose_ceiling_kind_': (0x6acc8, 18),
    'drawalls_ceiling_planarity_': (0x6ad09, 13),
    'drawalls_floor_clip_mask_': (0x6b2ec, 14),
    'drawalls_read_floor_kind_': (0x6b300, 4),
    'drawalls_choose_floor_kind_': (0x6b304, 14),
    'drawalls_read_floor_planarity_': (0x6b344, 4),
    'drawalls_floor_planarity_': (0x6b348, 9),
    'drawalls_ceiling_direction_': (0x6ace8, 2),
    'drawalls_floor_direction_': (0x6b319, 5),
    'drawalls_slope_ceiling_sector_': (0x6acdc, 5),
    'drawalls_slope_ceiling_last_scan_': (0x6ace1, 7),
    'drawalls_slope_ceiling_first_scan_': (0x6acea, 7),
    'drawalls_slope_ceiling_horizontal_bounds_': (0x6acf1, 14),
    'drawalls_slope_ceiling_call_': (0x6acff, 5),
    'drawalls_flat_ceiling_sector_': (0x6ad18, 5),
    'drawalls_flat_ceiling_last_scan_': (0x6ad1d, 7),
    'drawalls_flat_ceiling_first_scan_': (0x6ad24, 7),
    'drawalls_flat_ceiling_horizontal_bounds_': (0x6ad2b, 14),
    'drawalls_flat_ceiling_call_': (0x6ad39, 5),
    'drawalls_slope_floor_sector_': (0x6b314, 5),
    'drawalls_slope_floor_last_scan_': (0x6b31e, 7),
    'drawalls_slope_floor_first_scan_': (0x6b325, 7),
    'drawalls_slope_floor_horizontal_bounds_': (0x6b32c, 14),
    'drawalls_slope_floor_call_': (0x6b33a, 5),
    'drawalls_flat_floor_sector_': (0x6b353, 5),
    'drawalls_flat_floor_last_scan_': (0x6b358, 7),
    'drawalls_flat_floor_first_scan_': (0x6b35f, 7),
    'drawalls_flat_floor_horizontal_bounds_': (0x6b366, 14),
    'drawalls_flat_floor_call_': (0x6b374, 5),
})
LEAF_CODE_SLICES.update({
    'drawalls_choose_ceiling_kind_': ('choose_bunch_ceiling_kind_', 7, 25, 39),
    'drawalls_ceiling_planarity_': ('bunch_ceiling_is_parallax_', 6, 19, 24),
    'drawalls_floor_clip_mask_': ('bunch_floor_is_clipped_', 6, 20, 33),
    'drawalls_read_floor_kind_': ('choose_bunch_floor_kind_', 7, 11, 13),
    'drawalls_choose_floor_kind_': ('choose_bunch_ceiling_kind_', 11, 25, 39),
    'drawalls_read_floor_planarity_': ('bunch_floor_is_parallax_', 6, 10, 12),
    'drawalls_floor_planarity_': ('bunch_ceiling_is_parallax_', 10, 19, 24),
    'drawalls_ceiling_direction_': ('choose_bunch_ceiling_direction_', 0, 2, 3),
    'drawalls_floor_direction_': ('choose_bunch_floor_direction_', 0, 5, 6),
    'drawalls_slope_ceiling_sector_': ('read_bunch_sector_number_', 7, 12, 18),
    'drawalls_slope_ceiling_last_scan_': ('read_bunch_last_scan_', 1, 8, 10),
    'drawalls_slope_ceiling_first_scan_': ('read_bunch_first_scan_', 0, 7, 8),
    'drawalls_slope_ceiling_horizontal_bounds_': ('read_bunch_horizontal_bounds_', 1, 15, 17),
    'drawalls_slope_ceiling_call_': ('draw_bunch_slope_', 5, 10, 16),
    'drawalls_flat_ceiling_sector_': ('read_bunch_sector_number_', 7, 12, 18),
    'drawalls_flat_ceiling_last_scan_': ('read_bunch_last_scan_', 1, 8, 10),
    'drawalls_flat_ceiling_first_scan_': ('read_bunch_first_scan_', 0, 7, 8),
    'drawalls_flat_ceiling_horizontal_bounds_': ('read_bunch_horizontal_bounds_', 1, 15, 17),
    'drawalls_flat_ceiling_call_': ('draw_bunch_flat_ceiling_', 5, 10, 12),
    'drawalls_slope_floor_sector_': ('read_bunch_sector_number_', 7, 12, 18),
    'drawalls_slope_floor_last_scan_': ('read_bunch_last_scan_', 1, 8, 10),
    'drawalls_slope_floor_first_scan_': ('read_bunch_first_scan_', 0, 7, 8),
    'drawalls_slope_floor_horizontal_bounds_': ('read_bunch_horizontal_bounds_', 1, 15, 17),
    'drawalls_slope_floor_call_': ('draw_bunch_slope_', 5, 10, 16),
    'drawalls_flat_floor_sector_': ('read_bunch_sector_number_', 7, 12, 18),
    'drawalls_flat_floor_last_scan_': ('read_bunch_last_scan_', 1, 8, 10),
    'drawalls_flat_floor_first_scan_': ('read_bunch_first_scan_', 0, 7, 8),
    'drawalls_flat_floor_horizontal_bounds_': ('read_bunch_horizontal_bounds_', 1, 15, 17),
    'drawalls_flat_floor_call_': ('draw_bunch_flat_floor_', 5, 10, 12),
})
LEAF_CONTEXT_SHA256.update({
    'choose_bunch_ceiling_kind_': '1cb1b8a0a5a638d3491e9bb7249c139d66a5fe9d99e2b701a4353448ec4c5a91',
    'choose_bunch_floor_kind_': '6ac41d0e19bae45bef5a85c162ca58cbd0a0f15236517dcf3010e461307a07b8',
    'bunch_ceiling_is_parallax_': '371bcbdc97bd08530d926658142e46c4a1963512590d07c4cb3c8a27b68163ae',
    'bunch_floor_is_parallax_': 'fb29b931171b6f086a17ae474a5e03bf85555595e96d55ffaee7b6d4d2f98fa5',
    'read_bunch_sector_number_': 'f6dbd1d627e53ab26b194f00497aa29129572d96bdb31cfc1ca91df3e9bf630d',
    'read_bunch_last_scan_': 'ba2924ce03bf73a9c8a227a40e0243d65f0f1d16917fed8b1790d9c6e68bba2e',
    'read_bunch_first_scan_': 'f6b168d15e20c1f869ca48d9e64914c857426f0e2add907543f6157e1fb7c815',
    'read_bunch_horizontal_bounds_': '1f7ae52b634f7938acdc7df7b2436f016afd32d9fa26550a0c13f4f60255a57a',
    'choose_bunch_ceiling_direction_': 'f2f448ea8407f5bbb2c20c7df1c2a4226ed02efccfd738624b5fc3e86c0da23a',
    'choose_bunch_floor_direction_': '3a14e0f9fb5b8672a2084eb07a54a79495a055dbea1283ae3d233ee1b5ae0cce',
    'draw_bunch_slope_': 'a7535867b4434f99b0744b30bd12cd10237032fbe1621dc5d7677cbbfb35a266',
    'draw_bunch_flat_ceiling_': 'c76de0d3cd2b7508e122a28f2ccdef091e64cb96cd39ae56715ee699e88d5928',
    'draw_bunch_flat_floor_': '00fd9e83664f53aa4af05c7c28be3c8b13014fa12967f7184a8913b214753232',
    'bunch_floor_is_clipped_': '16edf0228c3043c78981932c3593ef603c2ef2959a837141b53f0dbf87ce886f',
})
LEAF_CONTEXT_FIXUPS.update({
    'read_bunch_last_scan_': {4: ('_bunchlast', False, 0)},
    'read_bunch_first_scan_': {3: ('_bunchfirst', False, 0)},
    'read_bunch_horizontal_bounds_': {4: ('_xb2', False, 0), 11: ('_xb1', False, 0)},
    'draw_bunch_slope_': {6: ('grouscan_', True, 0)},
    'draw_bunch_flat_ceiling_': {6: ('ceilscan_', True, 0)},
    'draw_bunch_flat_floor_': {6: ('florscan_', True, 0)},
})
drawalls_plane_select_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 110, 4, 9, False, [1, 2], [2, 1], 0, '_bunchlast'],
        [1, 119, 4, 9, False, [1, 2], [2, 2], 0, '_bunchfirst'],
        [1, 128, 4, 9, False, [1, 2], [2, 3], 0, '_xb2'],
        [1, 135, 4, 9, False, [1, 2], [2, 4], 0, '_xb1'],
        [1, 156, 4, 9, True, [1, 2], [2, 5], 0, 'grouscan_'],
        [1, 172, 4, 9, True, [1, 2], [2, 6], 0, 'ceilscan_'],
        [1, 184, 4, 9, True, [1, 2], [2, 7], 0, 'florscan_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'choose_bunch_ceiling_kind_',
    'choose_bunch_floor_kind_',
    'bunch_ceiling_is_parallax_',
    'bunch_floor_is_parallax_',
    'read_bunch_sector_number_',
    'read_bunch_last_scan_',
    'read_bunch_first_scan_',
    'read_bunch_horizontal_bounds_',
    'choose_bunch_ceiling_direction_',
    'choose_bunch_floor_direction_',
    'draw_bunch_slope_',
    'draw_bunch_flat_ceiling_',
    'draw_bunch_flat_floor_',
    'bunch_floor_is_clipped_',
), drawalls_plane_select_records))


DATA_OFFSETS['_parallax_visibility'] = 0x286aa0
FUNCTION_ADDRESSES.update({'multiply_horizon_delta_': 0x45769, 'scale_horizon_': 0x4575a})
LEAVES.update({
    'drawalls_parallax_ceiling_saved_horizon_': (0x6ad43, 21),
    'drawalls_parallax_ceiling_horizon_delta_': (0x6ad5a, 15),
    'drawalls_parallax_ceiling_scaled_horizon_': (0x6ad6f, 15),
    'drawalls_parallax_ceiling_style_': (0x6ad7e, 72),
    'drawalls_parallax_floor_saved_horizon_': (0x6b37e, 21),
    'drawalls_parallax_floor_horizon_delta_': (0x6b395, 15),
    'drawalls_parallax_floor_scaled_horizon_': (0x6b3aa, 15),
    'drawalls_parallax_floor_style_': (0x6b3b9, 57),
    'drawalls_parallax_floor_visibility_': (0x6b3f2, 15),
})
LEAF_CODE_SLICES.update({
    'drawalls_parallax_ceiling_saved_horizon_': ('save_parallax_horizon_', 5, 26, 37),
    'drawalls_parallax_ceiling_horizon_delta_': ('adjust_parallax_horizon_', 5, 20, 44),
    'drawalls_parallax_ceiling_scaled_horizon_': ('adjust_parallax_horizon_', 25, 40, 44),
    'drawalls_parallax_ceiling_style_': ('setup_parallax_ceiling_', 5, 77, 81),
    'drawalls_parallax_floor_saved_horizon_': ('save_parallax_horizon_', 5, 26, 37),
    'drawalls_parallax_floor_horizon_delta_': ('adjust_parallax_horizon_', 5, 20, 44),
    'drawalls_parallax_floor_scaled_horizon_': ('adjust_parallax_horizon_', 25, 40, 44),
    'drawalls_parallax_floor_style_': ('setup_parallax_floor_', 5, 62, 64),
    'drawalls_parallax_floor_visibility_': ('setup_parallax_ceiling_', 62, 77, 81),
})
LEAF_CONTEXT_SHA256.update({
    'adjust_parallax_horizon_': '98a2897d74bdd1c4f3ddc3141ba303fc68fe50c586af468c742a2623ecd34e6b',
    'save_parallax_horizon_': '502887538e2877b8babd8274d3f85e281b61521527c70c55c39749394496c76f',
    'setup_parallax_ceiling_': '983e897459d3ebad891cc566e148f293b91fe84fa0d09dad8c055a9027f75b38',
    'setup_parallax_floor_': '8869e5b41f501f1891f80a0579ba4384cb6a3df0c9c74467ccbfdd8e46887bf3',
})
LEAF_CONTEXT_FIXUPS.update({
    'adjust_parallax_horizon_': {6: ('_viewport_height', False, 0), 21: ('multiply_horizon_delta_', True, 0), 27: ('_viewport_height', False, 0), 36: ('_globalhoriz', False, 0)},
    'save_parallax_horizon_': {6: ('_globalhoriz', False, 0), 12: ('_parallaxyscale', False, 0), 29: ('scale_horizon_', True, 0)},
    'setup_parallax_ceiling_': {17: ('_pal', False, 0), 23: ('_orientation', False, 0), 33: ('_picture', False, 0), 50: ('_picture', False, 0), 63: ('_shade', False, 0), 68: ('_parallax_visibility', False, 0), 73: ('_wall_visibility', False, 0)},
    'setup_parallax_floor_': {17: ('_pal', False, 0), 23: ('_orientation', False, 0), 33: ('_picture', False, 0), 50: ('_picture', False, 0)},
})
drawalls_parallax_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 6, 4, 9, False, [1, 2], [2, 1], 0, '_viewport_height'],
        [1, 21, 4, 9, True, [1, 2], [2, 2], 0, 'multiply_horizon_delta_'],
        [1, 27, 4, 9, False, [1, 2], [2, 1], 0, '_viewport_height'],
        [1, 36, 4, 9, False, [1, 2], [2, 3], 0, '_globalhoriz'],
        [1, 50, 4, 9, False, [1, 2], [2, 3], 0, '_globalhoriz'],
        [1, 56, 4, 9, False, [1, 2], [2, 4], 0, '_parallaxyscale'],
        [1, 73, 4, 9, True, [1, 2], [2, 5], 0, 'scale_horizon_'],
        [1, 98, 4, 9, False, [1, 2], [2, 6], 0, '_pal'],
        [1, 104, 4, 9, False, [1, 2], [2, 7], 0, '_orientation'],
        [1, 114, 4, 9, False, [1, 2], [2, 8], 0, '_picture'],
        [1, 131, 4, 9, False, [1, 2], [2, 8], 0, '_picture'],
        [1, 144, 4, 9, False, [1, 2], [2, 9], 0, '_shade'],
        [1, 149, 4, 9, False, [1, 2], [2, 10], 0, '_parallax_visibility'],
        [1, 154, 4, 9, False, [1, 2], [2, 11], 0, '_wall_visibility'],
        [1, 179, 4, 9, False, [1, 2], [2, 6], 0, '_pal'],
        [1, 185, 4, 9, False, [1, 2], [2, 7], 0, '_orientation'],
        [1, 195, 4, 9, False, [1, 2], [2, 8], 0, '_picture'],
        [1, 212, 4, 9, False, [1, 2], [2, 8], 0, '_picture'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'adjust_parallax_horizon_',
    'save_parallax_horizon_',
    'setup_parallax_ceiling_',
    'setup_parallax_floor_',
), drawalls_parallax_records))


DATA_OFFSETS.update({'_globalypanning': 0x286ac0, '_y_shift': 0x289146,
    '_animation_flags': 0x1ed3a0, '_tile_dimensions': 0x1e5fe0,
    '_tile_heights': 0x1f4020, '_powers_of_two': 0x14031})
FUNCTION_ADDRESSES['multiply_visibility_'] = 0x457de
LEAVES.update({
    'drawalls_ceiling_visibility_byte_': (0x6adc6, 7),
    'drawalls_ceiling_visibility_test_': (0x6adcd, 2),
    'drawalls_ceiling_visibility_low_byte_': (0x6add1, 2),
    'drawalls_ceiling_visibility_inputs_': (0x6add3, 11),
    'drawalls_ceiling_visibility_store_': (0x6ade4, 5),
    'drawalls_ceiling_panning_': (0x6ade9, 24),
    'drawalls_ceiling_animation_': (0x6ae01, 34),
    'drawalls_ceiling_packed_height_shift_': (0x6ae23, 56),
    'drawalls_floor_visibility_byte_': (0x6b401, 7),
    'drawalls_floor_visibility_test_': (0x6b408, 2),
    'drawalls_floor_visibility_low_byte_': (0x6b40c, 2),
    'drawalls_floor_visibility_inputs_': (0x6b40e, 11),
    'drawalls_floor_visibility_store_': (0x6b41f, 5),
    'drawalls_floor_panning_': (0x6b424, 19),
    'drawalls_floor_y_panning_store_': (0x6b437, 5),
    'drawalls_floor_animation_': (0x6b43c, 34),
    'drawalls_floor_packed_height_shift_': (0x6b45e, 56),
})
LEAF_CODE_SLICES.update({
    'drawalls_ceiling_visibility_byte_': ('scale_ceiling_visibility_', 8, 15, 49),
    'drawalls_ceiling_visibility_test_': ('scale_ceiling_visibility_', 17, 19, 49),
    'drawalls_ceiling_visibility_low_byte_': ('scale_ceiling_visibility_', 15, 17, 49),
    'drawalls_ceiling_visibility_inputs_': ('scale_ceiling_visibility_', 21, 32, 49),
    'drawalls_ceiling_visibility_store_': ('scale_ceiling_visibility_', 37, 42, 49),
    'drawalls_ceiling_panning_': ('load_ceiling_panning_', 7, 31, 37),
    'drawalls_ceiling_animation_': ('apply_parallax_animation_', 9, 43, 51),
    'drawalls_ceiling_packed_height_shift_': ('load_parallax_height_shift_', 1, 57, 59),
    'drawalls_floor_visibility_byte_': ('scale_floor_visibility_', 8, 15, 21),
    'drawalls_floor_visibility_test_': ('scale_floor_visibility_', 17, 19, 21),
    'drawalls_floor_visibility_low_byte_': ('scale_floor_visibility_', 15, 17, 21),
    'drawalls_floor_visibility_inputs_': ('scale_ceiling_visibility_', 21, 32, 49),
    'drawalls_floor_visibility_store_': ('scale_ceiling_visibility_', 37, 42, 49),
    'drawalls_floor_panning_': ('load_floor_panning_', 7, 26, 28),
    'drawalls_floor_y_panning_store_': ('load_ceiling_panning_', 26, 31, 37),
    'drawalls_floor_animation_': ('apply_parallax_animation_', 9, 43, 51),
    'drawalls_floor_packed_height_shift_': ('load_parallax_height_shift_', 1, 57, 59),
})
LEAF_CONTEXT_SHA256.update({
    'load_ceiling_panning_': '8f000276befafdac0c15829066f7c191e738a9288e590c6f567eedc073d6c1c5',
    'load_floor_panning_': 'd89092b15d5025dace84e68a03aa4437ac98203e1cb49732ff924d3d7a21ccdc',
    'apply_parallax_animation_': 'ddc1445827c13642b4496f1fd26057124f1a5953d87f1a2464a984ebf1d54219',
    'load_parallax_height_shift_': '50621f6e02f61136093856ece1c21e4fd81971709c005822a3710bbe9e2e699e',
    'scale_ceiling_visibility_': 'f486284f61b04413556b564eba972ab4a057104e741c267443e2225454903710',
    'scale_floor_visibility_': 'de72b6cdbf391483601c8952e9038ffe6f6b5f1a6eed933b2a273941562ac16b',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_ceiling_panning_': {17: ('_globalxpanning', False, 0), 27: ('_globalypanning', False, 0)},
    'load_floor_panning_': {17: ('_globalxpanning', False, 0)},
    'apply_parallax_animation_': {12: ('_picture', False, 0), 19: ('_animation_flags', False, 0), 32: ('animateoffs_', True, 0), 39: ('_picture', False, 0)},
    'load_parallax_height_shift_': {4: ('_picture', False, 0), 12: ('_tile_dimensions', False, 0), 22: ('_y_shift', False, 0), 30: ('_tile_heights', False, 0), 37: ('_y_shift', False, 0), 44: ('_powers_of_two', False, 0), 53: ('_y_shift', False, 0)},
    'scale_ceiling_visibility_': {28: ('_wall_visibility', False, 0), 33: ('multiply_visibility_', True, 0), 38: ('_wall_visibility', False, 0)},
})
drawalls_parallax_texture_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 17, 4, 9, False, [1, 2], [2, 1], 0, '_globalxpanning'],
        [1, 27, 4, 9, False, [1, 2], [2, 2], 0, '_globalypanning'],
        [1, 54, 4, 9, False, [1, 2], [2, 1], 0, '_globalxpanning'],
        [1, 77, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
        [1, 84, 4, 9, False, [1, 2], [2, 4], 0, '_animation_flags'],
        [1, 97, 4, 9, True, [1, 2], [2, 5], 0, 'animateoffs_'],
        [1, 104, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
        [1, 120, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
        [1, 128, 4, 9, False, [1, 2], [2, 6], 0, '_tile_dimensions'],
        [1, 138, 4, 9, False, [1, 2], [2, 7], 0, '_y_shift'],
        [1, 146, 4, 9, False, [1, 2], [2, 8], 0, '_tile_heights'],
        [1, 153, 4, 9, False, [1, 2], [2, 7], 0, '_y_shift'],
        [1, 160, 4, 9, False, [1, 2], [2, 9], 0, '_powers_of_two'],
        [1, 169, 4, 9, False, [1, 2], [2, 7], 0, '_y_shift'],
        [1, 203, 4, 9, False, [1, 2], [2, 10], 0, '_wall_visibility'],
        [1, 208, 4, 9, True, [1, 2], [2, 11], 0, 'multiply_visibility_'],
        [1, 213, 4, 9, False, [1, 2], [2, 10], 0, '_wall_visibility'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'load_ceiling_panning_',
    'load_floor_panning_',
    'apply_parallax_animation_',
    'load_parallax_height_shift_',
    'scale_ceiling_visibility_',
    'scale_floor_visibility_',
), drawalls_parallax_texture_records))


LEAVES.update({
    'drawalls_parallax_ceiling_height_origin_inputs_': (0x6ae5b, 53),
    'drawalls_parallax_ceiling_shift_origin_': (0x6ae90, 28),
    'drawalls_parallax_ceiling_shift_scale_': (0x6aeac, 2),
    'drawalls_parallax_ceiling_save_coordinates_': (0x6aeae, 11),
    'drawalls_parallax_ceiling_test_vertical_flip_': (0x6aeb9, 3),
    'drawalls_parallax_ceiling_prepare_flip_scale_': (0x6aebe, 2),
    'drawalls_parallax_ceiling_prepare_flip_origin_': (0x6aec0, 2),
    'drawalls_parallax_ceiling_flip_scale_': (0x6aec2, 2),
    'drawalls_parallax_ceiling_flip_origin_': (0x6aec4, 2),
    'drawalls_parallax_ceiling_store_flipped_scale_': (0x6aec6, 6),
    'drawalls_parallax_ceiling_store_flipped_origin_': (0x6aecc, 5),
    'drawalls_parallax_ceiling_sky_index_': (0x6aed1, 56),
    'drawalls_parallax_floor_height_origin_inputs_': (0x6b496, 53),
    'drawalls_parallax_floor_shift_origin_': (0x6b4cb, 28),
    'drawalls_parallax_floor_shift_scale_': (0x6b4e7, 2),
    'drawalls_parallax_floor_save_coordinates_': (0x6b4e9, 11),
    'drawalls_parallax_floor_test_vertical_flip_': (0x6b4f4, 3),
    'drawalls_parallax_floor_prepare_flip_scale_': (0x6b4f9, 2),
    'drawalls_parallax_floor_prepare_flip_origin_': (0x6b4fb, 2),
    'drawalls_parallax_floor_flip_scale_': (0x6b4fd, 2),
    'drawalls_parallax_floor_flip_origin_': (0x6b4ff, 2),
    'drawalls_parallax_floor_store_flipped_scale_': (0x6b501, 6),
    'drawalls_parallax_floor_store_flipped_origin_': (0x6b507, 5),
    'drawalls_parallax_floor_sky_index_': (0x6b50c, 56),
})
LEAF_CODE_SLICES.update({
    'drawalls_parallax_ceiling_height_origin_inputs_': ('set_ceiling_parallax_vertical_', 8, 61, 145),
    'drawalls_parallax_ceiling_shift_origin_': ('set_ceiling_parallax_vertical_', 64, 92, 145),
    'drawalls_parallax_ceiling_shift_scale_': ('set_ceiling_parallax_vertical_', 95, 97, 145),
    'drawalls_parallax_ceiling_save_coordinates_': ('set_ceiling_parallax_vertical_', 102, 113, 145),
    'drawalls_parallax_ceiling_test_vertical_flip_': ('parallax_vertical_flip_', 0, 3, 12),
    'drawalls_parallax_ceiling_prepare_flip_scale_': ('negate_parallax_scale_', 0, 2, 5),
    'drawalls_parallax_ceiling_prepare_flip_origin_': ('set_ceiling_parallax_vertical_', 119, 121, 145),
    'drawalls_parallax_ceiling_flip_scale_': ('negate_parallax_scale_', 2, 4, 5),
    'drawalls_parallax_ceiling_flip_origin_': ('set_ceiling_parallax_vertical_', 121, 123, 145),
    'drawalls_parallax_ceiling_store_flipped_scale_': ('store_parallax_scale_', 0, 6, 7),
    'drawalls_parallax_ceiling_store_flipped_origin_': ('set_ceiling_parallax_vertical_', 131, 136, 145),
    'drawalls_parallax_ceiling_sky_index_': ('set_parallax_sky_index_', 8, 64, 71),
    'drawalls_parallax_floor_height_origin_inputs_': ('set_floor_parallax_vertical_', 7, 60, 143),
    'drawalls_parallax_floor_shift_origin_': ('set_ceiling_parallax_vertical_', 64, 92, 145),
    'drawalls_parallax_floor_shift_scale_': ('set_ceiling_parallax_vertical_', 95, 97, 145),
    'drawalls_parallax_floor_save_coordinates_': ('set_ceiling_parallax_vertical_', 102, 113, 145),
    'drawalls_parallax_floor_test_vertical_flip_': ('parallax_vertical_flip_', 0, 3, 12),
    'drawalls_parallax_floor_prepare_flip_scale_': ('negate_parallax_scale_', 0, 2, 5),
    'drawalls_parallax_floor_prepare_flip_origin_': ('set_ceiling_parallax_vertical_', 119, 121, 145),
    'drawalls_parallax_floor_flip_scale_': ('negate_parallax_scale_', 2, 4, 5),
    'drawalls_parallax_floor_flip_origin_': ('set_ceiling_parallax_vertical_', 121, 123, 145),
    'drawalls_parallax_floor_store_flipped_scale_': ('store_parallax_scale_', 0, 6, 7),
    'drawalls_parallax_floor_store_flipped_origin_': ('set_ceiling_parallax_vertical_', 131, 136, 145),
    'drawalls_parallax_floor_sky_index_': ('set_parallax_sky_index_', 8, 64, 71),
})
LEAF_CONTEXT_SHA256.update({
    'set_ceiling_parallax_vertical_': '6d912dc27cdfd5fb434d11306cc1cdd9924142f3d2b666416bb4cbdce3e491fc',
    'set_floor_parallax_vertical_': 'efa04f235cb903902b21853814f40f44b2af2fce17540493bacf40b6d0a75848',
    'set_parallax_sky_index_': '012511bfc568155781d6c6c7af23dacb4f7e017687941e7d43ab948e1f7a1ea4',
    'negate_parallax_scale_': 'e0f6bf59ef9a1aaba85c15535a4c050e2bed6326c46ac5b930e03b2e689a4788',
    'store_parallax_scale_': '9cbc46d7394dc0ee5606c42e86ab0a0edb6901c0d8ebc24f23d8223ba921f841',
    'parallax_vertical_flip_': '12cba788455b342530edea8971e679b101af501cc2e0e1a9909d9a15d461baf3',
})
LEAF_CONTEXT_FIXUPS.update({
    'set_ceiling_parallax_vertical_': {16: ('_y_shift', False, 0), 23: ('_picture', False, 0), 29: ('_parallaxyoffs', False, 0), 39: ('_tile_heights', False, 0), 45: ('_y_shift', False, 0), 55: ('_globalypanning', False, 0), 72: ('_y_shift', False, 0), 88: ('_orientation_high', False, 0), 104: ('_globalzd', False, 0), 109: ('_globalyscale', False, 0), 127: ('_globalyscale', False, 0), 132: ('_globalzd', False, 0)},
    'set_floor_parallax_vertical_': {15: ('_y_shift', False, 0), 22: ('_picture', False, 0), 28: ('_parallaxyoffs', False, 0), 38: ('_tile_heights', False, 0), 44: ('_y_shift', False, 0), 54: ('_globalypanning', False, 0), 71: ('_y_shift', False, 0), 87: ('_orientation_high', False, 0), 103: ('_globalzd', False, 0), 108: ('_globalyscale', False, 0), 126: ('_globalyscale', False, 0), 131: ('_globalzd', False, 0)},
    'set_parallax_sky_index_': {11: ('_picture', False, 0), 17: ('_tile_dimensions', False, 0), 38: ('_pskybits_fate', False, 0), 56: ('_bunchfirst', False, 0)},
    'store_parallax_scale_': {2: ('_globalyscale', False, 0)},
})
drawalls_parallax_coordinate_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 16, 4, 9, False, [1, 2], [2, 1], 0, '_y_shift'],
        [1, 23, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 29, 4, 9, False, [1, 2], [2, 3], 0, '_parallaxyoffs'],
        [1, 39, 4, 9, False, [1, 2], [2, 4], 0, '_tile_heights'],
        [1, 45, 4, 9, False, [1, 2], [2, 1], 0, '_y_shift'],
        [1, 55, 4, 9, False, [1, 2], [2, 5], 0, '_globalypanning'],
        [1, 72, 4, 9, False, [1, 2], [2, 1], 0, '_y_shift'],
        [1, 88, 4, 9, False, [1, 2], [2, 6], 0, '_orientation_high'],
        [1, 104, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 109, 4, 9, False, [1, 2], [2, 8], 0, '_globalyscale'],
        [1, 127, 4, 9, False, [1, 2], [2, 8], 0, '_globalyscale'],
        [1, 132, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 160, 4, 9, False, [1, 2], [2, 1], 0, '_y_shift'],
        [1, 167, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 173, 4, 9, False, [1, 2], [2, 3], 0, '_parallaxyoffs'],
        [1, 183, 4, 9, False, [1, 2], [2, 4], 0, '_tile_heights'],
        [1, 189, 4, 9, False, [1, 2], [2, 1], 0, '_y_shift'],
        [1, 199, 4, 9, False, [1, 2], [2, 5], 0, '_globalypanning'],
        [1, 216, 4, 9, False, [1, 2], [2, 1], 0, '_y_shift'],
        [1, 232, 4, 9, False, [1, 2], [2, 6], 0, '_orientation_high'],
        [1, 248, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 253, 4, 9, False, [1, 2], [2, 8], 0, '_globalyscale'],
        [1, 271, 4, 9, False, [1, 2], [2, 8], 0, '_globalyscale'],
        [1, 276, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 299, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 305, 4, 9, False, [1, 2], [2, 9], 0, '_tile_dimensions'],
        [1, 326, 4, 9, False, [1, 2], [2, 10], 0, '_pskybits_fate'],
        [1, 344, 4, 9, False, [1, 2], [2, 11], 0, '_bunchfirst'],
        [1, 366, 4, 9, False, [1, 2], [2, 8], 0, '_globalyscale'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'set_ceiling_parallax_vertical_',
    'set_floor_parallax_vertical_',
    'set_parallax_sky_index_',
    'negate_parallax_scale_',
    'store_parallax_scale_',
    'parallax_vertical_flip_',
), drawalls_parallax_coordinate_records))


DATA_OFFSETS.update({'_sky_columns': 0x19ffe0, '_sky_values': 0x1a4ae0})
FUNCTION_ADDRESSES['wallscan_'] = 0x48586
LEAVES.update({
    'drawalls_ceiling_sky_record_scan_': (0x6b1a9, 15),
    'drawalls_ceiling_sky_test_remaining_columns_': (0x6b1be, 2),
    'drawalls_ceiling_sky_read_initial_sky_angle_': (0x6b1c6, 38),
    'drawalls_ceiling_sky_read_sky_range_': (0x6b1ec, 60),
    'drawalls_ceiling_sky_same_tile_test_': (0x6b228, 4),
    'drawalls_ceiling_sky_uniform_run_arguments_': (0x6b22e, 24),
    'drawalls_ceiling_sky_begin_runs_': (0x6b24b, 2),
    'drawalls_ceiling_sky_column_limit_': (0x6b24d, 18),
    'drawalls_ceiling_sky_read_column_angle_': (0x6b261, 11),
    'drawalls_ceiling_sky_select_column_picture_': (0x6b26c, 29),
    'drawalls_ceiling_sky_changed_run_arguments_': (0x6b28b, 20),
    'drawalls_ceiling_sky_changed_run_end_': (0x6b29f, 3),
    'drawalls_ceiling_sky_changed_run_start_': (0x6b2a2, 2),
    'drawalls_ceiling_sky_draw_changed_run_': (0x6b2a4, 5),
    'drawalls_ceiling_sky_update_run_': (0x6b2a9, 12),
    'drawalls_ceiling_sky_advance_column_': (0x6b2b5, 1),
    'drawalls_ceiling_sky_test_final_run_': (0x6b2b8, 2),
    'drawalls_ceiling_sky_final_run_arguments_': (0x6b2bc, 29),
    'drawalls_ceiling_sky_load_base_picture_': (0x6b2d9, 4),
    'drawalls_ceiling_sky_restore_base_picture_': (0x6b2dd, 6),
    'drawalls_floor_sky_record_scan_': (0x6b7e3, 15),
    'drawalls_floor_sky_test_remaining_columns_': (0x6b7f8, 2),
    'drawalls_floor_sky_read_initial_sky_angle_': (0x6b800, 38),
    'drawalls_floor_sky_read_sky_range_': (0x6b826, 60),
    'drawalls_floor_sky_same_tile_test_': (0x6b862, 4),
    'drawalls_floor_sky_uniform_run_arguments_': (0x6b868, 24),
    'drawalls_floor_sky_begin_runs_': (0x6b885, 2),
    'drawalls_floor_sky_column_limit_': (0x6b887, 18),
    'drawalls_floor_sky_read_column_angle_': (0x6b89b, 11),
    'drawalls_floor_sky_select_column_picture_': (0x6b8a6, 29),
    'drawalls_floor_sky_changed_run_arguments_': (0x6b8c5, 15),
    'drawalls_floor_sky_changed_run_values_': (0x6b8d4, 5),
    'drawalls_floor_sky_changed_run_end_': (0x6b8d9, 3),
    'drawalls_floor_sky_changed_run_start_': (0x6b8dc, 2),
    'drawalls_floor_sky_draw_changed_run_': (0x6b8de, 5),
    'drawalls_floor_sky_update_run_': (0x6b8e3, 12),
    'drawalls_floor_sky_advance_column_': (0x6b8ef, 1),
    'drawalls_floor_sky_test_final_run_': (0x6b8f2, 2),
    'drawalls_floor_sky_final_run_arguments_': (0x6b8f6, 15),
    'drawalls_floor_sky_draw_final_run_': (0x6b905, 14),
    'drawalls_floor_sky_load_base_picture_': (0x6b913, 4),
    'drawalls_floor_sky_restore_base_picture_': (0x6b917, 6),
})
LEAF_CODE_SLICES.update({
    'drawalls_ceiling_sky_record_scan_': ('record_sky_scan_', 8, 23, 38),
    'drawalls_ceiling_sky_test_remaining_columns_': ('sky_has_columns_', 0, 2, 11),
    'drawalls_ceiling_sky_read_initial_sky_angle_': ('load_sky_final_range_', 8, 46, 131),
    'drawalls_ceiling_sky_read_sky_range_': ('load_sky_final_range_', 49, 109, 131),
    'drawalls_ceiling_sky_same_tile_test_': ('load_sky_final_range_', 112, 116, 131),
    'drawalls_ceiling_sky_uniform_run_arguments_': ('draw_ceiling_sky_uniform_', 3, 27, 29),
    'drawalls_ceiling_sky_begin_runs_': ('begin_sky_runs_', 1, 3, 5),
    'drawalls_ceiling_sky_column_limit_': ('sky_column_in_range_', 6, 24, 37),
    'drawalls_ceiling_sky_read_column_angle_': ('select_sky_column_picture_', 8, 19, 66),
    'drawalls_ceiling_sky_select_column_picture_': ('select_sky_column_picture_', 22, 51, 66),
    'drawalls_ceiling_sky_changed_run_arguments_': ('draw_ceiling_sky_run_', 3, 23, 33),
    'drawalls_ceiling_sky_changed_run_end_': ('draw_ceiling_sky_run_', 25, 28, 33),
    'drawalls_ceiling_sky_changed_run_start_': ('draw_ceiling_sky_run_', 23, 25, 33),
    'drawalls_ceiling_sky_draw_changed_run_': ('draw_ceiling_sky_tail_', 27, 32, 36),
    'drawalls_ceiling_sky_update_run_': ('update_sky_run_', 6, 18, 23),
    'drawalls_ceiling_sky_advance_column_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_ceiling_sky_test_final_run_': ('sky_last_run_has_columns_', 0, 2, 10),
    'drawalls_ceiling_sky_final_run_arguments_': ('draw_ceiling_sky_tail_', 3, 32, 36),
    'drawalls_ceiling_sky_load_base_picture_': ('restore_sky_picture_', 6, 10, 12),
    'drawalls_ceiling_sky_restore_base_picture_': ('update_sky_run_', 12, 18, 23),
    'drawalls_floor_sky_record_scan_': ('record_sky_scan_', 8, 23, 38),
    'drawalls_floor_sky_test_remaining_columns_': ('sky_has_columns_', 0, 2, 11),
    'drawalls_floor_sky_read_initial_sky_angle_': ('load_sky_final_range_', 8, 46, 131),
    'drawalls_floor_sky_read_sky_range_': ('load_sky_final_range_', 49, 109, 131),
    'drawalls_floor_sky_same_tile_test_': ('load_sky_final_range_', 112, 116, 131),
    'drawalls_floor_sky_uniform_run_arguments_': ('draw_floor_sky_uniform_', 3, 27, 29),
    'drawalls_floor_sky_begin_runs_': ('begin_sky_runs_', 1, 3, 5),
    'drawalls_floor_sky_column_limit_': ('sky_column_in_range_', 6, 24, 37),
    'drawalls_floor_sky_read_column_angle_': ('select_sky_column_picture_', 8, 19, 66),
    'drawalls_floor_sky_select_column_picture_': ('select_sky_column_picture_', 22, 51, 66),
    'drawalls_floor_sky_changed_run_arguments_': ('draw_floor_sky_run_', 3, 18, 20),
    'drawalls_floor_sky_changed_run_values_': ('draw_ceiling_sky_run_', 18, 23, 33),
    'drawalls_floor_sky_changed_run_end_': ('draw_ceiling_sky_run_', 25, 28, 33),
    'drawalls_floor_sky_changed_run_start_': ('draw_ceiling_sky_run_', 23, 25, 33),
    'drawalls_floor_sky_draw_changed_run_': ('draw_ceiling_sky_tail_', 27, 32, 36),
    'drawalls_floor_sky_update_run_': ('update_sky_run_', 6, 18, 23),
    'drawalls_floor_sky_advance_column_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_floor_sky_test_final_run_': ('sky_last_run_has_columns_', 0, 2, 10),
    'drawalls_floor_sky_final_run_arguments_': ('draw_floor_sky_tail_', 3, 18, 20),
    'drawalls_floor_sky_draw_final_run_': ('draw_ceiling_sky_tail_', 18, 32, 36),
    'drawalls_floor_sky_load_base_picture_': ('restore_sky_picture_', 6, 10, 12),
    'drawalls_floor_sky_restore_base_picture_': ('update_sky_run_', 12, 18, 23),
})
LEAF_CONTEXT_SHA256.update({
    'record_sky_scan_': 'cc6005e7c87f34e54b1435a97185b7d05f35746f5e343b9b79c27fc08e2ce3ba',
    'sky_has_columns_': '51177b2be1738aced2e3e69a0cd752b6d2be6aeead736c2938a798612cea0a0e',
    'load_sky_final_range_': 'bc5f0ded188a7d59ddd5caa34aed748bac18dd4d39f52b94859fc9c7e3986509',
    'sky_column_in_range_': '8c22acf799b2840ec56168783c57bb3be3ccf9336f103f2ea823181fcc48523b',
    'select_sky_column_picture_': '5936ba55bbf98568c1b895ad694e2aeec6322060c7f90a2288b9b9f8f01fdb83',
    'update_sky_run_': '9fbb8ca2f544bc36215748d894f79e2fffe548a1093e80ccf9f09a6a939ef4f6',
    'restore_sky_picture_': 'b4adf46d2fe55aaa4484c0597d2447bf18eb226cfaded5bb526de6d18950458b',
    'draw_ceiling_sky_run_': 'c69690bb40fff7b2dd02d0f772922e0f3dd06e8a48b86f8bd63958b4c4990c67',
    'draw_floor_sky_run_': 'aec1ec4de33c97a91ab81963914b1adde18941104dce7085b843005934ea45ab',
    'begin_sky_runs_': '3a7e1bac808b605b23ecbe7e836bcac79a63e0e5dae5a96fd74afa29183d2de6',
    'advance_sky_column_': '2fce3b5950fb85d424b1d328e6d4bf541073852504af29f5d50eb9c50f531325',
    'sky_last_run_has_columns_': '5d790eee6c0b7314a4180033c25938b58d3301239e42d2ec2f43585dabd1b281',
    'draw_ceiling_sky_uniform_': '15505a1546afb70d24bb048bb3086547eddd46bc73d9b3781903bc0d8d2c0c87',
    'draw_floor_sky_uniform_': '4f184a1f861707db7620f383d7d6779da0a55b96443d667f4de353bcfc78027a',
    'draw_ceiling_sky_tail_': '496d0cb46eecec47a2e4631f3967c147c47f10b857959d481a635eb17059347a',
    'draw_floor_sky_tail_': '04c88ffee643caf9711b1d6a517e2480c4305d75679a62d706dc6b8c56c378c6',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_sky_final_range_': {11: ('_picture', False, 0), 21: ('_tile_dimensions', False, 0), 42: ('_sky_columns', False, 0), 59: ('_pskyoff', False, 0), 72: ('_bunchlast', False, 0), 82: ('_picture', False, 0), 88: ('_right_bound', False, 0), 94: ('_sky_columns', False, 0), 101: ('_sky_columns', False, 0)},
    'sky_column_in_range_': {13: ('_bunchlast', False, 0), 20: ('_right_bound', False, 0)},
    'select_sky_column_picture_': {15: ('_sky_columns', False, 0), 32: ('_pskyoff', False, 0), 41: ('_picture', False, 0)},
    'update_sky_run_': {14: ('_picture', False, 0)},
    'draw_ceiling_sky_run_': {4: ('_sky_columns', False, 0), 9: ('_upper_clip_edge', False, 0), 14: ('_upper_plane_edge', False, 0), 19: ('_sky_values', False, 0)},
    'draw_floor_sky_run_': {4: ('_sky_columns', False, 0), 9: ('_lower_clip_edge', False, 0), 14: ('_lower_plane_edge', False, 0)},
    'draw_ceiling_sky_uniform_': {4: ('_sky_columns', False, 0), 9: ('_upper_clip_edge', False, 0), 16: ('_sky_values', False, 0), 23: ('_upper_plane_edge', False, 0)},
    'draw_floor_sky_uniform_': {4: ('_sky_columns', False, 0), 9: ('_lower_clip_edge', False, 0), 16: ('_sky_values', False, 0), 23: ('_lower_plane_edge', False, 0)},
    'draw_ceiling_sky_tail_': {4: ('_sky_columns', False, 0), 9: ('_upper_clip_edge', False, 0), 14: ('_upper_plane_edge', False, 0), 19: ('_sky_values', False, 0), 28: ('wallscan_', True, 0)},
    'draw_floor_sky_tail_': {4: ('_sky_columns', False, 0), 9: ('_lower_clip_edge', False, 0), 14: ('_lower_plane_edge', False, 0)},
})
drawalls_parallax_flush_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 60, 4, 9, False, [1, 2], [2, 1], 0, '_picture'],
        [1, 70, 4, 9, False, [1, 2], [2, 2], 0, '_tile_dimensions'],
        [1, 91, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 108, 4, 9, False, [1, 2], [2, 4], 0, '_pskyoff'],
        [1, 121, 4, 9, False, [1, 2], [2, 5], 0, '_bunchlast'],
        [1, 131, 4, 9, False, [1, 2], [2, 1], 0, '_picture'],
        [1, 137, 4, 9, False, [1, 2], [2, 6], 0, '_right_bound'],
        [1, 143, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 150, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 193, 4, 9, False, [1, 2], [2, 5], 0, '_bunchlast'],
        [1, 200, 4, 9, False, [1, 2], [2, 6], 0, '_right_bound'],
        [1, 232, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 249, 4, 9, False, [1, 2], [2, 4], 0, '_pskyoff'],
        [1, 258, 4, 9, False, [1, 2], [2, 1], 0, '_picture'],
        [1, 297, 4, 9, False, [1, 2], [2, 1], 0, '_picture'],
        [1, 322, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 327, 4, 9, False, [1, 2], [2, 7], 0, '_upper_clip_edge'],
        [1, 332, 4, 9, False, [1, 2], [2, 8], 0, '_upper_plane_edge'],
        [1, 337, 4, 9, False, [1, 2], [2, 9], 0, '_sky_values'],
        [1, 355, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 360, 4, 9, False, [1, 2], [2, 10], 0, '_lower_clip_edge'],
        [1, 365, 4, 9, False, [1, 2], [2, 11], 0, '_lower_plane_edge'],
        [1, 394, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 399, 4, 9, False, [1, 2], [2, 7], 0, '_upper_clip_edge'],
        [1, 406, 4, 9, False, [1, 2], [2, 9], 0, '_sky_values'],
        [1, 413, 4, 9, False, [1, 2], [2, 8], 0, '_upper_plane_edge'],
        [1, 423, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 428, 4, 9, False, [1, 2], [2, 10], 0, '_lower_clip_edge'],
        [1, 435, 4, 9, False, [1, 2], [2, 9], 0, '_sky_values'],
        [1, 442, 4, 9, False, [1, 2], [2, 11], 0, '_lower_plane_edge'],
        [1, 452, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 457, 4, 9, False, [1, 2], [2, 7], 0, '_upper_clip_edge'],
        [1, 462, 4, 9, False, [1, 2], [2, 8], 0, '_upper_plane_edge'],
        [1, 467, 4, 9, False, [1, 2], [2, 9], 0, '_sky_values'],
        [1, 476, 4, 9, True, [1, 2], [2, 12], 0, 'wallscan_'],
        [1, 488, 4, 9, False, [1, 2], [2, 3], 0, '_sky_columns'],
        [1, 493, 4, 9, False, [1, 2], [2, 10], 0, '_lower_clip_edge'],
        [1, 498, 4, 9, False, [1, 2], [2, 11], 0, '_lower_plane_edge'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'record_sky_scan_',
    'sky_has_columns_',
    'load_sky_final_range_',
    'sky_column_in_range_',
    'select_sky_column_picture_',
    'update_sky_run_',
    'restore_sky_picture_',
    'draw_ceiling_sky_run_',
    'draw_floor_sky_run_',
    'begin_sky_runs_',
    'advance_sky_column_',
    'sky_last_run_has_columns_',
    'draw_ceiling_sky_uniform_',
    'draw_floor_sky_uniform_',
    'draw_ceiling_sky_tail_',
    'draw_floor_sky_tail_',
), drawalls_parallax_flush_records))


DATA_OFFSETS.update({
    '_sky_ceiling_flags': 0x27c3ac, '_sky_floor_flags': 0x27c3ae,
    '_wall_nextsector': 0x2310ac, '_wall_cstat': 0x2310ae,
    '_parallax_type': 0x2891da, '_view_angle': 0x289148,
    '_viewport_center': 0x286b08, '_sky_angle_scale': 0x286b04,
    '_per_column_angles': 0x1dcde0,
})
FUNCTION_ADDRESSES['project_sky_angle_'] = 0x45993
LEAVES.update({
    'drawalls_ceiling_parallax_neighbor_': (0x6af0e, 31),
    'drawalls_ceiling_parallax_neighbor_flags_': (0x6af2f, 22),
    'drawalls_ceiling_parallax_one_way_': (0x6af47, 14),
    'drawalls_ceiling_parallax_left_bound_test_': (0x6af5b, 3),
    'drawalls_ceiling_parallax_left_bound_': (0x6af60, 11),
    'drawalls_ceiling_parallax_angle_table_test_': (0x6af6b, 14),
    'drawalls_ceiling_parallax_begin_projection_': (0x6af7b, 6),
    'drawalls_ceiling_parallax_perspective_inputs_': (0x6af83, 16),
    'drawalls_ceiling_parallax_perspective_angle_': (0x6af99, 20),
    'drawalls_ceiling_parallax_projected_column_': (0x6afad, 9),
    'drawalls_ceiling_parallax_projection_limit_': (0x6afb6, 11),
    'drawalls_ceiling_parallax_begin_table_': (0x6afc5, 10),
    'drawalls_ceiling_parallax_view_and_table_angle_': (0x6afd1, 17),
    'drawalls_ceiling_parallax_wrap_table_angle_': (0x6afe2, 6),
    'drawalls_ceiling_parallax_next_angle_column_': (0x6afe8, 1),
    'drawalls_ceiling_parallax_table_column_': (0x6afe9, 9),
    'drawalls_ceiling_parallax_table_limit_': (0x6aff2, 11),
    'drawalls_floor_parallax_neighbor_': (0x6b549, 31),
    'drawalls_floor_parallax_neighbor_flags_': (0x6b56a, 15),
    'drawalls_floor_parallax_neighbor_flag_test_': (0x6b579, 7),
    'drawalls_floor_parallax_one_way_': (0x6b582, 14),
    'drawalls_floor_parallax_left_bound_test_': (0x6b596, 3),
    'drawalls_floor_parallax_left_bound_': (0x6b59b, 11),
    'drawalls_floor_parallax_angle_table_test_': (0x6b5a6, 15),
    'drawalls_floor_parallax_begin_projection_': (0x6b5b7, 6),
    'drawalls_floor_parallax_perspective_inputs_': (0x6b5bf, 16),
    'drawalls_floor_parallax_perspective_angle_': (0x6b5d5, 20),
    'drawalls_floor_parallax_projected_column_': (0x6b5e9, 9),
    'drawalls_floor_parallax_projection_limit_': (0x6b5f2, 11),
    'drawalls_floor_parallax_begin_table_': (0x6b601, 10),
    'drawalls_floor_parallax_view_and_table_angle_': (0x6b60d, 15),
    'drawalls_floor_parallax_sum_table_angle_': (0x6b61c, 2),
    'drawalls_floor_parallax_wrap_table_angle_': (0x6b61e, 6),
    'drawalls_floor_parallax_next_angle_column_': (0x6b624, 1),
    'drawalls_floor_parallax_table_column_': (0x6b625, 9),
    'drawalls_floor_parallax_table_limit_': (0x6b62e, 11),
})
LEAF_CODE_SLICES.update({
    'drawalls_ceiling_parallax_neighbor_': ('load_sky_neighbor_', 6, 37, 50),
    'drawalls_ceiling_parallax_neighbor_flags_': ('is_ceiling_neighbor_parallax_', 1, 23, 33),
    'drawalls_ceiling_parallax_one_way_': ('is_sky_wall_one_way_', 0, 14, 23),
    'drawalls_ceiling_parallax_left_bound_test_': ('record_sky_left_bound_', 6, 9, 27),
    'drawalls_ceiling_parallax_left_bound_': ('record_sky_left_bound_', 11, 22, 27),
    'drawalls_ceiling_parallax_angle_table_test_': ('ceiling_uses_angle_table_', 6, 20, 33),
    'drawalls_ceiling_parallax_begin_projection_': ('begin_sky_angle_projection_', 1, 7, 9),
    'drawalls_ceiling_parallax_perspective_inputs_': ('calculate_projected_angle_', 9, 25, 70),
    'drawalls_ceiling_parallax_perspective_angle_': ('calculate_projected_angle_', 30, 50, 70),
    'drawalls_ceiling_parallax_projected_column_': ('calculate_projected_angle_', 53, 62, 70),
    'drawalls_ceiling_parallax_projection_limit_': ('test_eax_sky_angle_range_', 5, 16, 28),
    'drawalls_ceiling_parallax_begin_table_': ('begin_sky_angle_table_', 7, 17, 19),
    'drawalls_ceiling_parallax_view_and_table_angle_': ('calculate_ceiling_table_angle_', 3, 20, 43),
    'drawalls_ceiling_parallax_wrap_table_angle_': ('calculate_ceiling_table_angle_', 21, 27, 43),
    'drawalls_ceiling_parallax_next_angle_column_': ('calculate_ceiling_table_angle_', 20, 21, 43),
    'drawalls_ceiling_parallax_table_column_': ('calculate_ceiling_table_angle_', 30, 39, 43),
    'drawalls_ceiling_parallax_table_limit_': ('test_edx_sky_angle_range_', 6, 17, 30),
    'drawalls_floor_parallax_neighbor_': ('load_sky_neighbor_', 6, 37, 50),
    'drawalls_floor_parallax_neighbor_flags_': ('is_floor_neighbor_parallax_', 1, 16, 18),
    'drawalls_floor_parallax_neighbor_flag_test_': ('is_ceiling_neighbor_parallax_', 16, 23, 33),
    'drawalls_floor_parallax_one_way_': ('is_sky_wall_one_way_', 0, 14, 23),
    'drawalls_floor_parallax_left_bound_test_': ('record_sky_left_bound_', 6, 9, 27),
    'drawalls_floor_parallax_left_bound_': ('record_sky_left_bound_', 11, 22, 27),
    'drawalls_floor_parallax_angle_table_test_': ('floor_uses_angle_table_', 7, 22, 36),
    'drawalls_floor_parallax_begin_projection_': ('begin_sky_angle_projection_', 1, 7, 9),
    'drawalls_floor_parallax_perspective_inputs_': ('calculate_projected_angle_', 9, 25, 70),
    'drawalls_floor_parallax_perspective_angle_': ('calculate_projected_angle_', 30, 50, 70),
    'drawalls_floor_parallax_projected_column_': ('calculate_projected_angle_', 53, 62, 70),
    'drawalls_floor_parallax_projection_limit_': ('test_edx_sky_angle_range_', 6, 17, 30),
    'drawalls_floor_parallax_begin_table_': ('begin_sky_angle_table_', 7, 17, 19),
    'drawalls_floor_parallax_view_and_table_angle_': ('calculate_floor_table_angle_', 3, 18, 20),
    'drawalls_floor_parallax_sum_table_angle_': ('calculate_ceiling_table_angle_', 18, 20, 43),
    'drawalls_floor_parallax_wrap_table_angle_': ('calculate_ceiling_table_angle_', 21, 27, 43),
    'drawalls_floor_parallax_next_angle_column_': ('calculate_ceiling_table_angle_', 20, 21, 43),
    'drawalls_floor_parallax_table_column_': ('calculate_ceiling_table_angle_', 30, 39, 43),
    'drawalls_floor_parallax_table_limit_': ('test_eax_sky_angle_range_', 5, 16, 28),
})
LEAF_CONTEXT_SHA256.update({
    'load_sky_neighbor_': 'eedfd59e6ff4d409e125b74cab2fbd51f7fc5714c1b86b8ed2c03bdec21f40ab',
    'is_ceiling_neighbor_parallax_': 'dee86e7c540a78cbd9df8415a058c91a6cab63b7ce68fabf7e0ad0412bdfdb20',
    'is_floor_neighbor_parallax_': '8649c73ed2eea0d8abcdc81b8c350383ebb6fbb0201acc0fd1031564156bde4e',
    'is_sky_wall_one_way_': '88619f7ea4f99739362b8c2d466c14c91995f6bf335d4d5ad8bd2791e4f9477b',
    'record_sky_left_bound_': '3e45c52edb5af310de80cb865daaaf4579711ea38c57742012b41b89191b0876',
    'ceiling_uses_angle_table_': '9bc7b0dec1ae415062b7fd9b185da61090073c5de3a38e189d6d65d3f484f2f0',
    'floor_uses_angle_table_': '980bcf6a7eecef030492fb3f01fcd0d572471185b9bd8263683e9ad8de83edad',
    'begin_sky_angle_projection_': '63c041c08bea1ff6676083fee81af698e9dd9b4a7b142fe05ada0092569e5fe3',
    'begin_sky_angle_table_': 'fea00e4fb6f6548ba605fb860667d37b292049e9553771dc52ebc1894f0b332d',
    'calculate_projected_angle_': '92dff96b30ce8cb82db8f047050bc4cf1fc064b288e0fcf876991e9dc48a8ac4',
    'calculate_ceiling_table_angle_': '0e56fe142b2403576268e4bc529a99522114aa2f2da83b451cecb60f133bb72e',
    'calculate_floor_table_angle_': '794072d9d2345ca9d7415b899f6c8075a4fddd02208f076df1573f512429ead3',
    'test_eax_sky_angle_range_': '3802fa1fa022494b3d9f3b6c87c1b0013f938e50522fe3c295d8edd3d22b0bcd',
    'test_edx_sky_angle_range_': '0498d9eaafa08319cd4b618401997ee14ab35265d87778341a94daa1f593b9de',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_sky_neighbor_': {10: ('_scan_wall', False, 0), 26: ('_wall_nextsector', False, 0)},
    'is_ceiling_neighbor_parallax_': {12: ('_sky_ceiling_flags', False, 0)},
    'is_floor_neighbor_parallax_': {12: ('_sky_floor_flags', False, 0)},
    'is_sky_wall_one_way_': {3: ('_wall_cstat', False, 0)},
    'record_sky_left_bound_': {18: ('_left_bound', False, 0)},
    'ceiling_uses_angle_table_': {11: ('_parallax_type', False, 0)},
    'floor_uses_angle_table_': {13: ('_parallax_type', False, 0)},
    'begin_sky_angle_projection_': {3: ('_left_bound', False, 0)},
    'begin_sky_angle_table_': {13: ('_left_bound', False, 0)},
    'calculate_projected_angle_': {11: ('_viewport_center', False, 0), 19: ('_sky_angle_scale', False, 0), 26: ('project_sky_angle_', True, 0), 33: ('_view_angle', False, 0), 58: ('_sky_columns', False, 4294967292)},
    'calculate_ceiling_table_angle_': {6: ('_view_angle', False, 0), 14: ('_per_column_angles', False, 0), 35: ('_sky_columns', False, 4294967292)},
    'calculate_floor_table_angle_': {6: ('_view_angle', False, 0), 14: ('_per_column_angles', False, 0)},
    'test_eax_sky_angle_range_': {12: ('_right_bound', False, 0)},
    'test_edx_sky_angle_range_': {13: ('_right_bound', False, 0)},
})
drawalls_parallax_columns_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 10, 4, 9, False, [1, 2], [2, 1], 0, '_scan_wall'],
        [1, 26, 4, 9, False, [1, 2], [2, 2], 0, '_wall_nextsector'],
        [1, 62, 4, 9, False, [1, 2], [2, 3], 0, '_sky_ceiling_flags'],
        [1, 95, 4, 9, False, [1, 2], [2, 4], 0, '_sky_floor_flags'],
        [1, 104, 4, 9, False, [1, 2], [2, 5], 0, '_wall_cstat'],
        [1, 142, 4, 9, False, [1, 2], [2, 6], 0, '_left_bound'],
        [1, 162, 4, 9, False, [1, 2], [2, 7], 0, '_parallax_type'],
        [1, 197, 4, 9, False, [1, 2], [2, 7], 0, '_parallax_type'],
        [1, 223, 4, 9, False, [1, 2], [2, 6], 0, '_left_bound'],
        [1, 242, 4, 9, False, [1, 2], [2, 6], 0, '_left_bound'],
        [1, 259, 4, 9, False, [1, 2], [2, 8], 0, '_viewport_center'],
        [1, 267, 4, 9, False, [1, 2], [2, 9], 0, '_sky_angle_scale'],
        [1, 274, 4, 9, True, [1, 2], [2, 10], 0, 'project_sky_angle_'],
        [1, 281, 4, 9, False, [1, 2], [2, 11], 0, '_view_angle'],
        [1, 306, 4, 9, False, [1, 2], [2, 12], 0, '_sky_columns'],
        [1, 324, 4, 9, False, [1, 2], [2, 11], 0, '_view_angle'],
        [1, 332, 4, 9, False, [1, 2], [2, 13], 0, '_per_column_angles'],
        [1, 353, 4, 9, False, [1, 2], [2, 12], 0, '_sky_columns'],
        [1, 367, 4, 9, False, [1, 2], [2, 11], 0, '_view_angle'],
        [1, 375, 4, 9, False, [1, 2], [2, 13], 0, '_per_column_angles'],
        [1, 393, 4, 9, False, [1, 2], [2, 14], 0, '_right_bound'],
        [1, 422, 4, 9, False, [1, 2], [2, 14], 0, '_right_bound'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'load_sky_neighbor_',
    'is_ceiling_neighbor_parallax_',
    'is_floor_neighbor_parallax_',
    'is_sky_wall_one_way_',
    'record_sky_left_bound_',
    'ceiling_uses_angle_table_',
    'floor_uses_angle_table_',
    'begin_sky_angle_projection_',
    'begin_sky_angle_table_',
    'calculate_projected_angle_',
    'calculate_ceiling_table_angle_',
    'calculate_floor_table_angle_',
    'test_eax_sky_angle_range_',
    'test_edx_sky_angle_range_',
), drawalls_parallax_columns_records))


FUNCTION_ADDRESSES['scale_cosine_depth_'] = 0x45a3c
LEAVES.update({
    'drawalls_ceiling_parallax_depth_mode_': (0x6afff, 17),
    'drawalls_ceiling_parallax_depth_cosine_inputs_': (0x6b01a, 34),
    'drawalls_ceiling_parallax_depth_cosine_store_': (0x6b042, 7),
    'drawalls_ceiling_parallax_depth_flat_value_': (0x6b05b, 6),
    'drawalls_ceiling_parallax_depth_flat_left_': (0x6b061, 6),
    'drawalls_ceiling_parallax_depth_flat_right_': (0x6b067, 6),
    'drawalls_ceiling_parallax_depth_flat_fill_bounds_': (0x6b06d, 18),
    'drawalls_ceiling_parallax_depth_next_scan_': (0x6b19d, 12),
    'drawalls_floor_parallax_depth_mode_': (0x6b63b, 17),
    'drawalls_floor_parallax_depth_cosine_inputs_': (0x6b656, 34),
    'drawalls_floor_parallax_depth_cosine_store_': (0x6b67e, 7),
    'drawalls_floor_parallax_depth_flat_value_': (0x6b697, 6),
    'drawalls_floor_parallax_depth_flat_left_': (0x6b69d, 6),
    'drawalls_floor_parallax_depth_flat_right_': (0x6b6a3, 6),
    'drawalls_floor_parallax_depth_flat_fill_bounds_': (0x6b6a9, 18),
    'drawalls_floor_parallax_depth_next_scan_': (0x6b7d7, 12),
})
LEAF_CODE_SLICES.update({
    'drawalls_ceiling_parallax_depth_mode_': ('sky_depth_uses_cosine_', 7, 24, 38),
    'drawalls_ceiling_parallax_depth_cosine_inputs_': ('calculate_cosine_depth_', 3, 37, 53),
    'drawalls_ceiling_parallax_depth_cosine_store_': ('calculate_cosine_depth_', 42, 49, 53),
    'drawalls_ceiling_parallax_depth_flat_value_': ('load_flat_depth_bounds_', 1, 7, 15),
    'drawalls_ceiling_parallax_depth_flat_left_': ('read_sky_depth_left_', 0, 6, 7),
    'drawalls_ceiling_parallax_depth_flat_right_': ('load_flat_depth_bounds_', 7, 13, 15),
    'drawalls_ceiling_parallax_depth_flat_fill_bounds_': ('setup_flat_depth_fill_', 2, 20, 23),
    'drawalls_ceiling_parallax_depth_next_scan_': ('next_sky_scan_', 6, 18, 23),
    'drawalls_floor_parallax_depth_mode_': ('sky_depth_uses_cosine_', 7, 24, 38),
    'drawalls_floor_parallax_depth_cosine_inputs_': ('calculate_cosine_depth_', 3, 37, 53),
    'drawalls_floor_parallax_depth_cosine_store_': ('calculate_cosine_depth_', 42, 49, 53),
    'drawalls_floor_parallax_depth_flat_value_': ('load_flat_depth_bounds_', 1, 7, 15),
    'drawalls_floor_parallax_depth_flat_left_': ('read_sky_depth_left_', 0, 6, 7),
    'drawalls_floor_parallax_depth_flat_right_': ('load_flat_depth_bounds_', 7, 13, 15),
    'drawalls_floor_parallax_depth_flat_fill_bounds_': ('setup_flat_depth_fill_', 2, 20, 23),
    'drawalls_floor_parallax_depth_next_scan_': ('next_sky_scan_', 6, 18, 23),
})
LEAF_CONTEXT_SHA256.update({
    'sky_depth_uses_cosine_': 'c59393b8eb789d4a94b0ae76c4d001a0925af0904a8847ef0748f9155aebe377',
    'calculate_cosine_depth_': '3cafc76c06f65b22e035883cda30d3fb0b805d11882a98b377e37a2fa983991c',
    'read_sky_depth_left_': '9d2fe2b8f23ce1f25e26ec55052cf6caa1359a1bc38735667f1e8a75d78d1bc3',
    'load_flat_depth_bounds_': '80b07bd6cb8208a32c8cb7a593dd72f99d419590a8c0ccc883f4964cd312ad2f',
    'setup_flat_depth_fill_': '4e39ec71ebf0c5afc52fbb9896013f2562ab4ad68e9a2b35f00469328fe3b4b4',
    'next_sky_scan_': '77bc69ab559bb5af9ec29d3c7b8d0b72790a07a3c84af0b12e426c02896aafc4',
})
LEAF_CONTEXT_FIXUPS.update({
    'sky_depth_uses_cosine_': {14: ('_parallax_type', False, 0)},
    'calculate_cosine_depth_': {7: ('_per_column_angles', False, 0), 25: ('_sine_table', False, 0), 31: ('_viewing_range', False, 0), 38: ('scale_cosine_depth_', True, 0), 45: ('_sky_values', False, 4294967292)},
    'read_sky_depth_left_': {2: ('_left_bound', False, 0)},
    'load_flat_depth_bounds_': {3: ('_viewing_range', False, 0), 9: ('_right_bound', False, 0)},
    'setup_flat_depth_fill_': {14: ('_sky_values', False, 0)},
    'next_sky_scan_': {14: ('_scan_next', False, 0)},
})
drawalls_parallax_depth_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 14, 4, 9, False, [1, 2], [2, 1], 0, '_parallax_type'],
        [1, 45, 4, 9, False, [1, 2], [2, 2], 0, '_per_column_angles'],
        [1, 63, 4, 9, False, [1, 2], [2, 3], 0, '_sine_table'],
        [1, 69, 4, 9, False, [1, 2], [2, 4], 0, '_viewing_range'],
        [1, 76, 4, 9, True, [1, 2], [2, 5], 0, 'scale_cosine_depth_'],
        [1, 83, 4, 9, False, [1, 2], [2, 6], 0, '_sky_values'],
        [1, 93, 4, 9, False, [1, 2], [2, 7], 0, '_left_bound'],
        [1, 101, 4, 9, False, [1, 2], [2, 4], 0, '_viewing_range'],
        [1, 107, 4, 9, False, [1, 2], [2, 8], 0, '_right_bound'],
        [1, 127, 4, 9, False, [1, 2], [2, 6], 0, '_sky_values'],
        [1, 150, 4, 9, False, [1, 2], [2, 9], 0, '_scan_next'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'sky_depth_uses_cosine_',
    'calculate_cosine_depth_',
    'read_sky_depth_left_',
    'load_flat_depth_bounds_',
    'setup_flat_depth_fill_',
    'next_sky_scan_',
), drawalls_parallax_depth_records))
LEAVES.update({
    'drawalls_ceiling_bound_scan_': (0x6b0aa, 4),
    'drawalls_ceiling_bound_': (0x6b0b8, 7),
    'drawalls_floor_bound_': (0x6b700, 11),
    'drawalls_ceiling_last_angle_': (0x6b0cd, 7),
    'drawalls_ceiling_angle_difference_': (0x6b0d6, 8),
    'drawalls_ceiling_same_picture_': (0x6b0de, 11),
    'drawalls_floor_angle_difference_': (0x6b70b, 13),
    'drawalls_floor_same_picture_': (0x6b718, 11),
    'drawalls_ceiling_uniform_last_': (0x6b0ff, 3),
    'drawalls_floor_uniform_last_': (0x6b739, 3),
    'drawalls_ceiling_has_column_': (0x6b10b, 14),
    'drawalls_floor_has_column_': (0x6b745, 14),
    'drawalls_ceiling_next_picture_': (0x6b128, 27),
    'drawalls_floor_picture_index_': (0x6b759, 9),
    'drawalls_floor_tile_offset_': (0x6b762, 12),
    'drawalls_floor_next_picture_': (0x6b76e, 15),
})
LEAF_CODE_SLICES.update({
    'drawalls_ceiling_bound_scan_': ('read_ceiling_gap_bound_', 6, 10, 22),
    'drawalls_ceiling_bound_': ('read_ceiling_gap_bound_', 10, 17, 22),
    'drawalls_floor_bound_': ('read_floor_gap_bound_', 6, 17, 22),
    'drawalls_ceiling_last_angle_': ('read_ceiling_gap_last_angle_', 0, 7, 8),
    'drawalls_ceiling_angle_difference_': ('gap_end_angle_ceiling_', 1, 9, 33),
    'drawalls_ceiling_same_picture_': ('gap_end_angle_ceiling_', 12, 23, 33),
    'drawalls_floor_angle_difference_': ('gap_end_angle_floor_', 1, 14, 16),
    'drawalls_floor_same_picture_': ('gap_end_angle_ceiling_', 12, 23, 33),
    'drawalls_ceiling_uniform_last_': ('set_gap_end_column_', 1, 4, 6),
    'drawalls_floor_uniform_last_': ('set_gap_end_column_', 1, 4, 6),
    'drawalls_ceiling_has_column_': ('sky_gap_has_column_', 6, 20, 33),
    'drawalls_floor_has_column_': ('sky_gap_has_column_', 6, 20, 33),
    'drawalls_ceiling_next_picture_': ('select_ceiling_gap_tile_', 6, 33, 46),
    'drawalls_floor_picture_index_': ('read_floor_gap_tile_index_', 10, 19, 21),
    'drawalls_floor_tile_offset_': ('select_floor_gap_tile_', 6, 18, 20),
    'drawalls_floor_next_picture_': ('select_ceiling_gap_tile_', 18, 33, 46),
})
LEAF_CONTEXT_SHA256.update({
    'read_ceiling_gap_bound_': '2dabf23b6fb3c4b20129df8f219e2e01c3357e5cabc97dd5be1d0ccf104f3047',
    'read_floor_gap_bound_': '8607141ee1eb19077282c562ea55ad2500708ca5ba12d176f81fc6d2c1853920',
    'read_ceiling_gap_last_angle_': '5e3d9cf53389f26e8234ae598465fdbb35c9d1cfef7c0cb9633ff8328274949f',
    'gap_end_angle_ceiling_': '888f4b8542b2962a6190b8207f6746bde751d5c657d7de8e2ce824069981cd47',
    'gap_end_angle_floor_': '23d4d8e0b065487ab050045c1c5796295c161530b3574a9d11b8f82c1a702880',
    'sky_gap_has_column_': '09243f942812357b6423299685e721e82378fc1931e2f86d475fe790e473462c',
    'read_floor_gap_tile_index_': '9caf7a1c999fe6779d1c542db0eda8ce7b6a2f75b9387d769932f020b67713ff',
    'select_ceiling_gap_tile_': 'f20641eed3320151db955efbf83d2813c620e19fd3fdeb0f3c6ea0cfbfc697ea',
    'select_floor_gap_tile_': '74ac971111a083b4e1afbb65463be82f3eab62de787cd395e9e4e34321b1e858',
    'set_gap_end_column_': '16f6b6d83de9b8ec4c0f7765e97be5d21bbb8c6b0889193e07e117085d9a9c2b',
})
LEAF_CONTEXT_FIXUPS.update({
    'read_ceiling_gap_bound_': {13: ('_left_bound', False, 0)},
    'read_floor_gap_bound_': {13: ('_left_bound', False, 0)},
    'read_ceiling_gap_last_angle_': {3: ('_sky_columns', False, 4294967292)},
    'gap_end_angle_ceiling_': {3: ('_sky_columns', False, 0), 17: ('_picture', False, 0)},
    'gap_end_angle_floor_': {3: ('_sky_columns', False, 0), 10: ('_sky_columns', False, 4294967292)},
    'sky_gap_has_column_': {16: ('_left_bound', False, 0)},
    'read_floor_gap_tile_index_': {13: ('_sky_columns', False, 0)},
    'select_ceiling_gap_tile_': {14: ('_pskyoff', False, 0), 23: ('_picture', False, 0)},
    'select_floor_gap_tile_': {14: ('_pskyoff', False, 0)},
})
drawalls_parallax_gap_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 13, 4, 9, False, [1, 2], [2, 1], 0, '_left_bound'],
        [1, 35, 4, 9, False, [1, 2], [2, 1], 0, '_left_bound'],
        [1, 47, 4, 9, False, [1, 2], [2, 2], 0, '_sky_columns'],
        [1, 55, 4, 9, False, [1, 2], [2, 2], 0, '_sky_columns'],
        [1, 69, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
        [1, 88, 4, 9, False, [1, 2], [2, 2], 0, '_sky_columns'],
        [1, 95, 4, 9, False, [1, 2], [2, 2], 0, '_sky_columns'],
        [1, 117, 4, 9, False, [1, 2], [2, 1], 0, '_left_bound'],
        [1, 147, 4, 9, False, [1, 2], [2, 2], 0, '_sky_columns'],
        [1, 169, 4, 9, False, [1, 2], [2, 4], 0, '_pskyoff'],
        [1, 178, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
        [1, 215, 4, 9, False, [1, 2], [2, 4], 0, '_pskyoff'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'read_ceiling_gap_bound_',
    'read_floor_gap_bound_',
    'read_ceiling_gap_last_angle_',
    'gap_end_angle_ceiling_',
    'gap_end_angle_floor_',
    'sky_gap_has_column_',
    'read_floor_gap_tile_index_',
    'select_ceiling_gap_tile_',
    'select_floor_gap_tile_',
    'set_gap_end_column_',
), drawalls_parallax_gap_records))
LEAVES.update({
    'drawalls_ceiling_sky_gap_can_draw_': (438406, 2),
    'drawalls_ceiling_sky_gap_tile_width_': (438414, 28),
    'drawalls_ceiling_sky_gap_first_column_angle_': (438446, 10),
    'drawalls_ceiling_sky_gap_first_column_tile_': (438463, 14),
    'drawalls_ceiling_sky_gap_first_column_base_': (438484, 2),
    'drawalls_ceiling_sky_gap_uniform_arguments_': (438507, 20),
    'drawalls_ceiling_sky_gap_uniform_first_': (438530, 2),
    'drawalls_ceiling_sky_gap_begin_runs_': (438537, 2),
    'drawalls_ceiling_sky_gap_get_sky_shift_': (438555, 11),
    'drawalls_ceiling_sky_gap_shift_angle_': (438566, 2),
    'drawalls_ceiling_sky_gap_run_0_columns_clip_': (438597, 10),
    'drawalls_ceiling_sky_gap_run_0_depth_': (438607, 5),
    'drawalls_ceiling_sky_gap_run_0_plane_edge_': (438612, 5),
    'drawalls_ceiling_sky_gap_run_0_first_': (438617, 2),
    'drawalls_ceiling_sky_gap_run_0_call_': (438619, 5),
    'drawalls_ceiling_sky_gap_run_1_columns_clip_': (438643, 10),
    'drawalls_ceiling_sky_gap_run_1_depth_': (438653, 5),
    'drawalls_ceiling_sky_gap_run_1_plane_edge_': (438658, 5),
    'drawalls_ceiling_sky_gap_run_1_first_': (438663, 2),
    'drawalls_ceiling_sky_gap_run_1_call_': (438665, 5),
    'drawalls_ceiling_sky_gap_update_run_': (438624, 12),
    'drawalls_ceiling_sky_gap_advance_': (438636, 1),
    'drawalls_ceiling_sky_gap_test_last_run_': (438639, 2),
    'drawalls_ceiling_sky_gap_load_picture_': (438670, 4),
    'drawalls_ceiling_sky_gap_clear_left_edge_': (438674, 5),
    'drawalls_ceiling_sky_gap_restore_picture_': (438679, 6),
    'drawalls_floor_sky_gap_can_draw_': (440002, 2),
    'drawalls_floor_sky_gap_tile_width_': (440010, 28),
    'drawalls_floor_sky_gap_first_column_angle_': (440038, 10),
    'drawalls_floor_sky_gap_first_column_tile_': (440048, 14),
    'drawalls_floor_sky_gap_first_column_base_': (440062, 2),
    'drawalls_floor_sky_gap_uniform_arguments_': (440101, 15),
    'drawalls_floor_sky_gap_uniform_values_': (440116, 5),
    'drawalls_floor_sky_gap_uniform_first_': (440124, 2),
    'drawalls_floor_sky_gap_begin_runs_': (440131, 2),
    'drawalls_floor_sky_gap_get_sky_shift_': (440149, 4),
    'drawalls_floor_sky_gap_run_0_columns_clip_': (440191, 10),
    'drawalls_floor_sky_gap_run_0_depth_': (440201, 5),
    'drawalls_floor_sky_gap_run_0_plane_edge_': (440206, 5),
    'drawalls_floor_sky_gap_run_0_first_': (440211, 2),
    'drawalls_floor_sky_gap_run_0_call_': (440213, 5),
    'drawalls_floor_sky_gap_run_1_columns_clip_': (440237, 10),
    'drawalls_floor_sky_gap_run_1_depth_': (440247, 5),
    'drawalls_floor_sky_gap_run_1_plane_edge_': (440252, 5),
    'drawalls_floor_sky_gap_run_1_first_': (440257, 2),
    'drawalls_floor_sky_gap_run_1_call_': (440259, 5),
    'drawalls_floor_sky_gap_update_run_': (440218, 12),
    'drawalls_floor_sky_gap_advance_': (440230, 1),
    'drawalls_floor_sky_gap_test_last_run_': (440233, 2),
    'drawalls_floor_sky_gap_load_picture_': (440264, 4),
    'drawalls_floor_sky_gap_clear_left_edge_': (440268, 5),
    'drawalls_floor_sky_gap_restore_picture_': (440273, 6),
    'drawalls_ceiling_parallax_depth_cosine_start_': (438290, 6),
    'drawalls_ceiling_parallax_depth_cosine_limit_': (438345, 11),
    'drawalls_floor_parallax_depth_cosine_start_': (439886, 6),
    'drawalls_floor_parallax_depth_cosine_limit_': (439941, 11),
})
LEAF_CODE_SLICES.update({
    'drawalls_ceiling_sky_gap_can_draw_': ('sky_has_columns_', 0, 2, 11),
    'drawalls_ceiling_sky_gap_tile_width_': ('load_sky_final_range_', 8, 36, 131),
    'drawalls_ceiling_sky_gap_first_column_angle_': ('load_sky_final_range_', 36, 46, 131),
    'drawalls_ceiling_sky_gap_first_column_tile_': ('load_sky_final_range_', 49, 63, 131),
    'drawalls_ceiling_sky_gap_first_column_base_': ('load_sky_final_range_', 63, 65, 131),
    'drawalls_ceiling_sky_gap_uniform_arguments_': ('draw_ceiling_sky_run_', 3, 23, 33),
    'drawalls_ceiling_sky_gap_uniform_first_': ('draw_ceiling_sky_uniform_', 20, 22, 29),
    'drawalls_ceiling_sky_gap_begin_runs_': ('begin_sky_runs_', 1, 3, 5),
    'drawalls_ceiling_sky_gap_get_sky_shift_': ('select_sky_column_picture_', 8, 19, 66),
    'drawalls_ceiling_sky_gap_shift_angle_': ('select_sky_column_picture_', 22, 24, 66),
    'drawalls_ceiling_sky_gap_run_0_columns_clip_': ('draw_ceiling_sky_run_', 3, 13, 33),
    'drawalls_ceiling_sky_gap_run_0_depth_': ('draw_ceiling_sky_run_', 18, 23, 33),
    'drawalls_ceiling_sky_gap_run_0_plane_edge_': ('draw_ceiling_sky_run_', 13, 18, 33),
    'drawalls_ceiling_sky_gap_run_0_first_': ('draw_ceiling_sky_run_', 23, 25, 33),
    'drawalls_ceiling_sky_gap_run_0_call_': ('draw_ceiling_sky_tail_', 27, 32, 36),
    'drawalls_ceiling_sky_gap_run_1_columns_clip_': ('draw_ceiling_sky_run_', 3, 13, 33),
    'drawalls_ceiling_sky_gap_run_1_depth_': ('draw_ceiling_sky_run_', 18, 23, 33),
    'drawalls_ceiling_sky_gap_run_1_plane_edge_': ('draw_ceiling_sky_run_', 13, 18, 33),
    'drawalls_ceiling_sky_gap_run_1_first_': ('draw_ceiling_sky_run_', 23, 25, 33),
    'drawalls_ceiling_sky_gap_run_1_call_': ('draw_ceiling_sky_tail_', 27, 32, 36),
    'drawalls_ceiling_sky_gap_update_run_': ('update_sky_run_', 6, 18, 23),
    'drawalls_ceiling_sky_gap_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_ceiling_sky_gap_test_last_run_': ('sky_last_run_has_columns_', 0, 2, 10),
    'drawalls_ceiling_sky_gap_load_picture_': ('restore_sky_picture_', 6, 10, 12),
    'drawalls_ceiling_sky_gap_clear_left_edge_': ('set_parallax_sky_index_', 47, 52, 71),
    'drawalls_ceiling_sky_gap_restore_picture_': ('update_sky_run_', 12, 18, 23),
    'drawalls_floor_sky_gap_can_draw_': ('sky_has_columns_', 0, 2, 11),
    'drawalls_floor_sky_gap_tile_width_': ('load_sky_final_range_', 8, 36, 131),
    'drawalls_floor_sky_gap_first_column_angle_': ('load_sky_final_range_', 36, 46, 131),
    'drawalls_floor_sky_gap_first_column_tile_': ('load_sky_final_range_', 49, 63, 131),
    'drawalls_floor_sky_gap_first_column_base_': ('load_sky_final_range_', 63, 65, 131),
    'drawalls_floor_sky_gap_uniform_arguments_': ('draw_floor_sky_run_', 3, 18, 20),
    'drawalls_floor_sky_gap_uniform_values_': ('draw_ceiling_sky_run_', 18, 23, 33),
    'drawalls_floor_sky_gap_uniform_first_': ('draw_ceiling_sky_uniform_', 20, 22, 29),
    'drawalls_floor_sky_gap_begin_runs_': ('begin_sky_runs_', 1, 3, 5),
    'drawalls_floor_sky_gap_get_sky_shift_': ('select_sky_column_picture_', 8, 12, 66),
    'drawalls_floor_sky_gap_run_0_columns_clip_': ('draw_floor_sky_run_', 3, 13, 20),
    'drawalls_floor_sky_gap_run_0_depth_': ('draw_ceiling_sky_run_', 18, 23, 33),
    'drawalls_floor_sky_gap_run_0_plane_edge_': ('draw_floor_sky_run_', 13, 18, 20),
    'drawalls_floor_sky_gap_run_0_first_': ('draw_ceiling_sky_run_', 23, 25, 33),
    'drawalls_floor_sky_gap_run_0_call_': ('draw_ceiling_sky_tail_', 27, 32, 36),
    'drawalls_floor_sky_gap_run_1_columns_clip_': ('draw_floor_sky_run_', 3, 13, 20),
    'drawalls_floor_sky_gap_run_1_depth_': ('draw_ceiling_sky_run_', 18, 23, 33),
    'drawalls_floor_sky_gap_run_1_plane_edge_': ('draw_floor_sky_run_', 13, 18, 20),
    'drawalls_floor_sky_gap_run_1_first_': ('draw_ceiling_sky_run_', 23, 25, 33),
    'drawalls_floor_sky_gap_run_1_call_': ('draw_ceiling_sky_tail_', 27, 32, 36),
    'drawalls_floor_sky_gap_update_run_': ('update_sky_run_', 6, 18, 23),
    'drawalls_floor_sky_gap_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_floor_sky_gap_test_last_run_': ('sky_last_run_has_columns_', 0, 2, 10),
    'drawalls_floor_sky_gap_load_picture_': ('restore_sky_picture_', 6, 10, 12),
    'drawalls_floor_sky_gap_clear_left_edge_': ('set_parallax_sky_index_', 47, 52, 71),
    'drawalls_floor_sky_gap_restore_picture_': ('update_sky_run_', 12, 18, 23),
    'drawalls_ceiling_parallax_depth_cosine_start_': ('begin_sky_angle_projection_', 1, 7, 9),
    'drawalls_ceiling_parallax_depth_cosine_limit_': ('test_eax_sky_angle_range_', 5, 16, 28),
    'drawalls_floor_parallax_depth_cosine_start_': ('begin_sky_angle_projection_', 1, 7, 9),
    'drawalls_floor_parallax_depth_cosine_limit_': ('test_eax_sky_angle_range_', 5, 16, 28),
})


DATA_OFFSETS.update({'_walls': 0x2310a0, '_sectors': 0x27c3a0, '_initial_mask_count': 0x28914e})
LEAVES.update({
    'drawalls_first_wall_scan_': (0x6b926, 11),
    'drawalls_right_bound_': (0x6b936, 7),
    'drawalls_right_clip_test_': (0x6b93d, 30),
    'drawalls_clip_search_start_': (0x6b95d, 2),
    'drawalls_clip_column_test_': (0x6b961, 16),
    'drawalls_clip_search_limit_': (0x6b974, 2),
    'drawalls_clip_search_result_': (0x6b978, 2),
    'drawalls_prepare_wall_neighbor_': (0x6b980, 95),
    'drawalls_pick_left_bound_': (0x6b9e5, 11),
    'drawalls_pick_right_bound_': (0x6b9f6, 2),
    'drawalls_pick_above_opening_': (0x6b9fe, 17),
    'drawalls_publish_upper_pick_': (0x6ba11, 37),
    'drawalls_pick_below_opening_': (0x6ba38, 9),
    'drawalls_publish_lower_pick_': (0x6ba43, 38),
    'drawalls_pick_neighbor_test_': (0x6ba6b, 5),
    'drawalls_publish_solid_pick_': (0x6ba72, 41),
})
LEAF_CODE_SLICES.update({
    'drawalls_first_wall_scan_': ('find_first_wall_scan_', 6, 17, 22),
    'drawalls_right_bound_': ('read_wall_right_', 0, 7, 8),
    'drawalls_right_clip_test_': ('wall_right_is_visible_', 8, 38, 53),
    'drawalls_clip_search_start_': ('start_wall_clip_search_', 1, 3, 5),
    'drawalls_clip_column_test_': ('wall_clip_column_is_visible_', 0, 16, 25),
    'drawalls_clip_search_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_clip_search_result_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_prepare_wall_neighbor_': ('prepare_wall_neighbor_', 8, 103, 118),
    'drawalls_pick_left_bound_': ('cursor_after_wall_start_', 7, 18, 32),
    'drawalls_pick_right_bound_': ('cursor_before_wall_end_', 0, 2, 10),
    'drawalls_pick_above_opening_': ('cursor_above_wall_opening_', 2, 19, 30),
    'drawalls_publish_upper_pick_': ('pick_upper_wall_', 6, 43, 48),
    'drawalls_pick_below_opening_': ('cursor_below_wall_opening_', 0, 9, 17),
    'drawalls_publish_lower_pick_': ('pick_lower_wall_', 7, 45, 56),
    'drawalls_pick_neighbor_test_': ('wall_has_neighbor_', 6, 11, 24),
    'drawalls_publish_solid_pick_': ('pick_solid_wall_', 8, 49, 56),
})
LEAF_CONTEXT_SHA256.update({
    'find_first_wall_scan_': 'a7f8634bca75498118bd0584ffb58658966540643defa9616b572e5f64499860',
    'read_wall_right_': '2cbedaa8022b5a177a0701504a011a054b6bdd564a24138af2ee4049376b8a7f',
    'wall_right_is_visible_': '866219862feeabf4b46d174aa8737a8be715b41253b709634a47d9b78a1decc7',
    'start_wall_clip_search_': '223f0a05b3d9d16ecccc6e53b1bf8caca49b30e9ded3a5072b6e36402660cb4f',
    'wall_clip_column_is_visible_': '7153a5d364e180b4d0e77fc2be93e1839c571bc70a5670c3186a34b66e9670f8',
    'wall_clip_search_before_right_': '9420108aff18767c69ba8de3a25a142afb3d12c5434a24edb9ff6c13f6d42de3',
    'prepare_wall_neighbor_': '69ea258517d1b6ac293888bdc52bdef19849a13d09f8b3fd38fb402f47eaa601',
    'cursor_after_wall_start_': '39269c4a45c6b1ee3741a13ba409fa77572fb5509d0c45d4448f2d71e70b0789',
    'cursor_before_wall_end_': 'c361c54a654e144800634d64bab2e6e06c4570b44c80868fe9ce6cb0718eb026',
    'cursor_above_wall_opening_': 'da757f8b35b3518a6dd938c289ce02d6b64ccfc991fe7e1d38914a2f2aef66f9',
    'cursor_below_wall_opening_': '012b20637b1ea356ca25d689d40f031921ae8f68d6cb3c09d9ae4a5e4f0d2b5d',
    'pick_upper_wall_': '5d63484cd50ae631835182b0e622e153061d715714d09a434b1b882abbd82d75',
    'pick_lower_wall_': '1918a35f7af7a968f50edd3f953e07846f407de47a0e79f6652f33665f1933e7',
    'wall_has_neighbor_': '8b36631803149592860a680b9ae6371ef9a63ac014b994b71d0fcf885c8d4dfd',
    'pick_solid_wall_': 'cf9390eaa1a6cd492ff42218bc164865a5f9c763ac7d5fe26e626afd28603a57',
})
LEAF_CONTEXT_FIXUPS.update({
    'find_first_wall_scan_': {13: ('_bunchfirst', False, 0)},
    'read_wall_right_': {3: ('_right_bound', False, 0)},
    'wall_right_is_visible_': {11: ('_left_bound', False, 0), 19: ('_upper_plane_edge', False, 0), 27: ('_lower_clip_edge', False, 0)},
    'wall_clip_column_is_visible_': {4: ('_upper_plane_edge', False, 0), 12: ('_lower_clip_edge', False, 0)},
    'prepare_wall_neighbor_': {16: ('_scan_wall', False, 0), 21: ('_walls', False, 0), 54: ('_sectors', False, 0), 64: ('_occluder_count', False, 0), 77: ('_initial_mask_count', False, 0), 92: ('_picking_state', False, 0)},
    'cursor_after_wall_start_': {12: ('_picking_x', False, 0)},
    'cursor_above_wall_opening_': {6: ('_picking_y', False, 0), 13: ('_upper_clip_edge', False, 0)},
    'cursor_below_wall_opening_': {3: ('_lower_plane_edge', False, 0)},
    'pick_upper_wall_': {12: ('_selected_sector', False, 0), 22: ('_selected_wall', False, 0), 33: ('_selected_kind', False, 0), 39: ('_picking_state', False, 0)},
    'pick_lower_wall_': {23: ('_selected_sector', False, 0), 30: ('_selected_kind', False, 0), 41: ('_picking_state', False, 0), 47: ('_selected_wall', False, 0)},
    'pick_solid_wall_': {21: ('_selected_sector', False, 0), 28: ('_selected_kind', False, 0), 39: ('_picking_state', False, 0), 45: ('_selected_wall', False, 0)},
})
drawalls_wall_prefix_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 13, 4, 9, False, [1, 2], [2, 1], 0, '_bunchfirst'],
        [1, 25, 4, 9, False, [1, 2], [2, 2], 0, '_right_bound'],
        [1, 41, 4, 9, False, [1, 2], [2, 3], 0, '_left_bound'],
        [1, 49, 4, 9, False, [1, 2], [2, 4], 0, '_upper_plane_edge'],
        [1, 57, 4, 9, False, [1, 2], [2, 5], 0, '_lower_clip_edge'],
        [1, 92, 4, 9, False, [1, 2], [2, 4], 0, '_upper_plane_edge'],
        [1, 100, 4, 9, False, [1, 2], [2, 5], 0, '_lower_clip_edge'],
        [1, 133, 4, 9, False, [1, 2], [2, 6], 0, '_scan_wall'],
        [1, 138, 4, 9, False, [1, 2], [2, 7], 0, '_walls'],
        [1, 171, 4, 9, False, [1, 2], [2, 8], 0, '_sectors'],
        [1, 181, 4, 9, False, [1, 2], [2, 9], 0, '_occluder_count'],
        [1, 194, 4, 9, False, [1, 2], [2, 10], 0, '_initial_mask_count'],
        [1, 209, 4, 9, False, [1, 2], [2, 11], 0, '_picking_state'],
        [1, 247, 4, 9, False, [1, 2], [2, 12], 0, '_picking_x'],
        [1, 283, 4, 9, False, [1, 2], [2, 13], 0, '_picking_y'],
        [1, 290, 4, 9, False, [1, 2], [2, 14], 0, '_upper_clip_edge'],
        [1, 310, 4, 9, False, [1, 2], [2, 15], 0, '_lower_plane_edge'],
        [1, 336, 4, 9, False, [1, 2], [2, 16], 0, '_selected_sector'],
        [1, 346, 4, 9, False, [1, 2], [2, 17], 0, '_selected_wall'],
        [1, 357, 4, 9, False, [1, 2], [2, 18], 0, '_selected_kind'],
        [1, 363, 4, 9, False, [1, 2], [2, 11], 0, '_picking_state'],
        [1, 395, 4, 9, False, [1, 2], [2, 16], 0, '_selected_sector'],
        [1, 402, 4, 9, False, [1, 2], [2, 18], 0, '_selected_kind'],
        [1, 413, 4, 9, False, [1, 2], [2, 11], 0, '_picking_state'],
        [1, 419, 4, 9, False, [1, 2], [2, 17], 0, '_selected_wall'],
        [1, 473, 4, 9, False, [1, 2], [2, 16], 0, '_selected_sector'],
        [1, 480, 4, 9, False, [1, 2], [2, 18], 0, '_selected_kind'],
        [1, 491, 4, 9, False, [1, 2], [2, 11], 0, '_picking_state'],
        [1, 497, 4, 9, False, [1, 2], [2, 17], 0, '_selected_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'find_first_wall_scan_',
    'read_wall_right_',
    'wall_right_is_visible_',
    'start_wall_clip_search_',
    'wall_clip_column_is_visible_',
    'wall_clip_search_before_right_',
    'prepare_wall_neighbor_',
    'cursor_after_wall_start_',
    'cursor_before_wall_end_',
    'cursor_above_wall_opening_',
    'cursor_below_wall_opening_',
    'pick_upper_wall_',
    'pick_lower_wall_',
    'wall_has_neighbor_',
    'pick_solid_wall_',
), drawalls_wall_prefix_records))
LEAVES.update({
    'drawalls_clip_search_advance_': (440691, 1),
})
LEAF_CODE_SLICES.update({
    'drawalls_clip_search_advance_': ('advance_sky_column_', 1, 2, 4),
})


DATA_OFFSETS.update({
    '_base_wall_visibility': 0x286a9c, '_orientation_low': 0x286a84,
    '_visible_columns': 0x289134, '_occluded_scans': 0x1d5560,
})
FUNCTION_ADDRESSES['scale_solid_wall_visibility_'] = 0x46541
LEAVES.update({
    'drawalls_solid_wall_neighbor_guard_': (0x6ba9b, 5),
    'drawalls_solid_wall_select_tile_': (0x6baa6, 44),
    'drawalls_solid_wall_texture_panning_': (0x6bad2, 24),
    'drawalls_solid_wall_animate_tile_': (0x6baea, 40),
    'drawalls_solid_wall_load_lighting_': (0x6bb12, 30),
    'drawalls_solid_wall_visibility_gate_': (0x6bb30, 2),
    'drawalls_solid_wall_visibility_bias_input_': (0x6bb34, 2),
    'drawalls_solid_wall_visibility_multiplier_': (0x6bb36, 11),
    'drawalls_solid_wall_store_visibility_': (0x6bb47, 5),
    'drawalls_solid_wall_palette_': (0x6bb4c, 14),
    'drawalls_solid_wall_full_scale_': (0x6bb92, 5),
    'drawalls_solid_wall_repeat_scale_input_': (0x6bb97, 34),
    'drawalls_solid_wall_apply_repeat_scale_': (0x6bbb9, 16),
    'drawalls_solid_wall_anchor_ceiling_': (0x6bbcb, 23),
    'drawalls_solid_wall_anchor_floor_': (0x6bbe4, 23),
    'drawalls_solid_wall_vertical_pan_': (0x6bbfb, 39),
    'drawalls_solid_wall_vertical_flip_': (0x6bc24, 23),
    'drawalls_solid_wall_prep_columns_guard_': (0x6bc3b, 5),
    'drawalls_solid_wall_prep_columns_': (0x6bc42, 13),
    'drawalls_solid_wall_raster_texture_columns_': (0x6bc4f, 5),
    'drawalls_solid_wall_raster_clip_bounds_': (0x6bc54, 10),
    'drawalls_solid_wall_raster_left_edge_': (0x6bc5e, 4),
    'drawalls_solid_wall_raster_depth_columns_': (0x6bc62, 5),
    'drawalls_solid_wall_raster_right_edge_': (0x6bc67, 2),
    'drawalls_solid_wall_clip_first_column_': (0x6bc69, 4),
    'drawalls_solid_wall_raster_call_': (0x6bc6d, 5),
    'drawalls_solid_wall_closed_top_': (0x6bc72, 5),
    'drawalls_solid_wall_clip_column_open_': (0x6bc79, 17),
    'drawalls_solid_wall_clip_close_column_': (0x6bc8c, 23),
    'drawalls_solid_wall_record_occlusion_': (0x6bca8, 30),
})
LEAF_CODE_SLICES.update({
    'drawalls_solid_wall_neighbor_guard_': ('solid_wall_has_neighbor_', 6, 11, 24),
    'drawalls_solid_wall_select_tile_': ('load_solid_wall_tile_', 7, 51, 57),
    'drawalls_solid_wall_texture_panning_': ('load_solid_wall_panning_', 7, 31, 37),
    'drawalls_solid_wall_animate_tile_': ('animate_solid_wall_tile_', 9, 49, 57),
    'drawalls_solid_wall_load_lighting_': ('load_solid_wall_lighting_', 8, 38, 72),
    'drawalls_solid_wall_visibility_gate_': ('load_solid_wall_lighting_', 40, 42, 72),
    'drawalls_solid_wall_visibility_bias_input_': ('load_solid_wall_lighting_', 38, 40, 72),
    'drawalls_solid_wall_visibility_multiplier_': ('load_solid_wall_lighting_', 44, 55, 72),
    'drawalls_solid_wall_store_visibility_': ('load_solid_wall_lighting_', 60, 65, 72),
    'drawalls_solid_wall_palette_': ('load_solid_wall_palette_', 7, 21, 26),
    'drawalls_solid_wall_full_scale_': ('set_solid_wall_vertical_scale_', 6, 11, 81),
    'drawalls_solid_wall_repeat_scale_input_': ('set_solid_wall_vertical_scale_', 13, 47, 81),
    'drawalls_solid_wall_apply_repeat_scale_': ('set_solid_wall_vertical_scale_', 50, 66, 81),
    'drawalls_solid_wall_anchor_ceiling_': ('solid_wall_ceiling_origin_', 9, 32, 37),
    'drawalls_solid_wall_anchor_floor_': ('solid_wall_floor_origin_', 7, 30, 35),
    'drawalls_solid_wall_vertical_pan_': ('apply_solid_wall_vertical_pan_', 2, 41, 52),
    'drawalls_solid_wall_vertical_flip_': ('flip_solid_wall_vertical_pan_', 1, 24, 26),
    'drawalls_solid_wall_prep_columns_guard_': ('prepare_solid_wall_columns_', 7, 12, 36),
    'drawalls_solid_wall_prep_columns_': ('prepare_solid_wall_columns_', 18, 31, 36),
    'drawalls_solid_wall_raster_texture_columns_': ('draw_solid_wall_span_', 10, 15, 54),
    'drawalls_solid_wall_raster_clip_bounds_': ('draw_solid_wall_span_', 26, 36, 54),
    'drawalls_solid_wall_raster_left_edge_': ('solid_wall_draw_left_', 6, 10, 15),
    'drawalls_solid_wall_raster_depth_columns_': ('draw_solid_wall_span_', 15, 20, 54),
    'drawalls_solid_wall_raster_right_edge_': ('draw_solid_wall_span_', 20, 22, 54),
    'drawalls_solid_wall_clip_first_column_': ('solid_wall_clip_first_', 7, 11, 17),
    'drawalls_solid_wall_raster_call_': ('draw_solid_wall_span_', 36, 41, 54),
    'drawalls_solid_wall_closed_top_': ('solid_wall_closed_top_', 1, 6, 8),
    'drawalls_solid_wall_clip_column_open_': ('solid_wall_column_open_', 1, 18, 28),
    'drawalls_solid_wall_clip_close_column_': ('close_solid_wall_column_', 1, 24, 26),
    'drawalls_solid_wall_record_occlusion_': ('record_solid_wall_occluder_', 8, 38, 43),
})
LEAF_CONTEXT_SHA256.update({
    'solid_wall_has_neighbor_': '8b36631803149592860a680b9ae6371ef9a63ac014b994b71d0fcf885c8d4dfd',
    'load_solid_wall_tile_': '2ea0948fd8be787383883a48100a314b889536b0037451e72c19777a33f3e1ba',
    'load_solid_wall_panning_': 'd44701b3f0a69b1e044321bb171b120c56a94b2a6b736479b54c46f71696d87b',
    'animate_solid_wall_tile_': '9a5c72796a9e44fa6eab1a74718c2058c4a6c4c9460386b1e104dbe247133216',
    'load_solid_wall_lighting_': '37105e036e9c22ed0954d7ba0eae9f19ef72bfd8c6dbb15ca72edb6097ca96db',
    'load_solid_wall_palette_': '0033209360bb58622a8dba425d97bc9a1e064d3f05110b0b9d75715b9757faca',
    'set_solid_wall_vertical_scale_': '3723b80fb56df74db27918ef6502bcff19fffa21be5c1750ade03a34449d7456',
    'solid_wall_ceiling_origin_': '19ab19604c443890c906b23b3206f52f8b857afe7f47981da637514b1e092868',
    'solid_wall_floor_origin_': 'faf5d351eea8cd6660d010fc20743ef960b40122dd2d134654b6432298a15e95',
    'apply_solid_wall_vertical_pan_': '5fffac8c4a774489dfb68c56d99aafad64e110e5fb6c253011dcf977a50b3c1f',
    'flip_solid_wall_vertical_pan_': 'f8a3648f8a4b58eea2a22d8cdde8334d34cdc50bc0e9b637aea8860f4ebe0c8e',
    'prepare_solid_wall_columns_': '399fd60069cfe4262a6bc139170a618af776b5964512c254e11ded181453af5a',
    'draw_solid_wall_span_': '960d8f2fdbcfa2b656e92a9beaf776d6e4c857eb3fd1d11a5ae1528645144318',
    'solid_wall_column_open_': 'f346676cdc9605e43905756ec88e6af72e1fdc0ea8dd2a162e7556b2c6adf251',
    'close_solid_wall_column_': 'f75846c7aba7c210e3336eee8df7b666bfb892510f027b0905527516d6c41f82',
    'record_solid_wall_occluder_': '5ac62372b3aa40a9aef16101a2f2143d25e8a64b131df062d6f6814cc75b6460',
    'solid_wall_draw_left_': '2e89596a2161cdb8e93fc26c6abbf353c5b50d9fc0f4f2b84b94c313bf505232',
    'solid_wall_clip_first_': 'b0817096ec8f9b9859647cb64734d78bf2a8d021fa3bf307de4c080e013678f7',
    'solid_wall_closed_top_': '2a1e04d295b207a87efd56318bb564c0b744b7bc6ea5a22a67c7c2c07b304d73',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_solid_wall_tile_': {16: ('_globalorientation', False, 0), 30: ('_picture', False, 0), 47: ('_picture', False, 0)},
    'load_solid_wall_panning_': {17: ('_globalxpanning', False, 0), 27: ('_globalypanning', False, 0)},
    'animate_solid_wall_tile_': {12: ('_picture', False, 0), 19: ('_animation_flags', False, 0), 38: ('animateoffs_', True, 0), 45: ('_picture', False, 0)},
    'load_solid_wall_lighting_': {17: ('_shade', False, 0), 22: ('_base_wall_visibility', False, 0), 27: ('_wall_visibility', False, 0), 51: ('_wall_visibility', False, 0), 56: ('scale_solid_wall_visibility_', True, 0), 61: ('_wall_visibility', False, 0)},
    'load_solid_wall_palette_': {17: ('_globalpal', False, 0)},
    'set_solid_wall_vertical_scale_': {16: ('_y_shift', False, 0), 24: ('_y_shift', False, 0), 35: ('_y_shift', False, 0), 54: ('_orientation_low', False, 0), 59: ('_globalyscale', False, 0)},
    'solid_wall_ceiling_origin_': {14: ('_camera_z', False, 0), 23: ('_globalyscale', False, 0)},
    'solid_wall_floor_origin_': {12: ('_camera_z', False, 0), 21: ('_globalyscale', False, 0)},
    'apply_solid_wall_vertical_pan_': {6: ('_globalzd', False, 0), 11: ('_globalypanning', False, 0), 17: ('_globalzd', False, 0), 28: ('_orientation_high', False, 0), 34: ('_globalzd', False, 0)},
    'flip_solid_wall_vertical_pan_': {3: ('_globalyscale', False, 0), 15: ('_globalyscale', False, 0), 20: ('_globalzd', False, 0)},
    'prepare_solid_wall_columns_': {27: ('prepwall_', True, 0)},
    'draw_solid_wall_span_': {11: ('_texture_columns', False, 0), 16: ('_depth_columns', False, 0), 27: ('_lower_plane_edge', False, 0), 32: ('_upper_clip_edge', False, 0), 37: ('wallscan_', True, 0)},
    'solid_wall_column_open_': {7: ('_upper_plane_edge', False, 0), 14: ('_lower_clip_edge', False, 0)},
    'close_solid_wall_column_': {6: ('_upper_plane_edge', False, 0), 13: ('_lower_clip_edge', False, 0), 20: ('_visible_columns', False, 0)},
    'record_solid_wall_occluder_': {9: ('_occluder_count', False, 0), 23: ('_occluded_scans', False, 4294967292), 29: ('_occlusion_type', False, 4294967295), 34: ('_occluder_count', False, 0)},
})
drawalls_wall_solid_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 40, 4, 9, False, [1, 2], [2, 1], 0, '_globalorientation'],
        [1, 54, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 71, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 98, 4, 9, False, [1, 2], [2, 3], 0, '_globalxpanning'],
        [1, 108, 4, 9, False, [1, 2], [2, 4], 0, '_globalypanning'],
        [1, 130, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 137, 4, 9, False, [1, 2], [2, 5], 0, '_animation_flags'],
        [1, 156, 4, 9, True, [1, 2], [2, 6], 0, 'animateoffs_'],
        [1, 163, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 192, 4, 9, False, [1, 2], [2, 7], 0, '_shade'],
        [1, 197, 4, 9, False, [1, 2], [2, 8], 0, '_base_wall_visibility'],
        [1, 202, 4, 9, False, [1, 2], [2, 9], 0, '_wall_visibility'],
        [1, 226, 4, 9, False, [1, 2], [2, 9], 0, '_wall_visibility'],
        [1, 231, 4, 9, True, [1, 2], [2, 10], 0, 'scale_solid_wall_visibility_'],
        [1, 236, 4, 9, False, [1, 2], [2, 9], 0, '_wall_visibility'],
        [1, 264, 4, 9, False, [1, 2], [2, 11], 0, '_globalpal'],
        [1, 289, 4, 9, False, [1, 2], [2, 12], 0, '_y_shift'],
        [1, 297, 4, 9, False, [1, 2], [2, 12], 0, '_y_shift'],
        [1, 308, 4, 9, False, [1, 2], [2, 12], 0, '_y_shift'],
        [1, 327, 4, 9, False, [1, 2], [2, 13], 0, '_orientation_low'],
        [1, 332, 4, 9, False, [1, 2], [2, 14], 0, '_globalyscale'],
        [1, 368, 4, 9, False, [1, 2], [2, 15], 0, '_camera_z'],
        [1, 377, 4, 9, False, [1, 2], [2, 14], 0, '_globalyscale'],
        [1, 403, 4, 9, False, [1, 2], [2, 15], 0, '_camera_z'],
        [1, 412, 4, 9, False, [1, 2], [2, 14], 0, '_globalyscale'],
        [1, 432, 4, 9, False, [1, 2], [2, 16], 0, '_globalzd'],
        [1, 437, 4, 9, False, [1, 2], [2, 4], 0, '_globalypanning'],
        [1, 443, 4, 9, False, [1, 2], [2, 16], 0, '_globalzd'],
        [1, 454, 4, 9, False, [1, 2], [2, 17], 0, '_orientation_high'],
        [1, 460, 4, 9, False, [1, 2], [2, 16], 0, '_globalzd'],
        [1, 481, 4, 9, False, [1, 2], [2, 14], 0, '_globalyscale'],
        [1, 493, 4, 9, False, [1, 2], [2, 14], 0, '_globalyscale'],
        [1, 498, 4, 9, False, [1, 2], [2, 16], 0, '_globalzd'],
        [1, 531, 4, 9, True, [1, 2], [2, 18], 0, 'prepwall_'],
        [1, 551, 4, 9, False, [1, 2], [2, 19], 0, '_texture_columns'],
        [1, 556, 4, 9, False, [1, 2], [2, 20], 0, '_depth_columns'],
        [1, 567, 4, 9, False, [1, 2], [2, 21], 0, '_lower_plane_edge'],
        [1, 572, 4, 9, False, [1, 2], [2, 22], 0, '_upper_clip_edge'],
        [1, 577, 4, 9, True, [1, 2], [2, 23], 0, 'wallscan_'],
        [1, 601, 4, 9, False, [1, 2], [2, 24], 0, '_upper_plane_edge'],
        [1, 608, 4, 9, False, [1, 2], [2, 25], 0, '_lower_clip_edge'],
        [1, 628, 4, 9, False, [1, 2], [2, 24], 0, '_upper_plane_edge'],
        [1, 635, 4, 9, False, [1, 2], [2, 25], 0, '_lower_clip_edge'],
        [1, 642, 4, 9, False, [1, 2], [2, 26], 0, '_visible_columns'],
        [1, 657, 4, 9, False, [1, 2], [2, 27], 0, '_occluder_count'],
        [1, 671, 4, 9, False, [1, 2], [2, 28], 0, '_occluded_scans'],
        [1, 677, 4, 9, False, [1, 2], [2, 29], 0, '_occlusion_type'],
        [1, 682, 4, 9, False, [1, 2], [2, 27], 0, '_occluder_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'solid_wall_has_neighbor_',
    'load_solid_wall_tile_',
    'load_solid_wall_panning_',
    'animate_solid_wall_tile_',
    'load_solid_wall_lighting_',
    'load_solid_wall_palette_',
    'set_solid_wall_vertical_scale_',
    'solid_wall_ceiling_origin_',
    'solid_wall_floor_origin_',
    'apply_solid_wall_vertical_pan_',
    'flip_solid_wall_vertical_pan_',
    'prepare_solid_wall_columns_',
    'draw_solid_wall_span_',
    'solid_wall_column_open_',
    'close_solid_wall_column_',
    'record_solid_wall_occluder_',
    'solid_wall_draw_left_',
    'solid_wall_clip_first_',
    'solid_wall_closed_top_',
), drawalls_wall_solid_records))
LEAVES.update({
    'drawalls_solid_wall_texture_height_': (441178, 56),
    'drawalls_solid_wall_clip_advance_': (441507, 1),
    'drawalls_solid_wall_clip_limit_': (441508, 2),
})
LEAF_CODE_SLICES.update({
    'drawalls_solid_wall_texture_height_': ('load_parallax_height_shift_', 1, 57, 59),
    'drawalls_solid_wall_clip_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_solid_wall_clip_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
})


DATA_OFFSETS.update({'_masked_wall_count': 0x28914c, '_masked_wall_scans': 0x19b6e0})
DATA_OFFSETS.update({'_clipped_top': 0x19e6e0, '_profile_samples': 0x1a8960,
                     '_occlusion_offsets': 0x1da560, '_projected_top': 0x1a63e0})
LEAVES.update({
    'drawalls_portal_neighbor_height_': (0x6bccb, 14),
    'drawalls_portal_neighbor_slopes_': (0x6bcdb, 16),
    'drawalls_portal_compare_slopes_': (0x6bced, 26),
    'drawalls_portal_closed_test_': (0x6bd0e, 5),
    'drawalls_portal_record_closed_': (0x6bd15, 30),
    'drawalls_portal_clear_closed_': (0x6bd35, 6),
    'drawalls_portal_mask_test_': (0x6bd3b, 15),
    'drawalls_portal_queue_masked_': (0x6bd4c, 30),
    'drawalls_portal_own_ceiling_parallax_': (0x6bd6a, 11),
    'drawalls_portal_neighbor_ceiling_parallax_': (0x6bd77, 12),
    'drawalls_portal_test_ceiling_parallax_': (0x6bd83, 3),
    'drawalls_portal_ceiling_height_order_': (0x6bd8c, 14),
    'drawalls_portal_combine_ceiling_flags_': (0x6bda0, 16),
    'drawalls_portal_test_ceiling_slopes_': (0x6bdb0, 2),
    'drawalls_portal_clip_left_edge_': (0x6bdb8, 4),
    'drawalls_portal_open_column_': (0x6bdbe, 20),
    'drawalls_portal_raised_top_': (0x6bdd4, 14),
    'drawalls_portal_clip_top_': (0x6bde4, 10),
    'drawalls_portal_decrement_visible_': (0x6bdf0, 7),
    'drawalls_portal_compare_updated_ceiling_': (0x6bdfc, 14),
    'drawalls_portal_test_updated_portal_': (0x6be10, 5),
})
LEAF_CODE_SLICES.update({
    'drawalls_portal_neighbor_height_': ('portal_neighbor_flat_height_', 7, 21, 26),
    'drawalls_portal_neighbor_slopes_': ('portal_neighbor_has_slopes_', 7, 23, 37),
    'drawalls_portal_compare_slopes_': ('portal_compare_slopes_', 8, 34, 41),
    'drawalls_portal_closed_test_': ('portal_is_closed_', 6, 11, 13),
    'drawalls_portal_record_closed_': ('record_closed_portal_', 7, 37, 39),
    'drawalls_portal_clear_closed_': ('clear_portal_closed_', 7, 13, 19),
    'drawalls_portal_mask_test_': ('portal_wall_is_masked_', 6, 21, 34),
    'drawalls_portal_queue_masked_': ('queue_masked_portal_wall_', 8, 38, 43),
    'drawalls_portal_own_ceiling_parallax_': ('own_ceiling_is_parallax_', 6, 17, 19),
    'drawalls_portal_neighbor_ceiling_parallax_': ('neighbor_ceiling_is_parallax_', 6, 18, 20),
    'drawalls_portal_test_ceiling_parallax_': ('portal_wall_is_masked_', 18, 21, 34),
    'drawalls_portal_ceiling_height_order_': ('portal_ceiling_above_own_', 7, 21, 29),
    'drawalls_portal_combine_ceiling_flags_': ('portal_ceiling_uses_slopes_', 7, 23, 28),
    'drawalls_portal_test_ceiling_slopes_': ('portal_neighbor_has_slopes_', 21, 23, 37),
    'drawalls_portal_clip_left_edge_': ('start_portal_top_clip_', 7, 11, 17),
    'drawalls_portal_open_column_': ('portal_column_clip_open_', 2, 22, 33),
    'drawalls_portal_raised_top_': ('portal_column_raises_top_', 0, 14, 23),
    'drawalls_portal_clip_top_': ('apply_portal_upper_clip_', 0, 10, 20),
    'drawalls_portal_decrement_visible_': ('apply_portal_upper_clip_', 12, 19, 20),
    'drawalls_portal_compare_updated_ceiling_': ('portal_ceiling_above_own_', 7, 21, 29),
    'drawalls_portal_test_updated_portal_': ('portal_is_closed_', 6, 11, 13),
})
LEAF_CONTEXT_SHA256.update({
    'portal_neighbor_flat_height_': 'e1892a876d210280dc7606d39b7286db3d0b00a52b7592692d8157353e9abaff',
    'portal_neighbor_has_slopes_': 'a8df3a993ad3024a450015dcca8404c9d2502d9c51c84818bc9e213617c23118',
    'portal_compare_slopes_': 'ae7c0bd6e38881e5ce0c212e7e98d387f9c81f22e9d4a77cd8f2e37e838f4764',
    'clear_portal_closed_': '23c9fb4aebe960a69518031337cb1b1b84e0bd1ee5c8d7209762f8cfe8e85dfa',
    'portal_is_closed_': '9d04327ca7a3df18f125f35ed152dfcbf3512a036399ba75157cced08f92da64',
    'record_closed_portal_': 'f79a18832570abba8727266ff7f7db016ded95bc9d257a4beb606e2ef4f06cbd',
    'portal_wall_is_masked_': 'bffbe1cdc63f8a42fdb957e0bf136428c59a72f6c2eb57dd932ff9724bea3d4f',
    'queue_masked_portal_wall_': '404d75ef682217f3c95b926d4d83fdab738934aae6b48ba7b2f6bb5574dc2434',
    'own_ceiling_is_parallax_': 'ce60cdd2116dc48aacf73e480b3365db549218f46d9670d603a54c426d6f25d8',
    'neighbor_ceiling_is_parallax_': '45c7de1a9d0231e17889520d0f39072579e3382b9968df03cec722f73c3e7c65',
    'portal_ceiling_above_own_': 'bd8cbbffe0647f7edf622a3adab04d713481d17da6a5cb8d3ea3fefff687437e',
    'portal_ceiling_uses_slopes_': '65c1603d5286d9cb92f0821804d73a7a917ef55dedc420c9f99c3ad28e05d137',
    'start_portal_top_clip_': '4c61d0c04eb5425c44b9892013947376a98ae13b6e4c7809ee8c88b24e10a3aa',
    'portal_column_clip_open_': '3e5a0061da38ca7ae153dffe67094ad51822556061cd5b2f17c100bb19ba1aa6',
    'portal_column_raises_top_': '29a2d753eadc8f3849d306983df15b36521cc63c3793677aff6fd534857b739c',
    'apply_portal_upper_clip_': '2b0488d7e9a9ab268db0a9542eab262760ec0e3ab152f6457aa387e61ab1ab55',
})
LEAF_CONTEXT_FIXUPS.update({
    'record_closed_portal_': {8: ('_occluder_count', False, 0), 19: ('_occluded_scans', False, 0), 27: ('_occluder_count', False, 0), 33: ('_occlusion_type', False, 4294967295)},
    'queue_masked_portal_wall_': {11: ('_masked_wall_count', False, 0), 27: ('_masked_wall_scans', False, 0), 34: ('_masked_wall_count', False, 0)},
    'portal_column_clip_open_': {8: ('_upper_plane_edge', False, 0), 15: ('_lower_clip_edge', False, 0)},
    'portal_column_raises_top_': {3: ('_upper_clip_edge', False, 0), 10: ('_upper_plane_edge', False, 0)},
    'apply_portal_upper_clip_': {3: ('_upper_plane_edge', False, 0), 15: ('_visible_columns', False, 0)},
})
drawalls_wall_portal_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 144, 4, 9, False, [1, 2], [2, 1], 0, '_occluder_count'],
        [1, 155, 4, 9, False, [1, 2], [2, 2], 0, '_occluded_scans'],
        [1, 163, 4, 9, False, [1, 2], [2, 1], 0, '_occluder_count'],
        [1, 169, 4, 9, False, [1, 2], [2, 3], 0, '_occlusion_type'],
        [1, 220, 4, 9, False, [1, 2], [2, 4], 0, '_masked_wall_count'],
        [1, 236, 4, 9, False, [1, 2], [2, 5], 0, '_masked_wall_scans'],
        [1, 243, 4, 9, False, [1, 2], [2, 4], 0, '_masked_wall_count'],
        [1, 373, 4, 9, False, [1, 2], [2, 6], 0, '_upper_plane_edge'],
        [1, 380, 4, 9, False, [1, 2], [2, 7], 0, '_lower_clip_edge'],
        [1, 401, 4, 9, False, [1, 2], [2, 8], 0, '_upper_clip_edge'],
        [1, 408, 4, 9, False, [1, 2], [2, 6], 0, '_upper_plane_edge'],
        [1, 424, 4, 9, False, [1, 2], [2, 6], 0, '_upper_plane_edge'],
        [1, 436, 4, 9, False, [1, 2], [2, 9], 0, '_visible_columns'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'portal_neighbor_flat_height_',
    'portal_neighbor_has_slopes_',
    'portal_compare_slopes_',
    'clear_portal_closed_',
    'portal_is_closed_',
    'record_closed_portal_',
    'portal_wall_is_masked_',
    'queue_masked_portal_wall_',
    'own_ceiling_is_parallax_',
    'neighbor_ceiling_is_parallax_',
    'portal_ceiling_above_own_',
    'portal_ceiling_uses_slopes_',
    'start_portal_top_clip_',
    'portal_column_clip_open_',
    'portal_column_raises_top_',
    'apply_portal_upper_clip_',
), drawalls_wall_portal_records))
LEAVES.update({
    'drawalls_portal_profile_capacity_': (0x6be1b, 27),
    'drawalls_portal_profile_stage_': (0x6be3c, 39),
    'drawalls_portal_profile_advance_index_': (0x6be63, 1),
    'drawalls_portal_profile_advance_write_': (0x6be64, 2),
    'drawalls_portal_profile_append_': (0x6be66, 30),
    'drawalls_portal_profile_project_top_': (0x6be89, 28),
    'drawalls_portal_profile_sample_clip_limit_': (0x6bea7, 20),
    'drawalls_portal_profile_clamp_top_': (0x6bebd, 7),
    'drawalls_portal_profile_advance_column_': (0x6bec4, 4),
    'drawalls_portal_profile_limit_column_': (0x6bec8, 6),
    'drawalls_portal_profile_pick_mode_': (0x6bed0, 10),
    'drawalls_portal_profile_pick_left_': (0x6bedc, 11),
    'drawalls_portal_profile_pick_height_': (0x6beed, 16),
})
LEAF_CODE_SLICES.update({
    'drawalls_portal_profile_capacity_': ('portal_profile_fits_', 7, 34, 48),
    'drawalls_portal_profile_stage_': ('stage_portal_ceiling_profile_', 10, 49, 58),
    'drawalls_portal_profile_advance_index_': ('record_portal_ceiling_profile_', 11, 12, 50),
    'drawalls_portal_profile_advance_write_': ('record_portal_ceiling_profile_', 9, 11, 50),
    'drawalls_portal_profile_append_': ('record_portal_ceiling_profile_', 12, 42, 50),
    'drawalls_portal_profile_project_top_': ('project_portal_ceiling_edge_', 8, 36, 43),
    'drawalls_portal_profile_sample_clip_limit_': ('clamp_portal_ceiling_edge_', 2, 22, 34),
    'drawalls_portal_profile_clamp_top_': ('clamp_portal_ceiling_edge_', 24, 31, 34),
    'drawalls_portal_profile_advance_column_': ('advance_portal_ceiling_edge_', 5, 9, 13),
    'drawalls_portal_profile_limit_column_': ('portal_ceiling_edge_in_range_', 6, 12, 25),
    'drawalls_portal_profile_pick_mode_': ('upper_portal_is_picking_', 0, 10, 19),
    'drawalls_portal_profile_pick_left_': ('cursor_after_upper_portal_start_', 6, 17, 30),
    'drawalls_portal_profile_pick_height_': ('cursor_above_upper_portal_edge_', 1, 17, 27),
})
LEAF_CONTEXT_SHA256.update({
    'portal_profile_fits_': '7d31df501f0eb26b6a6fe14f301d61a5ad94ca4ac2bdb7f7154c4716bef5e5ac',
    'stage_portal_ceiling_profile_': '1a20731d4ae90a602153b0e73758ca2a4022dbf6a8606ab492138368a237694d',
    'record_portal_ceiling_profile_': 'f3d33244b06682c3cb4669fce87dfc3334df863b23e1e1e1df15b91f8cd0fb5a',
    'project_portal_ceiling_edge_': '05e535cfc241a1ed4726c36c0883b921fc794af4cdeee75d1e32ec47c5c24de1',
    'portal_ceiling_edge_in_range_': '80456f8e489b3c813283c316aad030ba7f8ef29ccf82bbe62aca30988a5aa359',
    'clamp_portal_ceiling_edge_': '08f2587df0c289601cd385c93e73a29d78c347d4d8763b1be4125fc1a3671a70',
    'advance_portal_ceiling_edge_': 'af577de7bacd051572a0dbaa6cf4b2cb58919335caefc2c8d0b438241d9d86bf',
    'upper_portal_is_picking_': 'c561d1dddea7125230ed2a51a26e36c60f1400274b42baf10a9b3002cc91bbff',
    'cursor_after_upper_portal_start_': '5aa99ce4d49a6be1e81741c0d7e5eeb7579363de7f200c1ad6e34cb92ae0c2cc',
    'cursor_above_upper_portal_edge_': '6ea1ef05e7ee3e4e372394335f4e83a38c11119f0e4e0c8e8f13be0693d043a2',
})
LEAF_CONTEXT_FIXUPS.update({
    'portal_profile_fits_': {19: ('_initial_mask_count', False, 0)},
    'stage_portal_ceiling_profile_': {13: ('_profile_samples', False, 0), 22: ('_occluder_count', False, 0), 29: ('_initial_mask_count', False, 0), 39: ('_occlusion_offsets', False, 0), 45: ('_occlusion_type', False, 0)},
    'record_portal_ceiling_profile_': {23: ('_occluder_count', False, 0), 29: ('_clipped_top', False, 0), 38: ('_occluded_scans', False, 4294967292)},
    'project_portal_ceiling_edge_': {17: ('_projected_top', False, 0), 24: ('wallmost_', True, 0)},
    'clamp_portal_ceiling_edge_': {8: ('_projected_top', False, 0), 15: ('_lower_plane_edge', False, 0), 27: ('_projected_top', False, 0)},
    'upper_portal_is_picking_': {3: ('_picking_state', False, 0)},
    'cursor_after_upper_portal_start_': {11: ('_picking_x', False, 0)},
    'cursor_above_upper_portal_edge_': {3: ('_picking_y', False, 0), 11: ('_projected_top', False, 0)},
})
drawalls_portal_profile_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 19, 4, 9, False, [1, 2], [2, 1], 0, '_initial_mask_count'],
        [1, 61, 4, 9, False, [1, 2], [2, 2], 0, '_profile_samples'],
        [1, 70, 4, 9, False, [1, 2], [2, 3], 0, '_occluder_count'],
        [1, 77, 4, 9, False, [1, 2], [2, 1], 0, '_initial_mask_count'],
        [1, 87, 4, 9, False, [1, 2], [2, 4], 0, '_occlusion_offsets'],
        [1, 93, 4, 9, False, [1, 2], [2, 5], 0, '_occlusion_type'],
        [1, 129, 4, 9, False, [1, 2], [2, 3], 0, '_occluder_count'],
        [1, 135, 4, 9, False, [1, 2], [2, 6], 0, '_clipped_top'],
        [1, 144, 4, 9, False, [1, 2], [2, 7], 0, '_occluded_scans'],
        [1, 173, 4, 9, False, [1, 2], [2, 8], 0, '_projected_top'],
        [1, 180, 4, 9, True, [1, 2], [2, 9], 0, 'wallmost_'],
        [1, 232, 4, 9, False, [1, 2], [2, 8], 0, '_projected_top'],
        [1, 239, 4, 9, False, [1, 2], [2, 10], 0, '_lower_plane_edge'],
        [1, 251, 4, 9, False, [1, 2], [2, 8], 0, '_projected_top'],
        [1, 274, 4, 9, False, [1, 2], [2, 11], 0, '_picking_state'],
        [1, 301, 4, 9, False, [1, 2], [2, 12], 0, '_picking_x'],
        [1, 323, 4, 9, False, [1, 2], [2, 13], 0, '_picking_y'],
        [1, 331, 4, 9, False, [1, 2], [2, 8], 0, '_projected_top'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'portal_profile_fits_',
    'stage_portal_ceiling_profile_',
    'record_portal_ceiling_profile_',
    'project_portal_ceiling_edge_',
    'portal_ceiling_edge_in_range_',
    'clamp_portal_ceiling_edge_',
    'advance_portal_ceiling_edge_',
    'upper_portal_is_picking_',
    'cursor_after_upper_portal_start_',
    'cursor_above_upper_portal_edge_',
), drawalls_portal_profile_records))
LEAVES.update({
    'drawalls_portal_clip_advance_': (441847, 1),
    'drawalls_portal_clip_limit_': (441848, 2),
    'drawalls_portal_profile_pick_right_': (442089, 2),
    'drawalls_portal_profile_publish_pick_': (442111, 41),
})
LEAF_CODE_SLICES.update({
    'drawalls_portal_clip_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_portal_clip_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_portal_profile_pick_right_': ('cursor_before_wall_end_', 0, 2, 10),
    'drawalls_portal_profile_publish_pick_': ('pick_solid_wall_', 8, 49, 56),
})


DATA_OFFSETS['_profile_offsets'] = 0x1da560
LEAVES.update({
    'drawalls_upper_wall_clear_tile_': (0x6bf4b, 9),
    'drawalls_upper_wall_scale_inputs_': (0x6c01a, 29),
    'drawalls_upper_wall_scale_and_anchor_': (0x6c037, 16),
    'drawalls_upper_wall_neighbor_anchor_': (0x6c049, 23),
    'drawalls_upper_wall_own_anchor_': (0x6c062, 23),
    'drawalls_upper_wall_vertical_pan_': (0x6c079, 39),
    'drawalls_upper_wall_vertical_flip_': (0x6c0a2, 24),
    'drawalls_upper_wall_prep_guard_': (0x6c0ba, 5),
    'drawalls_upper_wall_prep_columns_': (0x6c0c1, 22),
    'drawalls_upper_wall_draw_push_texture_': (0x6c0d7, 5),
    'drawalls_upper_wall_draw_edge_arguments_': (0x6c0dc, 10),
    'drawalls_upper_wall_draw_push_depth_': (0x6c0ea, 5),
    'drawalls_upper_wall_draw_right_': (0x6c0ef, 2),
    'drawalls_upper_wall_draw_call_': (0x6c0f5, 5),
    'drawalls_upper_wall_top_clip_pair_': (0x6c10f, 26),
    'drawalls_upper_wall_top_clip_test_': (0x6c129, 16),
    'drawalls_upper_wall_top_clip_store_': (0x6c13b, 21),
    'drawalls_upper_wall_clip_decrement_': (0x6c152, 7),
    'drawalls_upper_wall_camera_compare_': (0x6c15e, 12),
    'drawalls_upper_wall_stage_profile_': (0x6c1a8, 35),
    'drawalls_upper_wall_record_profile_': (0x6c1cb, 37),
    'drawalls_upper_wall_account_profile_': (0x6c1ff, 11),
})
LEAF_CODE_SLICES.update({
    'drawalls_upper_wall_clear_tile_': ('clear_upper_wall_tile_', 1, 10, 12),
    'drawalls_upper_wall_scale_inputs_': ('set_upper_wall_scale_', 8, 37, 71),
    'drawalls_upper_wall_scale_and_anchor_': ('set_upper_wall_scale_', 40, 56, 71),
    'drawalls_upper_wall_neighbor_anchor_': ('upper_wall_neighbor_origin_', 8, 31, 38),
    'drawalls_upper_wall_own_anchor_': ('upper_wall_own_origin_', 9, 32, 40),
    'drawalls_upper_wall_vertical_pan_': ('apply_upper_wall_vertical_pan_', 2, 41, 52),
    'drawalls_upper_wall_vertical_flip_': ('flip_upper_wall_vertical_pan_', 2, 26, 29),
    'drawalls_upper_wall_prep_guard_': ('prepare_upper_wall_columns_', 7, 12, 42),
    'drawalls_upper_wall_prep_columns_': ('prepare_upper_wall_columns_', 14, 36, 42),
    'drawalls_upper_wall_draw_push_texture_': ('draw_upper_wall_span_', 9, 14, 49),
    'drawalls_upper_wall_draw_edge_arguments_': ('draw_upper_wall_span_', 25, 35, 49),
    'drawalls_upper_wall_draw_push_depth_': ('draw_upper_wall_span_', 14, 19, 49),
    'drawalls_upper_wall_draw_right_': ('draw_upper_wall_span_', 19, 21, 49),
    'drawalls_upper_wall_draw_call_': ('draw_upper_wall_span_', 35, 40, 49),
    'drawalls_upper_wall_top_clip_pair_': ('read_upper_wall_clip_edge_', 6, 32, 37),
    'drawalls_upper_wall_top_clip_test_': ('upper_wall_raises_clip_', 8, 24, 37),
    'drawalls_upper_wall_top_clip_store_': ('update_upper_wall_clip_', 7, 28, 43),
    'drawalls_upper_wall_clip_decrement_': ('update_upper_wall_clip_', 30, 37, 43),
    'drawalls_upper_wall_camera_compare_': ('camera_below_neighbor_ceiling_', 7, 19, 32),
    'drawalls_upper_wall_stage_profile_': ('stage_upper_wall_profile_', 10, 45, 54),
    'drawalls_upper_wall_record_profile_': ('record_upper_wall_profile_', 9, 46, 54),
    'drawalls_upper_wall_account_profile_': ('consume_upper_wall_profile_', 6, 17, 22),
})
LEAF_CONTEXT_SHA256.update({
    'clear_upper_wall_tile_': 'ef8627bec5401abb8d858000a710e3714103a0194722da016ef1e03bae1aa4e4',
    'set_upper_wall_scale_': 'fcc52b3c0ab1a3c18ccc4d0dbfbe474353657dd185e8738308c84f1d7dc63c19',
    'upper_wall_neighbor_origin_': '24aa324d94f937bb2bbf7ad323ec2d5ee47faece81069c606d9327cbdd8c2638',
    'upper_wall_own_origin_': '478e20e4e9bc379eb4c2e7b2523fabfade91cdf28414471dabf282d17a149793',
    'apply_upper_wall_vertical_pan_': 'b445027e838343a87b667b9dbfd3650e00f7d06558a96f5b967403d5b323cf0b',
    'flip_upper_wall_vertical_pan_': '84e4a7332cbe69c4d524c21585768b4f1574bb217268871ce2b4b667dfe9a0d5',
    'prepare_upper_wall_columns_': 'f95659bec3cddf956cea53fa2741e7ce5969979c99fbf9fe29899b42ed99d625',
    'draw_upper_wall_span_': '3aed46ae1df52fb3e7fca3d2640f5b98f4c802bd4903a7bbce4ed3bdc2f00193',
    'read_upper_wall_clip_edge_': '93bff981885d13dd653209a259bfa1e0d3b85cd9bd17b7f206080af6679f919b',
    'upper_wall_raises_clip_': 'd7ec5b01829531cd1fb05c7cecb36ab29c5a7d095b125f2e892f89e1c9161591',
    'update_upper_wall_clip_': '3d6ab289b457f5923d1ccf266311951c4379db308cfbc25b77808d2ab350fd39',
    'camera_below_neighbor_ceiling_': '0e76be87a4009d35ce20387b2e56a3a4603720cedb2d472f321d07c03f4257cb',
    'stage_upper_wall_profile_': 'fea161e2547f2580d4d8c2c745d23fc502f1f15fec7282522d33f2beb27e6de1',
    'record_upper_wall_profile_': 'e7738b80b37ea26475bace2ec0af4c1da3dc997e48ed3a038fd4fe6e14a0ae17',
    'consume_upper_wall_profile_': 'd9e4542b4d39e6b9f9d650ed5f6f71cfd4f66941435d2ae494ace182bdf30753',
})
LEAF_CONTEXT_FIXUPS.update({
    'clear_upper_wall_tile_': {6: ('_picture', False, 0)},
    'set_upper_wall_scale_': {20: ('_y_shift', False, 0), 25: ('_globalpal', False, 0), 44: ('_orientation_low', False, 0), 49: ('_globalyscale', False, 0)},
    'upper_wall_neighbor_origin_': {13: ('_camera_z', False, 0), 22: ('_globalyscale', False, 0)},
    'upper_wall_own_origin_': {14: ('_camera_z', False, 0), 23: ('_globalyscale', False, 0)},
    'apply_upper_wall_vertical_pan_': {6: ('_globalzd', False, 0), 11: ('_globalypanning', False, 0), 17: ('_globalzd', False, 0), 28: ('_orientation_high', False, 0), 34: ('_globalzd', False, 0)},
    'flip_upper_wall_vertical_pan_': {4: ('_globalyscale', False, 0), 16: ('_globalyscale', False, 0), 22: ('_globalzd', False, 0)},
    'prepare_upper_wall_columns_': {32: ('prepwall_', True, 0)},
    'draw_upper_wall_span_': {10: ('_texture_columns', False, 0), 15: ('_depth_columns', False, 0), 26: ('_projected_top', False, 0), 31: ('_upper_clip_edge', False, 0), 36: ('wallscan_', True, 0)},
    'read_upper_wall_clip_edge_': {9: ('_upper_clip_edge', False, 0), 16: ('_projected_top', False, 0)},
    'upper_wall_raises_clip_': {18: ('_upper_plane_edge', False, 0)},
    'update_upper_wall_clip_': {14: ('_lower_clip_edge', False, 0), 21: ('_upper_plane_edge', False, 0), 33: ('_visible_columns', False, 0)},
    'camera_below_neighbor_ceiling_': {12: ('_camera_z', False, 0)},
    'stage_upper_wall_profile_': {15: ('_profile_samples', False, 0), 24: ('_occluder_count', False, 0), 31: ('_initial_mask_count', False, 0), 41: ('_profile_offsets', False, 0)},
    'record_upper_wall_profile_': {21: ('_occluder_count', False, 0), 28: ('_occluded_scans', False, 4294967292), 36: ('_upper_plane_edge', False, 0), 42: ('_occlusion_type', False, 4294967295)},
    'consume_upper_wall_profile_': {13: ('_initial_mask_count', False, 0)},
})
drawalls_wall_upper_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 6, 4, 9, False, [1, 2], [2, 1], 0, '_picture'],
        [1, 32, 4, 9, False, [1, 2], [2, 2], 0, '_y_shift'],
        [1, 37, 4, 9, False, [1, 2], [2, 3], 0, '_globalpal'],
        [1, 56, 4, 9, False, [1, 2], [2, 4], 0, '_orientation_low'],
        [1, 61, 4, 9, False, [1, 2], [2, 5], 0, '_globalyscale'],
        [1, 96, 4, 9, False, [1, 2], [2, 6], 0, '_camera_z'],
        [1, 105, 4, 9, False, [1, 2], [2, 5], 0, '_globalyscale'],
        [1, 135, 4, 9, False, [1, 2], [2, 6], 0, '_camera_z'],
        [1, 144, 4, 9, False, [1, 2], [2, 5], 0, '_globalyscale'],
        [1, 167, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 172, 4, 9, False, [1, 2], [2, 8], 0, '_globalypanning'],
        [1, 178, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 189, 4, 9, False, [1, 2], [2, 9], 0, '_orientation_high'],
        [1, 195, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 217, 4, 9, False, [1, 2], [2, 5], 0, '_globalyscale'],
        [1, 229, 4, 9, False, [1, 2], [2, 5], 0, '_globalyscale'],
        [1, 235, 4, 9, False, [1, 2], [2, 7], 0, '_globalzd'],
        [1, 274, 4, 9, True, [1, 2], [2, 10], 0, 'prepwall_'],
        [1, 294, 4, 9, False, [1, 2], [2, 11], 0, '_texture_columns'],
        [1, 299, 4, 9, False, [1, 2], [2, 12], 0, '_depth_columns'],
        [1, 310, 4, 9, False, [1, 2], [2, 13], 0, '_projected_top'],
        [1, 315, 4, 9, False, [1, 2], [2, 14], 0, '_upper_clip_edge'],
        [1, 320, 4, 9, True, [1, 2], [2, 15], 0, 'wallscan_'],
        [1, 342, 4, 9, False, [1, 2], [2, 14], 0, '_upper_clip_edge'],
        [1, 349, 4, 9, False, [1, 2], [2, 13], 0, '_projected_top'],
        [1, 388, 4, 9, False, [1, 2], [2, 16], 0, '_upper_plane_edge'],
        [1, 421, 4, 9, False, [1, 2], [2, 17], 0, '_lower_clip_edge'],
        [1, 428, 4, 9, False, [1, 2], [2, 16], 0, '_upper_plane_edge'],
        [1, 440, 4, 9, False, [1, 2], [2, 18], 0, '_visible_columns'],
        [1, 462, 4, 9, False, [1, 2], [2, 6], 0, '_camera_z'],
        [1, 497, 4, 9, False, [1, 2], [2, 19], 0, '_profile_samples'],
        [1, 506, 4, 9, False, [1, 2], [2, 20], 0, '_occluder_count'],
        [1, 513, 4, 9, False, [1, 2], [2, 21], 0, '_initial_mask_count'],
        [1, 523, 4, 9, False, [1, 2], [2, 22], 0, '_profile_offsets'],
        [1, 557, 4, 9, False, [1, 2], [2, 20], 0, '_occluder_count'],
        [1, 564, 4, 9, False, [1, 2], [2, 23], 0, '_occluded_scans'],
        [1, 572, 4, 9, False, [1, 2], [2, 16], 0, '_upper_plane_edge'],
        [1, 578, 4, 9, False, [1, 2], [2, 24], 0, '_occlusion_type'],
        [1, 603, 4, 9, False, [1, 2], [2, 21], 0, '_initial_mask_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'clear_upper_wall_tile_',
    'set_upper_wall_scale_',
    'upper_wall_neighbor_origin_',
    'upper_wall_own_origin_',
    'apply_upper_wall_vertical_pan_',
    'flip_upper_wall_vertical_pan_',
    'prepare_upper_wall_columns_',
    'draw_upper_wall_span_',
    'read_upper_wall_clip_edge_',
    'upper_wall_raises_clip_',
    'update_upper_wall_clip_',
    'camera_below_neighbor_ceiling_',
    'stage_upper_wall_profile_',
    'record_upper_wall_profile_',
    'consume_upper_wall_profile_',
), drawalls_wall_upper_records))
LEAVES.update({
    'drawalls_upper_wall_tile_': (442152, 35),
    'drawalls_upper_wall_pan_': (442196, 24),
    'drawalls_upper_wall_height_bits_': (442220, 56),
    'drawalls_upper_wall_full_shift_': (442276, 5),
    'drawalls_upper_wall_convert_shift_': (442281, 15),
    'drawalls_upper_wall_animate_': (442296, 40),
    'drawalls_upper_wall_lighting_': (442336, 30),
    'drawalls_upper_wall_visibility_test_': (442366, 2),
    'drawalls_upper_wall_visibility_bias_': (442370, 2),
    'drawalls_upper_wall_visibility_scale_': (442372, 11),
    'drawalls_upper_wall_visibility_store_': (442389, 5),
    'drawalls_upper_wall_draw_left_': (442598, 4),
    'drawalls_upper_wall_clip_first_': (442609, 4),
    'drawalls_upper_wall_clip_open_': (442620, 17),
    'drawalls_upper_wall_clip_advance_': (442713, 1),
    'drawalls_upper_wall_clip_limit_': (442714, 2),
    'drawalls_upper_wall_closed_test_': (442732, 5),
    'drawalls_upper_wall_ceiling_flags_': (442739, 16),
    'drawalls_upper_wall_ceiling_slopes_': (442755, 2),
    'drawalls_upper_wall_profile_capacity_': (442763, 27),
})
LEAF_CODE_SLICES.update({
    'drawalls_upper_wall_tile_': ('load_solid_wall_tile_', 7, 42, 57),
    'drawalls_upper_wall_pan_': ('load_solid_wall_panning_', 7, 31, 37),
    'drawalls_upper_wall_height_bits_': ('load_parallax_height_shift_', 1, 57, 59),
    'drawalls_upper_wall_full_shift_': ('set_solid_wall_vertical_scale_', 6, 11, 81),
    'drawalls_upper_wall_convert_shift_': ('set_solid_wall_vertical_scale_', 13, 28, 81),
    'drawalls_upper_wall_animate_': ('animate_solid_wall_tile_', 9, 49, 57),
    'drawalls_upper_wall_lighting_': ('load_solid_wall_lighting_', 8, 38, 72),
    'drawalls_upper_wall_visibility_test_': ('load_solid_wall_lighting_', 40, 42, 72),
    'drawalls_upper_wall_visibility_bias_': ('load_solid_wall_lighting_', 38, 40, 72),
    'drawalls_upper_wall_visibility_scale_': ('load_solid_wall_lighting_', 44, 55, 72),
    'drawalls_upper_wall_visibility_store_': ('load_solid_wall_lighting_', 60, 65, 72),
    'drawalls_upper_wall_draw_left_': ('solid_wall_draw_left_', 6, 10, 15),
    'drawalls_upper_wall_clip_first_': ('solid_wall_clip_first_', 7, 11, 17),
    'drawalls_upper_wall_clip_open_': ('solid_wall_column_open_', 1, 18, 28),
    'drawalls_upper_wall_clip_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_upper_wall_clip_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_upper_wall_closed_test_': ('portal_is_closed_', 6, 11, 13),
    'drawalls_upper_wall_ceiling_flags_': ('portal_ceiling_uses_slopes_', 7, 23, 28),
    'drawalls_upper_wall_ceiling_slopes_': ('portal_neighbor_has_slopes_', 21, 23, 37),
    'drawalls_upper_wall_profile_capacity_': ('portal_profile_fits_', 7, 34, 48),
})


DATA_OFFSETS['_projected_bottom'] = 0x19aa60
LEAVES.update({
    'drawalls_lower_portal_own_parallax_': (0x6c20a, 11),
    'drawalls_lower_portal_neighbor_parallax_': (0x6c217, 13),
    'drawalls_lower_portal_test_parallax_': (0x6c224, 2),
    'drawalls_lower_portal_floor_height_': (0x6c22c, 14),
    'drawalls_lower_portal_floor_slopes_': (0x6c240, 18),
    'drawalls_lower_portal_clip_open_': (0x6c25e, 20),
    'drawalls_lower_portal_clip_lower_': (0x6c274, 10),
    'drawalls_lower_portal_clip_store_': (0x6c280, 21),
    'drawalls_lower_portal_decrement_': (0x6c297, 7),
    'drawalls_lower_portal_compare_clipped_floor_': (0x6c2a3, 14),
    'drawalls_lower_portal_profile_type_': (0x6c2e3, 2),
    'drawalls_lower_portal_profile_source_': (0x6c31c, 6),
    'drawalls_lower_portal_project_floor_': (0x6c330, 31),
    'drawalls_lower_portal_sample_floor_': (0x6c351, 20),
    'drawalls_lower_portal_clamp_floor_': (0x6c367, 7),
    'drawalls_lower_portal_projection_limit_': (0x6c372, 6),
    'drawalls_lower_portal_pick_left_': (0x6c386, 11),
    'drawalls_lower_portal_pick_height_': (0x6c397, 16),
    'drawalls_lower_portal_pick_wall_': (0x6c3a9, 20),
    'drawalls_lower_portal_other_side_': (0x6c3bd, 15),
    'drawalls_lower_portal_read_other_side_': (0x6c3ce, 8),
    'drawalls_lower_portal_publish_other_side_': (0x6c3d6, 6),
    'drawalls_lower_portal_finish_pick_': (0x6c3dc, 21),
})
LEAF_CODE_SLICES.update({
    'drawalls_lower_portal_own_parallax_': ('own_floor_is_parallax_', 6, 17, 32),
    'drawalls_lower_portal_neighbor_parallax_': ('neighbor_floor_is_parallax_', 6, 19, 21),
    'drawalls_lower_portal_test_parallax_': ('own_floor_is_parallax_', 17, 19, 32),
    'drawalls_lower_portal_floor_height_': ('portal_floor_below_own_', 7, 21, 35),
    'drawalls_lower_portal_floor_slopes_': ('portal_floor_uses_slopes_', 7, 25, 30),
    'drawalls_lower_portal_clip_open_': ('portal_bottom_clip_open_', 2, 22, 33),
    'drawalls_lower_portal_clip_lower_': ('portal_column_lowers_bottom_', 0, 10, 19),
    'drawalls_lower_portal_clip_store_': ('apply_portal_lower_clip_', 0, 21, 31),
    'drawalls_lower_portal_decrement_': ('apply_portal_lower_clip_', 23, 30, 31),
    'drawalls_lower_portal_compare_clipped_floor_': ('portal_floor_below_own_', 7, 21, 35),
    'drawalls_lower_portal_profile_type_': ('set_portal_floor_profile_type_', 1, 3, 5),
    'drawalls_lower_portal_profile_source_': ('offset_portal_floor_profile_source_', 1, 7, 9),
    'drawalls_lower_portal_project_floor_': ('project_portal_floor_edge_', 9, 40, 48),
    'drawalls_lower_portal_sample_floor_': ('clamp_portal_floor_edge_', 2, 22, 34),
    'drawalls_lower_portal_clamp_floor_': ('clamp_portal_floor_edge_', 24, 31, 34),
    'drawalls_lower_portal_projection_limit_': ('portal_floor_edge_in_range_', 6, 12, 20),
    'drawalls_lower_portal_pick_left_': ('cursor_after_lower_portal_start_', 7, 18, 23),
    'drawalls_lower_portal_pick_height_': ('cursor_below_lower_portal_edge_', 1, 17, 27),
    'drawalls_lower_portal_pick_wall_': ('publish_lower_portal_pick_', 6, 26, 31),
    'drawalls_lower_portal_other_side_': ('lower_portal_uses_other_texture_', 6, 21, 29),
    'drawalls_lower_portal_read_other_side_': ('select_opposite_portal_wall_', 6, 14, 16),
    'drawalls_lower_portal_publish_other_side_': ('publish_lower_portal_pick_', 20, 26, 31),
    'drawalls_lower_portal_finish_pick_': ('finish_lower_portal_pick_', 2, 23, 26),
})
LEAF_CONTEXT_SHA256.update({
    'own_floor_is_parallax_': 'd1124cd6a00a06154cfaeb82cbfa6390fc58550c8e062c41109fef668c166062',
    'neighbor_floor_is_parallax_': 'f0a3438be0934f49830c81932df3669a90e4c1258b085424fd7fd5350851ca04',
    'portal_floor_below_own_': '199e89f5bf620b85db6368834bfe926462fd9eb124362355d498b773be5217c6',
    'portal_floor_uses_slopes_': '766c31f14ae7c66fdce92e9c0c52261458065533075ac28ca4739f2d6d9455f6',
    'portal_bottom_clip_open_': '4aaf188bf8fea1f0cf2580d3e611ca124d1df20af7df0fcd49ed83029a3ed359',
    'portal_column_lowers_bottom_': 'e7fe49139a8a223fc865472c903ae06eecaf042dc4660ea7c756cf4608a7bfa1',
    'apply_portal_lower_clip_': 'bd72d3c8c8a2464944f9d0e45ef77e817f131603b7438d735d661834e2fac402',
    'set_portal_floor_profile_type_': '82bf766d02d3401130a3a0db8a3a1ed396b8f7f54f13497405bbfa478a6c5b12',
    'offset_portal_floor_profile_source_': '7fa9f21ba067d4dde33c3860d3750d07737d685817ff45299751486882c7b1f5',
    'project_portal_floor_edge_': '698643466efb3ce127c9eb5610b74aeecf1de4810e420ea1b4fdf002e439a51c',
    'portal_floor_edge_in_range_': '3589cbd144c4c1a68b7a49efb2b88c5dcaa1f6f74b253b0c0cd0f8a4e42949a9',
    'clamp_portal_floor_edge_': '9cbad83d6c48f683677f1dc767c7244f0e4b2151f596bbe18cf1b91a788db1dc',
    'cursor_after_lower_portal_start_': 'cbadf0d8a9f1a59f128092875b65e81e0c7f8f6a62d29b688b46ef866314dfb7',
    'cursor_below_lower_portal_edge_': 'e756484ec1c4183ec111a8b6302ec8bb9bc830290a451afa93d01e36c9fb8e92',
    'lower_portal_uses_other_texture_': '87d0cc0021784b148ac83a63cae6b4a23a8f17176253fb51f7be126c3d5da18b',
    'publish_lower_portal_pick_': 'c28c35eb4f63b41d091a4df1134f0869a7714fcfa980ba07aeaeb2789b996a10',
    'select_opposite_portal_wall_': '8dc188257e85920770820471f641d269e7f30d530c4a62a620a6323d16306382',
    'finish_lower_portal_pick_': 'e5c6d7b8108ee39291f65da2f5c40a235551f30c8836f9bcb87ea9e6e137b4db',
})
LEAF_CONTEXT_FIXUPS.update({
    'portal_bottom_clip_open_': {8: ('_upper_plane_edge', False, 0), 15: ('_lower_clip_edge', False, 0)},
    'portal_column_lowers_bottom_': {3: ('_lower_plane_edge', False, 0)},
    'apply_portal_lower_clip_': {3: ('_lower_clip_edge', False, 0), 10: ('_upper_plane_edge', False, 0), 17: ('_lower_clip_edge', False, 0), 26: ('_visible_columns', False, 0)},
    'offset_portal_floor_profile_source_': {3: ('_lower_clip_edge', False, 0)},
    'project_portal_floor_edge_': {23: ('_projected_bottom', False, 0), 28: ('wallmost_', True, 0)},
    'clamp_portal_floor_edge_': {8: ('_projected_bottom', False, 0), 15: ('_upper_clip_edge', False, 0), 27: ('_projected_bottom', False, 0)},
    'cursor_after_lower_portal_start_': {12: ('_picking_x', False, 0)},
    'cursor_below_lower_portal_edge_': {3: ('_picking_y', False, 0), 11: ('_projected_bottom', False, 0)},
    'publish_lower_portal_pick_': {12: ('_selected_sector', False, 0), 22: ('_selected_wall', False, 0)},
    'finish_lower_portal_pick_': {12: ('_selected_kind', False, 0), 19: ('_picking_state', False, 0)},
})
drawalls_wall_lower_portal_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 126, 4, 9, False, [1, 2], [2, 1], 0, '_upper_plane_edge'],
        [1, 133, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 154, 4, 9, False, [1, 2], [2, 3], 0, '_lower_plane_edge'],
        [1, 173, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 180, 4, 9, False, [1, 2], [2, 1], 0, '_upper_plane_edge'],
        [1, 187, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 196, 4, 9, False, [1, 2], [2, 4], 0, '_visible_columns'],
        [1, 209, 4, 9, False, [1, 2], [2, 2], 0, '_lower_clip_edge'],
        [1, 238, 4, 9, False, [1, 2], [2, 5], 0, '_projected_bottom'],
        [1, 243, 4, 9, True, [1, 2], [2, 6], 0, 'wallmost_'],
        [1, 291, 4, 9, False, [1, 2], [2, 5], 0, '_projected_bottom'],
        [1, 298, 4, 9, False, [1, 2], [2, 7], 0, '_upper_clip_edge'],
        [1, 310, 4, 9, False, [1, 2], [2, 5], 0, '_projected_bottom'],
        [1, 329, 4, 9, False, [1, 2], [2, 8], 0, '_picking_x'],
        [1, 343, 4, 9, False, [1, 2], [2, 9], 0, '_picking_y'],
        [1, 351, 4, 9, False, [1, 2], [2, 5], 0, '_projected_bottom'],
        [1, 408, 4, 9, False, [1, 2], [2, 10], 0, '_selected_sector'],
        [1, 418, 4, 9, False, [1, 2], [2, 11], 0, '_selected_wall'],
        [1, 455, 4, 9, False, [1, 2], [2, 12], 0, '_selected_kind'],
        [1, 462, 4, 9, False, [1, 2], [2, 13], 0, '_picking_state'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'own_floor_is_parallax_',
    'neighbor_floor_is_parallax_',
    'portal_floor_below_own_',
    'portal_floor_uses_slopes_',
    'portal_bottom_clip_open_',
    'portal_column_lowers_bottom_',
    'apply_portal_lower_clip_',
    'set_portal_floor_profile_type_',
    'offset_portal_floor_profile_source_',
    'project_portal_floor_edge_',
    'portal_floor_edge_in_range_',
    'clamp_portal_floor_edge_',
    'cursor_after_lower_portal_start_',
    'cursor_below_lower_portal_edge_',
    'lower_portal_uses_other_texture_',
    'publish_lower_portal_pick_',
    'select_opposite_portal_wall_',
    'finish_lower_portal_pick_',
), drawalls_wall_lower_portal_records))
LEAVES.update({
    'drawalls_lower_portal_clip_start_': (442968, 4),
    'drawalls_lower_portal_clip_advance_': (443038, 1),
    'drawalls_lower_portal_clip_limit_': (443039, 2),
    'drawalls_lower_portal_check_closed_': (443063, 5),
    'drawalls_lower_portal_profile_capacity_': (443074, 27),
    'drawalls_lower_portal_profile_stage_': (443109, 37),
    'drawalls_lower_portal_profile_increment_': (443146, 1),
    'drawalls_lower_portal_profile_write_': (443147, 2),
    'drawalls_lower_portal_profile_append_': (443149, 15),
    'drawalls_lower_portal_profile_samples_': (443170, 9),
    'drawalls_lower_portal_project_next_': (443246, 4),
    'drawalls_lower_portal_pick_mode_': (443258, 10),
    'drawalls_lower_portal_pick_right_': (443283, 2),
})
LEAF_CODE_SLICES.update({
    'drawalls_lower_portal_clip_start_': ('start_portal_top_clip_', 7, 11, 17),
    'drawalls_lower_portal_clip_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_lower_portal_clip_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_lower_portal_check_closed_': ('portal_is_closed_', 6, 11, 13),
    'drawalls_lower_portal_profile_capacity_': ('portal_profile_fits_', 7, 34, 48),
    'drawalls_lower_portal_profile_stage_': ('stage_portal_ceiling_profile_', 12, 49, 58),
    'drawalls_lower_portal_profile_increment_': ('record_portal_ceiling_profile_', 11, 12, 50),
    'drawalls_lower_portal_profile_write_': ('record_portal_ceiling_profile_', 9, 11, 50),
    'drawalls_lower_portal_profile_append_': ('record_portal_ceiling_profile_', 12, 27, 50),
    'drawalls_lower_portal_profile_samples_': ('record_portal_ceiling_profile_', 33, 42, 50),
    'drawalls_lower_portal_project_next_': ('advance_portal_ceiling_edge_', 5, 9, 13),
    'drawalls_lower_portal_pick_mode_': ('upper_portal_is_picking_', 0, 10, 19),
    'drawalls_lower_portal_pick_right_': ('cursor_before_wall_end_', 0, 2, 10),
})


FUNCTION_ADDRESSES['scale_one_way_visibility_'] = 0x4725a
LEAVES.update({
    'drawalls_lower_wall_opposite_tile_': (0x6c406, 62),
    'drawalls_lower_wall_opposite_lighting_': (0x6c484, 27),
    'drawalls_lower_wall_own_lighting_': (0x6c52e, 27),
    'drawalls_lower_wall_complement_shift_': (0x6c5ae, 20),
    'drawalls_lower_wall_neighbor_anchor_': (0x6c5e7, 23),
    'drawalls_lower_wall_own_anchor_': (0x6c600, 23),
    'drawalls_lower_wall_prep_guard_': (0x6c657, 5),
    'drawalls_lower_wall_prep_columns_': (0x6c65e, 22),
    'drawalls_lower_wall_push_texture_': (0x6c674, 5),
    'drawalls_lower_wall_draw_edges_': (0x6c679, 10),
    'drawalls_lower_wall_push_depth_': (0x6c687, 5),
    'drawalls_lower_wall_draw_right_': (0x6c68c, 2),
    'drawalls_lower_wall_draw_call_': (0x6c692, 5),
    'drawalls_lower_wall_clip_pair_': (0x6c6ac, 26),
    'drawalls_lower_wall_clip_gate_': (0x6c6c6, 16),
    'drawalls_lower_wall_clip_edge_': (0x6c6d8, 4),
    'drawalls_lower_wall_camera_floor_': (0x6c6ff, 12),
    'drawalls_lower_wall_profile_capacity_': (0x6c72c, 27),
    'drawalls_lower_wall_profile_type_': (0x6c783, 2),
})
LEAF_CODE_SLICES.update({
    'drawalls_lower_wall_opposite_tile_': ('load_opposite_wall_tile_', 7, 69, 75),
    'drawalls_lower_wall_opposite_lighting_': ('load_lower_wall_shade_and_palette_', 7, 34, 36),
    'drawalls_lower_wall_own_lighting_': ('load_lower_wall_shade_and_palette_', 7, 34, 36),
    'drawalls_lower_wall_complement_shift_': ('complement_lower_wall_shift_', 1, 21, 23),
    'drawalls_lower_wall_neighbor_anchor_': ('lower_wall_neighbor_origin_', 8, 31, 38),
    'drawalls_lower_wall_own_anchor_': ('lower_wall_own_origin_', 8, 31, 36),
    'drawalls_lower_wall_prep_guard_': ('prepare_lower_wall_columns_', 8, 13, 39),
    'drawalls_lower_wall_prep_columns_': ('prepare_lower_wall_columns_', 15, 37, 39),
    'drawalls_lower_wall_push_texture_': ('draw_lower_wall_span_', 9, 14, 52),
    'drawalls_lower_wall_draw_edges_': ('draw_lower_wall_span_', 25, 35, 52),
    'drawalls_lower_wall_push_depth_': ('draw_lower_wall_span_', 14, 19, 52),
    'drawalls_lower_wall_draw_right_': ('draw_lower_wall_span_', 19, 21, 52),
    'drawalls_lower_wall_draw_call_': ('draw_lower_wall_span_', 35, 40, 52),
    'drawalls_lower_wall_clip_pair_': ('read_lower_wall_clip_edge_', 7, 33, 38),
    'drawalls_lower_wall_clip_gate_': ('lower_wall_lowers_clip_', 8, 24, 39),
    'drawalls_lower_wall_clip_edge_': ('read_lower_edge_for_update_', 6, 10, 15),
    'drawalls_lower_wall_camera_floor_': ('camera_above_neighbor_floor_', 7, 19, 32),
    'drawalls_lower_wall_profile_capacity_': ('lower_wall_profile_fits_', 8, 35, 40),
    'drawalls_lower_wall_profile_type_': ('set_lower_wall_profile_type_', 1, 3, 5),
})
LEAF_CONTEXT_SHA256.update({
    'load_opposite_wall_tile_': 'e59adbd3077acdec51773ffe9e13144aeefcae7fc1ef29e918fbef0d50df84ab',
    'load_lower_wall_shade_and_palette_': 'b458ab731726aaadd0e3622c833f2e065162746bbe904961c37fc14d4c0ead07',
    'complement_lower_wall_shift_': 'f8c9152c2f8a033e64de4d9f3df7e0c9532494cdadf92675356d392fe8c91449',
    'lower_wall_neighbor_origin_': '949df6e62fa62aa56582ff0072bac8578c453ad72df71b81fb46280c7aac824a',
    'lower_wall_own_origin_': '55714ba6c6079628b14638fa963f9b1672d08e39c012a8013d08e2fc9e034655',
    'prepare_lower_wall_columns_': 'ae4755820adb6fc1d6c8de0f4337400e36e5085172a9b7aa960bf21612ed71b8',
    'draw_lower_wall_span_': 'b5f54eae164cc74a83257db9041cfa61d2dc324f9fee0d69a45dc032d8d76c51',
    'read_lower_wall_clip_edge_': 'a9acb1770b7c21798a9205c5b61a4d9f5f64e78d5eb2f0d079439dacfb0449b5',
    'lower_wall_lowers_clip_': '16de38e83c7d1c7fccc36620f5bfcfcd2db5e9244264dec33aed39af02f194a0',
    'read_lower_edge_for_update_': 'e352669fcbaff60dd27ca009a22f9e37714f39d146866533c54e700e807fec28',
    'camera_above_neighbor_floor_': 'f8d2a39b0652f9747e37c4066ce14471dc80bd464adea5e5abdb429a7c9c7e7d',
    'lower_wall_profile_fits_': 'c873ccc56831a89fb6cf1a0ac4542b431a0d29f212bd95938942d56c78fcdfff',
    'set_lower_wall_profile_type_': 'ac7d8dc6e06840afb9ca07470191f3ce73048d919312fbb9d36fe0e539e2457e',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_opposite_wall_tile_': {16: ('_walls', False, 0), 34: ('_globalorientation', False, 0), 44: ('_picture', False, 0), 65: ('_picture', False, 0)},
    'load_lower_wall_shade_and_palette_': {20: ('_shade', False, 0), 30: ('_globalpal', False, 0)},
    'complement_lower_wall_shift_': {9: ('_y_shift', False, 0), 17: ('_y_shift', False, 0)},
    'lower_wall_neighbor_origin_': {13: ('_camera_z', False, 0), 22: ('_globalyscale', False, 0)},
    'lower_wall_own_origin_': {13: ('_camera_z', False, 0), 22: ('_globalyscale', False, 0)},
    'prepare_lower_wall_columns_': {29: ('prepwall_', True, 0)},
    'draw_lower_wall_span_': {10: ('_texture_columns', False, 0), 15: ('_depth_columns', False, 0), 26: ('_lower_plane_edge', False, 0), 31: ('_projected_bottom', False, 0), 36: ('wallscan_', True, 0)},
    'read_lower_wall_clip_edge_': {10: ('_lower_plane_edge', False, 0), 17: ('_projected_bottom', False, 0)},
    'lower_wall_lowers_clip_': {18: ('_lower_clip_edge', False, 0)},
    'camera_above_neighbor_floor_': {12: ('_camera_z', False, 0)},
    'lower_wall_profile_fits_': {20: ('_initial_mask_count', False, 0)},
})
drawalls_wall_lower_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 16, 4, 9, False, [1, 2], [2, 1], 0, '_walls'],
        [1, 34, 4, 9, False, [1, 2], [2, 2], 0, '_globalorientation'],
        [1, 44, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
        [1, 65, 4, 9, False, [1, 2], [2, 3], 0, '_picture'],
        [1, 95, 4, 9, False, [1, 2], [2, 4], 0, '_shade'],
        [1, 105, 4, 9, False, [1, 2], [2, 5], 0, '_globalpal'],
        [1, 120, 4, 9, False, [1, 2], [2, 6], 0, '_y_shift'],
        [1, 128, 4, 9, False, [1, 2], [2, 6], 0, '_y_shift'],
        [1, 147, 4, 9, False, [1, 2], [2, 7], 0, '_camera_z'],
        [1, 156, 4, 9, False, [1, 2], [2, 8], 0, '_globalyscale'],
        [1, 185, 4, 9, False, [1, 2], [2, 7], 0, '_camera_z'],
        [1, 194, 4, 9, False, [1, 2], [2, 8], 0, '_globalyscale'],
        [1, 237, 4, 9, True, [1, 2], [2, 9], 0, 'prepwall_'],
        [1, 257, 4, 9, False, [1, 2], [2, 10], 0, '_texture_columns'],
        [1, 262, 4, 9, False, [1, 2], [2, 11], 0, '_depth_columns'],
        [1, 273, 4, 9, False, [1, 2], [2, 12], 0, '_lower_plane_edge'],
        [1, 278, 4, 9, False, [1, 2], [2, 13], 0, '_projected_bottom'],
        [1, 283, 4, 9, True, [1, 2], [2, 14], 0, 'wallscan_'],
        [1, 309, 4, 9, False, [1, 2], [2, 12], 0, '_lower_plane_edge'],
        [1, 316, 4, 9, False, [1, 2], [2, 13], 0, '_projected_bottom'],
        [1, 355, 4, 9, False, [1, 2], [2, 15], 0, '_lower_clip_edge'],
        [1, 403, 4, 9, False, [1, 2], [2, 7], 0, '_camera_z'],
        [1, 443, 4, 9, False, [1, 2], [2, 16], 0, '_initial_mask_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'load_opposite_wall_tile_',
    'load_lower_wall_shade_and_palette_',
    'complement_lower_wall_shift_',
    'lower_wall_neighbor_origin_',
    'lower_wall_own_origin_',
    'prepare_lower_wall_columns_',
    'draw_lower_wall_span_',
    'read_lower_wall_clip_edge_',
    'lower_wall_lowers_clip_',
    'read_lower_edge_for_update_',
    'camera_above_neighbor_floor_',
    'lower_wall_profile_fits_',
    'set_lower_wall_profile_type_',
), drawalls_wall_lower_records))
LEAVES.update({
    'drawalls_one_way_wall_active_': (0x6c7ab, 15),
    'drawalls_one_way_wall_overtile_': (0x6c7c0, 43),
    'drawalls_one_way_wall_lighting_': (0x6c82b, 30),
    'drawalls_one_way_wall_visibility_test_': (0x6c849, 2),
    'drawalls_one_way_wall_visibility_load_': (0x6c84d, 2),
    'drawalls_one_way_wall_visibility_factor_': (0x6c84f, 11),
    'drawalls_one_way_wall_visibility_store_': (0x6c860, 5),
    'drawalls_one_way_wall_scale_bits_': (0x6c8ab, 5),
    'drawalls_one_way_wall_scale_inputs_': (0x6c8b0, 34),
    'drawalls_one_way_wall_scale_and_anchor_': (0x6c8d2, 16),
    'drawalls_one_way_wall_neighbor_ceiling_anchor_': (0x6c8e4, 23),
    'drawalls_one_way_wall_vertical_pan_': (0x6c914, 39),
    'drawalls_one_way_wall_record_occluder_': (0x6c9c1, 40),
    'drawalls_one_way_wall_pick_left_': (0x6c9eb, 11),
    'drawalls_one_way_wall_publish_pick_': (0x6c9fc, 44),
})
LEAF_CODE_SLICES.update({
    'drawalls_one_way_wall_active_': ('one_way_wall_active_', 6, 21, 34),
    'drawalls_one_way_wall_overtile_': ('load_one_way_wall_overtile_', 6, 49, 54),
    'drawalls_one_way_wall_lighting_': ('load_one_way_wall_lighting_', 7, 37, 70),
    'drawalls_one_way_wall_visibility_test_': ('load_one_way_wall_lighting_', 39, 41, 70),
    'drawalls_one_way_wall_visibility_load_': ('load_one_way_wall_lighting_', 37, 39, 70),
    'drawalls_one_way_wall_visibility_factor_': ('load_one_way_wall_lighting_', 43, 54, 70),
    'drawalls_one_way_wall_visibility_store_': ('load_one_way_wall_lighting_', 59, 64, 70),
    'drawalls_one_way_wall_scale_bits_': ('set_one_way_wall_scale_', 6, 11, 81),
    'drawalls_one_way_wall_scale_inputs_': ('set_one_way_wall_scale_', 13, 47, 81),
    'drawalls_one_way_wall_scale_and_anchor_': ('set_one_way_wall_scale_', 50, 66, 81),
    'drawalls_one_way_wall_neighbor_ceiling_anchor_': ('one_way_neighbor_ceiling_', 8, 31, 33),
    'drawalls_one_way_wall_vertical_pan_': ('apply_one_way_wall_vertical_pan_', 2, 41, 52),
    'drawalls_one_way_wall_record_occluder_': ('record_one_way_occluder_', 7, 47, 60),
    'drawalls_one_way_wall_pick_left_': ('cursor_inside_one_way_left_', 6, 17, 25),
    'drawalls_one_way_wall_publish_pick_': ('publish_one_way_wall_pick_', 8, 52, 59),
})
LEAF_CONTEXT_SHA256.update({
    'one_way_wall_active_': '829feeaf71ccc07df34edb30e86ed8ff8f8ce2f21867a946fa41c52ac8a60d67',
    'load_one_way_wall_overtile_': 'f49af5910b3248a7fee2830f81ce829b2f826f6a38411c647f0c18e1683b3300',
    'load_one_way_wall_lighting_': '8bfb813ac0838fef267b2d1126e70202570bf79f8dba86359f104337c19d7296',
    'set_one_way_wall_scale_': 'e8acfe56cd2cb8c66a20db3f3183d75c151ca0c24eeb92020c1091600afa1352',
    'one_way_neighbor_ceiling_': 'f41c3e1b0aec1ce28847d8c2d633a916f27d455289d8eb4dd86b9049b7e6d0fc',
    'apply_one_way_wall_vertical_pan_': '67fdb19ff461e1d7d00416afddcc855535971c196b75ba59f0b87be0628c5c22',
    'record_one_way_occluder_': 'cab4c02c33448a79212dd7f29d4f683038f940c387f40d54313a69152697c8df',
    'cursor_inside_one_way_left_': 'fc16042f923c5cb71e0625e99fea1fe5e34fe86863297e0faa8f95c2abf9acc6',
    'publish_one_way_wall_pick_': '911db6e8e2329bbb9dbf5ea5a17f9363daf97043b40384c1eb3db00818f5b791',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_one_way_wall_overtile_': {15: ('_globalorientation', False, 0), 29: ('_picture', False, 0), 45: ('_picture', False, 0)},
    'load_one_way_wall_lighting_': {16: ('_shade', False, 0), 21: ('_base_wall_visibility', False, 0), 26: ('_wall_visibility', False, 0), 50: ('_wall_visibility', False, 0), 55: ('scale_one_way_visibility_', True, 0), 60: ('_wall_visibility', False, 0)},
    'set_one_way_wall_scale_': {16: ('_y_shift', False, 0), 24: ('_y_shift', False, 0), 35: ('_y_shift', False, 0), 54: ('_orientation_low', False, 0), 59: ('_globalyscale', False, 0)},
    'one_way_neighbor_ceiling_': {13: ('_camera_z', False, 0), 22: ('_globalyscale', False, 0)},
    'apply_one_way_wall_vertical_pan_': {6: ('_globalzd', False, 0), 11: ('_globalypanning', False, 0), 17: ('_globalzd', False, 0), 28: ('_orientation_high', False, 0), 34: ('_globalzd', False, 0)},
    'record_one_way_occluder_': {8: ('_occluder_count', False, 0), 22: ('_occluded_scans', False, 4294967292), 28: ('_occlusion_type', False, 4294967295), 35: ('_picking_state', False, 0), 40: ('_occluder_count', False, 0)},
    'cursor_inside_one_way_left_': {11: ('_picking_x', False, 0)},
    'publish_one_way_wall_pick_': {24: ('_selected_sector', False, 0), 31: ('_selected_kind', False, 0), 42: ('_picking_state', False, 0), 48: ('_selected_wall', False, 0)},
})
drawalls_wall_one_way_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 49, 4, 9, False, [1, 2], [2, 1], 0, '_globalorientation'],
        [1, 63, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 79, 4, 9, False, [1, 2], [2, 2], 0, '_picture'],
        [1, 104, 4, 9, False, [1, 2], [2, 3], 0, '_shade'],
        [1, 109, 4, 9, False, [1, 2], [2, 4], 0, '_base_wall_visibility'],
        [1, 114, 4, 9, False, [1, 2], [2, 5], 0, '_wall_visibility'],
        [1, 138, 4, 9, False, [1, 2], [2, 5], 0, '_wall_visibility'],
        [1, 143, 4, 9, True, [1, 2], [2, 6], 0, 'scale_one_way_visibility_'],
        [1, 148, 4, 9, False, [1, 2], [2, 5], 0, '_wall_visibility'],
        [1, 174, 4, 9, False, [1, 2], [2, 7], 0, '_y_shift'],
        [1, 182, 4, 9, False, [1, 2], [2, 7], 0, '_y_shift'],
        [1, 193, 4, 9, False, [1, 2], [2, 7], 0, '_y_shift'],
        [1, 212, 4, 9, False, [1, 2], [2, 8], 0, '_orientation_low'],
        [1, 217, 4, 9, False, [1, 2], [2, 9], 0, '_globalyscale'],
        [1, 252, 4, 9, False, [1, 2], [2, 10], 0, '_camera_z'],
        [1, 261, 4, 9, False, [1, 2], [2, 9], 0, '_globalyscale'],
        [1, 278, 4, 9, False, [1, 2], [2, 11], 0, '_globalzd'],
        [1, 283, 4, 9, False, [1, 2], [2, 12], 0, '_globalypanning'],
        [1, 289, 4, 9, False, [1, 2], [2, 11], 0, '_globalzd'],
        [1, 300, 4, 9, False, [1, 2], [2, 13], 0, '_orientation_high'],
        [1, 306, 4, 9, False, [1, 2], [2, 11], 0, '_globalzd'],
        [1, 332, 4, 9, False, [1, 2], [2, 14], 0, '_occluder_count'],
        [1, 346, 4, 9, False, [1, 2], [2, 15], 0, '_occluded_scans'],
        [1, 352, 4, 9, False, [1, 2], [2, 16], 0, '_occlusion_type'],
        [1, 359, 4, 9, False, [1, 2], [2, 17], 0, '_picking_state'],
        [1, 364, 4, 9, False, [1, 2], [2, 14], 0, '_occluder_count'],
        [1, 395, 4, 9, False, [1, 2], [2, 18], 0, '_picking_x'],
        [1, 433, 4, 9, False, [1, 2], [2, 19], 0, '_selected_sector'],
        [1, 440, 4, 9, False, [1, 2], [2, 20], 0, '_selected_kind'],
        [1, 451, 4, 9, False, [1, 2], [2, 17], 0, '_picking_state'],
        [1, 457, 4, 9, False, [1, 2], [2, 21], 0, '_selected_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'one_way_wall_active_',
    'load_one_way_wall_overtile_',
    'load_one_way_wall_lighting_',
    'set_one_way_wall_scale_',
    'one_way_neighbor_ceiling_',
    'apply_one_way_wall_vertical_pan_',
    'record_one_way_occluder_',
    'cursor_inside_one_way_left_',
    'publish_one_way_wall_pick_',
), drawalls_wall_one_way_records))
LEAVES.update({
    'drawalls_one_way_wall_panning_': (444395, 24),
    'drawalls_one_way_wall_animation_': (444419, 40),
    'drawalls_one_way_wall_palette_': (444517, 14),
    'drawalls_one_way_wall_height_bits_': (444531, 56),
    'drawalls_one_way_wall_vertical_flip_': (444733, 23),
    'drawalls_one_way_wall_prep_guard_': (444756, 5),
    'drawalls_one_way_wall_prep_columns_': (444763, 13),
    'drawalls_one_way_wall_draw_texture_': (444776, 5),
    'drawalls_one_way_wall_draw_bounds_': (444781, 10),
    'drawalls_one_way_wall_draw_left_': (444791, 4),
    'drawalls_one_way_wall_draw_depth_': (444795, 5),
    'drawalls_one_way_wall_draw_right_': (444800, 2),
    'drawalls_one_way_wall_clip_first_': (444802, 4),
    'drawalls_one_way_wall_draw_call_': (444806, 5),
    'drawalls_one_way_wall_closed_clip_': (444811, 5),
    'drawalls_one_way_wall_clip_open_': (444818, 17),
    'drawalls_one_way_wall_clip_close_': (444837, 23),
    'drawalls_one_way_wall_clip_advance_': (444860, 1),
    'drawalls_one_way_wall_clip_limit_': (444861, 2),
    'drawalls_one_way_wall_pick_right_': (444920, 2),
    'drawalls_one_way_wall_own_ceiling_anchor_': (444669, 23),
    'drawalls_lower_wall_swap_guard_': (443377, 15),
    'drawalls_lower_wall_opposite_panning_': (443460, 24),
    'drawalls_lower_wall_opposite_animation_': (443484, 40),
    'drawalls_lower_wall_reload_original_wall_': (443551, 26),
    'drawalls_lower_wall_restore_original_wall_': (443577, 4),
    'drawalls_lower_wall_own_tile_': (443586, 35),
    'drawalls_lower_wall_invalid_own_tile_': (443621, 9),
    'drawalls_lower_wall_own_panning_': (443630, 24),
    'drawalls_lower_wall_own_animation_': (443654, 40),
    'drawalls_lower_wall_base_visibility_': (443721, 17),
    'drawalls_lower_wall_visibility_gate_': (443738, 2),
    'drawalls_lower_wall_visibility_input_': (443742, 2),
    'drawalls_lower_wall_visibility_factor_': (443744, 11),
    'drawalls_lower_wall_visibility_store_': (443761, 5),
    'drawalls_lower_wall_tile_height_': (443766, 56),
    'drawalls_lower_wall_scale_inputs_': (443842, 19),
    'drawalls_lower_wall_scale_': (443861, 16),
    'drawalls_lower_wall_vertical_pan_': (443927, 39),
    'drawalls_lower_wall_vertical_flip_': (443968, 23),
    'drawalls_lower_wall_draw_left_': (444035, 4),
    'drawalls_lower_wall_clip_first_': (444046, 4),
    'drawalls_lower_wall_clip_open_': (444057, 17),
    'drawalls_lower_wall_clip_store_': (444124, 21),
    'drawalls_lower_wall_clip_decrement_': (444147, 7),
    'drawalls_lower_wall_clip_advance_': (444154, 1),
    'drawalls_lower_wall_clip_limit_': (444155, 2),
    'drawalls_lower_wall_closed_test_': (444173, 5),
    'drawalls_lower_wall_floor_flags_': (444180, 18),
    'drawalls_lower_wall_stage_profile_': (444233, 35),
    'drawalls_lower_wall_profile_record_': (444268, 23),
    'drawalls_lower_wall_profile_source_': (444293, 6),
    'drawalls_lower_wall_profile_kind_': (444299, 6),
    'drawalls_lower_wall_profile_account_': (444320, 11),
})
LEAF_CODE_SLICES.update({
    'drawalls_one_way_wall_panning_': ('load_solid_wall_panning_', 7, 31, 37),
    'drawalls_one_way_wall_animation_': ('animate_solid_wall_tile_', 9, 49, 57),
    'drawalls_one_way_wall_palette_': ('load_solid_wall_palette_', 7, 21, 26),
    'drawalls_one_way_wall_height_bits_': ('load_parallax_height_shift_', 1, 57, 59),
    'drawalls_one_way_wall_vertical_flip_': ('flip_solid_wall_vertical_pan_', 1, 24, 26),
    'drawalls_one_way_wall_prep_guard_': ('prepare_solid_wall_columns_', 7, 12, 36),
    'drawalls_one_way_wall_prep_columns_': ('prepare_solid_wall_columns_', 18, 31, 36),
    'drawalls_one_way_wall_draw_texture_': ('draw_solid_wall_span_', 10, 15, 54),
    'drawalls_one_way_wall_draw_bounds_': ('draw_solid_wall_span_', 26, 36, 54),
    'drawalls_one_way_wall_draw_left_': ('solid_wall_draw_left_', 6, 10, 15),
    'drawalls_one_way_wall_draw_depth_': ('draw_solid_wall_span_', 15, 20, 54),
    'drawalls_one_way_wall_draw_right_': ('draw_solid_wall_span_', 20, 22, 54),
    'drawalls_one_way_wall_clip_first_': ('solid_wall_clip_first_', 7, 11, 17),
    'drawalls_one_way_wall_draw_call_': ('draw_solid_wall_span_', 36, 41, 54),
    'drawalls_one_way_wall_closed_clip_': ('solid_wall_closed_top_', 1, 6, 8),
    'drawalls_one_way_wall_clip_open_': ('solid_wall_column_open_', 1, 18, 28),
    'drawalls_one_way_wall_clip_close_': ('close_solid_wall_column_', 1, 24, 26),
    'drawalls_one_way_wall_clip_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_one_way_wall_clip_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_one_way_wall_pick_right_': ('cursor_before_wall_end_', 0, 2, 10),
    'drawalls_one_way_wall_own_ceiling_anchor_': ('lower_wall_own_origin_', 8, 31, 36),
    'drawalls_lower_wall_swap_guard_': ('lower_portal_uses_other_texture_', 6, 21, 29),
    'drawalls_lower_wall_opposite_panning_': ('load_solid_wall_panning_', 7, 31, 37),
    'drawalls_lower_wall_opposite_animation_': ('animate_solid_wall_tile_', 9, 49, 57),
    'drawalls_lower_wall_reload_original_wall_': ('prepare_wall_neighbor_', 8, 34, 118),
    'drawalls_lower_wall_restore_original_wall_': ('prepare_wall_neighbor_', 38, 42, 118),
    'drawalls_lower_wall_own_tile_': ('load_solid_wall_tile_', 7, 42, 57),
    'drawalls_lower_wall_invalid_own_tile_': ('setup_parallax_floor_', 45, 54, 64),
    'drawalls_lower_wall_own_panning_': ('load_solid_wall_panning_', 7, 31, 37),
    'drawalls_lower_wall_own_animation_': ('animate_solid_wall_tile_', 9, 49, 57),
    'drawalls_lower_wall_base_visibility_': ('load_solid_wall_lighting_', 21, 38, 72),
    'drawalls_lower_wall_visibility_gate_': ('load_solid_wall_lighting_', 40, 42, 72),
    'drawalls_lower_wall_visibility_input_': ('load_solid_wall_lighting_', 38, 40, 72),
    'drawalls_lower_wall_visibility_factor_': ('load_solid_wall_lighting_', 44, 55, 72),
    'drawalls_lower_wall_visibility_store_': ('load_solid_wall_lighting_', 60, 65, 72),
    'drawalls_lower_wall_tile_height_': ('load_parallax_height_shift_', 1, 57, 59),
    'drawalls_lower_wall_scale_inputs_': ('set_solid_wall_vertical_scale_', 28, 47, 81),
    'drawalls_lower_wall_scale_': ('set_solid_wall_vertical_scale_', 50, 66, 81),
    'drawalls_lower_wall_vertical_pan_': ('apply_solid_wall_vertical_pan_', 2, 41, 52),
    'drawalls_lower_wall_vertical_flip_': ('flip_solid_wall_vertical_pan_', 1, 24, 26),
    'drawalls_lower_wall_draw_left_': ('solid_wall_draw_left_', 6, 10, 15),
    'drawalls_lower_wall_clip_first_': ('solid_wall_clip_first_', 7, 11, 17),
    'drawalls_lower_wall_clip_open_': ('solid_wall_column_open_', 1, 18, 28),
    'drawalls_lower_wall_clip_store_': ('apply_portal_lower_clip_', 0, 21, 31),
    'drawalls_lower_wall_clip_decrement_': ('apply_portal_lower_clip_', 23, 30, 31),
    'drawalls_lower_wall_clip_advance_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_lower_wall_clip_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_lower_wall_closed_test_': ('portal_is_closed_', 6, 11, 13),
    'drawalls_lower_wall_floor_flags_': ('portal_floor_uses_slopes_', 7, 25, 30),
    'drawalls_lower_wall_stage_profile_': ('stage_upper_wall_profile_', 10, 45, 54),
    'drawalls_lower_wall_profile_record_': ('record_upper_wall_profile_', 9, 32, 54),
    'drawalls_lower_wall_profile_source_': ('offset_portal_floor_profile_source_', 1, 7, 9),
    'drawalls_lower_wall_profile_kind_': ('record_upper_wall_profile_', 40, 46, 54),
    'drawalls_lower_wall_profile_account_': ('consume_upper_wall_profile_', 6, 17, 22),
})


DATA_OFFSETS.update({'_engine_data': 0, '_build_bit_masks': 0x14029})
FUNCTION_ADDRESSES['scansector_'] = 0x44bd6
LEAVES.update({
    'drawalls_wall_tail_visible_count_': (0x6ca28, 8),
    'drawalls_wall_tail_neighbor_bitset_': (0x6ca36, 35),
    'drawalls_wall_tail_right_clip_': (0x6ca7f, 16),
    'drawalls_wall_tail_scan_right_edge_': (0x6ca91, 10),
    'drawalls_wall_tail_scan_left_edge_': (0x6cab5, 10),
    'drawalls_wall_tail_restore_occluder_state_': (0x6caca, 48),
})
LEAF_CODE_SLICES.update({
    'drawalls_wall_tail_visible_count_': ('wall_bunch_has_columns_', 0, 8, 17),
    'drawalls_wall_tail_neighbor_bitset_': ('adjoining_sector_was_scanned_', 7, 42, 56),
    'drawalls_wall_tail_right_clip_': ('portal_right_column_open_', 1, 17, 27),
    'drawalls_wall_tail_scan_right_edge_': ('scan_adjoining_sector_', 6, 16, 21),
    'drawalls_wall_tail_scan_left_edge_': ('scan_adjoining_sector_', 6, 16, 21),
    'drawalls_wall_tail_restore_occluder_state_': ('close_all_wall_columns_', 8, 56, 63),
})
LEAF_CONTEXT_SHA256.update({
    'wall_bunch_has_columns_': 'a88ee1a503cfce8fe8d97a857e45405313312eb80834d0551a039dbd5ab3ebe0',
    'adjoining_sector_was_scanned_': 'c38ceeb8311cf98a883049990b1c71475d44b3f8e2edb38d3c30bb1c23591a83',
    'portal_right_column_open_': '2f37fd9e352abd943ea6826ad6fa8c8a8bd9e3687762948d4f9847500edaf52d',
    'scan_adjoining_sector_': '3cd719a8b29a0710a5d19796c57aba961bd9585c6177db5f73f51fdef0506a4f',
    'close_all_wall_columns_': 'f962462cc871b69afa756c91cb0c298c426fcc2d667a2a39c06b056059c33718',
})
LEAF_CONTEXT_FIXUPS.update({
    'wall_bunch_has_columns_': {3: ('_visible_columns', False, 0)},
    'adjoining_sector_was_scanned_': {18: ('_engine_data', False, 2018592), 31: ('_build_bit_masks', False, 0)},
    'portal_right_column_open_': {5: ('_upper_plane_edge', False, 0), 13: ('_lower_clip_edge', False, 0)},
    'scan_adjoining_sector_': {12: ('scansector_', True, 0)},
    'close_all_wall_columns_': {13: ('_occluder_count', False, 0), 23: ('_initial_mask_count', False, 0), 41: ('_occluded_scans', False, 4294967292), 47: ('_occlusion_type', False, 4294967295), 52: ('_occluder_count', False, 0)},
})
drawalls_wall_tail_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 3, 4, 9, False, [1, 2], [2, 1], 0, '_visible_columns'],
        [1, 35, 4, 9, False, [1, 2], [2, 2], 0, '_engine_data'],
        [1, 48, 4, 9, False, [1, 2], [2, 3], 0, '_build_bit_masks'],
        [1, 78, 4, 9, False, [1, 2], [2, 4], 0, '_upper_plane_edge'],
        [1, 86, 4, 9, False, [1, 2], [2, 5], 0, '_lower_clip_edge'],
        [1, 112, 4, 9, True, [1, 2], [2, 6], 0, 'scansector_'],
        [1, 134, 4, 9, False, [1, 2], [2, 7], 0, '_occluder_count'],
        [1, 144, 4, 9, False, [1, 2], [2, 8], 0, '_initial_mask_count'],
        [1, 162, 4, 9, False, [1, 2], [2, 9], 0, '_occluded_scans'],
        [1, 168, 4, 9, False, [1, 2], [2, 10], 0, '_occlusion_type'],
        [1, 173, 4, 9, False, [1, 2], [2, 7], 0, '_occluder_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'wall_bunch_has_columns_',
    'adjoining_sector_was_scanned_',
    'portal_right_column_open_',
    'scan_adjoining_sector_',
    'close_all_wall_columns_',
), drawalls_wall_tail_records))
LEAVES.update({
    'drawalls_wall_tail_neighbor_guard_': (445023, 5),
    'drawalls_wall_tail_one_way_guard_': (445034, 15),
    'drawalls_wall_tail_left_start_': (445085, 4),
    'drawalls_wall_tail_column_clip_': (445091, 16),
    'drawalls_wall_tail_advance_column_': (445121, 1),
    'drawalls_wall_tail_column_limit_': (445122, 2),
    'drawalls_wall_tail_column_result_': (445126, 2),
    'drawalls_wall_tail_next_scan_': (445178, 12),
    'drawalls_wall_tail_store_next_scan_': (445190, 4),
    'drawalls_wall_tail_load_next_scan_': (445194, 4),
    'drawalls_wall_tail_test_next_scan_': (445198, 2),
})
LEAF_CODE_SLICES.update({
    'drawalls_wall_tail_neighbor_guard_': ('solid_wall_has_neighbor_', 6, 11, 24),
    'drawalls_wall_tail_one_way_guard_': ('one_way_wall_active_', 6, 21, 34),
    'drawalls_wall_tail_left_start_': ('start_portal_top_clip_', 7, 11, 17),
    'drawalls_wall_tail_column_clip_': ('wall_clip_column_is_visible_', 0, 16, 25),
    'drawalls_wall_tail_advance_column_': ('advance_sky_column_', 1, 2, 4),
    'drawalls_wall_tail_column_limit_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_wall_tail_column_result_': ('wall_clip_search_before_right_', 0, 2, 4),
    'drawalls_wall_tail_next_scan_': ('next_sky_scan_', 6, 18, 23),
    'drawalls_wall_tail_store_next_scan_': ('record_sky_scan_', 8, 12, 38),
    'drawalls_wall_tail_load_next_scan_': ('record_sky_scan_', 14, 18, 38),
    'drawalls_wall_tail_test_next_scan_': ('record_sky_scan_', 21, 23, 38),
})


DATA_OFFSETS.update({'_range_clip_sectors': 0x195f50, '_range_clip_count': 0x28912e,
                     '_range_sectors': 0x27c3a0, '_range_walls': 0x2310a0})
FUNCTION_ADDRESSES['getzsofslope_'] = 0x5e07a
DATA_OFFSETS.update({'_range_editor_mode': 0x14185, '_range_sectors': 0x27c3a0, '_range_walls': 0x2310a0})
LEAVES.update({
    'getzrange_sector_gate_': (0x7b902, 5),
    'getzrange_missing_output_': (0x7b909, 52),
    'getzrange_margin_and_left_': (0x7b942, 34),
    'getzrange_floor_output_': (0x7b964, 7),
    'getzrange_bounds_': (0x7b96b, 34),
    'getzrange_push_floor_arg_': (0x7b98d, 1),
    'getzrange_finish_y_bounds_': (0x7b98e, 10),
    'getzrange_query_slope_': (0x7b998, 7),
    'getzrange_record_initial_hits_': (0x7b99f, 51),
    'getzrange_load_sector_walls_': (0x7b9d2, 37),
    'getzrange_wall_base_': (0x7b9f7, 5),
    'getzrange_save_initial_wall_': (0x7b9fc, 11),
    'getzrange_wall_pointer_': (0x7ba07, 2),
    'getzrange_load_neighbor_': (0x7ba0e, 10),
})
LEAF_CODE_SLICES.update({
    'getzrange_sector_gate_': ('range_has_sector_', 1, 6, 16),
    'getzrange_missing_output_': ('initialize_missing_range_', 9, 61, 69),
    'getzrange_margin_and_left_': ('prepare_range_left_x_', 10, 44, 53),
    'getzrange_floor_output_': ('prepare_range_floor_output_', 9, 16, 18),
    'getzrange_bounds_': ('prepare_range_bounds_', 11, 45, 55),
    'getzrange_push_floor_arg_': ('query_initial_slope_', 3, 4, 15),
    'getzrange_finish_y_bounds_': ('prepare_range_y_after_floor_arg_', 10, 20, 29),
    'getzrange_query_slope_': ('query_initial_slope_', 4, 11, 15),
    'getzrange_record_initial_hits_': ('record_initial_range_result_', 10, 61, 66),
    'getzrange_load_sector_walls_': ('load_range_sector_walls_', 11, 48, 69),
    'getzrange_wall_base_': ('current_range_wall_', 0, 5, 8),
    'getzrange_save_initial_wall_': ('load_range_sector_walls_', 48, 59, 69),
    'getzrange_wall_pointer_': ('current_range_wall_', 5, 7, 8),
    'getzrange_load_neighbor_': ('range_neighbor_exists_', 9, 19, 32),
})
LEAF_CONTEXT_SHA256.update({
    'range_has_sector_': '783971051e0ba1ca64907b0c26d504fdc768ccd008f49ec1a94d3f233d10ab2d',
    'initialize_missing_range_': 'c928855e9db2e8505f73ded45cf76a32ffd2d79990e24e07c88659c9f31b6ce4',
    'prepare_range_left_x_': 'db91aa5c61672b778534817299253011db87e904c52c69c71a37a2fdedd7792a',
    'prepare_range_floor_output_': '112b8e756cbbf61150e762ede552d7954703d11850f22a371c07a799ff30a328',
    'prepare_range_bounds_': '67b20d89e0ecea1870315808d1a322aa455fabcd131676d76774ce97d917e32a',
    'prepare_range_y_after_floor_arg_': '6a56d15732d84e2cd1ea05f6313c7d956816e0eac5895ea00409de3924beb223',
    'query_initial_slope_': '57dd57c4d5f25b39f63d21e4caf1c05efb54a3e2c027965d9b1fd6fa59c3486a',
    'record_initial_range_result_': 'ba01e1d22b971f41a0e2fff39e511b66e980232882fff0a22db239da10cd16f8',
    'load_range_sector_walls_': '6dc7850411a3dc3a988cc4603cd933035c093b7688c58df7ff45d916b2d2b359',
    'current_range_wall_': '1cd54af04e83bdd1b993f6a1798851727d4964b5c307463d3cb3ffad448aa5d6',
    'range_neighbor_exists_': '9891e56bb6f5d44bf69b0f2d43b4aa407611451de283966503b845624f53cb19',
})
LEAF_CONTEXT_FIXUPS.update({
    'query_initial_slope_': {7: ('getzsofslope_', True, 0)},
    'record_initial_range_result_': {46: ('_range_clip_sectors', False, 0), 57: ('_range_clip_count', False, 0)},
    'load_range_sector_walls_': {19: ('_range_clip_sectors', False, 0), 34: ('_range_sectors', False, 0)},
    'current_range_wall_': {1: ('_range_walls', False, 0)},
})
getzrange_entry_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 247, 4, 9, True, [1, 2], [2, 1], 0, 'getzsofslope_'],
        [1, 301, 4, 9, False, [1, 2], [2, 2], 0, '_range_clip_sectors'],
        [1, 312, 4, 9, False, [1, 2], [2, 3], 0, '_range_clip_count'],
        [1, 340, 4, 9, False, [1, 2], [2, 2], 0, '_range_clip_sectors'],
        [1, 355, 4, 9, False, [1, 2], [2, 4], 0, '_range_sectors'],
        [1, 391, 4, 9, False, [1, 2], [2, 5], 0, '_range_walls'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'range_has_sector_',
    'initialize_missing_range_',
    'prepare_range_left_x_',
    'prepare_range_floor_output_',
    'prepare_range_bounds_',
    'prepare_range_y_after_floor_arg_',
    'query_initial_slope_',
    'record_initial_range_result_',
    'load_range_sector_walls_',
    'current_range_wall_',
    'range_neighbor_exists_',
), getzrange_entry_records))
LEAVES.update({
    'getzrange_wall_endpoint_': (0x7ba1e, 14),
    'getzrange_left_first_': (0x7ba2c, 15),
    'getzrange_left_second_': (0x7ba3d, 2),
    'getzrange_right_first_': (0x7ba45, 10),
    'getzrange_right_second_': (0x7ba51, 2),
    'getzrange_top_first_': (0x7ba59, 12),
    'getzrange_top_second_': (0x7ba67, 2),
    'getzrange_bottom_first_': (0x7ba6f, 6),
    'getzrange_bottom_second_': (0x7ba77, 2),
    'getzrange_facing_cross_': (0x7ba7f, 40),
    'getzrange_y_edge_test_': (0x7baad, 2),
    'getzrange_y_min_edge_': (0x7bab1, 4),
    'getzrange_y_max_edge_': (0x7bab7, 4),
    'getzrange_y_edge_projection_': (0x7babb, 11),
    'getzrange_x_edge_test_': (0x7bac6, 5),
    'getzrange_x_max_edge_': (0x7bacd, 4),
    'getzrange_x_min_edge_': (0x7bad3, 4),
    'getzrange_edge_cross_test_': (0x7bad7, 23),
    'getzrange_default_clip_': (0x7baf4, 8),
    'getzrange_default_wall_flag_': (0x7bafe, 11),
    'getzrange_projectile_clip_': (0x7bb0f, 12),
    'getzrange_projectile_wall_flag_': (0x7bb1d, 8),
    'getzrange_projectile_flag_test_': (0x7bb25, 3),
    'getzrange_load_neighbor_sector_': (0x7bb2e, 35),
})
LEAF_CODE_SLICES.update({
    'getzrange_wall_endpoint_': ('load_range_wall_endpoint_', 1, 15, 17),
    'getzrange_left_first_': ('range_wall_intersects_left_', 10, 25, 49),
    'getzrange_left_second_': ('range_wall_intersects_left_', 27, 29, 49),
    'getzrange_right_first_': ('range_wall_intersects_right_', 10, 20, 44),
    'getzrange_right_second_': ('range_wall_intersects_right_', 22, 24, 44),
    'getzrange_top_first_': ('range_wall_intersects_top_', 11, 23, 48),
    'getzrange_top_second_': ('range_wall_intersects_top_', 25, 27, 48),
    'getzrange_bottom_first_': ('range_wall_intersects_bottom_', 9, 15, 38),
    'getzrange_bottom_second_': ('range_wall_intersects_bottom_', 17, 19, 38),
    'getzrange_facing_cross_': ('range_wall_faces_position_', 10, 50, 67),
    'getzrange_y_edge_test_': ('choose_range_y_edge_', 9, 11, 31),
    'getzrange_y_min_edge_': ('choose_range_y_edge_', 13, 17, 31),
    'getzrange_y_max_edge_': ('choose_range_y_edge_', 22, 26, 31),
    'getzrange_y_edge_projection_': ('project_range_y_edge_', 10, 21, 23),
    'getzrange_x_edge_test_': ('choose_range_x_edge_', 9, 14, 28),
    'getzrange_x_max_edge_': ('choose_range_x_edge_', 16, 20, 28),
    'getzrange_x_min_edge_': ('choose_range_x_edge_', 22, 26, 28),
    'getzrange_edge_cross_test_': ('compare_projected_range_edges_', 10, 33, 41),
    'getzrange_default_clip_': ('range_uses_default_wall_clip_', 9, 17, 33),
    'getzrange_default_wall_flag_': ('range_wall_player_blocking_', 0, 11, 20),
    'getzrange_projectile_clip_': ('range_uses_projectile_clip_', 9, 21, 23),
    'getzrange_projectile_wall_flag_': ('range_wall_projectile_blocking_', 0, 8, 10),
    'getzrange_projectile_flag_test_': ('range_wall_player_blocking_', 8, 11, 20),
    'getzrange_load_neighbor_sector_': ('load_range_neighbor_sector_', 10, 45, 53),
})
LEAF_CONTEXT_SHA256.update({
    'load_range_wall_endpoint_': '9b4bd97a72b4ccbd5fcaaa4cb8b04f5b77c06daea8dbf7382b3c38243ebe9da1',
    'range_wall_intersects_left_': '144890eb4ac276dcceedc1d69eb94af76a6d2342b502eb98e06657830e3e1232',
    'range_wall_intersects_right_': '91571e1c69e7d4bf336c0c64e56964f912765f99986e75e6e5cf3cb910ec16cf',
    'range_wall_intersects_top_': '383fef5f711a9c7dd2a91fc391bff152cefa85cfc0c9af21e45d3e9d0482f27b',
    'range_wall_intersects_bottom_': '50ce06d573cab8810c04ba8c5c632929cc3ae36729bde3a99986f41948eaf904',
    'range_wall_faces_position_': '1b1340acbfa755bccfd325c52d5ef3070823ea38e46b4c255ad5adde726117e4',
    'choose_range_y_edge_': '9ac20bff27e101144e4614dacd5aeb06457e40f4d168b02556f37b4ce082a4c8',
    'project_range_y_edge_': 'dbf6ebc41ed2b39485f8fb7238dde57761881efe3825c5ed1b1e2c00824827e3',
    'choose_range_x_edge_': 'dd7f3df134237aa685a96eecc8b46b89ae799c530e4c0fc1eece98d3192f6aeb',
    'compare_projected_range_edges_': '1c9730cc92b59384857e37b0c1f44dda2560bbfb85bf7533948b4351081204b0',
    'range_uses_default_wall_clip_': '15ee4e91253d970302b154b2dbf96e10040496244db2b8fe523e643bb5b41367',
    'range_uses_projectile_clip_': 'b842a4aff8542914add10d0de2658409e17696fc30f668e9603e14345e0caf72',
    'range_wall_player_blocking_': '40d5b9e26c8131c733c4f0e7d7da3af8c7ff8ada6ed12d9ce8f13aa5c3bcef74',
    'range_wall_projectile_blocking_': 'e68e9a9da604cf9b2cc9387761c4d81024ccf81668911d08f6a275e76bfc4ccd',
    'load_range_neighbor_sector_': 'f04c013bee55ac4034809973433ddd2f19ef7677d6bcb6e2cb34079a64a4389d',
})
LEAF_CONTEXT_FIXUPS.update({
    'load_range_wall_endpoint_': {6: ('_range_walls', False, 0)},
    'load_range_neighbor_sector_': {33: ('_range_editor_mode', False, 0), 38: ('_range_sectors', False, 0)},
})
getzrange_wall_gate_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 6, 4, 9, False, [1, 2], [2, 1], 0, '_range_walls'],
        [1, 505, 4, 9, False, [1, 2], [2, 2], 0, '_range_editor_mode'],
        [1, 510, 4, 9, False, [1, 2], [2, 3], 0, '_range_sectors'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'load_range_wall_endpoint_',
    'range_wall_intersects_left_',
    'range_wall_intersects_right_',
    'range_wall_intersects_top_',
    'range_wall_intersects_bottom_',
    'range_wall_faces_position_',
    'choose_range_y_edge_',
    'project_range_y_edge_',
    'choose_range_x_edge_',
    'compare_projected_range_edges_',
    'range_uses_default_wall_clip_',
    'range_uses_projectile_clip_',
    'range_wall_player_blocking_',
    'range_wall_projectile_blocking_',
    'load_range_neighbor_sector_',
), getzrange_wall_gate_records))


DATA_OFFSETS.update({'_range_sprites': 0x2040a0, '_sector_sprite_head': 0x28891e,
                     '_range_tile_height': 0x1f4020, '_range_tile_animation': 0x1ed3a0})
LEAVES.update({
    'getzrange_ceiling_parallax_': (0x7bb53, 14),
    'getzrange_ceiling_clearance_': (0x7bb63, 20),
    'getzrange_floor_flags_': (0x7bb7d, 4),
    'getzrange_floor_parallax_': (0x7bb81, 10),
    'getzrange_floor_clearance_': (0x7bb8d, 13),
    'getzrange_queue_begin_': (0x7bba0, 16),
    'getzrange_queue_match_': (0x7bbb2, 10),
    'getzrange_queue_previous_': (0x7bbbe, 4),
    'getzrange_queue_active_': (0x7bbc2, 6),
    'getzrange_queue_found_': (0x7bbca, 5),
    'getzrange_queue_append_': (0x7bbd1, 40),
    'getzrange_inner_left_': (0x7bbf9, 15),
    'getzrange_inner_left_other_': (0x7bc0a, 2),
    'getzrange_inner_right_': (0x7bc12, 15),
    'getzrange_inner_right_other_': (0x7bc23, 2),
    'getzrange_inner_top_': (0x7bc2b, 11),
    'getzrange_inner_top_other_': (0x7bc38, 2),
    'getzrange_inner_bottom_': (0x7bc40, 11),
    'getzrange_inner_bottom_other_': (0x7bc4d, 2),
    'getzrange_y_cross_shift_': (0x7bc55, 7),
    'getzrange_y_cross_add_': (0x7bc5e, 4),
    'getzrange_y_cross_subtract_': (0x7bc64, 4),
    'getzrange_x_cross_shift_': (0x7bc68, 13),
    'getzrange_x_cross_subtract_': (0x7bc77, 4),
    'getzrange_x_cross_add_': (0x7bc7d, 4),
    'getzrange_inner_cross_compare_': (0x7bc81, 8),
    'getzrange_get_slope_': (0x7bc8b, 27),
    'getzrange_improve_ceiling_': (0x7bca6, 35),
    'getzrange_compare_floor_': (0x7bcc9, 13),
    'getzrange_improve_floor_': (0x7bcd8, 13),
    'getzrange_publish_floor_hit_': (0x7bce5, 7),
    'getzrange_next_wall_': (0x7bcec, 5),
    'getzrange_next_wall_address_': (0x7bcf1, 3),
    'getzrange_save_next_wall_': (0x7bcf4, 4),
    'getzrange_wall_limit_': (0x7bcf8, 8),
    'getzrange_next_sector_': (0x7bd06, 16),
    'getzrange_sector_limit_': (0x7bd16, 2),
})
LEAF_CODE_SLICES.update({
    'getzrange_ceiling_parallax_': ('range_neighbor_ceiling_parallax_', 1, 15, 25),
    'getzrange_ceiling_clearance_': ('below_neighbor_ceiling_', 10, 30, 32),
    'getzrange_floor_flags_': ('range_neighbor_floor_parallax_', 1, 5, 7),
    'getzrange_floor_parallax_': ('range_neighbor_ceiling_parallax_', 5, 15, 25),
    'getzrange_floor_clearance_': ('above_neighbor_floor_', 10, 23, 40),
    'getzrange_queue_begin_': ('start_range_queue_lookup_', 10, 26, 28),
    'getzrange_queue_match_': ('range_queue_has_neighbor_', 0, 10, 19),
    'getzrange_queue_previous_': ('previous_range_queue_entry_', 9, 13, 18),
    'getzrange_queue_active_': ('range_queue_lookup_active_', 9, 15, 23),
    'getzrange_queue_found_': ('range_queue_neighbor_found_', 9, 14, 16),
    'getzrange_queue_append_': ('append_range_neighbor_', 10, 50, 55),
    'getzrange_inner_left_': ('range_crosses_inner_left_', 10, 25, 49),
    'getzrange_inner_left_other_': ('range_other_x_reaches_edge_', 0, 2, 10),
    'getzrange_inner_right_': ('range_crosses_inner_right_', 10, 25, 33),
    'getzrange_inner_right_other_': ('range_other_x_reaches_edge_', 0, 2, 10),
    'getzrange_inner_top_': ('range_crosses_inner_top_', 9, 20, 43),
    'getzrange_inner_top_other_': ('range_crosses_inner_top_', 22, 24, 43),
    'getzrange_inner_bottom_': ('range_crosses_inner_bottom_', 9, 20, 28),
    'getzrange_inner_bottom_other_': ('range_crosses_inner_bottom_', 22, 24, 28),
    'getzrange_y_cross_shift_': ('expand_range_y_cross_', 9, 16, 30),
    'getzrange_y_cross_add_': ('expand_range_y_cross_', 18, 22, 30),
    'getzrange_y_cross_subtract_': ('expand_range_y_cross_', 24, 28, 30),
    'getzrange_x_cross_shift_': ('contract_range_x_cross_', 9, 22, 36),
    'getzrange_x_cross_subtract_': ('contract_range_x_cross_', 24, 28, 36),
    'getzrange_x_cross_add_': ('contract_range_x_cross_', 30, 34, 36),
    'getzrange_inner_cross_compare_': ('range_inner_edges_intersect_', 9, 17, 33),
    'getzrange_get_slope_': ('get_range_neighbor_slope_', 12, 39, 50),
    'getzrange_improve_ceiling_': ('improve_range_ceiling_', 10, 45, 54),
    'getzrange_compare_floor_': ('improve_range_floor_', 10, 23, 40),
    'getzrange_improve_floor_': ('improve_range_floor_', 25, 38, 40),
    'getzrange_publish_floor_hit_': ('improve_range_ceiling_', 38, 45, 54),
    'getzrange_next_wall_': ('advance_range_wall_index_', 9, 14, 23),
    'getzrange_next_wall_address_': ('advance_range_wall_address_', 0, 3, 4),
    'getzrange_save_next_wall_': ('advance_range_wall_index_', 14, 18, 23),
    'getzrange_wall_limit_': ('has_range_wall_', 9, 17, 22),
    'getzrange_next_sector_': ('advance_range_sector_', 10, 26, 31),
    'getzrange_sector_limit_': ('range_queue_has_neighbor_', 8, 10, 19),
})
LEAF_CONTEXT_SHA256.update({
    'range_neighbor_ceiling_parallax_': '5e26ab7dc99c930dd801bee0c47fa92e176ff934d507b71831bf0a8ed3bb2b76',
    'range_neighbor_floor_parallax_': 'd55931177db55c0e65b7e311e8204037e831f030743ffbe70de7aa8cb6761664',
    'below_neighbor_ceiling_': '9f229b80e606efd460f9cac3bee6fde4f256494ce231038e5ca087cfeb72cb3c',
    'above_neighbor_floor_': '4c44211e4b0f4bb7caad54a87665f749a575613923748067abb5b63ad8f6b10f',
    'start_range_queue_lookup_': 'dafbd36d2099085bfd7e94aa543234a56c85094e49ebc248da53525e75d3a653',
    'range_queue_has_neighbor_': '472209768e01512cdc4468f2373e269bcf3eebddef931ad80a08030df8ac5474',
    'previous_range_queue_entry_': '4576cd345785a2be58ef3d60e8041dbe2e043f7c545fe0a5b19f9907ed12ef31',
    'range_queue_lookup_active_': '52319ed2b55dd2b6cbc2c858d55ef2510a5b31ed54c7476ad200152ae2e7e966',
    'range_queue_neighbor_found_': '21c548d11d636a65487dab05cd4189d235cfc4c47e681e4da3f4f8ff4801d56b',
    'append_range_neighbor_': '29bf6b2a26bb93c22b6d227c1cb0e66f6f1eb24ee526bbfffef19f15f1db438f',
    'range_crosses_inner_left_': '88c47da9f45943492681ce4ea6ececbd16ba12256b987379115ef4b69c91623b',
    'range_crosses_inner_right_': '6ae9110dada8bb2ed382f01d72a71b59f2150b1f6dea201dab3c57acae24da2a',
    'range_crosses_inner_top_': '284d8c5abc547616340841538dd67b226e286c8813a39915715a91e3e6837643',
    'range_crosses_inner_bottom_': 'f66c9042d3b743792929873ddaecfe9d453fa21f80eafef846462e19826929e9',
    'expand_range_y_cross_': 'b7f290dbc54fe1d938e504b7288ad06f8f5bfb0508d47982e9192bdb5e15bed0',
    'contract_range_x_cross_': '20e7d701fea221e079b7306e3b4cfa6ec5615e81481e4226156e4a7153e85c27',
    'range_inner_edges_intersect_': '4d7df95062e48a5239f0100f2cc5ca767059eecdcf217299c83e2704bbd7106d',
    'get_range_neighbor_slope_': 'b5185804cb536574225fae08bd088e1369e9a92eaf0553d468c0d544c024a7a2',
    'improve_range_ceiling_': '212d0336465a5c32e161c59b151063083b889e3b3f0b1b98f15277912422e528',
    'improve_range_floor_': '09b7cbed03362fa9173fc8b20fd16c15fb04f9e514ce09c681bf257796a07e0b',
    'advance_range_wall_address_': '2e5105ce109197b49ae30d5d841b97e8f8d88b8e7ea2a61cf8789285479d587e',
    'advance_range_wall_index_': 'ccfe90962c924e0e346db1b4b22b8fe41275dd23baf759174fc8a3726cbeadf8',
    'has_range_wall_': 'c6faf330d94e340e5d04d8f9f8545d683067d3e5c1874d8ad42dee7061a822c4',
    'advance_range_sector_': '125b07a76b2cf1001cc14ab0910dbbb779c346ef7d1669cbf3259830481091ab',
    'range_other_x_reaches_edge_': '69113b92f8848be3a7943090517a2260bb93431cc9e5a8922e9fe42cf681dc00',
})
LEAF_CONTEXT_FIXUPS.update({
    'start_range_queue_lookup_': {13: ('_range_clip_count', False, 0)},
    'range_queue_has_neighbor_': {4: ('_range_clip_sectors', False, 0)},
    'append_range_neighbor_': {12: ('_range_clip_count', False, 0), 32: ('_range_clip_sectors', False, 0), 46: ('_range_clip_count', False, 0)},
    'get_range_neighbor_slope_': {35: ('getzsofslope_', True, 0)},
    'advance_range_sector_': {18: ('_range_clip_count', False, 0)},
})
getzrange_neighbor_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 117, 4, 9, False, [1, 2], [2, 1], 0, '_range_clip_count'],
        [1, 136, 4, 9, False, [1, 2], [2, 2], 0, '_range_clip_sectors'],
        [1, 220, 4, 9, False, [1, 2], [2, 1], 0, '_range_clip_count'],
        [1, 240, 4, 9, False, [1, 2], [2, 2], 0, '_range_clip_sectors'],
        [1, 254, 4, 9, False, [1, 2], [2, 1], 0, '_range_clip_count'],
        [1, 550, 4, 9, True, [1, 2], [2, 3], 0, 'getzsofslope_'],
        [1, 726, 4, 9, False, [1, 2], [2, 1], 0, '_range_clip_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'range_neighbor_ceiling_parallax_',
    'range_neighbor_floor_parallax_',
    'below_neighbor_ceiling_',
    'above_neighbor_floor_',
    'start_range_queue_lookup_',
    'range_queue_has_neighbor_',
    'previous_range_queue_entry_',
    'range_queue_lookup_active_',
    'range_queue_neighbor_found_',
    'append_range_neighbor_',
    'range_crosses_inner_left_',
    'range_crosses_inner_right_',
    'range_crosses_inner_top_',
    'range_crosses_inner_bottom_',
    'expand_range_y_cross_',
    'contract_range_x_cross_',
    'range_inner_edges_intersect_',
    'get_range_neighbor_slope_',
    'improve_range_ceiling_',
    'improve_range_floor_',
    'advance_range_wall_address_',
    'advance_range_wall_index_',
    'has_range_wall_',
    'advance_range_sector_',
    'range_other_x_reaches_edge_',
), getzrange_neighbor_records))
LEAVES.update({
    'getzrange_sprite_begin_sectors_': (0x7bd1e, 6),
    'getzrange_sprite_sector_head_': (0x7bd29, 16),
    'getzrange_sprite_sprite_stride_': (0x7bd3e, 3),
    'getzrange_sprite_sprite_address_': (0x7bd41, 6),
    'getzrange_sprite_clip_type_': (0x7bd47, 17),
    'getzrange_sprite_default_flags_': (0x7bd5a, 7),
    'getzrange_sprite_projectile_flags_': (0x7bd75, 12),
    'getzrange_sprite_alignment_': (0x7bd87, 32),
    'getzrange_sprite_face_alignment_': (0x7bdbe, 3),
    'getzrange_sprite_face_x_range_': (0x7bdc7, 32),
    'getzrange_sprite_face_x_sign_': (0x7bde7, 6),
    'getzrange_sprite_face_x_abs_': (0x7bdef, 2),
    'getzrange_sprite_face_x_compare_': (0x7bdf1, 2),
    'getzrange_sprite_face_y_delta_': (0x7bdf9, 8),
    'getzrange_sprite_face_y_sign_': (0x7be01, 2),
    'getzrange_sprite_face_y_abs_': (0x7be05, 2),
    'getzrange_sprite_face_y_compare_': (0x7be07, 2),
    'getzrange_sprite_height_': (0x7be0f, 44),
    'getzrange_sprite_centering_': (0x7be3d, 8),
    'getzrange_sprite_vertical_offset_gate_': (0x7be45, 14),
    'getzrange_sprite_vertical_offset_': (0x7be55, 38),
    'getzrange_sprite_bounds_': (0x7be7b, 24),
})
LEAF_CODE_SLICES.update({
    'getzrange_sprite_begin_sectors_': ('begin_range_sprite_sectors_', 10, 16, 25),
    'getzrange_sprite_sector_head_': ('first_range_sector_sprite_', 0, 16, 17),
    'getzrange_sprite_sprite_stride_': ('range_sprite_offset_', 0, 3, 4),
    'getzrange_sprite_sprite_address_': ('range_sprite_address_', 0, 6, 7),
    'getzrange_sprite_clip_type_': ('range_sprite_clip_is_default_', 10, 27, 44),
    'getzrange_sprite_default_flags_': ('range_default_sprite_is_blocking_', 0, 7, 16),
    'getzrange_sprite_projectile_flags_': ('range_projectile_sprite_is_blocking_', 9, 21, 37),
    'getzrange_sprite_alignment_': ('read_range_sprite_alignment_', 12, 44, 63),
    'getzrange_sprite_face_alignment_': ('range_sprite_is_face_aligned_', 0, 3, 8),
    'getzrange_sprite_face_x_range_': ('range_face_sprite_x_inside_', 11, 43, 77),
    'getzrange_sprite_face_x_sign_': ('range_face_sprite_x_inside_', 45, 51, 77),
    'getzrange_sprite_face_x_abs_': ('range_face_sprite_x_inside_', 53, 55, 77),
    'getzrange_sprite_face_x_compare_': ('range_face_delta_inside_', 0, 2, 10),
    'getzrange_sprite_face_y_delta_': ('range_face_sprite_y_inside_', 10, 18, 47),
    'getzrange_sprite_face_y_sign_': ('range_face_sprite_y_inside_', 20, 22, 47),
    'getzrange_sprite_face_y_abs_': ('range_face_sprite_y_inside_', 24, 26, 47),
    'getzrange_sprite_face_y_compare_': ('range_face_delta_inside_', 0, 2, 10),
    'getzrange_sprite_height_': ('prepare_range_sprite_height_', 10, 54, 62),
    'getzrange_sprite_centering_': ('center_range_sprite_height_', 9, 17, 22),
    'getzrange_sprite_vertical_offset_gate_': ('range_tile_has_vertical_offset_', 0, 14, 19),
    'getzrange_sprite_vertical_offset_': ('apply_range_tile_vertical_offset_', 10, 48, 53),
    'getzrange_sprite_bounds_': ('publish_range_sprite_bounds_', 10, 34, 39),
})
LEAF_CONTEXT_SHA256.update({
    'begin_range_sprite_sectors_': '1d6ba6b31c1a2afa39908303ac824e159ef26d1bb2b289e471ee5e655dec8ed7',
    'first_range_sector_sprite_': '79b35584291cfc772cb393b40bacf551340bb7b4af7d88cc298c8fa58337f6fa',
    'range_sprite_offset_': 'b5ea353bde6be7c15c0c334f783e4d79d136d9ea0a9d46944b8e4ea6d49bf204',
    'range_sprite_address_': 'a4f82e626339e74a24e64dca6c679823ae317f405fc17750382342a1f48aa2db',
    'range_sprite_clip_is_default_': '2f06d53848ced8f9dfe71817b8b0ed3bc5c275136b3fb9cbc1ce0b5a1c1cfddc',
    'range_default_sprite_is_blocking_': '1aa0c1deb550407bfd2dab83aecc2192a87b7526878fc8631b14c180c149178a',
    'range_projectile_sprite_is_blocking_': '763a47f194d5ff790ccd14a84d955442610b6dfe942bec9dba6513187304a81c',
    'read_range_sprite_alignment_': '01b412e919d5b80a8cedfbcb4db268d9509c46a1389f0362f1863b88cfcba31c',
    'range_sprite_is_face_aligned_': '68e7b5f027c1e8c48735c4594b3c4ec498d8accd4b1f84489bd80590f7f5bce3',
    'range_face_sprite_x_inside_': '305ccdc71fa3c96f7bc5fe175ab2596e6553abf4f586012808d83d1b495620db',
    'range_face_sprite_y_inside_': '6e9a83e344a6ba42e5947f85fc293b0206fa624094f355e40c269f1e25cf8a08',
    'prepare_range_sprite_height_': 'f6b73b34d94e7eeeb096aa4a4c9eefe16c1ea3b4bfb63d40a88d7c3ea031d3be',
    'center_range_sprite_height_': '1f4b870b1a197c3d2c2b142b21e4d4f002fb152d836da485dd49d9c0eba85ec0',
    'range_tile_has_vertical_offset_': '14cc6c7d965ac98aaf02878200d2da7917fad30a416d4f429158cf00a14a4b9b',
    'apply_range_tile_vertical_offset_': '0c899e29d783c07b68ad5a84f6229c4793817672b3ab94170d7510d7dfb31c46',
    'publish_range_sprite_bounds_': '501be352f94e5575cdd5a5e610327e5a0fbce7d5264e3a9fcf0e9153ce068820',
    'range_face_delta_inside_': '704ba862b5e2b31bff8760d60998039abca723281c8e2cbf284fea98526858f3',
})
LEAF_CONTEXT_FIXUPS.update({
    'first_range_sector_sprite_': {4: ('_range_clip_sectors', False, 0), 12: ('_sector_sprite_head', False, 0)},
    'range_sprite_address_': {2: ('_range_sprites', False, 0)},
    'prepare_range_sprite_height_': {25: ('_range_tile_height', False, 0)},
    'range_tile_has_vertical_offset_': {9: ('_range_tile_animation', False, 2)},
    'apply_range_tile_vertical_offset_': {12: ('_range_tile_animation', False, 0)},
})
getzrange_face_sprite_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 29, 4, 9, False, [1, 2], [2, 1], 0, '_range_clip_sectors'],
        [1, 37, 4, 9, False, [1, 2], [2, 2], 0, '_sector_sprite_head'],
        [1, 48, 4, 9, False, [1, 2], [2, 3], 0, '_range_sprites'],
        [1, 370, 4, 9, False, [1, 2], [2, 4], 0, '_range_tile_height'],
        [1, 438, 4, 9, False, [1, 2], [2, 5], 0, '_range_tile_animation'],
        [1, 460, 4, 9, False, [1, 2], [2, 5], 0, '_range_tile_animation'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'begin_range_sprite_sectors_',
    'first_range_sector_sprite_',
    'range_sprite_offset_',
    'range_sprite_address_',
    'range_sprite_clip_is_default_',
    'range_default_sprite_is_blocking_',
    'range_projectile_sprite_is_blocking_',
    'read_range_sprite_alignment_',
    'range_sprite_is_face_aligned_',
    'range_face_sprite_x_inside_',
    'range_face_sprite_y_inside_',
    'prepare_range_sprite_height_',
    'center_range_sprite_height_',
    'range_tile_has_vertical_offset_',
    'apply_range_tile_vertical_offset_',
    'publish_range_sprite_bounds_',
    'range_face_delta_inside_',
), getzrange_face_sprite_records))
LEAVES.update({
    'getzrange_sprite_projectile_mode_': (507235, 12),
})
LEAF_CODE_SLICES.update({
    'getzrange_sprite_projectile_mode_': ('range_uses_projectile_clip_', 9, 21, 23),
})


DATA_OFFSETS.update({'_range_sine': 0x2300a0, '_range_tile_width': 0x1f2020})
FUNCTION_ADDRESSES['clipinsideboxline_'] = 0x4c1b2
LEAVES.update({
    'getzrange_sprite_wall_offset_': (0x7be98, 46),
    'getzrange_sprite_wall_axes_': (0x7bec6, 107),
    'getzrange_sprite_wall_start_x_': (0x7bf37, 14),
    'getzrange_sprite_wall_finish_x_': (0x7bf4b, 8),
    'getzrange_sprite_wall_start_y_': (0x7bf59, 12),
    'getzrange_sprite_wall_segment_pushes_': (0x7bf6b, 13),
    'getzrange_sprite_wall_segment_first_x_': (0x7bf78, 4),
    'getzrange_sprite_wall_segment_last_x_': (0x7bf7c, 1),
    'getzrange_sprite_wall_segment_call_': (0x7bf7d, 15),
    'getzrange_sprite_wall_vertical_offset_': (0x7bfd8, 38),
    'getzrange_sprite_wall_publish_bounds_': (0x7bffe, 25),
})
LEAF_CODE_SLICES.update({
    'getzrange_sprite_wall_offset_': ('range_wall_sprite_x_offset_', 10, 56, 65),
    'getzrange_sprite_wall_axes_': ('range_wall_sprite_axes_', 12, 119, 130),
    'getzrange_sprite_wall_start_x_': ('start_range_wall_sprite_x_', 11, 25, 35),
    'getzrange_sprite_wall_finish_x_': ('finish_range_wall_sprite_x_', 11, 19, 21),
    'getzrange_sprite_wall_start_y_': ('start_range_wall_sprite_y_', 11, 23, 33),
    'getzrange_sprite_wall_segment_pushes_': ('check_range_wall_sprite_segment_', 12, 25, 64),
    'getzrange_sprite_wall_segment_first_x_': ('first_sprite_x_after_pushes_', 9, 13, 21),
    'getzrange_sprite_wall_segment_last_x_': ('check_range_wall_sprite_segment_', 25, 26, 64),
    'getzrange_sprite_wall_segment_call_': ('check_range_wall_sprite_segment_', 30, 45, 64),
    'getzrange_sprite_wall_vertical_offset_': ('apply_range_wall_sprite_offset_', 10, 48, 53),
    'getzrange_sprite_wall_publish_bounds_': ('publish_range_wall_sprite_bounds_', 10, 35, 44),
})
LEAF_CONTEXT_SHA256.update({
    'range_wall_sprite_x_offset_': 'f03cebebfc15e7ee7aadd3577e0a3126a36d68487b3054a2eba127834b18f359',
    'range_wall_sprite_axes_': 'a02f6b3c9267c352870af5e64a73b86f69539028a5d74a75b5277ec127cf5abe',
    'start_range_wall_sprite_x_': 'df4c0f7a37d70355512050c03f0533cee4618ee12910d11678d4badcbdd5dcfd',
    'finish_range_wall_sprite_x_': 'a40e6e4e7c4e6d86268a103d0a3812ca9987b516ea8fb337b2c3d302fc74695c',
    'start_range_wall_sprite_y_': '0ef0e6b9a99bbb1b1f123a2849cdc9562e1339b14d9680555391212a5aa9afaa',
    'check_range_wall_sprite_segment_': 'b01775be7f4350c736fbaedd7b2bed46f8f7bb481e71c4a1f1931c8ff79820f6',
    'apply_range_wall_sprite_offset_': '3c3ae99a5dd34e0084e63fee13aec0f8a2ec8f3e4aa39eb9cea1ec473c133f52',
    'publish_range_wall_sprite_bounds_': '00d499e855fc284b41f325759b61754f06661928d0967dbca7b499063c116c59',
    'first_sprite_x_after_pushes_': '1326e4b0f473ebfeda4886442c9b162bb20172a7f5d1ad775d79d0fd55a5e3b3',
})
LEAF_CONTEXT_FIXUPS.update({
    'range_wall_sprite_x_offset_': {17: ('_range_tile_animation', False, 0)},
    'range_wall_sprite_axes_': {47: ('_range_sine', False, 0), 82: ('_range_sine', False, 0), 93: ('_range_tile_width', False, 0)},
    'check_range_wall_sprite_segment_': {39: ('clipinsideboxline_', True, 0)},
    'apply_range_wall_sprite_offset_': {12: ('_range_tile_animation', False, 0)},
})
getzrange_wall_sprite_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 17, 4, 9, False, [1, 2], [2, 1], 0, '_range_tile_animation'],
        [1, 112, 4, 9, False, [1, 2], [2, 2], 0, '_range_sine'],
        [1, 147, 4, 9, False, [1, 2], [2, 2], 0, '_range_sine'],
        [1, 158, 4, 9, False, [1, 2], [2, 3], 0, '_range_tile_width'],
        [1, 323, 4, 9, True, [1, 2], [2, 4], 0, 'clipinsideboxline_'],
        [1, 360, 4, 9, False, [1, 2], [2, 1], 0, '_range_tile_animation'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'range_wall_sprite_x_offset_',
    'range_wall_sprite_axes_',
    'start_range_wall_sprite_x_',
    'finish_range_wall_sprite_x_',
    'start_range_wall_sprite_y_',
    'check_range_wall_sprite_segment_',
    'apply_range_wall_sprite_offset_',
    'publish_range_wall_sprite_bounds_',
    'first_sprite_x_after_pushes_',
), getzrange_wall_sprite_records))
LEAVES.update({
    'getzrange_sprite_floor_plane_': (0x7c01c, 22),
    'getzrange_sprite_floor_side_': (0x7c034, 41),
    'getzrange_sprite_floor_offsets_': (0x7c063, 69),
    'getzrange_sprite_floor_x_flip_': (0x7c0a8, 16),
    'getzrange_sprite_floor_y_flip_': (0x7c0b8, 16),
    'getzrange_sprite_floor_axes_': (0x7c0c8, 48),
    'getzrange_sprite_floor_dimensions_': (0x7c0f8, 33),
    'getzrange_sprite_floor_corner_basis_': (0x7c119, 54),
})
LEAF_CODE_SLICES.update({
    'getzrange_sprite_floor_plane_': ('range_floor_sprite_one_sided_', 9, 31, 47),
    'getzrange_sprite_floor_side_': ('range_blocks_floor_sprite_side_', 10, 51, 68),
    'getzrange_sprite_floor_offsets_': ('range_floor_sprite_offsets_', 12, 81, 92),
    'getzrange_sprite_floor_x_flip_': ('flip_range_floor_sprite_x_', 10, 26, 35),
    'getzrange_sprite_floor_y_flip_': ('flip_range_floor_sprite_y_', 11, 27, 37),
    'getzrange_sprite_floor_axes_': ('range_floor_sprite_axes_', 10, 58, 60),
    'getzrange_sprite_floor_dimensions_': ('range_floor_sprite_dimensions_', 11, 44, 54),
    'getzrange_sprite_floor_corner_basis_': ('range_floor_sprite_first_corner_', 12, 66, 71),
})
LEAF_CONTEXT_SHA256.update({
    'range_floor_sprite_one_sided_': 'e6f5499093d435d2b0bfa0245dc9bb380fcac70fb085ac02591ba30da8d2e671',
    'range_blocks_floor_sprite_side_': '2ecb286c516bf73e550863bfbfbe8310173929b3f3727378a7333c6d68518342',
    'range_floor_sprite_offsets_': '2e98e3784747226c6369c65eb08d37099cb47f4fea42d4705a7ad2d4da7174a9',
    'flip_range_floor_sprite_x_': '9c977ad675008dc374f6125529e675fd7095be63776cfcf66577b3f101a6e2b1',
    'flip_range_floor_sprite_y_': 'bf7a1b83a7a69b9c76e8d5a7bd4746de29e38e55d65c243f1775d2b6672f35a0',
    'range_floor_sprite_axes_': '86f56038ac81241b35db98acc2d967ea5fcc42b30b82f2295cc55d775d1f932a',
    'range_floor_sprite_dimensions_': '8835fabfcbf061c6d63958cf9297239fb830498861ad4d739b04107586d24afe',
    'range_floor_sprite_first_corner_': '69cef9f372a5a1f3604f128fd945f85d9161d8b0c843039456880282bf85d275',
})
LEAF_CONTEXT_FIXUPS.update({
    'range_floor_sprite_offsets_': {19: ('_range_tile_animation', False, 0), 29: ('_range_tile_animation', False, 0)},
    'range_floor_sprite_axes_': {34: ('_range_sine', False, 0), 50: ('_range_sine', False, 0)},
    'range_floor_sprite_dimensions_': {15: ('_range_tile_width', False, 0), 23: ('_range_tile_height', False, 0)},
})
getzrange_floor_sprite_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 134, 4, 9, False, [1, 2], [2, 1], 0, '_range_tile_animation'],
        [1, 144, 4, 9, False, [1, 2], [2, 1], 0, '_range_tile_animation'],
        [1, 313, 4, 9, False, [1, 2], [2, 2], 0, '_range_sine'],
        [1, 329, 4, 9, False, [1, 2], [2, 2], 0, '_range_sine'],
        [1, 354, 4, 9, False, [1, 2], [2, 3], 0, '_range_tile_width'],
        [1, 362, 4, 9, False, [1, 2], [2, 4], 0, '_range_tile_height'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'range_floor_sprite_one_sided_',
    'range_blocks_floor_sprite_side_',
    'range_floor_sprite_offsets_',
    'flip_range_floor_sprite_x_',
    'flip_range_floor_sprite_y_',
    'range_floor_sprite_axes_',
    'range_floor_sprite_dimensions_',
    'range_floor_sprite_first_corner_',
), getzrange_floor_sprite_records))
LEAVES.update({
    'getzrange_sprite_wall_height_': (507794, 44),
    'getzrange_sprite_wall_centering_': (507840, 8),
    'getzrange_sprite_wall_offset_gate_': (507848, 14),
})
LEAF_CODE_SLICES.update({
    'getzrange_sprite_wall_height_': ('prepare_range_sprite_height_', 10, 54, 62),
    'getzrange_sprite_wall_centering_': ('center_range_sprite_height_', 9, 17, 22),
    'getzrange_sprite_wall_offset_gate_': ('range_tile_has_vertical_offset_', 0, 14, 19),
})


DATA_OFFSETS.update({'_range_next_sector_sprite': 0x1f9ca0, '_range_clip_sector_count': 0x28912e})
LEAVES.update({
    'getzrange_finish_floor_corner_x_56b5e_': (0x7c15e, 34),
    'getzrange_finish_floor_corner_y_56b8f_': (0x7c18f, 31),
    'getzrange_project_floor_sprite_width_y_56bb4_': (0x7c1b4, 6),
    'getzrange_scale_floor_sprite_height_56bc0_': (0x7c1c0, 24),
    'getzrange_finish_floor_side_x_56bde_': (0x7c1de, 37),
    'getzrange_finish_floor_side_y_56c09_': (0x7c209, 26),
    'getzrange_prepare_floor_margin_x_56c23_': (0x7c223, 41),
    'getzrange_prepare_floor_margin_y_56c52_': (0x7c252, 27),
    'getzrange_floor_load_corner0_x_56c6d_': (0x7c26d, 4),
    'getzrange_expand_floor_corners_01_56c77_': (0x7c277, 12),
    'getzrange_floor_add_margin_x_56c83_': (0x7c283, 2),
    'getzrange_expand_floor_corners_01_56c85_': (0x7c285, 12),
    'getzrange_floor_load_corner3_x_56c91_': (0x7c291, 4),
    'getzrange_expand_floor_corners_23_56c95_': (0x7c295, 4),
    'getzrange_floor_add_margin_y_56c99_': (0x7c299, 2),
    'getzrange_expand_floor_corners_23_56c9b_': (0x7c29b, 10),
    'getzrange_floor_load_corner3_y_56ca5_': (0x7c2a5, 4),
    'getzrange_floor_edge01_crosses_axis_56ca9_': (0x7c2a9, 2),
    'getzrange_floor_sub_margin_x_56cab_': (0x7c2ab, 2),
    'getzrange_floor_edge01_crosses_axis_56cad_': (0x7c2ad, 6),
    'getzrange_floor_edge01_crosses_axis_56cb3_': (0x7c2b3, 2),
    'getzrange_floor_edge01_changes_quadrant_56cb7_': (0x7c2b7, 8),
    'getzrange_test_floor_edge01_56cc1_': (0x7c2c1, 42),
    'getzrange_floor_edge01_on_positive_side_56ced_': (0x7c2ed, 5),
    'getzrange_toggle_floor_sprite_overlap_56cf4_': (0x7c2f4, 8),
    'getzrange_floor_edge12_crosses_axis_56cfc_': (0x7c2fc, 6),
    'getzrange_floor_edge12_crosses_axis_56d02_': (0x7c302, 2),
    'getzrange_floor_edge12_changes_quadrant_56d06_': (0x7c306, 4),
    'getzrange_floor_edge12_changes_quadrant_56d0a_': (0x7c30a, 4),
    'getzrange_test_floor_edge12_56d10_': (0x7c310, 11),
    'getzrange_test_floor_edge12_56d1b_': (0x7c31b, 3),
    'getzrange_test_floor_edge12_56d1e_': (0x7c31e, 21),
    'getzrange_floor_edge12_on_positive_side_56d35_': (0x7c335, 2),
    'getzrange_toggle_floor_sprite_overlap_56d39_': (0x7c339, 8),
    'getzrange_floor_edge23_crosses_axis_56d41_': (0x7c341, 12),
    'getzrange_floor_edge23_changes_quadrant_56d4f_': (0x7c34f, 12),
    'getzrange_test_floor_edge23_56d5d_': (0x7c35d, 4),
    'getzrange_test_floor_edge23_56d61_': (0x7c361, 3),
    'getzrange_test_floor_edge23_56d64_': (0x7c364, 39),
    'getzrange_floor_edge23_on_positive_side_56d8d_': (0x7c38d, 5),
    'getzrange_toggle_floor_sprite_overlap_56d94_': (0x7c394, 8),
    'getzrange_floor_edge30_crosses_axis_56d9c_': (0x7c39c, 6),
    'getzrange_floor_edge30_crosses_axis_56da2_': (0x7c3a2, 2),
    'getzrange_floor_edge30_changes_quadrant_56da6_': (0x7c3a6, 8),
    'getzrange_floor_edge30_changes_quadrant_56dae_': (0x7c3ae, 4),
    'getzrange_test_floor_edge30_56db4_': (0x7c3b4, 4),
    'getzrange_test_floor_edge30_56db8_': (0x7c3b8, 3),
    'getzrange_test_floor_edge30_56dbb_': (0x7c3bb, 21),
    'getzrange_test_floor_edge30_56dd0_': (0x7c3d0, 18),
    'getzrange_floor_edge30_on_positive_side_56de4_': (0x7c3e4, 5),
    'getzrange_toggle_floor_sprite_overlap_56deb_': (0x7c3eb, 8),
})
LEAF_CODE_SLICES.update({
    'getzrange_finish_floor_corner_x_56b5e_': ('finish_floor_corner_x_', 12, 46, 57),
    'getzrange_finish_floor_corner_y_56b8f_': ('finish_floor_corner_y_', 11, 42, 52),
    'getzrange_project_floor_sprite_width_y_56bb4_': ('project_floor_sprite_width_y_', 10, 16, 21),
    'getzrange_scale_floor_sprite_height_56bc0_': ('scale_floor_sprite_height_', 11, 35, 45),
    'getzrange_finish_floor_side_x_56bde_': ('finish_floor_side_x_', 9, 46, 51),
    'getzrange_finish_floor_side_y_56c09_': ('finish_floor_side_y_', 9, 35, 40),
    'getzrange_prepare_floor_margin_x_56c23_': ('prepare_floor_margin_x_', 9, 50, 55),
    'getzrange_prepare_floor_margin_y_56c52_': ('prepare_floor_margin_y_', 9, 36, 41),
    'getzrange_floor_load_corner0_x_56c6d_': ('floor_load_corner0_x_', 9, 13, 18),
    'getzrange_expand_floor_corners_01_56c77_': ('expand_floor_corners_01_', 13, 25, 49),
    'getzrange_floor_add_margin_x_56c83_': ('floor_add_margin_x_', 0, 2, 3),
    'getzrange_expand_floor_corners_01_56c85_': ('expand_floor_corners_01_', 25, 37, 49),
    'getzrange_floor_load_corner3_x_56c91_': ('floor_load_corner3_x_', 9, 13, 18),
    'getzrange_expand_floor_corners_23_56c95_': ('expand_floor_corners_23_', 9, 13, 28),
    'getzrange_floor_add_margin_y_56c99_': ('floor_add_margin_y_', 0, 2, 3),
    'getzrange_expand_floor_corners_23_56c9b_': ('expand_floor_corners_23_', 13, 23, 28),
    'getzrange_floor_load_corner3_y_56ca5_': ('floor_load_corner3_y_', 9, 13, 18),
    'getzrange_floor_edge01_crosses_axis_56ca9_': ('floor_edge01_crosses_axis_', 9, 11, 19),
    'getzrange_floor_sub_margin_x_56cab_': ('floor_sub_margin_x_', 0, 2, 3),
    'getzrange_floor_edge01_crosses_axis_56cad_': ('floor_edge01_crosses_axis_', 11, 17, 19),
    'getzrange_floor_edge01_crosses_axis_56cb3_': ('floor_edge01_changes_quadrant_', 15, 17, 22),
    'getzrange_floor_edge01_changes_quadrant_56cb7_': ('floor_edge01_changes_quadrant_', 9, 17, 22),
    'getzrange_test_floor_edge01_56cc1_': ('test_floor_edge01_', 10, 52, 61),
    'getzrange_floor_edge01_on_positive_side_56ced_': ('floor_edge01_on_positive_side_', 9, 14, 30),
    'getzrange_toggle_floor_sprite_overlap_56cf4_': ('toggle_floor_sprite_overlap_', 9, 17, 19),
    'getzrange_floor_edge12_crosses_axis_56cfc_': ('floor_edge12_crosses_axis_', 9, 15, 20),
    'getzrange_floor_edge12_crosses_axis_56d02_': ('floor_edge01_changes_quadrant_', 15, 17, 22),
    'getzrange_floor_edge12_changes_quadrant_56d06_': ('floor_edge12_changes_quadrant_', 9, 13, 18),
    'getzrange_floor_edge12_changes_quadrant_56d0a_': ('floor_edge01_changes_quadrant_', 13, 17, 22),
    'getzrange_test_floor_edge12_56d10_': ('test_floor_edge12_', 11, 22, 60),
    'getzrange_test_floor_edge12_56d1b_': ('test_floor_edge01_', 14, 17, 61),
    'getzrange_test_floor_edge12_56d1e_': ('test_floor_edge12_', 29, 50, 60),
    'getzrange_floor_edge12_on_positive_side_56d35_': ('floor_edge12_on_positive_side_', 0, 2, 11),
    'getzrange_toggle_floor_sprite_overlap_56d39_': ('toggle_floor_sprite_overlap_', 9, 17, 19),
    'getzrange_floor_edge23_crosses_axis_56d41_': ('floor_edge23_crosses_axis_', 10, 22, 39),
    'getzrange_floor_edge23_changes_quadrant_56d4f_': ('floor_edge23_changes_quadrant_', 10, 22, 39),
    'getzrange_test_floor_edge23_56d5d_': ('test_floor_edge23_', 10, 14, 65),
    'getzrange_test_floor_edge23_56d61_': ('test_floor_edge01_', 14, 17, 61),
    'getzrange_test_floor_edge23_56d64_': ('test_floor_edge23_', 21, 60, 65),
    'getzrange_floor_edge23_on_positive_side_56d8d_': ('floor_edge23_on_positive_side_', 9, 14, 19),
    'getzrange_toggle_floor_sprite_overlap_56d94_': ('toggle_floor_sprite_overlap_', 9, 17, 19),
    'getzrange_floor_edge30_crosses_axis_56d9c_': ('floor_edge30_crosses_axis_', 9, 15, 20),
    'getzrange_floor_edge30_crosses_axis_56da2_': ('floor_edge01_changes_quadrant_', 15, 17, 22),
    'getzrange_floor_edge30_changes_quadrant_56da6_': ('floor_edge30_changes_quadrant_', 10, 18, 23),
    'getzrange_floor_edge30_changes_quadrant_56dae_': ('floor_edge01_changes_quadrant_', 13, 17, 22),
    'getzrange_test_floor_edge30_56db4_': ('test_floor_edge30_', 10, 14, 47),
    'getzrange_test_floor_edge30_56db8_': ('test_floor_edge01_', 19, 22, 61),
    'getzrange_test_floor_edge30_56dbb_': ('test_floor_edge30_', 21, 42, 47),
    'getzrange_test_floor_edge30_56dd0_': ('test_floor_edge01_', 34, 52, 61),
    'getzrange_floor_edge30_on_positive_side_56de4_': ('floor_edge30_on_positive_side_', 9, 14, 19),
    'getzrange_toggle_floor_sprite_overlap_56deb_': ('toggle_floor_sprite_overlap_', 9, 17, 19),
})
LEAF_CONTEXT_SHA256.update({
    'finish_floor_corner_x_': '08dda4c3b84bd183453244637de2054b117740d5f6fcdc2461982d627d7c2765',
    'finish_floor_corner_y_': 'b857daa4768d4c6295e4eaac4108a6d72a373201fdc957458ceb1c6a307140d9',
    'project_floor_sprite_width_y_': 'd31fb4af47bcfe55f0db0375e47024157191bf03312e7d6f746597dd8f17f7f0',
    'scale_floor_sprite_height_': 'a125dfa84c4370118d116942b24ccd9ad1a6332a397e10c4c3fa133e798a3c04',
    'finish_floor_side_x_': 'ac209a4da2998c13e5202826b9444beebda5e7fa5e9e435e89ef76d7650c6394',
    'finish_floor_side_y_': '20037ae21b3160e637862f81f4294f35277a993d0a24cea9922c3d3765336d45',
    'prepare_floor_margin_x_': '05194d083d4896e94ee6e2ae5fd2f0f8056f04f0bfd8ebb5aa0dd68f6e4c5f30',
    'prepare_floor_margin_y_': '86ae4db6d81f2be2420bcc5d923f588dffc4dbf1ce9cf5eefd8f1e7db83ac7ac',
    'floor_load_corner0_x_': '094feeb39e123acd19d4ae9ea79ae167f8dfc2618f2234aada14ea9c4e63f169',
    'floor_load_corner3_x_': '5cdddbe23ff9d7df9ca8ce9713d67bd41cb8fc5269a3ec932de734966ef3850d',
    'floor_load_corner3_y_': 'db4e186ecb4e03ffce75d632264cda2c5d5d86b96399995be4286c9382d8455a',
    'floor_add_margin_x_': '780c9c738163fac95fb50afe7bcb58c523b43db195c54ba4b1555ed275e6decc',
    'floor_add_margin_y_': 'b4b8983a37f0fdd285cebf25e4ba5d2cee1b87c2642de3710f03843e8e564a8a',
    'floor_sub_margin_x_': '8fee4d6eab7821a9d56d5f39769e81790d7f4e744ba20077bdaa4326dda199bf',
    'expand_floor_corners_01_': 'b41befd6502b203952338865c7927bbac39d573c30e7f43d332b49ffb850102c',
    'expand_floor_corners_23_': '0cd6d48ceb97d0731f98552910bf06368a5731b54e63c4dcf0b593980d6ca470',
    'floor_edge01_crosses_axis_': '95a085f4a1e7204e99944c2fd1f758963e1afbe89aa89f84c2d99474e859bca6',
    'floor_edge01_changes_quadrant_': '1a7241843af08bf01a8389938fedc18854b8883e9b5f048c3565ab2b8e84b3b7',
    'test_floor_edge01_': 'd254361ddceef409305e691f735afa55064dc0f3e0edcc36a1e004fc3c6c678f',
    'floor_edge01_on_positive_side_': '1bd0e195d559c4d15fd2f28731dffa8ee4f198715ef9de62777086d45753157a',
    'toggle_floor_sprite_overlap_': 'ab538f761c876aea2ea68b77c9c482b80be36223c42a47d1393348cfa2dcce09',
    'floor_edge12_crosses_axis_': '793da8239fb228f83945aa18c03f0fa1b5de7623a9f13508ba4e8b690d40021d',
    'floor_edge12_changes_quadrant_': 'ab071470ecfeddf2b078fa92168fbbfa3bcd34b6f6ccc46adc983037a317f704',
    'test_floor_edge12_': 'f1e649bf1e8aeee45636cc01c320fab99e3544f009c35a8bbf2c5bbd733c1d92',
    'floor_edge12_on_positive_side_': 'c1cc6529143410ba5018b38b55bae058215107eda8402f60ed0d89299c756804',
    'floor_edge23_crosses_axis_': '54cdc976a4cf284268027ff7a207a96571bb20277e4ae04c0804e9f428894748',
    'floor_edge23_changes_quadrant_': 'd27dffa49971ffa35141e5bad50376c665c05e50a9f0422663ac2c45fcda1a30',
    'test_floor_edge23_': '834b91eb27f78559ae72f5230faf925d7d571e65b15171bf22e6d51b09f75ea0',
    'floor_edge23_on_positive_side_': 'c1d53e698b85b5699b0df45e433b891949be64d2d7f9b3cd91ddb8c95883125c',
    'floor_edge30_crosses_axis_': '6f8c39ebd17d1c8baaf8a54b87ed0e2668839897dd095d810183eb829a6d3ace',
    'floor_edge30_changes_quadrant_': '0f9445568a64b958b63a46f61bb80c1a3c697dded88321bf946ff8af6694fd7e',
    'test_floor_edge30_': 'dcb8792ff86aee3f084ae37c2696a19b3778e350d12a7fa5440c9eed1e559ce8',
    'floor_edge30_on_positive_side_': '042438a9eaa1d91eb3211710c16032dcdae20860cbda2f8f65a2b4eb59bb3006',
})
LEAF_CONTEXT_FIXUPS.update({
    'prepare_floor_margin_x_': {41: ('_range_sine', False, 0)},
    'prepare_floor_margin_y_': {31: ('_range_sine', False, 0)},
})
getzrange_floor_quad_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 307, 4, 9, False, [1, 2], [2, 1], 0, '_range_sine'],
        [1, 352, 4, 9, False, [1, 2], [2, 1], 0, '_range_sine'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'finish_floor_corner_x_',
    'finish_floor_corner_y_',
    'project_floor_sprite_width_y_',
    'scale_floor_sprite_height_',
    'finish_floor_side_x_',
    'finish_floor_side_y_',
    'prepare_floor_margin_x_',
    'prepare_floor_margin_y_',
    'floor_load_corner0_x_',
    'floor_load_corner3_x_',
    'floor_load_corner3_y_',
    'floor_add_margin_x_',
    'floor_add_margin_y_',
    'floor_sub_margin_x_',
    'expand_floor_corners_01_',
    'expand_floor_corners_23_',
    'floor_edge01_crosses_axis_',
    'floor_edge01_changes_quadrant_',
    'test_floor_edge01_',
    'floor_edge01_on_positive_side_',
    'toggle_floor_sprite_overlap_',
    'floor_edge12_crosses_axis_',
    'floor_edge12_changes_quadrant_',
    'test_floor_edge12_',
    'floor_edge12_on_positive_side_',
    'floor_edge23_crosses_axis_',
    'floor_edge23_changes_quadrant_',
    'test_floor_edge23_',
    'floor_edge23_on_positive_side_',
    'floor_edge30_crosses_axis_',
    'floor_edge30_changes_quadrant_',
    'test_floor_edge30_',
    'floor_edge30_on_positive_side_',
), getzrange_floor_quad_records))
LEAVES.update({
    'getzrange_sprite_overlaps_56df3_': (0x7c3f3, 8),
    'getzrange_sprite_ceiling_z_56dfd_': (0x7c3fd, 7),
    'getzrange_sprite_below_ceiling_56e04_': (0x7c404, 2),
    'getzrange_sprite_tightens_ceiling_56e08_': (0x7c408, 9),
    'getzrange_sprite_accept_ceiling_56e13_': (0x7c413, 20),
    'getzrange_sprite_above_floor_56e27_': (0x7c427, 9),
    'getzrange_sprite_tightens_floor_56e32_': (0x7c432, 9),
    'getzrange_sprite_accept_floor_56e3d_': (0x7c43d, 13),
    'getzrange_sprite_accept_ceiling_56e4a_': (0x7c44a, 7),
    'getzrange_advance_sprite_56e51_': (0x7c451, 22),
    'getzrange_advance_sprite_sector_56e6d_': (0x7c46d, 17),
})
LEAF_CODE_SLICES.update({
    'getzrange_sprite_overlaps_56df3_': ('range_sprite_overlaps_', 9, 17, 33),
    'getzrange_sprite_ceiling_z_56dfd_': ('range_sprite_ceiling_z_', 10, 17, 26),
    'getzrange_sprite_below_ceiling_56e04_': ('range_sprite_below_ceiling_', 0, 2, 11),
    'getzrange_sprite_tightens_ceiling_56e08_': ('range_sprite_tightens_ceiling_', 10, 19, 36),
    'getzrange_sprite_accept_ceiling_56e13_': ('range_sprite_accept_ceiling_', 10, 30, 32),
    'getzrange_sprite_above_floor_56e27_': ('range_sprite_above_floor_', 10, 19, 36),
    'getzrange_sprite_tightens_floor_56e32_': ('range_sprite_tightens_floor_', 10, 19, 24),
    'getzrange_sprite_accept_floor_56e3d_': ('range_sprite_accept_floor_', 10, 23, 25),
    'getzrange_sprite_accept_ceiling_56e4a_': ('range_sprite_accept_ceiling_', 23, 30, 32),
    'getzrange_advance_sprite_56e51_': ('range_advance_sprite_', 9, 31, 39),
    'getzrange_advance_sprite_sector_56e6d_': ('range_advance_sprite_sector_', 10, 27, 32),
})
LEAF_CONTEXT_SHA256.update({
    'range_sprite_overlaps_': 'b42dd7a284f5409f88e737623066feaafcf0ef068c857dd0939fadb2f29384ea',
    'range_sprite_ceiling_z_': '524e6e83b42d80e28c7f6653c8dbcc8ffbe4c2f17b027aa128eb1148978defe0',
    'range_sprite_below_ceiling_': 'bb89da0182b6ca9603920f2186fb818adbf214108523ddd710f29a3c6d5d7781',
    'range_sprite_tightens_ceiling_': 'b64e06d6b9603c30c7685f1816d017a98c4067d0ab65deca7f10269a430c2fbf',
    'range_sprite_accept_ceiling_': 'f09b5e3bdc0157fd2f94257398479445f51dd0783faeec6fdfd96c4af66b4692',
    'range_sprite_above_floor_': 'f878bc8820e9ec5eaf3c8f1adbef58a8d7585c5aef14f06e28b8667042c66120',
    'range_sprite_tightens_floor_': '78f1055723141aa0ea0eee53b6e2b83d7a13fced783e0658f264e002bee04d68',
    'range_sprite_accept_floor_': '3c4dd938d01956721c5bc59cb0bf153e59c0b8d727fc8ca338bbe1f10772eb2d',
    'range_advance_sprite_': '683a20ac791302bbe4e5e166bb85ba7eee47897344ace90428c7264bf3aa31a0',
    'range_advance_sprite_sector_': 'f09ff6c1f5afb7ae9b693f3b70268d36623429c564a79cf724d2c9e65c377a6c',
})
LEAF_CONTEXT_FIXUPS.update({
    'range_advance_sprite_': {17: ('_range_next_sector_sprite', False, 0)},
    'range_advance_sprite_sector_': {21: ('_range_clip_sector_count', False, 0)},
})
getzrange_sprite_finish_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 240, 4, 9, False, [1, 2], [2, 1], 0, '_range_next_sector_sprite'],
        [1, 283, 4, 9, False, [1, 2], [2, 2], 0, '_range_clip_sector_count'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'range_sprite_overlaps_',
    'range_sprite_ceiling_z_',
    'range_sprite_below_ceiling_',
    'range_sprite_tightens_ceiling_',
    'range_sprite_accept_ceiling_',
    'range_sprite_above_floor_',
    'range_sprite_tightens_floor_',
    'range_sprite_accept_floor_',
    'range_advance_sprite_',
    'range_advance_sprite_sector_',
), getzrange_sprite_finish_records))


DATA_OFFSETS['_clip_trace_hits'] = 0x191748
FUNCTION_ADDRESSES.update({'getcliplines_': 0x52c88, 'raytrace_': 0x53cd5})
LEAVES.update({
    'clipmove_save_arguments_': (0x77f25, 24),
    'clipmove_initial_goal_': (0x77f43, 38),
    'clipmove_build_wall_mask_': (0x77f69, 7),
    'clipmove_build_lines_call_': (0x77f9e, 5),
    'clipmove_initialize_trace_state_': (0x77fa3, 13),
    'clipmove_trace_line_': (0x77fb0, 41),
})
LEAF_CODE_SLICES.update({
    'clipmove_save_arguments_': ('save_clipmove_arguments_', 5, 29, 45),
    'clipmove_initial_goal_': ('clipmove_goal_', 4, 42, 47),
    'clipmove_build_wall_mask_': ('clipmove_prepare_lines_', 10, 17, 75),
    'clipmove_build_lines_call_': ('clipmove_prepare_lines_', 63, 68, 75),
    'clipmove_initialize_trace_state_': ('clipmove_init_trace_', 4, 17, 22),
    'clipmove_trace_line_': ('clipmove_trace_step_', 6, 47, 57),
})
LEAF_CONTEXT_SHA256.update({
    'save_clipmove_arguments_': 'a35b5d331a205142fd5c0f153d983fcdd3cf5a8cbb918772572e4bef5115394b',
    'clipmove_goal_': '86c550792bbc5419e9a5c23ad6edb93152b109e8dcd245aa32ca55e47b5e783a',
    'clipmove_prepare_lines_': '7fa2db8302182ada97dc23a32f105860eab122bd627360a5480f767e3bd3c16b',
    'clipmove_init_trace_': 'c7d6c8cf28c215776c816053882aff7534ac9910376b992654299ec5dfec9813',
    'clipmove_trace_step_': '08231662054d7ba70f8ca489b6a1aa5129b3a3faf7dda8af4feb16e6bb423eea',
})
LEAF_CONTEXT_FIXUPS.update({
    'clipmove_prepare_lines_': {64: ('getcliplines_', True, 0)},
    'clipmove_trace_step_': {36: ('raytrace_', True, 0)},
})
clipmove_entry_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 156, 4, 9, True, [1, 2], [2, 1], 0, 'getcliplines_'],
        [1, 225, 4, 9, True, [1, 2], [2, 2], 0, 'raytrace_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'save_clipmove_arguments_',
    'clipmove_goal_',
    'clipmove_prepare_lines_',
    'clipmove_init_trace_',
    'clipmove_trace_step_',
), clipmove_entry_records))
LEAVES.update({
    'clipmove_sign_extend_line_': (0x77fdf, 1),
    'clipmove_end_x_': (0x77fe0, 7),
    'clipmove_line_endpoints_': (0x77fe7, 21),
    'clipmove_x_delta_': (0x77ffc, 2),
    'clipmove_length_squared_': (0x77ffe, 16),
    'clipmove_projection_dot_': (0x78010, 29),
    'clipmove_projection_dividend_parts_': (0x7802d, 8),
    'clipmove_x_projection_operands_': (0x78037, 4),
    'clipmove_projected_x_': (0x78041, 12),
    'clipmove_projected_y_': (0x78053, 9),
    'clipmove_movement_direction_': (0x7805c, 28),
    'clipmove_prior_clip_x_direction_': (0x7807a, 32),
    'clipmove_prior_y_start_': (0x7809a, 7),
    'clipmove_prior_direction_test_': (0x780a1, 25),
})
LEAF_CODE_SLICES.update({
    'clipmove_sign_extend_line_': ('sign_extend_clip_line_', 0, 1, 2),
    'clipmove_end_x_': ('clip_line_x_end_', 0, 7, 8),
    'clipmove_line_endpoints_': ('clip_line_endpoints_', 3, 24, 28),
    'clipmove_x_delta_': ('clip_line_x_delta_', 0, 2, 3),
    'clipmove_length_squared_': ('clip_line_length_squared_', 2, 18, 29),
    'clipmove_projection_dot_': ('dot_clip_target_displacement_', 5, 34, 40),
    'clipmove_projection_dividend_parts_': ('prepare_clip_projection_dividend_', 1, 9, 11),
    'clipmove_x_projection_operands_': ('setup_clip_x_projection_', 1, 5, 7),
    'clipmove_projected_x_': ('update_clip_x_projection_', 4, 16, 21),
    'clipmove_projected_y_': ('update_clip_y_projection_', 4, 13, 18),
    'clipmove_movement_direction_': ('clip_movement_direction_', 5, 33, 35),
    'clipmove_prior_clip_x_direction_': ('prior_clip_direction_prefix_', 5, 37, 43),
    'clipmove_prior_y_start_': ('prior_clip_y_start_', 0, 7, 8),
    'clipmove_prior_direction_test_': ('prior_clip_direction_conflicts_', 5, 30, 40),
})
LEAF_CONTEXT_SHA256.update({
    'sign_extend_clip_line_': '2e1de1c225c33e424eaa39eef551d8cfafc77487cae0597511055b9ab4f65410',
    'clip_line_x_end_': '3da6b8850295476f978ef50215aff21a6df73c91a5464c046d3f77177cf11b71',
    'clip_line_endpoints_': 'cc67e34981546018edd32d69905bee209d0b2d526a4fefd0f9f7eb532dd390ab',
    'clip_line_x_delta_': '8fee4d6eab7821a9d56d5f39769e81790d7f4e744ba20077bdaa4326dda199bf',
    'clip_line_length_squared_': '33a1f1ed570276820b7513ee439c454790dae98c42448a3be331b905a1209e82',
    'dot_clip_target_displacement_': '0b65baad2ed14c3525d982964da10c552406ab4feee2bfcb75e351b1c78069d4',
    'prepare_clip_projection_dividend_': '95779f5e3b6516892e7c992b9106cc1b65a47cf3386394d04e45cb6ad770ca1c',
    'setup_clip_x_projection_': 'ebb2eff149f4d98fe72f118a90587c53d5a9249d3802b3a6eb5225726202692d',
    'update_clip_x_projection_': '2ef9a56f6f0eca9b1f85cf5ea722a362e2a6738dd2eb8ef9ac1c0580061c2d17',
    'update_clip_y_projection_': 'e5453a33e81b6f7ef2b05de9d701a6f78931fd443b09445f1b89d538e435ddca',
    'clip_movement_direction_': 'add6b42bee1e0f15872c7c4e443e685325f3f431b2e6041286dd7522bc7be143',
    'prior_clip_y_start_': '3da6b8850295476f978ef50215aff21a6df73c91a5464c046d3f77177cf11b71',
    'prior_clip_direction_prefix_': '5e9b515a736e17061a457a6aef327f549758cd3f3cc49a35d6be4561b65cafa4',
    'prior_clip_direction_conflicts_': '8b50f57dfbd4126fc9c3ef9bf61878ad2d2409b3e35810c3c63a8018d1d9a0cc',
})
LEAF_CONTEXT_FIXUPS.update({
    'clip_line_x_end_': {3: ('_clipx2', False, 0)},
    'clip_line_endpoints_': {6: ('_clipx1', False, 0), 13: ('_clipy2', False, 0), 20: ('_clipy1', False, 0)},
    'prior_clip_y_start_': {3: ('_clipy1', False, 0)},
    'prior_clip_direction_prefix_': {9: ('_clip_trace_hits', False, 0), 16: ('_clipx2', False, 0), 23: ('_clipx1', False, 0)},
    'prior_clip_direction_conflicts_': {8: ('_clipy2', False, 0)},
})
clipmove_projection_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 5, 4, 9, False, [1, 2], [2, 1], 0, '_clipx2'],
        [1, 16, 4, 9, False, [1, 2], [2, 2], 0, '_clipx1'],
        [1, 23, 4, 9, False, [1, 2], [2, 3], 0, '_clipy2'],
        [1, 30, 4, 9, False, [1, 2], [2, 4], 0, '_clipy1'],
        [1, 205, 4, 9, False, [1, 2], [2, 4], 0, '_clipy1'],
        [1, 219, 4, 9, False, [1, 2], [2, 5], 0, '_clip_trace_hits'],
        [1, 226, 4, 9, False, [1, 2], [2, 1], 0, '_clipx2'],
        [1, 233, 4, 9, False, [1, 2], [2, 2], 0, '_clipx1'],
        [1, 261, 4, 9, False, [1, 2], [2, 3], 0, '_clipy2'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'sign_extend_clip_line_',
    'clip_line_x_end_',
    'clip_line_endpoints_',
    'clip_line_x_delta_',
    'clip_line_length_squared_',
    'dot_clip_target_displacement_',
    'prepare_clip_projection_dividend_',
    'setup_clip_x_projection_',
    'update_clip_x_projection_',
    'update_clip_y_projection_',
    'clip_movement_direction_',
    'prior_clip_y_start_',
    'prior_clip_direction_prefix_',
    'prior_clip_direction_conflicts_',
), clipmove_projection_records))


DATA_OFFSETS.update({
    '_clipmove_sector_list': 0x195f50, '_clipmove_sector_count': 0x28912e,
    '_clipmove_ceiling_flags': 0x27c3ac, '_clipmove_floor_flags': 0x27c3ae,
    '_clipmove_ceiling_z': 0x27c3a4, '_clipmove_floor_z': 0x27c3a8,
})
FUNCTION_ADDRESSES.update({'keepaway_': 0x53c2e, 'inside_': 0x4c88f,
                           'getceilzofslope_': 0x5de70, 'getflorzofslope_': 0x5df75})
LEAVES.update({
    'clipmove_keep_goal_away_from_line_': (0x780c6, 20),
    'clipmove_goal_deltas_': (0x780da, 14),
    'clipmove_load_hit_y_': (0x780e8, 3),
    'clipmove_extend_goal_deltas_': (0x780eb, 20),
    'clipmove_store_first_hit_': (0x78101, 12),
    'clipmove_store_trace_': (0x7810d, 17),
    'clipmove_store_position_': (0x7811e, 32),
    'clipmove_trace_hit_sign_': (0x78140, 6),
    'clipmove_trace_budget_sign_': (0x78148, 3),
    'clipmove_candidate_cursor_zero_': (0x78151, 2),
    'clipmove_clip_list_inside_': (0x78155, 26),
    'clipmove_store_clip_list_sector_': (0x78171, 14),
    'clipmove_candidate_cursor_increment_': (0x78184, 1),
    'clipmove_candidate_cursor_compare_': (0x78185, 9),
    'clipmove_sector_search_defaults_': (0x78190, 21),
})
LEAF_CODE_SLICES.update({
    'clipmove_keep_goal_away_from_line_': ('keep_clip_goal_away_from_line_', 6, 26, 33),
    'clipmove_goal_deltas_': ('load_clip_goal_deltas_', 5, 19, 25),
    'clipmove_load_hit_y_': ('load_clip_hit_y_', 3, 6, 10),
    'clipmove_extend_goal_deltas_': ('extend_clip_goal_deltas_', 4, 24, 37),
    'clipmove_store_first_hit_': ('save_first_clip_hit_', 3, 15, 19),
    'clipmove_store_trace_': ('record_clip_trace_', 4, 21, 26),
    'clipmove_store_position_': ('update_clip_position_', 5, 37, 51),
    'clipmove_trace_hit_sign_': ('clip_trace_has_line_', 3, 9, 21),
    'clipmove_trace_budget_sign_': ('clip_trace_has_budget_', 0, 3, 12),
    'clipmove_candidate_cursor_zero_': ('start_clip_sector_lookup_', 1, 3, 5),
    'clipmove_clip_list_inside_': ('clip_list_sector_contains_position_', 6, 32, 47),
    'clipmove_store_clip_list_sector_': ('save_clip_list_sector_', 4, 18, 23),
    'clipmove_candidate_cursor_increment_': ('advance_clip_list_sector_', 1, 2, 4),
    'clipmove_candidate_cursor_compare_': ('clip_list_has_more_sectors_', 0, 9, 14),
    'clipmove_sector_search_defaults_': ('initialize_clip_sector_fallback_', 5, 26, 32),
})
LEAF_CONTEXT_SHA256.update({
    'keep_clip_goal_away_from_line_': '1ee73e822c81bf1c6742cb7425b8a8520b406ce499ae0c96504348d9d4419ee0',
    'load_clip_goal_deltas_': '1b03fcb5f8dda18fa980d1326aeaade1ffc91292f170869a9b85d1255f1f2b34',
    'load_clip_hit_y_': 'bd941d25843e51c897523f5016bd5e741cb7a9c157458222d2f3df3cddf52bf8',
    'extend_clip_goal_deltas_': '2186667f88234d127a801ab9c21a7671eefffc8cf17b3ac840eb1ef3d63de7de',
    'save_first_clip_hit_': '53d1b5335d393690e4ce6588857777ecdb3888b8b9a6461b66191b4bc68cc3e6',
    'record_clip_trace_': 'abf256462ef468c42625a962cbfe9dfcdfdf50d294a7ef4341cc4b83a015197a',
    'update_clip_position_': 'b822861dc21197a22bae828c349f19c1c4b24ca9cc1f560dc056e146370bf2af',
    'clip_trace_has_line_': '7918f3b324f81f353e5e914dde6c7b5f94d45a59797f2cdff09e71aa026f0bfb',
    'clip_trace_has_budget_': '6286246c5c59cdeaa2f884fc7e869feb8fcc8f44a8397f4a67b986862268db80',
    'start_clip_sector_lookup_': '4fd04d0d4f6c1d1313705db1a7127a7d8c83264782580f3396d17208458cc578',
    'clip_list_sector_contains_position_': '30c28734d89ebf8adfae5153d94e776ee717b2fe9f0de5eddcb6eb838e7ab349',
    'save_clip_list_sector_': 'e1ae4841336f0a1302d10af6c8c58e27875d5274e8f30fbd727160596fd88b19',
    'advance_clip_list_sector_': 'c73139df085cc570a726669e01f4942821c56330aef9f666efb8c772658c2743',
    'clip_list_has_more_sectors_': '4f21705891c17843564ca386910a8c867c22da11f5a0cf7940afa067f5a8e0a6',
    'initialize_clip_sector_fallback_': '69326485e59935f40cb0c88e2af42e3fb5556f3ba25044c57ffb5e8143c693e2',
})
LEAF_CONTEXT_FIXUPS.update({
    'keep_clip_goal_away_from_line_': {22: ('keepaway_', True, 0)},
    'save_first_clip_hit_': {7: ('_clipobjectval', False, 0)},
    'record_clip_trace_': {17: ('_clip_trace_hits', False, 0)},
    'clip_list_sector_contains_position_': {18: ('_clipmove_sector_list', False, 0), 25: ('inside_', True, 0)},
    'save_clip_list_sector_': {11: ('_clipmove_sector_list', False, 0)},
    'clip_list_has_more_sectors_': {3: ('_clipmove_sector_count', False, 0)},
    'initialize_clip_sector_fallback_': {17: ('_numsectors', False, 0)},
})
clipmove_store_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 22, 4, 9, True, [1, 2], [2, 1], 0, 'keepaway_'],
        [1, 112, 4, 9, False, [1, 2], [2, 2], 0, '_clipobjectval'],
        [1, 141, 4, 9, False, [1, 2], [2, 3], 0, '_clip_trace_hits'],
        [1, 257, 4, 9, False, [1, 2], [2, 4], 0, '_clipmove_sector_list'],
        [1, 264, 4, 9, True, [1, 2], [2, 5], 0, 'inside_'],
        [1, 297, 4, 9, False, [1, 2], [2, 4], 0, '_clipmove_sector_list'],
        [1, 316, 4, 9, False, [1, 2], [2, 6], 0, '_clipmove_sector_count'],
        [1, 344, 4, 9, False, [1, 2], [2, 7], 0, '_numsectors'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'keep_clip_goal_away_from_line_',
    'load_clip_goal_deltas_',
    'load_clip_hit_y_',
    'extend_clip_goal_deltas_',
    'save_first_clip_hit_',
    'record_clip_trace_',
    'update_clip_position_',
    'clip_trace_has_line_',
    'clip_trace_has_budget_',
    'start_clip_sector_lookup_',
    'clip_list_sector_contains_position_',
    'save_clip_list_sector_',
    'advance_clip_list_sector_',
    'clip_list_has_more_sectors_',
    'initialize_clip_sector_fallback_',
), clipmove_store_records))
LEAVES.update({
    'clipmove_inside_y_pointer_': (0x781aa, 4),
    'clipmove_sector_index_': (0x781ae, 3),
    'clipmove_scan_containing_sector_': (0x781b1, 14),
    'clipmove_ceiling_slope_test_': (0x781c5, 27),
    'clipmove_fetch_ceiling_height_': (0x781e2, 15),
    'clipmove_sloped_ceiling_distance_': (0x781f1, 10),
    'clipmove_flat_ceiling_distance_': (0x781fd, 12),
    'clipmove_below_ceiling_': (0x78209, 2),
    'clipmove_ceiling_nearest_test_': (0x7820d, 2),
    'clipmove_floor_flag_load_': (0x78213, 17),
    'clipmove_floor_slope_test_': (0x78224, 10),
    'clipmove_fetch_floor_height_': (0x78230, 16),
    'clipmove_sloped_floor_distance_': (0x78240, 8),
    'clipmove_flat_floor_z_pointer_': (0x7824a, 4),
    'clipmove_flat_floor_height_': (0x7824e, 6),
    'clipmove_flat_floor_distance_': (0x78254, 4),
    'clipmove_below_floor_': (0x78258, 2),
    'clipmove_store_inside_sector_': (0x7825c, 7),
    'clipmove_floor_nearest_test_': (0x78265, 2),
    'clipmove_store_nearest_sector_': (0x78269, 9),
    'clipmove_sector_iteration_': (0x78272, 3),
    'clipmove_hit_result_': (0x7827b, 4),
})
LEAF_CODE_SLICES.update({
    'clipmove_inside_y_pointer_': ('prepare_clip_inside_y_', 4, 8, 13),
    'clipmove_sector_index_': ('clip_sector_index_', 0, 3, 4),
    'clipmove_scan_containing_sector_': ('clip_fallback_sector_contains_position_', 2, 16, 27),
    'clipmove_ceiling_slope_test_': ('clip_ceiling_is_sloped_', 1, 28, 38),
    'clipmove_fetch_ceiling_height_': ('clip_sloped_ceiling_z_', 5, 20, 26),
    'clipmove_sloped_ceiling_distance_': ('clip_sloped_ceiling_distance_', 5, 15, 17),
    'clipmove_flat_ceiling_distance_': ('clip_flat_ceiling_distance_', 4, 16, 21),
    'clipmove_below_ceiling_': ('clip_position_below_ceiling_', 0, 2, 11),
    'clipmove_ceiling_nearest_test_': ('clip_sector_is_farther_', 0, 2, 7),
    'clipmove_floor_flag_load_': ('clip_floor_is_sloped_', 1, 18, 20),
    'clipmove_floor_slope_test_': ('clip_ceiling_is_sloped_', 18, 28, 38),
    'clipmove_fetch_floor_height_': ('clip_sloped_floor_z_', 5, 21, 23),
    'clipmove_sloped_floor_distance_': ('clip_sloped_floor_distance_', 4, 12, 17),
    'clipmove_flat_floor_z_pointer_': ('prepare_flat_floor_z_', 4, 8, 13),
    'clipmove_flat_floor_height_': ('clip_flat_floor_z_', 0, 6, 7),
    'clipmove_flat_floor_distance_': ('clip_flat_floor_distance_', 1, 5, 7),
    'clipmove_below_floor_': ('clip_position_below_floor_', 0, 2, 7),
    'clipmove_store_inside_sector_': ('choose_clip_containing_sector_', 3, 10, 14),
    'clipmove_floor_nearest_test_': ('clip_sector_is_farther_', 0, 2, 7),
    'clipmove_store_nearest_sector_': ('choose_closest_clip_sector_', 4, 13, 18),
    'clipmove_sector_iteration_': ('clip_previous_sector_exists_', 1, 4, 14),
    'clipmove_hit_result_': ('clip_move_hit_result_', 3, 7, 11),
})
LEAF_CONTEXT_SHA256.update({
    'prepare_clip_inside_y_': 'df995d551c6410a8e56a33b93cc825a6c38873ec78dd2780e1a519569c0085c7',
    'clip_sector_index_': 'cdb3c5d89b9fb9e9df67781f58a62fc333ef116a3117b7f1244e05a285e8dcef',
    'clip_fallback_sector_contains_position_': '84a53f2e148d773ce479411a9fa7b343129711d72bcf139c3186d3a656d1b2af',
    'clip_ceiling_is_sloped_': '8c400134d8492529d39c99e7a61228ee2c6ebd75278dbe57e3aa81131af8b36d',
    'clip_sloped_ceiling_z_': 'cfb46601cffb25745ff31b33a0055edf48b72d54195415f5dd7ca8d4ac3f1b8a',
    'clip_sloped_ceiling_distance_': '3483ba37315bfdb221bde13bd7d23c05afb8fc13e45db5b5fc426ac5a246898e',
    'clip_flat_ceiling_distance_': '93e933fa8dc5ef9f2edf1382fa38e9e5a21e4d2e87188c93d11f5c565d730e40',
    'clip_position_below_ceiling_': '421cf0e42da43909853501fba00af0e6f72da7e769e51b89dec5eb5f1d22fce5',
    'clip_sector_is_farther_': '35cbb949151447b39928360c619680f7821205edd13bc7dfdca20cf8c7fe3315',
    'clip_floor_is_sloped_': '0f7446d4497d708f0b92fe4c59ebdb4a9f14786f6f6466059be3887849da1a84',
    'clip_sloped_floor_z_': '12ea1884a0208792aa459a4b28d3964d89a84ad4813ad73193bc2983e4334d1b',
    'clip_sloped_floor_distance_': '797d4ce6a832746a77d57e58e1885797b6da27b8cd8276554b9253df6a1f71e7',
    'prepare_flat_floor_z_': '935ed583232f8212883ecbb1a4480bdfafab28d50910158fb59a394a6b600a2b',
    'clip_flat_floor_z_': 'aef06d78fa73bee1c6062248beddb3001cd587839fc753eddfe0794a1f47d99f',
    'clip_flat_floor_distance_': '43a97a6a9058f0a40787cae75b90a6264c4f82a5c8701ad2e7919ba2daf23dfb',
    'clip_position_below_floor_': '15288dd553021d686f0c91cd28db935af320d5b8ab1376ae4048ac9dccd4e9c1',
    'choose_clip_containing_sector_': '1cf05b7da5ec5e70ab13cd48a43c6e51fe8c46cb8f31da4c0e62781d105f1884',
    'choose_closest_clip_sector_': '917b06f65085beb9318651c6ffbcac750dc7df13c110f68a53df7c7efee751eb',
    'clip_previous_sector_exists_': '9000d5080fbc55ffdd5c7cb3e691762d4637b6bee72d83503ce7304c1f518012',
    'clip_move_hit_result_': '68c99e713b235c2b196572feb2fb04b180081e96c396e4468d77e84f2feac1b9',
})
LEAF_CONTEXT_FIXUPS.update({
    'clip_fallback_sector_contains_position_': {9: ('inside_', True, 0)},
    'clip_ceiling_is_sloped_': {14: ('_clipmove_ceiling_flags', False, 0)},
    'clip_sloped_ceiling_z_': {16: ('getceilzofslope_', True, 0)},
    'clip_flat_ceiling_distance_': {6: ('_clipmove_ceiling_z', False, 0)},
    'clip_floor_is_sloped_': {14: ('_clipmove_floor_flags', False, 0)},
    'clip_sloped_floor_z_': {17: ('getflorzofslope_', True, 0)},
    'clip_flat_floor_z_': {2: ('_clipmove_floor_z', False, 0)},
})
clipmove_sector_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 26, 4, 9, True, [1, 2], [2, 1], 0, 'inside_'],
        [1, 58, 4, 9, False, [1, 2], [2, 2], 0, '_clipmove_ceiling_flags'],
        [1, 98, 4, 9, True, [1, 2], [2, 3], 0, 'getceilzofslope_'],
        [1, 131, 4, 9, False, [1, 2], [2, 4], 0, '_clipmove_ceiling_z'],
        [1, 178, 4, 9, False, [1, 2], [2, 5], 0, '_clipmove_floor_flags'],
        [1, 201, 4, 9, True, [1, 2], [2, 6], 0, 'getflorzofslope_'],
        [1, 239, 4, 9, False, [1, 2], [2, 7], 0, '_clipmove_floor_z'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'prepare_clip_inside_y_',
    'clip_sector_index_',
    'clip_fallback_sector_contains_position_',
    'clip_ceiling_is_sloped_',
    'clip_sloped_ceiling_z_',
    'clip_sloped_ceiling_distance_',
    'clip_flat_ceiling_distance_',
    'clip_position_below_ceiling_',
    'clip_sector_is_farther_',
    'clip_floor_is_sloped_',
    'clip_sloped_floor_z_',
    'clip_sloped_floor_distance_',
    'prepare_flat_floor_z_',
    'clip_flat_floor_z_',
    'clip_flat_floor_distance_',
    'clip_position_below_floor_',
    'choose_clip_containing_sector_',
    'choose_closest_clip_sector_',
    'clip_previous_sector_exists_',
    'clip_move_hit_result_',
), clipmove_sector_records))


LEAVES.update({
    'getcliplines_initialize_count_': (0x78291, 19),
    'getcliplines_midpoint_': (0x782aa, 37),
    'getcliplines_squared_distance_': (0x782cf, 24),
    'getcliplines_wall_spacing_': (0x782e7, 7),
    'getcliplines_negative_distance_': (0x782ee, 2),
    'getcliplines_absolute_distance_': (0x782f2, 2),
    'getcliplines_sqrt_scaling_gate_': (0x782f7, 3),
    'getcliplines_sqrt_input_scale_': (0x78306, 6),
    'getcliplines_sqrt_shift_input_': (0x7830c, 2),
    'getcliplines_sqrt_shift_result_': (0x78318, 2),
    'getcliplines_search_radius_': (0x7831a, 17),
    'getcliplines_search_box_': (0x7832b, 75),
    'getcliplines_current_sector_': (0x78376, 4),
    'getcliplines_wall_sector_gate_': (0x7837a, 9),
    'getcliplines_sector_walls_': (0x78389, 51),
    'getcliplines_wall_endpoints_': (0x783c1, 48),
    'getcliplines_wall_left_gate_': (0x783f3, 2),
    'getcliplines_wall_right_start_gate_': (0x783fb, 10),
    'getcliplines_wall_right_end_gate_': (0x78407, 4),
    'getcliplines_wall_top_start_gate_': (0x78411, 10),
    'getcliplines_wall_top_end_gate_': (0x7841d, 4),
    'getcliplines_wall_bottom_coordinate_': (0x78427, 8),
    'getcliplines_wall_bottom_start_gate_': (0x7842f, 2),
    'getcliplines_wall_bottom_end_gate_': (0x78433, 4),
})
LEAF_CODE_SLICES.update({
    'getcliplines_initialize_count_': ('initialize_clip_line_count_', 8, 27, 44),
    'getcliplines_midpoint_': ('clip_line_midpoint_', 9, 46, 56),
    'getcliplines_squared_distance_': ('clip_line_squared_distance_', 8, 32, 41),
    'getcliplines_wall_spacing_': ('load_clip_line_wall_distance_', 6, 13, 18),
    'getcliplines_negative_distance_': ('clip_radius_needs_absolute_', 0, 2, 11),
    'getcliplines_absolute_distance_': ('clip_radius_absolute_', 0, 2, 3),
    'getcliplines_sqrt_scaling_gate_': ('clip_radius_table_needs_scaling_', 0, 3, 8),
    'getcliplines_sqrt_input_scale_': ('scale_clip_radius_index_', 1, 7, 20),
    'getcliplines_sqrt_shift_input_': ('scale_clip_radius_index_', 16, 18, 20),
    'getcliplines_sqrt_shift_result_': ('scale_clip_radius_result_', 15, 17, 19),
    'getcliplines_search_radius_': ('set_clip_line_radius_', 6, 23, 28),
    'getcliplines_search_box_': ('initialize_clip_search_box_', 9, 84, 94),
    'getcliplines_current_sector_': ('load_clip_line_sector_cursor_', 6, 10, 15),
    'getcliplines_wall_sector_gate_': ('clip_line_has_wall_sector_', 0, 9, 17),
    'getcliplines_sector_walls_': ('select_clip_line_wall_range_', 9, 60, 70),
    'getcliplines_wall_endpoints_': ('load_clip_line_wall_endpoints_', 8, 56, 73),
    'getcliplines_wall_left_gate_': ('clip_wall_end_left_of_box_', 0, 2, 7),
    'getcliplines_wall_right_start_gate_': ('clip_wall_start_within_right_edge_', 7, 17, 33),
    'getcliplines_wall_right_end_gate_': ('clip_wall_end_right_of_box_', 6, 10, 25),
    'getcliplines_wall_top_start_gate_': ('clip_wall_start_within_top_edge_', 7, 17, 33),
    'getcliplines_wall_top_end_gate_': ('clip_wall_end_above_box_', 6, 10, 15),
    'getcliplines_wall_bottom_coordinate_': ('load_clip_search_bottom_', 7, 15, 23),
    'getcliplines_wall_bottom_start_gate_': ('clip_wall_start_within_bottom_edge_', 0, 2, 10),
    'getcliplines_wall_bottom_end_gate_': ('clip_wall_end_below_box_', 6, 10, 12),
})
LEAF_CONTEXT_SHA256.update({
    'initialize_clip_line_count_': 'ce670a1426892f3bcacdb6c69e05f1ef2340b69b0d140b86f51a656a55a36cb7',
    'clip_line_midpoint_': '5be81e6f0cb498de9cebb5c43b427812cdb53d96a5d8b5ec0be8df605f67a730',
    'clip_line_squared_distance_': 'ccf08290a89aab2b6efa5ed889a58fe05d9d3b309ec6eb26d53f197872044467',
    'load_clip_line_wall_distance_': '59181c8bc8bafea1387be9e607811971902f1f059b8956cbda3910657735dc17',
    'clip_radius_needs_absolute_': '6434768ae9fd32dc023274c1556c75f4f995d0a4fc41f9b7fa90525eadd660af',
    'clip_radius_absolute_': '48e27a133cb328e0b277d66fbc3974d923304f9f64716acd96c0c14f5114af9d',
    'clip_radius_table_needs_scaling_': '189ff8bf36efff10bede9f655fdbd3d9bfc8b044d4b709e3d303b72ed50cbb4a',
    'lookup_clip_radius_': '32a7f42845919c6bd4be0b19b2be4b3525e58d316c722a0cff041216a5ec6e13',
    'scale_clip_radius_index_': '309a307b664ef6482deaf46211bc4339da2bf126236b819481ba407298994b30',
    'scale_clip_radius_result_': '124499a50309d7faf8d5f12ca7ea7034409ad06507358cd36805a10e39fba5ee',
    'set_clip_line_radius_': 'e73d18b6355a831658c0868a661d962ee8c0efdf3d39bd4d53c8f76c52f1aeab',
    'initialize_clip_search_box_': 'a00a40150545941358fa41f7e9cb16e6477d4fcead5f94f92cd85d5d8dd0fd1a',
    'load_clip_line_sector_cursor_': 'fe6fabc952ed1f3f590cfa99387d5eea603cd8cccff03e7a18f9c3e616433473',
    'clip_line_has_wall_sector_': '8ccf360b2552dff5ad7e145eda34ee7df1786016804d78d86c1e5c02f8e95531',
    'select_clip_line_wall_range_': '90cce08f6831f3ce825707eda3dad99582672651787a5c64bb81321bb4b38ce0',
    'load_clip_line_wall_endpoints_': '97f21f3bd7b5ec21591573e5c3a32810b89abddf08d9e018a19f31a962fcbd23',
    'clip_wall_end_left_of_box_': 'fd2219e8586c5c2abb43ac1722e19b9a88a3dd68c566c3fc8f5b1cfa808a162d',
    'clip_wall_start_within_right_edge_': '86ec20667268e8abffb47422a5b440141c0898fdc0328547c7e4a8d799525364',
    'clip_wall_end_right_of_box_': 'fdaa0eecdcba94c31c9ce89d57ababe34cd974272c7070ba08c496347f6fe849',
    'clip_wall_start_within_top_edge_': 'a1bff581e9819f7d81c083e18400d30d13773a280e361669d7f151d2bf032ade',
    'clip_wall_end_above_box_': 'e7183f75b142bf9b2c780613e769bd33ccfdb53603a9ef457905f60af5301bb4',
    'load_clip_search_bottom_': 'd9a33d8c2ab9c3a96a989deeb509eabec3c76660479b5df481171405941fe652',
    'clip_wall_start_within_bottom_edge_': '2cb0e59fad9a95e59b7f431134cd4bc83b05899d44d29b9285ab82b1d8658fd4',
    'clip_wall_end_below_box_': 'bd34703506b3264698281632a2eeadd0e4ab962418ab5bccc19f8eec7e8897a3',
})
LEAF_CONTEXT_FIXUPS.update({
    'initialize_clip_line_count_': {20: ('_clipnum', False, 0)},
    'lookup_clip_radius_': {4: ('_sqrtable', False, 0)},
    'initialize_clip_search_box_': {74: ('_clipsectnum', False, 0), 80: ('_clipsectorlist', False, 0)},
    'clip_line_has_wall_sector_': {3: ('_clipsectnum', False, 0)},
    'select_clip_line_wall_range_': {13: ('_clipsectorlist', False, 0), 28: ('_sector', False, 0), 43: ('_wall', False, 0)},
    'load_clip_line_wall_endpoints_': {25: ('_wall', False, 0)},
})
getcliplines_entry_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 20, 4, 9, False, [1, 2], [2, 1], 0, '_clipnum'],
        [1, 185, 4, 9, False, [1, 2], [2, 2], 0, '_sqrtable'],
        [1, 336, 4, 9, False, [1, 2], [2, 3], 0, '_clipsectnum'],
        [1, 342, 4, 9, False, [1, 2], [2, 4], 0, '_clipsectorlist'],
        [1, 374, 4, 9, False, [1, 2], [2, 3], 0, '_clipsectnum'],
        [1, 401, 4, 9, False, [1, 2], [2, 4], 0, '_clipsectorlist'],
        [1, 416, 4, 9, False, [1, 2], [2, 5], 0, '_sector'],
        [1, 431, 4, 9, False, [1, 2], [2, 6], 0, '_wall'],
        [1, 483, 4, 9, False, [1, 2], [2, 6], 0, '_wall'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'initialize_clip_line_count_',
    'clip_line_midpoint_',
    'clip_line_squared_distance_',
    'load_clip_line_wall_distance_',
    'clip_radius_needs_absolute_',
    'clip_radius_absolute_',
    'clip_radius_table_needs_scaling_',
    'lookup_clip_radius_',
    'scale_clip_radius_index_',
    'scale_clip_radius_result_',
    'set_clip_line_radius_',
    'initialize_clip_search_box_',
    'load_clip_line_sector_cursor_',
    'clip_line_has_wall_sector_',
    'select_clip_line_wall_range_',
    'load_clip_line_wall_endpoints_',
    'clip_wall_end_left_of_box_',
    'clip_wall_start_within_right_edge_',
    'clip_wall_end_right_of_box_',
    'clip_wall_start_within_top_edge_',
    'clip_wall_end_above_box_',
    'load_clip_search_bottom_',
    'clip_wall_start_within_bottom_edge_',
    'clip_wall_end_below_box_',
), getcliplines_entry_records))
LEAVES.update({
    'getcliplines_wall_end_x_': (0x7843d, 4),
    'getcliplines_wall_start_and_origin_y_': (0x78441, 12),
    'getcliplines_wall_delta_x_': (0x7844d, 2),
    'getcliplines_wall_faces_origin_': (0x7844f, 30),
    'getcliplines_wall_horizontal_direction_': (0x78473, 2),
    'getcliplines_wall_y_from_top_': (0x78477, 10),
    'getcliplines_wall_y_from_bottom_': (0x78483, 12),
    'getcliplines_wall_y_cross_product_': (0x7848f, 13),
    'getcliplines_wall_x_from_right_': (0x7849e, 10),
    'getcliplines_wall_subtract_start_x_': (0x784a8, 2),
    'getcliplines_wall_x_from_left_': (0x784ac, 12),
    'getcliplines_wall_crosses_box_': (0x784b8, 15),
    'getcliplines_wall_neighbor_gate_': (0x784cd, 13),
    'getcliplines_wall_default_block_': (0x784dc, 5),
    'getcliplines_wall_normal_mode_': (0x784e1, 8),
    'getcliplines_wall_normal_flag_': (0x784eb, 11),
    'getcliplines_wall_normal_block_': (0x784f8, 5),
    'getcliplines_wall_alternate_mode_': (0x784fd, 12),
    'getcliplines_wall_alternate_flag_': (0x7850b, 8),
    'getcliplines_wall_flag_presence_': (0x78513, 3),
    'getcliplines_wall_alternate_block_': (0x78518, 5),
})
LEAF_CODE_SLICES.update({
    'getcliplines_wall_end_x_': ('load_clip_wall_end_x_', 6, 10, 15),
    'getcliplines_wall_start_and_origin_y_': ('load_clip_wall_start_', 9, 21, 31),
    'getcliplines_wall_delta_x_': ('clip_wall_delta_x_', 0, 2, 3),
    'getcliplines_wall_faces_origin_': ('clip_wall_faces_origin_', 8, 38, 55),
    'getcliplines_wall_horizontal_direction_': ('clip_wall_delta_x_is_positive_', 0, 2, 10),
    'getcliplines_wall_y_from_top_': ('clip_wall_y_offset_from_top_', 7, 17, 25),
    'getcliplines_wall_y_from_bottom_': ('clip_wall_y_offset_from_bottom_', 8, 20, 29),
    'getcliplines_wall_y_cross_product_': ('save_clip_wall_cross_y_', 8, 21, 38),
    'getcliplines_wall_x_from_right_': ('clip_wall_x_offset_from_right_', 8, 18, 20),
    'getcliplines_wall_subtract_start_x_': ('clip_wall_y_offset_from_bottom_', 18, 20, 29),
    'getcliplines_wall_x_from_left_': ('clip_wall_x_offset_from_left_', 8, 20, 25),
    'getcliplines_wall_crosses_box_': ('clip_wall_crosses_box_', 7, 22, 35),
    'getcliplines_wall_neighbor_gate_': ('init_clip_wall_mask_', 8, 21, 38),
    'getcliplines_wall_default_block_': ('set_clip_wall_blocked_', 6, 11, 13),
    'getcliplines_wall_normal_mode_': ('clip_wall_mode_is_zero_', 6, 14, 29),
    'getcliplines_wall_normal_flag_': ('normal_clip_wall_is_solid_', 0, 11, 20),
    'getcliplines_wall_normal_block_': ('set_clip_wall_blocked_', 6, 11, 13),
    'getcliplines_wall_alternate_mode_': ('clip_wall_mode_is_one_', 6, 18, 20),
    'getcliplines_wall_alternate_flag_': ('alternate_clip_wall_is_solid_', 0, 8, 10),
    'getcliplines_wall_flag_presence_': ('normal_clip_wall_is_solid_', 8, 11, 20),
    'getcliplines_wall_alternate_block_': ('set_clip_wall_blocked_', 6, 11, 13),
})
LEAF_CONTEXT_SHA256.update({
    'load_clip_wall_end_x_': '2b28407ca7cc727fb4ca7091ada2a65938ef97eab3af84b3fa0ee066e69a4954',
    'load_clip_wall_start_': 'e10703c4a988af24392dc4fd59f2c103315560b726b5a1a27ede01c9b5268ca8',
    'clip_wall_delta_x_': 'fe432d6c43d31529b02f3f5e1e54b0cdc303bda5427655be545968d9c79a9a69',
    'clip_wall_faces_origin_': '077585dfff3493daf7f5a00d43eb15ec49c2b4b7ece5083d804435fc8c99fdc7',
    'clip_wall_delta_x_is_positive_': 'c1adc880e49dc8ad6833a4b507d7a47341e5ced2fc326050359b0a27886ed819',
    'clip_wall_y_offset_from_top_': 'a3403f37b428df9207c68d8e66393392b62f34e6464b349bef4088d25d0d1bbd',
    'clip_wall_y_offset_from_bottom_': '2a9f9f336534afe389e0ef50536c98918021e02da68897ea2642136e3b2bfcbf',
    'save_clip_wall_cross_y_': 'ceb1d9d27c7d0a57a5ab5e83c4b67c74af1fde7f06d3f68b811e2ca832437217',
    'clip_wall_x_offset_from_right_': 'f2a6ae7bc8f928bd534ffe8134099564b31a660158183b559871062511fd2a72',
    'clip_wall_x_offset_from_left_': 'c987c5a93117deb9dbcf712a7595a845f068f68c47bbdead2a8f24f2fc33b97c',
    'clip_wall_crosses_box_': 'e84bb86255a80998695bfa080933041693ba792cad04220573c671119a473163',
    'init_clip_wall_mask_': '9bfcaf23292a2301892ad7080c639a97716bf4c552bbc0f64aaf6c0e4ae54fc6',
    'set_clip_wall_blocked_': 'b16e10e663753ccdad456fb84e74efa8dc824f12d77a86f3e68c31496482fcd3',
    'clip_wall_mode_is_zero_': '58246e51fe61345759632a2cfec16af1698fbf03b7837e30c87c1658745c21f6',
    'normal_clip_wall_is_solid_': '0c1998dc5dfb856664a991cfeea5982fd6895dd45be9a268f629b109dc6594ea',
    'clip_wall_mode_is_one_': 'eeaea68c3675982bba68f61f6b0ea7357bcd440989a5740a4554e0bd23111017',
    'alternate_clip_wall_is_solid_': 'c2f158ebf950b96af8f794f70357149691d514acb2b994a562584a602d49efea',
})
LEAF_CONTEXT_FIXUPS.update({
})
getcliplines_facing_records = {
    'flat_groups': [2],
    'fixups': [
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'load_clip_wall_end_x_',
    'load_clip_wall_start_',
    'clip_wall_delta_x_',
    'clip_wall_faces_origin_',
    'clip_wall_delta_x_is_positive_',
    'clip_wall_y_offset_from_top_',
    'clip_wall_y_offset_from_bottom_',
    'save_clip_wall_cross_y_',
    'clip_wall_x_offset_from_right_',
    'clip_wall_x_offset_from_left_',
    'clip_wall_crosses_box_',
    'init_clip_wall_mask_',
    'set_clip_wall_blocked_',
    'clip_wall_mode_is_zero_',
    'normal_clip_wall_is_solid_',
    'clip_wall_mode_is_one_',
    'alternate_clip_wall_is_solid_',
), getcliplines_facing_records))


DATA_OFFSETS['_editstatus'] = 0x14185
FUNCTION_ADDRESSES.update({'rintersect_': 0x5272c, 'getflorzofslope_': 0x5df75, 'getceilzofslope_': 0x5de70})
LEAVES.update({
    'getcliplines_neighbor_sector_and_editor_gate_': (0x7851d, 29),
    'getcliplines_intersection_wall_and_outputs_': (0x78540, 41),
    'getcliplines_intersection_load_delta_y_': (0x78569, 4),
    'getcliplines_intersection_z_direction_': (0x7856d, 2),
    'getcliplines_intersection_load_delta_x_and_origin_': (0x7856f, 8),
    'getcliplines_intersection_push_delta_y_': (0x78577, 1),
    'getcliplines_intersection_origin_y_': (0x78578, 4),
    'getcliplines_intersection_call_': (0x7857c, 9),
    'getcliplines_intersection_fallback_': (0x78587, 16),
    'getcliplines_current_floor_height_': (0x78597, 25),
    'getcliplines_neighbor_floor_args_': (0x785b0, 16),
    'getcliplines_neighbor_floor_height_': (0x785c0, 5),
    'getcliplines_floor_step_threshold_': (0x785c5, 12),
    'getcliplines_floor_parallax_gate_': (0x785d3, 14),
    'getcliplines_floor_clearance_gate_': (0x785e3, 15),
    'getcliplines_floor_blocked_': (0x785f4, 5),
    'getcliplines_ceiling_probe_gate_': (0x785f9, 5),
    'getcliplines_current_ceiling_height_': (0x78600, 25),
    'getcliplines_neighbor_ceiling_args_': (0x78619, 16),
    'getcliplines_neighbor_ceiling_height_': (0x78629, 5),
    'getcliplines_ceiling_step_threshold_': (0x7862e, 12),
    'getcliplines_ceiling_flags_': (0x7863c, 4),
    'getcliplines_ceiling_parallax_gate_': (0x78640, 10),
    'getcliplines_ceiling_clearance_gate_': (0x7864c, 15),
    'getcliplines_ceiling_blocked_': (0x7865d, 5),
    'getcliplines_portal_blocked_': (0x78662, 5),
})
LEAF_CODE_SLICES.update({
    'getcliplines_neighbor_sector_and_editor_gate_': ('prepare_clip_neighbor_sector_', 2, 31, 42),
    'getcliplines_intersection_wall_and_outputs_': ('find_clip_portal_intersection_', 9, 50, 96),
    'getcliplines_intersection_load_delta_y_': ('stage_clip_portal_delta_y_', 7, 11, 19),
    'getcliplines_intersection_z_direction_': ('find_clip_portal_intersection_', 50, 52, 96),
    'getcliplines_intersection_load_delta_x_and_origin_': ('stage_clip_portal_delta_x_and_origin_', 7, 15, 23),
    'getcliplines_intersection_push_delta_y_': ('find_clip_portal_intersection_', 56, 57, 96),
    'getcliplines_intersection_origin_y_': ('find_clip_portal_intersection_', 61, 65, 96),
    'getcliplines_intersection_call_': ('find_clip_portal_intersection_', 69, 78, 96),
    'getcliplines_intersection_fallback_': ('use_clip_origin_for_sampling_', 6, 22, 29),
    'getcliplines_current_floor_height_': ('sample_clip_current_floor_', 8, 33, 38),
    'getcliplines_neighbor_floor_args_': ('sample_clip_neighbor_floor_', 8, 24, 26),
    'getcliplines_neighbor_floor_height_': ('sample_clip_current_floor_', 28, 33, 38),
    'getcliplines_floor_step_threshold_': ('clip_neighbor_floor_is_higher_', 7, 19, 35),
    'getcliplines_floor_parallax_gate_': ('clip_neighbor_floor_is_parallax_', 1, 15, 25),
    'getcliplines_floor_clearance_gate_': ('clip_floor_blocks_height_', 8, 23, 40),
    'getcliplines_floor_blocked_': ('set_clip_neighbor_blocked_', 6, 11, 16),
    'getcliplines_ceiling_probe_gate_': ('clip_wall_blocked_', 6, 11, 24),
    'getcliplines_current_ceiling_height_': ('sample_clip_current_ceiling_', 8, 33, 42),
    'getcliplines_neighbor_ceiling_args_': ('sample_clip_neighbor_ceiling_', 8, 24, 26),
    'getcliplines_neighbor_ceiling_height_': ('sample_clip_current_ceiling_', 28, 33, 42),
    'getcliplines_ceiling_step_threshold_': ('clip_neighbor_ceiling_is_lower_', 7, 19, 27),
    'getcliplines_ceiling_flags_': ('clip_neighbor_ceiling_is_parallax_', 1, 5, 10),
    'getcliplines_ceiling_parallax_gate_': ('clip_neighbor_floor_is_parallax_', 5, 15, 25),
    'getcliplines_ceiling_clearance_gate_': ('clip_ceiling_blocks_height_', 8, 23, 40),
    'getcliplines_ceiling_blocked_': ('set_clip_neighbor_blocked_', 6, 11, 16),
    'getcliplines_portal_blocked_': ('clip_wall_blocked_', 6, 11, 24),
})
LEAF_CONTEXT_SHA256.update({
    'prepare_clip_neighbor_sector_': 'e8691118f3b832b429a4a457ce86524b959735457cfc3418a9fe72ea27b61079',
    'find_clip_portal_intersection_': '148debb277b11febb64ff4a8e17c7ff13e944d4b46e90ee99ebb0c9ad0481498',
    'stage_clip_portal_delta_y_': 'ca60c03384848ff116a21774c6b73684bbe4a4ab5f959f639f8e168809c5ff08',
    'stage_clip_portal_delta_x_and_origin_': '3a5449e2d1d5bad689432cb1c95bfd9d2510fa2cefa5bc614562df211eb548ec',
    'use_clip_origin_for_sampling_': '3e776553b606a5f9d77ca8922bb8ebb6ac43eb448067ca6d6fcf4094407379c8',
    'sample_clip_current_floor_': '78d801c196ebab81367873af384fcaf6a9de7c52f09f4e93bd7bb8397a90cc22',
    'sample_clip_neighbor_floor_': '72ceef12fb2e53a4c4118d8012e4408880789bb01232a86587c2667ed60d6af8',
    'clip_neighbor_floor_is_higher_': 'd321eab5dc4ade062e7459c15f8817568b865c68821100436a901ba404f36cae',
    'clip_neighbor_floor_is_parallax_': 'e06cf4d7d401bb19e20bec5fb84d2ef0dadc54f5923d9d04a01f7aa4f34ebf31',
    'clip_floor_blocks_height_': '4aab792b519eaa678f435200af77a5b7d19ca0e8cc65a10d040a515e67fdb827',
    'clip_wall_blocked_': '1d11e60fef219ce2b718075d294eb63e31ad06543a2e087a8d2b87b9036330a5',
    'set_clip_neighbor_blocked_': '47091625e56ed0339dc806248de0bbf1192b23c88880a49838a418f86f3149ce',
    'sample_clip_current_ceiling_': '5ccb21af042e3308d4c88c139c9a8350195f64a07163cdc45c697c97a8acf833',
    'sample_clip_neighbor_ceiling_': '6963fde4dd4a2f0839b03faa0ba5da40a526e0fab88c17923719c87c6baf27b9',
    'clip_neighbor_ceiling_is_lower_': '6d01b8b138dc599cfd17c6e821ff7dead5a43cbbe769a2e780d24e8bee90de0d',
    'clip_neighbor_ceiling_is_parallax_': '2323ac5dbd585b8b67ae7cc68ce00e4bd8e11a71c0861cf44eeaff4066da7a87',
    'clip_ceiling_blocks_height_': '6b87351ac4529c9774a65c6707898314fcaa28dc2f4b83f75ee6861947534e8b',
})
LEAF_CONTEXT_FIXUPS.update({
    'prepare_clip_neighbor_sector_': {14: ('_sector', False, 0), 26: ('_editstatus', False, 0)},
    'find_clip_portal_intersection_': {72: ('rintersect_', True, 0)},
    'sample_clip_current_floor_': {24: ('_clipsectorlist', False, 0), 29: ('getflorzofslope_', True, 0)},
    'sample_clip_current_ceiling_': {24: ('_clipsectorlist', False, 0), 29: ('getceilzofslope_', True, 0)},
})
getcliplines_portal_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 14, 4, 9, False, [1, 2], [2, 1], 0, '_sector'],
        [1, 26, 4, 9, False, [1, 2], [2, 2], 0, '_editstatus'],
        [1, 114, 4, 9, True, [1, 2], [2, 3], 0, 'rintersect_'],
        [1, 233, 4, 9, False, [1, 2], [2, 4], 0, '_clipsectorlist'],
        [1, 238, 4, 9, True, [1, 2], [2, 5], 0, 'getflorzofslope_'],
        [1, 437, 4, 9, False, [1, 2], [2, 4], 0, '_clipsectorlist'],
        [1, 442, 4, 9, True, [1, 2], [2, 6], 0, 'getceilzofslope_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'prepare_clip_neighbor_sector_',
    'find_clip_portal_intersection_',
    'stage_clip_portal_delta_y_',
    'stage_clip_portal_delta_x_and_origin_',
    'use_clip_origin_for_sampling_',
    'sample_clip_current_floor_',
    'sample_clip_neighbor_floor_',
    'clip_neighbor_floor_is_higher_',
    'clip_neighbor_floor_is_parallax_',
    'clip_floor_blocks_height_',
    'clip_wall_blocked_',
    'set_clip_neighbor_blocked_',
    'sample_clip_current_ceiling_',
    'sample_clip_neighbor_ceiling_',
    'clip_neighbor_ceiling_is_lower_',
    'clip_neighbor_ceiling_is_parallax_',
    'clip_ceiling_blocks_height_',
), getcliplines_portal_records))


FUNCTION_ADDRESSES['addclipline_'] = 0x53bed
LEAVES.update({
    'getcliplines_vertical_move_sign_': (0x7866d, 13),
    'getcliplines_vertical_edge_negation_': (0x7867c, 2),
    'getcliplines_vertical_start_tag_': (0x7867e, 14),
    'getcliplines_vertical_start_save_tag_': (0x7868c, 8),
    'getcliplines_vertical_start_push_tag_': (0x78694, 1),
    'getcliplines_vertical_start_x_': (0x78695, 4),
    'getcliplines_vertical_start_offsets_': (0x78699, 6),
    'getcliplines_vertical_start_add_': (0x7869f, 7),
    'getcliplines_vertical_end_arguments_': (0x786a6, 16),
    'getcliplines_vertical_end_push_tag_': (0x786b6, 1),
    'getcliplines_vertical_end_offsets_': (0x786b7, 6),
    'getcliplines_vertical_end_add_': (0x786bd, 7),
    'getcliplines_horizontal_move_sign_': (0x786c4, 13),
    'getcliplines_horizontal_edge_negation_': (0x786d3, 2),
    'getcliplines_horizontal_start_tag_and_offsets_': (0x786d5, 22),
    'getcliplines_horizontal_start_save_tag_': (0x786eb, 4),
    'getcliplines_horizontal_start_push_tag_': (0x786ef, 1),
    'getcliplines_horizontal_start_x_': (0x786f0, 8),
    'getcliplines_horizontal_start_add_': (0x786f8, 5),
    'getcliplines_horizontal_end_arguments_': (0x786fd, 12),
    'getcliplines_horizontal_end_push_tag_': (0x78709, 1),
    'getcliplines_horizontal_end_y_base_': (0x7870a, 6),
    'getcliplines_horizontal_end_first_y_offset_': (0x78710, 2),
    'getcliplines_horizontal_end_x_offset_': (0x78712, 2),
    'getcliplines_horizontal_end_last_y_': (0x78714, 2),
    'getcliplines_horizontal_end_add_': (0x78716, 5),
    'getcliplines_wall_x_offset_direction_': (0x7871b, 17),
    'getcliplines_wall_x_offset_negation_': (0x7872e, 8),
    'getcliplines_wall_y_offset_direction_': (0x78736, 13),
    'getcliplines_wall_y_offset_negation_': (0x78745, 8),
    'getcliplines_offset_wall_tag_and_end_y_': (0x7874d, 9),
    'getcliplines_offset_wall_y_shift_': (0x78756, 4),
    'getcliplines_offset_wall_y_coordinates_': (0x7875a, 17),
    'getcliplines_offset_wall_push_tag_': (0x7876b, 1),
    'getcliplines_offset_wall_read_x_shift_': (0x7876c, 4),
    'getcliplines_offset_wall_keep_x_shift_': (0x78770, 4),
    'getcliplines_offset_wall_x_coordinates_': (0x78774, 8),
    'getcliplines_offset_wall_add_': (0x7877c, 5),
    'getcliplines_queued_neighbor_lookup_': (0x78783, 12),
    'getcliplines_queued_neighbor_comparison_': (0x78791, 12),
    'getcliplines_queued_neighbor_previous_': (0x7879f, 7),
    'getcliplines_queued_neighbor_scan_': (0x787a6, 6),
    'getcliplines_queued_neighbor_found_': (0x787ae, 5),
    'getcliplines_queue_open_neighbor_': (0x787b5, 30),
    'getcliplines_advance_wall_': (0x787d3, 12),
    'getcliplines_wall_count_gate_': (0x787df, 8),
    'getcliplines_advance_wall_sector_': (0x787ed, 4),
})
LEAF_CODE_SLICES.update({
    'getcliplines_vertical_move_sign_': ('clip_vertical_edge_orientation_', 7, 20, 36),
    'getcliplines_vertical_edge_negation_': ('invert_clip_edge_offset_', 1, 3, 5),
    'getcliplines_vertical_start_tag_': ('add_clip_vertical_start_', 9, 23, 61),
    'getcliplines_vertical_start_save_tag_': ('add_clip_vertical_start_', 25, 33, 61),
    'getcliplines_vertical_start_push_tag_': ('push_line_tag_from_eax_', 3, 4, 13),
    'getcliplines_vertical_start_x_': ('stage_vertical_start_x_', 6, 10, 17),
    'getcliplines_vertical_start_offsets_': ('add_clip_vertical_start_', 37, 43, 61),
    'getcliplines_vertical_start_add_': ('add_clip_vertical_start_', 44, 51, 61),
    'getcliplines_vertical_end_arguments_': ('stage_vertical_end_arguments_', 9, 25, 30),
    'getcliplines_vertical_end_push_tag_': ('push_line_tag_from_ebx_', 3, 4, 6),
    'getcliplines_vertical_end_offsets_': ('add_clip_vertical_start_', 37, 43, 61),
    'getcliplines_vertical_end_add_': ('add_clip_vertical_start_', 44, 51, 61),
    'getcliplines_horizontal_move_sign_': ('clip_horizontal_edge_orientation_', 8, 21, 38),
    'getcliplines_horizontal_edge_negation_': ('invert_clip_edge_offset_', 1, 3, 5),
    'getcliplines_horizontal_start_tag_and_offsets_': ('add_clip_horizontal_start_', 10, 32, 63),
    'getcliplines_horizontal_start_save_tag_': ('add_clip_horizontal_start_', 34, 38, 63),
    'getcliplines_horizontal_start_push_tag_': ('push_line_tag_from_eax_', 3, 4, 13),
    'getcliplines_horizontal_start_x_': ('stage_horizontal_start_x_', 7, 15, 23),
    'getcliplines_horizontal_start_add_': ('push_line_tag_from_eax_', 4, 9, 13),
    'getcliplines_horizontal_end_arguments_': ('stage_horizontal_end_arguments_', 8, 20, 29),
    'getcliplines_horizontal_end_push_tag_': ('push_line_tag_from_edx_', 3, 4, 6),
    'getcliplines_horizontal_end_y_base_': ('stage_horizontal_end_y_', 9, 15, 35),
    'getcliplines_horizontal_end_first_y_offset_': ('add_clip_vertical_start_', 41, 43, 61),
    'getcliplines_horizontal_end_x_offset_': ('stage_horizontal_start_x_', 13, 15, 23),
    'getcliplines_horizontal_end_last_y_': ('stage_horizontal_start_x_', 11, 13, 23),
    'getcliplines_horizontal_end_add_': ('push_line_tag_from_eax_', 4, 9, 13),
    'getcliplines_wall_x_offset_direction_': ('choose_clip_x_offset_sign_', 7, 24, 40),
    'getcliplines_wall_x_offset_negation_': ('negate_clip_x_offset_', 7, 15, 23),
    'getcliplines_wall_y_offset_direction_': ('choose_clip_y_offset_sign_', 6, 19, 34),
    'getcliplines_wall_y_offset_negation_': ('negate_clip_y_offset_', 7, 15, 20),
    'getcliplines_offset_wall_tag_and_end_y_': ('stage_offset_line_tag_and_end_y_', 7, 16, 21),
    'getcliplines_offset_wall_y_shift_': ('stage_offset_line_y_shift_', 6, 10, 15),
    'getcliplines_offset_wall_y_coordinates_': ('stage_offset_line_prefix_', 9, 26, 31),
    'getcliplines_offset_wall_push_tag_': ('push_line_tag_from_eax_', 3, 4, 13),
    'getcliplines_offset_wall_read_x_shift_': ('stage_offset_line_x_shift_', 6, 10, 15),
    'getcliplines_offset_wall_keep_x_shift_': ('stage_offset_line_saved_x_shift_', 6, 10, 15),
    'getcliplines_offset_wall_x_coordinates_': ('offset_clip_line_x_coordinates_', 7, 15, 23),
    'getcliplines_offset_wall_add_': ('push_line_tag_from_eax_', 4, 9, 13),
    'getcliplines_queued_neighbor_lookup_': ('start_clip_neighbor_lookup_', 6, 18, 20),
    'getcliplines_queued_neighbor_comparison_': ('clip_neighbor_already_queued_', 1, 13, 23),
    'getcliplines_queued_neighbor_previous_': ('previous_clip_neighbor_candidate_', 7, 14, 22),
    'getcliplines_queued_neighbor_scan_': ('clip_neighbor_lookup_continues_', 6, 12, 14),
    'getcliplines_queued_neighbor_found_': ('clip_neighbor_lookup_found_', 6, 11, 13),
    'getcliplines_queue_open_neighbor_': ('push_clip_neighbor_', 1, 31, 33),
    'getcliplines_advance_wall_': ('advance_clip_wall_index_', 8, 20, 29),
    'getcliplines_wall_count_gate_': ('clip_sector_has_more_walls_', 6, 14, 22),
    'getcliplines_advance_wall_sector_': ('advance_clip_wall_sector_', 6, 10, 15),
})
LEAF_CONTEXT_SHA256.update({
    'clip_vertical_edge_orientation_': 'adccd39668b1289a2d9a6230ebdca187d5792529a8f2d93d02d3c13f47637a43',
    'invert_clip_edge_offset_': 'bfc6d941bcf065687852dbcb2f04b49a880246cb3823163b2d3df66a1703f24e',
    'add_clip_vertical_start_': 'f30dc1fc8af42933d0e04c5858e1321662a18d0105a70658f1884fa1fcf73f6e',
    'clip_horizontal_edge_orientation_': '6a802cdba787f4c4e05326543dd35e880cb2bf7ff1d83ec5ec386ff8fe4fda8c',
    'add_clip_horizontal_start_': 'bc4580f9598e8c37fffe18480de3ef00c5f5ed8cf9e8b8f2ca8c2e0008015a72',
    'choose_clip_x_offset_sign_': '1ab693ed72625c740cf94ab26766a80d6edbb486237e0ea5bffa45e3649ad053',
    'negate_clip_x_offset_': '2b326e1d1e0dd377000e2ab60e3264f7d73d26dddc359b487cbe03fa50349437',
    'choose_clip_y_offset_sign_': '0efe7b555b43020c7d11e360c101ec4dbc4bc3c2a9bedf63a03de4bdd08f26b3',
    'negate_clip_y_offset_': '689d09177c7b96ee804d115d4f7f33c184da03f1aadaad257dfd571062249950',
    'start_clip_neighbor_lookup_': '8e6b8253017e173e7dce948e7515bf0f33369a764169b9d464b8c205ba872205',
    'clip_neighbor_already_queued_': 'e80b4c44501b3dd6fad6d7222d6852a9c34ea28b02b4755de865537f066ab2f3',
    'previous_clip_neighbor_candidate_': 'a6a10d98f7598d560988acc37ac48035446d371623ca1b900e536808dca4a323',
    'clip_neighbor_lookup_continues_': 'dc5c42d34f35194f66b4290eae041c59bc1b2af439f69234576c12399940d31a',
    'clip_neighbor_lookup_found_': '5071049828d7b7a40041d91e53815c7110ed9eeaceb41d72e8cfa7456d3e36f6',
    'push_clip_neighbor_': '033e763672c73456b512b66bf1260bbdda0acff40b9918c1077f035b6c515b10',
    'advance_clip_wall_index_': '46aa49a4e565c39c9970bbd0de9d397a1c4bd48483a61b0ebabf0743adc30955',
    'clip_sector_has_more_walls_': '71661fb50537b1d706ce0699e3e581c8d2f35eebdbc56040f1735241917c8c0c',
    'advance_clip_wall_sector_': 'd9cd7feee04197562ae5833f403718ba1d38fb2bdb25bef7d8e4bd7e5a1890fc',
    'stage_vertical_start_x_': '3f675f2217a647ac0864a9df66cc92cd0cbc33dd1915a1d3c7262e3e92723ff0',
    'stage_vertical_end_arguments_': 'cf53d1178c331eeb49c38413a7965765865bed75d12cfdf8178d1b2929a6ddda',
    'stage_horizontal_start_x_': '881447131e84b97678f84c9e7f170ab2da4fb018630e1d426e657fd57e7698dc',
    'stage_horizontal_end_arguments_': 'c4ac078e8699a586d135f891570d893773862301011af47ea6e932f28372d17f',
    'stage_horizontal_end_y_': '58ca2c8551ce10df6b69e355662de0a31676340d38c3a987142cb5470531ae45',
    'push_line_tag_from_eax_': 'cc175218073f23bdc3a770e23a84d1c0646aef8b1c13eb43d69d20667272ffef',
    'push_line_tag_from_ebx_': 'd888ee112c20ad5f1946d06c676de610b6771f582a37c2f9236fe59f59e850ad',
    'push_line_tag_from_edx_': '69211a796898bba1d80865d4cae5b7ba0f5c6782b52e292c4786aeeb2feb536e',
    'stage_offset_line_tag_and_end_y_': '7feddcb124c34b784f767dce7bc8d30d24c2ba49181fe44a0997937dc43653bb',
    'stage_offset_line_y_shift_': 'fce7a92e5e704814d67565fe130434234adefdbf9c14570f72b7f32b52ef3b4b',
    'stage_offset_line_prefix_': 'c5d1354d43c9ad7c40c5831aaf1bb809797c2380bcc7abf48052477e17b7b477',
    'stage_offset_line_x_shift_': '63bff7ef20d0568e2ad409d49d753b6ef80f6e84d17d075d659f74d2978047e8',
    'stage_offset_line_saved_x_shift_': '3a9d80af01db6350cc3736aa8a414c0d303bfcab2ff86ba023992171b28daefe',
    'offset_clip_line_x_coordinates_': 'f250f9d8242588c037e0ffde6a1dc8263332b1c8c15a5ae08c60438bae716c50',
})
LEAF_CONTEXT_FIXUPS.update({
    'add_clip_vertical_start_': {47: ('addclipline_', True, 0)},
    'add_clip_horizontal_start_': {48: ('addclipline_', True, 0)},
    'start_clip_neighbor_lookup_': {9: ('_clipsectnum', False, 0)},
    'clip_neighbor_already_queued_': {9: ('_clipsectorlist', False, 0)},
    'push_clip_neighbor_': {4: ('_clipsectnum', False, 0), 15: ('_clipsectnum', False, 0), 27: ('_clipsectorlist', False, 0)},
    'push_line_tag_from_eax_': {5: ('addclipline_', True, 0)},
})
getcliplines_wall_lines_records = {
    'flat_groups': [2],
    'fixups': [
        [1, 88, 4, 9, True, [1, 2], [2, 1], 0, 'addclipline_'],
        [1, 188, 4, 9, True, [1, 2], [2, 1], 0, 'addclipline_'],
        [1, 329, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum'],
        [1, 349, 4, 9, False, [1, 2], [2, 3], 0, '_clipsectorlist'],
        [1, 416, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum'],
        [1, 427, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum'],
        [1, 439, 4, 9, False, [1, 2], [2, 3], 0, '_clipsectorlist'],
        [1, 650, 4, 9, True, [1, 2], [2, 1], 0, 'addclipline_'],
    ],
}
LEAF_CONTEXT_RECORDS.update(dict.fromkeys((
    'clip_vertical_edge_orientation_',
    'invert_clip_edge_offset_',
    'add_clip_vertical_start_',
    'clip_horizontal_edge_orientation_',
    'add_clip_horizontal_start_',
    'choose_clip_x_offset_sign_',
    'negate_clip_x_offset_',
    'choose_clip_y_offset_sign_',
    'negate_clip_y_offset_',
    'start_clip_neighbor_lookup_',
    'clip_neighbor_already_queued_',
    'previous_clip_neighbor_candidate_',
    'clip_neighbor_lookup_continues_',
    'clip_neighbor_lookup_found_',
    'push_clip_neighbor_',
    'advance_clip_wall_index_',
    'clip_sector_has_more_walls_',
    'advance_clip_wall_sector_',
    'stage_vertical_start_x_',
    'stage_vertical_end_arguments_',
    'stage_horizontal_start_x_',
    'stage_horizontal_end_arguments_',
    'stage_horizontal_end_y_',
    'push_line_tag_from_eax_',
    'push_line_tag_from_ebx_',
    'push_line_tag_from_edx_',
    'stage_offset_line_tag_and_end_y_',
    'stage_offset_line_y_shift_',
    'stage_offset_line_prefix_',
    'stage_offset_line_x_shift_',
    'stage_offset_line_saved_x_shift_',
    'offset_clip_line_x_coordinates_',
), getcliplines_wall_lines_records))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('symbol', choices=LEAVES)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        parser.error('Unknown FATE.EXE')
    offset, size = LEAVES[args.symbol]
    code_bindings = {}
    code, bindings = bind_leaf_details(args.object.read_bytes(), args.symbol, DATA_OFFSETS,
                                       address=offset-0x25600, functions=FUNCTION_ADDRESSES,
                                       absolute_code=CODE_OFFSETS, code_bindings=code_bindings)
    expected = exe[offset:offset+size]
    if code != expected:
        raise SystemExit(code_mismatch(args.symbol, code, expected, offset-0x25600))
    verify_leaf_relocations(code, bindings, read_le_fixups(exe)['pointers'], offset-0x25600,
                            code_bindings=code_bindings)
    print(f'PASS: {args.symbol} all {size} bytes and {len(bindings)} LE pointer targets match')
