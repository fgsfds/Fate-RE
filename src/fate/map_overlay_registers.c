typedef unsigned long Dword;

typedef struct {
    Dword zoom, camera_y, camera_x;
    Dword repeat_y, repeat_x, scratch18[4], item_index, scratch2c[11], wall_end, scratch5c[6], sector_index, scratch78[2];
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, scratch98, first_x, first_y, paired_wall, delta_y;
    unsigned char color;
} OverlayProjectionFrame;

extern Dword from_eax(void);
#pragma aux from_eax = "" value [eax] modify exact [];
extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];
extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern const volatile unsigned char world_walls[];

/* EBP is a live output in these fragments of draw_map_overlays. */
Dword overlay_outer_wall_base(void);
#pragma aux overlay_outer_wall_base value [ebp] modify exact [];
Dword overlay_outer_wall_base(void)
{
    return (Dword)world_walls;
}

Dword overlay_outer_wall_pointer(void);
#pragma aux overlay_outer_wall_pointer value [ebp] modify exact [];
Dword overlay_outer_wall_pointer(void)
{
    return from_ebp() + from_edx();
}

Dword overlay_advance_outer_wall(void);
#pragma aux overlay_advance_outer_wall value [ebp] modify exact [];
Dword overlay_advance_outer_wall(void)
{
    return from_ebp() + 32;
}

Dword overlay_outer_wall_sector_index(volatile OverlayProjectionFrame);
#pragma aux overlay_outer_wall_sector_index value [ebp] modify exact [];
Dword overlay_outer_wall_sector_index(volatile OverlayProjectionFrame frame)
{
    return frame.sector_index;
}

extern const volatile unsigned char sprite[];
extern const volatile Dword presentation_width;

Dword overlay_wall_sprite_address(void);
#pragma aux overlay_wall_sprite_address value [ebp] modify exact [];
Dword overlay_wall_sprite_address(void)
{
    return from_ebp() * 44 + (Dword)sprite;
}

Dword overlay_carry_floor_axis(void);
#pragma aux overlay_carry_floor_axis value [ebp] modify exact [];
Dword overlay_carry_floor_axis(void)
{
    return from_eax();
}

Dword overlay_carry_saved_first_x(volatile OverlayProjectionFrame);
#pragma aux overlay_carry_saved_first_x value [ebp] modify exact [];
Dword overlay_carry_saved_first_x(volatile OverlayProjectionFrame frame)
{
    return frame.first_x;
}

Dword overlay_carry_camera_y(volatile OverlayProjectionFrame);
#pragma aux overlay_carry_camera_y value [ebp] modify exact [];
Dword overlay_carry_camera_y(volatile OverlayProjectionFrame frame)
{
    return frame.camera_y;
}

Dword overlay_carry_floor_repeat_x(volatile OverlayProjectionFrame);
#pragma aux overlay_carry_floor_repeat_x value [ebp] modify exact [];
Dword overlay_carry_floor_repeat_x(volatile OverlayProjectionFrame frame)
{
    return frame.repeat_x;
}

Dword overlay_carry_floor_repeat_y(volatile OverlayProjectionFrame);
#pragma aux overlay_carry_floor_repeat_y value [ebp] modify exact [];
Dword overlay_carry_floor_repeat_y(volatile OverlayProjectionFrame frame)
{
    return frame.repeat_y;
}

Dword overlay_carry_camera_x(volatile OverlayProjectionFrame);
#pragma aux overlay_carry_camera_x value [ebp] modify exact [];
Dword overlay_carry_camera_x(volatile OverlayProjectionFrame frame)
{
    return frame.camera_x;
}

Dword overlay_carry_viewport_width(void);
#pragma aux overlay_carry_viewport_width value [ebp] modify exact [];
Dword overlay_carry_viewport_width(void)
{
    return presentation_width;
}

Dword overlay_carry_next_sprite(volatile OverlayProjectionFrame);
#pragma aux overlay_carry_next_sprite value [ebp] modify exact [];
Dword overlay_carry_next_sprite(volatile OverlayProjectionFrame frame)
{
    return frame.item_index;
}
