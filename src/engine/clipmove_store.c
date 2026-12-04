/* Commit the collision point and test the clipped-sector list.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    long value;
    struct {
        short low, high;
    } words;
} ClipTraceWord;
typedef struct {
    long hit_y, hit_x, goal_y, goal_x, result;
    volatile short *sector;
    volatile long *z, *y;
    long original_y_vector, original_x_vector;
    ClipTraceWord hit_line, traces_left;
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


extern const volatile short clipobjectval[], clipmove_sector_list[], clipmove_sector_count, numsectors;
extern volatile short clip_trace_hits[];
extern void keepaway(volatile long *x, volatile long *y, long line);
#pragma aux keepaway parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern long inside(long x, long y, long sector);
#pragma aux inside parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern short from_bx(void), from_dx(void), ax(short);
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];

void keep_clip_goal_away_from_line(void)
{
    volatile ClipMoveFrame frame;
    long index = (long)ecx(frame.hit_line.words.low);
    edx((Dword)&frame.goal_y);
    eax((Dword)&frame.goal_x);
    keepaway((volatile long *)from_eax(), (volatile long *)from_edx(), index);
}

void load_clip_goal_deltas(void)
{
    volatile ClipMoveFrame frame;
    eax(frame.goal_x);
    ebx(frame.hit_x);
    esi(frame.goal_y);
    eax(from_eax() - from_ebx());
}

#pragma aux load_clip_hit_y value [ebp];
Dword load_clip_hit_y(void)
{
    volatile ClipMoveFrame frame;
    return frame.hit_y;
}

int extend_clip_goal_deltas(void)
{
    volatile ClipMoveFrame frame;
    eax(from_eax() << 14);
    esi(from_esi() - from_ebp());
    frame.x_vector=from_eax();
    eax(frame.traces_left.words.low);
    esi(from_esi() << 14);
    return (long)from_eax() == 3;
}

void save_first_clip_hit(void)
{
    volatile ClipMoveFrame frame;
    frame.result=eax(clipobjectval[from_ecx()]);
}

void record_clip_trace(void)
{
    volatile ClipMoveFrame frame;
    eax(frame.traces_left.words.low);
    edx(frame.hit_line.value);
    clip_trace_hits[from_eax()]=from_dx();
}

int update_clip_position(void)
{
    volatile ClipMoveFrame frame;
    eax(frame.hit_x);
    *(volatile long *)from_edi()=from_eax();
    edx((Dword)frame.y);
    eax(frame.hit_y);
    ebx(frame.traces_left.value);
    *(volatile long *)from_edx()=from_eax();
    eax(frame.x_vector);
    ebx(from_ebx() - 1);
    eax(from_eax() | from_esi());
    frame.traces_left.value = from_ebx();
    return from_eax() != 0;
}

int clip_trace_has_line(void)
{
    volatile ClipMoveFrame frame;
    return frame.hit_line.words.low >= 0;
}

int clip_trace_has_budget(void)
{
    return from_bx() > 0;
}

void start_clip_sector_lookup(void)
{
    ecx(0);
}

int clip_list_sector_contains_position(void)
{
    volatile ClipMoveFrame frame;
    esi(from_ecx() * 2);
    edx((Dword)frame.y);
    eax(*(volatile long *)from_edi());
    ebx(*(const volatile short *)((const volatile char *)clipmove_sector_list + from_esi()));
    return inside(from_eax(), *(volatile long *)from_edx(), from_ebx()) == 1;
}

void save_clip_list_sector(void)
{
    volatile ClipMoveFrame frame;
    edx((Dword)frame.sector);
    ax(*(const volatile short *)((const volatile char *)clipmove_sector_list + from_esi()));
    *(volatile short *)from_edx()=from_ax();
}

void advance_clip_list_sector(void)
{
    ecx(from_ecx() + 1);
}

int clip_list_has_more_sectors(void)
{
    eax(clipmove_sector_count);
    return (long)from_ecx() < (long)from_eax();
}

void initialize_clip_sector_fallback(void)
{
    volatile ClipMoveFrame frame;
    eax((Dword)frame.sector);
    *(volatile short *)from_eax()=-1;
    ecx(numsectors);
    esi(0x7fffffff);
}
