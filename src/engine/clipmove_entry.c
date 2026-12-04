/* Build the collision lines for a fixed-point movement and begin tracing them.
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

extern void getcliplines(long x, long y, long z, long goal_x, long goal_y,
                         long sector, long wall_distance, long ceiling_distance,
                         long floor_distance, unsigned long wall_mask);
#pragma aux getcliplines parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

extern long raytrace(long x, long y, volatile long *hit_x, volatile long *hit_y);
#pragma aux raytrace parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];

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

int save_clipmove_arguments(void)
{
    volatile ClipMoveFrame frame;
    esi(frame.y_vector);
    edi(from_eax());
    frame.y = (volatile long *)from_edx();
    frame.z = (volatile long *)from_ebx();
    frame.sector = (volatile short *)from_ecx();
    return eax(eax(frame.x_vector) | from_esi()) != 0;
}

void clipmove_goal(void)
{
    volatile ClipMoveFrame frame;
    Dword x, y, coordinate;
    volatile long *position;
    edx(0);
    x = eax(frame.x_vector);
    frame.result = from_edx();
    frame.original_x_vector = x;
    x = eax((long)x >> 14);
    coordinate = edx(*(volatile long *)from_edi());
    frame.goal_x = edx(coordinate + x);
    y = eax(from_esi());
    position = (volatile long *)edx((Dword)frame.y);
    y = eax((long)y >> 14);
    coordinate = edx(*position);
    edx(coordinate + y);
}

void clipmove_prepare_lines(void)
{
    volatile ClipMoveFrame frame;
    frame.goal_y = from_edx();
    getcliplines(*(volatile long *)from_edi(), *frame.y, *frame.z,
                 frame.goal_x, frame.goal_y, *frame.sector, frame.wall_distance,
                 frame.ceiling_distance, frame.floor_distance, frame.wall_mask);
}

void clipmove_init_trace(void)
{
    volatile ClipMoveFrame frame;
    edx(3);
    frame.original_y_vector = from_esi();
    frame.traces_left = from_edx();
}

int clipmove_trace_step(void)
{
    volatile ClipMoveFrame frame;
    volatile long *position_y, *hit_y, *hit_x;
    Dword goal;
    goal = eax(frame.goal_x);
    position_y = (volatile long *)edx((Dword)frame.y);
    frame.hit_x = goal;
    goal = eax(frame.goal_y);
    hit_y = (volatile long *)ecx((Dword)&frame.hit_y);
    frame.hit_y = goal;
    hit_x = (volatile long *)ebx((Dword)&frame.hit_x);
    frame.hit_line = raytrace(*(volatile long *)from_edi(), *position_y, hit_x, hit_y);
    return from_ax() < 0;
}
