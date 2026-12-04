#pragma pack(push,1)
typedef union { unsigned long full; unsigned short word; unsigned char byte[4]; } WordHome;
typedef struct {
    long sound_y, geometry_player_or_sound_x, attachment_player;
    unsigned long angle_table_offset;
    long use_target_tile;
    WordHome input;
} MotionFrame;
#pragma pack(pop)
typedef char frame_size[sizeof(MotionFrame)==24 ? 1 : -1];
extern volatile unsigned char player_motion_idle_active[16];
extern unsigned char player_motion_ah(unsigned char);
#pragma aux player_motion_ah = "" parm [ah] value [ah] modify exact [];

unsigned long player_motion_input(MotionFrame frame);
#pragma aux player_motion_input parm caller [] value [eax] modify exact [eax];
unsigned long player_motion_input(MotionFrame frame) { return frame.input.full; }

void player_motion_save_angle_offset(unsigned long offset,MotionFrame frame);
#pragma aux player_motion_save_angle_offset parm caller [ebx] [] modify exact [];
void player_motion_save_angle_offset(unsigned long offset,volatile MotionFrame frame)
{ frame.angle_table_offset=offset; }

unsigned long player_motion_read_angle_offset(MotionFrame frame);
#pragma aux player_motion_read_angle_offset parm caller [] value [eax] modify exact [eax];
unsigned long player_motion_read_angle_offset(MotionFrame frame)
{ return frame.angle_table_offset; }

void player_motion_idle(unsigned long player);
#pragma aux player_motion_idle parm [edi] modify exact [eax];
void player_motion_idle(unsigned long player)
{ unsigned char zero=player_motion_ah(0);player_motion_idle_active[player]=zero; }

extern short player_motion_phase_sector[16];
long player_motion_player_ebx(unsigned long raw);
#pragma aux player_motion_player_ebx parm [esi] value [ebx] modify exact [ebx];
long player_motion_player_ebx(unsigned long raw) { return (short)raw; }
long player_motion_player_eax(unsigned long raw);
#pragma aux player_motion_player_eax parm [esi] value [eax] modify exact [eax];
long player_motion_player_eax(unsigned long raw) { return (short)raw; }
unsigned long player_motion_sector_offset(unsigned long player);
#pragma aux player_motion_sector_offset parm [eax] value [ecx] modify exact [ecx];
unsigned long player_motion_sector_offset(unsigned long player) { return player*2; }
int player_motion_has_forward(unsigned long raw);
#pragma aux player_motion_has_forward parm [edx] value [eax] modify exact [eax];
int player_motion_has_forward(unsigned long raw) { return (signed char)raw!=0; }
int player_motion_has_hit(unsigned long raw);
#pragma aux player_motion_has_hit parm [eax] value [ebx] modify exact [ebx];
int player_motion_has_hit(unsigned long raw) { return (unsigned short)raw!=0; }
int player_motion_hit_is_sprite(unsigned long hit);
#pragma aux player_motion_hit_is_sprite parm [eax] value [ecx] modify exact [ecx];
int player_motion_hit_is_sprite(unsigned long hit) { return hit>=0xc000UL; }
short *player_motion_sector_pointer(unsigned long byte_offset);
#pragma aux player_motion_sector_pointer parm [ecx] value [ecx] modify exact [ecx];
short *player_motion_sector_pointer(unsigned long byte_offset)
{ return (short *)((unsigned char *)player_motion_phase_sector+byte_offset); }
long player_motion_strafe_byte(unsigned long raw);
#pragma aux player_motion_strafe_byte parm [ecx] value [edx] modify exact [edx];
long player_motion_strafe_byte(unsigned long raw) { return (signed char)raw; }
unsigned long player_motion_scale_forward(unsigned long input,unsigned long scale);
#pragma aux player_motion_scale_forward parm [ebx] [eax] value [ebx] modify exact [ebx];
unsigned long player_motion_scale_forward(unsigned long input,unsigned long scale) { return input*scale; }
unsigned long player_motion_scale_strafe(unsigned long input,unsigned long scale);
#pragma aux player_motion_scale_strafe parm [edx] [eax] value [edx] modify exact [edx];
unsigned long player_motion_scale_strafe(unsigned long input,unsigned long scale) { return input*scale; }
