/* Camera coordinate pipeline with the real F+8 owner-frame suffix. */
typedef struct {
    long z, horizon, y, x;
    unsigned long viewport_dispatch_offset;
    long quarter_right, quarter_bottom, three_quarter_right, three_quarter_bottom;
    long fourth_row_top, fourth_column_left, viewport_right;
    long quarter_height, quarter_width, selected_view;
    long focus_y, focus_x, viewport_number;
    unsigned long interpolated_angle;
} RenderCoordinateFrame;

typedef char render_coordinate_frame_size[sizeof(RenderCoordinateFrame) == 76 ? 1 : -1];

extern volatile long player_x[16], player_y[16], player_z[16];
extern volatile long player_horizon[16], player_zoom[16];
extern volatile long previous_x[16], previous_y[16], previous_z[16];
extern volatile long previous_horizon[16], previous_zoom[16], smoothratio;

/* Build Engine by Ken Silverman. See src/engine/BUILDLIC.TXT.
   This is the existing primitive from src/fate/interpolation_draw.c. */
extern long mulscale16(long, long);
#pragma aux mulscale16 =\
    "imul ebx",\
    "shrd eax, edx, 16",\
    parm nomemory [eax][ebx]\
    modify exact [eax edx]

extern long coordinate_eax(long), coordinate_edx(long), coordinate_ebx(long);
extern long coordinate_esi(long), coordinate_edi(long);
#pragma aux coordinate_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux coordinate_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux coordinate_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux coordinate_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux coordinate_edi = "" parm [edi] value [edi] modify exact [];

#define WRAP_ADD(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define WRAP_SUB(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))

long render_gameplay_coordinates(long, volatile RenderCoordinateFrame);
#pragma aux render_gameplay_coordinates parm caller [esi] [] value [edx] modify exact [eax ebx ecx edx];
long render_gameplay_coordinates(long player, volatile RenderCoordinateFrame frame)
{
    long current, prior, fraction, delta, scaled, result, next_prior;

    current = coordinate_eax(player_x[coordinate_esi(player)]);
    prior = coordinate_edx(previous_x[coordinate_esi(player)]);
    fraction = coordinate_ebx(smoothratio);
    scaled = mulscale16(coordinate_eax(WRAP_SUB(current, prior)), fraction);
    prior = coordinate_edx(previous_x[coordinate_esi(player)]);
    next_prior = coordinate_edi(previous_y[coordinate_esi(player)]);
    result = coordinate_edx(WRAP_ADD(prior, scaled));

    current = coordinate_eax(player_y[coordinate_esi(player)]);
    fraction = coordinate_ebx(smoothratio);
    delta = coordinate_eax(WRAP_SUB(current, next_prior));
    frame.x = result;
    scaled = mulscale16(delta, fraction);
    prior = coordinate_edx(previous_y[coordinate_esi(player)]);
    next_prior = previous_z[coordinate_esi(player)];
    result = coordinate_edx(WRAP_ADD(prior, scaled));

    current = coordinate_eax(player_z[coordinate_esi(player)]);
    fraction = coordinate_ebx(smoothratio);
    delta = coordinate_eax(WRAP_SUB(current, next_prior));
    frame.y = result;
    scaled = mulscale16(delta, fraction);
    prior = coordinate_edx(previous_z[coordinate_esi(player)]);
    frame.z = coordinate_edx(WRAP_ADD(prior, scaled));

    current = coordinate_eax(player_horizon[coordinate_esi(player)]);
    prior = coordinate_edx(previous_horizon[coordinate_esi(player)]);
    fraction = coordinate_ebx(smoothratio);
    scaled = mulscale16(coordinate_eax(WRAP_SUB(current, prior)), fraction);
    prior = coordinate_edx(previous_horizon[coordinate_esi(player)]);
    next_prior = coordinate_edi(previous_zoom[coordinate_esi(player)]);
    result = coordinate_edx(WRAP_ADD(prior, scaled));

    current = coordinate_eax(player_zoom[coordinate_esi(player)]);
    fraction = coordinate_ebx(smoothratio);
    delta = coordinate_eax(WRAP_SUB(current, next_prior));
    frame.horizon = result;
    scaled = mulscale16(delta, fraction);
    prior = coordinate_edx(previous_zoom[coordinate_esi(player)]);
    return coordinate_edx(WRAP_ADD(prior, scaled));
}
