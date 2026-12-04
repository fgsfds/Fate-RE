/* Prepare the input and table state before the first sector scan. */

#pragma pack(push, 1)
typedef struct {
    unsigned char a, b, c;
    unsigned short word;
} BoardInput;
#pragma pack(pop)

typedef struct {
    int reserved;
    int index;
} BoardInitialFrame;

typedef char BoardInitialLayout[
    sizeof(BoardInput) == 5 && sizeof(BoardInitialFrame) == 8 &&
    sizeof(short) == 2 && sizeof(int) == 4 && sizeof(long) == 4 ? 1 : -1];

extern volatile long board_init_input_read_index, board_init_input_frame, board_init_event_write_index;
extern volatile long board_init_received_write_index, board_init_event_read_index, board_init_numinterpolations;
extern volatile BoardInput board_init_rotate_saved_local_a;
extern volatile BoardInput board_init_rotate_previous_a[16], board_init_frame_current_input[16], board_init_current_input[16];
extern volatile short board_init_fini_table_end[16], board_init_board_state_1ba44[16];
/* Includes the adjacent eight-word block starting at 0x1ba84. */
extern volatile short board_init_board_state_1ba64[24];
extern volatile short board_init_teleport_count, board_init_board_state_7dec4, board_init_board_state_7dec2;
extern volatile short board_init_board_state_7dec6, board_init_board_state_7debe, board_init_rotating_sector_count;
extern volatile short board_init_board_state_7debc, board_init_pan_sector_count;

extern void initialize_board_sprite_state(void);
#pragma aux initialize_board_sprite_state modify exact [eax];

extern int in_edx(int);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern int in_ebx(int);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern int in_ecx(int);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern int in_eax(int);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern int in_esi(int);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern void frame_address(void *);
#pragma aux frame_address = "" parm [eax] modify exact [eax];

/* Only qualified spans are placed in the owner frame; the private return is guarded. */
int prepare_board_initial_state(void);
#ifdef BOARD_INDEX_CONTEXT
#pragma aux prepare_board_initial_state "board_initial_index_context_" value [eax] modify exact [eax];
#else
#pragma aux prepare_board_initial_state value [eax] modify exact [eax];
#endif

int prepare_board_initial_state(void)
{
    volatile BoardInitialFrame frame;
    int input_index, next_input_index, table_index, table_offset;

    int reset_zero, word_zero, byte_zero;
    frame_address((void *)&frame);
    reset_zero=in_edx(0);
    word_zero=in_ebx(0);
    byte_zero=in_ecx(0);
    board_init_input_read_index = reset_zero;
    board_init_input_frame = reset_zero;
    board_init_event_write_index = reset_zero;
    board_init_received_write_index = reset_zero;
    board_init_event_read_index = reset_zero;
    board_init_numinterpolations = reset_zero;
    initialize_board_sprite_state();

    frame.index = reset_zero;
    board_init_rotate_saved_local_a.word = (unsigned short)word_zero;
    board_init_rotate_saved_local_a.c = (unsigned char)word_zero;
    board_init_rotate_saved_local_a.a = (unsigned char)byte_zero;
    board_init_rotate_saved_local_a.b = (unsigned char)((unsigned)word_zero >> 8);
    goto check_input_index;

#ifdef BOARD_INDEX_CONTEXT
clear_input_state:
    {
        union { unsigned full; unsigned char byte[4]; unsigned short low; } zero;
        unsigned offset;
        offset=(unsigned)in_eax(input_index);
        offset=(unsigned)in_eax((int)(offset<<2));
        next_input_index=in_ecx(frame.index);
        offset=(unsigned)in_eax((int)(offset+(unsigned)input_index));
        zero.full=(unsigned)in_edx(input_index);
        zero.byte[0]=0;
        zero.full=(unsigned)in_edx((int)zero.full);
        next_input_index=in_ecx(next_input_index+1);
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->a=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->a=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->a=zero.byte[0];
        zero.byte[1]=0;
        zero.full=(unsigned)in_edx((int)zero.full);
        frame.index=next_input_index;
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->b=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->b=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->b=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->c=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->c=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->c=zero.byte[0];
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->word=zero.low;
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->word=zero.low;
        ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->word=zero.low;
    }
check_input_index:
    input_index=in_edx(frame.index);
    if(input_index<16)goto clear_input_state;
    frame.index=0;
    goto check_table_index;
clear_tables:
    *(volatile short *)((volatile unsigned char *)&board_init_fini_table_end+table_offset)=-1;
    frame.index=table_index+1;
    *(volatile short *)((volatile unsigned char *)&board_init_board_state_1ba44+table_offset)=0;
check_table_index:
    table_offset=in_eax(frame.index);
    table_index=in_esi(frame.index);
    table_offset=in_eax(table_offset*2);
    if(table_index<16)goto clear_tables;

#else
clear_input_state:
    next_input_index = frame.index + 1;
    board_init_rotate_previous_a[input_index].a = 0;
    board_init_frame_current_input[input_index].a = 0;
    board_init_current_input[input_index].a = 0;
    frame.index = next_input_index;
    board_init_rotate_previous_a[input_index].b = 0;
    board_init_frame_current_input[input_index].b = 0;
    board_init_current_input[input_index].b = 0;
    board_init_rotate_previous_a[input_index].c = 0;
    board_init_frame_current_input[input_index].c = 0;
    board_init_current_input[input_index].c = 0;
    board_init_rotate_previous_a[input_index].word = 0;
    board_init_frame_current_input[input_index].word = 0;
    board_init_current_input[input_index].word = 0;

check_input_index:
    input_index = frame.index;
    if (input_index < 16)
        goto clear_input_state;

    frame.index = 0;
    goto check_table_index;

clear_tables:
    *(volatile short *)((volatile unsigned char *)&board_init_fini_table_end + table_offset) = -1;
    frame.index = table_index + 1;
    *(volatile short *)((volatile unsigned char *)&board_init_board_state_1ba44 + table_offset) = 0;

check_table_index:
    table_offset = frame.index * 2;
    table_index = frame.index;
    if (table_index < 16)
        goto clear_tables;

#endif

    board_init_teleport_count = 0;
    board_init_board_state_7dec4 = 0;
    board_init_board_state_7dec2 = 0;
    board_init_board_state_7dec6 = 0;
    board_init_board_state_7debe = 0;
    board_init_rotating_sector_count = 0;
    board_init_board_state_7debc = 0;
    board_init_pan_sector_count = 0;
    frame.index = 0;
    *(volatile short *)((volatile unsigned char *)&board_init_board_state_1ba64 + table_offset) = 0;

    return table_offset;
}
