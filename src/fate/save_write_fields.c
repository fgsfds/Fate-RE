#include "saveio.h"
#include "svfields.h"

/* Fixed-size write fields in original file order. The surrounding
 * game-data routine retains its dynamic records and control flow.
 * Only the field-call body links. The private result is the end
 * of the last completed item, derived from its actual transfer count. */

unsigned char *save_write_fields_0(RuntimeStream *);
#pragma aux save_write_fields_0 parm [edi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_0(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, local_player);
    SAVE_OBJECT(save_io_write, first_player);
    SAVE_OBJECT(save_io_write, next_player);
    SAVE_OBJECT(save_io_write, player_x);
    SAVE_OBJECT(save_io_write, player_y);
    SAVE_OBJECT(save_io_write, player_z);
    SAVE_OBJECT(save_io_write, player_horizon);
    SAVE_OBJECT(save_io_write, frame_player_height);
    SAVE_OBJECT(save_io_write, vertical_velocity);
    SAVE_OBJECT(save_io_write, player_angle);
    SAVE_OBJECT(save_io_write, player_sector);
    SAVE_OBJECT(save_io_write, frame_previous_sector);
    SAVE_OBJECT(save_io_write, player_sprite);
    SAVE_OBJECT(save_io_write, board_state_6317c);
    SAVE_OBJECT(save_io_write, board_state_630bc);
    SAVE_OBJECT(save_io_write, status_right_tenths);
    SAVE_OBJECT(save_io_write, board_state_6304c);
    SAVE_OBJECT(save_io_write, activation_latch);
    SAVE_OBJECT(save_io_write, player_mode);
    SAVE_OBJECT(save_io_write, horizontal_active);
    SAVE_OBJECT(save_io_write, save_state_5addc);
    SAVE_OBJECT(save_io_write, save_state_5adfc);
    SAVE_OBJECT(save_io_write, save_state_5abbc);
    SAVE_OBJECT(save_io_write, save_state_5abfc);
    SAVE_OBJECT(save_io_write, numsectors);
    return SAVE_END(numsectors);
}

unsigned char *save_write_fields_1(RuntimeStream *);
#pragma aux save_write_fields_1 parm [edi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_1(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, numwalls);
    return SAVE_END(numwalls);
}

unsigned char *save_write_fields_2(RuntimeStream *);
#pragma aux save_write_fields_2 parm [edi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_2(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, sprite);
    SAVE_OBJECT(save_io_write, headspritesect);
    SAVE_OBJECT(save_io_write, prevspritesect);
    SAVE_OBJECT(save_io_write, nextspritesect);
    SAVE_OBJECT(save_io_write, headspritestat);
    SAVE_OBJECT(save_io_write, prevspritestat);
    SAVE_OBJECT(save_io_write, nextspritestat);
    SAVE_OBJECT(save_io_write, keyboard_forward);
    SAVE_OBJECT(save_io_write, keyboard_strafe);
    SAVE_OBJECT(save_io_write, keyboard_turn);
    SAVE_OBJECT(save_io_write, selection);
    return SAVE_END(selection);
}

