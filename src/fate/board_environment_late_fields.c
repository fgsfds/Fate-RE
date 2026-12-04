/* Frame and arithmetic helpers for update_board_environment.
   The caller-cleaned 40-byte argument starts at ESP+4. */
#pragma pack(push, 1)
typedef union {
    unsigned long full;
    short low;
} WordHome;

typedef struct {
    long rotation_x;
    long current_player_sector;
    long phase_value; /* Group list cursor, then original controller speed. */
    long collision_clear, collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} LateFrame;
#pragma pack(pop)

typedef char late_frame_size[sizeof(LateFrame)==40 ? 1 : -1];
typedef char late_word_size[sizeof(WordHome)==4 && sizeof(short)==2 ? 1 : -1];

unsigned long late_add_wall_width(unsigned long first, unsigned long count);
#pragma aux late_add_wall_width parm [edx] [esi] value [edx] modify exact [edx];
unsigned long late_add_wall_width(unsigned long first, unsigned long count)
{
    return first + count;
}

long late_read_sector_esi(LateFrame frame);
#pragma aux late_read_sector_esi parm caller [] value [esi] modify exact [esi];
long late_read_sector_esi(LateFrame frame)
{
    return frame.sector_num.low;
}

long late_read_phase_ecx(LateFrame frame);
#pragma aux late_read_phase_ecx parm caller [] value [ecx] modify exact [ecx];
long late_read_phase_ecx(LateFrame frame)
{
    return frame.phase_value;
}

void late_save_player_sector(long sector, LateFrame frame);
#pragma aux late_save_player_sector parm caller [eax] [] modify exact [];
void late_save_player_sector(long sector, volatile LateFrame frame)
{
    frame.current_player_sector = sector;
}

unsigned long late_read_player_ecx(LateFrame frame);
#pragma aux late_read_player_ecx parm caller [] value [ecx] modify exact [ecx];
unsigned long late_read_player_ecx(LateFrame frame)
{
    return frame.player.full;
}

unsigned long late_group_row_size(unsigned long index);
#pragma aux late_group_row_size parm [ebx] value [ebx] modify exact [ebx];
unsigned long late_group_row_size(unsigned long index)
{
    return index << 8;
}

long late_read_phase_ebx(LateFrame frame);
#pragma aux late_read_phase_ebx parm caller [] value [ebx] modify exact [ebx];
long late_read_phase_ebx(LateFrame frame)
{
    return frame.phase_value;
}

int late_original_speed_negative(LateFrame frame);
#pragma aux late_original_speed_negative parm caller [] value [eax] modify exact [eax];
int late_original_speed_negative(LateFrame frame)
{
    return frame.phase_value < 0;
}

int late_original_speed_positive(LateFrame frame);
#pragma aux late_original_speed_positive parm caller [] value [ebx] modify exact [ebx];
int late_original_speed_positive(LateFrame frame)
{
    return frame.phase_value > 0;
}

/* This linker view starts at the actual wallnum member of sector zero.
   The valid input is five times the sector index (0..1023), so every
   8-byte-scaled address is the same signed member in a 40-byte sector. */
extern const volatile unsigned char board_late_sector_wall_count[40*1024-2];

unsigned long late_fill_sector_width(unsigned long carry, unsigned long sector_group);
#pragma aux late_fill_sector_width parm [esi] [eax] value [esi] modify exact [esi];
unsigned long late_fill_sector_width(unsigned long carry, unsigned long sector_group)
{
    WordHome width;

    width.full = carry;
    width.low = *(const volatile short *)(board_late_sector_wall_count + sector_group * 8);
    return width.full;
}

