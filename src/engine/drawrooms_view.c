/* Initialize the room viewport, camera, and stereo view. */
typedef unsigned long Dword;
typedef long Coord;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern unsigned char al(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void), from_ebp(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

typedef struct {
    Dword saved_registers[4];
    Dword horizon, sector;
} RoomEntryFrame;

extern const volatile Dword windowx1, windowx2, windowy1, windowy2;
extern const volatile Dword viewingrange_scaled, viewingrange_reciprocal_scaled, view_height;
extern const volatile Dword room_view_scale, room_view_visibility, viewingrange_reciprocal;
extern const volatile Dword totalclock, stereofps, room_eye, room_eye_shift, room_graphics_mode;
extern const volatile Dword software_framebuffer;
extern const volatile short sintable[];
extern volatile Dword permanent_sprite_phase, room_drawn_area, globalposx, globalposy, globalposz;
extern volatile Dword globalhoriz, wall_clip_top, wall_clip_bottom, room_scaled_view, base_visibility;
extern volatile Dword room_aspect_visibility, base_plane_visibility, totalclocklock, frameplace;
extern volatile Dword view_ray_x, view_ray_y;
extern volatile short view_angle, room_view_sector;
extern short ax(short), from_ax(void), from_cx(void);
extern unsigned char ah(unsigned char), ch(unsigned char), from_ah(void), from_ch(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux from_ch = "" value [ch] modify exact [];

void room_start_viewport_area(void)
{
    esi(0);
    permanent_sprite_phase = from_esi();
    esi(windowx2);
    edi(windowx1);
    esi(from_esi() + 1);
    esi(from_esi() - from_edi());
    edi(windowy2);
}

#pragma aux room_read_viewport_top value [ebp];
Dword room_read_viewport_top(void)
{
    return windowy1;
}

void room_store_camera_position(void)
{
    edi(from_edi() + 1);
    edi(from_edi() - from_ebp());
    esi(from_esi() * from_edi());
    globalposx = from_eax();
    globalposy = from_edx();
    globalposz = from_ebx();
    ch(from_ch() & 7);
}

void room_read_camera_horizon_scale(void)
{
    volatile RoomEntryFrame frame;
    eax(frame.horizon);
    ebx(viewingrange_scaled);
    edi(room_drawn_area);
    view_angle = from_cx();
    edi(from_edi() + from_esi());
    eax(from_eax() - 100);
    room_drawn_area = from_edi();
}

void room_center_camera_horizon(void)
{
    edx(view_height);
    edx((Coord)from_edx() >> 1);
    eax(from_eax() + from_edx());
    edx(viewingrange_reciprocal_scaled);
    globalhoriz = from_eax();
    eax(0UL - from_eax());
    eax(from_eax() * from_edx());
}

#pragma aux room_read_global_horizon value [ebp];
Dword room_read_global_horizon(void)
{
    return globalhoriz;
}

void room_setup_wall_clip_limits(void)
{
    edx(view_height);
    wall_clip_top = from_eax();
    eax(viewingrange_reciprocal_scaled);
    edx(from_edx() - from_ebp());
    edx(from_edx() * from_eax());
    ebx(viewingrange_scaled);
    eax(room_view_scale);
    wall_clip_bottom = from_edx();
}

void room_save_scaled_projection(void)
{
    ebx(viewingrange_scaled);
    room_scaled_view = from_eax();
    eax(room_view_visibility);
}

void room_save_base_visibility(void)
{
    ebx(viewingrange_reciprocal);
    base_visibility = from_eax();
}

void room_save_aspect_visibility(void)
{
    ebx(320);
    room_aspect_visibility = from_eax();
}

void room_save_camera_sector_and_clock(void)
{
    volatile RoomEntryFrame frame;
    base_plane_visibility = from_eax();
    eax(frame.sector);
    room_view_sector = from_ax();
    eax(totalclock);
    totalclocklock = from_eax();
}

int room_make_camera_ray(void)
{
    eax(view_angle);
    eax(from_eax() + 512);
    eax(from_eax() & 2047);
    eax(sintable[from_eax()]);
    view_ray_x = from_eax();
    ax(view_angle);
    ah(from_ah() & 7);
    eax(from_ax());
    eax(sintable[from_eax()]);
    view_ray_y = from_eax();
    return stereofps != 0;
}

int room_draw_right_eye(void)
{
    return room_eye != 0;
}

void room_read_stereo_y_scale_inputs(void)
{
    ebx(room_eye_shift);
    eax(view_ray_y);
}

void room_left_eye_camera_x(void)
{
    edi(globalposx);
    ebx(room_eye_shift);
    edi(from_edi() + from_eax());
    eax(view_ray_x);
    globalposx = from_edi();
}

#pragma aux room_read_camera_y value [ebp];
Dword room_read_camera_y(void)
{
    return globalposy;
}

#pragma aux room_left_eye_camera_y value [ebp];
Dword room_left_eye_camera_y(void)
{
    return from_ebp() - from_eax();
}

int room_left_eye_page_flip(void)
{
    eax(room_graphics_mode);
    globalposy = from_ebp();
    return from_eax() == 7;
}

void room_right_eye_camera_x(void)
{
    ebx(globalposx);
    ebx(from_ebx() - from_eax());
    eax(view_ray_x);
    globalposx = from_ebx();
    ebx(room_eye_shift);
}

int room_right_eye_camera_y_and_page_flip(void)
{
    ecx(globalposy);
    ecx(from_ecx() + from_eax());
    esi(room_graphics_mode);
    globalposy = from_ecx();
    return from_esi() == 7;
}

void room_flip_left_eye_page(void)
{
    eax(software_framebuffer);
}

void room_flip_right_eye_page(void)
{
    eax(software_framebuffer);
    eax(from_eax() + 65536);
}

void room_set_stereo_page(void)
{
    frameplace = from_eax();
}
