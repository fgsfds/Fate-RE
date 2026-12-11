/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern short numpalookups;
extern unsigned char *palookup[];
extern unsigned char palette[], palette_lock, palette_loaded;

extern void finish_palookup(void);
#pragma aux finish_palookup aborts modify exact [];
extern void done_palookup(void);
#pragma aux done_palookup aborts modify exact [];
extern long getclosestcol(long r, long g, long b);
#pragma aux getclosestcol parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern long engine_malloc(long length);
#pragma aux engine_malloc parm [eax] value [eax] modify exact [eax];
extern void allocache(void *slot, long length, void *lock);
#pragma aux allocache parm [eax] [edx] [ebx] modify exact [eax ebx edx];

/* Preserve the remap pointer and the low-byte tint fields in the historical frame. */
extern void begin_palookup(long slot, const unsigned char *remap, int r, int g);
#pragma aux begin_palookup = "push esi" "push edi" "push ebp" "sub esp,18h" \
    "mov ebp,eax" "mov [esp+0ch],edx" "mov [esp+14h],bl" "mov [esp+10h],cl" \
    parm [eax] [edx] [ebx] [ecx] modify exact [];
/* Empty ABI contracts for the pointer-table byte index. */
extern unsigned long current_palookup_slot(void);
#pragma aux current_palookup_slot = value [ebp] modify exact [];
extern void set_palookup_slot(unsigned long);
#pragma aux set_palookup_slot = "" parm [ecx] modify exact [];
extern long palookup_slot(void);
#pragma aux palookup_slot = value [ecx] modify exact [];
extern long current_shade_count(void);
#pragma aux current_shade_count = "movsx eax,numpalookups" value [eax] modify exact [eax];
/* The failed-allocation path uses the same registers as allocache. */
extern void set_palette_cache_slot(void *);
#pragma aux set_palette_cache_slot = "" parm [eax] modify exact [];
extern void set_palette_cache_size(long);
#pragma aux set_palette_cache_size = "" parm [edx] modify exact [];
extern void set_palette_cache_lock(void *);
#pragma aux set_palette_cache_lock = "" parm [ebx] modify exact [];
extern void *palette_cache_slot(void);
#pragma aux palette_cache_slot = value [eax] modify exact [];
extern long palette_cache_size(void);
#pragma aux palette_cache_size = value [edx] modify exact [];
extern void *palette_cache_lock(void);
#pragma aux palette_cache_lock = value [ebx] modify exact [];
/* The build flag is checked in place before jumping to frame cleanup. */
extern void require_palette_generation(void);
#pragma aux require_palette_generation = "cmp byte ptr [esp+2ch],0" "je done_palookup" modify exact [];
extern long load_red_green_tints(void);
#pragma aux load_red_green_tints = "movsx eax,byte ptr [esp+14h]" "movsx edx,byte ptr [esp+10h]" value [eax] modify exact [eax edx];
extern long load_blue_tint(void);
#pragma aux load_blue_tint = "movsx edx,byte ptr [esp+28h]" value [edx] modify exact [edx];
extern long channel_edx(void);
#pragma aux channel_edx = value [edx] modify exact [];
extern long channel_ebx(void);
#pragma aux channel_ebx = value [ebx] modify exact [];
extern long validate_tint(long mask);
#pragma aux validate_tint = "or dl,3fh" parm [edx] value [edx] modify exact [edx];
extern long channel_eax(void);
#pragma aux channel_eax = value [eax] modify exact [];
extern void begin_plain_remap(void);
#pragma aux begin_plain_remap = "mov [esp+8],eax" modify exact [];
/* Only the existing frame reads remain instructions; table indexing is C. */
extern unsigned long saved_plain_remap_address(void);
#pragma aux saved_plain_remap_address = "mov eax,[esp+0ch]" value [eax] modify exact [eax];
extern unsigned long saved_plain_column(void);
#pragma aux saved_plain_column = "mov eax,[esp+8]" value [eax] modify exact [eax];
extern unsigned long plain_remap_address(void);
#pragma aux plain_remap_address = value [eax] modify exact [];
extern void set_plain_remap_address(unsigned long);
#pragma aux set_plain_remap_address = "" parm [eax] modify exact [];
extern unsigned long plain_column_register(void);
#pragma aux plain_column_register = value [ecx] modify exact [];
extern long current_plain_slot(void);
#pragma aux current_plain_slot = value [ebp] modify exact [];
extern unsigned long retain_plain_base(unsigned long);
#pragma aux retain_plain_base = "" parm [edi] value [edi] modify exact [];
extern unsigned long retain_plain_output_base(unsigned long);
#pragma aux retain_plain_output_base = "" parm [esi] value [esi] modify exact [];
extern void set_plain_source_index(unsigned char);
#pragma aux set_plain_source_index = "" parm [cl] modify exact [];
/* Empty register contracts keep the strided copy in the historical registers.
   Integer addresses allow the final stride past the allocated shade table. */
