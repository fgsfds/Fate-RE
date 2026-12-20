// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Textured overhead map. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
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

#define MAXTILES 4096
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))

extern sectortype sector[];
extern walltype wall[];
extern spritetype sprite[], tsprite[];
extern short numsectors, numpalookups, globalpicnum;
extern short headspritesect[], nextspritesect[], tilesizx[], tilesizy[], sintable[];
extern unsigned short sqrtable[];
extern char gotpic[], gotsector[], show2dsector[], walock[], picsiz[], pow2char[];
extern char globalpolytype, globalxshift, globalyshift;
extern char *palookup[], *globalpalwritten;
extern long asm1, asm2, asm3, fpuasm, chainnumpages, beforedrawrooms, totalarea;
extern long windowx1, windowy1, windowx2, windowy2, xdim, ydim, xyaspect, yxaspect;
extern long rx1[], ry1[], xb1[], picanm[], waloff[], pow2long[];
extern long globalx1, globaly1, globalx2, globaly2, globalposx, globalposy;
extern long globalorientation, globalbufplc, globalshade, globvis, globalhisibility;

extern long clippoly(long, long);
extern void fillpolygon(long);
extern void loadtile(short);
extern long animateoffs(short, short);
extern void setpalookupaddress(char *);
#pragma aux setpalookupaddress parm [eax];
extern void sethlinesizes(long, long, long);
#pragma aux sethlinesizes parm [eax] [ebx] [ecx];
extern void msethlineshift(long, long);
#pragma aux msethlineshift parm [eax] [ebx];
extern void tsethlineshift(long, long);
#pragma aux tsethlineshift parm [eax] [ebx];

/* The bundled compiler folds flag comparisons into word operations.
 * Keep the observed operand widths and the wall component used by the
 * length calculation. These register bindings emit no instructions. */
#if defined(MAP_VIEW) || defined(MAP_SORT) || defined(MAP_MASK) || defined(MAP_OWNER)
extern short in_ax(short);
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];

#define FLOOR_FLAGS(x) in_edx(x)
#ifdef MAP_OWNER
#define SIDED_FLAGS(x) in_ax(x)
#define LAST_FLIP(x) in_ax(x)
#else
#define SIDED_FLAGS(x) in_eax(x)
#define LAST_FLIP(x) (x)
#endif
#ifdef MAP_MASK
#define SPRITE_FLAGS(x) in_eax(x)
#else
#define SPRITE_FLAGS(x) in_ax(x)
#endif
#else
#define FLOOR_FLAGS(x) (x)
#define SIDED_FLAGS(x) (x)
#define SPRITE_FLAGS(x) (x)
#define LAST_FLIP(x) (x)
#endif

#if defined(MAP_VIEW) || defined(MAP_SORT)
#define WALL_COMPONENT(x) in_eax(x)
#else
#define WALL_COMPONENT(x) (x)
#endif

#if defined(MAP_VIEW)
#define drawmapview map_view
#elif defined(MAP_MASK)
#define drawmapview map_mask
#elif defined(MAP_SORT)
#define drawmapview map_sort
#elif defined(MAP_OWNER)
#define drawmapview map_owner
#endif

extern void clearbuf(long, long, long);
#pragma aux clearbuf = "rep stosd" parm [edi] [ecx] [eax] modify exact [edi ecx];
extern void koutp(long, long);
#pragma aux koutp = "out dx,al" parm [edx] [eax] modify exact [];

extern long getclipmask(long, long, long, long);
#pragma aux getclipmask = "sar eax,31" "add ebx,ebx" "adc eax,eax" \
    "add ecx,ecx" "adc eax,eax" "add edx,edx" "adc eax,eax" \
    "mov ebx,eax" "shl ebx,4" "or al,0f0h" "xor eax,ebx" \
    parm [eax] [ebx] [ecx] [edx] modify exact [eax ebx ecx edx];

extern void setgotpic(short);
#pragma aux setgotpic = "mov ebx,eax" "cmp byte ptr walock[eax],200" \
    "jae skipit" "mov byte ptr walock[eax],199" "skipit: shr eax,3" \
    "and ebx,7" "mov dl,byte ptr gotpic[eax]" "mov bl,byte ptr pow2char[ebx]" \
    "or dl,bl" "mov byte ptr gotpic[eax],dl" \
    parm [eax] modify exact [eax ebx ecx edx];

