/* Project movement along a collision line and reject opposing directions.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long hit_y, hit_x, goal_y, goal_x, result;
    volatile short *sector;
    volatile long *z, *y;
    long original_y_vector, original_x_vector;
    long hit_line, traces_left;
    unsigned char before_vectors[16];
    long x_vector, y_vector, wall_distance, ceiling_distance, floor_distance;
    unsigned char wall_mask;
} ClipMoveFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern const volatile Dword clipx1[], clipx2[], clipy1[], clipy2[];
extern const volatile short clip_trace_hits[], clipobjectval[];

void sign_extend_clip_line(void)
{
    eax(from_ax());
}

#pragma aux clip_line_x_end value [ebp];
Dword clip_line_x_end(void)
{
    return clipx2[from_eax()];
}

void clip_line_endpoints(void)
{
    edx(clipx1[from_eax()]);
    ecx(clipy2[from_eax()]);
    ebx(clipy1[from_eax()]);
}

#pragma aux clip_line_x_delta value [ebp];
Dword clip_line_x_delta(void)
{
    return from_ebp() - from_edx();
}

int clip_line_length_squared(void)
{
    ecx(from_ecx() - from_ebx());
    ebx(from_ebp());
    ebx(from_ebx() * from_ebp());
    eax(from_ecx());
    eax(from_eax() * from_ecx());
    ebx(from_ebx() + from_eax());
    return (long)from_ebx() > 0;
}

void dot_clip_target_displacement(void)
{
    volatile ClipMoveFrame frame;
    Dword x, y, hit;
    x = eax(frame.goal_x);
    hit = esi(frame.hit_x);
    x = eax(x - hit);
    esi(x);
    esi(from_esi() * from_ebp());
    hit = edx(frame.hit_y);
    y = eax(frame.goal_y);
    y = eax(y - hit);
    eax(y * from_ecx());
    eax(from_eax() + from_esi());
}

void prepare_clip_projection_dividend(void)
{
    edx(from_eax());
    edx((long)from_edx() >> 12);
    eax(from_eax() << 20);
}

void setup_clip_x_projection(void)
{
    ebx(from_eax());
    eax(from_ebp());
}

void update_clip_x_projection(void)
{
    volatile ClipMoveFrame frame;
    edx(frame.hit_x);
    edx(from_edx() + from_eax());
    eax(from_ecx());
    frame.goal_x = from_edx();
}

void update_clip_y_projection(void)
{
    volatile ClipMoveFrame frame;
    edx(frame.hit_y);
    edx(from_edx() + from_eax());
    frame.goal_y = from_edx();
}

void clip_movement_direction(void)
{
    volatile ClipMoveFrame frame;
    volatile short *remaining = (volatile short *)&frame.traces_left;
    esi((Dword)frame.original_x_vector);
    esi((long)from_esi() >> 6);
    esi(from_esi() * from_ebp());
    eax((Dword)frame.original_y_vector);
    eax((long)from_eax() >> 6);
    eax(from_eax() * from_ecx());
    edx(*remaining);
    edx(from_edx() + 1);
    esi(from_esi() + from_eax());
}

#pragma aux prior_clip_y_start value [ebp];
Dword prior_clip_y_start(void)
{
    return clipy1[from_eax()];
}

void prior_clip_direction_prefix(void)
{
    volatile ClipMoveFrame frame;
    eax(clip_trace_hits[from_edx()]);
    ebx(clipx2[from_eax()]);
    ebx(from_ebx() - clipx1[from_eax()]);
    ecx((Dword)frame.original_x_vector);
    ecx((long)from_ecx() >> 6);
    ebx(from_ebx() * from_ecx());
}

int prior_clip_direction_conflicts(void)
{
    volatile ClipMoveFrame frame;
    ecx(clipy2[from_eax()]);
    eax((Dword)frame.original_y_vector);
    ecx(from_ecx() - from_ebp());
    eax((long)from_eax() >> 6);
    eax(from_eax() * from_ecx());
    ebx(from_ebx() + from_eax());
    ebx(from_ebx() ^ from_esi());
    return (long)from_ebx() < 0;
}
