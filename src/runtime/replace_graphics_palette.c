extern short adapter_class, palette_size, graphics_error, video_mode;
extern unsigned char graphics_active;
extern long read_previous_palette_entry(short index);
#pragma aux read_previous_palette_entry "read_palette_entry_" modify exact [eax];
/* Preserve the palette write call argument setup order. */
extern void write_palette_color_first(long rgb, short index);
#pragma aux write_palette_color_first "write_palette_entry_" parm [edx] [eax] modify exact [eax edx];
extern void upload_palette_for_mode(const long *colors, short count);
#pragma aux upload_palette_for_mode "upload_palette_entries_" modify exact [eax edx];

long replace_palette_entry(short index, long rgb)
{
    long previous;
    if (index < 0 || index >= palette_size) {
        graphics_error = -4;
        return -1;
    }
    if (adapter_class < 4) {
        graphics_error = -1;
        return -1;
    }
    previous = read_previous_palette_entry(index);
    write_palette_color_first(rgb, index);
    return previous;
}

long replace_palette(const long *colors)
{
    short count;
    if (adapter_class < 4 || video_mode == 7 || video_mode == 15) {
        graphics_error = -1;
        return 0;
    }
    if (graphics_active)
        count = palette_size;
    else
        count = 16;
    upload_palette_for_mode(colors, count);
    return -1;
}

extern long background_color;
extern unsigned char text_attribute;
extern long replace_palette_color_first(long color, short index);
#pragma aux replace_palette_color_first "replace_palette_entry_" parm [edx] [eax] modify exact [eax edx];
extern long find_legacy_palette_index(long color);
#pragma aux find_legacy_palette_index modify exact [eax];
/* CGA BIOS background-color service. */
extern void bios_set_background(int service, long index, int dx, int cx);
#pragma aux bios_set_background = "push bp" "int 10h" "pop bp" parm [eax] [ebx] [edx] [ecx] modify exact [eax ebx ecx edx];

long set_background_color(long color)
{
    long previous = background_color;
    background_color = color;
    if (graphics_active) {
        if (adapter_class == 2 && video_mode != 6)
            bios_set_background(0xb00, find_legacy_palette_index(color), 0, 0);
        else
            replace_palette_color_first(color, 0);
    } else {
        unsigned char index = find_legacy_palette_index(color) & 7;
        text_attribute &= 0x8f;
        text_attribute |= index << 4;
    }
    return previous;
}

/* Keep the fallback loop palette pointer in its original register. */
extern const long *colors_in_ebx(const long *colors);
#pragma aux colors_in_ebx = "" parm [ebx] value [ebx] modify exact [];
/* The compiler treats ECX as scratch during the fallback loop. */
extern void write_palette_fallback(short index, long rgb);
#pragma aux write_palette_fallback "write_palette_entry_" modify exact [eax edx ecx];
extern short upload_bios_palette(const long *colors, short count);
#pragma aux upload_bios_palette modify exact [eax edx];

#pragma aux upload_palette_entries modify exact [eax edx ecx];
void upload_palette_entries(const long *colors, short count)
{
    short i;
    colors = colors_in_ebx(colors);
    if (adapter_class != 5 && upload_bios_palette(colors, count))
        return;
    for (i = 0; i < count; i++)
        write_palette_fallback(i, colors[i]);
}

/* The fallback path preserves the color carried in EBX. */
extern long incoming_palette_value(void);
#pragma aux incoming_palette_value = value [ebx] modify exact [];
extern long palette_value_in_ebx(long value);
#pragma aux palette_value_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned short read_dac_pair(int service, short index);
#pragma aux read_dac_pair = "push ebp" "int 10h" "pop ebp" "xchg ch,cl" parm [eax] [ebx] value [cx] modify exact [eax ebx ecx edx];
/* DH still holds red after the BIOS call. Keep the original MOV AL,DH
 * direction bit since Watcom's assembler selects the other encoding. */
extern long pack_dac_red(long pair);
#pragma aux pack_dac_red = 0x8a 0xc6 parm [eax] value [eax] modify exact [eax];

long read_palette_entry(short index)
{
    long rgb;
    unsigned short adapter;

    rgb = palette_value_in_ebx(incoming_palette_value());
    adapter = (unsigned short)adapter_class;
    switch (adapter) {
    case 4:
    case 6:
    case 7:
        rgb = pack_dac_red((long)read_dac_pair(0x1015, index) << 8);
        break;
    case 5:
        rgb = 0;
        break;
    }
    return palette_value_in_ebx(rgb);
}

/* The empty pragmas bind C values to registers without adding instructions.
 * Keep RGB in EAX for the legacy search and index in ECX across both paths.
 * DX, SI and DI carry red, green and blue until the BIOS request is known. */
