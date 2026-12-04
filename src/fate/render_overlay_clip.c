/* The genuine F+8 suffix starts at Z; these loops do not consume zoom.
   Private CALL places its return at F+4 and saves EBX at F+0,
   outside the formal suffix. Named frame fields keep their physical addresses;
   these private constructor writes remain outside production placements. */
typedef struct {
    long z, horizon, y, x;
    unsigned long viewport_dispatch_offset;
    long quarter_right, quarter_bottom, three_quarter_right, three_quarter_bottom;
    long fourth_row_top, fourth_column_left, viewport_right;
    long quarter_height, quarter_width, selected_view;
    long row_or_limit, first_column;
    unsigned long band_base_or_view, angle;
} RenderOverlayClipFrame;

typedef char render_overlay_clip_frame_size[sizeof(RenderOverlayClipFrame) == 76 ? 1 : -1];

extern volatile long window_bottom;
extern volatile short overlay_width, overlay_height, startdmost[];
extern volatile unsigned char overlay_column_delta[];

extern long clip_eax(long), clip_ecx(long), clip_edx(long);
#pragma aux clip_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux clip_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux clip_edx = "" parm [edx] value [edx] modify exact [];

#define WRAP_ADD(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))

extern short clip_dx(short);
#pragma aux clip_dx = "" parm [dx] value [dx] modify exact [];

typedef union {
    unsigned long full;
    unsigned char low;
} OverlayDelta;

/* EBP returns the genuine first column that was not clipped. */
long render_overlay_clip_before(long, volatile RenderOverlayClipFrame);
#pragma aux render_overlay_clip_before parm caller [edx] [] value [ebp] modify exact [eax ecx edx];
long render_overlay_clip_before(long left, volatile RenderOverlayClipFrame frame)
{
    long height = clip_eax(overlay_height);
    long row, column, bottom, edge, x;
    OverlayDelta delta;

    frame.first_column = left;
    frame.row_or_limit = clip_edx(184 - (height >> 1));
    column = 0;
    row = clip_ecx(frame.row_or_limit);
    goto check_width;

draw_column:
    delta.full = (unsigned long)clip_eax(0);
    bottom = clip_edx(window_bottom);
    delta.low = overlay_column_delta[column];
    bottom = clip_edx(WRAP_ADD(bottom, 1));
    edge = clip_eax(WRAP_ADD(row, delta.full));
    if (bottom < edge)
        edge = bottom;
    edge = clip_edx(clip_eax(edge));
    x = clip_eax(WRAP_ADD(frame.first_column, column));
    ++column;
    startdmost[x] = clip_dx((short)edge);

check_width:
    if (column < clip_eax(overlay_width))
        goto draw_column;
    return column;
}

long render_overlay_clip_after(long, volatile RenderOverlayClipFrame);
#pragma aux render_overlay_clip_after parm caller [edx] [] value [ebp] modify exact [eax edx];
long render_overlay_clip_after(long left, volatile RenderOverlayClipFrame frame)
{
    long limit = clip_eax(WRAP_ADD(window_bottom, 1));
    long column = 0;
    long x;

    frame.row_or_limit = limit;
    frame.first_column = left;
    limit = clip_edx(frame.row_or_limit);
    goto check_width;

draw_column:
    x = clip_eax(WRAP_ADD(frame.first_column, column));
    ++column;
    startdmost[x] = clip_dx((short)limit);

check_width:
    if (column < clip_eax(overlay_width))
        goto draw_column;
    return column;
}

/* Store the chosen low word at the already computed screen column. */
extern volatile short startdmost[];
void render_overlay_clip_store(long column, long edge);
#pragma aux render_overlay_clip_store parm [eax] [edx] modify exact [];
void render_overlay_clip_store(long column, long edge)
{
    startdmost[column] = (short)edge;
}
