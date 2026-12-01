/* Reconnect clipped polygon loops by shortening the boundary links. */
typedef unsigned long Dword;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
extern short ax(short), from_ax(void), from_dx(void);
extern unsigned char al(unsigned char), dl(unsigned char), from_al(void);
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
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

/* Watcom builds one copy per edge. Each uses the original register and stack
 * assignments while sharing the same loop-stitching operations.
 */
#if STITCH_EDGE == 0
#define STITCH_SUFFIX _left
#define first_pair_offset 0x2c
#define second_pair_offset 0x48
#define next_offset 0x14
#define distance_difference 0x10
#define output_offset 0xc
#elif STITCH_EDGE == 1
#define STITCH_SUFFIX _top
#define first_pair_offset 0x38
#define second_pair_offset 0x3c
#define next_offset 0x14
#define distance_difference 0x10
#define output_offset 0xc
#elif STITCH_EDGE == 2
#define STITCH_SUFFIX _right
#define first_pair_offset 0x44
#define second_pair_offset 0x34
#define next_offset 0x14
#define distance_difference 0x10
#define output_offset 0xc
#elif STITCH_EDGE == 3
#define STITCH_SUFFIX _bottom
#define first_pair_offset 0x40
#define second_pair_offset 0x30
#define next_offset 0x10
#define distance_difference 0x14
#define output_offset 0x54
#else
#error Unsupported polygon edge
#endif

#if STITCH_EDGE == 0 || STITCH_EDGE == 2
#define STITCH_X rx2
#define STITCH_Y ry2
#define STITCH_LINKS clipped_polygon_successor
#else
#define STITCH_X rx1
#define STITCH_Y ry1
#define STITCH_LINKS polygon_successor
#endif

#if STITCH_EDGE == 2
#define write_first ecx
#define read_first from_ecx
#define write_second edx
#define read_second from_edx
#else
#define write_first edx
#define read_first from_edx
#define write_second ecx
#define read_second from_ecx
#endif

#define cached_link 0x08
#define input_offset 0x54
#define STITCH_SLOT(field) frame.words[(field) / sizeof(Dword)]
#define STITCH_JOIN_RAW(name, suffix) name##suffix
#define STITCH_JOIN(name, suffix) STITCH_JOIN_RAW(name, suffix)
#define STITCH_FN(name) STITCH_JOIN(name, STITCH_SUFFIX)

typedef struct {
    Dword words[0x58 / sizeof(Dword)];
} ClipPolygonFrame;

extern volatile Dword STITCH_X[], STITCH_Y[], STITCH_LINKS[];
extern volatile unsigned short p2[];

#if STITCH_EDGE == 0
#pragma aux clip_stitch_load_end_x_left value [ebp];
#pragma aux clip_stitch_x_distance_left value [ebp];
#pragma aux clip_stitch_read_other_link_left value [ebp];
#pragma aux clip_stitch_crossed_x_magnitude_left value [ebp];
#pragma aux clip_stitch_first_crossed_cost_left value [ebp];
#elif STITCH_EDGE == 1
#pragma aux clip_stitch_load_end_x_top value [ebp];
#pragma aux clip_stitch_x_distance_top value [ebp];
#pragma aux clip_stitch_read_other_link_top value [ebp];
#pragma aux clip_stitch_crossed_x_magnitude_top value [ebp];
#pragma aux clip_stitch_first_crossed_cost_top value [ebp];
#elif STITCH_EDGE == 2
#pragma aux clip_stitch_load_end_x_right value [ebp];
#pragma aux clip_stitch_x_distance_right value [ebp];
#pragma aux clip_stitch_read_other_link_right value [ebp];
#pragma aux clip_stitch_crossed_x_magnitude_right value [ebp];
#pragma aux clip_stitch_first_crossed_cost_right value [ebp];
#elif STITCH_EDGE == 3
#pragma aux clip_stitch_load_end_x_bottom value [ebp];
#pragma aux clip_stitch_x_distance_bottom value [ebp];
#pragma aux clip_stitch_read_other_link_bottom value [ebp];
#pragma aux clip_stitch_crossed_x_magnitude_bottom value [ebp];
#pragma aux clip_stitch_first_crossed_cost_bottom value [ebp];
#endif

void STITCH_FN(clip_stitch_start_inner_loop)(void)
{
    edi(0);
}

void STITCH_FN(clip_stitch_load_pair)(void)
{
    volatile ClipPolygonFrame frame;
    Dword a = eax(from_ebx() + from_ebx());
    Dword b = write_second(from_edi() + from_edi());
    STITCH_SLOT(first_pair_offset) = a;
    STITCH_SLOT(second_pair_offset) = b;
    write_first(*(const volatile short *)((const volatile char *)p2 + a));
    write_second(*(const volatile short *)((const volatile char *)p2 + b));
    eax(STITCH_LINKS[read_first()]);
    esi(STITCH_LINKS[read_second()]);
    eax(from_eax() << 2);
    STITCH_SLOT(cached_link) = from_esi();
    STITCH_SLOT(next_offset) = from_eax();
    esi(STITCH_X[read_first()]);
}

Dword STITCH_FN(clip_stitch_load_end_x)(void)
{
    return *(const volatile Dword *)((const volatile char *)STITCH_X + from_eax());
}

int STITCH_FN(clip_stitch_x_distance_is_negative)(void)
{
    eax(from_esi());
    eax(from_eax() - from_ebp());
    return (long)from_eax() < 0;
}

