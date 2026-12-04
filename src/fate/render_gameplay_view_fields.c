/* Isolated reads of the original current-player interpolation homes. */
typedef union {
    unsigned long full;
    short word;
} RenderAngleHome;

typedef struct {
    long interpolated_scale, interpolated_z, interpolated_horizon;
    long interpolated_y, interpolated_x;
    unsigned long viewport_dispatch_offset;
    long quarter_right, quarter_bottom, three_quarter_right, three_quarter_bottom;
    long fourth_row_top, fourth_column_left, viewport_right;
    long quarter_height, quarter_width, selected_view;
    long focus_y, focus_x, viewport_number;
    RenderAngleHome interpolated_angle;
} RenderViewFrame;

/* With one outgoing dword, F+0 is the real pushed entry player carrier.
   With two outgoing dwords, the older signed sector precedes it. */
typedef struct {
    unsigned long current_player_carrier;
    RenderViewFrame frame;
} RenderSectorPushedFrame;

typedef struct {
    long signed_sector;
    RenderSectorPushedFrame owner;
} RenderHorizonPushedFrame;

typedef char render_view_frame_size[sizeof(RenderViewFrame)==80 ? 1 : -1];
typedef char render_sector_frame_size[sizeof(RenderSectorPushedFrame)==84 ? 1 : -1];
typedef char render_horizon_frame_size[sizeof(RenderHorizonPushedFrame)==88 ? 1 : -1];

/* Keep the 84-byte Z reader in its own object: Watcom otherwise aliases it
   with the identical 80-byte horizon reader. Both frame contracts are real. */
#ifdef FATE_WORLD_Z_FIELDS
long render_view_fields_world_z(volatile RenderSectorPushedFrame frame);
#pragma aux render_view_fields_world_z parm caller [] value [ebx] modify exact [ebx];
long render_view_fields_world_z(volatile RenderSectorPushedFrame frame) { return frame.frame.interpolated_z; }
#else
long render_view_fields_read_horizon(volatile RenderViewFrame frame);
#pragma aux render_view_fields_read_horizon parm caller [] value [ebx] modify exact [ebx];
long render_view_fields_read_horizon(volatile RenderViewFrame frame)
{
    return frame.interpolated_horizon;
}

long render_view_fields_read_angle(volatile RenderSectorPushedFrame frame);
#pragma aux render_view_fields_read_angle parm caller [] value [ecx] modify exact [ecx];
long render_view_fields_read_angle(volatile RenderSectorPushedFrame frame)
{
    return frame.frame.interpolated_angle.word;
}

long render_view_fields_read_y(volatile RenderSectorPushedFrame frame);
#pragma aux render_view_fields_read_y parm caller [] value [edx] modify exact [edx];
long render_view_fields_read_y(volatile RenderSectorPushedFrame frame)
{
    return frame.frame.interpolated_y;
}

long render_view_fields_read_x(volatile RenderHorizonPushedFrame frame);
#pragma aux render_view_fields_read_x parm caller [] value [eax] modify exact [eax];
long render_view_fields_read_x(volatile RenderHorizonPushedFrame frame)
{
    return frame.owner.frame.interpolated_x;
}

long render_view_fields_read_z(volatile RenderHorizonPushedFrame frame);
#pragma aux render_view_fields_read_z parm caller [] value [ebx] modify exact [ebx];
long render_view_fields_read_z(volatile RenderHorizonPushedFrame frame)
{
    return frame.owner.frame.interpolated_z;
}

long render_view_fields_reload_y(volatile RenderViewFrame frame);
#pragma aux render_view_fields_reload_y parm caller [] value [edx] modify exact [edx];
long render_view_fields_reload_y(volatile RenderViewFrame frame)
{
    return frame.interpolated_y;
}

long render_view_fields_reload_x(volatile RenderViewFrame frame);
#pragma aux render_view_fields_reload_x parm caller [] value [eax] modify exact [eax];
long render_view_fields_reload_x(volatile RenderViewFrame frame)
{
    return frame.interpolated_x;
}

/* Single-view carriers differ from split-view staging. */
long render_view_fields_world_horizon(volatile RenderViewFrame frame);
#pragma aux render_view_fields_world_horizon parm caller [] value [edi] modify exact [edi];
long render_view_fields_world_horizon(volatile RenderViewFrame frame) { return frame.interpolated_horizon; }
long render_view_fields_world_y(volatile RenderHorizonPushedFrame frame);
#pragma aux render_view_fields_world_y parm caller [] value [edx] modify exact [edx];
long render_view_fields_world_y(volatile RenderHorizonPushedFrame frame) { return frame.owner.frame.interpolated_y; }

/* The map calls use the same frame without outgoing room arguments. */
long render_view_fields_map_angle(volatile RenderViewFrame frame);
#pragma aux render_view_fields_map_angle parm caller [] value [ecx] modify exact [ecx];
long render_view_fields_map_angle(volatile RenderViewFrame frame)
{
    return frame.interpolated_angle.word;
}
long render_view_fields_map_zoom(volatile RenderViewFrame frame);
#pragma aux render_view_fields_map_zoom parm caller [] value [eax] modify exact [eax];
long render_view_fields_map_zoom(volatile RenderViewFrame frame)
{
    return frame.interpolated_scale;
}
#endif
