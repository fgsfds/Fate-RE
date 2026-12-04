#ifdef BOARD_INPUT_MODE_CONTEXT
extern volatile unsigned char input_mode;
typedef union { unsigned long word; unsigned char byte[4]; } ModeWord;
typedef char BoardModeWidth[sizeof(unsigned long)==4 && sizeof(ModeWord)==4 ? 1 : -1];
void set_board_input_mode(unsigned long);
#pragma aux set_board_input_mode "board_input_mode_context_" parm [edx] modify exact [];
void set_board_input_mode(unsigned long value)
{
    ModeWord mode;
    mode.word = value;
    input_mode = mode.byte[1];
}
#else
/* Reset globals and sprite tags before loading the selected map. */

typedef long BoardWord;

typedef char BoardIntegersAre32Bit[sizeof(BoardWord) == 4 && sizeof(int) == 4 ? 1 : -1];

extern volatile unsigned char message_length, board_state_3d02, input_mode;
extern volatile long randomseed;
extern volatile int restore_count, selection, second_player_selection;
/* Independent short-field views of the same 44-byte sprite records. */
typedef struct { short value; unsigned char stride[42]; } BoardTagField;
typedef char BoardTagStride[sizeof(short) == 2 && sizeof(BoardTagField) == 44 ? 1 : -1];
extern volatile BoardTagField board_hitag_field[4096], board_lotag_field[4096], board_extra_field[4096];
extern BoardWord player_x, player_y, player_z;
extern short player_angle, player_sector;

extern int load_map(const char *, BoardWord *, BoardWord *, BoardWord *, short *, short *);
#pragma aux load_map parm routine [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];

/* Only the reset/load body is placed. The owner saves six registers and has
 * 28 local bytes; this private wrapper saves four and has eight. Both use
 * [ESP+4] for index. The owner compares EAX with -1 after load_map returns. */
extern unsigned long seed_in_edx(unsigned long);
#pragma aux seed_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned char zero_in_ah(unsigned char);
#pragma aux zero_in_ah = "" parm [ah] value [ah] modify exact [];
extern unsigned long zero_in_ebx(unsigned long);
#pragma aux zero_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned char zero_in_dh(unsigned char);
#pragma aux zero_in_dh = "" parm [dh] value [dh] modify exact [];
extern unsigned long loop_zero_in_edx(unsigned long);
#pragma aux loop_zero_in_edx = "" parm [edx] value [edx] modify exact [];
extern int next_index_in_ecx(int);
#pragma aux next_index_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern void frame_address(void *);
#pragma aux frame_address = "" parm [eax] modify exact [eax];

int prepare_loaded_board_prefix(const char *);
#pragma aux prepare_loaded_board_prefix parm [eax] value [eax] modify exact [eax];

int prepare_loaded_board_prefix(const char *name)
{
    volatile struct { int reserved, index; } frame;
    int sprite_index;
    unsigned long seed, zero_word;
    unsigned char zero_byte;
    frame_address((void *)&frame);
    seed = seed_in_edx(17);
    zero_byte = zero_in_ah(0);
    zero_word = zero_in_ebx(0);
    message_length = zero_byte;
    board_state_3d02 = zero_byte;
    randomseed = seed;
    restore_count = zero_word;
    selection = zero_word;
    second_player_selection = zero_word;
    frame.index = zero_word;
    input_mode = zero_in_dh(0);
    goto check_board_slot_reset;

reset_board_slot:
    {
        unsigned long zero = loop_zero_in_edx(0);
        int next_index = next_index_in_ecx(frame.index);
        board_hitag_field[sprite_index].value = (short)zero;
        ++next_index;
        board_lotag_field[sprite_index].value = (short)zero;
        frame.index = next_index;
        board_extra_field[sprite_index].value = (short)zero;
    }

check_board_slot_reset:
    sprite_index = frame.index;
    if (sprite_index < 4096)
        goto reset_board_slot;

    return load_map(name, &player_x, &player_y, &player_z,
                    &player_angle, &player_sector);
}

#endif