extern unsigned long plain_source_address(void);
#pragma aux plain_source_address = value [ecx] modify exact [];
extern void set_plain_source_address(unsigned long);
#pragma aux set_plain_source_address = "" parm [ecx] modify exact [];
extern unsigned long plain_output_address(void);
#pragma aux plain_output_address = value [esi] modify exact [];
extern void set_plain_output_address(unsigned long);
#pragma aux set_plain_output_address = "" parm [esi] modify exact [];
extern void set_plain_shade(long);
#pragma aux set_plain_shade = "" parm [edi] modify exact [];
extern unsigned char plain_pixel(unsigned char);
#pragma aux plain_pixel = "" parm [al] value [al] modify exact [];
extern unsigned char *palookup_output(void);
#pragma aux palookup_output = value [esi] modify exact [];
extern long active_plain_shade(void);
#pragma aux active_plain_shade = value [edi] modify exact [];
extern void next_palookup_index(void);
#pragma aux next_palookup_index = "inc dword ptr [esp+8]" modify exact [];
extern long remap_column_index(void);
#pragma aux remap_column_index = "mov ecx,[esp+8]" value [ecx] modify exact [ecx];

extern long tint_ebx(long);
#pragma aux tint_ebx = parm [ebx] value [ebx] modify exact [];
extern void save_shade_index(long);
#pragma aux save_shade_index = "mov [esp+8],ebx" parm [ebx] modify exact [];
extern long tinted_shade_index(void);
#pragma aux tinted_shade_index = "mov edi,[esp+8]" value [edi] modify exact [edi];
extern short tint_shade_count(void);
#pragma aux tint_shade_count = "mov ax,numpalookups" value [ax] modify exact [ax];
extern void set_tint_fraction(long shade, long count);
#pragma aux set_tint_fraction = "mov edx,eax" "sar edx,10h" "shl eax,10h" "idiv ebx" "mov ebp,eax" "xor edi,edi" \
    parm [eax] [ebx] modify exact [eax edx edi];
extern long tinted_color_index(void);
#pragma aux tinted_color_index = value [edi] modify exact [];
extern long tint_eax(long);
#pragma aux tint_eax = parm [eax] value [eax] modify exact [];
extern long tint_edx(long);
#pragma aux tint_edx = parm [edx] value [edx] modify exact [];
extern long tint_ecx(long);
#pragma aux tint_ecx = parm [ecx] value [ecx] modify exact [];
extern long tint_fraction(void);
#pragma aux tint_fraction = "mov ebx,ebp" value [ebx] modify exact [ebx];
extern long scale_channel(long delta, long fraction);
#pragma aux scale_channel = "imul ebx" "shrd eax,edx,10h" parm [eax] [ebx] value [eax] modify exact [eax edx];
extern long remapped_index(void);
#pragma aux remapped_index = "mov eax,[esp+0ch]" "mov al,[edi+eax*1]" value [eax] modify exact [eax];
extern long blue_target(long source);
#pragma aux blue_target = "mov [esp],eax" "movsx eax,byte ptr [esp+28h]" parm [eax] value [eax] modify exact [eax];
extern long saved_blue(void);
#pragma aux saved_blue = "mov edx,[esp]" value [edx] modify exact [edx];
extern long green_delta(long source);
#pragma aux green_delta = "mov [esp+4],eax" "movsx eax,byte ptr [esp+10h]" "sub eax,[esp+4]" parm [eax] value [eax] modify exact [eax];
extern void save_blue_result(long blue);
#pragma aux save_blue_result = "mov [esp],edx" parm [edx] modify exact [];
extern long saved_green(void);
#pragma aux saved_green = "mov edx,[esp+4]" value [edx] modify exact [edx];
extern long red_target(long green);
#pragma aux red_target = "mov cl,[ecx]" "mov [esp+4],edx" "movsx eax,byte ptr [esp+14h]" parm [edx] value [eax] modify exact [eax ecx];
extern void load_blended_channels(void);
#pragma aux load_blended_channels = "mov ebx,[esp]" "mov edx,[esp+4]" modify exact [ebx edx];
extern void advance_color(long red);
#pragma aux advance_color = "inc edi" parm [eax] modify exact [edi];
extern long tinted_red(void);
#pragma aux tinted_red = value [eax] modify exact [];
extern long tinted_green(void);
#pragma aux tinted_green = value [edx] modify exact [];
extern long tinted_blue(void);
#pragma aux tinted_blue = value [ebx] modify exact [];
extern void discard_palette_frame(void);
#pragma aux discard_palette_frame = "add esp,18h" modify exact [];
#pragma aux makepalookup modify exact [eax ebx ecx edx esi edi];

