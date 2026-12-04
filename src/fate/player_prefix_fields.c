/* Isolated fields of the deferred clipmove path. Player slots are
   in the range 0 through 15. EAX and EBP carry the real byte offsets. */
extern volatile long deferred_clip_fields_hit_x[16], deferred_clip_fields_hit_y[16];
extern short deferred_clip_fields_sector[16];
extern long deferred_clip_fields_x[16],deferred_clip_fields_z[16];
extern volatile unsigned short deferred_clip_fields_force_attack[16];
extern volatile unsigned char deferred_clip_fields_active[16];

/* Caller-clean private suffix. Its return occupies the newest of six
   actual outgoing push slots. The five older arguments precede the
   genuine owner homes through the Z-pointer scratch at F+0x10. */
typedef struct {
    long delta_y,radius,ceiling_clearance,floor_clearance,clip_type;
    long positioned_y,positioned_x,geometry_player,sprite_player;
    long *clip_z;
} DeferredZSuffix;

typedef char deferred_z_size[sizeof(DeferredZSuffix)==40 ? 1 : -1];

/* EBP is the real byte offset to this player's word array slots. */
extern unsigned long deferred_clip_fields_ebp(void);
#pragma aux deferred_clip_fields_ebp = "" value [ebp] modify exact [];

#define DEFERRED_DWORD(array,offset) (*(volatile long *)((volatile unsigned char *)&(array)+(offset)))

unsigned long deferred_clip_fields_player(unsigned long player);
#pragma aux deferred_clip_fields_player parm [edi] value [eax] modify exact [eax];
unsigned long deferred_clip_fields_player(unsigned long player)
{
    return player;
}

unsigned long deferred_clip_fields_coordinate_offset(unsigned long player);
#pragma aux deferred_clip_fields_coordinate_offset parm [eax] value [eax] modify exact [eax];
unsigned long deferred_clip_fields_coordinate_offset(unsigned long player)
{
    return player<<2;
}

long deferred_clip_fields_read_y(unsigned long offset);
#pragma aux deferred_clip_fields_read_y parm [eax] value [edx] modify exact [edx];
long deferred_clip_fields_read_y(unsigned long offset)
{
    return DEFERRED_DWORD(deferred_clip_fields_hit_y,offset);
}

short *deferred_clip_fields_sector_pointer(unsigned char *base);
#pragma aux deferred_clip_fields_sector_pointer parm [ecx] value [ecx] modify exact [ecx];
short *deferred_clip_fields_sector_pointer(unsigned char *base)
{
    return (short *)(base+deferred_clip_fields_ebp());
}

unsigned char *deferred_clip_fields_z_base(void);
#pragma aux deferred_clip_fields_z_base value [edx] modify exact [edx];
unsigned char *deferred_clip_fields_z_base(void)
{
    return (unsigned char *)&deferred_clip_fields_z;
}

long deferred_clip_fields_read_x(unsigned long offset);
#pragma aux deferred_clip_fields_read_x parm [eax] value [ebx] modify exact [ebx];
long deferred_clip_fields_read_x(unsigned long offset)
{
    return DEFERRED_DWORD(deferred_clip_fields_hit_x,offset);
}

/* The incoming byte view belongs to either complete Z or Y array. */
long *deferred_clip_fields_coordinate(unsigned char *base,unsigned long offset);
#pragma aux deferred_clip_fields_coordinate parm [edx] [eax] value [edx] modify exact [edx];
long *deferred_clip_fields_coordinate(unsigned char *base,unsigned long offset)
{
    return (long *)(base+offset);
}

void deferred_clip_fields_save_z(long *z,volatile DeferredZSuffix frame);
#pragma aux deferred_clip_fields_save_z parm caller [edx] [] modify exact [];
void deferred_clip_fields_save_z(long *z,volatile DeferredZSuffix frame)
{
    frame.clip_z=z;
}

long *deferred_clip_fields_reload_z(volatile DeferredZSuffix frame);
#pragma aux deferred_clip_fields_reload_z parm caller [] value [ebx] modify exact [ebx];
long *deferred_clip_fields_reload_z(volatile DeferredZSuffix frame)
{
    return frame.clip_z;
}

long *deferred_clip_fields_x_pointer(unsigned long offset);
#pragma aux deferred_clip_fields_x_pointer parm [eax] value [eax] modify exact [eax];
long *deferred_clip_fields_x_pointer(unsigned long offset)
{
    return (long *)((unsigned char *)&deferred_clip_fields_x+offset);
}

/* EAX is the full clipmove result. Its low word is the saved game field. */
void deferred_clip_fields_save_hit(unsigned long hit);
#pragma aux deferred_clip_fields_save_hit parm [eax] modify exact [];
void deferred_clip_fields_save_hit(unsigned long hit)
{
    *(volatile unsigned short *)((volatile unsigned char *)&deferred_clip_fields_force_attack+
                                 deferred_clip_fields_ebp())=(unsigned short)hit;
}

void deferred_clip_fields_set_active(unsigned long player);
#pragma aux deferred_clip_fields_set_active parm [edi] modify exact [];
void deferred_clip_fields_set_active(unsigned long player)
{
    deferred_clip_fields_active[player]=1;
}
