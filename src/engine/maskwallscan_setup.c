/* Configure clipped masked-wall columns and packed tile dimensions.
 * Empty Watcom directives hold live registers across the linked slices.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_first[0x20];
    long first, lane_distance, last;
    const unsigned char *shade_table;
    unsigned char before_wrap[4];
    long shift_texture_row, mask_texture_column;
    unsigned char before_step[8];
    long step;
    unsigned char before_height[4];
    long height, column, width;
    unsigned char first_lane;
    unsigned char before_last_lane[3];
    unsigned char last_lane;
    unsigned char trailing[7];
} MaskWallFrame;

extern const volatile unsigned char chainstat, pow2char[], picsiz[];
extern const volatile long viewoffset, globalpal;
extern const volatile short globalpicnum, masked_y_shift;
extern const volatile unsigned long pow2long[];
extern const unsigned char *const volatile palookup[];

extern Dword eax(Dword), edx(Dword), ebx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];

extern Dword first_column(void), frame_height(void), lane_index(Dword);
extern unsigned char lane_mask(unsigned char);
#pragma aux first_column = "" value [esi] modify exact [];
#pragma aux frame_height = "" value [ebp] modify exact [];
#pragma aux lane_mask = "" parm [al] value [al] modify exact [];
#pragma aux lane_index = "" parm [eax] value [eax] modify exact [];

extern void use_frame(volatile MaskWallFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];

extern void setupmvlineasm(long);
#pragma aux setupmvlineasm parm [eax] modify exact [eax ebx ecx edx esi edi];

int planar_columns(void)
{
    return chainstat != 0;
}

/* The production continuation consumes the count in EBP. */
#pragma aux linear_column_step value [ebp];
long linear_column_step(void)
{
    return 1;
}

void setup_linear_columns(void)
{
    volatile MaskWallFrame frame;
    long step, lane_distance;
    use_frame(&frame);
    step = frame_height();
    lane_distance = eax(3);
    frame.step = step;
    frame.lane_distance = lane_distance;
}

int setup_planar_columns(void)
{
    volatile MaskWallFrame frame;
    Dword index;
    unsigned char mask;
    long step, lane_distance, extent;
    use_frame(&frame);
    index = eax(viewoffset);
    index = eax((index + first_column()) & 3);
    step = edx(4);
    mask = (unsigned char)lane_mask(pow2char[index]);
    lane_distance = ebx(12);
    frame.first_lane = mask;
    frame.last_lane = mask;
    extent = eax(frame.last);
    frame.step = step;
    extent = eax(extent - first_column());
    frame.lane_distance = lane_distance;
    return extent >= step;
}

void setup_final_planar_lane(void)
{
    volatile MaskWallFrame frame;
    Dword index;
    use_frame(&frame);
    index = eax(frame.last);
    index = eax(index + viewoffset);
    index = eax((index + 1) & 3);
    frame.last_lane = (unsigned char)lane_mask(pow2char[index]);
}

int setup_texture_width(void)
{
    volatile MaskWallFrame frame;
    long picture, width;
    unsigned char exponent;
    Dword exponent_index, exact;
    use_frame(&frame);
    picture = eax(globalpicnum);
    exponent = (unsigned char)lane_mask(picsiz[picture]);
    frame.first = first_column();
    exponent = (unsigned char)lane_mask(exponent & 15);
    exponent_index = lane_index(exponent);
    width = esi(frame.width);
    exact = eax(pow2long[exponent_index]) == width;
    exact = eax(exact);
    frame.mask_texture_column = exact;
    return exact;
}

#pragma aux use_frame_ecx = "" parm [ecx] modify exact [];
extern void use_frame_ecx(volatile MaskWallFrame *);
#pragma aux setup_column_mask parm [esi];
void setup_column_mask(long width)
{
    volatile MaskWallFrame frame;
    use_frame_ecx(&frame);
    frame.width = edi(width - 1);
}

#pragma aux read_texture_height value [ebp];
long read_texture_height(void)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    return frame.height;
}

int setup_texture_height(void)
{
    volatile MaskWallFrame frame;
    long picture, height;
    unsigned char packed;
    Dword exponent, exact;
    use_frame(&frame);
    picture = eax(globalpicnum);
    packed = (unsigned char)lane_mask(picsiz[picture]);
    exponent = eax((unsigned long)packed);
    exponent = eax((long)exponent >> 4);
    height = frame_height();
    exact = eax(pow2long[exponent]) == height;
    exact = eax(exact);
    frame.shift_texture_row = exact;
    return exact;
}

void setup_texture_shift(void)
{
    volatile MaskWallFrame frame;
    long picture;
    unsigned char packed;
    Dword exponent;
    use_frame(&frame);
    picture = eax(globalpicnum);
    packed = (unsigned char)lane_mask(picsiz[picture]);
    exponent = eax((unsigned long)packed);
    frame.height = eax((long)exponent >> 4);
}

void setup_masked_rasterizer(void)
{
    volatile MaskWallFrame frame;
    long palette;
    use_frame(&frame);
    palette = eax(globalpal);
    frame.shade_table = (const unsigned char *)eax((Dword)palookup[palette]);
    setupmvlineasm(eax(masked_y_shift));
}
