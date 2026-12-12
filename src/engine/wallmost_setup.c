/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
/* Four jump continuations share the geometry entry's existing stack.
 * With Watcom 10.5 aborts, the stack parameter starts at the current ESP.
 * There is no return address or argument push between these entries.
 * The two work slots exchange height and slope roles for opposite ends. */
struct wall_slots {
    long output, left_height, top_right, projected_x;
    long left_work, right_work, top_left, top_flags;
    long bottom_left, right_depth, bottom_right, first_wall;
    long left_depth, base_dx, right_height, base_dy;
    long sector_number, delta_y, delta_x, reserved19;
    long right_column, left_column, reserved22, wall_x;
    long wall_y, slope, clip_flags, height;
};
extern long wall[], xb1[], xb2[], yb1[], yb2[], xdimen;
extern long camera_x, camera_y, camera_z, wall_clip_top, wall_clip_bottom;
extern long view_ray_x, view_ray_y;
extern unsigned char sector[];

#define AT_BYTE_OFFSET(values, offset) (*(long *)((char *)(values) + (offset)))

/* This continuation uses the saved frame from the wallmost geometry entry. */
extern void wallmost_right_ray(volatile struct wall_slots slots);
extern void wallmost_right_height(volatile struct wall_slots slots);
extern void wallmost_clip_flags(volatile struct wall_slots slots);

extern long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];

extern void in_ax(long value);
#pragma aux in_ax = "" parm [eax] modify exact [];

extern long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];

extern void in_bx(long value);
#pragma aux in_bx = "" parm [ebx] modify exact [];

extern long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];

extern void in_cx(long value);
#pragma aux in_cx = "" parm [ecx] modify exact [];

extern long from_dx(void);
#pragma aux from_dx = value [edx] modify exact [];

extern void in_dx(long value);
#pragma aux in_dx = "" parm [edx] modify exact [];

extern long from_di(void);
#pragma aux from_di = value [edi] modify exact [];

extern void in_di(long value);
#pragma aux in_di = "" parm [edi] modify exact [];

extern long from_si(void);
#pragma aux from_si = value [esi] modify exact [];

extern void in_si(long value);
#pragma aux in_si = "" parm [esi] modify exact [];

extern long from_bp(void);
#pragma aux from_bp = value [ebp] modify exact [];

extern long scale20(long value, long factor);
#pragma aux scale20 = "imul ebx" "shrd eax, edx, 20" \
    parm nomemory [eax] [ebx] value [eax] modify exact [eax edx];

extern long sum_products24(long first, long second, long third, long fourth);
#pragma aux sum_products24 = "imul ebx" "xchg esi, eax" "mov ebx, edx" "imul edi" \
    "add eax, esi" "adc edx, ebx" "shrd eax, edx, 24" \
    parm nomemory [eax] [ebx] [esi] [edi] value [eax] modify exact [eax ebx edx esi];

extern long magnitude(long value);
#pragma aux magnitude = "test eax, eax" "jns positive" "neg eax" "positive:" \
    parm nomemory [eax] value [eax] modify exact [eax];

extern void check_right_window_edge(void);
#pragma aux check_right_window_edge = "cmp edx, edi" "db 75h, 18h" /* marker-rel8 +1,+2 */ modify exact [eax ebx edx esi edi];

extern void skip_right_wall_ray(void);
#pragma aux skip_right_wall_ray = "db 0ebh, 24h" /* marker-rel8 0,+1 */ modify exact [];

void wallmost_left_height(volatile struct wall_slots slots);
#pragma aux wallmost_left_height parm caller [] aborts;

void wallmost_left_height(volatile struct wall_slots slots)
{
    /* Project the left endpoint and choose the right endpoint ray. */
    slots.height = from_ax();
    in_ax(slots.height);
    in_dx(camera_z);
    in_si(slots.first_wall);
    in_ax(from_ax() - from_dx());
    in_si(from_si() << 5);
    in_ax((unsigned long)from_ax() << 7);
    in_bx(AT_BYTE_OFFSET(wall, from_si()));
    slots.left_work = from_ax();
    in_ax(slots.wall_x);
    in_ax(from_ax() - from_bx());
    in_ax((unsigned long)from_ax() << 8);
    in_bx(from_di());
    slots.projected_x = from_ax();
    in_ax(slots.delta_x);
    in_ax(scale20(from_ax(), from_bx()));
    in_dx(slots.projected_x);
    in_dx(from_dx() + from_ax());
    in_ax(slots.base_dy);
    slots.projected_x = from_dx();
    in_dx(slots.slope);
    in_ax(-from_ax());
    in_dx(from_dx() * from_ax());
    in_ax(slots.wall_y);
    slots.right_work = from_dx();
    in_dx(AT_BYTE_OFFSET(wall, from_si() + 4));
    in_si(from_ax());
    in_si(from_si() - from_dx());
    in_ax(slots.delta_y);
    in_si((unsigned long)from_si() << 8);
    in_ax(scale20(from_ax(), from_bx()));
    in_bx(from_ax() + from_si());
    in_ax(slots.base_dx);
    in_ax((unsigned long)from_ax() * slots.slope);
    in_di(slots.projected_x);
    in_si(slots.right_work);
    in_ax(sum_products24(from_ax(), from_bx(), from_si(), from_di()));
    in_dx(slots.left_work);
    in_dx(from_dx() + from_ax());
    slots.height = from_dx();
    in_dx(xdimen);
    in_di(xb2[from_bp()]);
    in_dx(from_dx() - 1);
    check_right_window_edge();
    in_ax(view_ray_x);
    in_dx(view_ray_y);
    in_si(view_ray_x);
    in_ax(from_ax() - from_dx());
    in_bx(from_dx() + from_si());
    skip_right_wall_ray();
    in_ax(slots.delta_x);
    in_dx(slots.wall_x);
    in_bx(camera_x);
    in_ax(from_ax() + from_dx());
    in_si(slots.wall_y);
    in_ax(from_ax() - from_bx());
    in_bx(slots.delta_y);
    in_di(camera_y);
    in_bx(from_bx() + from_si());
    in_bx(from_bx() - from_di());
}

