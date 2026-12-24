extern void *allocate_row(unsigned);
#pragma aux allocate_row = "sub esp,eax" parm nomemory [eax] value [esp] modify exact nomemory [esp];
/* The row measurement routine returns its full result in EAX. */
extern int measure_row(int);
#pragma aux measure_row "bitmap_row_bytes_" modify exact [eax];
extern unsigned long graphics_stack_limit(void);
#pragma aux graphics_stack_limit modify exact [eax];
extern short set_drawing_action(short);
#pragma aux set_drawing_action modify exact [eax];
extern void begin_graphics_device(void);
#pragma aux begin_graphics_device modify exact [eax];
extern void end_graphics_device(void);
#pragma aux end_graphics_device modify exact [eax];
extern short graphics_error, graphics_colors, pixel_bit_offset;
extern unsigned short pixel_selector;
extern unsigned long pixel_address;
extern struct RowDevice *video_device;
extern unsigned long current_stack_pointer(void);
#pragma aux current_stack_pointer = value [esp] modify exact [];
extern unsigned long in_result(unsigned long);
#pragma aux in_result = parm [eax] value [eax] modify exact [];
extern unsigned short data_selector(void);
#pragma aux data_selector = "mov ax,ds" value [ax] modify exact [ax];
extern unsigned short extra_selector(void);
#pragma aux extra_selector = "mov ax,es" value [ax] modify exact [ax];
extern void set_extra_selector(unsigned short);
#pragma aux set_extra_selector = "mov es,ax" parm [ax] modify exact [es];

typedef void Locate(int,int,int);
#pragma aux Locate parm [eax] [edx] [ebx] modify exact [eax edx ebx ecx];
typedef void Capture(unsigned long,int,int,int,void *);
#pragma aux Capture parm [eax] [edx] [ebx] [ecx] [edi] modify exact [eax edx ebx ecx edi];
typedef void Draw(void *,int,int,unsigned long);
#pragma aux Draw parm [eax] [edx] [ebx] [edi] modify exact [eax edx ebx ecx edi];
typedef struct RowDevice {
    unsigned reserved0[4];
    Locate *locate;
    unsigned reserved1[11];
    Draw *draw;
    Capture *capture;
} RowDevice;
extern RowDevice *device_in_register(RowDevice *);
#pragma aux device_in_register = "" parm [edi] value [edi] modify exact [];


typedef struct RowFrame {
    Capture *capture;
    void *buffer;
    RowDevice *device;
    int first_column, width_copy;
    Draw *draw;
    int pixels, width, previous, data_segment;
} RowFrame;

void move_graphics_rows(int source, int destination, int step, int count,
                        int first_column, int last_column);
#pragma aux move_graphics_rows parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax edx ebx ecx];
void move_graphics_rows(int source, int destination, int step, int count,
                        int first_column, int last_column)
{
    volatile RowFrame frame;
    int bytes, column, width;
    width = last_column - first_column + 1;
    frame.width = width;
    bytes = (measure_row((short)width) + 3) & ~3;
    if (in_result(current_stack_pointer()) - graphics_stack_limit() - (short)bytes <= 0x100) {
        graphics_error = -5;
        return;
    }
    frame.buffer = allocate_row(bytes);
    frame.previous = set_drawing_action(3);
    begin_graphics_device();
    frame.device = video_device;
    frame.capture = frame.device->capture;
    frame.draw = frame.device->draw;
    frame.pixels = (short)bytes / graphics_colors;
    while ((short)count != 0) {
        column = (short)first_column;
        frame.first_column = column;
        frame.data_segment = data_selector();
        device_in_register(frame.device)->locate(column, (short)source, 0);
        frame.width_copy = (short)frame.width;
        set_extra_selector(frame.data_segment);
        frame.capture(pixel_address, pixel_bit_offset, 0, frame.width_copy, frame.buffer);
        frame.device->locate(column, (short)destination, 0);
        set_extra_selector(pixel_selector);
        frame.draw(frame.buffer, (int)pixel_bit_offset << 8, frame.pixels, pixel_address);
        --count;
        source += step;
        destination += step;
    }
    end_graphics_device();
    set_drawing_action(frame.previous);
}
