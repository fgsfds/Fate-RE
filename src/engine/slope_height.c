/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
extern short sector_wallptr[], wall_point2[];
extern long wall_x[], wall_y[];
extern short ceiling_flags[], ceiling_heinum[];
extern long ceiling_z[];
extern short floor_flags[], floor_heinum[];
extern long floor_z[];
#include "slpsqrt.h"

extern void slope_frame(int sector, long x, long y);
#pragma aux slope_frame = \
    "push ecx" "push esi" "push edi" "push ebp" "sub esp,4" "push edx" "push ebx" \
    "cwde" "mov ebp,eax" "shl ebp,2" "add ebp,eax" "shl ebp,3" \
    parm [eax] [edx] [ebx] modify exact [eax];

/* The shared frame keeps the byte offset of the 40-byte sector in EBP. */
extern unsigned long sector_offset(void);
#pragma aux sector_offset = value [ebp] modify exact [];
extern short slope_flags(short);
#pragma aux slope_flags = parm [ax] value [ax] modify exact [];
extern long slope_bit(long);
#pragma aux slope_bit = parm [eax] value [eax] modify exact [];
#define SHORT_AT(field, offset) (*(const short *)((const unsigned char *)(field) + (offset)))
#define LONG_AT(field, offset) (*(const long *)((const unsigned char *)(field) + (offset)))

/* Empty register bindings keep values live across the shared frame and wide arithmetic. */
extern unsigned long slope_esi(unsigned long);
#pragma aux slope_esi = parm [esi] value [esi] modify exact [];
extern unsigned long slope_eax(unsigned long);
#pragma aux slope_eax = parm [eax] value [eax] modify exact [];
extern unsigned long first_wall_offset(void);
#pragma aux first_wall_offset = value [esi] modify exact [];
extern unsigned long second_wall_offset(void);
#pragma aux second_wall_offset = value [eax] modify exact [];
extern unsigned long slope_edx(unsigned long);
#pragma aux slope_edx = parm [edx] value [edx] modify exact [];
extern unsigned long slope_edi(unsigned long);
#pragma aux slope_edi = parm [edi] value [edi] modify exact [];
extern void save_wall_dx(unsigned long);
#pragma aux save_wall_dx = "mov [esp+8],edi" parm [edi] modify exact [];

extern unsigned long wall_scratch(void);
#pragma aux wall_scratch = "mov eax,[esp+8]" value [eax] modify exact [eax];
extern unsigned long slope_ebx(unsigned long);
#pragma aux slope_ebx = parm [ebx] value [ebx] modify exact [];

/* Preserve the original 32-bit wraparound and keep dy in EDI for projection. */
#define MEASURE_WALL(length) do { \
    unsigned long origin, endpoint, dx, dy, squared_x; \
    slope_esi((unsigned long)SHORT_AT(sector_wallptr, sector_offset()) << 5); \
    slope_eax((unsigned long)SHORT_AT(wall_point2, first_wall_offset()) << 5); \
    origin = slope_edx(LONG_AT(wall_x, first_wall_offset())); \
    endpoint = slope_edi(LONG_AT(wall_x, second_wall_offset())); \
    save_wall_dx(endpoint - origin); \
    endpoint = slope_edi(LONG_AT(wall_y, second_wall_offset())); \
    dx = wall_scratch(); \
    squared_x = slope_eax(dx * dx); \
    origin = slope_ebx(LONG_AT(wall_y, first_wall_offset())); \
    dy = slope_edi(endpoint - origin); \
    WALL_LENGTH(squared_x + dy * dy, dy, length); \
} while (0)

/* Preserve the sign branch and BSR behavior for zero-length walls. */
extern signed char square_width(unsigned long square, unsigned long dy);
#pragma aux square_width = "test eax,eax" "jns sqrt" "neg eax" "sqrt: bsr ecx,eax" \
    parm [eax] [edi] value [cl] modify exact [eax ecx];
#define WALL_LENGTH(square, dy, length) do { \
    unsigned long root; \
    LOOKUP_ROOT(square_width(square, dy), root); \
    (length) = slope_eax((long)root >> 10); \
} while (0)

/* The sector coefficient is normalized by the measured wall length in 15 fractional bits. */
extern short slope_heinum(short);
#pragma aux slope_heinum = parm [dx] value [dx] modify exact [];
extern long divide_coefficient(unsigned long low, long high, long length);
#pragma aux divide_coefficient = "idiv ebx" parm [eax] [edx] [ebx] value [eax] modify exact [eax edx];
#define NORMALIZE(heinum, length, coefficient) do { \
    long value = slope_eax((long)(heinum)); \
    long high = slope_edx(value >> 17); \
    (coefficient) = divide_coefficient((unsigned long)value << 15, high, length); \
} while (0)