/* The floating-point exponent selects a pair of shifts around a
 * table lookup. This is the earlier Build helper, with EBX as result. */
extern long msqrtasm(long);
#pragma aux msqrtasm = "mov fpuasm,eax" "fild dword ptr fpuasm" "fstp dword ptr fpuasm" \
    "mov bl,byte ptr fpuasm+3" "sub bl,68" "jge big" "xor ebx,ebx" \
    "mov bx,word ptr sqrtable[eax*2]" "jmp done" "big: lea ecx,[ebx*2]" \
    "shr eax,cl" "mov cl,bl" "xor ebx,ebx" "mov bx,word ptr sqrtable[eax*2]" \
    "shl ebx,cl" "done: shr ebx,10" \
    parm [eax] value [ebx] modify exact [eax ebx ecx];

extern long mulscale(long, long, long);
#pragma aux mulscale = "imul ebx" "shrd eax,edx,cl" \
    parm nomemory [eax] [ebx] [ecx] modify exact [eax edx];

extern long divscale28(short, long);
#pragma aux divscale28 = "mov edx,eax" "sar edx,4" "shl eax,28" "idiv ebx" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale4(long, long);
#pragma aux mulscale4 = "imul ebx" "shrd eax,edx,4" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale8(short, long);
#pragma aux mulscale8 = "imul ebx" "shrd eax,edx,8" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale10(long, long);
#pragma aux mulscale10 = "imul ebx" "shrd eax,edx,10" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale12(long, long);
#pragma aux mulscale12 = "imul ebx" "shrd eax,edx,12" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long dmulscale10(long, long, long, long);
#pragma aux dmulscale10 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,10" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

extern long dmulscale12(long, long, long, long);
#pragma aux dmulscale12 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,12" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

extern long dmulscale28(long, long, long, long);
#pragma aux dmulscale28 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,28" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

/* The original sort compares Z before testing j. After a swap, j can
 * be negative on the final comparison. Model that look-behind with a
 * signed byte displacement in the flat DOS address space. Only the
 * comparison can read before the array. Neither write can do so. */
#define SORT_OWNER(j) \
    (((spritetype *)((long)tsprite + (j)*(long)sizeof(spritetype)))->owner)

