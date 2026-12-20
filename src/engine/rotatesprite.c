/* "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman.
 * Ken Silverman's official web site: http://www.advsys.net/ken
 * See BUILDLIC.TXT. Modified from Ken Silverman's original release.
 *
 * Bundled Watcom 10.5 version of the queue in rotated_sprite.c.
 * Unsigned mask results retain the full-width tests in this compiler.
 */
typedef struct {
    long x, y, zoom;
    short angle, tile;
    signed char shade;
    unsigned char palette, flags, pages;
    long left, top, right, bottom;
} permanent_sprite;

extern long picanm[];
extern short tilesizx[], tilesizy[];
extern long display_page_count, permanent_sprite_head, permanent_sprite_tail;
extern permanent_sprite permanent_sprite_queue[];
extern unsigned char permanent_sprite_phase;
extern unsigned char draw_single_page_sprite;

extern long animateoffs(short tile, short clock_offset);
extern void draw_rotated_sprite(long x, long y, long zoom, short angle,
                                short tile, signed char shade, unsigned char palette,
                                unsigned char flags, long left, long top, long right, long bottom);

void rotatesprite(long x, long y, long zoom, short angle,
                  short tile, signed char shade, unsigned char palette,
                  unsigned char flags, long left, long top, long right, long bottom)
{
    long index;
    permanent_sprite *slot, *prior;

    if (left > right || top > bottom)
        return;
    if (zoom <= 16)
        return;
    if (picanm[tile] & 192)
        tile += animateoffs(tile, -16384);
    if (tilesizx[tile] <= 0 || tilesizy[tile] <= 0)
        return;

    draw_rotated_sprite(x, y, zoom, angle, tile, shade, palette, flags, left, top, right, bottom);

    if ((unsigned)(flags & 128) == 0)
        return;
    if (display_page_count >= 2) {
        slot = &permanent_sprite_queue[permanent_sprite_tail];
        slot->x = x;
        slot->y = y;
        slot->zoom = zoom;
        slot->angle = angle;
        slot->tile = tile;
        slot->shade = shade;
        slot->palette = palette;
        slot->flags = flags;
        /* The high bit stores the drawing phase, the low seven count pages. */
        slot->pages = display_page_count + ((permanent_sprite_phase & 1) << 7);
        slot->left = left;
        slot->top = top;
        slot->right = right;
        slot->bottom = bottom;

        /* A covering sprite can retire queued copies of the same geometry. */
        if ((unsigned)(flags & 64)) {
            for (index = permanent_sprite_head; index != permanent_sprite_tail;
                 index = (index + 1) & 511) {
                prior = &permanent_sprite_queue[index];
                if ((unsigned)(prior->pages & 127) == 0)
                    continue;
                if (prior->x != slot->x || prior->y != slot->y ||
                    prior->zoom != slot->zoom || prior->angle != slot->angle)
                    continue;
                if (tilesizx[prior->tile] > tilesizx[slot->tile] ||
                    tilesizy[prior->tile] > tilesizy[slot->tile])
                    continue;
                if (prior->left < slot->left || prior->top < slot->top ||
                    prior->right > slot->right || prior->bottom > slot->bottom)
                    continue;
                prior->pages = 0;
            }
        }
        permanent_sprite_tail = (permanent_sprite_tail + 1) & 511;
    } else {
        draw_single_page_sprite = 1;
    }
}
