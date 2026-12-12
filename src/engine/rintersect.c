/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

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
extern long from_si(void);
#pragma aux from_si = value [esi] modify exact [];
extern long from_bp(void);
#pragma aux from_bp = value [ebp] modify exact [];

/* Save the origin and preserve the frame consumed by the shared return. */
/* Overlay after the three register saves and 20-byte local allocation. */
struct ray_frame {
    long z1, dx_times_y, dy_times_x, offset_y, y1;
    long saved_registers[3], return_address;
    long dy, dz, x2, y2, x3, y3;
    long *xout, *yout, *zout;
};
extern void begin_ray_intersection(long x1, long y1, long z1, long dx);
#pragma aux begin_ray_intersection = "push esi" "push edi" "push ebp" "sub esp,20" \
    parm [eax] [edx] [ebx] [ecx] modify exact [esi edi];
/* With A = ray direction, B = wall start - wall end, and C = wall start - origin,
 * leave A x B in EAX, C x B in EDX, and A x C in ECX.
 */

extern void save_origin_x(long);
#pragma aux save_origin_x = parm [edi] modify exact [];
extern void save_ray_dx(long);
#pragma aux save_ray_dx = parm [esi] modify exact [];
extern void load_wall_x_span(void);
#pragma aux load_wall_x_span = "mov ebp,[esp+44]" "sub ebp,[esp+52]" modify exact [];
extern unsigned long from_di(void);
#pragma aux from_di = value [edi] modify exact [];
extern void multiply_wall_dx(void);
#pragma aux multiply_wall_dx = "imul ebp,[esp+12]" modify exact [];
extern long save_ray_numerator(void);
#pragma aux save_ray_numerator = "mov ebp,edx" value [edx] modify exact [];
extern long segment_numerator(void);
#pragma aux segment_numerator = value [ecx] modify exact [];
extern long ray_denominator(void);
#pragma aux ray_denominator = value [eax] modify exact [];
extern long ray_distance_16(long numerator, long denominator);
#pragma aux ray_distance_16 = "mov edx,eax" \
    "sar edx,16" "shl eax,16" "idiv ebx" \
    parm [eax] [ebx] value [eax] modify exact [eax edx];
extern long ray_mulscale16(long delta, long distance);
#pragma aux ray_mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm [eax] [ebx] value [eax] modify exact [eax edx];
extern long ray_delta_x(void);
#pragma aux ray_delta_x = value [esi] modify exact [];
extern long ray_origin_x(void);
#pragma aux ray_origin_x = value [edi] modify exact [];
extern long origin_coordinate(long);
#pragma aux origin_coordinate = parm [edx] value [edx] modify exact [];
extern long ray_projected_x(long coordinate);
#pragma aux ray_projected_x = "" parm [edi] value [edi] modify exact [];
extern long ray_projected_yz(long coordinate);
#pragma aux ray_projected_yz = "" parm [edx] value [edx] modify exact [];
extern void drop_ray_locals(void);
#pragma aux drop_ray_locals = "add esp,20" modify exact [];
extern int finish_rintersect(long result);
#pragma aux finish_rintersect aborts parm [eax] modify exact [eax];
#pragma aux rintersect parm caller [eax] [edx] [ebx] [ecx] aborts modify exact [eax ebx ecx edx esi edi];

int rintersect(long x1, long y1, long z1, long dx,
               volatile struct ray_frame frame)
{
    long denominator, distance, offset, coordinate;

    begin_ray_intersection(x1, y1, z1, dx);
    save_origin_x(from_ax());
    frame.y1 = from_dx();
    frame.z1 = from_bx();
    save_ray_dx(from_cx());

    /* Form the determinant and wall-to-ray Y offset in 32-bit arithmetic. */
    in_cx(frame.y2);
    in_bx(frame.y3);
    in_ax(from_si());
    in_cx((unsigned long)from_cx() - (unsigned long)from_bx());
    in_ax((unsigned long)from_cx() * (unsigned long)from_ax());
    load_wall_x_span();
    in_dx(frame.dy);
    in_dx((unsigned long)from_dx() * (unsigned long)from_bp());
    in_bx(frame.y1);
    in_ax((unsigned long)from_ax() - (unsigned long)from_dx());
    in_dx(frame.y2);
    in_dx((unsigned long)from_dx() - (unsigned long)from_bx());
    frame.offset_y = from_dx();
    /* Form C x B and A x C with the saved wall-to-ray Y offset. */
    in_dx(frame.x2);
    in_bx(frame.dy);
    in_dx((unsigned long)from_dx() - from_di());
    in_bx((unsigned long)from_dx() * from_bx());
    in_dx((unsigned long)from_dx() * from_cx());
    frame.dy_times_x = from_bx();
    in_bx(frame.offset_y);
    in_bx((unsigned long)from_bx() * from_si());
    frame.dx_times_y = from_bx();
    multiply_wall_dx();
    in_cx(frame.dx_times_y);
    in_bx(frame.dy_times_x);
    in_dx((unsigned long)from_dx() - from_bp());
    in_cx((unsigned long)from_cx() - from_bx());
    denominator = from_ax();
    /* The ray starts at zero. The wall includes its start and excludes its end. */
    if (denominator < 0)
        goto negative;
    if (denominator == 0)
        goto done;
    if (save_ray_numerator() >= 0)
        goto positive_segment;
miss:
    in_ax(0);
    goto done;
positive_segment:
    if (segment_numerator() < 0)
        goto miss;
    if (segment_numerator() < ray_denominator())
        goto intersection;
    goto miss;
negative:
    if (save_ray_numerator() > 0 || segment_numerator() > 0 ||
        segment_numerator() <= ray_denominator())
        goto miss;
intersection:
    /* Project each coordinate with the same signed 16.16 ray distance. */
    in_bx(ray_denominator());
    distance = ray_distance_16(from_bp(), from_bx());
    in_bx(distance);
    offset = ray_mulscale16(ray_delta_x(), distance);
    coordinate = ray_projected_x(ray_origin_x() + offset);
    *frame.xout = coordinate;
    offset = ray_mulscale16(frame.dy, distance);
    coordinate = ray_projected_yz(origin_coordinate(frame.y1) + offset);
    *frame.yout = coordinate;
    offset = ray_mulscale16(frame.dz, distance);
    coordinate = ray_projected_yz(origin_coordinate(frame.z1) + offset);
    *frame.zout = coordinate;
    in_ax(1);
done:
    drop_ray_locals();
    return finish_rintersect(ray_denominator());
}