unsigned char *save_write_fields_3(RuntimeStream *);
#pragma aux save_write_fields_3 parm [edi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_3(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, input_actions);
    SAVE_OBJECT(save_io_write, rotate_saved_local_word);
    SAVE_OBJECT(save_io_write, second_player_selection);
    SAVE_OBJECT(save_io_write, second_player_input);
    SAVE_OBJECT(save_io_write, frame_current_input);
    SAVE_OBJECT(save_io_write, previous_input);
    SAVE_OBJECT(save_io_write, board_filename);
    SAVE_OBJECT(save_io_write, listener_index);
    SAVE_OBJECT(save_io_write, saved_mouse_buttons);
    SAVE_OBJECT(save_io_write, brightness);
    SAVE_OBJECT(save_io_write, activation_near_sector);
    SAVE_OBJECT(save_io_write, activation_near_wall);
    SAVE_OBJECT(save_io_write, activation_near_sprite);
    SAVE_OBJECT(save_io_write, actor_clock);
    SAVE_OBJECT(save_io_write, save_state_770ac);
    SAVE_OBJECT(save_io_write, use_near_distance);
    SAVE_OBJECT(save_io_write, board_state_1cf6c);
    SAVE_OBJECT(save_io_write, board_state_7deca);
    SAVE_OBJECT(save_io_write, teleport_sectors);
    SAVE_OBJECT(save_io_write, teleport_count);
    SAVE_OBJECT(save_io_write, wall_pan_sectors);
    SAVE_OBJECT(save_io_write, wall_pan_count);
    SAVE_OBJECT(save_io_write, pan_walls);
    SAVE_OBJECT(save_io_write, pan_wall_count);
    SAVE_OBJECT(save_io_write, floor_pan_sectors);
    SAVE_OBJECT(save_io_write, floor_pan_count);
    SAVE_OBJECT(save_io_write, drag_sectors);
    SAVE_OBJECT(save_io_write, drag_dx);
    SAVE_OBJECT(save_io_write, drag_dy);
    SAVE_OBJECT(save_io_write, drag_count);
    SAVE_OBJECT(save_io_write, drag_min_x);
    SAVE_OBJECT(save_io_write, drag_min_y);
    SAVE_OBJECT(save_io_write, drag_max_x);
    SAVE_OBJECT(save_io_write, drag_max_y);
    SAVE_OBJECT(save_io_write, drag_z);
    SAVE_OBJECT(save_io_write, swing_count);
    SAVE_OBJECT(save_io_write, swingwall);
    SAVE_OBJECT(save_io_write, swingsector);
    SAVE_OBJECT(save_io_write, swingangopen);
    SAVE_OBJECT(save_io_write, swingangclosed);
    SAVE_OBJECT(save_io_write, swingangopendir);
    SAVE_OBJECT(save_io_write, swingang);
    SAVE_OBJECT(save_io_write, swinganginc);
    SAVE_OBJECT(save_io_write, swingx);
    SAVE_OBJECT(save_io_write, swingy);
    SAVE_OBJECT(save_io_write, rotating_sectors);
    SAVE_OBJECT(save_io_write, rotating_angle);
    SAVE_OBJECT(save_io_write, rotating_sector_count);
    SAVE_OBJECT(save_io_write, rotating_wall_x);
    SAVE_OBJECT(save_io_write, rotating_wall_y);
    SAVE_OBJECT(save_io_write, rotating_x);
    SAVE_OBJECT(save_io_write, rotating_y);
    SAVE_OBJECT(save_io_write, subwaytracksector);
    SAVE_OBJECT(save_io_write, subwaynumsectors);
    SAVE_OBJECT(save_io_write, subway_count);
    SAVE_OBJECT(save_io_write, subwaystop);
    SAVE_OBJECT(save_io_write, subwaystopcnt);
    SAVE_OBJECT(save_io_write, subwaytrackx1);
    SAVE_OBJECT(save_io_write, subwaytracky1);
    SAVE_OBJECT(save_io_write, subwaytrackx2);
    SAVE_OBJECT(save_io_write, subwaytracky2);
    SAVE_OBJECT(save_io_write, subwayx);
    SAVE_OBJECT(save_io_write, subwaygoalstop);
    SAVE_OBJECT(save_io_write, subwayvel);
    SAVE_OBJECT(save_io_write, subwaypausetime);
    SAVE_OBJECT(save_io_write, fountain_wall);
    SAVE_OBJECT(save_io_write, fountain_count);
    SAVE_OBJECT(save_io_write, slime_sound_count);
    return SAVE_END(slime_sound_count);
}

unsigned char *save_write_fields_4(RuntimeStream *);
#pragma aux save_write_fields_4 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_4(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, restore_addresses);
    return SAVE_END(restore_addresses);
}

