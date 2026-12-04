/* Set up four masked columns and identify lanes outside the clip bounds.
 * The private Watcom functions supply checked slices of the shared scan frame.
 */
typedef unsigned long Dword;
typedef struct {
    long top[4], bottom[4];
    unsigned char before_upper[0x1c];
    const volatile short *upper, *lower;
    long step;
    unsigned char before_invisible[0x18];
    unsigned char invisible;
    unsigned char trailing[3];
} MaskWallFrame;

extern const volatile long windowx1, windowy1;
extern const volatile short startumost[], startdmost[];
extern const volatile unsigned char pow2char[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_esi(void),
    from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char from_bl(void), in_al(unsigned char), in_dh(unsigned char);
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_dh = "" parm [dh] value [dh] modify exact [];
extern void maskwall_frame(volatile MaskWallFrame *);
#pragma aux maskwall_frame = "" parm [ecx] modify exact [];

#pragma aux clear_group_mask value [bl];
unsigned char clear_group_mask(void)
{
    return 0;
}

void prepare_group_lanes(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    edi(3);
    frame.invisible = from_bl();
}

#pragma aux group_last_x parm [esi] [ecx] value [ebx];
Dword group_last_x(Dword first, Dword distance)
{
    return first + distance;
}

#pragma aux read_group_viewport_top value [ebp];
long read_group_viewport_top(void)
{
    Dword index;
    index = eax(windowx1);
    index = eax(index + from_ebx());
    return startumost[index];
}

#pragma aux group_relative_viewport_top value [ebp];
long group_relative_viewport_top(void)
{
    volatile MaskWallFrame frame;
    Dword origin;
    maskwall_frame(&frame);
    origin = eax(windowy1);
    edx((Dword)frame.upper);
    return from_ebp() - origin;
}

extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];

int compare_group_upper_rows(void)
{
    Dword row;
    row = eax(from_ebx() * 2UL);
    row = eax(row + from_edx());
    return (long)eax(*(const volatile short *)row) > (long)from_ebp();
}

long select_group_viewport_top(void)
{
    return from_ebp();
}

#pragma aux save_group_top parm [eax];
void save_group_top(long top)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    frame.top[from_edi()] = top;
}

#pragma aux read_group_viewport_bottom value [ebp];
long read_group_viewport_bottom(void)
{
    volatile MaskWallFrame frame;
    Dword index;
    maskwall_frame(&frame);
    index = eax(windowx1);
    index = eax(index + from_ebx());
    esi((Dword)frame.lower);
    return startdmost[index];
}

#pragma aux group_relative_viewport_bottom value [ebp];
long group_relative_viewport_bottom(void)
{
    Dword row, origin;
    row = eax(from_ebx() * 2UL);
    origin = ecx(windowy1);
    eax(row + from_esi());
    return from_ebp() - origin;
}

#pragma aux compare_group_lower_rows parm [eax];
int compare_group_lower_rows(const volatile short *row)
{
    return (long)eax(*row) >= (long)from_ebp();
}

#pragma aux select_group_sprite_bottom parm [eax] value [ebp];
long select_group_sprite_bottom(long bottom)
{
    return bottom;
}

#pragma aux group_bottom_inclusive value [ebp];
long group_bottom_inclusive(void)
{
    return from_ebp() - 1;
}

int publish_group_bottom(void)
{
    volatile MaskWallFrame frame;
    long top;
    Dword lane;
    maskwall_frame(&frame);
    lane = from_edi();
    top = edx(frame.top[lane]);
    frame.bottom[lane] = from_ebp();
    return (long)from_ebp() >= top;
}

void mark_group_lane_invisible(void)
{
    volatile MaskWallFrame frame;
    unsigned char invisible, bit;
    maskwall_frame(&frame);
    invisible = in_dh(frame.invisible);
    bit = in_al(pow2char[from_edi()]);
    frame.invisible = in_dh(invisible + bit);
}

#pragma aux group_decrement_lane value [edi];
long group_decrement_lane(void)
{
    return from_edi() - 1;
}

void advance_group_column(void)
{
    volatile MaskWallFrame frame;
    Dword step;
    maskwall_frame(&frame);
    step = ecx(frame.step);
    ebx(from_ebx() - step);
}

int more_group_lanes(void)
{
    return (long)from_edi() >= 0;
}
