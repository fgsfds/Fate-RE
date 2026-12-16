
extern unsigned char graphics_active, text_attribute;
extern short video_mode, active_text_page, pixel_height, text_columns, text_rows, palette_size;
extern unsigned short bios_data_selector, mono_text_selector, color_text_selector;
extern unsigned long bios_data_offset, mono_text_offset, color_text_offset;
extern unsigned char font_8_rows[], font_14_rows[];
extern void __far *pixel_address;
extern struct GlyphDevice *video_device;
extern void clear_graphics_region(int, int, int, int);
#pragma aux clear_graphics_region parm [eax] [edx] [ebx] [ecx] modify exact [eax edx ebx ecx];
extern short set_drawing_action(short);
#pragma aux set_drawing_action modify exact [eax];
extern void begin_graphics_device(void);
#pragma aux begin_graphics_device modify exact [eax];
extern void end_graphics_device(void);
#pragma aux end_graphics_device modify exact [eax];
typedef void Locate(int, int, int);
#pragma aux Locate parm [eax] [edx] [ebx] modify exact [eax edx ebx];
typedef void Draw(int, int, int, int, unsigned long);
#pragma aux Draw parm [eax] [edx] [ecx] [ebx] [edi] modify exact [eax edx ecx ebx edi];
typedef struct GlyphDevice {
    unsigned reserved0[4];
    Locate *locate;
    unsigned reserved1[10];
    Draw *draw;
} GlyphDevice;
extern unsigned long load_screen(void);
#pragma aux load_screen = "les edi,[pixel_address]" value [edi] modify exact [es edi];
typedef struct Frame {
    int page_size;
    Draw *draw;
    unsigned char *glyph;
    int height, column, row_count, spacing, x, y, color, action;
} Frame;
/* Draw a text cell or an 8- or 14-row bitmap glyph through the active device. */
void draw_text_character(int row, int column, int character);
#pragma aux draw_text_character parm [eax] [edx] [ebx] modify exact [eax edx ebx];
void draw_text_character(int row, int column, int character)
{
    volatile Frame f;
    GlyphDevice *device;
    unsigned long offset;
    unsigned short selector, cell;
    unsigned short __far *bios;
    int height;

    f.column = column;
    if (!graphics_active) {
        if (video_mode == 7) {
            offset = mono_text_offset;
            selector = mono_text_selector;
        } else {
            offset = color_text_offset;
            selector = color_text_selector;
        }
        /* The BIOS supplies the text page size in bytes. */
        bios = (unsigned short __far *)((__segment)bios_data_selector
            :> (void *)(bios_data_offset + 0x4c));
        f.page_size = *bios;
        offset += active_text_page * f.page_size;
        cell = (unsigned short)(character + (text_attribute << 8));
        *((unsigned short __far *)((__segment)selector
            :> (void *)(offset + 2 * (row * text_columns + (short)column)))) = cell;
        return;
    }

    height = pixel_height / text_rows;
    if ((short)height < 14) {
        f.height = 8;
        f.glyph = font_8_rows + (short)character * 8;
    } else {
        f.height = 14;
        f.glyph = font_14_rows + (short)character * 14;
    }
    f.x = column * 8;
    f.spacing = height - f.height;
    f.y = row * height;
    if ((short)f.spacing > 0)
        f.y += (short)f.spacing / 2;

    if ((text_attribute & 0x80) && palette_size != 0x100)
        f.action = set_drawing_action(4);
    else
        clear_graphics_region((short)f.x, (short)f.y,
            (short)(f.x + 7), (short)(f.y + height - 1));

    begin_graphics_device();
    device = video_device;
    f.draw = device->draw;
    f.color = text_attribute & (palette_size - 1);

    /* A two-row gap repeats the first and last glyph rows. */
    if ((short)f.spacing == 2) {
        device->locate((short)f.x, (short)(f.y - 1), (short)f.color);
        f.draw((short)f.color, 0, 8, *f.glyph, load_screen());
    }
    f.row_count = 0;
    while ((short)f.row_count < (short)f.height) {
        device->locate((short)f.x, (short)f.y, (short)f.color);
        ++f.row_count;
        ++f.y;
        f.draw((short)f.color, 0, 8, *f.glyph, load_screen());
        ++f.glyph;
    }
    if ((short)f.spacing == 2) {
        device->locate((short)f.x, (short)f.y, (short)f.color);
        f.draw((short)f.color, 0, 8, f.glyph[-1], load_screen());
    }
    end_graphics_device();
    if ((text_attribute & 0x80) && palette_size != 0x100)
        set_drawing_action((short)f.action);
}
