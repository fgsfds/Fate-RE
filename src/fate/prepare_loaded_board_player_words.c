/* Full-word interfaces preserve the original partial-register writes. */
typedef char Widths[sizeof(int)==4 && sizeof(long)==4 && sizeof(short)==2 ? 1 : -1];
typedef union { unsigned long full; unsigned short low; unsigned char byte[4]; } RegisterWord;
extern volatile unsigned char player_mode[16];
extern volatile short player_sprite[16],player_angle[16],frame_old_angle[16];
typedef union { long full; unsigned short low; } BoardPresentationWidth;
extern const volatile BoardPresentationWidth presentation_width;
void board_player_mode_context(int,unsigned long);
#pragma aux board_player_mode_context parm [eax] [ecx] modify exact [];
void board_player_mode_context(int index,unsigned long mode) { RegisterWord value;value.full=mode;player_mode[index]=value.byte[1]; }
void board_player_sprite_context(int,int);
#pragma aux board_player_sprite_context parm [eax] [edi] modify exact [];
void board_player_sprite_context(int index,int sprite) { player_sprite[index]=(short)sprite; }
unsigned long board_width_read_context(unsigned long);
#pragma aux board_width_read_context parm [ebx] value [ebx] modify exact [ebx];
unsigned long board_width_read_context(unsigned long previous) { RegisterWord value;value.full=previous;value.low=presentation_width.low;return value.full; }
unsigned long board_width_next_context(unsigned long);
#pragma aux board_width_next_context parm [ebx] value [ebx] modify exact [ebx];
unsigned long board_width_next_context(unsigned long width) { return width+1UL; }
unsigned long board_angle_read_context(unsigned long);
#pragma aux board_angle_read_context parm [eax] value [eax] modify exact [eax];
unsigned long board_angle_read_context(unsigned long previous) { RegisterWord value;value.full=previous;value.low=(unsigned short)player_angle[0];return value.full; }
void board_angle_store_context(int,unsigned long);
#pragma aux board_angle_store_context parm [edx] [eax] modify exact [];
void board_angle_store_context(int index,unsigned long angle) { *(volatile unsigned short *)&frame_old_angle[index]=(unsigned short)angle; }
int board_index_restore_context(int);
#pragma aux board_index_restore_context parm [edx] value [eax] modify exact [eax];
int board_index_restore_context(int index) { return index; }
unsigned long board_mode_high_byte_context(unsigned long);
#pragma aux board_mode_high_byte_context parm [ecx] value [ecx] modify exact [ecx];
unsigned long board_mode_high_byte_context(unsigned long input)
{
    RegisterWord mode;
    mode.full=input;
    mode.byte[1]=3;
    return mode.full;
}
