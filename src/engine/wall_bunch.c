// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Draw a bunch of visible walls, the adjoining ceiling and floor, and sky.
 * See docs/BUILD-SOURCE-REFERENCES.md for source and version notes. */

#pragma pack(1)
typedef struct
{
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat;
    short ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    char floorpal, floorxpanning, floorypanning;
    char visibility, filler;
    short lotag, hitag, extra;
} sectortype;

typedef struct
{
    long x, y;
    short point2, nextwall, nextsector, cstat;
    short picnum, overpicnum;
    signed char shade;
    char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} walltype;
#pragma pack()

#define MAXTILES 4096
#define MAXYSAVES 51200
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))

extern walltype wall[];
extern sectortype sector[];
extern short bunchfirst[], bunchlast[], scan_sector[], thewall[], p2[];
extern short maskwall[], maskwallcnt, room_columns_left;
extern short smost[], smoststart[], room_mask_count;
extern long smostwall[], smostwallcnt;
extern char smostwalltype[], gotsector[], pow2char[];
extern long sky_values[], sky_columns[], swall[], lwall[], xb1[], xb2[];
extern short room_upper_clip[], room_lower_clip[], uwall[], dwall[], uplc[], dplc[];
extern short sintable[], tilesizy[], globalshiftval, globalpicnum;
extern short pskyoff[], pskybits_fate, column_angles[], globalang;
extern short searchit, searchsector, searchstat, searchwall;
extern char parallaxtype, picsiz[];
extern long pow2long[], picanm[], picking_x, searchy;
extern long globalvisibility, parallax_visibility, globalhoriz, globalposz;
extern long globalorientation, globalpal, globalshade, globalypanning, globalxpanning;
extern long globalyscale, globalzd, globvis, parallaxyoffs, parallaxyscale;
extern long ydimen, xdimscale, sky_angle_scale, halfxdimen;

extern long wallmost(short *, long, long, char);
extern void grouscan(long, long, short, char);
extern void ceilscan(long, long, short);
extern void florscan(long, long, short);
extern long animateoffs(long, long);
extern void wallscan(long, long, short *, short *, long *, long *);
extern void prepwall(long, walltype *);
extern void scansector(short);

extern void clearbuf(long, long, long);
#pragma aux clearbuf = "rep stosd" parm [edi][ecx][eax] modify exact [edi ecx];

extern void copybufbyte(long, long, long);
#pragma aux copybufbyte = \
    "test cl,1" "jz skipbyte" "movsb" \
    "skipbyte: shr ecx,2" "jnc skipword" "movsw" \
    "skipword: rep movsd" \
    parm [esi][edi][ecx] modify exact [esi edi ecx];

extern long mulscale4(long, long);
#pragma aux mulscale4 = \
    "imul ebx" \
    "shrd eax, edx, 4" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale14(short, long);
#pragma aux mulscale14 = \
    "imul ebx" \
    "shrd eax, edx, 14" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale16(long, long);
#pragma aux mulscale16 = \
    "imul ebx" \
    "shrd eax, edx, 16" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale23(long, long);
#pragma aux mulscale23 = \
    "imul ebx" \
    "shrd eax, edx, 23" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

/* Watcom shares the register restore in the page routine. Both the
 * no-columns exit and the normal end first release our own 92-byte frame. */
extern void finish_page(void);
#pragma aux finish_page aborts modify exact [];
extern void release_drawalls(void);
#pragma aux release_drawalls = "add esp,92" modify exact [];

/* The hidden-portal rollback writes this external twice, once before
 * restoring the mask count and once after recording the opaque wall.
 * A volatile view of the same Watcom symbol preserves both stores
 * without forcing volatile reads in the other wall paths. */
extern volatile long rollback_wall_count;
#pragma aux rollback_wall_count "_smostwallcnt";

