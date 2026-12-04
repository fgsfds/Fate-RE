/* Store the real zero value in three packed input snapshots; offset is 5*i, i<16. */
#pragma pack(push,1)
typedef struct { unsigned char a,b,c; unsigned short word; } BoardInput;
#pragma pack(pop)
typedef char InputLayout[sizeof(BoardInput)==5 && sizeof(unsigned)==4 && sizeof(short)==2 ? 1:-1];
extern volatile BoardInput board_init_rotate_previous_a[16],board_init_frame_current_input[16],board_init_current_input[16];
void clear_board_input_fields(unsigned,unsigned);
#pragma aux clear_board_input_fields parm [eax] [edx] modify exact [];
void clear_board_input_fields(unsigned offset,unsigned zero)
{
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->a=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->a=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->a=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->b=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->b=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->b=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->c=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->c=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->c=(unsigned char)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_rotate_previous_a+offset))->word=(unsigned short)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_frame_current_input+offset))->word=(unsigned short)zero;
    ((volatile BoardInput *)((volatile unsigned char *)&board_init_current_input+offset))->word=(unsigned short)zero;
}
