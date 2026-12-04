#pragma pack(push, 1)
/* Frame and arithmetic operations recovered from board_environment_update.asm.
   Only verified instruction bodies are placed; compiler returns stay unlinked. */

typedef union {
    unsigned long full;
    short low;
    unsigned char byte[4];
} WordHome;

/* Caller-cleaned by-value tail at ESP+4. The owner has rotated Y at ESP+0. */
typedef struct {
    long rotation_x;
    long current_player_sector;
    volatile WordHome shade;
    long collision_clear, collision_retries;
    volatile WordHome sector_num, wall_stop;
    WordHome saved_hinge_angle, player;
    volatile WordHome wall_start;
} PulseFrame;

#pragma pack(pop)

typedef char pulse_frame_size[sizeof(PulseFrame) == 40 ? 1 : -1];


/* The shift's true value stays in EAX before the addition. */
extern unsigned long pulse_shifted(unsigned long);
#pragma aux pulse_shifted = "" parm [eax] value [eax] modify exact [];

unsigned long pulse_sector_group(unsigned long sector_copy, unsigned long sector_index);
#pragma aux pulse_sector_group parm [eax] [edx] value [eax] modify exact [eax];
unsigned long pulse_sector_group(unsigned long sector_copy, unsigned long sector_index)
{
    return pulse_shifted(sector_copy << 2) + sector_index;
}

unsigned long pulse_read_shade(unsigned long old_shade, PulseFrame frame);
#pragma aux pulse_read_shade parm caller [edx] [] value [edx] modify exact [edx];
unsigned long pulse_read_shade(unsigned long old_shade, PulseFrame frame)
{
    WordHome shade;

    shade.full = old_shade;
    shade.byte[0] = frame.shade.byte[0];
    return shade.full;
}

void pulse_store_first_wall(unsigned long value, PulseFrame frame);
#pragma aux pulse_store_first_wall parm caller [edx] [] modify exact [];
void pulse_store_first_wall(unsigned long value, volatile PulseFrame frame)
{
    frame.wall_start.full = value;
}

unsigned long pulse_wall_end(unsigned long first_wall, unsigned long count);
#pragma aux pulse_wall_end parm [edx] [ebx] value [edx] modify exact [edx];
unsigned long pulse_wall_end(unsigned long first_wall, unsigned long count)
{
    return first_wall + count;
}

long pulse_read_first_wall(PulseFrame frame);
#pragma aux pulse_read_first_wall parm caller [] value [esi] modify exact [esi];
long pulse_read_first_wall(PulseFrame frame)
{
    return frame.wall_start.low;
}

void pulse_store_wall_end(unsigned long value, PulseFrame frame);
#pragma aux pulse_store_wall_end parm caller [edx] [] modify exact [];
void pulse_store_wall_end(unsigned long value, volatile PulseFrame frame)
{
    frame.wall_stop.full = value;
}

