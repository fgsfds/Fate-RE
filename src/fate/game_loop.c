#include "bgeom.h"

extern unsigned char timer_enabled;
extern unsigned char quit_requested;
extern short special_sector, trigger_count, weapon_action, alternate_fire_requested;
extern short player_action, action_latch, holding_sprite, player_sector, viewed_player;
extern long loop_last_tick, ticks_per_step, input_clock;
extern unsigned long input_read_index, input_frame;
extern volatile long totalclock;
extern void update_mouse_held_sprite(void), process_gameplay_frame(void);
extern void spawn_counted_player_effect(void);
extern void interact_with_sector_sprites(short, short);
extern void update_gameplay(void), render_playback_frame(short, long), loop_finish(void);

void game_loop(void)
{
    long i;
    short start, end;
    walltype *cursor;

    timer_enabled = 1;
    while (!quit_requested) {
        special_sector = -1;
        trigger_count = 0;
        weapon_action = 0;
        alternate_fire_requested = 0;

        if (player_action) {
            if (!action_latch)
                action_latch = 1;
            else {
                player_action = 0;
                action_latch = 0;
            }
        }

        /* Wait two clock ticks, then drain the input ring before rendering. */
        while ((long)((unsigned long)totalclock - loop_last_tick) < 2)
            ;
        loop_last_tick = totalclock;
        update_mouse_held_sprite();
        ticks_per_step = 0;
        while (input_read_index != input_frame) {
            ticks_per_step++;
            process_gameplay_frame();
        }

        if ((long)weapon_action == 3)
            spawn_counted_player_effect();
        if (!holding_sprite) {
            interact_with_sector_sprites(0, player_sector);
            start = sector[player_sector].wallptr;
            end = start + sector[player_sector].wallnum;
            for (i = start, cursor = &wall[i]; i < end; i++, cursor++) {
                if (cursor->nextsector >= 0)
                    interact_with_sector_sprites(0, cursor->nextsector);
            }
        }

        update_gameplay();
        render_playback_frame(viewed_player,
                              (long)(((unsigned long)totalclock - input_clock) * 21845UL));
        loop_finish();
    }
    timer_enabled = 0;
}
