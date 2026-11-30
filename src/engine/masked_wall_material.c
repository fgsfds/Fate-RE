// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// See BUILDLIC.TXT for license information.
/* Historical material setup. Link only matching stores and tests. The
 * original animation call still reads the scan index from EBP. */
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
#pragma aux masked_wall_material parm [edi] [esi];

void masked_wall_material(const Wall *wall, long scan)
{
    orientation = wall->cstat;
    picnum = wall->overpicnum;
    if ((unsigned long)picnum >= 4096)
        picnum = 0;
    xpanning = wall->xpanning;
    ypanning = wall->ypanning;
    if (picanm[picnum] & 192)
        picnum += animateoffs(picnum, scan_wall[scan] + 16384);
    shade = wall->shade;
    pal = wall->pal;
}
