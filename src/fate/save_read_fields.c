#include "saveio.h"
#include "svfields.h"

/* Fixed-size read fields in original file order. The surrounding
 * game-data routine retains its dynamic records and control flow.
 * Only the field-call body links. The private result is the end
 * of the last completed item, derived from its actual transfer count. */

unsigned char *save_read_fields_0(RuntimeStream *);
#pragma aux save_read_fields_0 parm [edi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_0(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, local_player);
    SAVE_OBJECT(save_io_read, first_player);
    SAVE_OBJECT(save_io_read, next_player);
    return SAVE_END(next_player);
}

unsigned char *save_read_fields_1(RuntimeStream *);
#pragma aux save_read_fields_1 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_1(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, player_x);
    SAVE_OBJECT(save_io_read, player_y);
    SAVE_OBJECT(save_io_read, player_z);
    SAVE_OBJECT(save_io_read, player_horizon);
    SAVE_OBJECT(save_io_read, frame_player_height);
    SAVE_OBJECT(save_io_read, vertical_velocity);
    SAVE_OBJECT(save_io_read, player_angle);
    SAVE_OBJECT(save_io_read, player_sector);
    SAVE_OBJECT(save_io_read, frame_previous_sector);
    SAVE_OBJECT(save_io_read, player_sprite);
    SAVE_OBJECT(save_io_read, board_state_6317c);
    SAVE_OBJECT(save_io_read, board_state_630bc);
    SAVE_OBJECT(save_io_read, status_right_tenths);
    SAVE_OBJECT(save_io_read, board_state_6304c);
    SAVE_OBJECT(save_io_read, activation_latch);
    SAVE_OBJECT(save_io_read, player_mode);
    SAVE_OBJECT(save_io_read, horizontal_active);
    SAVE_OBJECT(save_io_read, save_state_5addc);
    SAVE_OBJECT(save_io_read, save_state_5adfc);
    SAVE_OBJECT(save_io_read, save_state_5abbc);
    SAVE_OBJECT(save_io_read, save_state_5abfc);
    SAVE_OBJECT(save_io_read, numsectors);
    return SAVE_END(numsectors);
}

unsigned char *save_read_fields_2(RuntimeStream *);
#pragma aux save_read_fields_2 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_2(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, numwalls);
    return SAVE_END(numwalls);
}

unsigned char *save_read_fields_3(RuntimeStream *);
#pragma aux save_read_fields_3 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_3(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, sprite);
    SAVE_OBJECT(save_io_read, headspritesect);
    SAVE_OBJECT(save_io_read, prevspritesect);
    SAVE_OBJECT(save_io_read, nextspritesect);
    SAVE_OBJECT(save_io_read, headspritestat);
    SAVE_OBJECT(save_io_read, prevspritestat);
    SAVE_OBJECT(save_io_read, nextspritestat);
    SAVE_OBJECT(save_io_read, keyboard_forward);
    SAVE_OBJECT(save_io_read, keyboard_strafe);
    SAVE_OBJECT(save_io_read, keyboard_turn);
    SAVE_OBJECT(save_io_read, selection);
    return SAVE_END(selection);
}

