/* The two slot routines transfer the same fields in the same order. Compile
 * each direction separately so Watcom keeps both complete return paths. */
#include "svfields.h"
#include "bgeom.h"

typedef struct SaveStream SaveStream;
typedef struct { char text[9]; } SlotBasename;
typedef struct {
    SlotBasename basename;
    char gap[3];
    char suffix[8];
} SlotFilename;
typedef struct { char text[13]; } LoadedMessage;
typedef struct { char text[12]; } SavedMessage;
typedef char SaveLayout[
    sizeof(SlotFilename) == 20 && sizeof(long *) == 4 && sizeof(long) == 4 &&
    sizeof(LoadedMessage) == 13 && sizeof(SavedMessage) == 12 ? 1 : -1
];

extern short player_count;
extern const SlotBasename load_basename, save_basename;
extern const char load_mode[], save_mode[], load_slot_format[], save_slot_format[];
extern const LoadedMessage save_loaded_message;
extern const SavedMessage save_saved_message;
extern unsigned char message_text[255], message_length;
extern unsigned long message_deadline;

extern int sprintf(char *, const char *, ...);
extern unsigned strlen(const char *);
extern SaveStream *fopen(const char *, const char *);
extern int fclose(SaveStream *);
extern unsigned fread(void *, unsigned, unsigned, SaveStream *);
extern unsigned fwrite(const void *, unsigned, unsigned, SaveStream *);
extern void initialize_board_entry(short);
extern int read_crusher_state(SaveStream *);
extern int write_crusher_state(SaveStream *);

/* The Watcom append copies forward. The end of a long name can overlap
 * suffix bytes that the routine has already consumed. */
extern char *append_slot_suffix(char *, const char *);
#pragma aux append_slot_suffix "strcat_"

