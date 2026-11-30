/* Select sky tiles for a gap before the next drawable wall span.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_picture[4];
    long next_picture;
    unsigned char before_width[0x2c];
    union { Dword bits; unsigned char low; } width;
    long base_picture;
    unsigned char before_scan[4];
    long scan;
} SkyGapFrame;

extern volatile short picture;
extern const volatile short pskyoff[];
extern const volatile long sky_columns[], left_bound[];

extern Dword eax(Dword), ebx(Dword), edx(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char cl(unsigned char), read_cl(void);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux read_cl = "" value [cl] modify exact [];
extern short bx(short);
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
extern void sky_gap_frame(volatile SkyGapFrame *);
#pragma aux sky_gap_frame = "" parm [eax] modify exact [];

#define FIND_GAP_BOUND(name, pin_scan) \
void name(void) \
{ \
    volatile SkyGapFrame frame; \
    Dword scan; \
    sky_gap_frame(&frame); \
    scan = pin_scan(frame.scan); \
    edi(left_bound[scan]); \
}
FIND_GAP_BOUND(read_ceiling_gap_bound, edi)
FIND_GAP_BOUND(read_floor_gap_bound, eax)

#pragma aux read_ceiling_gap_last_angle parm [edi] value [ebp];
long read_ceiling_gap_last_angle(Dword left)
{
    return sky_columns[left - 1];
}

#define TEST_GAP_TILE(name, edge_angle) \
int name(void) \
{ \
    Dword column_offset = from_edx(); \
    Dword angle = eax(*(const volatile long *)((const volatile unsigned char *)sky_columns + column_offset)); \
    angle = eax(angle ^ (edge_angle)); \
    angle = eax((long)angle >> (read_cl() & 31)); \
    picture = bx(from_ebx()); \
    return angle != 0; \
}
TEST_GAP_TILE(gap_end_angle_ceiling, from_ebp())
TEST_GAP_TILE(gap_end_angle_floor, sky_columns[from_edi() - 1])

int sky_gap_has_column(void)
{
    volatile SkyGapFrame frame;
    Dword scan, column = from_esi();
    sky_gap_frame(&frame);
    scan = eax(frame.scan);
    edx(column - 1);
    return (long)column < left_bound[scan];
}

#pragma aux read_floor_gap_tile_index value [ebp];
long read_floor_gap_tile_index(void)
{
    return sky_columns[from_esi()] >> (read_cl() & 31);
}

#define SELECT_GAP_TILE(name, angle) \
int name(void) \
{ \
    volatile SkyGapFrame frame; \
    Dword next, previous; \
    sky_gap_frame(&frame); \
    next = ebx(frame.base_picture); \
    next = ebx(next + eax(pskyoff[angle])); \
    previous = eax(picture); \
    frame.next_picture = next; \
    return previous == next; \
}
SELECT_GAP_TILE(select_ceiling_gap_tile, from_eax())
SELECT_GAP_TILE(select_floor_gap_tile, from_ebp())

void set_gap_end_column(void)
{
    edx(from_edi() - 1);
}
