/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern long current_brightness, brightness_video_mode;
extern unsigned char *palookup[];
extern unsigned char brightness_table[];

/* The shared return consumes this register frame and shade slot. */
extern long begin_brightness(long level, const unsigned char *rgb);
#pragma aux begin_brightness = "push ebx" "push ecx" "push esi" "push edi" "push ebp" \
    "sub esp,4" "mov edi,edx" parm [eax] [edx] value [eax] modify exact [edi];
extern long brightness_in_eax(long level);
#pragma aux brightness_in_eax = "" parm [eax] value [eax] modify exact [];
extern long stored_brightness(void);
#pragma aux stored_brightness = value [eax] modify exact [];
extern long zero_brightness(void);
#pragma aux zero_brightness = "xor ebx,ebx" value [ebx] modify exact [ebx];

extern void begin_ega_shades(void);
#pragma aux begin_ega_shades = "mov ebp,0fh" "xor ecx,ecx" modify exact [ecx];
extern long shade_color(void);
#pragma aux shade_color = value [ecx] modify exact [];
extern long shade_level(void);
#pragma aux shade_level = value [ebx] modify exact [];
extern void next_shade_color(void);
#pragma aux next_shade_color = "inc ecx" modify exact [ecx];
/* Keep half the RGB sum in ESI and the current shade-table column in EAX. */
extern long rgb_offset(long);
#pragma aux rgb_offset = parm [eax] value [eax] modify exact [];
extern long green_channel(void);
#pragma aux green_channel = value [edx] modify exact [];
extern long red_channel(void);
#pragma aux red_channel = value [ebx] modify exact [];
extern long channel_sum(long);
#pragma aux channel_sum = parm [edx] value [edx] modify exact [];
extern long color_intensity(long);
#pragma aux color_intensity = parm [esi] value [esi] modify exact [];
extern void set_shade_level(long);
#pragma aux set_shade_level = parm [ebx] modify exact [];
extern long copy_color(long offset);
#pragma aux copy_color = "mov edx,ecx" parm [eax] value [eax] modify exact [edx];
extern void read_rgb_channels(long offset);
#pragma aux read_rgb_channels = "xor edx,ecx" "xor ebx,ebx" "mov dl,[edi+eax*1+1]" "mov bl,[edi+eax]" \
    "movzx esi,byte ptr [edi+eax*1+2]" parm [eax] modify exact [edx ebx esi];
extern long shade_intensity(void);
#pragma aux shade_intensity = value [esi] modify exact [];
extern long remaining_levels(long);
#pragma aux remaining_levels = parm [edx] value [edx] modify exact [];
extern long save_ega_shade(long shade);
#pragma aux save_ega_shade = "mov [esp],edx" parm [edx] value [edx] modify exact [];
extern void limit_ega_shade(void);
#pragma aux limit_ega_shade = "mov [esp],ebp" modify exact [];
extern void write_ega_shade(void);
#pragma aux write_ega_shade = "mov dl,[esp]" "inc ebx" "mov [eax],dl" \
    "add eax,100h" modify exact [eax ebx edx];


extern void begin_dac_rows(void);
#pragma aux begin_dac_rows = "xor ebx,ebx" modify exact [ebx];
extern void begin_dac_colors(void);
#pragma aux begin_dac_colors = "xor ecx,ecx" modify exact [ecx];
extern long dac_row(void);
#pragma aux dac_row = value [ebx] modify exact [];
extern long dac_column(void);
#pragma aux dac_column = value [ecx] modify exact [];
extern void next_dac_row(void);
#pragma aux next_dac_row = "inc ebx" modify exact [ebx];
extern void next_dac_column(void);
#pragma aux next_dac_column = "inc ecx" modify exact [ecx];
extern unsigned char red_brightness(unsigned long, unsigned long);
#pragma aux red_brightness = "mov al,[eax+edx*4+brightness_table]" parm [eax] [edx] value [al] modify exact [al];
extern unsigned char blue_brightness(unsigned long, unsigned long);
#pragma aux blue_brightness = "mov al,[edx+eax*4+brightness_table]" parm [edx] [eax] value [al] modify exact [al];
/* Register identities carry the live DAC input and row state. */
extern unsigned char *dac_rgb_source(void);
#pragma aux dac_rgb_source = value [edi] modify exact [];
extern unsigned long dac_rgb_column(void);
#pragma aux dac_rgb_column = value [ecx] modify exact [];
extern unsigned long dac_value(void);
#pragma aux dac_value = value [eax] modify exact [];
extern unsigned long dac_port(void);
#pragma aux dac_port = value [edx] modify exact [];
extern void keep_dac_byte(unsigned char value);
#pragma aux keep_dac_byte = "" parm [al] modify exact [];
extern void keep_dac_value(unsigned long value);
#pragma aux keep_dac_value = "" parm [eax] modify exact [];
extern void keep_dac_port(unsigned long value);
#pragma aux keep_dac_port = "" parm [edx] modify exact [];
/* Keep the partial-register table load; C otherwise copies its EAX index to EBX. */
extern unsigned char load_rgb_brightness(unsigned long index, unsigned long row);
#pragma aux load_rgb_brightness = "mov al,[edx+eax*1+brightness_table]" parm [eax] [edx] value [al] modify exact [al];
extern void emit_dac_byte(unsigned long value, unsigned long port);
#pragma aux emit_dac_byte = "out dx,al" parm [eax] [edx] modify exact [];
extern void finish_ega_brightness(void);
#pragma aux finish_ega_brightness aborts modify exact [];
extern void finish_rgb_brightness(void);
#pragma aux finish_rgb_brightness aborts modify exact [];
#pragma aux setbrightness modify exact [eax ebx ecx edx esi edi];