#ifdef LOAD_GAME
#define TRANSFER(p, bytes) fread((void *)(p), (bytes), 1, stream)
int read_game_data(int slot)
#else
#define TRANSFER(p, bytes) fwrite((const void *)(p), (bytes), 1, stream)
int write_game_data(int slot)
#endif
{
    SlotFilename filename;
    SaveStream *stream;
    long i;
    unsigned long delay;

#ifdef LOAD_GAME
    sprintf(filename.suffix, load_slot_format, slot);
    filename.basename = load_basename;
    append_slot_suffix((char *)&filename, filename.suffix);
    stream = fopen((char *)&filename, load_mode);
#else
    sprintf(filename.suffix, save_slot_format, slot);
    filename.basename = save_basename;
    append_slot_suffix((char *)&filename, filename.suffix);
    stream = fopen((char *)&filename, save_mode);
#endif
    if (!stream)
        return -1;

    /* Only the open is checked. Even a short transfer advances to the
     * next record. Fixed arrays always occupy their full storage. */
#define FIELD(name) TRANSFER(&(name), sizeof(name))
    FIELD(player_count);
    FIELD(local_player);
    FIELD(first_player);
    FIELD(next_player);
#ifdef LOAD_GAME
    for (i = first_player; i >= 0; i = next_player[i])
        initialize_board_entry((short)i);
#endif

    /* Positions, view and movement */
    FIELD(player_x);
    FIELD(player_y);
    FIELD(player_z);
    FIELD(player_horizon);
    FIELD(frame_player_height);
    FIELD(vertical_velocity);
    FIELD(player_angle);
    FIELD(player_sector);
    FIELD(frame_previous_sector);
    FIELD(player_sprite);
    FIELD(board_state_6317c);
    FIELD(board_state_630bc);
    FIELD(status_right_tenths);
    FIELD(board_state_6304c);
    FIELD(activation_latch);
    FIELD(player_mode);
    FIELD(horizontal_active);
    FIELD(save_state_5addc);
    FIELD(save_state_5adfc);
    FIELD(save_state_5abbc);
    FIELD(save_state_5abfc);

    /* Variable map geometry and fixed sprite lists */
    FIELD(numsectors);
    TRANSFER(sector, sizeof(sector[0]) * numsectors);
    FIELD(numwalls);
    TRANSFER(wall, sizeof(wall[0]) * numwalls);
    FIELD(sprite);
    FIELD(headspritesect);
    FIELD(prevspritesect);
    FIELD(nextspritesect);
    FIELD(headspritestat);
    FIELD(prevspritestat);
    FIELD(nextspritestat);

    /* Input and board settings */
    FIELD(keyboard_forward);
    FIELD(keyboard_strafe);
    FIELD(keyboard_turn);
    FIELD(selection);
    FIELD(input_forward);
    FIELD(rotate_saved_local_a);
    FIELD(input_strafe);
    FIELD(rotate_saved_local_b);
    FIELD(input_turn);
    FIELD(rotate_saved_local_c);
    FIELD(input_actions);
    FIELD(rotate_saved_local_word);
    FIELD(second_player_selection);
    FIELD(second_player_input);
    FIELD(frame_current_input);
    FIELD(previous_input);
    FIELD(board_filename);
    FIELD(listener_index);
    FIELD(saved_mouse_buttons);
    FIELD(brightness);
    FIELD(activation_near_sector);
    FIELD(activation_near_wall);
    FIELD(activation_near_sprite);
    FIELD(actor_clock);
    FIELD(save_state_770ac);
    FIELD(use_near_distance);
    FIELD(board_state_1cf6c);
    FIELD(board_state_7deca);

    /* Moving geometry */
    FIELD(teleport_sectors);
    FIELD(teleport_count);
    FIELD(wall_pan_sectors);
    FIELD(wall_pan_count);
    FIELD(pan_walls);
    FIELD(pan_wall_count);
    FIELD(floor_pan_sectors);
    FIELD(floor_pan_count);
    FIELD(drag_sectors);
    FIELD(drag_dx);
    FIELD(drag_dy);
    FIELD(drag_count);
    FIELD(drag_min_x);
    FIELD(drag_min_y);
    FIELD(drag_max_x);
    FIELD(drag_max_y);
    FIELD(drag_z);

    /* Swing doors, rotating sectors and subway tracks */
    FIELD(swing_count);
    FIELD(swingwall);
    FIELD(swingsector);
    FIELD(swingangopen);
    FIELD(swingangclosed);
    FIELD(swingangopendir);
    FIELD(swingang);
    FIELD(swinganginc);
    FIELD(swingx);
    FIELD(swingy);
    FIELD(rotating_sectors);
    FIELD(rotating_angle);
    FIELD(rotating_sector_count);
    FIELD(rotating_wall_x);
    FIELD(rotating_wall_y);
    FIELD(rotating_x);
    FIELD(rotating_y);
    FIELD(subwaytracksector);
    FIELD(subwaynumsectors);
    FIELD(subway_count);
    FIELD(subwaystop);
    FIELD(subwaystopcnt);
    FIELD(subwaytrackx1);
    FIELD(subwaytracky1);
    FIELD(subwaytrackx2);
    FIELD(subwaytracky2);
    FIELD(subwayx);
    FIELD(subwaygoalstop);
    FIELD(subwayvel);
    FIELD(subwaypausetime);
    FIELD(fountain_wall);
    FIELD(fountain_count);
    FIELD(slime_sound_count);

    /* The file stores address words relative to four times the address
     * of sector. Use flat 32-bit arithmetic for all 512 slots, including
     * inactive entries, and undo the conversion even on a short write. */
#ifndef LOAD_GAME
    for (i = 511; i >= 0; --i)
        restore_addresses[i] = (long *)((unsigned long)restore_addresses[i] -
                                       (unsigned long)sector * 4);
#endif
    FIELD(restore_addresses);
    for (i = 511; i >= 0; --i) {
        unsigned long base = (unsigned long)sector;
        unsigned long address = (unsigned long)restore_addresses[i];
        restore_addresses[i] = (long *)(address + 4 * base);
    }

    /* Animation, clocks and rendering state */
    FIELD(restore_values);
    FIELD(animatevel);
    FIELD(animateacc);
    FIELD(animatecnt);
    FIELD(totalclock);
    FIELD(last_tick);
    FIELD(save_state_287e74);
    FIELD(randomseed);
    FIELD(numpalookups);
    FIELD(visibility);
    FIELD(parallaxvisibility);
    FIELD(parallaxtype);
    FIELD(parallaxyoffs);
    FIELD(pskyoff);
    FIELD(pskybits_fate);
    FIELD(loop_last_tick);
    FIELD(last_sequence_clock);
    FIELD(last_frame_tick);

    /* Level transitions and status */
    FIELD(level_sector_count);
    FIELD(level_sector_ids);
    FIELD(level_sector_x);
    FIELD(level_left_icon);
    FIELD(left_icon);
    FIELD(middle_icon);
    FIELD(right_icon);
    FIELD(activation_sprite_count);
    FIELD(activation_sprite_index);
    FIELD(activation_counter);
    FIELD(smoothed_mouse_dx);
    FIELD(toggled_word);
    FIELD(modified_levels);
    FIELD(loaded_level);
    FIELD(current_board);
    FIELD(destination_level);
    FIELD(destination_x);
    FIELD(destination_y);
    FIELD(destination_entry);
    FIELD(level_names);
    FIELD(difficulty_divisor);
    FIELD(effect_count);
    FIELD(effect_speed);
    FIELD(status_flag);
    FIELD(status_left_tenths);
    FIELD(toggled_mode);
    FIELD(item_enabled);
    FIELD(item_stock);
    FIELD(item_alternate_stock);
    FIELD(player_action);
    FIELD(loop_toggle_b);
    FIELD(ticks_per_step);
    FIELD(last_step_clock);
    FIELD(advance_clock);
    FIELD(board_state_7494c);
    FIELD(interaction_state_729dc);

    /* Actors and waypoints */
    FIELD(sprite_actor_index);
    FIELD(actor_sprite_index);
    FIELD(actor_board);
    FIELD(startup_saved_actor_positions);
    FIELD(actor_enabled);
    FIELD(saved_actor_lotag);
    FIELD(actor_sequence_initial);
    FIELD(actor_health);
    FIELD(actor_z_offset);
    FIELD(actor_projectile_type);
    FIELD(actor_recovery_counter);
    FIELD(actor_visibility_timer);
    FIELD(sequence_actor_state);
    FIELD(sequence_actor_frame);
    FIELD(actor_engaged);
    FIELD(actor_x);
    FIELD(actor_y);
    FIELD(actor_sector);
    FIELD(startup_actor_waypoints);
    FIELD(patrol_points);
    FIELD(startup_actor_destinations);
    FIELD(actor_kind);
    FIELD(actor_mode);
    FIELD(actor_profile);
    FIELD(startup_actor_tile_rows);
    FIELD(actor_has_fired);
    FIELD(actor_templates);

    /* Weapons and effects */
    FIELD(weapon_action);
    FIELD(weapon_animation_state);
    FIELD(selected_weapon);
    FIELD(displayed_weapon);
    FIELD(weapon_tile);
    FIELD(weapon_x_offset);
    FIELD(weapon_y_offset);
    FIELD(close_hit_tile);
    FIELD(alternate_fire_requested);
    FIELD(force_attack_frame);
    FIELD(defer_mode_change);
    FIELD(player_hit_timer);
    FIELD(player_hit_x);
    FIELD(player_hit_y);
    FIELD(moving_sprite_count);
    FIELD(listed_sprites);
    FIELD(pan_sector_count);
    FIELD(pan_sectors);
    FIELD(float_sprite_count);
    FIELD(float_sprite_list);
    FIELD(projectile_count);
    FIELD(projectile_list);
    FIELD(active_sequence_count);
    FIELD(active_sequence_sprites);

    /* Map, inventory and triggers */
    FIELD(map_x);
    FIELD(map_scale_or_y);
    FIELD(map_offset_y);
    FIELD(mouse_buttons);
    FIELD(mouse_dx);
    FIELD(mouse_dy);
    FIELD(button_latch_disabled);
    FIELD(held_sprite);
    FIELD(map_mode);
    FIELD(mouse_motion_disabled);
    FIELD(inventory_grid);
    FIELD(cursor_mode);
    FIELD(actor_target);
    FIELD(special_sector);
    FIELD(trigger_count);
    FIELD(trigger_sprite);
#undef FIELD
#undef TRANSFER

#ifdef LOAD_GAME
    read_crusher_state(stream);
    fclose(stream);
    for (i = first_player; i >= 0; i = next_player[i])
        initialize_board_entry((short)i);
    *(LoadedMessage *)message_text = save_loaded_message;
#else
    write_crusher_state(stream);
    fclose(stream);
    *(SavedMessage *)message_text = save_saved_message;
#endif
    message_length = (unsigned char)strlen((const char *)message_text);
    delay = (unsigned long)message_length << 4;
    message_deadline = totalclock + 360UL + delay;
    return 0;
}