void drawmapview(long dax, long day, long zoome, short ang)
{
    walltype *wal;
    sectortype *sec;
    spritetype *spr;
    long tilenum, xoff, yoff, i, j, k, l, cosang, sinang, xspan, yspan;
    long xrepeat, yrepeat, x, y, x1, y1, x2, y2, x3, y3, x4, y4, bakx1, baky1;
    long s, w, ox, oy, startwall, cx1, cy1, cx2, cy2;
    long bakgxvect, bakgyvect, sortnum, gap, npoints;
#ifdef MAP_SORT
    long sprite_sector;
#endif
    long xvect, yvect, xvect2, yvect2, daslope;

    beforedrawrooms = 0;
    totalarea += (windowx2+1-windowx1)*(windowy2+1-windowy1);

    clearbuf((long)(&gotsector[0]),(long)((numsectors+31)>>5),0L);

    /* Screen coordinates carry 16 fractional bits in this version. */
    cx1 = (windowx1<<16); cy1 = (windowy1<<16);
    cx2 = ((windowx2+1)<<16)-1; cy2 = ((windowy2+1)<<16)-1;
    zoome <<= 8;
    bakgxvect = divscale28(sintable[(1536-ang)&2047],zoome);
    bakgyvect = divscale28(sintable[(2048-ang)&2047],zoome);
    xvect = mulscale8(sintable[(2048-ang)&2047],zoome);
    yvect = mulscale8(sintable[(1536-ang)&2047],zoome);
    xvect2 = mulscale16(xvect,yxaspect);
    yvect2 = mulscale16(yvect,yxaspect);

    if (chainnumpages > 0) koutp(0x3c4,2);

    sortnum = 0;
    for(s=0,sec=&sector[s];s<numsectors;s++,sec++)
        if (show2dsector[s>>3]&pow2char[s&7])
        {
            npoints = 0; i = 0;
            startwall = sec->wallptr;
            for(w=sec->wallnum,wal=&wall[startwall];w>0;w--,wal++)
            {
                ox = wal->x - dax; oy = wal->y - day;
                x = dmulscale12(ox,xvect,-oy,yvect) + (xdim<<15);
                y = dmulscale12(oy,xvect2,ox,yvect2) + (ydim<<15);
                i |= getclipmask(x-cx1,cx2-x,y-cy1,cy2-y);
                rx1[npoints] = x;
                ry1[npoints] = y;
                xb1[npoints] = wal->point2 - startwall;
                npoints++;
            }
            if ((i&0xf0) != 0xf0) continue;
            bakx1 = rx1[0]; baky1 = mulscale16(ry1[0]-(ydim<<15),xyaspect)+(ydim<<15);
            if (i&0x0f)
            {
                npoints = clippoly(npoints,i);
                if (npoints < 3) continue;
            }

            /* Queue visible floor sprites before testing the sector floor. */
            for(i=headspritesect[s];i>=0;i=nextspritesect[i])
                if (FLOOR_FLAGS(sprite[i].cstat&48) == 32)
                {
                    if (SIDED_FLAGS(sprite[i].cstat&(64+8)) == (64+8)) continue;
                    tsprite[sortnum++].owner = i;
                }

            gotsector[s>>3] |= pow2char[s&7];

            globalorientation = (long)sec->floorstat;
            if ((globalorientation&1) != 0) continue;

            if (palookup[sec->floorpal] != globalpalwritten)
            {
                globalpalwritten = palookup[sec->floorpal];
                setpalookupaddress(globalpalwritten);
            }
            globalpicnum = sec->floorpicnum;
            if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
            setgotpic(globalpicnum);
            if ((tilesizx[globalpicnum] <= 0) || (tilesizy[globalpicnum] <= 0)) continue;
            if ((picanm[globalpicnum]&192) != 0) globalpicnum += animateoffs((short)globalpicnum,s);
            if (waloff[globalpicnum] == 0) loadtile(globalpicnum);
            globalbufplc = waloff[globalpicnum];
            globalshade = max(min(sec->floorshade,numpalookups-1),0);
            globvis = globalhisibility;
            if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
            globalpolytype = 0;
            if ((globalorientation&64) == 0)
            {
                globalposx = dax; globalx1 = bakgxvect; globaly1 = bakgyvect;
                globalposy = day; globalx2 = bakgxvect; globaly2 = bakgyvect;
            }
            else
            {
                ox = wall[wall[startwall].point2].x - wall[startwall].x;
                oy = wall[wall[startwall].point2].y - wall[startwall].y;
                i = msqrtasm(WALL_COMPONENT(ox)*ox+oy*oy); if (i == 0) continue;
                i = 1048576/i;
                globalx1 = mulscale10(dmulscale10(ox,bakgxvect,oy,bakgyvect),i);
                globaly1 = mulscale10(dmulscale10(ox,bakgyvect,-oy,bakgxvect),i);
                ox = (bakx1>>8)-(xdim<<7); oy = (baky1>>8)-(ydim<<7);
                globalposx = dmulscale28(-oy,globalx1,-ox,globaly1);
                globalposy = dmulscale28(-ox,globalx1,oy,globaly1);
                globalx2 = -globalx1;
                globaly2 = -globaly1;

                daslope = sector[s].floorheinum;
                i = msqrtasm(daslope*daslope+16777216);
                globalposy = mulscale12(globalposy,i);
                globalx2 = mulscale12(globalx2,i);
                globaly2 = mulscale12(globaly2,i);
            }
            globalxshift = (8-(picsiz[globalpicnum]&15));
            globalyshift = (8-(picsiz[globalpicnum]>>4));
            if (globalorientation&8) {globalxshift++; globalyshift++; }

            sethlinesizes(picsiz[globalpicnum]&15,picsiz[globalpicnum]>>4,globalbufplc);

            if ((globalorientation&0x4) > 0)
            {
                i = globalposx; globalposx = -globalposy; globalposy = -i;
                i = globalx2; globalx2 = globaly1; globaly1 = i;
                i = globalx1; globalx1 = -globaly2; globaly2 = -i;
            }
            if ((globalorientation&0x10) > 0) globalx1 = -globalx1, globaly1 = -globaly1, globalposx = -globalposx;
            if ((globalorientation&0x20) > 0) globalx2 = -globalx2, globaly2 = -globaly2, globalposy = -globalposy;
            asm1 = (globaly1<<globalxshift);
            asm2 = (globalx2<<globalyshift);
            globalx1 <<= globalxshift;
            globaly2 <<= globalyshift;
            globalposx = (globalposx<<(20+globalxshift))+(((long)sec->floorxpanning)<<24);
            globalposy = (globalposy<<(20+globalyshift))-(((long)sec->floorypanning)<<24);

            fillpolygon(npoints);
        }

    /* Sort by increasing Z, then draw the list in reverse. */
    gap = sortnum;
    do
    {
        gap >>= 1;
        for(i=0;i<sortnum-gap;i++)
        {
            j = i;
            while ((sprite[SORT_OWNER(j)].z > sprite[tsprite[j+gap].owner].z) && (j >= 0))
            {
                /* The sort pass reuses the later X offset temporary. */
#ifdef MAP_SORT
                xoff = tsprite[j].owner;
                tsprite[j].owner = tsprite[j+gap].owner;
                tsprite[j+gap].owner = xoff;
#else
                k = tsprite[j].owner;
                tsprite[j].owner = tsprite[j+gap].owner;
                tsprite[j+gap].owner = k;
#endif
                j -= gap;
            }
        }
    } while (gap > 1);

    for(s=sortnum-1;s>=0;s--)
    {
        spr = &sprite[tsprite[s].owner];
        if (SPRITE_FLAGS(spr->cstat&48) == 32)
        {
            npoints = 0;

            tilenum = spr->picnum;
            xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)spr->xoffset);
            yoff = (long)((signed char)((picanm[tilenum]>>16)&255))+((long)spr->yoffset);
            if (SPRITE_FLAGS(spr->cstat&4) > 0) xoff = -xoff;
            if (SPRITE_FLAGS(spr->cstat&8) > 0) yoff = -yoff;

            k = spr->ang;
            cosang = sintable[(k+512)&2047]; sinang = sintable[k];
            xspan = tilesizx[tilenum]; xrepeat = spr->xrepeat;
            yspan = tilesizy[tilenum]; yrepeat = spr->yrepeat;

            ox = ((xspan>>1)+xoff)*xrepeat; oy = ((yspan>>1)+yoff)*yrepeat;
            x1 = spr->x + mulscale(sinang,ox,16) + mulscale(cosang,oy,16);
            y1 = spr->y + mulscale(sinang,oy,16) - mulscale(cosang,ox,16);
            l = xspan*xrepeat;
            x2 = x1 - mulscale(sinang,l,16);
            y2 = y1 + mulscale(cosang,l,16);
            l = yspan*yrepeat;
            k = -mulscale(cosang,l,16); x3 = x2+k; x4 = x1+k;
            k = -mulscale(sinang,l,16); y3 = y2+k; y4 = y1+k;

            xb1[0] = 1; xb1[1] = 2; xb1[2] = 3; xb1[3] = 0;
            npoints = 4;

            i = 0;

            ox = x1 - dax; oy = y1 - day;
            x = dmulscale12(ox,xvect,-oy,yvect) + (xdim<<15);
            y = dmulscale12(oy,xvect2,ox,yvect2) + (ydim<<15);
            i |= getclipmask(x-cx1,cx2-x,y-cy1,cy2-y);
            rx1[0] = x; ry1[0] = y;

            ox = x2 - dax; oy = y2 - day;
            x = dmulscale12(ox,xvect,-oy,yvect) + (xdim<<15);
            y = dmulscale12(oy,xvect2,ox,yvect2) + (ydim<<15);
            i |= getclipmask(x-cx1,cx2-x,y-cy1,cy2-y);
            rx1[1] = x; ry1[1] = y;

            ox = x3 - dax; oy = y3 - day;
            x = dmulscale12(ox,xvect,-oy,yvect) + (xdim<<15);
            y = dmulscale12(oy,xvect2,ox,yvect2) + (ydim<<15);
            i |= getclipmask(x-cx1,cx2-x,y-cy1,cy2-y);
            rx1[2] = x; ry1[2] = y;

            x = rx1[0]+rx1[2]-rx1[1];
            y = ry1[0]+ry1[2]-ry1[1];
            i |= getclipmask(x-cx1,cx2-x,y-cy1,cy2-y);
            rx1[3] = x; ry1[3] = y;

            if ((i&0xf0) != 0xf0) continue;
            bakx1 = rx1[0]; baky1 = mulscale16(ry1[0]-(ydim<<15),xyaspect)+(ydim<<15);
            if (i&0x0f)
            {
                npoints = clippoly(npoints,i);
                if (npoints < 3) continue;
            }

            globalpicnum = spr->picnum;
            if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
            setgotpic(globalpicnum);
            if ((tilesizx[globalpicnum] <= 0) || (tilesizy[globalpicnum] <= 0)) continue;
            if ((picanm[globalpicnum]&192) != 0) globalpicnum += animateoffs((short)globalpicnum,s);
            if (waloff[globalpicnum] == 0) loadtile(globalpicnum);
            globalbufplc = waloff[globalpicnum];
#ifdef MAP_SORT
            sprite_sector = spr->sectnum;
            if ((sector[sprite_sector].ceilingstat&1) > 0)
                globalshade = sector[sprite_sector].ceilingshade;
            else
                globalshade = sector[sprite_sector].floorshade;
#else
#ifdef MAP_VIEW
            j = sector[spr->sectnum].ceilingstat&1;
            if (j > 0)
#else
            if ((sector[spr->sectnum].ceilingstat&1) > 0)
#endif
                globalshade = ((long)sector[spr->sectnum].ceilingshade);
            else
                globalshade = ((long)sector[spr->sectnum].floorshade);
#endif
            globalshade = max(min(globalshade+spr->shade+6,numpalookups-1),0);
            asm3 = (long)(palookup[spr->pal]+(globalshade<<8));
            globvis = globalhisibility;
            /* As in the original, the sector cursor is still just past
             * the active sectors here. The shade used spr->sectnum. */
            if (sec->visibility != 0) globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
            globalpolytype = ((spr->cstat&2)>>1)+1;

            /* Derive texture axes from the two projected sprite edges. */
            ox = x2-x1; oy = y2-y1;
            i = ox*ox+oy*oy; if (i == 0) continue; i = (65536*16384)/i;
            globalx1 = mulscale10(dmulscale10(ox,bakgxvect,oy,bakgyvect),i);
            globaly1 = mulscale10(dmulscale10(ox,bakgyvect,-oy,bakgxvect),i);
            ox = y1-y4; oy = x4-x1;
            i = ox*ox+oy*oy; if (i == 0) continue; i = (65536*16384)/i;
            globalx2 = mulscale10(dmulscale10(ox,bakgxvect,oy,bakgyvect),i);
            globaly2 = mulscale10(dmulscale10(ox,bakgyvect,-oy,bakgxvect),i);

            ox = picsiz[globalpicnum]; oy = ((ox>>4)&15); ox &= 15;
            if (pow2long[ox] != xspan)
            {
                ox++;
                globalx1 = mulscale(globalx1,xspan,ox);
                globaly1 = mulscale(globaly1,xspan,ox);
            }

            bakx1 = (bakx1>>8)-(xdim<<7); baky1 = (baky1>>8)-(ydim<<7);
            globalposx = dmulscale28(-baky1,globalx1,-bakx1,globaly1);
            globalposy = dmulscale28(bakx1,globalx2,-baky1,globaly2);

            if (SPRITE_FLAGS(spr->cstat&2) == 0)
                msethlineshift(ox,oy);
            else
                tsethlineshift(ox,oy);

            if (LAST_FLIP(spr->cstat&0x4) > 0) globalx1 = -globalx1, globaly1 = -globaly1, globalposx = -globalposx;
            asm1 = (globaly1<<2); globalx1 <<= 2; globalposx <<= (20+2);
            asm2 = (globalx2<<2); globaly2 <<= 2; globalposy <<= (20+2);

            fillpolygon(npoints);
        }
    }
}