unsigned char *save_read_fields_4(RuntimeStream *);
#pragma aux save_read_fields_4 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_4(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, input_actions);
    SAVE_OBJECT(save_io_read, rotate_saved_local_word);
    SAVE_OBJECT(save_io_read, second_player_selection);
    SAVE_OBJECT(save_io_read, second_player_input);
    SAVE_OBJECT(save_io_read, frame_current_input);
    SAVE_OBJECT(save_io_read, previous_input);
    SAVE_OBJECT(save_io_read, board_filename);
    SAVE_OBJECT(save_io_read, listener_index);
    SAVE_OBJECT(save_io_read, saved_mouse_buttons);
    SAVE_OBJECT(save_io_read, brightness);
    SAVE_OBJECT(save_io_read, activation_near_sector);
    SAVE_OBJECT(save_io_read, activation_near_wall);
    SAVE_OBJECT(save_io_read, activation_near_sprite);
    SAVE_OBJECT(save_io_read, actor_clock);
    SAVE_OBJECT(save_io_read, save_state_770ac);
    SAVE_OBJECT(save_io_read, use_near_distance);
    SAVE_OBJECT(save_io_read, board_state_1cf6c);
    SAVE_OBJECT(save_io_read, board_state_7deca);
    SAVE_OBJECT(save_io_read, teleport_sectors);
    SAVE_OBJECT(save_io_read, teleport_count);
    SAVE_OBJECT(save_io_read, wall_pan_sectors);
    SAVE_OBJECT(save_io_read, wall_pan_count);
    SAVE_OBJECT(save_io_read, pan_walls);
    SAVE_OBJECT(save_io_read, pan_wall_count);
    SAVE_OBJECT(save_io_read, floor_pan_sectors);
    SAVE_OBJECT(save_io_read, floor_pan_count);
    SAVE_OBJECT(save_io_read, drag_sectors);
    SAVE_OBJECT(save_io_read, drag_dx);
    SAVE_OBJECT(save_io_read, drag_dy);
    SAVE_OBJECT(save_io_read, drag_count);
    SAVE_OBJECT(save_io_read, drag_min_x);
    SAVE_OBJECT(save_io_read, drag_min_y);
    SAVE_OBJECT(save_io_read, drag_max_x);
    SAVE_OBJECT(save_io_read, drag_max_y);
    SAVE_OBJECT(save_io_read, drag_z);
    SAVE_OBJECT(save_io_read, swing_count);
    SAVE_OBJECT(save_io_read, swingwall);
    SAVE_OBJECT(save_io_read, swingsector);
    SAVE_OBJECT(save_io_read, swingangopen);
    SAVE_OBJECT(save_io_read, swingangclosed);
    SAVE_OBJECT(save_io_read, swingangopendir);
    SAVE_OBJECT(save_io_read, swingang);
    SAVE_OBJECT(save_io_read, swinganginc);
    SAVE_OBJECT(save_io_read, swingx);
    SAVE_OBJECT(save_io_read, swingy);
    SAVE_OBJECT(save_io_read, rotating_sectors);
    SAVE_OBJECT(save_io_read, rotating_angle);
    SAVE_OBJECT(save_io_read, rotating_sector_count);
    SAVE_OBJECT(save_io_read, rotating_wall_x);
    SAVE_OBJECT(save_io_read, rotating_wall_y);
    SAVE_OBJECT(save_io_read, rotating_x);
    SAVE_OBJECT(save_io_read, rotating_y);
    SAVE_OBJECT(save_io_read, subwaytracksector);
    SAVE_OBJECT(save_io_read, subwaynumsectors);
    SAVE_OBJECT(save_io_read, subway_count);
    SAVE_OBJECT(save_io_read, subwaystop);
    SAVE_OBJECT(save_io_read, subwaystopcnt);
    SAVE_OBJECT(save_io_read, subwaytrackx1);
    SAVE_OBJECT(save_io_read, subwaytracky1);
    SAVE_OBJECT(save_io_read, subwaytrackx2);
    SAVE_OBJECT(save_io_read, subwaytracky2);
    SAVE_OBJECT(save_io_read, subwayx);
    SAVE_OBJECT(save_io_read, subwaygoalstop);
    SAVE_OBJECT(save_io_read, subwayvel);
    SAVE_OBJECT(save_io_read, subwaypausetime);
    SAVE_OBJECT(save_io_read, fountain_wall);
    SAVE_OBJECT(save_io_read, fountain_count);
    SAVE_OBJECT(save_io_read, slime_sound_count);
    return SAVE_END(slime_sound_count);
}

