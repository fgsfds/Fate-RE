/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

typedef struct {
    long x, y, zoom;
    short angle, tile;
    unsigned char shade, palette, flags, pages;
    long left, top, right, bottom;
} permanent_sprite;

extern long picanm[];
extern short tilesizx[], tilesizy[];
extern long display_page_count, permanent_sprite_head;
extern volatile long permanent_sprite_tail;
extern permanent_sprite permanent_sprite_queue[];
extern unsigned char permanent_sprite_phase, draw_single_page_sprite;

extern void end_rotated_sprite(void);
#pragma aux end_rotated_sprite aborts modify exact [];
extern long animateoffs(long tile, long clock_offset);
#pragma aux animateoffs parm [eax] [edx] value [eax] modify exact [eax edx];
extern void draw_rotated_sprite(void);
#pragma aux draw_rotated_sprite modify exact [eax ebx ecx edx];

extern void begin_rotated_sprite(long x, long y, long zoom, long angle);
#pragma aux begin_rotated_sprite = "push esi" "push edi" "push ebp" "sub esp,4" \
    "mov ebp,eax" "mov edi,edx" "mov esi,ebx" "mov [esp],ecx" \
    parm [eax] [edx] [ebx] [ecx] modify exact [esi edi];
/* Keep the original direct branches to the frame cleanup. */
extern void require_visible_rotated_sprite(void);
#pragma aux require_visible_rotated_sprite = "mov eax,[esp+24h]" "cmp eax,[esp+2ch]" "jg end_rotated_sprite" \
    "mov eax,[esp+28h]" "cmp eax,[esp+30h]" "jg end_rotated_sprite" "cmp esi,10h" "jle end_rotated_sprite" modify exact [eax];
extern long rotation_tile(void);
#pragma aux rotation_tile = "movsx eax,word ptr [esp+14h]" value [eax] modify exact [eax];
extern long active_rotation_tile(void);
#pragma aux active_rotation_tile = value [eax] modify exact [];
extern void apply_tile_animation(long offset);
#pragma aux apply_tile_animation = "add [esp+14h],eax" parm [eax] modify exact [];
extern void require_rotated_tile_dimensions(void);
#pragma aux require_rotated_tile_dimensions = "movsx edx,word ptr [esp+14h]" "lea eax,[edx+edx]" \
    "cmp word ptr [eax+tilesizx],0" "jle end_rotated_sprite" "cmp word ptr [eax+tilesizy],0" "jle end_rotated_sprite" \
    modify exact [eax edx];
extern void push_draw_clip_bounds(void);
#pragma aux push_draw_clip_bounds = "mov ecx,[esp+30h]" "push ecx" "mov eax,[esp+30h]" "push eax" \
    "mov ebx,[esp+30h]" "push ebx" "mov ecx,[esp+30h]" "xor eax,eax" "push ecx" \
    modify exact [eax ebx ecx];
extern void push_draw_sprite_fields(void);
#pragma aux push_draw_sprite_fields = "mov al,[esp+30h]" "push eax" "xor eax,eax" \
    "mov al,[esp+30h]" "push eax" "movsx eax,byte ptr [esp+30h]" "mov ebx,esi" "push eax" \
    "movsx ecx,word ptr [esp+1ch]" "push edx" "mov eax,ebp" "mov edx,edi" modify exact [eax ebx ecx edx];
extern void require_permanent_rotation(void);
#pragma aux require_permanent_rotation = "mov al,[esp+20h]" "and al,80h" "and eax,0ffh" \
    "jz end_rotated_sprite" modify exact [eax];

