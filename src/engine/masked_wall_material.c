// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// See BUILDLIC.TXT for license information.
/* Historical material setup. Link only the checked phases. The original
 * animation uses EBP, so the private scan parameter is excluded. */
#pragma pack(1)
typedef struct {
    char prefix[12];
    short nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    char suffix[6];
} Wall;
#pragma pack()

extern long orientation, xpanning, ypanning, shade, pal;
extern short picnum;
extern long picanm[];
extern short scan_wall[];
extern long animateoffs(short, short);
extern short invalid_wall_tile(short);
#pragma aux invalid_wall_tile = "" parm [si] value [si] modify exact [];
#pragma aux masked_wall_guard_context parm [edi] [ecx];

void masked_wall_guard_context(const Wall *wall, long scan)
{
    orientation = wall->cstat;
    picnum = wall->overpicnum;
    if ((long)picnum & ~4095L)
        picnum = invalid_wall_tile(0);
    xpanning = wall->xpanning;
    ypanning = wall->ypanning;
    if (picanm[picnum] & 192)
        picnum += animateoffs(picnum, scan_wall[scan] + 16384);
    shade = wall->shade;
    pal = wall->pal;
}
