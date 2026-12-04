/* Qualified spans retain the original owner frame and unplaced REP copy.
 * C contexts require valid tile indices, <=64 collected walls, <=15 activation
 * entries, <=16 lotag-3 entries, and DF=0 for the private snapshot lowering. */
/* Final board setup continuation after the sector loop. */

typedef struct { long x, y; unsigned long z; } BoardPosition;
typedef struct {
    unsigned char prefix[26];
    short lotag;
    unsigned char suffix[4];
} BoardWall;
typedef struct {
    BoardPosition position;
    unsigned short cstat;
    short tile;
    unsigned char appearance[5], yrepeat, motion[16];
    unsigned short lotag, hitag;
    short extra;
} BoardSprite;
typedef struct {
    int reserved, index;
} BoardFinalFrame;

typedef char BoardFinalLayout[
    sizeof(short) == 2 && sizeof(int) == 4 && sizeof(long) == 4 &&
    sizeof(BoardPosition) == 12 && sizeof(BoardWall) == 32 &&
    sizeof(BoardSprite) == 44 && sizeof(BoardFinalFrame) == 8 ? 1 : -1];

extern const volatile signed char board_final_current_level;
extern const volatile short board_final_numwalls, board_final_first_player, board_final_player_sector[16], board_final_tile_height[4096];
extern const volatile BoardWall board_final_wall[8192];
extern volatile BoardSprite board_final_sprite[4096];
extern volatile BoardPosition board_final_frame_sprite_positions[4096];
extern volatile short board_final_board_state_7decc, board_final_board_state_1ceec[64];
extern volatile short board_final_activation_sprite_count, board_final_activation_sprite_index[16];
extern volatile unsigned char board_final_activation_counter[16];
extern volatile short board_final_board_state_7494c[16], board_final_board_state_7deca, board_final_board_state_1cf6c[16];
extern volatile long board_final_numinterpolations, board_final_actor_clock, board_final_last_tick, board_final_rotate_saved_clock;
extern volatile long board_final_startofdynamicinterpolations;

extern void init_crush_bank(long);
#pragma aux init_crush_bank parm [eax] modify exact [eax];
extern void activate_initial_crushers(long);
#pragma aux activate_initial_crushers parm [eax] modify exact [eax];
extern void finalize_board_state(long);
#pragma aux finalize_board_state parm [eax] modify exact [eax];
#ifdef BOARD_FINAL_VALUES_CONTEXT
extern long zero_in_ebx(long);
#pragma aux zero_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long zero_in_edx(long);
#pragma aux zero_in_edx = "" parm [edx] value [edx] modify exact [];
#endif
extern void frame_address(void *);
#pragma aux frame_address = "" parm [eax] modify exact [eax];

/* The private result leaves the final interpolation count in EAX. */
long prepare_board_final_state(void);
#ifdef BOARD_FINAL_VALUES_CONTEXT
#pragma aux prepare_board_final_state "board_final_values_context_" value [eax] modify exact [eax];
#else
#pragma aux prepare_board_final_state value [eax] modify exact [eax];
#endif

long prepare_board_final_state(void)
{
    volatile BoardFinalFrame frame;
    int index, wall_count, table_slot, selected_index;
    long interpolation_count
#ifdef BOARD_FINAL_VALUES_CONTEXT
        ,reset_wall_count,reset_clocks
#endif
        ;

    frame_address((void *)&frame);
    init_crush_bank(board_final_current_level);
#ifdef BOARD_FINAL_VALUES_CONTEXT
    reset_wall_count=zero_in_ebx(0);
#endif
    activate_initial_crushers(board_final_current_level);
#ifdef BOARD_FINAL_VALUES_CONTEXT
    board_final_board_state_7decc=(short)reset_wall_count;
#else
    board_final_board_state_7decc=0;
#endif
    frame.index = 0;
    goto check_wall_index;

scan_wall_tags:
    if (board_final_wall[index].lotag == 1) {
        table_slot = board_final_board_state_7decc;
        selected_index = frame.index;
        board_final_board_state_1ceec[table_slot] = (short)selected_index;
        board_final_board_state_7decc = (short)(table_slot + 1);
    }
    ++frame.index;

check_wall_index:
    index = frame.index;
    wall_count = board_final_numwalls;
    if (index < wall_count)
        goto scan_wall_tags;

    frame.index = 0;
    goto check_adjust_sprite;

adjust_sprite:
    {
        if ((board_final_sprite[index].lotag & 0xffU) == 100U) {
            short tile = board_final_sprite[index].tile;
            long height = board_final_tile_height[tile];
            unsigned char repeat = board_final_sprite[index].yrepeat;
            unsigned long z = board_final_sprite[index].position.z;
            unsigned short cstat = board_final_sprite[index].cstat;

            board_final_sprite[index].position.z =
                z - (unsigned long)(height * repeat * 2L);
            board_final_sprite[index].cstat = (unsigned short)(cstat | 0x181U);
        }
        ++frame.index;
    }
check_adjust_sprite:
    index=frame.index;
    if(index<4096)goto adjust_sprite;

    board_final_activation_sprite_count = 0;
    board_final_board_state_7deca = 0;
    frame.index = 0;
    goto check_activate_sprite;

activate_sprite:
    {
        short tile = board_final_sprite[index].tile;
        unsigned short hitag;

        if (tile >= 0x3a6 && tile <= 0x3a9) {
            table_slot = board_final_activation_sprite_count + 1;
            board_final_activation_sprite_count = (short)table_slot;
            selected_index = frame.index;
            board_final_activation_sprite_index[table_slot] = (short)selected_index;
            board_final_activation_counter[table_slot] = 0;
        }
        hitag = board_final_sprite[frame.index].hitag & 0xffU;
        if (hitag >= 1 && hitag <= 15)
            board_final_board_state_7494c[hitag] = (short)frame.index;
        if ((board_final_sprite[frame.index].lotag & 0xffU) == 3U) {
            table_slot = board_final_board_state_7deca;
            selected_index = frame.index;
            board_final_board_state_1cf6c[table_slot] = (short)selected_index;
            board_final_board_state_7deca = (short)(table_slot + 1);
        }
        ++frame.index;
    }
check_activate_sprite:
    index=frame.index;
    if(index<4096)goto activate_sprite;

    frame.index = 4095;
    goto check_snapshot_sprite;

snapshot_sprite:
    {
        board_final_frame_sprite_positions[index] = board_final_sprite[index].position;
        frame.index = index - 1;
    }
check_snapshot_sprite:
    index=frame.index;
    if(index>=0)goto snapshot_sprite;

#ifdef BOARD_FINAL_VALUES_CONTEXT
    reset_clocks=zero_in_edx(0);
#endif
    finalize_board_state(board_final_player_sector[board_final_first_player]);
    interpolation_count = board_final_numinterpolations;
#ifdef BOARD_FINAL_VALUES_CONTEXT
    board_final_actor_clock=reset_clocks;
    board_final_last_tick=reset_clocks;
    board_final_rotate_saved_clock=reset_clocks;
#else
    board_final_actor_clock=0;
    board_final_last_tick=0;
    board_final_rotate_saved_clock=0;
#endif
    board_final_startofdynamicinterpolations = interpolation_count;
    return interpolation_count;
}
