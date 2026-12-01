/* Frame operations from the moving-sector phase of board_environment_update.
   Each body is placed independently in the owner's existing frame. */
#pragma pack(push, 1)
typedef union {
    unsigned long full;
    short low;
} WordHome;

/* A private caller passes this 40-byte suffix at ESP+4. The owner has its
   rotated Y output below the suffix at ESP+0. */
typedef struct {
    long rotation_x;
    long current_player_sector;
    long wall_cursor;
    long collision_clear, collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} MovingFrame;
#pragma pack(pop)

typedef char moving_frame_size[sizeof(MovingFrame) == 40 ? 1 : -1];
typedef char moving_word_size[sizeof(WordHome) == 4 && sizeof(short) == 2 ? 1 : -1];

void move_store_wall_start(unsigned long value, MovingFrame frame);
#pragma aux move_store_wall_start parm caller [ebx] [] modify exact [];
void move_store_wall_start(unsigned long value, volatile MovingFrame frame)
{
    frame.wall_start.full = value;
}

unsigned long move_add_wall_count(unsigned long start, unsigned long count);
#pragma aux move_add_wall_count parm [ebx] [esi] value [ebx] modify exact [ebx];
unsigned long move_add_wall_count(unsigned long start, unsigned long count)
{
    return start + count;
}

long move_read_wall_start(MovingFrame frame);
#pragma aux move_read_wall_start parm caller [] value [eax] modify exact [eax];
long move_read_wall_start(MovingFrame frame)
{
    return frame.wall_start.low;
}

void move_store_wall_stop(unsigned long value, MovingFrame frame);
#pragma aux move_store_wall_stop parm caller [ebx] [] modify exact [];
void move_store_wall_stop(unsigned long value, volatile MovingFrame frame)
{
    frame.wall_stop.full = value;
}

void move_store_wall_cursor(long cursor, MovingFrame frame);
#pragma aux move_store_wall_cursor parm caller [eax] [] modify exact [];
void move_store_wall_cursor(long cursor, volatile MovingFrame frame)
{
    frame.wall_cursor = cursor;
}

long move_read_wall_cursor_eax(MovingFrame frame);
#pragma aux move_read_wall_cursor_eax parm caller [] value [eax] modify exact [eax];
long move_read_wall_cursor_eax(MovingFrame frame)
{
    return frame.wall_cursor;
}

long move_read_wall_cursor_edx(MovingFrame frame);
#pragma aux move_read_wall_cursor_edx parm caller [] value [edx] modify exact [edx];
long move_read_wall_cursor_edx(MovingFrame frame)
{
    return frame.wall_cursor;
}

long move_read_sector_edx(MovingFrame frame);
#pragma aux move_read_sector_edx parm caller [] value [edx] modify exact [edx];
long move_read_sector_edx(MovingFrame frame)
{
    return frame.sector_num.low;
}

void move_store_player(unsigned long value, MovingFrame frame);
#pragma aux move_store_player parm caller [eax] [] modify exact [];
void move_store_player(unsigned long value, volatile MovingFrame frame)
{
    frame.player.full = value;
}

unsigned long move_read_sector_ebx(MovingFrame frame);
#pragma aux move_read_sector_ebx parm caller [] value [ebx] modify exact [ebx];
unsigned long move_read_sector_ebx(MovingFrame frame)
{
    return frame.sector_num.full;
}

long move_read_player_eax(MovingFrame frame);
#pragma aux move_read_player_eax parm caller [] value [eax] modify exact [eax];
long move_read_player_eax(MovingFrame frame)
{
    return frame.player.low;
}

unsigned long move_read_player_esi(MovingFrame frame);
#pragma aux move_read_player_esi parm caller [] value [esi] modify exact [esi];
unsigned long move_read_player_esi(MovingFrame frame)
{
    return frame.player.full;
}

