/* Stage horizontal texture coordinates using the original sprite frame and ABI. */
typedef union {
    unsigned long value;
    unsigned char bytes[4];
} SpriteFlags;

typedef struct {
    unsigned char prefix[0x3c];
    long clipping_count;
    unsigned char before_columns[8];
    long last_column, first_column;
    unsigned char before_right[4];
    unsigned long right;
    unsigned char before_left[4];
    unsigned long left;
    long tile_width;
    SpriteFlags flags;
    unsigned char before_texture[0x1c];
    unsigned long texture_start;
    unsigned char before_step[4];
    unsigned long texture_step;
    unsigned char before_width[0x18];
    long projected_width;
} SpriteTextureFrame;

extern volatile long window_top, clipping_record_count;
extern void frame_address(volatile SpriteTextureFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern void frame_address_ecx(volatile SpriteTextureFrame *);
#pragma aux frame_address_ecx = "" parm [ecx] modify exact [];
extern void frame_address_esi(volatile SpriteTextureFrame *);
#pragma aux frame_address_esi = "" parm [esi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
extern void division_inputs(unsigned long, long, long);
#pragma aux division_inputs = "" parm [eax] [edx] [ebx] modify exact [];
extern void product_inputs(unsigned long, unsigned long);
#pragma aux product_inputs = "" parm [eax] [ebx] modify exact [];

#pragma aux first_texture_column parm [eax] [edx] value [eax];
int first_texture_column(long column, unsigned long flags)
{
    volatile SpriteTextureFrame frame;
    unsigned char flip;
    frame_address_ecx(&frame);
    frame.first_column = column;
    frame.flags.value = flags;
    column = in_edi(frame.first_column);
    flip = in_dl(frame.flags.bytes[0]);
    column = in_edi((unsigned long)column << 8);
    return (flip & 4) != 0;
}

#pragma aux prepare_texture_divide parm [eax] [edx];
void prepare_texture_divide(long tile, long width)
{
    volatile SpriteTextureFrame frame;
    long high;
    unsigned long low;
    frame_address_esi(&frame);
    frame.tile_width = tile;
    frame.projected_width = width;
    width = in_ebx(frame.projected_width);
    tile = in_eax(frame.tile_width);
    high = in_edx(tile);
    high = in_edx(high >> 8);
    low = in_eax((unsigned long)tile << 24);
    division_inputs(low, high, width);
}

#pragma aux texture_from_left parm [eax] [edi] [edx];
void texture_from_left(unsigned long step, unsigned long column, unsigned long left)
{
    volatile SpriteTextureFrame frame;
    frame_address_ecx(&frame);
    frame.left = left;
    left = in_ebx(frame.left);
    column = in_edx(column);
    frame.texture_step = in_eax(step);
    column = in_edx(column - left);
    product_inputs(column, step);
}

#pragma aux texture_from_right parm [eax] [edi] [edx];
void texture_from_right(unsigned long step, unsigned long column, unsigned long right)
{
    volatile SpriteTextureFrame frame;
    frame_address_ecx(&frame);
    frame.right = right;
    frame.texture_step = step;
    step = in_eax(0UL - step);
    right = in_edx(frame.right);
    frame.texture_step = step;
    column = in_eax(column);
    step = in_ebx(frame.texture_step);
    product_inputs(column - right, step);
}

#pragma aux texture_mode parm [eax] [edx] value [eax];
int texture_mode(unsigned long texture_start, unsigned long flags)
{
    volatile SpriteTextureFrame frame;
    frame_address_esi(&frame);
    frame.flags.value = flags;
    frame.texture_start = texture_start;
    flags = in_eax(frame.flags.value);
    flags = in_eax(flags & 8UL);
    return flags != 0;
}

#pragma aux first_column_in_ebp parm [eax] value [ebp];
long first_column_in_ebp(long first)
{
    volatile SpriteTextureFrame frame;
    frame_address_ecx(&frame);
    frame.first_column = first;
    return frame.first_column;
}

#pragma aux setup_clip_window parm [eax];
void setup_clip_window(long last)
{
    volatile SpriteTextureFrame frame;
    frame_address_ecx(&frame);
    frame.last_column = last;
    last = in_edi(frame.last_column);
    product_inputs(last, window_top);
}

void save_clipping_count(void)
{
    volatile SpriteTextureFrame frame;
    unsigned long count;
    frame_address(&frame);
    count = in_eax(clipping_record_count);
    count = in_eax(count - 1UL);
    frame.clipping_count = count;
}


#pragma aux texture_step_in_ebx parm [eax] value [ebx];
unsigned long texture_step_in_ebx(unsigned long step)
{
    return step;
}
