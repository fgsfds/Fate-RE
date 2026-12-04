#if defined(BOARD_ACTOR_MAP_CONTEXT) || defined(SPRITE_MAP)
typedef char BoardMapWidths[sizeof(int)==4 && sizeof(short)==2 ? 1 : -1];
#ifdef SPRITE_MAP
extern volatile short sprite_actor_index[4096];
void set_map_index(int,int);
#pragma aux set_map_index "board_sprite_map_context_" parm [esi] [edx] modify exact [];
void set_map_index(int index,int value) { sprite_actor_index[index]=(short)value; }
#else
extern volatile short actor_sprite_index[501];
void set_map_index(int,int);
#pragma aux set_map_index "board_actor_map_context_" parm [edx] [edi] modify exact [];
void set_map_index(int index,int value) { actor_sprite_index[index]=(short)value; }
#endif
#else
/* Post-load resets and player initialization; only qualified phases are linked. */

typedef struct { short value; unsigned char stride[42]; } BoardTagField;
typedef union {
    long full;
    unsigned short low;
} BoardPresentationWidth;

typedef char BoardPostLoadLayout[
    sizeof(int) == 4 && sizeof(long) == 4 && sizeof(short) == 2 &&
    sizeof(BoardTagField) == 44 && sizeof(BoardPresentationWidth) == 4 ? 1 : -1];

extern volatile BoardTagField board_extra_field[4096];
extern volatile short actor_sprite_index[501], sprite_actor_index[4096];
extern volatile long player_x[16], player_y[16], player_z[16], player_horizon[16];
extern volatile long status_right_tenths[16], frame_player_height[16];
extern volatile long board_state_630bc[16], board_state_62edc[16];
extern volatile long frame_old_x[16], frame_old_y[16], frame_old_z[16];
extern volatile long frame_old_horizon[16], frame_old_height[16];
extern volatile short player_angle[16], player_sector[16], frame_previous_sector[16];
extern volatile short player_sprite[16], board_state_6304c[16], board_state_6317c[16];
extern volatile short frame_old_angle[16], status_minimum_width;
extern volatile unsigned char player_mode[16];
extern const volatile BoardPresentationWidth presentation_width;

extern void restore_board_actor_sprites(void);
#pragma aux restore_board_actor_sprites modify exact [eax];

/* The empty identities constrain the actual values at their uses. */
extern int in_eax(int);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern int in_ebx(int);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern int in_ecx(int);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern int in_esi(int);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern int in_edi(int);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];

/* The index and the sentinel remain live through each indexed word store. */
extern short actor_sprite_value(int, int);
#pragma aux actor_sprite_value = "" parm [edx] [edi] value [di] modify exact [];
extern short sprite_actor_value(int, int);
#pragma aux sprite_actor_value = "" parm [esi] [edx] value [dx] modify exact [];

/* Release scratch-register assumptions before the original two live values. */
extern void release_loop_scratch(void);
#pragma aux release_loop_scratch = "" modify exact [eax ebx ecx edx edi];

/* Forget caller scratch assumptions after the real indexed store. */
extern void release_after_map_store(void);
#pragma aux release_after_map_store = "" modify exact [eax ebx ecx esi edi];

extern void frame_address(void *);
#pragma aux frame_address = "" parm [eax] modify exact [eax];

/* Private locals total 12 bytes; the placed owner has 28. Selected code uses
 * only the shared index at SP+4. The compiler hoists the old-index copy; its
 * placed body edge preserves the original final EBP=4095. */
int prepare_loaded_board_postload(void);
#pragma aux prepare_loaded_board_postload value [eax] modify exact [eax];

int prepare_loaded_board_postload(void)
{
    volatile struct { int reserved, index; } frame;
    int slot, actor_unassigned, status;
    frame_address((void *)&frame);

    frame.index = in_edx(0);
    goto check_sprite_clear_index;

clear_sprite_state:
    {
        int previous=slot, zero, next;
        unsigned offset;
        release_loop_scratch();
        offset=(unsigned)in_eax(slot * 44);
        zero=in_esi(0);
        *(volatile short *)((volatile unsigned char *)&board_extra_field+offset)=(short)zero;
        next=in_eax(previous);
        frame.index=in_eax(next+1);
    }

check_sprite_clear_index:
    slot = in_esi(frame.index);
    if (slot < 4096)
        goto clear_sprite_state;

    frame.index = in_edi(0);
    actor_unassigned = in_edi(-1);
    goto check_actor_sprite_index;

clear_actor_sprite:
    {
        int next = in_ecx(slot + 1);
        actor_sprite_index[slot] = actor_sprite_value(slot, actor_unassigned);
        frame.index = in_ecx(next);
    }

check_actor_sprite_index:
    slot = in_edx(frame.index);
    if (slot <= 500)
        goto clear_actor_sprite;

    frame.index = in_ebx(0);
    goto check_sprite_actor_index;

clear_sprite_actor:
    {
        int next = slot + 1;
        sprite_actor_index[slot] = sprite_actor_value(slot, -1);
        release_after_map_store();
        frame.index = next;
    }

check_sprite_actor_index:
    slot = in_esi(frame.index);
    if (slot < 4096)
        goto clear_sprite_actor;

    restore_board_actor_sprites();

    status = in_esi(1000);
    frame.index = in_edi(0);
    goto check_sprite_scan_index;

scan_sprite:
    {
        long x, y, z, horizon;
        short angle, sector;
        unsigned short width;

        x = player_x[0];
        angle = player_angle[0];
        status_right_tenths[slot] = in_esi(status);
        player_x[slot] = x;
        player_angle[slot] = angle;
        board_state_630bc[slot] = 0;
        frame_player_height[slot] = 768;
        board_state_62edc[slot] = 0;

        y = player_y[0];
        sector = player_sector[0];
        player_y[slot] = y;
        player_sector[slot] = sector;
        frame_previous_sector[slot] = sector;
        player_mode[slot] = 3;
        player_horizon[slot] = 100;

        width = presentation_width.low;
        player_sprite[slot] = -1;
        z = player_z[0];
        /* The original increments the low word and stores its 16-bit result. */
        *(volatile unsigned short *)&status_minimum_width =
            (unsigned short)(width + 1U);

        frame_old_x[slot] = player_x[0];
        y = player_y[0];
        player_z[slot] = z;
        frame_old_y[slot] = y;
        z = player_z[0];
        board_state_6304c[slot] = 0;
        frame_old_z[slot] = z;
        horizon = player_horizon[0];
        board_state_6317c[slot] = 0;
        frame_old_horizon[slot] = horizon;
        frame_old_height[slot] = frame_player_height[0];
        {
            int angle_slot = in_edx(slot);
            frame_old_angle[angle_slot] = player_angle[0];
            frame.index = in_eax(angle_slot + 1);
        }
    }

check_sprite_scan_index:
    slot = in_eax(frame.index);
    if (slot < 16)
        goto scan_sprite;
    return slot;
}

#endif
