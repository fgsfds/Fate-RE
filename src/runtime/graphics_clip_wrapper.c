extern int abs(int);
#pragma intrinsic(abs);
extern short drawing_color;
extern unsigned short line_pattern;
extern short clip_graphics_line(short *, short *, short *, short *);
#pragma aux clip_graphics_line parm [eax] [edx] [ebx] [ecx] modify exact [eax edx ebx ecx];
extern void dispatch_device_line(int, int, int, int, int, unsigned);
#pragma aux dispatch_device_line parm [eax] [edx] [ebx] [ecx] [] modify exact [eax edx ebx ecx];

int draw_clipped_patterned_line(short x1, short y1, short x2, short y2);
#pragma aux draw_clipped_patterned_line parm [eax] [edx] [ebx] [ecx] modify exact [eax edx ebx ecx];
int draw_clipped_patterned_line(short x1, short y1, short x2, short y2)
{
    short original_x = x1, original_y = y1;
    unsigned short pattern = line_pattern;
    int dx, dy;
    unsigned phase;

    if (clip_graphics_line(&x1, &y1, &x2, &y2))
        return 0;
    if (pattern != 0xffff && (x1 != original_x || y1 != original_y)) {
        dx = abs((int)x1 - original_x);
        dy = abs((int)original_y - y1);
        /* The original compares the low signed words of the distances. */
        phase = ((short)dx >= (short)dy ? dx : dy) & 15;
        /* Replicate the 16-bit pattern before rotating it by phase. */
        pattern = (unsigned short)(((pattern * 0x10001UL) << phase) >> 16);
    }
    dispatch_device_line(x1, y1, x2, y2, drawing_color, pattern);
    return 1;
}
