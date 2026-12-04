/* Stage the vertical texture mapping and draw one clipped masked-wall column. */
typedef unsigned long Dword;
typedef struct {
    long top;
    unsigned char before_bottom[0xc];
    long bottom;
    unsigned char before_last[0x14];
    long last;
    unsigned char before_step[0x18];
    long step;
    Dword destination;
    unsigned char before_column[4];
    long column;
    unsigned char before_depth[0x20];
    const volatile long *column_depth;
} MaskWallFrame;

extern const volatile long globalyscale, globalhoriz, globalzd;
extern const volatile short globalpicnum;
extern const unsigned char *const volatile waloff[];
extern const volatile Dword row_offset[];
extern volatile Dword raster_increment, raster_position, raster_texture_offset;
extern const unsigned char *volatile raster_palette;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword read_eax(void), read_ebx(void), read_ecx(void), read_edx(void),
    read_esi(void), read_edi(void), read_ebp(void);
#pragma aux read_eax = "" value [eax] modify exact [];
#pragma aux read_ebx = "" value [ebx] modify exact [];
#pragma aux read_ecx = "" value [ecx] modify exact [];
#pragma aux read_edx = "" value [edx] modify exact [];
#pragma aux read_esi = "" value [esi] modify exact [];
#pragma aux read_edi = "" value [edi] modify exact [];
#pragma aux read_ebp = "" value [ebp] modify exact [];
extern void maskwall_frame(volatile MaskWallFrame *);
#pragma aux maskwall_frame = "" parm [ebx] modify exact [];

#pragma aux maskwall_read_column_depth_table value [ebp];
const volatile long *maskwall_read_column_depth_table(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    return frame.column_depth;
}

void maskwall_record_vstep(void)
{
    Dword x, scale;
    x = eax(read_eax() << 2);
    x = eax(x + read_ebp());
    scale = edx(globalyscale);
    x = eax(*(const volatile long *)x);
    x = eax(x * scale);
    ebx(globalhoriz);
    raster_increment = x;
}

void maskwall_read_raster_column(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    eax(frame.column);
}

void maskwall_record_start_texel(void)
{
    volatile MaskWallFrame frame;
    Dword row, increment, depth;
    maskwall_frame(&frame);
    row = eax(frame.top);
    row = eax(row - read_ebx());
    increment = ecx(raster_increment);
    row = eax(row + 1);
    row = eax(row * increment);
    edi(frame.destination);
    depth = edx(globalzd);
    ebx((Dword)raster_palette);
    ecx(frame.bottom);
    row = eax(row + depth);
    edx(globalpicnum);
    raster_position = row;
}

#pragma aux maskwall_read_texture_base parm [edx] value [ebp];
const unsigned char *maskwall_read_texture_base(long picture)
{
    return waloff[picture];
}

void maskwall_read_first_raster_row(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    eax(frame.top);
}

extern void mvlineasm1(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux mvlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void maskwall_draw_single_column(void)
{
    Dword row, depth, row_address, height, scale, screen, texture;
    row = read_eax();
    depth = edx(raster_position);
    row_address = esi(row_offset[row]);
    height = ecx(read_ecx() - row);
    scale = eax(raster_increment);
    screen = edi(read_edi() + row_address);
    texture = esi(raster_texture_offset);
    height = ecx(height - 1);
    texture = esi(texture + read_ebp());
    mvlineasm1(scale, read_ebx(), height, depth, texture, screen);
}

void maskwall_advance_single_column(void)
{
    volatile MaskWallFrame frame;
    Dword step, column, destination;
    maskwall_frame(&frame);
    step = eax(frame.step);
    column = edx(frame.column);
    destination = ebx(frame.destination);
    column = edx(column + step);
    destination = ebx(destination + 1);
    frame.column = column;
    frame.destination = destination;
}

int maskwall_single_scan_done(void)
{
    volatile MaskWallFrame frame;
    Dword column;
    maskwall_frame(&frame);
    column = eax(frame.column);
    return (long)column > frame.last;
}

int maskwall_single_scan_unaligned(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    return (*(const volatile unsigned char *)&frame.column & 3) != 0;
}
