#pragma pack(push,1)
typedef union { unsigned long full; short word; unsigned char byte[4]; } WordHome;
typedef struct {
 long sound_y, player_geometry_player, attachment_player;
 unsigned long angle_offset;long use_target_tile;WordHome input;
} MotionFrame;
#pragma pack(pop)
typedef char frame_size[sizeof(MotionFrame)==24 ? 1 : -1];
extern volatile short player_geometry_player_sprite[16],player_geometry_player_sector[16];
extern volatile long player_geometry_x[16],player_geometry_y[16],player_geometry_z[16];
/* Linker byte view beginning at the low cstat byte of sprite zero.
   Valid offsets are 44*index for sprite indices0..4095. */
extern volatile unsigned char player_geometry_sprite_cstat[44*4096-12];
extern volatile short player_geometry_turn_index;
extern volatile unsigned short player_geometry_turn_history[17];
/* This getter reads the actual two-byte player-table offset already in EBP.
   It emits no instruction and never writes EBP. */
extern unsigned long player_geometry_ebp(void);
#pragma aux player_geometry_ebp = "" value [ebp] modify exact [];

void player_geometry_save_player(long player,MotionFrame frame);
#pragma aux player_geometry_save_player parm caller [eax] [] modify exact [];
void player_geometry_save_player(long player,volatile MotionFrame frame) { frame.player_geometry_player=player; }
long player_geometry_read_player(MotionFrame frame);
#pragma aux player_geometry_read_player parm caller [] value [edx] modify exact [edx];
long player_geometry_read_player(MotionFrame frame) { return frame.player_geometry_player; }
unsigned long player_geometry_input(MotionFrame frame);
#pragma aux player_geometry_input parm caller [] value [edx] modify exact [edx];
unsigned long player_geometry_input(MotionFrame frame) { return frame.input.full; }
long player_geometry_player_edi(unsigned long raw);
#pragma aux player_geometry_player_edi parm [esi] value [edi] modify exact [edi];
long player_geometry_player_edi(unsigned long raw) { return (short)raw; }
unsigned long player_geometry_player_word(unsigned long total);
#pragma aux player_geometry_player_word parm [ecx] value [edx] modify exact [edx];
unsigned long player_geometry_player_word(unsigned long total) { return (long)(short)total; }
/* EBP is the explicit result, replacing the previous player offset.
   Callers must consume it as an output, not assume EBP preservation. */