void drawalls(long bunch)
{
    walltype *wal;
    char cstat2, cstat1;
    long x, y;
    char redtouchflag;
    char andwstat1, andwstat2;
    long x1, x2;
    sectortype *sec, *nextsec;
    long z, wallnum, sectnum, nextsectnum, globalhorizbak;
    long i, j, k, m, n, l;
    long startsmostwallcnt, startsmostcnt, gotswall;

    z = bunchfirst[bunch];
    sectnum = scan_sector[z]; sec = &sector[sectnum];
    cstat1 = sec->ceilingstat;
    cstat2 = sec->floorstat;

    andwstat1 = 0xff; andwstat2 = 0xff;
    for (;z>=0;z=p2[z])  //uplc/dplc calculation
    {
        andwstat1 &= wallmost(uplc,z,sectnum,(char)0);
        andwstat2 &= wallmost(dplc,z,sectnum,(char)1);
    }

    /* Keep the byte and word mask comparisons at register width. */
    if ((long)(andwstat1 & 3) != 3)     //draw ceilings
    {
        if ((long)(cstat1 & 3) == 2)
        {
            grouscan(xb1[bunchfirst[bunch]],xb2[bunchlast[bunch]],(short)sectnum,0);
        }
        else if ((long)(cstat1 & 1) == 0)
        {
            ceilscan(xb1[bunchfirst[bunch]],xb2[bunchlast[bunch]],(short)sectnum);
        }
        else
        {
            globalhorizbak = globalhoriz;
            if (parallaxyscale != 65536)
                globalhoriz = mulscale16(globalhoriz-(ydimen>>1),parallaxyscale)+(ydimen>>1);
            globalpal = sec->ceilingpal;
            globalorientation = 0L;
            globalpicnum = sec->ceilingpicnum;
            if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
            globalshade = sec->ceilingshade;
            globvis = parallax_visibility;
            if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
            globalxpanning = sec->ceilingxpanning;
            globalypanning = sec->ceilingypanning;
            if ((picanm[globalpicnum]&192) != 0)
                globalpicnum += animateoffs(globalpicnum,(short)sectnum);
            globalshiftval = (picsiz[globalpicnum]>>4);
            if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
            globalshiftval = 32-globalshiftval;
            globalzd = (((tilesizy[globalpicnum]>>1)+parallaxyoffs)<<globalshiftval)+(globalypanning<<24);
            globalyscale = (8<<(globalshiftval-19));
            if (globalorientation&256) globalyscale = -globalyscale, globalzd = -globalzd;

            k = 11 - (picsiz[globalpicnum]&15) - pskybits_fate;

            x = -1;

            for (z=bunchfirst[bunch];z>=0;z=p2[z])
            {
                wallnum = thewall[z]; nextsectnum = wall[wallnum].nextsector;

                if ((nextsectnum == -1) ||
                    ((long)(sector[nextsectnum].ceilingstat & 1) == 0) || ((long)(wall[wallnum].cstat & 32) > 0))
                {
                    if (x == -1) x = xb1[z];

                    if (parallaxtype == 0)
                    {
                        /* Watcom drops this assignment but uses it when allocating locals. */
                        n = sky_angle_scale;
                        for (j=xb1[z];j<=xb2[z];j++)
                            sky_columns[j] = (((mulscale23(j-halfxdimen,sky_angle_scale)+globalang)&2047)>>k);
                    }
                    else
                    {
                        for (j=xb1[z];j<=xb2[z];j++)
                            sky_columns[j] = (((column_angles[j]+globalang)&2047)>>k);
                    }
                    if ((long)parallaxtype == 2)
                    {
                        n = xdimscale;
                        for (j=xb1[z];j<=xb2[z];j++)
                            sky_values[j] = mulscale14(sintable[((long)column_angles[j]+512)&2047],xdimscale);
                    }
                    else
                        clearbuf((long)(&sky_values[xb1[z]]),xb2[z]-xb1[z]+1,xdimscale);
                }
                else if (x >= 0)
                {
                    l = globalpicnum; m = (picsiz[globalpicnum]&15);
                    globalpicnum = l+pskyoff[sky_columns[x]>>m];

                    if (((sky_columns[x]^sky_columns[xb1[z]-1])>>m) == 0)
                    {
                        wallscan(x,xb1[z]-1,room_upper_clip,uplc,sky_values,sky_columns);
                    }
                    else
                    {
                        j = x;
                        while (x < xb1[z])
                        {
                            n = l+pskyoff[sky_columns[x]>>m];
                            if (n != globalpicnum)
                            {
                                wallscan(j,x-1,room_upper_clip,uplc,sky_values,sky_columns);
                                j = x;
                                globalpicnum = n;
                            }
                            x++;
                        }
                        if (j < x)
                            wallscan(j,x-1,room_upper_clip,uplc,sky_values,sky_columns);
                    }

                    globalpicnum = l;
                    x = -1;
                }
            }

            if (x >= 0)
            {
                l = globalpicnum; m = (picsiz[globalpicnum]&15);
                globalpicnum = l+pskyoff[sky_columns[x]>>m];

                if (((sky_columns[x]^sky_columns[xb2[bunchlast[bunch]]])>>m) == 0)
                {
                    wallscan(x,xb2[bunchlast[bunch]],room_upper_clip,uplc,sky_values,sky_columns);
                }
                else
                {
                    j = x;
                    while (x <= xb2[bunchlast[bunch]])
                    {
                        n = l+pskyoff[sky_columns[x]>>m];
                        if (n != globalpicnum)
                        {
                            wallscan(j,x-1,room_upper_clip,uplc,sky_values,sky_columns);
                            j = x;
                            globalpicnum = n;
                        }
                        x++;
                    }
                    if (j <= x)
                        wallscan(j,x,room_upper_clip,uplc,sky_values,sky_columns);
                }

                globalpicnum = l;
            }
            globalhoriz = globalhorizbak;
        }
    }
    if ((long)(andwstat2 & 12) != 12)   //draw floors
    {
        if ((long)(cstat2 & 3) == 2)
        {
            grouscan(xb1[bunchfirst[bunch]],xb2[bunchlast[bunch]],(short)sectnum,1);
        }
        else if ((long)(cstat2 & 1) == 0)
        {
            florscan(xb1[bunchfirst[bunch]],xb2[bunchlast[bunch]],(short)sectnum);
        }
        else
        {
            globalhorizbak = globalhoriz;
            if (parallaxyscale != 65536)
                globalhoriz = mulscale16(globalhoriz-(ydimen>>1),parallaxyscale)+(ydimen>>1);
            globalpal = sec->floorpal;
            globalorientation = 0L;
            globalpicnum = sec->floorpicnum;
            if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
            globalshade = sec->floorshade;
            globvis = parallax_visibility;
            if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
            globalxpanning = sec->floorxpanning;
            globalypanning = sec->floorypanning;
            if ((picanm[globalpicnum]&192) != 0)
                globalpicnum += animateoffs(globalpicnum,(short)sectnum);
            globalshiftval = (picsiz[globalpicnum]>>4);
            if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
            globalshiftval = 32-globalshiftval;
            globalzd = (((tilesizy[globalpicnum]>>1)+parallaxyoffs)<<globalshiftval)+(globalypanning<<24);
            globalyscale = (8<<(globalshiftval-19));
            if (globalorientation&256) globalyscale = -globalyscale, globalzd = -globalzd;

            k = 11 - (picsiz[globalpicnum]&15) - pskybits_fate;

            x = -1;

            for (z=bunchfirst[bunch];z>=0;z=p2[z])
            {
                wallnum = thewall[z]; nextsectnum = wall[wallnum].nextsector;

                if ((nextsectnum == -1) ||
                    ((long)(sector[nextsectnum].floorstat & 1) == 0) || ((long)(wall[wallnum].cstat & 32) > 0))
                {
                    if (x == -1) x = xb1[z];

                    if (parallaxtype == 0)
                    {
                        /* Watcom drops this assignment but uses it when allocating locals. */
                        n = sky_angle_scale;
                        for (j=xb1[z];j<=xb2[z];j++)
                            sky_columns[j] = (((mulscale23(j-halfxdimen,sky_angle_scale)+globalang)&2047)>>k);
                    }
                    else
                    {
                        for (j=xb1[z];j<=xb2[z];j++)
                            sky_columns[j] = ((((long)column_angles[j]+globalang)&2047)>>k);
                    }
                    if ((long)parallaxtype == 2)
                    {
                        n = xdimscale;
                        for (j=xb1[z];j<=xb2[z];j++)
                            sky_values[j] = mulscale14(sintable[((long)column_angles[j]+512)&2047],xdimscale);
                    }
                    else
                        clearbuf((long)(&sky_values[xb1[z]]),xb2[z]-xb1[z]+1,xdimscale);
                }
                else if (x >= 0)
                {
                    l = globalpicnum; m = (picsiz[globalpicnum]&15);
                    globalpicnum = l+pskyoff[sky_columns[x]>>m];

                    if (((sky_columns[x]^sky_columns[xb1[z]-1])>>m) == 0)
                    {
                        wallscan(x,xb1[z]-1,dplc,room_lower_clip,sky_values,sky_columns);
                    }
                    else
                    {
                        j = x;
                        while (x < xb1[z])
                        {
                            n = l+pskyoff[sky_columns[x]>>m];
                            if (n != globalpicnum)
                            {
                                wallscan(j,x-1,dplc,room_lower_clip,sky_values,sky_columns);
                                j = x;
                                globalpicnum = n;
                            }
                            x++;
                        }
                        if (j < x)
                            wallscan(j,x-1,dplc,room_lower_clip,sky_values,sky_columns);
                    }

                    globalpicnum = l;
                    x = -1;
                }
            }

            if (x >= 0)
            {
                l = globalpicnum; m = (picsiz[globalpicnum]&15);
                globalpicnum = l+pskyoff[sky_columns[x]>>m];

                if (((sky_columns[x]^sky_columns[xb2[bunchlast[bunch]]])>>m) == 0)
                {
                    wallscan(x,xb2[bunchlast[bunch]],dplc,room_lower_clip,sky_values,sky_columns);
                }
                else
                {
                    j = x;
                    while (x <= xb2[bunchlast[bunch]])
                    {
                        n = l+pskyoff[sky_columns[x]>>m];
                        if (n != globalpicnum)
                        {
                            wallscan(j,x-1,dplc,room_lower_clip,sky_values,sky_columns);
                            j = x;
                            globalpicnum = n;
                        }
                        x++;
                    }
                    if (j <= x)
                        wallscan(j,x,dplc,room_lower_clip,sky_values,sky_columns);
                }

                globalpicnum = l;
            }
            globalhoriz = globalhorizbak;
        }
    }

    /* Draw the visible portion of each solid wall or portal. */
    for (z=bunchfirst[bunch];z>=0;z=p2[z])
    {
        x1 = xb1[z]; x2 = xb2[z];
        if (room_upper_clip[x2] >= room_lower_clip[x2])
        {
            for (x=x1;x<x2;x++)
                if (room_upper_clip[x] < room_lower_clip[x]) break;
            if (x >= x2)
            {
                continue;
            }
        }

        wallnum = thewall[z]; wal = &wall[wallnum];
        nextsectnum = wal->nextsector;
        /* A solid wall has sector -1. Form the DOS address as an integer
         * and dereference it only on the portal path. */
        nextsec = (sectortype *)((unsigned long)sector + nextsectnum*sizeof(sectortype));

        gotswall = 0;

        startsmostwallcnt = smostwallcnt;
        startsmostcnt = room_mask_count;

        if (((long)searchit == 2) && (picking_x >= x1) && (picking_x <= x2))
        {
            if (searchy <= uplc[picking_x]) //ceiling
            {
                searchsector = sectnum; searchwall = wallnum;
                searchstat = 1; searchit = 1;
            }
            else if (searchy >= dplc[picking_x]) //floor
            {
                searchsector = sectnum; searchwall = wallnum;
                searchstat = 2; searchit = 1;
            }
            else if (nextsectnum < 0)
            {
                searchsector = sectnum; searchwall = wallnum;
                searchstat = 0; searchit = 1;
            }
        }

        if (nextsectnum < 0)
        {
            globalorientation = (long)wal->cstat;
            globalpicnum = wal->picnum;
            if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
            globalxpanning = (long)wal->xpanning;
            globalypanning = (long)wal->ypanning;
            if ((picanm[globalpicnum]&192) != 0)
                globalpicnum += animateoffs(globalpicnum,(short)wallnum+16384);
            globalshade = (long)wal->shade;
            globvis = globalvisibility;
            if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
            globalpal = (long)wal->pal;
            globalshiftval = (picsiz[globalpicnum]>>4);
            if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
            globalshiftval = 32-globalshiftval;
            globalyscale = (wal->yrepeat<<(globalshiftval-19));
            if ((globalorientation&4) == 0)
                globalzd = (((globalposz-sec->ceilingz)*globalyscale)<<8);
            else
                globalzd = (((globalposz-sec->floorz)*globalyscale)<<8);
            globalzd += (globalypanning<<24);
            if (globalorientation&256) globalyscale = -globalyscale, globalzd = -globalzd;
            if (gotswall == 0) prepwall(z,wal);

            wallscan(x1,x2,uplc,dplc,swall,lwall);

            for (x=x1;x<=x2;x++)
                if (room_upper_clip[x] <= room_lower_clip[x])
                {
                    room_upper_clip[x] = 1;
                    room_lower_clip[x] = 0;
                    room_columns_left--;
                }
            smostwall[smostwallcnt] = z;
            smostwalltype[smostwallcnt] = 0;
            smostwallcnt++;
        }
        else
        {
            if (nextsec->ceilingz == nextsec->floorz)
            {
                if (((nextsec->ceilingstat|nextsec->floorstat)&2) != 0)
                    redtouchflag = (nextsec->ceilingheinum==nextsec->floorheinum);
                else
                    redtouchflag = 1;
                if (redtouchflag)
                {
                    smostwall[smostwallcnt] = z;
                    smostwalltype[smostwallcnt] = 0;
                    smostwallcnt++;
                }
            }
            else
                redtouchflag = 0;
            if ((long)(wal->cstat & 16) != 0) maskwall[maskwallcnt++] = z;

            if (((long)(cstat1 & 1) == 0) || ((long)(nextsec->ceilingstat & 1) == 0))
            {
                if (nextsec->ceilingz <= sec->ceilingz && ((cstat1|nextsec->ceilingstat)&2) == 0)
                {
                    for (x=x1;x<=x2;x++)
                        if (room_upper_clip[x] <= room_lower_clip[x])
                            if (uplc[x] > room_upper_clip[x])
                            {
                                room_upper_clip[x] = uplc[x];
                                if (room_upper_clip[x] > room_lower_clip[x]) room_columns_left--;
                            }

                    if ((nextsec->ceilingz < sec->ceilingz) && (redtouchflag == 0))
                    {
                        i = x2-x1+1;
                        if (room_mask_count+i < MAXYSAVES)
                        {
                            smoststart[smostwallcnt] = room_mask_count;
                            smostwall[smostwallcnt] = z;
                            smostwalltype[smostwallcnt] = 1;   //1 for room_upper_clip
                            smostwallcnt++;
                            copybufbyte((long)&room_upper_clip[x1],(long)&smost[room_mask_count],i*sizeof(smost[0]));
                            room_mask_count += i;
                        }
                    }
                }
                else
                {
                    wallmost(dwall,z,nextsectnum,(char)0);
                        for (i=x1;i<=x2;i++) if (dwall[i] > dplc[i]) dwall[i] = dplc[i];

                    if (((long)searchit == 2) && (picking_x >= x1) && (picking_x <= x2))
                        if (searchy <= dwall[picking_x]) //wall
                        {
                            searchsector = sectnum; searchwall = wallnum;
                            searchstat = 0; searchit = 1;
                        }

                    globalorientation = (long)wal->cstat;
                    globalpicnum = wal->picnum;
                    if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
                    globalxpanning = (long)wal->xpanning;
                    globalypanning = (long)wal->ypanning;
                    globalshiftval = (picsiz[globalpicnum]>>4);
                    if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
                    globalshiftval = 32-globalshiftval;
                    if (picanm[globalpicnum]&192) globalpicnum += animateoffs(globalpicnum,(short)wallnum+16384);
                    globalshade = (long)wal->shade;
                    globvis = globalvisibility;
                    if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
                    globalpal = (long)wal->pal;
                    globalyscale = (wal->yrepeat<<(globalshiftval-19));
                    if ((globalorientation&4) == 0)
                        globalzd = (((globalposz-nextsec->ceilingz)*globalyscale)<<8);
                    else
                        globalzd = (((globalposz-sec->ceilingz)*globalyscale)<<8);
                    globalzd += (globalypanning<<24);
                    if (globalorientation&256) globalyscale = -globalyscale, globalzd = -globalzd;

                    if (gotswall == 0) { gotswall = 1; prepwall(z,wal); }

                    wallscan(x1,x2,uplc,dwall,swall,lwall);

                    for (x=x1;x<=x2;x++)
                        if (room_upper_clip[x] <= room_lower_clip[x])
                        {
                            i = max(uplc[x],dwall[x]);
                            if (i > room_upper_clip[x])
                            {
                                room_upper_clip[x] = i;
                                if (room_upper_clip[x] > room_lower_clip[x]) room_columns_left--;
                            }
                        }

                    if (((globalposz < nextsec->ceilingz) && (redtouchflag == 0)) ||
                        ((cstat1|nextsec->ceilingstat)&2) != 0)
                    {
                        i = x2-x1+1;
                        if (room_mask_count+i < MAXYSAVES)
                        {
                            smoststart[smostwallcnt] = room_mask_count;
                            smostwall[smostwallcnt] = z;
                            smostwalltype[smostwallcnt] = 1;   //1 for room_upper_clip
                            smostwallcnt++;
                            copybufbyte((long)&room_upper_clip[x1],(long)&smost[room_mask_count],i*sizeof(smost[0]));
                            room_mask_count += i;
                        }
                    }
                }
            }
            if (((long)(cstat2 & 1) == 0) || ((long)(nextsec->floorstat & 1) == 0))
            {
                if (nextsec->floorz >= sec->floorz && ((cstat2|nextsec->floorstat)&2) == 0)
                {
                    for (x=x1;x<=x2;x++)
                        if (room_upper_clip[x] <= room_lower_clip[x])
                            if (dplc[x] < room_lower_clip[x])
                            {
                                room_lower_clip[x] = dplc[x];
                                if (room_upper_clip[x] > room_lower_clip[x]) room_columns_left--;
                            }

                    if ((nextsec->floorz > sec->floorz) && (redtouchflag == 0))
                    {
                        i = x2-x1+1;
                        if (room_mask_count+i < MAXYSAVES)
                        {
                            smoststart[smostwallcnt] = room_mask_count;
                            smostwall[smostwallcnt] = z;
                            smostwalltype[smostwallcnt] = 2;   //2 for room_lower_clip
                            smostwallcnt++;
                            copybufbyte((long)&room_lower_clip[x1],(long)&smost[room_mask_count],i*sizeof(smost[0]));
                            room_mask_count += i;
                        }
                    }
                }
                else
                {
                    wallmost(uwall,z,nextsectnum,(char)1);
                        for (i=x1;i<=x2;i++) if (uwall[i] < uplc[i]) uwall[i] = uplc[i];

                    if (((long)searchit == 2) && (picking_x >= x1) && (picking_x <= x2))
                        if (searchy >= uwall[picking_x]) //wall
                        {
                            searchsector = sectnum; searchwall = wallnum;
                            if ((long)(wal->cstat & 2) > 0) searchwall = wal->nextwall;
                            searchstat = 0; searchit = 1;
                        }

                    if ((long)(wal->cstat & 2) > 0)
                    {
                        wallnum = wal->nextwall; wal = &wall[wallnum];
                        globalorientation = (long)wal->cstat;
                        globalpicnum = wal->picnum;
                        if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
                        globalxpanning = (long)wal->xpanning;
                        globalypanning = (long)wal->ypanning;
                        if (picanm[globalpicnum]&192) globalpicnum += animateoffs(globalpicnum,(short)wallnum+16384);
                        globalshade = (long)wal->shade;
                        globalpal = (long)wal->pal;
                        wallnum = thewall[z]; wal = &wall[wallnum];
                    }
                    else
                    {
                        globalorientation = (long)wal->cstat;
                        globalpicnum = wal->picnum;
                        if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
                        globalxpanning = (long)wal->xpanning;
                        globalypanning = (long)wal->ypanning;
                        if (picanm[globalpicnum]&192) globalpicnum += animateoffs(globalpicnum,(short)wallnum+16384);
                        globalshade = (long)wal->shade;
                        globalpal = (long)wal->pal;
                    }
                    globvis = globalvisibility;
                    if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
                    globalshiftval = (picsiz[globalpicnum]>>4);
                    if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
                    globalshiftval = 32-globalshiftval;
                    globalyscale = (wal->yrepeat<<(globalshiftval-19));
                    if ((globalorientation&4) == 0)
                        globalzd = (((globalposz-nextsec->floorz)*globalyscale)<<8);
                    else
                        globalzd = (((globalposz-sec->ceilingz)*globalyscale)<<8);
                    globalzd += (globalypanning<<24);
                    if (globalorientation&256) globalyscale = -globalyscale, globalzd = -globalzd;

                    if (gotswall == 0) { gotswall = 1; prepwall(z,wal); }

                    wallscan(x1,x2,uwall,dplc,swall,lwall);

                    for (x=x1;x<=x2;x++)
                        if (room_upper_clip[x] <= room_lower_clip[x])
                        {
                            i = min(dplc[x],uwall[x]);
                            if (i < room_lower_clip[x])
                            {
                                room_lower_clip[x] = i;
                                if (room_upper_clip[x] > room_lower_clip[x]) room_columns_left--;
                            }
                        }

                    if (((globalposz > nextsec->floorz) && (redtouchflag == 0)) ||
                        ((cstat2|nextsec->floorstat)&2) != 0)
                    {
                        i = x2-x1+1;
                        if (room_mask_count+i < MAXYSAVES)
                        {
                            smoststart[smostwallcnt] = room_mask_count;
                            smostwall[smostwallcnt] = z;
                            smostwalltype[smostwallcnt] = 2;   //2 for room_lower_clip
                            smostwallcnt++;
                            copybufbyte((long)&room_lower_clip[x1],(long)&smost[room_mask_count],i*sizeof(smost[0]));
                            room_mask_count += i;
                        }
                    }
                }
            }
            if ((long)(wal->cstat & 32) > 0)   //1-way wall
            {
                globalorientation = (long)wal->cstat;
                globalpicnum = wal->overpicnum;
                if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
                globalxpanning = (long)wal->xpanning;
                globalypanning = (long)wal->ypanning;
                if ((picanm[globalpicnum]&192) != 0)
                    globalpicnum += animateoffs(globalpicnum,(short)wallnum+16384);
                globalshade = (long)wal->shade;
                globvis = globalvisibility;
                if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
                globalpal = (long)wal->pal;
                globalshiftval = (picsiz[globalpicnum]>>4);
                if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
                globalshiftval = 32-globalshiftval;
                globalyscale = (wal->yrepeat<<(globalshiftval-19));
                if ((globalorientation&4) == 0)
                    globalzd = (((globalposz-nextsec->ceilingz)*globalyscale)<<8);
                else
                    globalzd = (((globalposz-sec->ceilingz)*globalyscale)<<8);
                globalzd += (globalypanning<<24);
                if (globalorientation&256) globalyscale = -globalyscale, globalzd = -globalzd;

                if (gotswall == 0) prepwall(z,wal);

                wallscan(x1,x2,uplc,dplc,swall,lwall);

                for (x=x1;x<=x2;x++)
                    if (room_upper_clip[x] <= room_lower_clip[x])
                    {
                        room_upper_clip[x] = 1;
                        room_lower_clip[x] = 0;
                        room_columns_left--;
                    }
                smostwall[smostwallcnt] = z;
                smostwalltype[smostwallcnt] = 0;
                smostwallcnt++;

                if (((long)searchit == 2) && (picking_x >= x1) && (picking_x <= x2))
                {
                    searchsector = sectnum; searchwall = wallnum;
                    searchstat = 4; searchit = 1;
                }
            }
        }

            if (room_columns_left < 0) goto done;
            /* The original probes the preceding bitmap byte for -1
             * before rejecting a non-portal. Preserve that read. */
            if ((*(char *)((unsigned long)gotsector + (nextsectnum>>3))&pow2char[nextsectnum&7]) == 0)
                if ((nextsectnum >= 0) && ((long)(wal->cstat & 32) == 0))
            {
                if (room_upper_clip[x2] < room_lower_clip[x2])
                    scansector(nextsectnum);
                else
                {
                    for (x=x1;x<x2;x++)
                        if (room_upper_clip[x] < room_lower_clip[x])
                            { scansector(nextsectnum); break; }

                    /* Discard the newly saved clip spans for a hidden sector. */
                    if (x == x2)
                    {
                        rollback_wall_count = startsmostwallcnt;
                        room_mask_count = startsmostcnt;
                        smostwall[startsmostwallcnt] = z;
                        smostwalltype[startsmostwallcnt] = 0;
                        rollback_wall_count = startsmostwallcnt + 1;
                    }
                }
            }
    }
done:
    release_drawalls();
    finish_page();
}
