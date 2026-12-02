/* The caller supplies the actual suffix of the player-motion frame. */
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

/* EAX holds five times the valid player index. Only DX is the result. */
unsigned short entry_input_word(unsigned long offset);
#pragma aux entry_input_word parm [eax] value [dx] modify exact [];
unsigned short entry_input_word(unsigned long offset)
{
    return ((const volatile PackedButtons *)
            ((const volatile unsigned char *)&entry_setup_inputs + offset + 3))->buttons;
}

/* EDX includes the incoming high word preserved by the owner's DX load. */
void entry_store_input(unsigned long value, volatile PlayerFrameSuffix frame);
#pragma aux entry_store_input parm caller [edx] [] modify exact [];
void entry_store_input(unsigned long value, volatile PlayerFrameSuffix frame)
{
    frame.input.full=value;
}
