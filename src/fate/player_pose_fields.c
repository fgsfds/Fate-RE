/* Isolated pose fields that use the original owner's register and frame
   homes. A player slot in 0 through 15 supplies each table byte offset. */
typedef struct {
    long positioned_x;
    long geometry_player;
    long sprite_player;
    unsigned long prior_offset_or_pointer;
    long event_or_sprite_tile;
    unsigned long input_home;
} PoseFrameSuffix;

typedef char pose_frame_size[sizeof(PoseFrameSuffix)==24 ? 1 : -1];

extern volatile long pose_fields_view[16], pose_fields_status[16];
extern volatile long pose_fields_z[16];
extern long pose_fields_y[16], pose_fields_x[16];

/* EBP holds a board value during the shrink path and the player dword
   offset during the sprite and status setup. Each caller supplies it. */
extern unsigned long pose_fields_ebp(void);
#pragma aux pose_fields_ebp = "" value [ebp] modify exact [];

#define POSE_DWORD(array, offset) (*(volatile long *)((volatile unsigned char *)&(array)+(offset)))

long pose_fields_player_eax(unsigned long raw);
#pragma aux pose_fields_player_eax parm [esi] value [eax] modify exact [eax];
long pose_fields_player_eax(unsigned long raw)
{
    return (short)raw;
}

long pose_fields_player_edx(unsigned long raw);
#pragma aux pose_fields_player_edx parm [esi] value [edx] modify exact [edx];
long pose_fields_player_edx(unsigned long raw)
{
    return (short)raw;
}

long pose_fields_player_edi(unsigned long raw);
#pragma aux pose_fields_player_edi parm [esi] value [edi] modify exact [edi];
long pose_fields_player_edi(unsigned long raw)
{
    return (short)raw;
}

/* The private leaf's return occupies the word immediately before these
   six owner homes. The original placements retain the real frame. */
unsigned long pose_fields_shrink_input(volatile PoseFrameSuffix frame);
#pragma aux pose_fields_shrink_input parm caller [] value [edx] modify exact [edx];
unsigned long pose_fields_shrink_input(volatile PoseFrameSuffix frame)
{
    return frame.input_home;
}

unsigned long pose_fields_expand_input(volatile PoseFrameSuffix frame);
#pragma aux pose_fields_expand_input parm caller [] value [eax] modify exact [eax];
unsigned long pose_fields_expand_input(volatile PoseFrameSuffix frame)
{
    return frame.input_home;
}

long pose_fields_shrink_bit(unsigned long carrier);
#pragma aux pose_fields_shrink_bit parm [edx] value [edx] modify exact [edx];
long pose_fields_shrink_bit(unsigned long carrier)
{
    return (short)carrier;
}

long pose_fields_expand_bit(unsigned long carrier);
#pragma aux pose_fields_expand_bit parm [eax] value [eax] modify exact [eax];
long pose_fields_expand_bit(unsigned long carrier)
{
    return (short)carrier;
}

long pose_fields_view_load(unsigned long offset);
#pragma aux pose_fields_view_load parm [eax] value [ebp];
long pose_fields_view_load(unsigned long offset)
{
    return POSE_DWORD(pose_fields_view,offset);
}

int pose_fields_can_shrink(void);
#pragma aux pose_fields_can_shrink value [eax] modify exact [eax];
int pose_fields_can_shrink(void)
{
    return (long)pose_fields_ebp()>0x30;
}

long pose_fields_shrink_sixteenth_input(void);
#pragma aux pose_fields_shrink_sixteenth_input value [edx] modify exact [edx];
long pose_fields_shrink_sixteenth_input(void)
{
    return (long)pose_fields_ebp();
}

long pose_fields_shrink_value(void);
#pragma aux pose_fields_shrink_value value [ebx] modify exact [ebx];
long pose_fields_shrink_value(void)
{
    return (long)pose_fields_ebp();
}

unsigned long pose_fields_player_copy(unsigned long player);
#pragma aux pose_fields_player_copy parm [eax] value [ebp];
unsigned long pose_fields_player_copy(unsigned long player)
{
    return player;
}

void pose_fields_save_player(long player,volatile PoseFrameSuffix frame);
#pragma aux pose_fields_save_player parm caller [eax] [] modify exact [];
void pose_fields_save_player(long player,volatile PoseFrameSuffix frame)
{
    frame.sprite_player=player;
}

unsigned long pose_fields_dword_offset(void);
#pragma aux pose_fields_dword_offset value [ebp];
unsigned long pose_fields_dword_offset(void)
{
    return pose_fields_ebp()<<2;
}

long pose_fields_load_z(void);
#pragma aux pose_fields_load_z value [ecx] modify exact [ecx];
long pose_fields_load_z(void)
{
    return POSE_DWORD(pose_fields_z,pose_fields_ebp());
}

long pose_fields_load_y(void);
#pragma aux pose_fields_load_y value [ebx] modify exact [ebx];
long pose_fields_load_y(void)
{
    return POSE_DWORD(pose_fields_y,pose_fields_ebp());
}

long pose_fields_load_x(void);
#pragma aux pose_fields_load_x value [edx] modify exact [edx];
long pose_fields_load_x(void)
{
    return POSE_DWORD(pose_fields_x,pose_fields_ebp());
}

/* The status is read live after setsprite and the subsequent angle store. */
int pose_fields_inactive(void);
#pragma aux pose_fields_inactive value [eax] modify exact [eax];
int pose_fields_inactive(void)
{
    return POSE_DWORD(pose_fields_status,pose_fields_ebp())<0;
}

/* The valid-sector sound arm uses the original array addresses and EBP. */
long *pose_fields_sound_y(unsigned char *array);
#pragma aux pose_fields_sound_y parm [eax] value [eax] modify exact [eax];
long *pose_fields_sound_y(unsigned char *array)
{
    return (long *)(array+pose_fields_ebp());
}

long *pose_fields_sound_x(unsigned char *array);
#pragma aux pose_fields_sound_x parm [ecx] value [ecx] modify exact [ecx];
long *pose_fields_sound_x(unsigned char *array)
{
    return (long *)(array+pose_fields_ebp());
}

long pose_fields_reload_player(volatile PoseFrameSuffix frame);
#pragma aux pose_fields_reload_player parm caller [] value [eax] modify exact [eax];
long pose_fields_reload_player(volatile PoseFrameSuffix frame)
{
    return frame.sprite_player;
}