extern void scale_ray_x(void);
#pragma aux scale_ray_x = "imul eax, dword ptr [esp + 0x44]" modify exact [eax];

extern void scale_ray_y(void);
#pragma aux scale_ray_y = "imul ebx, dword ptr [esp + 0x48]" modify exact [ebx];

extern void determine_ray_intersection(void);
#pragma aux determine_ray_intersection = "cmp edx, eax" "jle branch_3c7" "mov eax, edi" "mov edx, eax" "sar edx, 4" "shl eax, 0x1c" \
    "idiv ebx" "mov edi, eax" "branch_3c7:" "mov eax, dword ptr [esp + 0x40]" modify exact [eax edx edi];

extern void read_plane_selector(void);
#pragma aux read_plane_selector = "mov bl, byte ptr [esp + 0x70]" modify exact [ebx];

extern void read_right_plane_height(void);
#pragma aux read_right_plane_height = "test bl, bl" "jne branch_3fd" "mov ax, word ptr [esi + sector+0x12]" "mov ebx, ecx" "cwde" \
    "mov edx, eax" "sar edx, 0x11" "shl eax, 0xf" "idiv ebx" "mov dword ptr [esp + 0x64], eax" \
    "mov esi, dword ptr [esi + sector+4]" "db 0ebh, 1eh" /* marker-rel8 +1,+2 */ "branch_3fd:" modify exact [eax ebx edx esi];

extern void read_alternate_right_height(void);
#pragma aux read_alternate_right_height = "mov ax, word ptr [esi + sector+0x1a]" "mov ebx, ecx" "cwde" "mov edx, eax" "sar edx, 0x11" \
    "shl eax, 0xf" "idiv ebx" "mov dword ptr [esp + 0x64], eax" \
    "mov esi, dword ptr [esi + sector+8]" modify exact [eax ebx edx esi];

void wallmost_right_ray(volatile struct wall_slots slots);
#pragma aux wallmost_right_ray parm caller [] aborts;

void wallmost_right_ray(volatile struct wall_slots slots)
{
    /* Intersect the right ray with the wall and select the sector plane height. */
    in_dx(slots.wall_y);
    in_dx(from_dx() - camera_y);
    in_dx(from_dx() * from_ax());
    in_si(camera_x);
    in_di(slots.wall_x);
    in_di(from_di() - from_si());
    in_di(from_di() * from_bx());
    scale_ray_x();
    in_dx(from_dx() - from_di());
    in_di(from_dx());
    scale_ray_y();
    in_bx(from_bx() - from_ax());
    in_ax(from_bx());
    in_ax(magnitude(from_ax()));
    in_dx(from_ax());
    in_ax(from_di());
    in_ax(from_ax() >> 3);
    in_ax(magnitude(from_ax()));
    determine_ray_intersection();
    in_si(from_ax());
    in_si(from_si() << 2);
    in_si(from_si() + from_ax());
    read_plane_selector();
    in_si(from_si() << 3);
    read_right_plane_height();
    read_alternate_right_height();
}

void wallmost_right_height(volatile struct wall_slots slots);
#pragma aux wallmost_right_height parm caller [] aborts;

