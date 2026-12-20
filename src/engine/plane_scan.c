/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT.
 * Adapted from ENGINE.C and PRAGMAS.H. See docs/BUILD-SOURCE-REFERENCES.md.
 * Keep these two functions together. The floor scan shares the ceiling
 * timer call and stack restore, including its early return paths.
 */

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
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))

extern sectortype sector[];
extern walltype wall[];
extern long camera_x, camera_y, camera_z, view_ray_y, view_ray_x;
extern long globalx1, globalx2, globaly1, globaly2, globalxpanning, globalypanning;
extern long globalorientation, globalzd, globalshade, globvis, base_plane_visibility, globalbufplc;
extern long half_view_width, lastx[], waloff[], picanm[], fpuasm;
extern char *palookup[], *current_palookup;
extern char tile_x_shift, tile_y_shift, gotpic[], pow2char[];
extern unsigned char walock[], picsiz[];
extern short globalpicnum, tilesizx[], tilesizy[];
extern short upper_plane_edge[], lower_clip_edge[], upper_clip_edge[], lower_plane_edge[];
extern unsigned short sqrtable[];
extern void hline(long, long);
extern void faketimerhandler(void);
extern long animateoffs(long, long);
extern void loadtile(short);
extern long setpalookupaddress(char *);
#pragma aux setpalookupaddress parm [eax];
extern long sethlinesizes(long, long, long);
#pragma aux sethlinesizes parm [eax][ebx][ecx];

extern long mulscale4(long, long);
#pragma aux mulscale4 = \
    "imul ebx" \
    "shrd eax, edx, 4" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale10(long, long);
#pragma aux mulscale10 = \
    "imul ebx" \
    "shrd eax, edx, 10" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long dmulscale10(long, long, long, long);
#pragma aux dmulscale10 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 10" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale14(long, long, long, long);
#pragma aux dmulscale14 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 14" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

/* The original macro takes a word, marks the tile and protects its cache slot. */
extern void setgotpic(short);
#pragma aux setgotpic = \
    "mov ebx, eax" \
    "cmp byte ptr walock[eax], 200" \
    "jae skipit" \
    "mov byte ptr walock[eax], 199" \
    "skipit: shr eax, 3" \
    "and ebx, 7" \
    "mov dl, byte ptr gotpic[eax]" \
    "mov bl, byte ptr pow2char[ebx]" \
    "or dl, bl" \
    "mov byte ptr gotpic[eax], dl" \
    parm [eax] \
    modify exact [eax ebx ecx edx];

/* This revision uses the x87 exponent and the 10-bit fixed-point table. */
extern long nsqrtasm(long);
#pragma aux nsqrtasm = \
    "mov fpuasm, eax" \
    "fild dword ptr fpuasm" \
    "fstp dword ptr fpuasm" \
    "mov bl, byte ptr [fpuasm+3]" \
    "sub bl, 0x44" \
    "jge short over2048" \
    "xor ebx, ebx" \
    "mov bx, word ptr sqrtable[eax*2]" \
    "jmp short end" \
    "over2048: lea ecx, [ebx*2]" \
    "shr eax, cl" \
    "mov cl, bl" \
    "xor ebx, ebx" \
    "mov bx, word ptr sqrtable[eax*2]" \
    "shl ebx, cl" \
    "end: shr ebx, 10" \
    parm nomemory [eax] \
    modify exact [eax ebx ecx] \
    value [ebx];

