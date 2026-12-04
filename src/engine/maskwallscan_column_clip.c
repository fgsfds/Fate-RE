/* Clamp one masked-wall column to the viewport and per-column sprite bounds. */
typedef unsigned long Dword;
typedef struct {
    long top;
    unsigned char before_bottom[0xc];
    long bottom;
    unsigned char before_upper[0x28];
    const volatile short *upper, *lower;
    unsigned char before_column[0xc];
    long column;
    unsigned char trailing[0x10];
} MaskWallFrame;

extern const volatile long windowx1, windowy1;
extern const volatile short startumost[], startdmost[];
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword lower_clip_rows(void);
#pragma aux lower_clip_rows = "" value [ebp] modify exact [];
extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];

extern void use_frame(volatile MaskWallFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];
extern void use_frame_ecx(volatile MaskWallFrame *);
#pragma aux use_frame_ecx = "" parm [ecx] modify exact [];

#pragma aux compare_upper_clip parm [eax];
int compare_upper_clip(long column)
{
    volatile MaskWallFrame frame;
    long win_x, win_y, top, sprite_top, index;
    Dword row, upper;
    use_frame(&frame);
    win_x = edx(windowx1);
    upper = ecx((Dword)frame.upper);
    index = eax(column + win_x);
    row = edx(frame.column);
    win_y = ebx(windowy1);
    row = edx(row * 2UL);
    top = eax(startumost[index]);
    row = edx(row + upper);
    top = eax(top - win_y);
    sprite_top = edx(*(const volatile short *)row);
    return sprite_top <= top;
}

long select_clamped_bound(void)
{
    return from_edx();
}

#pragma aux read_lower_rows value [ebp];
const volatile short *read_lower_rows(void)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    return frame.lower;
}

#pragma aux compare_lower_clip parm [eax];
int compare_lower_clip(long top)
{
    volatile MaskWallFrame frame;
    long x, bottom, win_y;
    Dword row, lower;
    use_frame_ecx(&frame);
    x = esi(windowx1);
    frame.top = top;
    row = eax(frame.column);
    row = eax(row + x);
    bottom = edx(startdmost[row]);
    row = eax(frame.column);
    lower = lower_clip_rows();
    row = eax(row * 2UL);
    win_y = edi(windowy1);
    row = eax(row + lower);
    bottom = edx(bottom - win_y);
    return (long)eax(*(const volatile short *)row) < bottom;
}

#pragma aux compare_column_bounds parm [eax];
int compare_column_bounds(long bottom)
{
    volatile MaskWallFrame frame;
    long top;
    use_frame(&frame);
    top = edx(frame.top);
    frame.bottom = bottom;
    return bottom <= top;
}