void STITCH_FN(clip_stitch_absolute_difference)(void)
{
    eax(0u - from_eax());
}

Dword STITCH_FN(clip_stitch_x_distance)(void)
{
    return from_eax();
}

int STITCH_FN(clip_stitch_y_distance_is_negative)(void)
{
    volatile ClipPolygonFrame frame;
    Dword offset = eax(STITCH_SLOT(next_offset));
    esi(STITCH_Y[read_first()]);
    esi(from_esi() - *(const volatile Dword *)((const volatile char *)STITCH_Y + offset));
    eax(from_esi());
    return (long)from_eax() < 0;
}

void STITCH_FN(clip_stitch_sum_differences)(void)
{
    esi(from_eax() + from_ebp());
}

Dword STITCH_FN(clip_stitch_read_other_link)(void)
{
    volatile ClipPolygonFrame frame;
    return STITCH_SLOT(cached_link);
}

void STITCH_FN(clip_stitch_other_x)(void)
{
    eax(STITCH_X[read_second()]);
}

int STITCH_FN(clip_stitch_other_x_difference)(void)
{
    volatile ClipPolygonFrame frame;
    STITCH_SLOT(input_offset) = from_eax();
    eax(STITCH_X[from_ebp()]);
    STITCH_SLOT(input_offset) -= from_eax();
    eax(STITCH_SLOT(input_offset));
    return (long)from_eax() < 0;
}

int STITCH_FN(clip_stitch_other_y_difference)(void)
{
    volatile ClipPolygonFrame frame;
    STITCH_SLOT(distance_difference) = from_eax();
    STITCH_SLOT(input_offset) = eax(STITCH_Y[read_second()]);
    eax(STITCH_Y[from_ebp()]);
    STITCH_SLOT(input_offset) -= from_eax();
    eax(STITCH_SLOT(input_offset));
    return (long)from_eax() < 0;
}

int STITCH_FN(clip_stitch_first_crossed_x)(void)
{
    volatile ClipPolygonFrame frame;
    Dword y = from_eax();
    STITCH_SLOT(output_offset) = y;
    eax(STITCH_SLOT(distance_difference));
    eax(from_eax() + STITCH_SLOT(output_offset));
    esi(from_esi() + from_eax());
    STITCH_SLOT(input_offset) = eax(STITCH_X[read_first()]);
    eax(STITCH_X[from_ebp()]);
    STITCH_SLOT(input_offset) -= from_eax();
    eax(STITCH_SLOT(input_offset));
    return (long)from_eax() < 0;
}

int STITCH_FN(clip_stitch_first_crossed_y)(void)
{
    volatile ClipPolygonFrame frame;
    STITCH_SLOT(output_offset) = from_eax();
    write_first(STITCH_Y[read_first()]);
    eax(STITCH_Y[from_ebp()]);
    write_first(read_first() - from_eax());
    eax(read_first());
    return (long)from_eax() < 0;
}

Dword STITCH_FN(clip_stitch_crossed_x_magnitude)(void)
{
    volatile ClipPolygonFrame frame;
    return STITCH_SLOT(output_offset);
}

Dword STITCH_FN(clip_stitch_first_crossed_cost)(void)
{
    return from_ebp() + from_eax();
}

int STITCH_FN(clip_stitch_second_crossed_x)(void)
{
    volatile ClipPolygonFrame frame;
    Dword offset;
    STITCH_SLOT(input_offset) = eax(STITCH_X[read_second()]);
    offset = eax(STITCH_SLOT(next_offset));
    write_first(STITCH_SLOT(input_offset));
    eax(*(const volatile Dword *)((const volatile char *)STITCH_X + offset));
    write_first(read_first() - from_eax());
    eax(read_first());
    return (long)from_eax() < 0;
}

int STITCH_FN(clip_stitch_second_crossed_y)(void)
{
    volatile ClipPolygonFrame frame;
    Dword offset;
    write_first(from_eax());
    STITCH_SLOT(input_offset) = eax(STITCH_Y[read_second()]);
    offset = eax(STITCH_SLOT(next_offset));
    write_second(STITCH_SLOT(input_offset));
    eax(*(const volatile Dword *)((const volatile char *)STITCH_Y + offset));
    write_second(read_second() - from_eax());
    eax(read_second());
    return (long)from_eax() < 0;
}

void STITCH_FN(clip_stitch_sum_second_crossed_cost)(void)
{
    eax(from_eax() + read_first());
}

int STITCH_FN(clip_stitch_swap_would_shorten_links)(void)
{
    return (long)from_ebp() < (long)from_esi();
}

void STITCH_FN(clip_stitch_swap_links)(void)
{
    volatile ClipPolygonFrame frame;
    Dword b = write_second(STITCH_SLOT(second_pair_offset));
    Dword a = write_first(STITCH_SLOT(first_pair_offset));
    b = write_second(*(const volatile short *)((const volatile char *)p2 + b));
    a = write_first(*(const volatile short *)((const volatile char *)p2 + a));
    eax(STITCH_LINKS[b]);
    esi(STITCH_LINKS[a]);
    STITCH_LINKS[a] = from_eax();
    STITCH_LINKS[b] = from_esi();
}

void STITCH_FN(clip_stitch_advance_inner_loop)(void)
{
    edi(from_edi() + 1);
}

int STITCH_FN(clip_stitch_inner_loop_has_pair)(void)
{
    return (long)from_edi() < (long)from_ebx();
}

void STITCH_FN(clip_stitch_advance_outer_loop)(void)
{
    ebx(from_ebx() + 1);
}
