// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Overhead map lines and sprites. See docs/BUILD-SOURCE-REFERENCES.md. */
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

typedef struct { long x, y, z; } point3d;

extern sectortype sector[];
extern walltype wall[];
extern spritetype sprite[];
extern point3d sprite_old_positions[];
extern short numsectors, headspritesect[], nextspritesect[], sintable[];
extern short tilesizx[], tilesizy[], viewed_player, player_sprite[];
extern char player_mode[], show_2d_walls[], show_2d_sprites[], gotsector[];
extern signed char map_sprite_type_by_status[];
extern long smoothratio, processed_frame_count, picanm[];
extern long xdim, ydim, yxaspect, windowx1, windowy1, windowx2, windowy2;

/* Watcom 10.5 uses several register assignments for flag tests,
 * interpolation and screen coordinates. The empty bindings below
 * select those assignments without emitting assembly instructions.
 * The unqualified 10.0a build needs none of them. */
#if defined(OVERLAY_RATIO)
#define draw_map_overlays overlay_ratio
#elif defined(OVERLAY_MODE)
#define draw_map_overlays overlay_mode
#elif defined(OVERLAY_RATE)
#define draw_map_overlays overlay_rate
#elif defined(OVERLAY_TYPE)
#define draw_map_overlays overlay_type
#elif defined(OVERLAY_ANGLE)
#define draw_map_overlays overlay_angle
#endif

#if defined(OVERLAY_RATIO) || defined(OVERLAY_MODE) || defined(OVERLAY_RATE) || defined(OVERLAY_ANGLE)
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
#endif
#if defined(OVERLAY_TYPE) || defined(OVERLAY_RATE)
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
#define RATE(x) in_ecx(x)
#else
#define RATE(x) (x)
#endif

#if defined(OVERLAY_MODE) || defined(OVERLAY_RATE) || defined(OVERLAY_ANGLE)
#define BLOCKING(x) in_eax(x)
#else
#define BLOCKING(x) (x)
#endif

#if defined(OVERLAY_MODE)
#define MAP_MODE(x) in_eax(x)
#elif defined(OVERLAY_TYPE)
extern unsigned char in_al(unsigned char);
#pragma aux in_al = parm [al] value [al] modify exact [];
#define MAP_MODE(x) in_al(x)
#else
#define MAP_MODE(x) (x)
#endif

#ifdef OVERLAY_ANGLE
extern short in_ax(short);
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
#define MAP_ANGLE(x) in_ax(x)
#define TRANSLUCENT(x) in_eax(x)
#else
#define MAP_ANGLE(x) (x)
#define TRANSLUCENT(x) (x)
#endif

#ifdef OVERLAY_RATE
extern unsigned char in_bl(unsigned char);
#pragma aux in_bl = parm [bl] value [bl] modify exact [];
#define SPRITE_COLOR in_bl(56)
#else
#define SPRITE_COLOR 56
#endif

#ifdef OVERLAY_RATIO
#define EIGHTH(x) in_eax((x)>>3)
#else
#define EIGHTH(x) ((x)>>3)
#endif

extern void drawline256(long, long, long, long, long);
extern void rotatesprite(long, long, long, long, long, long, long, long,
                         long, long, long, long);

extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long dmulscale16(long, long, long, long);
#pragma aux dmulscale16 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