void wallmost_right_height(volatile struct wall_slots slots)
{
    /* Project the second height using the right endpoint ray. */
    in_ax(camera_z);
    in_cx(slots.first_wall);
    in_si(from_si() - from_ax());
    in_cx(from_cx() << 5);
    in_si((unsigned long)from_si() << 7);
    in_dx(AT_BYTE_OFFSET(wall, from_cx()));
    slots.right_work = from_si();
    in_si(slots.wall_x);
    in_bx(from_di());
    in_si(from_si() - from_dx());
    in_ax(slots.delta_x);
    in_si((unsigned long)from_si() << 8);
    in_ax(scale20(from_ax(), from_bx()));
    in_si(from_si() + from_ax());
    in_ax(slots.base_dy);
    in_dx(slots.slope);
    in_ax(-from_ax());
    in_dx(from_dx() * from_ax());
    in_bx(AT_BYTE_OFFSET(wall, from_cx() + 4));
    in_ax(slots.wall_y);
    slots.left_work = from_dx();
    in_cx(from_ax());
    in_ax(slots.delta_y);
    in_cx(from_cx() - from_bx());
    in_bx(from_di());
    in_cx((unsigned long)from_cx() << 8);
    in_ax(scale20(from_ax(), from_bx()));
    in_bx(from_ax() + from_cx());
    in_ax(slots.base_dx);
    in_ax((unsigned long)from_ax() * slots.slope);
    in_di(from_si());
    in_si(slots.left_work);
    in_ax(sum_products24(from_ax(), from_bx(), from_si(), from_di()));
    in_si(slots.right_work);
}

extern void set_first_top_clip_bit(void);
#pragma aux set_first_top_clip_bit = "mov dword ptr [esp + 0x20], eax" "cmp esi, edi" "setl al" "mov edx, eax" \
    "mov edi, dword ptr [esp + 8]" modify exact [eax edx edi];

extern void set_second_top_clip_bit(void);
#pragma aux set_second_top_clip_bit = "cmp eax, edi" "setl al" modify exact [eax];

extern void set_first_bottom_clip_bit(void);
#pragma aux set_first_bottom_clip_bit = "mov edx, dword ptr [esp + 0x6c]" "cmp edx, ebx" "setg dl" modify exact [edx];

extern void set_second_bottom_clip_bit(void);
#pragma aux set_second_bottom_clip_bit = "cmp esi, ecx" "setg dl" modify exact [edx];

extern void choose_wallmost_clipper(void);
#pragma aux choose_wallmost_clipper = "cmp eax, 3" "db 75h, 46h" modify exact [eax ebx ecx edx esi edi];

void wallmost_clip_flags(volatile struct wall_slots slots);
#pragma aux wallmost_clip_flags parm caller [] aborts;

void wallmost_clip_flags(volatile struct wall_slots slots)
{
    /* Set the clipping flags and prepare the visible column positions. */
    in_bx(yb2[from_bp()]);
    in_si(from_si() + from_ax());
    in_ax(wall_clip_top);
    in_ax(scale20(from_ax(), from_bx()));
    slots.top_right = from_ax();
    in_bx(yb1[from_bp()]);
    in_ax(wall_clip_top);
    in_ax(scale20(from_ax(), from_bx()));
    in_di(from_ax());
    slots.top_left = from_ax();
    in_bx(yb2[from_bp()]);
    in_ax(wall_clip_bottom);
    in_ax(scale20(from_ax(), from_bx()));
    slots.bottom_right = from_ax();
    in_bx(yb1[from_bp()]);
    in_ax(wall_clip_bottom);
    in_ax(scale20(from_ax(), from_bx()));
    set_first_top_clip_bit();
    in_dx(from_dx() & 0xff);
    in_ax(slots.height);
    in_dx(from_dx() * 2);
    set_second_top_clip_bit();
    in_ax(from_ax() & 0xff);
    in_bx(slots.bottom_right);
    in_ax(from_ax() + from_dx());
    set_first_bottom_clip_bit();
    in_dx(from_dx() & 0xff);
    in_dx(from_dx() << 2);
    in_cx(slots.bottom_left);
    in_ax(from_ax() + from_dx());
    set_second_bottom_clip_bit();
    in_dx(from_dx() & 0xff);
    in_dx(from_dx() << 3);
    in_di(from_bp());
    in_ax(from_ax() + from_dx());
    in_di(from_di() << 2);
    slots.clip_flags = from_ax();
    in_ax(AT_BYTE_OFFSET(xb1, from_di()));
    slots.left_column = from_ax();
    in_ax(AT_BYTE_OFFSET(xb2, from_di()));
    slots.right_column = from_ax();
    in_ax(AT_BYTE_OFFSET(yb2, from_di()));
    slots.right_depth = from_ax();
    in_ax(AT_BYTE_OFFSET(yb1, from_di()));
    slots.left_depth = from_ax();
    in_ax(slots.height);
    slots.right_height = from_ax();
    in_ax(slots.clip_flags);
    slots.left_height = from_si();
    in_ax(from_ax() & 3);
    in_cx(slots.right_column);
    slots.top_flags = from_ax();
    in_ax(slots.left_column);
    in_dx(slots.output);
    in_cx(from_cx() - from_ax());
    in_bx(from_ax() * 2);
    in_cx(from_cx() * 2);
    in_ax(slots.top_flags);
    in_cx(from_cx() + 2);
    in_bx(from_bx() + from_dx());
    choose_wallmost_clipper();
    in_di(from_bx());
    in_ax(0);
}