extern unsigned long wall_y_register(void);
#pragma aux wall_y_register = value [edi] modify exact [];
extern unsigned long wall_dx(void);
#pragma aux wall_dx = "mov edx,[esp+8]" value [edx] modify exact [edx];
extern unsigned long slope_y(void);
#pragma aux slope_y = "mov ebx,[esp]" value [ebx] modify exact [ebx];
extern void save_scaled_dx(unsigned long);
#pragma aux save_scaled_dx = "mov [esp+8],edx" parm [edx] modify exact [];
extern unsigned long slope_x(void);
#pragma aux slope_x = "mov edx,[esp+4]" value [edx] modify exact [edx];
extern unsigned long slope_ecx(unsigned long);
#pragma aux slope_ecx = parm [ecx] value [ecx] modify exact [];

/* The wide dot product needs both halves of each signed product. */
extern long slope_dot(unsigned long ny, unsigned long py, unsigned long nx, unsigned long px);
#pragma aux slope_dot = \
    "imul ebx" "xchg esi,eax" "mov ebx,edx" "imul edi" "add eax,esi" "adc edx,ebx" \
    "shrd eax,edx,23" parm [eax] [ebx] [esi] [edi] value [eax] modify exact [eax ebx edx esi];

/* Project the location relative to the wall onto its signed normal. */
#define PROJECT_WALL(coefficient, dy, offset) do { \
    unsigned long nx, ny, px, py, x0, y0; \
    slope_edi((dy) * (coefficient)); \
    ny = slope_edx(wall_dx() * (unsigned long)(coefficient)); \
    py = slope_y(); \
    save_scaled_dx(ny); \
    x0 = slope_eax(LONG_AT(wall_x, first_wall_offset())); \
    px = slope_x(); \
    y0 = slope_ecx(LONG_AT(wall_y, first_wall_offset())); \
    px = slope_edx(px - x0); \
    nx = slope_eax(wall_y_register()); \
    py = slope_ebx(py - y0); \
    nx = slope_eax(0UL - nx); \
    px = slope_edi(px); \
    nx = slope_esi(nx); \
    (offset) = slope_dot(wall_scratch(), py, nx, px); \
} while (0)

extern long finish_slope_height(long height);
#pragma aux finish_slope_height aborts parm [eax] modify exact [eax];
extern long getceilzofslope(int, long, long);
#pragma aux getceilzofslope parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx esi edi];

long getceilzofslope(int sector, long x, long y)
{
    long length, coefficient;
    short flags, heinum;
    unsigned long offset;

    slope_frame(sector, x, y);
    flags = slope_flags(SHORT_AT(ceiling_flags, sector_offset()));
    if (slope_bit(slope_flags(flags & 2)))
        goto measure;
flat:
    return finish_slope_height(LONG_AT(ceiling_z, sector_offset()));
measure:
    MEASURE_WALL(length);
    if (length == 0)
        goto flat;
    heinum = slope_heinum(SHORT_AT(ceiling_heinum, sector_offset()));
    length = slope_ebx(length);
    NORMALIZE(heinum, length, coefficient);
    PROJECT_WALL(coefficient, wall_y_register(), offset);
    return finish_slope_height((long)(offset + LONG_AT(ceiling_z, sector_offset())));
}

extern long getflorzofslope(int, long, long);
#pragma aux getflorzofslope parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx esi edi];

long getflorzofslope(int sector, long x, long y)
{
    long length, coefficient;
    short flags, heinum;
    unsigned long offset;

    slope_frame(sector, x, y);
    flags = slope_flags(SHORT_AT(floor_flags, sector_offset()));
    if (slope_bit(slope_flags(flags & 2)))
        goto measure;
flat:
    return finish_slope_height(LONG_AT(floor_z, sector_offset()));
measure:
    MEASURE_WALL(length);
    if (length == 0)
        goto flat;
    heinum = slope_heinum(SHORT_AT(floor_heinum, sector_offset()));
    length = slope_ebx(length);
    NORMALIZE(heinum, length, coefficient);
    PROJECT_WALL(coefficient, wall_y_register(), offset);
    return finish_slope_height((long)(offset + LONG_AT(floor_z, sector_offset())));
}
