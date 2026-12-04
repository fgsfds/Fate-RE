/* Live player entry fields placed in the original caller's frame. Each
   private public only computes an actual value of the entry sequence. */
#pragma pack(push,1)
typedef struct {
    signed char forward, strafe, turn;
    unsigned short buttons;
} PlayerInput;
typedef struct { unsigned short buttons; } PackedButtons;
#pragma pack(pop)

typedef union {
    unsigned long full;
    unsigned short buttons;
} InputHome;

typedef struct {
    long positioned_x;
    long geometry_player;
    long sprite_player;
    unsigned long prior_offset_or_pointer;
    long event_or_sprite_tile;
    InputHome input;
} PlayerFrameSuffix;

typedef char input_size[sizeof(PlayerInput)==5 ? 1 : -1];
typedef char frame_size[sizeof(PlayerFrameSuffix)==24 ? 1 : -1];

extern volatile PlayerInput entry_setup_inputs[16];
extern volatile short entry_setup_deferred[16];

extern unsigned long entry_eax(unsigned long);
#pragma aux entry_eax = "" parm [eax] value [eax] modify exact [];
extern long entry_edi(long);
#pragma aux entry_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned short entry_dx(unsigned short);
#pragma aux entry_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned long entry_edx(unsigned long);
#pragma aux entry_edx = "" parm [edx] value [edx] modify exact [];

/* EBP already holds the offset to the current player's short-table slots. */
extern unsigned long entry_ebp(void);
#pragma aux entry_ebp = "" value [ebp] modify exact [];

long entry_save_raw_player(long raw_player);
#pragma aux entry_save_raw_player parm [eax] value [esi] modify exact [esi];
long entry_save_raw_player(long raw_player)
{
    return raw_player;
}

unsigned long entry_index_input(long raw_player);
#pragma aux entry_index_input parm [eax] value [eax] modify exact [eax edi];
unsigned long entry_index_input(long raw_player)
{
    long player=entry_edi((short)raw_player);
    unsigned long offset=entry_eax((unsigned long)player);
    offset=entry_eax(offset<<2);
    return entry_eax(offset+(unsigned long)player);
}

void entry_capture_input(unsigned long input_offset, unsigned long prior_edx, volatile PlayerFrameSuffix frame);
#pragma aux entry_capture_input parm caller [eax] [edx] [] modify exact [edx];
void entry_capture_input(unsigned long input_offset, unsigned long prior_edx, volatile PlayerFrameSuffix frame)
{
    const volatile unsigned char *bytes=(const volatile unsigned char *)&entry_setup_inputs;
    InputHome input;
    input.full=prior_edx;
    input.buttons=entry_dx(((const volatile PackedButtons *)(bytes+input_offset+3))->buttons);
    frame.input.full=entry_edx(input.full);
}

unsigned long entry_word_slot(unsigned long player);
#pragma aux entry_word_slot parm [edi] value [ebp];
unsigned long entry_word_slot(unsigned long player)
{
    return player*2;
}

long entry_deferred_mode(void);
#pragma aux entry_deferred_mode value [edx] modify exact [edx];
long entry_deferred_mode(void)
{
    return *(volatile short *)((volatile unsigned char *)&entry_setup_deferred+entry_ebp());
}