void makepalookup(long slot, const unsigned char *remap, int r, int g, int b, int build)
{
    long value, shade;
    unsigned char pixel;

    begin_palookup(slot, remap, r, g);
    if (!palette_loaded)
        goto done;
    set_palookup_slot(current_palookup_slot() * 4UL);
    if (!*(unsigned char **)((unsigned char *)palookup + palookup_slot())) {
        value = engine_malloc((long)((unsigned long)current_shade_count() << 8));
        *(unsigned char **)((unsigned char *)palookup + palookup_slot()) = (unsigned char *)value;
        if (!value) {
            set_palette_cache_slot(palookup);
            set_palette_cache_size((long)numpalookups);
            set_palette_cache_lock(&palette_lock);
            set_palette_cache_size((long)((unsigned long)palette_cache_size() << 8));
            set_palette_cache_slot((unsigned char *)palette_cache_slot() + palookup_slot());
            allocache(palette_cache_slot(), palette_cache_size(), palette_cache_lock());
        }
    }
    require_palette_generation();
    /* Each signed tint must fit in six bits. Keep the unmodified mask for
     * the zero-tint shortcut and the plain remap's initial column. */
    value = load_red_green_tints();
    value = tint_eax(value | channel_edx());
    value = tint_eax(value | load_blue_tint());
    if (validate_tint(value) != 63)
        goto done;
    if (channel_eax())
        goto tinted;

    /* An untinted remap copies the matching columns from the base shade table. */
    begin_plain_remap();
    goto check_remap_column;
    do {
        {
            unsigned long remap_address = saved_plain_remap_address();
            unsigned long source_base = retain_plain_base((unsigned long)palookup[0]);
            unsigned long output_base, column;
            set_plain_remap_address(remap_address + plain_column_register());
            /* CL receives the remap byte after the full source index is zeroed. */
            set_plain_source_address(0UL);
            output_base = retain_plain_output_base((unsigned long)palookup[current_plain_slot()]);
            set_plain_source_index(*(unsigned char *)plain_remap_address());
            column = saved_plain_column();
            set_plain_source_address(plain_source_address() + source_base);
            set_plain_output_address(output_base + column);
            set_plain_shade(0);
        }
        goto check_remap_shade;
        do {
            set_plain_shade(active_plain_shade() + 1);
            pixel = plain_pixel(*(unsigned char *)plain_source_address());
            set_plain_source_address(plain_source_address() + 256UL);
            *(unsigned char *)plain_output_address() = pixel;
            set_plain_output_address(plain_output_address() + 256UL);
check_remap_shade:;
        } while (active_plain_shade() < current_shade_count());
        next_palookup_index();
check_remap_column:;
    } while (remap_column_index() < 256);
    goto done;

tinted:
    /* Each shade interpolates the remapped color toward the tint in 16.16. */
    value = tint_ebx(0);
    set_plain_output_address((unsigned long)palookup[current_palookup_slot()]);
    save_shade_index(value);
    goto check_tinted_shade;
    do {
        value = tint_ebx(tint_shade_count());
        set_tint_fraction(shade, value);
        goto check_tinted_color;
        do {
            long index, offset, source, target, delta, fraction, blue, green;
            unsigned char *rgb;

            index = tint_eax(remapped_index() & 255);
            offset = tint_ecx(index);
            offset = tint_ecx(offset << 2);
            offset = tint_ecx(offset - index);
            rgb = (unsigned char *)tint_ecx((long)(palette + offset));

            target = blue_target(rgb[2]);
            /* EDX holds the original blue until the signed multiply. */
            saved_blue();
            fraction = tint_fraction();
            delta = scale_channel(target - channel_edx(), fraction);
            blue = tint_edx(saved_blue() + delta);

            delta = green_delta(rgb[1]);
            fraction = tint_fraction();
            save_blue_result(blue);
            delta = scale_channel(delta, fraction);
            green = tint_edx(saved_green() + delta);

            /* The green multiply leaves the 16.16 fraction in EBX. */
            target = red_target(green);
            source = tint_ecx(plain_source_address() & 255);
            scale_channel(target - source, channel_ebx());
            load_blended_channels();
            advance_color(channel_eax() + source);
            pixel = (unsigned char)getclosestcol(tinted_red(), tinted_green(), tinted_blue());
            *palookup_output() = pixel;
            set_plain_output_address(plain_output_address() + 1);
check_tinted_color:;
        } while (tinted_color_index() < 256);
        next_palookup_index();
check_tinted_shade:
        shade = tinted_shade_index();
    } while (current_shade_count() > shade);
done:
    discard_palette_frame();
    finish_palookup();
}