unsigned char *save_read_fields_5(RuntimeStream *);
#pragma aux save_read_fields_5 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_5(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, restore_values);
    SAVE_OBJECT(save_io_read, animatevel);
    SAVE_OBJECT(save_io_read, animateacc);
    SAVE_OBJECT(save_io_read, animatecnt);
    SAVE_OBJECT(save_io_read, totalclock);
    SAVE_OBJECT(save_io_read, last_tick);
    SAVE_OBJECT(save_io_read, save_state_287e74);
    SAVE_OBJECT(save_io_read, randomseed);
    SAVE_OBJECT(save_io_read, numpalookups);
    SAVE_OBJECT(save_io_read, visibility);
    SAVE_OBJECT(save_io_read, parallaxvisibility);
    return SAVE_END(parallaxvisibility);
}

unsigned char *save_read_fields_6(RuntimeStream *);
#pragma aux save_read_fields_6 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_6(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, parallaxyoffs);
    SAVE_OBJECT(save_io_read, pskyoff);
    SAVE_OBJECT(save_io_read, pskybits_fate);
    SAVE_OBJECT(save_io_read, loop_last_tick);
    SAVE_OBJECT(save_io_read, last_sequence_clock);
    SAVE_OBJECT(save_io_read, last_frame_tick);
    SAVE_OBJECT(save_io_read, level_sector_count);
    SAVE_OBJECT(save_io_read, level_sector_ids);
    SAVE_OBJECT(save_io_read, level_sector_x);
    SAVE_OBJECT(save_io_read, level_left_icon);
    SAVE_OBJECT(save_io_read, left_icon);
    SAVE_OBJECT(save_io_read, middle_icon);
    SAVE_OBJECT(save_io_read, right_icon);
    SAVE_OBJECT(save_io_read, activation_sprite_count);
    SAVE_OBJECT(save_io_read, activation_sprite_index);
    SAVE_OBJECT(save_io_read, activation_counter);
    SAVE_OBJECT(save_io_read, smoothed_mouse_dx);
    SAVE_OBJECT(save_io_read, toggled_word);
    SAVE_OBJECT(save_io_read, modified_levels);
    return SAVE_END(modified_levels);
}

