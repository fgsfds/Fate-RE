extern void __far *_fmemcpy(void __far *, const void __far *, unsigned);
#pragma intrinsic(_fmemcpy);
extern short video_mode, active_text_page, text_columns;
extern unsigned short mono_text_selector, color_text_selector, bios_data_selector;
extern unsigned long mono_text_offset, color_text_offset, bios_data_offset;
extern int page_edx(int);
#pragma aux page_edx = "" parm [edx] value [edx] modify exact [];
typedef struct {
    unsigned long source_offset;
    int destination, row_bytes, count, step;
    unsigned selector_copy, selector;
} TextFrame;
void move_text_rows_frame(int source, int destination, int step, int count,
                           int first_column, int last_column);
#pragma aux move_text_rows_frame parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void move_text_rows_frame(int source, int destination, int step, int count,
                           int first_column, int last_column)
{
    TextFrame f;
    unsigned long base, destination_offset;
    unsigned short selector;
    unsigned char __far *bios;
    int page_bytes;
    f.destination = destination;
    f.step = step;
    f.count = count;
    if (video_mode == 7) {
        base = mono_text_offset;
        selector = mono_text_selector;
    } else {
        base = color_text_offset;
        selector = color_text_selector;
    }
    bios = (unsigned char __far *)((__segment)bios_data_selector :> (unsigned char *)(bios_data_offset + 0x4c));
    page_bytes = page_edx(*(short __far *)bios);
    base += (long)page_bytes * active_text_page;
    f.source_offset = base + ((long)(short)source * text_columns + (short)first_column) * 2;
    destination_offset = base + ((long)(short)f.destination * text_columns + (short)first_column) * 2;
    f.step = (short)((short)f.step * text_columns);
    f.selector = selector;
    f.selector_copy = selector;
    f.row_bytes = (short)((last_column - first_column + 1) * 2);
    while ((unsigned short)f.count) {
        void __far *dst = (__segment)f.selector :> (void *)destination_offset;
        const void __far *src = (__segment)f.selector_copy :> (const void *)f.source_offset;
        _fmemcpy(dst, src, (unsigned)f.row_bytes);
        --f.count;
        f.source_offset += (long)(short)f.step * 2;
        destination_offset += (long)(short)f.step * 2;
    }
}
