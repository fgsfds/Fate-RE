/* Stage the tile dimensions and reject completely clipped masked walls.
 * The private functions supply slices of the original shared scan frame.
 * Empty Watcom register directives describe live registers at slice boundaries.
 */
typedef unsigned long Word;
typedef struct {
    unsigned char leading[0x28];
    long last;
    unsigned char before_clip_rows[0x10];
    const volatile short *upper, *lower;
    unsigned char before_height[8];
    long height;
    unsigned char before_width[4];
    long width;
    unsigned char trailing[0xc];
} MaskWallFrame;

extern const volatile short globalpicnum, tilesizx[], tilesizy[];
extern const volatile long viewport_height;
extern Word in_eax(Word), in_ecx(Word), in_edx(Word), in_ebx(Word), in_edi(Word), in_esi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern Word from_esi(void), from_edi(void), from_ecx(void), from_ebx(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
extern void use_frame(volatile MaskWallFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];

#pragma aux maskwall_stage_inputs parm [eax] [edx] [ebx] [ecx];
void maskwall_stage_inputs(Word first, long last, const volatile short *upper,
                           const volatile short *lower)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    in_esi(first);
    frame.last = last;
    frame.upper = upper;
    frame.lower = lower;
}

void maskwall_dimensions(void)
{
    volatile MaskWallFrame frame;
    long tile, width, height;
    use_frame(&frame);
    tile = in_eax(globalpicnum);
    width = in_edx(tilesizx[tile]);
    height = in_eax(tilesizy[tile]);
    frame.height = height;
    frame.width = width;
}

#pragma aux maskwall_width_positive parm [eax];
int maskwall_width_positive(long width)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    frame.width = width;
    return frame.width > 0;
}

#pragma aux maskwall_height_positive parm [eax];
int maskwall_height_positive(long height)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    frame.height = height;
    return frame.height > 0;
}

#pragma aux maskwall_upper_first parm [eax];
int maskwall_upper_first(const volatile short *upper)
{
    volatile MaskWallFrame frame;
    Word row, x;
    long height;
    use_frame(&frame);
    frame.upper = upper;
    x = in_eax(from_esi());
    upper = (const volatile short *)in_ecx((Word)frame.upper);
    x = in_eax(x * 2UL);
    row = in_eax((Word)upper + x);
    height = in_edi(viewport_height);
    return (long)in_eax(*(const volatile short *)row) <= height;
}

#pragma aux maskwall_upper_last parm [eax];
int maskwall_upper_last(long last)
{
    volatile MaskWallFrame frame;
    Word row;
    use_frame(&frame);
    frame.last = last;
    last = in_eax(frame.last);
    last = in_eax(last * 2UL);
    row = in_eax(last + from_ecx());
    return (long)in_eax(*(const volatile short *)row) <= (long)from_edi();
}

#pragma aux maskwall_lower_first parm [eax];
int maskwall_lower_first(const volatile short *lower)
{
    volatile MaskWallFrame frame;
    Word x, row;
    use_frame(&frame);
    frame.lower = lower;
    lower = (const volatile short *)in_ebx((Word)frame.lower);
    x = in_eax(from_esi() * 2UL);
    row = in_eax(x + (Word)lower);
    return *(const volatile short *)row >= 0;
}

#pragma aux maskwall_lower_last parm [eax];
int maskwall_lower_last(long last)
{
    volatile MaskWallFrame frame;
    Word x, row;
    use_frame(&frame);
    frame.last = last;
    x = in_eax(frame.last);
    x = in_eax(x * 2UL);
    row = in_eax(x + from_ebx());
    return *(const volatile short *)row >= 0;
}


#pragma aux save_maskwall_width parm [edx];
void save_maskwall_width(long width)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    frame.width = width;
}

extern const volatile Word waloff[];
#pragma aux maskwall_is_cached parm [eax];
int maskwall_is_cached(long tile)
{
    return waloff[tile] != 0;
}

extern void loadtile(long);
#pragma aux loadtile parm [eax] modify exact [eax ebx ecx edx esi edi];

#pragma aux load_maskwall_picture parm [eax];
void load_maskwall_picture(long tile)
{
    loadtile(tile);
}