extern int index_in_ecx(int n);
#pragma aux index_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned short word_in_bx(unsigned short value);
#pragma aux word_in_bx = "" parm [bx] value [bx] modify exact [];
extern unsigned short palette_channels(unsigned short red, unsigned short green, unsigned int blue,
                                       unsigned short adapter, long original, int index);
#pragma aux palette_channels = "" parm [dx] [si] [edi] [bx] [eax] [ecx] value [bx] modify exact [eax ebx ecx edx esi edi];
extern long packed_palette_rgb(void);
#pragma aux packed_palette_rgb = value [eax] modify exact [];
extern const unsigned char ega_component_bits[];

extern void dac_pair_to_cx(unsigned pair);
#pragma aux dac_pair_to_cx = "" parm [ecx] modify exact [];
extern unsigned dac_pair(void);
#pragma aux dac_pair = "" value [edi] modify exact [];
extern unsigned dac_green(void);
#pragma aux dac_green = "" value [esi] modify exact [];
extern unsigned dac_red(void);
#pragma aux dac_red = "" value [edx] modify exact [];
extern int palette_index(void);
#pragma aux palette_index = "" value [ecx] modify exact [];
extern unsigned dac_pair_in_edi(unsigned value);
#pragma aux dac_pair_in_edi = "" parm [edi] value [edi] modify exact [];
extern void prepare_dac_color(unsigned red, unsigned green_blue, int index, unsigned service);
#pragma aux prepare_dac_color = "" parm [edx] [edi] [ebx] [eax] modify exact [eax ebx ecx edx esi edi];

extern unsigned ega_color_word(short color);
#pragma aux ega_color_word = "" parm [ax] value [eax] modify exact [];
extern unsigned color_in_bx(unsigned word);
#pragma aux color_in_bx = "" parm [ebx] value [ebx] modify exact [];
extern void prepare_ega_color(unsigned service, unsigned packed, unsigned dx, unsigned cx);
#pragma aux prepare_ega_color = "" parm [eax] [ebx] [edx] [ecx] modify exact [eax ebx];

extern void write_bios_palette(void);
#pragma aux write_bios_palette = "push bp" "int 10h" "pop bp" modify exact [eax ebx ecx edx];

/* EGA uses the high nibble of each component. The original shifts only
 * the low words before the C expressions widen the indices. */
extern void shift_blue_nibble(void);
#pragma aux shift_blue_nibble = "shr di,4" modify exact [edi];
extern void shift_red_nibble(void);
#pragma aux shift_red_nibble = "shr dx,4" modify exact [edx];
extern unsigned short green_nibble(void);
#pragma aux green_nibble = "shr si,4" value [si] modify exact [esi];
extern unsigned component_index(unsigned i);
#pragma aux component_index = "" parm [eax] value [eax] modify exact [];
extern unsigned short blue_nibble(void);
#pragma aux blue_nibble = "" value [di] modify exact [];
extern unsigned short red_nibble(void);
#pragma aux red_nibble = "" value [dx] modify exact [];

void write_palette_entry(int index, long rgb)
{
    unsigned short adapter, mode;
    short color;

    adapter = palette_channels(rgb & 255, (unsigned short)(rgb & 0xff00) >> 8,
                               dac_pair_in_edi((rgb & 0xff0000UL) >> 16),
                               adapter_class, rgb, index_in_ecx(index));

    if (adapter >= 5) {
        if (adapter <= 5)
            goto ega;
        if (adapter <= 7)
            goto dac;
        return;
    }
    if (adapter != 4)
        goto done;
dac:
    /* INT 10h/1010h takes red in DH, green in CH and blue in CL. */
    prepare_dac_color(dac_red() << 8,
                      dac_pair_in_edi(dac_pair() + (dac_green() << 8)),
                      palette_index(), 0x1010UL);
    dac_pair_to_cx(dac_pair());
    goto bios_write;
ega:
    mode = word_in_bx(video_mode);
    if (mode == 0xd || mode == 0xe) {
        color = find_legacy_palette_index(packed_palette_rgb());
        if (color > 7)
            color |= 0x10;
    } else {
        unsigned short green, blue, red, color_pair;
        green = ega_component_bits[component_index(green_nibble())];
        color_pair = word_in_bx(green);
        shift_blue_nibble();
        color_pair += green;
        blue = ega_component_bits[component_index(blue_nibble())];
        shift_red_nibble();
        color_pair += blue;
        red = ega_component_bits[component_index(red_nibble())];
        color = (red << 2) + color_pair;
    }
    /* INT 10h/1000h takes the EGA color in BH and the palette index in BL. */
    prepare_ega_color(0x1000UL,
                      color_in_bx(color_in_bx(ega_color_word(color)) << 8)
                      + palette_index(), 0, 0);
bios_write:
    write_bios_palette();
done:
    return;
}
