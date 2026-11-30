/* Pick the wall sprite at the mouse position and dispatch its rasterizer. */
typedef unsigned long Word;
typedef struct {
    unsigned char pad0[0x3c];
    long index;
    unsigned char pad1[0x24];
    Word flags;
    unsigned char pad2[0x30];
    long sector;
    unsigned char pad3[0x24];
    long owner;
} WallPickFrame;

extern const volatile long picking_x, picking_y, left_screen, right_screen;
extern short upper_wall[], lower_wall[];
extern long depth_columns[], texture_columns[];
extern volatile short selected_sector, selected_wall, selected_kind, picking_state;
extern long in_eax(long), in_edx(long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern void address_frame(volatile WallPickFrame *);
#pragma aux address_frame = "" parm [edi] modify exact [];
extern long live_ebp(void);
#pragma aux live_ebp = "" value [ebp] modify exact [];

#pragma aux more_wall_occluders parm [eax];
int more_wall_occluders(long index)
{
    volatile WallPickFrame frame;
    long count;
    extern long in_ecx(long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
    address_frame(&frame);
    frame.index = index;
    count = in_ecx(frame.index);
    return count >= 0;
}

int picking_inside_left(void)
{
    long x = in_eax(picking_x);
    return x >= left_screen;
}

#pragma aux picking_inside_right parm [eax];
int picking_inside_right(long x)
{
    return x <= right_screen;
}

#pragma aux picking_row_offset parm [eax] value [edx];
Word picking_row_offset(Word x)
{
    return x * 2UL;
}

#pragma aux read_wall_picking_y value [ebp];
long read_wall_picking_y(void)
{
    return picking_y;
}

#pragma aux picking_inside_upper parm [edx] value [ecx];
int picking_inside_upper(Word offset)
{
    long top = in_eax(*(const volatile short *)((const volatile char *)upper_wall + offset));
    return top <= live_ebp();
}

#pragma aux picking_inside_lower parm [edx] value [eax];
int picking_inside_lower(Word offset)
{
    long bottom = in_eax(*(const volatile short *)((const volatile char *)lower_wall + offset));
    return bottom >= live_ebp();
}

#pragma aux publish_wall_pick parm [eax] [edx];
void publish_wall_pick(long sector, long owner)
{
    volatile WallPickFrame frame;
    long active, kind;
    address_frame(&frame);
    frame.sector = sector;
    frame.owner = owner;
    sector = in_eax(frame.sector);
    selected_sector = (short)sector;
    owner = in_eax(frame.owner);
    active = in_edx(1);
    selected_wall = (short)owner;
    kind = in_eax(3);
    picking_state = (short)active;
    selected_kind = (short)kind;
}

#pragma aux wall_sprite_is_translucent parm [eax];
int wall_sprite_is_translucent(Word flags)
{
    volatile WallPickFrame frame;
    address_frame(&frame);
    frame.flags = flags;
    return (((const volatile unsigned char *)&frame.flags)[0] & 2) != 0;
}

extern void maskwallscan(long, long, short *, short *, long *, long *);
#pragma aux maskwallscan parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx esi edi];
extern void transmaskwallscan(long, long);
#pragma aux transmaskwallscan parm [eax] [edx] modify exact [eax ebx ecx edx esi edi];

void raster_opaque_wall_sprite(void)
{
    maskwallscan(left_screen, right_screen, upper_wall, lower_wall, depth_columns, texture_columns);
}

void raster_translucent_wall_sprite(void)
{
    transmaskwallscan(left_screen, right_screen);
}


int can_pick_wall_sprite(void)
{
    return in_eax(picking_state) >= 1;
}
