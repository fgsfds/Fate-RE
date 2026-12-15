typedef void (*LineFragment)(void);
typedef void SetPixelPosition(short x, short y, short color);
#pragma aux SetPixelPosition parm [eax] [edx] [ebx] modify exact [eax edx ebx];

typedef struct {
    LineFragment lifecycle[4];
    SetPixelPosition *position;
    LineFragment step_up, step_left, step_down, step_right;
    LineFragment plot[4];
} LineDevice;

/* Keep the selected plot fragment live across the position callback. */
extern LineFragment hold_line_fragment_in_esi(LineFragment fragment);
#pragma aux hold_line_fragment_in_esi = "" parm [esi] value [esi] modify exact [];

extern int last_x_in_edx(int value);
#pragma aux last_x_in_edx = "" parm [edx] value [edx] modify exact [];
extern LineFragment line_step_in_eax(LineFragment value);
#pragma aux line_step_in_eax = "" parm [eax] value [eax] modify exact [];

extern const LineDevice *graphics_device;
extern short drawing_action;
extern unsigned short pixel_color, pixel_mask, pixel_selector;
extern unsigned long pixel_address;

extern void begin_graphics_device(void);
#pragma aux begin_graphics_device modify exact [eax];
extern void end_graphics_device(void);
#pragma aux end_graphics_device modify exact [eax];
extern void execute_graphics_line_kernel(unsigned long address, unsigned long selector,
    short color, short pattern, short mask, short major_delta, short minor_delta,
    LineFragment major_step, LineFragment minor_step, LineFragment plot);
#pragma aux execute_graphics_line_kernel parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax edx ebx ecx];

void dispatch_device_line_prefix(int, int, int, int, short, unsigned short);
#pragma aux dispatch_device_line_prefix modify exact [eax edx ebx ecx];

void dispatch_device_line_prefix(int x1, int y1, int x2, int y2,
                         short color, unsigned short pattern)
{
    const LineDevice *device;
    LineFragment plot, x_step, y_step, major_step, minor_step;
    int dx, dy;
    volatile int last_x, doubled_y, last_y, first_y;
    short major_delta, minor_delta;

    first_y = y1;
    last_x = x2;
    last_y = y2;
    begin_graphics_device();
    device = graphics_device;
    plot = hold_line_fragment_in_esi(device->plot[drawing_action]);
    device->position(x1, y1, color);

    dx = (int)((unsigned int)last_x_in_edx(last_x) - (unsigned int)x1);
    if ((short)dx < 0) {
        dx = (int)(0u - (unsigned int)dx);
        x_step = line_step_in_eax(device->step_left);
    } else {
        x_step = line_step_in_eax(device->step_right);
    }

    dy = (int)((unsigned int)last_y - (unsigned int)first_y);
    if ((short)dy < 0) {
        dy = (int)(0u - (unsigned int)dy);
        y_step = device->step_up;
    } else {
        y_step = device->step_down;
    }

    doubled_y = (int)((unsigned int)dy + (unsigned int)dy);
    if ((short)dx < (short)dy) {
        major_delta = (short)doubled_y;
        minor_delta = (short)((unsigned int)dx + (unsigned int)dx);
        major_step = y_step;
        minor_step = x_step;
    } else {
        major_delta = (short)((unsigned int)dx + (unsigned int)dx);
        minor_delta = (short)doubled_y;
        major_step = x_step;
        minor_step = y_step;
    }

    execute_graphics_line_kernel(pixel_address, pixel_selector, (short)pixel_color,
                                 (short)pattern, (short)pixel_mask, major_delta,
                                 minor_delta, major_step, minor_step, plot);
    end_graphics_device();
}
