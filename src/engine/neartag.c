// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Tagged object search. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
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

typedef struct
{
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    char pal, clipdist, filler;
    unsigned char xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum;
    short ang, owner, xvel, yvel, zvel;
    short lotag, hitag, extra;
} spritetype;

extern sectortype sector[];
extern walltype wall[];
extern spritetype sprite[];
extern short clipsectorlist[], headspritesect[], nextspritesect[];
extern short tilesizx[], tilesizy[], sintable[];
extern long picanm[];

extern int lintersect(long, long, long, long, long, long, long, long, long, long,
                      long *, long *, long *);

extern long klabs(long);
#pragma aux klabs = "test eax,eax" "jns pos" "neg eax" "pos:" parm nomemory [eax];

extern long scale(long, long, long);
#pragma aux scale = "imul ebx" "idiv ecx" \
    parm nomemory [eax] [ebx] [ecx] modify exact [eax edx];

/* Keep the sine factors signed words so the compiler widens them at the
 * helper boundary. Ranges, coordinate differences and distances are longs. */
extern long mulscale14(short, long);
#pragma aux mulscale14 = "imul ebx" "shrd eax,edx,14" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long dmulscale14(long, short, long, short);
#pragma aux dmulscale14 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,14" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

int neartag(long xs, long ys, long zs, short sectnum, short ange,
            short *neartagsector, short *neartagwall, short *neartagsprite,
            long *neartaghitdist, long neartagrange, unsigned char tagsearch)
{
    walltype *wal, *wal2;
    spritetype *spr;
    long i, z, zz, xe, ye, ze, x1, y1, z1, x2, y2, intx, inty, intz;
    long topt, topu, bot, dist, offx, offy, vx, vy, vz;
    short tempshortcnt, tempshortnum, dasector, startwall, endwall;
    short nextsector, good;

    *neartagsector = -1;
    *neartagwall = -1;
    *neartagsprite = -1;
    *neartaghitdist = 0;

    if (sectnum < 0) return 0;
    if ((tagsearch < 1) || (tagsearch > 3)) return 0;

    vx = mulscale14(sintable[(ange + 2560) & 2047], neartagrange); xe = xs+vx;
    vy = mulscale14(sintable[(ange + 2048) & 2047], neartagrange); ye = ys+vy;
    vz = 0; ze = 0;

    clipsectorlist[0] = sectnum;
    tempshortcnt = 0; tempshortnum = 1;

    /* Follow intersected portals once. Each tagged hit shortens the ray. */
    do
    {
        dasector = clipsectorlist[tempshortcnt];

        startwall = sector[dasector].wallptr;
        endwall = startwall + sector[dasector].wallnum - 1;
        for (z = startwall, wal = &wall[startwall]; z <= endwall; z++, wal++)
        {
            wal2 = &wall[wal->point2];
            x1 = wal->x; y1 = wal->y; x2 = wal2->x; y2 = wal2->y;

            nextsector = wal->nextsector;

            good = 0;
            if (nextsector >= 0)
            {
                if ((tagsearch & 1) && sector[nextsector].lotag) good |= 1;
                if ((tagsearch & 2) && sector[nextsector].hitag) good |= 1;
            }
            if ((tagsearch & 1) && wal->lotag) good |= 2;
            if ((tagsearch & 2) && wal->hitag) good |= 2;

            if ((good == 0) && (nextsector < 0)) continue;
            if ((x1-xs)*(y2-ys) < (x2-xs)*(y1-ys)) continue;

            if (lintersect(xs, ys, zs, xe, ye, ze, x1, y1, x2, y2,
                           &intx, &inty, &intz) == 1)
            {
                if (good != 0)
                {
                    if (good & 1) *neartagsector = nextsector;
                    if (good & 2) *neartagwall = z;
                    *neartaghitdist = dmulscale14(
                        intx - xs, sintable[(ange + 2560) & 2047],
                        inty - ys, sintable[(ange + 2048) & 2047]);
                    xe = intx; ye = inty; ze = intz;
                }
                if (nextsector >= 0)
                {
                    for (zz = tempshortnum - 1; zz >= 0; zz--)
                        if (clipsectorlist[zz] == nextsector) break;
                    if (zz < 0) clipsectorlist[tempshortnum++] = nextsector;
                }
            }
        }

        for (z = headspritesect[dasector]; z >= 0; z = nextspritesect[z])
        {
            spr = &sprite[z];

            good = 0;
            if ((tagsearch & 1) && spr->lotag) good |= 1;
            if ((tagsearch & 2) && spr->hitag) good |= 1;
            if (good != 0)
            {
                x1 = spr->x; y1 = spr->y; z1 = spr->z;

                topt = vx*(x1-xs) + vy*(y1-ys);
                if (topt > 0)
                {
                    bot = vx*vx + vy*vy;
                    if (bot != 0)
                    {
                        intz = zs+scale(vz, topt, bot);
                        i = tilesizy[spr->picnum]*spr->yrepeat;
                        if (spr->cstat & 128) z1 += (i<<1);
                        if (picanm[spr->picnum] & 0x00ff0000)
                            z1 -= (long)(signed char)((picanm[spr->picnum] >> 16) & 255)
                                  * spr->yrepeat << 2;
                        if ((intz <= z1) && (intz >= z1-(i<<2)))
                        {
                            topu = vx*(y1-ys) - vy*(x1-xs);

                            offx = scale(vx, topu, bot);
                            offy = scale(vy, topu, bot);
                            dist = offx*offx + offy*offy;
                            i = (tilesizx[spr->picnum]*spr->xrepeat); i *= i;
                            if (dist <= (i>>7))
                            {
                                intx = xs + scale(vx, topt, bot);
                                inty = ys + scale(vy, topt, bot);
                                if (klabs(intx - xs) + klabs(inty - ys) <
                                    klabs(xe - xs) + klabs(ye - ys))
                                {
                                    *neartagsprite = z;
                                    *neartaghitdist = dmulscale14(
                                        intx - xs, sintable[(ange + 2560) & 2047],
                                        inty - ys, sintable[(ange + 2048) & 2047]);
                                    xe = intx;
                                    ye = inty;
                                    ze = intz;
                                }
                            }
                        }
                    }
                }
            }
        }

        tempshortcnt++;
    } while (tempshortcnt < tempshortnum);
    return 0;
}