unsigned char *save_write_fields_5(RuntimeStream *);
#pragma aux save_write_fields_5 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_5(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, restore_values);
    SAVE_OBJECT(save_io_write, animatevel);
    SAVE_OBJECT(save_io_write, animateacc);
    SAVE_OBJECT(save_io_write, animatecnt);
    SAVE_OBJECT(save_io_write, totalclock);
    SAVE_OBJECT(save_io_write, last_tick);
    SAVE_OBJECT(save_io_write, save_state_287e74);
    SAVE_OBJECT(save_io_write, randomseed);
    SAVE_OBJECT(save_io_write, numpalookups);
    SAVE_OBJECT(save_io_write, visibility);
    SAVE_OBJECT(save_io_write, parallaxvisibility);
    return SAVE_END(parallaxvisibility);
}

unsigned char *save_write_fields_6(RuntimeStream *);
#pragma aux save_write_fields_6 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_6(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, parallaxyoffs);
    SAVE_OBJECT(save_io_write, pskyoff);
    SAVE_OBJECT(save_io_write, pskybits_fate);
    SAVE_OBJECT(save_io_write, loop_last_tick);
    SAVE_OBJECT(save_io_write, last_sequence_clock);
    SAVE_OBJECT(save_io_write, last_frame_tick);
    SAVE_OBJECT(save_io_write, level_sector_count);
    SAVE_OBJECT(save_io_write, level_sector_ids);
    SAVE_OBJECT(save_io_write, level_sector_x);
    SAVE_OBJECT(save_io_write, level_left_icon);
    SAVE_OBJECT(save_io_write, left_icon);
    SAVE_OBJECT(save_io_write, middle_icon);
    SAVE_OBJECT(save_io_write, right_icon);
    SAVE_OBJECT(save_io_write, activation_sprite_count);
    SAVE_OBJECT(save_io_write, activation_sprite_index);
    SAVE_OBJECT(save_io_write, activation_counter);
    SAVE_OBJECT(save_io_write, smoothed_mouse_dx);
    SAVE_OBJECT(save_io_write, toggled_word);
    SAVE_OBJECT(save_io_write, modified_levels);
    return SAVE_END(modified_levels);
}

