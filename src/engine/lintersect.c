/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern unsigned long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];
extern unsigned long in_ax(unsigned long);
#pragma aux in_ax = "" parm [eax] value [eax] modify exact [];
extern unsigned long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];
extern unsigned long in_bx(unsigned long);
#pragma aux in_bx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];
extern unsigned long in_cx(unsigned long);
#pragma aux in_cx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long from_dx(void);
#pragma aux from_dx = value [edx] modify exact [];
extern unsigned long in_dx(unsigned long);
#pragma aux in_dx = "" parm [edx] value [edx] modify exact [];
extern unsigned long from_si(void);
#pragma aux from_si = value [esi] modify exact [];
extern unsigned long from_di(void);
#pragma aux from_di = value [edi] modify exact [];
extern unsigned long in_di(unsigned long);
#pragma aux in_di = "" parm [edi] value [edi] modify exact [];
extern unsigned long from_bp(void);
#pragma aux from_bp = value [ebp] modify exact [];

/* The private overlay begins at ESP after saving x1. Caller arguments
 * follow the three nonvolatile register saves and the return address. */
struct line_frame {
    unsigned long x1, dy_times_x, wall_dx_times_y, dx_times_y;
    unsigned long offset_y, z1, second_dx;
    long saved_registers[3], return_address;
    unsigned long y2, z2, x3, y3, x4, y4;
    long *xout, *yout, *zout;
};
extern void begin_intersection(long x1, long y1, long z1, long x2);
#pragma aux begin_intersection = "push esi" "push edi" "push ebp" "sub esp,24" \
    "push eax" \
    parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx esi edi];
extern void load_y2(void);
#pragma aux load_y2 = "mov ebp,[esp+44]" modify exact [];
extern void save_y1(long value);
#pragma aux save_y1 = parm [esi] modify exact [];
extern void load_second_start(void);
#pragma aux load_second_start = "sub ebp,edx" modify exact [];
extern long second_parameter(void);
#pragma aux second_parameter = value [ecx] modify exact [];
extern long first_parameter_in_edx(void);
#pragma aux first_parameter_in_edx = value [edx] modify exact [];
extern long determinant_in_ebx(void);
#pragma aux determinant_in_ebx = value [ebx] modify exact [];
extern long divscale24(long numerator, long denominator);
#pragma aux divscale24 = "mov edx,eax" "sar edx,8" "shl eax,24" "idiv ebx" \
    parm [eax] [ebx] value [eax] modify exact [eax edx];
extern long first_segment_dx(void);
#pragma aux first_segment_dx = value [edi] modify exact [];
extern long first_segment_dy(void);
#pragma aux first_segment_dy = value [ebp] modify exact [];
extern long mulscale24(long delta, long fraction);
#pragma aux mulscale24 = "imul ebx" "shrd eax,edx,24" parm [eax] [ebx] value [eax] modify exact [eax edx];
extern long segment_base_y(void);
#pragma aux segment_base_y = value [esi] modify exact [];
extern long projected_x(long coordinate);
#pragma aux projected_x = "" parm [edx] value [edx] modify exact [];
extern long projected_y(long coordinate);
#pragma aux projected_y = "" parm [esi] value [esi] modify exact [];
extern long projected_z(long coordinate);
#pragma aux projected_z = "" parm [edx] value [edx] modify exact [];
extern long project_segment_z(long delta);
#pragma aux project_segment_z = "mov ebx,ecx" "imul ebx" "shrd eax,edx,24" \
    parm [eax] value [eax] modify exact [eax ebx edx];
extern long finish_lintersect(int hit);
#pragma aux finish_lintersect aborts parm [eax] modify exact [eax];
extern void drop_crossing_locals(void);
#pragma aux drop_crossing_locals = "add esp,28" modify exact [];
#pragma aux lintersect parm caller [eax] [edx] [ebx] [ecx] aborts modify exact [eax ebx ecx edx esi edi];

int lintersect(long x1, long y1, long z1, long x2,
               volatile struct line_frame frame)
{
    long denominator, first, fraction, offset, coordinate;
    long *destination;
    int hit;
    unsigned long first_dx, first_dy, second_dx, second_dy, offset_x, wall_numerator;

    begin_intersection(x1, y1, z1, x2);
    save_y1(from_dx());
    frame.z1 = from_bx();
    in_bx(frame.x4);
    load_y2();
    in_di(from_cx());
    in_cx(frame.y4);
    /* A = first segment, B = reversed second segment, C = start offset.
     * Cross products wrap to 32 bits before the signed interval tests. */
    first_dx = in_di(from_di() - from_ax());
    load_second_start();
    in_ax(frame.x3);
    in_dx(frame.y3);
    second_dx = in_ax(from_ax() - from_bx());
    second_dy = in_dx(from_dx() - from_cx());
    in_bx(first_dx);
    in_bx(from_bx() * second_dy);
    frame.second_dx = second_dx;
    in_ax(from_bp() * second_dx);
    in_bx(from_bx() - from_ax());

    in_ax(frame.y3);
    in_ax(from_ax() - from_si());
    in_cx(frame.x1);
    frame.offset_y = from_ax();
    in_ax(frame.x3);
    offset_x = in_ax(from_ax() - from_cx());
    first_dy = in_cx(from_bp());
    in_cx(first_dy * offset_x);
    in_ax(offset_x * second_dy);
    frame.dy_times_x = from_cx();
    in_cx(frame.offset_y);
    in_cx(from_cx() * from_di());
    frame.dx_times_y = from_cx();
    in_cx(frame.offset_y);
    in_cx(from_cx() * frame.second_dx);
    in_dx(frame.dy_times_x);
    frame.wall_dx_times_y = from_cx();
    in_cx(frame.dx_times_y);
    wall_numerator = in_cx(from_cx() - from_dx());
    in_ax(from_ax() - frame.wall_dx_times_y);
    in_cx(wall_numerator);
    denominator = determinant_in_ebx();
    /* Both fractions must fall in the half-open interval [0, 1). */
    if (denominator < 0)
        goto negative;
    if (denominator != 0)
        goto positive;
miss:
    hit = 0;
    goto done;
positive:
    first = from_ax();
    in_dx(first);
    if (first < 0 || first >= determinant_in_ebx() ||
        second_parameter() < 0)
        goto miss;
    if (second_parameter() < determinant_in_ebx())
        goto project;
    goto miss;
negative:
    first = from_ax();
    in_dx(first);
    if (first > 0 || first <= determinant_in_ebx() ||
        second_parameter() > 0 || second_parameter() <= determinant_in_ebx())
        goto miss;
project:
    /* Use the first fraction in signed 8.24 fixed point for all three axes. */
    fraction = divscale24(first_parameter_in_edx(), determinant_in_ebx());
    in_cx(fraction);
    fraction = in_bx(fraction);
    offset = mulscale24(first_segment_dx(), fraction);
    coordinate = projected_x(in_dx(frame.x1) + offset);
    *frame.xout = coordinate;
    offset = mulscale24(first_segment_dy(), fraction);
    coordinate = projected_y(segment_base_y() + offset);
    destination = frame.yout;
    in_bx(frame.z1);
    *destination = coordinate;
    offset = project_segment_z(in_ax(frame.z2) - from_bx());
    coordinate = projected_z(in_dx(frame.z1) + offset);
    *frame.zout = coordinate;
    hit = 1;
done:
    drop_crossing_locals();
    return finish_lintersect(hit);
}