void setbrightness(long level, const unsigned char *rgb)
{
    current_brightness = brightness_in_eax(begin_brightness(level, rgb) & 255);
    if (stored_brightness() < 0)
        current_brightness = zero_brightness();
    if (current_brightness > 15)
        current_brightness = 15;
    if (brightness_video_mode != 7)
        goto rgb_dac;

    /* Video mode 7 builds a 32-level shade table for the 16-color renderer. */
    begin_ega_shades();
    goto check_shade_color;
    do {
        {
            long offset, red_green, total;
            unsigned long column;

            /* RGB triples share one shade column per palette entry. */
            offset = rgb_offset(shade_color());
            offset = copy_color(offset << 2);
            read_rgb_channels(offset - shade_color());
            red_green = channel_sum(green_channel() + red_channel());
            column = rgb_offset((long)palookup[0]);
            total = color_intensity(shade_intensity() + red_green);
            rgb_offset(column + shade_color());
            set_shade_level(0);
            color_intensity(total >> 1);
        }
        goto check_shade_level;
        do {
            long shade = (remaining_levels(31 - shade_level()) * shade_intensity()) >> 7;

            if (save_ega_shade(shade) > 15)
                limit_ega_shade();
            write_ega_shade();
check_shade_level:;
        } while (shade_level() < 32);
        next_shade_color();
check_shade_color:;
    } while (shade_color() < 256);

    keep_dac_port(0x3c8UL);
    keep_dac_value(0);
    emit_dac_byte(dac_value(), dac_port());
    /* Red and blue span a 16-by-16 grid with green fixed at zero. */
    begin_dac_rows();
    goto check_dac_row;
    do {
        begin_dac_colors();
        goto check_dac_column;
        do {
            keep_dac_value(*(const volatile long *)&current_brightness);
            keep_dac_port(dac_column());
            keep_dac_value(dac_value() << 6);
            keep_dac_byte(red_brightness(dac_value(), dac_port()));
            keep_dac_port(0x3c9UL);
            keep_dac_value(dac_value() & 255UL);
            emit_dac_byte(dac_value(), dac_port());
            keep_dac_value(0);
            emit_dac_byte(dac_value(), dac_port());
            keep_dac_port(*(const volatile long *)&current_brightness);
            keep_dac_value(dac_row());
            keep_dac_port(dac_port() << 6);
            keep_dac_byte(blue_brightness(dac_port(), dac_value()));
            keep_dac_port(0x3c9UL);
            keep_dac_value(dac_value() & 255UL);
            emit_dac_byte(dac_value(), dac_port());
            next_dac_column();
check_dac_column:;
        } while (dac_column() < 16);
        next_dac_row();
check_dac_row:;
    } while (dac_row() < 16);
    finish_ega_brightness();

rgb_dac:
    keep_dac_port(0x3c8UL);
    keep_dac_value(0);
    emit_dac_byte(dac_value(), dac_port());
    begin_dac_colors();
    goto check_rgb;
    do {
        keep_dac_byte(dac_rgb_source()[dac_rgb_column()]);
        keep_dac_port(*(const volatile long *)&current_brightness);
        keep_dac_value(dac_value() & 255UL);
        keep_dac_port(dac_port() << 6);
        keep_dac_byte(load_rgb_brightness(dac_value(), dac_port()));
        keep_dac_port(0x3c9UL);
        keep_dac_value(dac_value() & 255UL);
        emit_dac_byte(dac_value(), dac_port());
        next_dac_column();
check_rgb:;
    } while (dac_column() < 768);
    finish_rgb_brightness();
}