unsigned char *save_write_fields_7(RuntimeStream *);
#pragma aux save_write_fields_7 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_7(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, destination_x);
    SAVE_OBJECT(save_io_write, destination_y);
    SAVE_OBJECT(save_io_write, destination_entry);
    SAVE_OBJECT(save_io_write, level_names);
    SAVE_OBJECT(save_io_write, difficulty_divisor);
    SAVE_OBJECT(save_io_write, effect_count);
    SAVE_OBJECT(save_io_write, effect_speed);
    SAVE_OBJECT(save_io_write, status_flag);
    SAVE_OBJECT(save_io_write, status_left_tenths);
    SAVE_OBJECT(save_io_write, toggled_mode);
    SAVE_OBJECT(save_io_write, item_enabled);
    SAVE_OBJECT(save_io_write, item_stock);
    SAVE_OBJECT(save_io_write, item_alternate_stock);
    SAVE_OBJECT(save_io_write, player_action);
    SAVE_OBJECT(save_io_write, loop_toggle_b);
    SAVE_OBJECT(save_io_write, ticks_per_step);
    SAVE_OBJECT(save_io_write, last_step_clock);
    SAVE_OBJECT(save_io_write, advance_clock);
    SAVE_OBJECT(save_io_write, board_state_7494c);
    SAVE_OBJECT(save_io_write, interaction_state_729dc);
    SAVE_OBJECT(save_io_write, sprite_actor_index);
    SAVE_OBJECT(save_io_write, actor_sprite_index);
    SAVE_OBJECT(save_io_write, actor_board);
    SAVE_OBJECT(save_io_write, startup_saved_actor_positions);
    SAVE_OBJECT(save_io_write, actor_enabled);
    SAVE_OBJECT(save_io_write, saved_actor_lotag);
    SAVE_OBJECT(save_io_write, actor_sequence_initial);
    SAVE_OBJECT(save_io_write, actor_health);
    SAVE_OBJECT(save_io_write, actor_z_offset);
    SAVE_OBJECT(save_io_write, actor_projectile_type);
    SAVE_OBJECT(save_io_write, actor_recovery_counter);
    SAVE_OBJECT(save_io_write, actor_visibility_timer);
    SAVE_OBJECT(save_io_write, sequence_actor_state);
    SAVE_OBJECT(save_io_write, sequence_actor_frame);
    SAVE_OBJECT(save_io_write, actor_engaged);
    SAVE_OBJECT(save_io_write, actor_x);
    SAVE_OBJECT(save_io_write, actor_y);
    SAVE_OBJECT(save_io_write, actor_sector);
    SAVE_OBJECT(save_io_write, startup_actor_waypoints);
    SAVE_OBJECT(save_io_write, patrol_points);
    SAVE_OBJECT(save_io_write, startup_actor_destinations);
    SAVE_OBJECT(save_io_write, actor_kind);
    SAVE_OBJECT(save_io_write, actor_mode);
    SAVE_OBJECT(save_io_write, actor_profile);
    SAVE_OBJECT(save_io_write, startup_actor_tile_rows);
    SAVE_OBJECT(save_io_write, actor_has_fired);
    SAVE_OBJECT(save_io_write, actor_templates);
    SAVE_OBJECT(save_io_write, weapon_action);
    SAVE_OBJECT(save_io_write, weapon_animation_state);
    SAVE_OBJECT(save_io_write, selected_weapon);
    SAVE_OBJECT(save_io_write, displayed_weapon);
    SAVE_OBJECT(save_io_write, weapon_tile);
    SAVE_OBJECT(save_io_write, weapon_x_offset);
    SAVE_OBJECT(save_io_write, weapon_y_offset);
    SAVE_OBJECT(save_io_write, close_hit_tile);
    SAVE_OBJECT(save_io_write, alternate_fire_requested);
    SAVE_OBJECT(save_io_write, force_attack_frame);
    SAVE_OBJECT(save_io_write, defer_mode_change);
    SAVE_OBJECT(save_io_write, player_hit_timer);
    SAVE_OBJECT(save_io_write, player_hit_x);
    SAVE_OBJECT(save_io_write, player_hit_y);
    SAVE_OBJECT(save_io_write, moving_sprite_count);
    SAVE_OBJECT(save_io_write, listed_sprites);
    SAVE_OBJECT(save_io_write, pan_sector_count);
    SAVE_OBJECT(save_io_write, pan_sectors);
    SAVE_OBJECT(save_io_write, float_sprite_count);
    SAVE_OBJECT(save_io_write, float_sprite_list);
    SAVE_OBJECT(save_io_write, projectile_count);
    SAVE_OBJECT(save_io_write, projectile_list);
    SAVE_OBJECT(save_io_write, active_sequence_count);
    SAVE_OBJECT(save_io_write, active_sequence_sprites);
    SAVE_OBJECT(save_io_write, map_x);
    SAVE_OBJECT(save_io_write, map_scale_or_y);
    SAVE_OBJECT(save_io_write, map_offset_y);
    SAVE_OBJECT(save_io_write, mouse_buttons);
    SAVE_OBJECT(save_io_write, mouse_dx);
    SAVE_OBJECT(save_io_write, mouse_dy);
    SAVE_OBJECT(save_io_write, button_latch_disabled);
    SAVE_OBJECT(save_io_write, held_sprite);
    SAVE_OBJECT(save_io_write, map_mode);
    SAVE_OBJECT(save_io_write, mouse_motion_disabled);
    SAVE_OBJECT(save_io_write, inventory_grid);
    return SAVE_END(inventory_grid);
}

unsigned char *save_write_fields_8(RuntimeStream *);
#pragma aux save_write_fields_8 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_write_fields_8(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_write, actor_target);
    SAVE_OBJECT(save_io_write, special_sector);
    SAVE_OBJECT(save_io_write, trigger_count);
    SAVE_OBJECT(save_io_write, trigger_sprite);
    return SAVE_END(trigger_sprite);
}
