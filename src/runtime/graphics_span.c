extern int abs(int);
#pragma intrinsic(abs);
/* Draw a solid or patterned span through the active graphics device. */
typedef void (*LocatePixel)(int, int, int);
#pragma aux LocatePixel parm [eax] [edx] [ebx] modify exact [eax edx];
typedef void (*DrawSpan)(int, int, unsigned, int);
#pragma aux DrawSpan parm [eax] [edx] [ebx] [ecx] modify exact [eax edx ebx ecx];

typedef struct GraphicsDevice {
    unsigned reserved[4];
    LocatePixel locate;
    unsigned reserved_after_locate[9];
    DrawSpan solid_span, patterned_span;
} GraphicsDevice;

extern GraphicsDevice *graphics_device;
extern short drawing_color, pixel_bit_offset, pattern_origin_x, pattern_origin_y;
extern unsigned char fill_pattern[8], fill_pattern_enabled;
extern void __far *screen_address;
/* Device callbacks receive the current screen pointer in ES:EDI. */
extern void load_screen_address(void);
#pragma aux load_screen_address = "les edi,[screen_address]" modify exact [es edi];

void draw_graphics_span(short y, short x, short width);
/* The original entry receives X in EAX and Y in EDX. */
#pragma aux draw_graphics_span parm [edx] [eax] [ebx] modify exact [eax edx ebx];
void draw_graphics_span(short y, short x, short width)
{
    GraphicsDevice *device;
    DrawSpan draw;
    int action, pattern;
    int dx, dy;

    if (width <= 0)
        return;
    device = graphics_device;
    device->locate(x, y, drawing_color);
    if (!fill_pattern_enabled) {
        draw = device->solid_span;
        pattern = 0;
        action = (long)pixel_bit_offset * 256L;
    } else {
        dx = (int)x - pattern_origin_x;
        dy = (int)y - pattern_origin_y;
        dy = abs(dy);
        dx = abs(dx);
        pattern = (dx & 7) * 256;
        pattern += fill_pattern[dy & 7];
        action = (long)pixel_bit_offset * 256L;
        draw = device->patterned_span;
    }
    load_screen_address();
    draw(drawing_color, action, pattern, width);
}