void draw_map_overlays(long cposx, long cposy, long czoom, short cang)
{
    long i, j, k, l, x1, y1, x2, y2, x3, y3, x4, y4, ox, oy, xoff, yoff;
    long dax, day, cosang, sinang, xspan, yspan, sprx, spry;
    long xrepeat, yrepeat, z1, z2, startwall, endwall, tilenum, daang;
    long xvect, yvect, xvect2, yvect2;
    char col;
    walltype *wal, *wal2;
    spritetype *spr;

    xvect = sintable[(-cang)&2047] * czoom;
    yvect = sintable[(1536-cang)&2047] * czoom;
    xvect2 = mulscale16(xvect,yxaspect);
    yvect2 = mulscale16(yvect,yxaspect);

    /* Visible portals. Draw each pair once. */
    for (i=0; i<numsectors; i++)
    {
        startwall = sector[i].wallptr;
        endwall = sector[i].wallptr + sector[i].wallnum;

        z1 = sector[i].ceilingz; z2 = sector[i].floorz;

        for (j=startwall, wal=&wall[startwall]; j<endwall; j++,wal++)
        {
            k = wal->nextwall; if (k < 0) continue;

            if ((show_2d_walls[j>>3]&(1<<(j&7))) == 0) continue;
            if ((k > j) && ((show_2d_walls[k>>3]&(1<<(k&7))) > 0)) continue;

            if (sector[wal->nextsector].ceilingz == z1)
                if (sector[wal->nextsector].floorz == z2)
                    if (((wal->cstat|wall[wal->nextwall].cstat)&(16+32)) == 0) continue;

            col = 152;

            if (MAP_MODE(player_mode[viewed_player]) == 2)
            {
                if (sector[i].floorz != sector[i].ceilingz)
                    if (sector[wal->nextsector].floorz != sector[wal->nextsector].ceilingz)
                        if (((wal->cstat|wall[wal->nextwall].cstat)&(16+32)) == 0)
                            if (sector[i].floorz == sector[wal->nextsector].floorz) continue;
                if (sector[i].floorpicnum != sector[wal->nextsector].floorpicnum) continue;
                if (sector[i].floorshade != sector[wal->nextsector].floorshade) continue;
                col = 12;
            }

            ox = wal->x-cposx; oy = wal->y-cposy;
            x1 = dmulscale16(ox,xvect,-oy,yvect)+(xdim<<11);
            y1 = dmulscale16(oy,xvect2,ox,yvect2)+(ydim<<11);

            wal2 = &wall[wal->point2];
            ox = wal2->x-cposx; oy = wal2->y-cposy;
            x2 = dmulscale16(ox,xvect,-oy,yvect)+(xdim<<11);
            y2 = dmulscale16(oy,xvect2,ox,yvect2)+(ydim<<11);

            drawline256(x1,y1,x2,y2,col);
        }
    }

    /* Keep the original reuse of k. The color test uses the player
     * index on entry. Each visible sprite then overwrites k, but the
     * direction and icon tests always reload the player index. */
    k = player_sprite[viewed_player];
    for (i=0; i<numsectors; i++)
        for (j=headspritesect[i]; j>=0; j=nextspritesect[j])
            if ((show_2d_sprites[j>>3]&(1<<(j&7))) > 0)
            {
                spr = &sprite[j]; if (spr->cstat&0x8000) continue;
                col = SPRITE_COLOR;
                if (BLOCKING(spr->cstat&1)) col = 248;
                if (j == k) col = 31;

                k = RATE(map_sprite_type_by_status[spr->statnum]);
                sprx = spr->x;
                spry = spr->y;
                if (k >= 0)
                {
                    /* The supported nonnegative rates are masks 0, 1, 3,
                     * 7 and 15. Other values leave l unchanged. */
                    switch(k)
                    {
                        case 0: l = smoothratio; break;
                        case 1: l = (smoothratio>>1)+(((processed_frame_count-j)&1)<<15); break;
                        case 3: l = (smoothratio>>2)+(((processed_frame_count-j)&3)<<14); break;
                        case 7: l = EIGHTH(smoothratio)+(((processed_frame_count-j)&7)<<13); break;
                        case 15: l = (smoothratio>>4)+(((processed_frame_count-j)&15)<<12); break;
                    }
                    sprx = sprite_old_positions[j].x+mulscale16(sprx-sprite_old_positions[j].x,l);
                    spry = sprite_old_positions[j].y+mulscale16(spry-sprite_old_positions[j].y,l);
                }

                switch (spr->cstat&48)
                {
                    case 0:
                        ox = sprx-cposx; oy = spry-cposy;
                        x1 = dmulscale16(ox,xvect,-oy,yvect);
                        y1 = dmulscale16(oy,xvect2,ox,yvect2);

                        if (MAP_MODE(player_mode[viewed_player]) == 1)
                        {
                            ox = (sintable[(spr->ang+512)&2047]>>7);
                            oy = (sintable[MAP_ANGLE((spr->ang)&2047)]>>7);
                            x2 = dmulscale16(ox,xvect,-oy,yvect);
                            y2 = dmulscale16(oy,xvect,ox,yvect);

                            if (j == player_sprite[viewed_player])
                            {
                                x2 = 0L;
                                y2 = -(czoom<<5);
                            }

                            x3 = mulscale16(x2,yxaspect);
                            y3 = mulscale16(y2,yxaspect);

                            drawline256(x1-x2+(xdim<<11),y1-y3+(ydim<<11),
                                            x1+x2+(xdim<<11),y1+y3+(ydim<<11),col);
                            drawline256(x1-y2+(xdim<<11),y1+x3+(ydim<<11),
                                            x1+x2+(xdim<<11),y1+y3+(ydim<<11),col);
                            drawline256(x1+y2+(xdim<<11),y1-x3+(ydim<<11),
                                            x1+x2+(xdim<<11),y1+y3+(ydim<<11),col);
                        }
                        else
                        {
                            if (((gotsector[i>>3]&(1<<(i&7))) > 0) && (czoom > 96))
                            {
                                daang = (spr->ang-cang)&2047;
                                if (j == player_sprite[viewed_player]) { x1 = 0; y1 = 0; daang = 0; }
                                rotatesprite((x1<<4)+(xdim<<15), (y1<<4)+(ydim<<15),
                                    mulscale16(czoom*spr->yrepeat,yxaspect), daang,
                                    spr->picnum, spr->shade, spr->pal, TRANSLUCENT(spr->cstat&2)>>1,
                                    windowx1, windowy1, windowx2, windowy2);
                            }
                        }
                        break;
                    case 16:
                        x1 = sprx; y1 = spry;
                        tilenum = spr->picnum;
                        xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)spr->xoffset);
                        if ((spr->cstat&4) > 0) xoff = -xoff;
                        k = spr->ang; l = spr->xrepeat;
                        dax = sintable[k&2047]*l; day = sintable[(k+1536)&2047]*l;
                        l = tilesizx[tilenum]; k = (l>>1)+xoff;
                        x1 -= mulscale16(dax,k); x2 = x1+mulscale16(dax,l);
                        y1 -= mulscale16(day,k); y2 = y1+mulscale16(day,l);

                        ox = x1-cposx; oy = y1-cposy;
                        x1 = dmulscale16(ox,xvect,-oy,yvect);
                        y1 = dmulscale16(oy,xvect2,ox,yvect2);

                        ox = x2-cposx; oy = y2-cposy;
                        x2 = dmulscale16(ox,xvect,-oy,yvect);
                        y2 = dmulscale16(oy,xvect2,ox,yvect2);

                        drawline256(x1+(xdim<<11),y1+(ydim<<11),
                                        x2+(xdim<<11),y2+(ydim<<11),col);

                        break;
                    case 32:
                        if (MAP_MODE(player_mode[viewed_player]) == 1)
                        {
                            tilenum = spr->picnum;
                            xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)spr->xoffset);
                            yoff = (long)((signed char)((picanm[tilenum]>>16)&255))+((long)spr->yoffset);
                            if ((spr->cstat&4) > 0) xoff = -xoff;
                            if ((spr->cstat&8) > 0) yoff = -yoff;

                            k = spr->ang;
                            cosang = sintable[(k+512)&2047]; sinang = sintable[k];
                            xspan = tilesizx[tilenum]; xrepeat = spr->xrepeat;
                            yspan = tilesizy[tilenum]; yrepeat = spr->yrepeat;

                            dax = ((xspan>>1)+xoff)*xrepeat; day = ((yspan>>1)+yoff)*yrepeat;
                            x1 = sprx + dmulscale16(sinang,dax,cosang,day);
                            y1 = spry + dmulscale16(sinang,day,-cosang,dax);
                            l = xspan*xrepeat;
                            x2 = x1 - mulscale16(sinang,l);
                            y2 = y1 + mulscale16(cosang,l);
                            l = yspan*yrepeat;
                            k = -mulscale16(cosang,l); x3 = x2+k; x4 = x1+k;
                            k = -mulscale16(sinang,l); y3 = y2+k; y4 = y1+k;

                            ox = x1-cposx; oy = y1-cposy;
                            x1 = dmulscale16(ox,xvect,-oy,yvect);
                            y1 = dmulscale16(oy,xvect2,ox,yvect2);

                            ox = x2-cposx; oy = y2-cposy;
                            x2 = dmulscale16(ox,xvect,-oy,yvect);
                            y2 = dmulscale16(oy,xvect2,ox,yvect2);

                            ox = x3-cposx; oy = y3-cposy;
                            x3 = dmulscale16(ox,xvect,-oy,yvect);
                            y3 = dmulscale16(oy,xvect2,ox,yvect2);

                            ox = x4-cposx; oy = y4-cposy;
                            x4 = dmulscale16(ox,xvect,-oy,yvect);
                            y4 = dmulscale16(oy,xvect2,ox,yvect2);

                            drawline256(x1+(xdim<<11),y1+(ydim<<11),
                                            x2+(xdim<<11),y2+(ydim<<11),col);

                            drawline256(x2+(xdim<<11),y2+(ydim<<11),
                                            x3+(xdim<<11),y3+(ydim<<11),col);

                            drawline256(x3+(xdim<<11),y3+(ydim<<11),
                                            x4+(xdim<<11),y4+(ydim<<11),col);

                            drawline256(x4+(xdim<<11),y4+(ydim<<11),
                                            x1+(xdim<<11),y1+(ydim<<11),col);

                        }
                        break;
                }
            }

    /* Outer walls. Reuse the last endpoint on consecutive edges. */
    for (i=0; i<numsectors; i++)
    {
        startwall = sector[i].wallptr;
        endwall = sector[i].wallptr + sector[i].wallnum;

        k = -1;
        for (j=startwall, wal=&wall[startwall]; j<endwall; j++,wal++)
        {
            if (wal->nextwall >= 0) continue;

            if ((show_2d_walls[j>>3]&(1<<(j&7))) == 0) continue;

            if (tilesizx[wal->picnum] == 0) continue;
            if (tilesizy[wal->picnum] == 0) continue;

            if (j == k)
                { x1 = x2; y1 = y2; }
            else
            {
                ox = wal->x-cposx; oy = wal->y-cposy;
                x1 = dmulscale16(ox,xvect,-oy,yvect)+(xdim<<11);
                y1 = dmulscale16(oy,xvect2,ox,yvect2)+(ydim<<11);
            }

            k = wal->point2; wal2 = &wall[k];
            ox = wal2->x-cposx; oy = wal2->y-cposy;
            x2 = dmulscale16(ox,xvect,-oy,yvect)+(xdim<<11);
            y2 = dmulscale16(oy,xvect2,ox,yvect2)+(ydim<<11);

            drawline256(x1,y1,x2,y2,24);
        }
    }
}
