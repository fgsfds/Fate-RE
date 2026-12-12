/* Prepare directional frames, interpolated positions, and sector shade before rendering. */
typedef struct {
    long x, y, z;
    short cstat, tile;
    signed char shade;
    unsigned char palette, clip_distance, unused, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sector, status, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} ViewSprite;
typedef struct { long x, y, z; } Position;
typedef struct {
    short first_wall, wall_count;
    long ceiling_z, floor_z;
    short ceiling_flags;
    short floor_flags, ceiling_tile, ceiling_slope;
    signed char ceiling_shade;
    unsigned char ceiling_palette, ceiling_xpan, ceiling_ypan;
    short floor_tile, floor_slope;
    signed char floor_shade;
    unsigned char floor_palette, floor_xpan, floor_ypan, visibility, unused;
    short lotag, hitag, extra;
} ViewSector;

extern ViewSprite tsprite[];
extern ViewSector sector[];
extern unsigned long picanm[];
extern signed char frame_status_mask[];
extern Position sprite_old_positions[];
extern long smoothratio, spritesortcnt;
extern unsigned long processed_frame_count;
extern int getangle(long, long);

/* Empty constraints keep the live C operands in the original Watcom registers. */
extern long in_eax(long);
#pragma aux in_eax = "" parm nomemory [eax] value [eax] modify exact nomemory [];
extern long in_ebx(long);
#pragma aux in_ebx = "" parm nomemory [ebx] value [ebx] modify exact nomemory [];
extern long in_ecx(long);
#pragma aux in_ecx = "" parm nomemory [ecx] value [ecx] modify exact nomemory [];
extern long in_edx(long);
#pragma aux in_edx = "" parm nomemory [edx] value [edx] modify exact nomemory [];
extern long in_edi(long);
#pragma aux in_edi = "" parm nomemory [edi] value [edi] modify exact nomemory [];
extern short in_dx(short);
#pragma aux in_dx = "" parm nomemory [dx] value [dx] modify exact nomemory [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = "" parm nomemory [cl] value [cl] modify exact nomemory [];
extern unsigned char in_bl(unsigned char);
#pragma aux in_bl = "" parm nomemory [bl] value [bl] modify exact nomemory [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm nomemory [al] value [al] modify exact nomemory [];
extern unsigned char in_bh(unsigned char);
#pragma aux in_bh = "" parm nomemory [bh] value [bh] modify exact nomemory [];

/* klabs and mulscale16 from Build Engine & Tools, Copyright (c) 1993-1997
   Ken Silverman. Used under the Build source code license. */
extern long klabs(long);
#pragma aux klabs = "test eax,eax" "jns skipnegate" "neg eax" "skipnegate:" parm nomemory [eax] value [eax] modify exact [eax];
extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] value [eax] modify exact [eax edx];

#define DIFFERENCE(a, b) ((long)((unsigned long)(a) - (b)))
#define INTERPOLATE(field, reg) do { \
    prior = reg(old->field); \
    delta = DIFFERENCE(s->field, prior); \
    s->field = prior; \
    if (delta) \
        s->field = (long)((unsigned long)s->field + mulscale16(delta, fraction)); \
} while (0)

void update_sprite_view(long camera_x, long camera_y)
{
    ViewSprite *s;
    Position *old;
    long i, direction, phase, fraction, delta, angle, owner, status, prior, mode;
    unsigned char frames;
    signed char shade;
    long room, view_x, view_y, tile, anim, owner_stride;

    for (i = 0, s = tsprite; i < spritesortcnt; ++i, ++s) {
        /* Only directional base tiles use the mirrored five-view layout. */
        switch (s->tile) {
        case 2767: case 2762: case 2757: case 2752: case 2747: case 2742:
        case 2737: case 2732: case 2727: case 2707: case 2677: case 2672:
        case 2657: case 2652: case 2647: case 2642: case 2637: case 2632:
        case 2627: case 2622: case 2617: case 2597: case 2567: case 2562:
        case 2533: case 2528: case 2523: case 2518: case 2513: case 2493:
        case 2488: case 2441: case 2411: case 2406: case 2391: case 2386:
        case 2381: case 2376: case 2371: case 2366: case 2361: case 2356:
        case 2351: case 2331: case 2301: case 2296: case 843: case 838:
        case 833: case 785: case 766: case 165:
            view_y = in_edi(camera_y);
            tile = in_eax(s->tile);
            view_x = in_ebx(camera_x);
            anim = in_eax((long)picanm[tile]);
            view_y = DIFFERENCE(in_edx(s->y), view_y);
            frames = in_cl((unsigned char)anim);
            angle = in_edx(getangle(DIFFERENCE(s->x, view_x), view_y));
            direction = in_eax(((s->angle + 3200 - angle) & 2047) >> 8);
            direction &= 7;
            frames &= 63;
            frames = in_cl(frames) + 1;
            if (direction <= 4) {
                s->tile += direction * frames;
                s->cstat &= ~4;
            } else {
                s->tile += frames * (8 - direction);
                s->cstat |= 4;
            }
            break;
        }

        mode = frame_status_mask[s->status];
        if (mode >= 0) {
            /* Each saved position contains three longs. Watcom forms the
               byte offset as (4 * owner - owner) * sizeof(long). */
            owner = s->owner;
            owner_stride = in_ecx(owner * 4);
            phase = (long)processed_frame_count;
            old = (Position *)((char *)sprite_old_positions + (owner_stride - owner) * sizeof(long));
            phase = in_edx(DIFFERENCE(phase, owner));

            /* The frame status table supplies only -1 or the five masks below. */
            switch (mode) {
            case 0: fraction = smoothratio; break;
            case 1: fraction = (smoothratio >> 1) + ((phase & 1) << 15); break;
            case 3: fraction = (smoothratio >> 2) + ((phase & 3) << 14); break;
            case 7: fraction = (smoothratio >> 3) + ((phase & 7) << 13); break;
            case 15: fraction = (smoothratio >> 4) + ((phase & 15) << 12); break;
            }
            INTERPOLATE(x, in_edi);
            INTERPOLATE(y, in_ebx);
            INTERPOLATE(z, in_edx);
        }

        /* Clear translucency for nearby sprites in these four lists. */
        status = s->status;
        if (status == 3 || status == 4 || status == 5 || status == 7) {
            if (klabs(DIFFERENCE(camera_x, s->x)) < 256 &&
                klabs(DIFFERENCE(camera_y, s->y)) < 256)
                s->cstat &= ~2;
        }

        room = s->sector;
        shade = s->shade + 6;
        s->shade = shade;
        if (in_edx((short)(in_dx(sector[room].ceiling_flags) & 1)))
            s->shade = in_cl(in_bl(shade)) + sector[room].ceiling_shade;
        else
            s->shade = in_bh(shade) + in_al(sector[room].floor_shade);
    }
}
