/* Gate parallax wall spans and compute the sky-angle columns.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_shift[8];
    unsigned char horizontal_shift;
    unsigned char before_neighbor[0x17];
    long neighbor;
    unsigned char before_wall[4];
    long wall;
    unsigned char before_scan[0x14];
    long scan;
} SkyScanFrame;

extern const volatile short scan_wall[], wall_nextsector[], wall_cstat[];
extern const volatile short sky_ceiling_flags[], sky_floor_flags[];
extern const volatile long left_bound[], right_bound[], viewport_center, sky_angle_scale;
extern const volatile unsigned char parallax_type;
extern const volatile short view_angle, per_column_angles[];
extern volatile long sky_columns[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), edi(Dword), esi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_edi(void), from_esi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
extern unsigned char al(unsigned char), ah(unsigned char), cl(unsigned char), read_al(void), read_cl(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux read_al = "" value [al] modify exact [];
#pragma aux read_cl = "" value [cl] modify exact [];
extern short ax(short), read_ax(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux read_ax = "" value [ax] modify exact [];
extern void sky_frame(volatile SkyScanFrame *);
#pragma aux sky_frame = "" parm [eax] modify exact [];

int load_sky_neighbor(void)
{
    volatile SkyScanFrame frame;
    Dword wall, wall_bytes, neighbor;
    sky_frame(&frame);
    wall = eax(scan_wall[from_ebx()]);
    wall_bytes = ebx(wall);
    wall_bytes = ebx(wall_bytes * 32);
    frame.wall = wall;
    neighbor = eax(*(const volatile short *)((const volatile unsigned char *)wall_nextsector + wall_bytes));
    frame.neighbor = neighbor;
    return neighbor != (Dword)-1;
}

#define TEST_NEIGHBOR(name, flags) \
int name(void) \
{ \
    Dword sector = from_eax(); \
    Dword reference = ecx(sector); \
    sector = eax(sector * 4); \
    sector = eax(sector + reference); \
    ax(*(const volatile short *)((const volatile unsigned char *)flags + sector * 8)); \
    ah(0); \
    al(read_al() & 1); \
    return eax(read_ax()) != 0; \
}

TEST_NEIGHBOR(is_ceiling_neighbor_parallax, sky_ceiling_flags)
TEST_NEIGHBOR(is_floor_neighbor_parallax, sky_floor_flags)

int is_sky_wall_one_way(void)
{
    Dword wall_bytes = from_ebx();
    ax(*(const volatile short *)((const volatile unsigned char *)wall_cstat + wall_bytes));
    ah(0);
    al(read_al() & 32);
    return (long)eax(read_ax()) > 0;
}

void record_sky_left_bound(void)
{
    volatile SkyScanFrame frame;
    sky_frame(&frame);
    if (from_esi() == (Dword)-1) {
        Dword scan = esi(frame.scan);
        esi(left_bound[scan]);
    }
}

#define TEST_PARALLAX_TYPE(name, pin) \
int name(void) \
{ \
    volatile SkyScanFrame frame; \
    Dword scan; \
    unsigned char type; \
    sky_frame(&frame); \
    scan = edi(frame.scan); \
    type = pin(parallax_type); \
    edi(scan * 4); \
    return type != 0; \
}

TEST_PARALLAX_TYPE(ceiling_uses_angle_table, al)
TEST_PARALLAX_TYPE(floor_uses_angle_table, cl)

void begin_sky_angle_projection(void)
{
    Dword span = from_edi();
    edi(*(const volatile long *)((const volatile unsigned char *)left_bound + span));
}

void begin_sky_angle_table(void)
{
    volatile SkyScanFrame frame;
    Dword span = from_edi();
    sky_frame(&frame);
    cl(frame.horizontal_shift);
    edi(*(const volatile long *)((const volatile unsigned char *)left_bound + span));
}

extern long project_sky_angle(long, long);
#pragma aux project_sky_angle parm [eax] [ebx] value [eax] modify exact [eax edx];

void calculate_projected_angle(void)
{
    volatile SkyScanFrame frame;
    Dword center, column, scale, projected, angle;
    sky_frame(&frame);
    center = ecx(viewport_center);
    column = eax(from_edi());
    scale = ebx(sky_angle_scale);
    projected = project_sky_angle(column - center, scale);
    angle = edx(view_angle);
    angle = edx(angle + projected);
    cl(frame.horizontal_shift);
    angle = edx(angle & 2047u);
    column = edi(from_edi() + 1);
    angle = edx((long)angle >> (read_cl() & 31));
    sky_columns[column - 1] = angle;
}

#define READ_TABLE_ANGLE(name, view, offset) \
void name(void) \
{ \
    Dword column = from_edi(); \
    Dword angle = view(view_angle); \
    Dword delta = offset(per_column_angles[column]); \
    angle = edx((angle + delta) & 2047u); \
    column = edi(column + 1); \
    angle = edx((long)angle >> (read_cl() & 31)); \
    sky_columns[column - 1] = angle; \
}
READ_TABLE_ANGLE(calculate_ceiling_table_angle, eax, edx)
READ_TABLE_ANGLE(calculate_floor_table_angle, edx, eax)

#define TEST_ANGLE_RANGE(name, pin) \
int name(void) \
{ \
    volatile SkyScanFrame frame; \
    Dword scan, column = from_edi(); \
    sky_frame(&frame); \
    scan = pin(frame.scan); \
    return (long)column <= right_bound[scan]; \
}
TEST_ANGLE_RANGE(test_eax_sky_angle_range, eax)
TEST_ANGLE_RANGE(test_edx_sky_angle_range, edx)
