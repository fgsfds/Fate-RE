/* Frame and value fields at the geometry-to-mouse end of player motion. */
extern volatile unsigned long prefix_tail_horizon[16];

/* The private return occupies the youngest real pushmove clearance slot.
   The two older argument dwords precede the original frame homes. */
typedef struct {
    long floor_clearance,clip_type;
    long positioned_y,positioned_x,geometry_player;
} GeometryPushSuffix;

typedef char geometry_suffix_size[sizeof(GeometryPushSuffix)==20 ? 1 : -1];

long prefix_tail_geometry_player(volatile GeometryPushSuffix frame);
#pragma aux prefix_tail_geometry_player parm caller [] value [edi] modify exact [edi];
long prefix_tail_geometry_player(volatile GeometryPushSuffix frame)
{
    return frame.geometry_player;
}

/* ECX already contains the arithmetic quarter of the signed mouse word. */
unsigned long prefix_tail_mouse_delta(unsigned long delta,unsigned long quarter);
#pragma aux prefix_tail_mouse_delta parm [edx] [ecx] value [edx] modify exact [edx];
unsigned long prefix_tail_mouse_delta(unsigned long delta,unsigned long quarter)
{
    return delta-quarter;
}

unsigned long prefix_tail_lower_horizon(unsigned long horizon);
#pragma aux prefix_tail_lower_horizon parm [edi] value [ebp];
unsigned long prefix_tail_lower_horizon(unsigned long horizon)
{
    return horizon-4UL;
}

/* EBP carries the updated dword, EAX is four times the valid player slot. */
extern unsigned long prefix_tail_ebp(void);
#pragma aux prefix_tail_ebp = "" value [ebp] modify exact [];

void prefix_tail_store_horizon(unsigned long offset);
#pragma aux prefix_tail_store_horizon parm [eax] modify exact [];
void prefix_tail_store_horizon(unsigned long offset)
{
    *(volatile unsigned long *)((volatile unsigned char *)&prefix_tail_horizon+offset)=prefix_tail_ebp();
}
