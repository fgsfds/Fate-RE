/* Isolated live fields in the jump and duck setup. The private frame
   suffix corresponds to the real owner homes after a caller return slot. */
typedef struct {
    long positioned_x;
    long geometry_player;
    long sprite_player;
    unsigned long prior_offset_or_pointer;
    long event_or_sprite_tile;
    unsigned long input_home;
} VerticalInputFrame;

typedef char vertical_input_frame_size[sizeof(VerticalInputFrame)==24 ? 1 : -1];

extern volatile long vertical_setup_clock;
extern volatile unsigned long vertical_setup_velocity[16];

/* EBP carries real clock or jump velocity, according to the owner site. */
extern long vertical_setup_ebp(void);
#pragma aux vertical_setup_ebp = "" value [ebp] modify exact [];

#define VELOCITY_AT(offset) (*(volatile unsigned long *)((volatile unsigned char *)&vertical_setup_velocity+(offset)))

long vertical_setup_player(unsigned long raw_player);
#pragma aux vertical_setup_player parm [esi] value [eax] modify exact [eax];
long vertical_setup_player(unsigned long raw_player)
{
    return (short)raw_player;
}

long vertical_setup_dx_long(unsigned long carried_word);
#pragma aux vertical_setup_dx_long parm [edx] value [edx] modify exact [edx];
long vertical_setup_dx_long(unsigned long carried_word)
{
    return (short)carried_word;
}

long vertical_setup_dx_eax(unsigned long carried_word);
#pragma aux vertical_setup_dx_eax parm [edx] value [eax] modify exact [eax];
long vertical_setup_dx_eax(unsigned long carried_word)
{
    return (short)carried_word;
}

int vertical_setup_running(long run_value);
#pragma aux vertical_setup_running parm [eax] value [eax] modify exact [eax];
int vertical_setup_running(long run_value)
{
    return run_value!=0;
}

/* EAX is four times the validated player index in all velocity bodies. */
unsigned long vertical_setup_read_jump_velocity(unsigned long offset);
#pragma aux vertical_setup_read_jump_velocity parm [eax] value [ebp];
unsigned long vertical_setup_read_jump_velocity(unsigned long offset)
{
    return VELOCITY_AT(offset);
}

unsigned long vertical_setup_decrease_jump_velocity(void);
#pragma aux vertical_setup_decrease_jump_velocity value [ebp];
unsigned long vertical_setup_decrease_jump_velocity(void)
{
    return (unsigned long)vertical_setup_ebp()-0xc0UL;
}

void vertical_setup_store_jump_velocity(unsigned long offset);
#pragma aux vertical_setup_store_jump_velocity parm [eax] modify exact [];
void vertical_setup_store_jump_velocity(unsigned long offset)
{
    VELOCITY_AT(offset)=(unsigned long)vertical_setup_ebp();
}

unsigned long vertical_setup_running_jump_velocity(void);
#pragma aux vertical_setup_running_jump_velocity value [edx] modify exact [edx];
unsigned long vertical_setup_running_jump_velocity(void)
{
    return (unsigned long)vertical_setup_ebp()-0xc0UL;
}

unsigned long vertical_setup_read_duck_input(volatile VerticalInputFrame frame);
#pragma aux vertical_setup_read_duck_input parm caller [] value [eax] modify exact [eax];
unsigned long vertical_setup_read_duck_input(volatile VerticalInputFrame frame)
{
    return frame.input_home;
}

long vertical_setup_ax_long(unsigned long carried_word);
#pragma aux vertical_setup_ax_long parm [eax] value [eax] modify exact [eax];
long vertical_setup_ax_long(unsigned long carried_word)
{
    return (short)carried_word;
}

long vertical_setup_read_duck_clock(void);
#pragma aux vertical_setup_read_duck_clock value [ebp];
long vertical_setup_read_duck_clock(void)
{
    return vertical_setup_clock;
}

int vertical_setup_duck_deadline_future(long deadline);
#pragma aux vertical_setup_duck_deadline_future parm [ebx] value [eax] modify exact [eax];
int vertical_setup_duck_deadline_future(long deadline)
{
    return deadline>vertical_setup_ebp();
}
