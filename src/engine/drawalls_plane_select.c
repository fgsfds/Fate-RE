/* Select the wall bunch's ceiling and floor renderers.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_flags[12];
    unsigned char ceiling_flags[2], floor_flags[2];
    unsigned char trailing[24];
} BunchSector;

typedef struct {
    long bunch;
    unsigned char before_sector_id[0x18];
    union { long index; short number; } sector_id;
    unsigned char before_sector[4];
    const volatile BunchSector *sector;
    unsigned char before_scan[0x18];
    long scan;
    unsigned char before_floor_mask[4];
    unsigned char floor_mask, before_floor_flags[3], floor_flags;
    unsigned char before_ceiling_mask[7];
    unsigned char ceiling_mask, before_ceiling_flags[3], ceiling_flags, trailing[3];
} BunchFrame;

extern const volatile short bunchfirst[], bunchlast[];
extern const volatile long xb1[], xb2[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern Dword from_eax(void), from_edx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

extern unsigned char in_al(unsigned char), in_dl(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
extern void bunch_frame(volatile BunchFrame *);
#pragma aux bunch_frame = "" parm [edi] modify exact [];


#define CHOOSE_BUNCH_PLANE(name, flags) \
int name(void) \
{ \
    volatile BunchFrame frame; \
    unsigned char kind; \
    Dword index; \
    bunch_frame(&frame); \
    kind = in_al(frame.flags); \
    edx(0); \
    kind = in_al(kind & 3); \
    in_dl(kind); \
    index = eax(frame.bunch); \
    eax(index * 2); \
    return from_edx() == 2; \
}

CHOOSE_BUNCH_PLANE(choose_bunch_ceiling_kind, ceiling_flags)
CHOOSE_BUNCH_PLANE(choose_bunch_floor_kind, floor_flags)

#define BUNCH_PLANE_PARALLAX(name, flags) \
Dword name(void) \
{ \
    volatile BunchFrame frame; \
    unsigned char kind; \
    bunch_frame(&frame); \
    kind = in_dl(frame.flags); \
    in_dl(kind & 1); \
    return from_edx() & 255; \
}

#pragma aux bunch_ceiling_is_parallax value [edx];
#pragma aux bunch_floor_is_parallax value [edx];
BUNCH_PLANE_PARALLAX(bunch_ceiling_is_parallax, ceiling_flags)
BUNCH_PLANE_PARALLAX(bunch_floor_is_parallax, floor_flags)

void read_bunch_sector_number(void)
{
    volatile BunchFrame frame;
    bunch_frame(&frame);
    ebx(frame.sector_id.number);
}

extern Dword from_ebx(void), from_ecx(void);
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];

void read_bunch_last_scan(void)
{
    Dword index = from_eax();
    edx(*(const volatile short *)((const volatile unsigned char *)bunchlast + index));
}

void read_bunch_first_scan(void)
{
    Dword index = from_eax();
    eax(*(const volatile short *)((const volatile unsigned char *)bunchfirst + index));
}

void read_bunch_horizontal_bounds(void)
{
    edx(xb2[from_edx()]);
    eax(xb1[from_eax()]);
}

#pragma aux choose_bunch_ceiling_direction value [ecx];
long choose_bunch_ceiling_direction(void)
{
    return 0;
}

#pragma aux choose_bunch_floor_direction value [ecx];
long choose_bunch_floor_direction(void)
{
    return 1;
}

extern void grouscan(long, long, long, long);
#pragma aux grouscan parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx esi edi];
extern void ceilscan(long, long, long);
#pragma aux ceilscan parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx esi edi];
extern void florscan(long, long, long);
#pragma aux florscan parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx esi edi];

void draw_bunch_slope(void)
{
    grouscan(from_eax(), from_edx(), from_ebx(), from_ecx());
}

void draw_bunch_flat_ceiling(void)
{
    ceilscan(from_eax(), from_edx(), from_ebx());
}

void draw_bunch_flat_floor(void)
{
    florscan(from_eax(), from_edx(), from_ebx());
}

int bunch_floor_is_clipped(void)
{
    volatile BunchFrame frame;
    Dword mask;
    bunch_frame(&frame);
    in_al(frame.floor_mask);
    in_al((unsigned char)from_eax() & 12);
    mask = eax(from_eax() & 255);
    return mask == 12;
}
