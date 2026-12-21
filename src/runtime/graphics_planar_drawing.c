/* Keep the controller port in EDX across each sequence of writes. */
extern unsigned vga_port(unsigned);
#pragma aux vga_port = "" parm [edx] value [edx] modify exact [];

/* VGA controller register number in AL and value in AH. */
extern unsigned outpw(unsigned port, unsigned value);
#pragma intrinsic(outpw)

extern short drawing_action;
extern const unsigned char planar_action_bits[];

#define VGA_GRAPHICS_CONTROLLER_PORT 0x3ce

/* Watcom shares the controller writes after the mode is selected. */
#define DEFINE_BEGIN_PLANAR_DRAWING(name, mode)                           \
void name(void)                                                           \
{                                                                         \
    unsigned port = vga_port(VGA_GRAPHICS_CONTROLLER_PORT);               \
    outpw(port, mode);                                                    \
    outpw(port, ((unsigned)planar_action_bits[drawing_action] << 8) + 3); \
}

DEFINE_BEGIN_PLANAR_DRAWING(begin_planar_drawing, 0x0205)
DEFINE_BEGIN_PLANAR_DRAWING(begin_interleaved_planar_drawing, 0x1205)

#undef DEFINE_BEGIN_PLANAR_DRAWING

#define DEFINE_END_PLANAR_DRAWING(name, mode)                             \
void name(void)                                                           \
{                                                                         \
    unsigned port = vga_port(VGA_GRAPHICS_CONTROLLER_PORT);               \
    outpw(port, mode);                                                    \
    outpw(port, 0xff08);                                                  \
    outpw(port, 0x0f07);                                                  \
    outpw(port, 0x0003);                                                  \
}

DEFINE_END_PLANAR_DRAWING(end_planar_drawing, 0x0005)
DEFINE_END_PLANAR_DRAWING(end_interleaved_planar_drawing, 0x1005)

#undef DEFINE_END_PLANAR_DRAWING
