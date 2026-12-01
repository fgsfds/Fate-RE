/* Fields of the owner's hinge frame. The private caller-cleaned
   40-byte argument begins at ESP+4, above the owner's rotated Y. */
#pragma pack(push, 1)
typedef union {
    unsigned long full;
    short low;
} WordHome;

typedef struct {
    long rotation_x;
    long current_player_sector;
    unsigned long phase_index;
    long collision_clear;
    unsigned long collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} HingeFrame;
#pragma pack(pop)

typedef char hinge_frame_size[sizeof(HingeFrame) == 40 ? 1 : -1];
typedef char hinge_word_size[sizeof(WordHome) == 4 && sizeof(short) == 2 ? 1 : -1];

void hinge_store_saved_angle(unsigned long value, HingeFrame frame);
#pragma aux hinge_store_saved_angle parm caller [eax] [] modify exact [];
void hinge_store_saved_angle(unsigned long value, volatile HingeFrame frame)
{
    frame.saved_hinge_angle.full = value;
}

unsigned long hinge_read_retries(HingeFrame frame);
#pragma aux hinge_read_retries parm caller [] value [edx] modify exact [edx];
unsigned long hinge_read_retries(HingeFrame frame)
{
    return frame.collision_retries;
}

unsigned long hinge_read_saved_angle(HingeFrame frame);
#pragma aux hinge_read_saved_angle parm caller [] value [edx] modify exact [edx];
unsigned long hinge_read_saved_angle(HingeFrame frame)
{
    return frame.saved_hinge_angle.full;
}

void hinge_store_idle_cursor(unsigned long value, HingeFrame frame);
#pragma aux hinge_store_idle_cursor parm caller [edx] [] modify exact [];
void hinge_store_idle_cursor(unsigned long value, volatile HingeFrame frame)
{
    frame.phase_index = value;
}

void hinge_initialize_idle_cursor(HingeFrame frame);
#pragma aux hinge_initialize_idle_cursor parm caller [] modify exact [];
void hinge_initialize_idle_cursor(volatile HingeFrame frame)
{
    frame.phase_index = 1;
}

long hinge_initial_pass(void);
#pragma aux hinge_initial_pass value [eax] modify exact [eax];
long hinge_initial_pass(void)
{
    return 0;
}

void hinge_advance_pass(HingeFrame frame);
#pragma aux hinge_advance_pass parm caller [] modify exact [];
void hinge_advance_pass(volatile HingeFrame frame)
{
    ++frame.phase_index;
}

void hinge_consume_retry(HingeFrame frame);
#pragma aux hinge_consume_retry parm caller [] modify exact [];
void hinge_consume_retry(volatile HingeFrame frame)
{
    --frame.collision_retries;
}

int hinge_pass_pending(HingeFrame frame);
#pragma aux hinge_pass_pending parm caller [] value [eax] modify exact [eax];
int hinge_pass_pending(HingeFrame frame)
{
    return (long)frame.phase_index < 12;
}

int hinge_collision_clear(HingeFrame frame);
#pragma aux hinge_collision_clear parm caller [] value [ebx] modify exact [ebx];
int hinge_collision_clear(HingeFrame frame)
{
    return frame.collision_clear != 0;
}

int hinge_retry_pending(HingeFrame frame);
#pragma aux hinge_retry_pending parm caller [] value [ecx] modify exact [ecx];
int hinge_retry_pending(HingeFrame frame)
{
    return (long)frame.collision_retries > 0;
}

int hinge_idle_cursor_pending(HingeFrame frame);
#pragma aux hinge_idle_cursor_pending parm caller [] value [edx] modify exact [edx];
int hinge_idle_cursor_pending(HingeFrame frame)
{
    return (long)frame.phase_index <= 3;
}