unsigned char *save_read_fields_7(RuntimeStream *);
#pragma aux save_read_fields_7 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_7(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, destination_x);
    SAVE_OBJECT(save_io_read, destination_y);
    SAVE_OBJECT(save_io_read, destination_entry);
    SAVE_OBJECT(save_io_read, level_names);
    SAVE_OBJECT(save_io_read, difficulty_divisor);
    SAVE_OBJECT(save_io_read, effect_count);
    SAVE_OBJECT(save_io_read, effect_speed);
    SAVE_OBJECT(save_io_read, status_flag);
    SAVE_OBJECT(save_io_read, status_left_tenths);
    SAVE_OBJECT(save_io_read, toggled_mode);
    SAVE_OBJECT(save_io_read, item_enabled);
    SAVE_OBJECT(save_io_read, item_stock);
    SAVE_OBJECT(save_io_read, item_alternate_stock);
    SAVE_OBJECT(save_io_read, player_action);
    SAVE_OBJECT(save_io_read, loop_toggle_b);
    SAVE_OBJECT(save_io_read, ticks_per_step);
    SAVE_OBJECT(save_io_read, last_step_clock);
    SAVE_OBJECT(save_io_read, advance_clock);
    SAVE_OBJECT(save_io_read, board_state_7494c);
    SAVE_OBJECT(save_io_read, interaction_state_729dc);
    SAVE_OBJECT(save_io_read, sprite_actor_index);
    SAVE_OBJECT(save_io_read, actor_sprite_index);
    SAVE_OBJECT(save_io_read, actor_board);
    SAVE_OBJECT(save_io_read, startup_saved_actor_positions);
    SAVE_OBJECT(save_io_read, actor_enabled);
    SAVE_OBJECT(save_io_read, saved_actor_lotag);
    SAVE_OBJECT(save_io_read, actor_sequence_initial);
    SAVE_OBJECT(save_io_read, actor_health);
    SAVE_OBJECT(save_io_read, actor_z_offset);
    SAVE_OBJECT(save_io_read, actor_projectile_type);
    SAVE_OBJECT(save_io_read, actor_recovery_counter);
    SAVE_OBJECT(save_io_read, actor_visibility_timer);
    SAVE_OBJECT(save_io_read, sequence_actor_state);
    SAVE_OBJECT(save_io_read, sequence_actor_frame);
    SAVE_OBJECT(save_io_read, actor_engaged);
    SAVE_OBJECT(save_io_read, actor_x);
    SAVE_OBJECT(save_io_read, actor_y);
    SAVE_OBJECT(save_io_read, actor_sector);
    SAVE_OBJECT(save_io_read, startup_actor_waypoints);
    SAVE_OBJECT(save_io_read, patrol_points);
    SAVE_OBJECT(save_io_read, startup_actor_destinations);
    SAVE_OBJECT(save_io_read, actor_kind);
    SAVE_OBJECT(save_io_read, actor_mode);
    SAVE_OBJECT(save_io_read, actor_profile);
    SAVE_OBJECT(save_io_read, startup_actor_tile_rows);
    SAVE_OBJECT(save_io_read, actor_has_fired);
    SAVE_OBJECT(save_io_read, actor_templates);
    SAVE_OBJECT(save_io_read, weapon_action);
    SAVE_OBJECT(save_io_read, weapon_animation_state);
    SAVE_OBJECT(save_io_read, selected_weapon);
    SAVE_OBJECT(save_io_read, displayed_weapon);
    SAVE_OBJECT(save_io_read, weapon_tile);
    SAVE_OBJECT(save_io_read, weapon_x_offset);
    SAVE_OBJECT(save_io_read, weapon_y_offset);
    SAVE_OBJECT(save_io_read, close_hit_tile);
    SAVE_OBJECT(save_io_read, alternate_fire_requested);
    SAVE_OBJECT(save_io_read, force_attack_frame);
    SAVE_OBJECT(save_io_read, defer_mode_change);
    SAVE_OBJECT(save_io_read, player_hit_timer);
    SAVE_OBJECT(save_io_read, player_hit_x);
    SAVE_OBJECT(save_io_read, player_hit_y);
    SAVE_OBJECT(save_io_read, moving_sprite_count);
    SAVE_OBJECT(save_io_read, listed_sprites);
    SAVE_OBJECT(save_io_read, pan_sector_count);
    SAVE_OBJECT(save_io_read, pan_sectors);
    SAVE_OBJECT(save_io_read, float_sprite_count);
    SAVE_OBJECT(save_io_read, float_sprite_list);
    SAVE_OBJECT(save_io_read, projectile_count);
    SAVE_OBJECT(save_io_read, projectile_list);
    SAVE_OBJECT(save_io_read, active_sequence_count);
    SAVE_OBJECT(save_io_read, active_sequence_sprites);
    SAVE_OBJECT(save_io_read, map_x);
    SAVE_OBJECT(save_io_read, map_scale_or_y);
    SAVE_OBJECT(save_io_read, map_offset_y);
    SAVE_OBJECT(save_io_read, mouse_buttons);
    SAVE_OBJECT(save_io_read, mouse_dx);
    SAVE_OBJECT(save_io_read, mouse_dy);
    SAVE_OBJECT(save_io_read, button_latch_disabled);
    SAVE_OBJECT(save_io_read, held_sprite);
    SAVE_OBJECT(save_io_read, map_mode);
    SAVE_OBJECT(save_io_read, mouse_motion_disabled);
    SAVE_OBJECT(save_io_read, inventory_grid);
    return SAVE_END(inventory_grid);
}

unsigned char *save_read_fields_8(RuntimeStream *);
#pragma aux save_read_fields_8 parm [esi] value [ebx] modify exact [eax ebx ecx edx];
unsigned char *save_read_fields_8(RuntimeStream *stream)
{
    unsigned result;
    SAVE_OBJECT(save_io_read, actor_target);
    SAVE_OBJECT(save_io_read, special_sector);
    SAVE_OBJECT(save_io_read, trigger_count);
    SAVE_OBJECT(save_io_read, trigger_sprite);
    return SAVE_END(trigger_sprite);
}