void ceilscan(long x1, long x2, short sectnum)
{
    long i, j, ox, oy, x, y1, y2, twall, bwall;
    sectortype *sec;

    sec = &sector[sectnum];
    if (palookup[sec->ceilingpal] != current_palookup)
    {
        current_palookup = palookup[sec->ceilingpal];
        setpalookupaddress(current_palookup);
    }

    globalzd = sec->ceilingz - camera_z;
    if (globalzd > 0) return;
    /* Ceiling animation precedes the size and cache checks. */
    globalpicnum = sec->ceilingpicnum;
    if ((globalpicnum & ~(MAXTILES - 1)) != 0) globalpicnum = 0;
    if ((picanm[globalpicnum] & 192) != 0)
        globalpicnum += animateoffs((short)globalpicnum, sectnum);
    if ((tilesizx[globalpicnum] <= 0) || (tilesizy[globalpicnum] <= 0)) return;

    if (waloff[globalpicnum] == 0) loadtile(globalpicnum);
    globalbufplc = waloff[globalpicnum];
    setgotpic(globalpicnum);

    globalshade = (long)sec->ceilingshade;
    globvis = base_plane_visibility;
    if (sec->visibility != 0) globvis = mulscale4(globvis, (long)((unsigned char)(sec->visibility + 16)));
    globalorientation = (long)sec->ceilingstat;

    if ((globalorientation & 64) == 0)
    {
        globalx1 = view_ray_y; globalx2 = view_ray_y;
        globaly1 = view_ray_x; globaly2 = view_ray_x;
        globalxpanning = (camera_x << 20);
        globalypanning = -(camera_y << 20);
    }
    else
    {
        /* Wall-aligned texture coordinates use the first edge as an axis. */
        j = sec->wallptr;
        ox = wall[wall[j].point2].x - wall[j].x;
        oy = wall[wall[j].point2].y - wall[j].y;
        i = nsqrtasm(ox*ox + oy*oy);
        if (i == 0)
            i = 1024;
        else
            i = 1048576 / i;
        globalx1 = mulscale10(dmulscale10(ox, view_ray_y, -oy, view_ray_x), i);
        globaly1 = mulscale10(dmulscale10(ox, view_ray_x, oy, view_ray_y), i);
        globalx2 = -globalx1;
        globaly2 = -globaly1;

        ox = ((wall[j].x - camera_x) << 6); oy = ((wall[j].y - camera_y) << 6);
        i = dmulscale14(oy, view_ray_x, -ox, view_ray_y);
        j = dmulscale14(ox, view_ray_x, oy, view_ray_y);
        ox = i; oy = j;
        globalxpanning = globalx1*ox - globaly1*oy;
        globalypanning = globaly2*ox + globalx2*oy;
    }
    tile_x_shift = (8-(picsiz[globalpicnum] & 15));
    tile_y_shift = (8-(picsiz[globalpicnum] >> 4));
    if (globalorientation & 8) { tile_x_shift++; tile_y_shift++; }

    if ((globalorientation & 0x4) > 0)
    {
        i = globalxpanning; globalxpanning = globalypanning; globalypanning = i;
        i = globalx2; globalx2 = -globaly1; globaly1 = -i;
        i = globalx1; globalx1 = globaly2; globaly2 = i;
    }
    if ((globalorientation & 0x10) > 0)
    {
        globalx1 = -globalx1;
        globaly1 = -globaly1;
        globalxpanning = -globalxpanning;
    }
    if ((globalorientation & 0x20) > 0)
    {
        globalx2 = -globalx2;
        globaly2 = -globaly2;
        globalypanning = -globalypanning;
    }
    globalx1 <<= tile_x_shift; globaly1 <<= tile_x_shift;
    globalx2 <<= tile_y_shift; globaly2 <<= tile_y_shift;
    globalxpanning <<= tile_x_shift; globalypanning <<= tile_y_shift;
    globalxpanning += (((long)sec->ceilingxpanning) << 24);
    globalypanning += (((long)sec->ceilingypanning) << 24);
    globaly1 = (-globalx1 - globaly1) * half_view_width;
    globalx2 = (globalx2 - globaly2) * half_view_width;

    sethlinesizes(picsiz[globalpicnum] & 15, picsiz[globalpicnum] >> 4, globalbufplc);

    y1 = upper_plane_edge[x1]; y2 = y1;
    /* Open and close horizontal spans as the column limits change. */
    for (x = x1; x <= x2; x++)
    {
        twall = upper_plane_edge[x] - 1;
        bwall = min(upper_clip_edge[x], lower_clip_edge[x]);
        if (twall < bwall - 1)
        {
            if (twall >= y2)
            {
                while (y1 < y2 - 1) hline(x - 1, ++y1);
                y1 = twall;
            }
            else
            {
                while (y1 < twall) hline(x - 1, ++y1);
                while (y1 > twall) lastx[y1--] = x;
            }
            while (y2 > bwall) hline(x - 1, --y2);
            while (y2 < bwall) lastx[y2++] = x;
        }
        else
        {
            while (y1 < y2 - 1) hline(x - 1, ++y1);
            if (x == x2) break;
            y1 = upper_plane_edge[x + 1]; y2 = y1;
        }
    }
    while (y1 < y2 - 1) hline(x2, ++y1);
    faketimerhandler();
}

