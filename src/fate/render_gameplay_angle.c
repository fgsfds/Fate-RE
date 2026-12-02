/* Interpolate the full owner angle home and read the next display mode. */
typedef struct {
    long z, horizon, y, x;
    unsigned long viewport_dispatch_offset;
    long quarter_right, quarter_bottom, three_quarter_right, three_quarter_bottom;
    long fourth_row_top, fourth_column_left, viewport_right;
    long quarter_height, quarter_width, selected_view;
    long focus_y, focus_x, viewport_number;
    unsigned long interpolated_angle;
} RenderAngleFrame;

typedef char render_angle_frame_size[sizeof(RenderAngleFrame) == 76 ? 1 : -1];

typedef union {
    unsigned long full;
    short low;
} AngleWord;

typedef union {
    unsigned long full;
    unsigned char low;
} ModeWord;

extern volatile short player_angle[16], previous_angle[16];
extern volatile long smoothratio;
extern volatile unsigned char player_mode[16];

/* Build Engine by Ken Silverman. See src/engine/BUILDLIC.TXT.
   This is the existing primitive from src/fate/interpolation_draw.c. */
extern long mulscale16(long, long);
#pragma aux mulscale16 =\
    "imul ebx",\
    "shrd eax, edx, 16",\
    parm nomemory [eax][ebx]\
    modify exact [eax edx]

extern long angle_eax(long), angle_edx(long), angle_ebx(long), angle_esi(long);
#pragma aux angle_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux angle_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux angle_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux angle_esi = "" parm [esi] value [esi] modify exact [];

extern short angle_dx(short);
#pragma aux angle_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned char angle_al(unsigned char);
#pragma aux angle_al = "" parm [al] value [al] modify exact [];
/* IMUL produced this dword and the concurrent SHRD did not modify it. */
extern unsigned long angle_product_high(void);
#pragma aux angle_product_high = "" value [edx] modify exact [];

long render_gameplay_angle(long, volatile RenderAngleFrame);
#pragma aux render_gameplay_angle parm caller [esi] [] value [eax] modify exact [eax ecx edx];
long render_gameplay_angle(long player, volatile RenderAngleFrame frame)
{
    long current, previous, fraction, delta, scaled, result;
    AngleWord base;
    ModeWord mode;

    current = angle_eax(player_angle[angle_esi(player)]);
    current = angle_eax(current + 1024);
    previous = angle_edx(previous_angle[angle_esi(player)]);
    delta = angle_eax((current - previous) & 2047);
    fraction = angle_ebx(smoothratio);
    delta = angle_eax(delta - 1024);
    scaled = mulscale16(delta, fraction);
    base.full = angle_product_high();
    /* Refill just DX with the fresh previous angle, including its raw bits. */
    base.low = angle_dx(previous_angle[angle_esi(player)]);
    result = angle_edx((long)(base.full + (unsigned long)scaled));

    mode.full = (unsigned long)angle_eax(0);
    mode.low = angle_al(player_mode[angle_esi(player)]);
    frame.interpolated_angle = (unsigned long)result;
    return (long)mode.full;
}