/* Access the original argument frame and live geometry. */
extern long sprite_x(void);
#pragma aux sprite_x = value [ebp] modify exact [];
extern long sprite_y(void);
#pragma aux sprite_y = value [edi] modify exact [];
extern long sprite_zoom(void);
#pragma aux sprite_zoom = value [esi] modify exact [];
extern long sprite_angle(void);
#pragma aux sprite_angle = "mov eax,[esp]" value [eax] modify exact [eax];
extern long sprite_tile(void);
#pragma aux sprite_tile = "mov eax,[esp+20]" value [eax] modify exact [eax];
extern unsigned char sprite_shade(void);
#pragma aux sprite_shade = "mov al,[esp+24]" value [al] modify exact [al];
extern unsigned char sprite_palette(void);
#pragma aux sprite_palette = "mov al,[esp+28]" value [al] modify exact [al];
extern unsigned char sprite_flags(void);
#pragma aux sprite_flags = "mov al,[esp+32]" value [al] modify exact [al];
extern long sprite_left(void);
#pragma aux sprite_left = "mov eax,[esp+36]" value [eax] modify exact [eax];
extern long sprite_top(void);
#pragma aux sprite_top = "mov eax,[esp+40]" value [eax] modify exact [eax];
extern long sprite_right(void);
#pragma aux sprite_right = "mov eax,[esp+44]" value [eax] modify exact [eax];
extern long sprite_bottom(void);
#pragma aux sprite_bottom = "mov eax,[esp+48]" value [eax] modify exact [eax];
extern unsigned char scan_bit(unsigned char);
#pragma aux scan_bit = parm [al] value [al] modify exact [];
extern void retain_previous_sprite_pages(long pages);
#pragma aux retain_previous_sprite_pages = parm [ebx] modify exact [];
extern void finish_rotated_sprite(void);
#pragma aux finish_rotated_sprite = "add esp,4" "pop ebp" "pop edi" "pop esi" modify exact [];
#pragma aux rotatesprite modify exact [eax ebx ecx edx esi edi];

void rotatesprite(long x, long y, long zoom, long angle,
                  long tile, long shade, long palette, long flags,
                  long left, long top, long right, long bottom)
{
    long index, pages;
    permanent_sprite *slot;

    begin_rotated_sprite(x, y, zoom, angle);
    require_visible_rotated_sprite();
    if ((unsigned char)picanm[rotation_tile()] & 0xc0)
        apply_tile_animation(animateoffs(active_rotation_tile(), -16384L));
    require_rotated_tile_dimensions();
    push_draw_clip_bounds();
    push_draw_sprite_fields();
    draw_rotated_sprite();

    require_permanent_rotation();
    if (display_page_count < 2)
        goto single_page;
    {
        long saved_angle;
        unsigned char phase;

        slot = &permanent_sprite_queue[permanent_sprite_tail];
        slot->x = sprite_x();
        slot->y = sprite_y();
        saved_angle = sprite_angle();
        slot->zoom = sprite_zoom();
        slot->angle = (short)saved_angle;
        slot->tile = (short)sprite_tile();
        slot->shade = sprite_shade();
        slot->palette = sprite_palette();
        slot->flags = sprite_flags();
        /* The high bit stores the drawing phase, the low seven count pages. */
        phase = (permanent_sprite_phase & 1) << 7;
        slot->pages = (unsigned char)display_page_count + phase;
        slot->left = sprite_left();
        slot->top = sprite_top();
        slot->right = sprite_right();
        slot->bottom = sprite_bottom();
    }
    /* A covering sprite can retire older queued copies of the same geometry. */
    {
        long cover = scan_bit(sprite_flags() & 64);
        if (!cover)
            goto advance_tail;
    }
    for (index = permanent_sprite_head; index != permanent_sprite_tail;
         index = (index + 1) & 511) {
        permanent_sprite *prior = &permanent_sprite_queue[index];

        pages = prior->pages & 127;
        if (!pages)
            continue;
        retain_previous_sprite_pages(pages);
        if (prior->x != slot->x ||
            prior->y != slot->y ||
            prior->zoom != slot->zoom ||
            prior->angle != slot->angle)
            continue;
        if (tilesizx[prior->tile] > tilesizx[slot->tile] ||
            tilesizy[prior->tile] > tilesizy[slot->tile])
            continue;
        if (prior->left >= slot->left &&
            prior->top >= slot->top &&
            prior->right <= slot->right &&
            prior->bottom <= slot->bottom)
            prior->pages = 0;
    }
advance_tail:
    permanent_sprite_tail = (permanent_sprite_tail + 1) & 511;
    goto done;
single_page:
    draw_single_page_sprite = 1;
done:
    finish_rotated_sprite();
}