void florscan(long x1, long x2, short sectnum)
{
    long i, j, ox, oy, x, y1, y2, twall, bwall;
    sectortype *sec;

    sec = &sector[sectnum];
    if (palookup[sec->floorpal] != current_palookup)
    {
        current_palookup = palookup[sec->floorpal];
        setpalookupaddress(current_palookup);
    }

    globalzd = camera_z - sec->floorz;
    if (globalzd > 0) return;
    /* The floor marks the base tile before testing size and animation. */
    globalpicnum = sec->floorpicnum;
    if ((globalpicnum & ~(MAXTILES - 1)) != 0) globalpicnum = 0;
    setgotpic(globalpicnum);
    if ((tilesizx[globalpicnum] <= 0) || (tilesizy[globalpicnum] <= 0)) return;
    if (picanm[globalpicnum] & 192) globalpicnum += animateoffs((short)globalpicnum, (short)sectnum);

    if (waloff[globalpicnum] == 0) loadtile(globalpicnum);
    globalbufplc = waloff[globalpicnum];

    globalshade = (long)sec->floorshade;
    globvis = base_plane_visibility;
    if (sec->visibility != 0) globvis = mulscale4(globvis, (long)((unsigned char)(sec->visibility + 16)));
    globalorientation = (long)sec->floorstat;

    if ((globalorientation & 64) == 0)
    {
        globalx1 = view_ray_y; globalx2 = view_ray_y;
        globaly1 = view_ray_x; globaly2 = view_ray_x;
        globalxpanning = (camera_x << 20);
        globalypanning = -(camera_y << 20);
    }
    else
    {
        /* Wall-aligned texture coordinates use the first edge as an axis. */
        j = sec->wallptr;
        ox = wall[wall[j].point2].x - wall[j].x;
        oy = wall[wall[j].point2].y - wall[j].y;
        i = nsqrtasm(ox*ox + oy*oy);
        if (i == 0)
            i = 1024;
        else
            i = 1048576 / i;
        globalx1 = mulscale10(dmulscale10(ox, view_ray_y, -oy, view_ray_x), i);
        globaly1 = mulscale10(dmulscale10(ox, view_ray_x, oy, view_ray_y), i);
        globalx2 = -globalx1;
        globaly2 = -globaly1;

        ox = ((wall[j].x - camera_x) << 6); oy = ((wall[j].y - camera_y) << 6);
        i = dmulscale14(oy, view_ray_x, -ox, view_ray_y);
        j = dmulscale14(ox, view_ray_x, oy, view_ray_y);
        ox = i; oy = j;
        globalxpanning = globalx1*ox - globaly1*oy;
        globalypanning = globaly2*ox + globalx2*oy;
    }
    tile_x_shift = (8-(picsiz[globalpicnum] & 15));
    tile_y_shift = (8-(picsiz[globalpicnum] >> 4));
    if (globalorientation & 8) { tile_x_shift++; tile_y_shift++; }

    if ((globalorientation & 0x4) > 0)
    {
        i = globalxpanning; globalxpanning = globalypanning; globalypanning = i;
        i = globalx2; globalx2 = -globaly1; globaly1 = -i;
        i = globalx1; globalx1 = globaly2; globaly2 = i;
    }
    if ((globalorientation & 0x10) > 0)
    {
        globalx1 = -globalx1;
        globaly1 = -globaly1;
        globalxpanning = -globalxpanning;
    }
    if ((globalorientation & 0x20) > 0)
    {
        globalx2 = -globalx2;
        globaly2 = -globaly2;
        globalypanning = -globalypanning;
    }
    globalx1 <<= tile_x_shift; globaly1 <<= tile_x_shift;
    globalx2 <<= tile_y_shift; globaly2 <<= tile_y_shift;
    globalxpanning <<= tile_x_shift; globalypanning <<= tile_y_shift;
    globalxpanning += (((long)sec->floorxpanning) << 24);
    globalypanning += (((long)sec->floorypanning) << 24);
    globaly1 = (-globalx1 - globaly1) * half_view_width;
    globalx2 = (globalx2 - globaly2) * half_view_width;

    sethlinesizes(picsiz[globalpicnum] & 15, picsiz[globalpicnum] >> 4, globalbufplc);

    y1 = max(lower_plane_edge[x1], upper_plane_edge[x1]); y2 = y1;
    /* Open and close horizontal spans as the column limits change. */
    for (x = x1; x <= x2; x++)
    {
        twall = max(lower_plane_edge[x], upper_plane_edge[x]) - 1;
        bwall = lower_clip_edge[x];
        if (twall < bwall - 1)
        {
            if (twall >= y2)
            {
                while (y1 < y2 - 1) hline(x - 1, ++y1);
                y1 = twall;
            }
            else
            {
                while (y1 < twall) hline(x - 1, ++y1);
                while (y1 > twall) lastx[y1--] = x;
            }
            while (y2 > bwall) hline(x - 1, --y2);
            while (y2 < bwall) lastx[y2++] = x;
        }
        else
        {
            while (y1 < y2 - 1) hline(x - 1, ++y1);
            if (x == x2) break;
            y1 = max(lower_plane_edge[x + 1], upper_plane_edge[x + 1]); y2 = y1;
        }
    }
    while (y1 < y2 - 1) hline(x2, ++y1);
    faketimerhandler();
}