unsigned long player_geometry_double_player(unsigned long player);
#pragma aux player_geometry_double_player parm [eax] value [ebp];
unsigned long player_geometry_double_player(unsigned long player) { return player*2; }
long player_geometry_mapped_sprite(void);
#pragma aux player_geometry_mapped_sprite value [eax] modify exact [eax];
long player_geometry_mapped_sprite(void)
{ return *(volatile short *)((volatile unsigned char *)player_geometry_player_sprite+player_geometry_ebp()); }
long player_geometry_sector(void);
#pragma aux player_geometry_sector value [ecx] modify exact [ecx];
long player_geometry_sector(void)
{ return *(volatile short *)((volatile unsigned char *)player_geometry_player_sector+player_geometry_ebp()); }
volatile long *player_geometry_z_base(void);
#pragma aux player_geometry_z_base value [ebx] modify exact [ebx];
volatile long *player_geometry_z_base(void) { return player_geometry_z; }
volatile long *player_geometry_y_base(void);
#pragma aux player_geometry_y_base value [edx] modify exact [edx];
volatile long *player_geometry_y_base(void) { return player_geometry_y; }
volatile long *player_geometry_x_base(void);
#pragma aux player_geometry_x_base value [eax] modify exact [eax];
volatile long *player_geometry_x_base(void) { return player_geometry_x; }
unsigned long player_geometry_stride(unsigned long player);
#pragma aux player_geometry_stride parm [edi] value [edi] modify exact [edi];
unsigned long player_geometry_stride(unsigned long player) { return player<<2; }
unsigned char player_geometry_read_blocking(unsigned long sprite_offset);
#pragma aux player_geometry_read_blocking parm [eax] value [dl] modify exact [edx];
unsigned char player_geometry_read_blocking(unsigned long sprite_offset) { return player_geometry_sprite_cstat[sprite_offset]; }
unsigned long player_geometry_clear_blocking(unsigned long carry);
#pragma aux player_geometry_clear_blocking parm [edx] value [edx] modify exact [edx];
unsigned long player_geometry_clear_blocking(unsigned long carry)
{ WordHome state;state.full=carry;state.byte[0]&=0xfe;return state.full; }
void player_geometry_store_blocking(unsigned long offset,unsigned long state);
#pragma aux player_geometry_store_blocking parm [eax] [edx] modify exact [];
void player_geometry_store_blocking(unsigned long offset,unsigned long state) { player_geometry_sprite_cstat[offset]=(unsigned char)state; }
void player_geometry_set_blocking(unsigned long offset);
#pragma aux player_geometry_set_blocking parm [eax] modify exact [];
void player_geometry_set_blocking(unsigned long offset) { player_geometry_sprite_cstat[offset]|=1; }
volatile long *player_geometry_z_pointer(volatile long *base,unsigned long offset);
#pragma aux player_geometry_z_pointer parm [ebx] [edi] value [ebx] modify exact [ebx];
volatile long *player_geometry_z_pointer(volatile long *base,unsigned long offset) { return (volatile long *)((volatile unsigned char *)base+offset); }
volatile long *player_geometry_y_pointer(volatile long *base,unsigned long offset);
#pragma aux player_geometry_y_pointer parm [edx] [edi] value [edx] modify exact [edx];
volatile long *player_geometry_y_pointer(volatile long *base,unsigned long offset) { return (volatile long *)((volatile unsigned char *)base+offset); }
volatile long *player_geometry_x_pointer(volatile long *base,unsigned long offset);
#pragma aux player_geometry_x_pointer parm [eax] [edi] value [eax] modify exact [eax];
volatile long *player_geometry_x_pointer(volatile long *base,unsigned long offset) { return (volatile long *)((volatile unsigned char *)base+offset); }
volatile short *player_geometry_sector_pointer(volatile short *base);
#pragma aux player_geometry_sector_pointer parm [ecx] value [ecx] modify exact [ecx];
volatile short *player_geometry_sector_pointer(volatile short *base) { return (volatile short *)((volatile unsigned char *)base+player_geometry_ebp()); }
long player_geometry_z_value(unsigned long offset);
#pragma aux player_geometry_z_value parm [edi] value [ebx] modify exact [ebx];
long player_geometry_z_value(unsigned long offset) { return *(volatile long *)((volatile unsigned char *)player_geometry_z+offset); }
long player_geometry_y_value(unsigned long offset);
#pragma aux player_geometry_y_value parm [edi] value [edx] modify exact [edx];
long player_geometry_y_value(unsigned long offset) { return *(volatile long *)((volatile unsigned char *)player_geometry_y+offset); }
long player_geometry_x_value(unsigned long offset);
#pragma aux player_geometry_x_value parm [edi] value [eax] modify exact [eax];
long player_geometry_x_value(unsigned long offset) { return *(volatile long *)((volatile unsigned char *)player_geometry_x+offset); }
unsigned long player_geometry_ring_carry(unsigned long carry);
#pragma aux player_geometry_ring_carry parm [ecx] value [ecx] modify exact [ecx];
unsigned long player_geometry_ring_carry(unsigned long carry)
{ WordHome index;index.full=carry;index.word=player_geometry_turn_index;return index.full; }
void player_geometry_store_turn(unsigned long index,unsigned long amount);
#pragma aux player_geometry_store_turn parm [edx] [eax] modify exact [];
void player_geometry_store_turn(unsigned long index,unsigned long amount) { player_geometry_turn_history[index]=(unsigned short)amount; }
unsigned long player_geometry_sum(unsigned long sum,unsigned long sample);
#pragma aux player_geometry_sum parm [ecx] [edi] value [ecx] modify exact [ecx];
unsigned long player_geometry_sum(unsigned long sum,unsigned long sample) { return sum+sample; }
unsigned long player_geometry_input_offset(unsigned long player);
#pragma aux player_geometry_input_offset parm [edx] value [eax] modify exact [eax];
unsigned long player_geometry_input_offset(unsigned long player) { return player; }
int player_geometry_has_turn(unsigned long raw);
#pragma aux player_geometry_has_turn parm [ebx] value [edx] modify exact [edx];
int player_geometry_has_turn(unsigned long raw) { return (signed char)raw!=0; }
