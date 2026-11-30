/* Test sprite visibility and update the renderer's picking result. */
typedef struct {
    unsigned char before_columns[0x48];
    long last_column, first_column;
    unsigned char before_sector[0x48];
    long sector;
    unsigned char before_owner[0x24];
    long owner;
} SpritePickFrame;

extern volatile short picking_state, selected_sector, selected_kind, selected_wall;
extern const volatile long picking_x, picking_y;
extern const volatile short upper_wall[], lower_wall[];
extern void frame_address(volatile SpritePickFrame *);
#pragma aux frame_address = "" parm [ecx] modify exact [];
extern long in_eax(long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned long column_in_ebp(void);
#pragma aux column_in_ebp = "" value [ebp] modify exact [];
extern short pick_kind_in_si(short);
#pragma aux pick_kind_in_si = "" parm [si] value [si] modify exact [];
extern short pick_state_in_di(short);
#pragma aux pick_state_in_di = "" parm [di] value [di] modify exact [];

#pragma aux final_column_visible parm [eax] value [eax];
int final_column_visible(long last)
{
    volatile SpritePickFrame frame;
    short top;
    frame_address(&frame);
    frame.last_column = last;
    last = in_eax(frame.last_column);
    top = in_dx(upper_wall[last]);
    return top < lower_wall[last];
}

#pragma aux another_column_visible value [eax];
int another_column_visible(void)
{
    unsigned long col = column_in_ebp();
    short top = in_dx(upper_wall[col]);
    return top < lower_wall[col];
}

#pragma aux visibility_scan_first parm [eax] value [ebp];
long visibility_scan_first(long first)
{
    volatile SpritePickFrame frame;
    frame_address(&frame);
    frame.first_column = first;
    return frame.first_column;
}

#pragma aux last_column_ready parm [eax] value [eax];
long last_column_ready(long last)
{
    volatile SpritePickFrame frame;
    frame_address(&frame);
    frame.last_column = last;
    return frame.last_column;
}

#pragma aux visibility_scan_more parm [eax] value [eax];
int visibility_scan_more(long last)
{
    return (long)column_in_ebp() < last;
}

#pragma aux visibility_scan_finished parm [eax] value [eax];
int visibility_scan_finished(long last)
{
    volatile SpritePickFrame frame;
    frame_address(&frame);
    frame.last_column = last;
    return column_in_ebp() == (unsigned long)frame.last_column;
}

#pragma aux can_pick_sprite value [eax];
int can_pick_sprite(void)
{
    return in_eax(picking_state) >= 1;
}

#pragma aux pick_column parm [eax] [edx] value [eax];
int pick_column(long first, long last)
{
    volatile SpritePickFrame frame;
    long x;
    frame_address(&frame);
    frame.first_column = first;
    frame.last_column = last;
    first = in_ebx(frame.first_column);
    x = in_eax(picking_x);
    return x >= first && x <= frame.last_column;
}

#pragma aux pick_row parm [eax] value [eax];
int pick_row(unsigned long x)
{
    long upper, lower, y;
    unsigned long offset = in_edx(x * 2UL);
    y = in_esi(picking_y);
    upper = in_eax(*(const volatile short *)((const volatile unsigned char *)upper_wall + offset));
    if (upper > y)
        return 0;
    lower = in_eax(*(const volatile short *)((const volatile unsigned char *)lower_wall + offset));
    return lower > y;
}

#pragma aux record_sprite_pick parm [eax] [edx];
void record_sprite_pick(long sector, long owner)
{
    volatile SpritePickFrame frame;
    long kind, state;
    frame_address(&frame);
    frame.sector = sector;
    frame.owner = owner;
    sector = in_eax(frame.sector);
    kind = in_esi(3);
    state = in_edi(1);
    selected_sector = (short)sector;
    selected_kind = pick_kind_in_si((short)kind);
    owner = in_eax(frame.owner);
    picking_state = pick_state_in_di((short)state);
    selected_wall = (short)owner;
}


#pragma aux visibility_advance value [ebp];
unsigned long visibility_advance(void)
{
    return column_in_ebp() + 1UL;
}
