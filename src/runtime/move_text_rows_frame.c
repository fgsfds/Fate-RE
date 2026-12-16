/* Alternate parameter widths preserve the original text mover's entry frame. */
extern void __far *_fmemcpy(void __far *, const void __far *, unsigned);
#pragma intrinsic(_fmemcpy);

extern short video_mode, active_text_page, text_columns;
extern unsigned short mono_text_selector, color_text_selector, bios_data_selector;
extern unsigned long mono_text_offset, color_text_offset, bios_data_offset;

void move_text_rows_frame(int source, int destination, int step, int count,
                          int first_column, int last_column);
#pragma aux move_text_rows_frame parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void move_text_rows_frame(int source, int destination, int step, int count,
                          int first_column, int last_column)
{
    unsigned short selector;
    unsigned long base, source_offset, destination_offset;
    unsigned char __far *bios;
    short page_bytes, row_bytes;
    int stride;

    if (video_mode == 7) {
        selector = mono_text_selector;
        base = mono_text_offset;
    } else {
        selector = color_text_selector;
        base = color_text_offset;
    }
    bios = (unsigned char __far *)((__segment)bios_data_selector :> (unsigned char *)bios_data_offset);
    page_bytes = *(short __far *)(bios + 0x4c);
    base += (long)page_bytes * (short)active_text_page;
    stride = (short)((short)step * text_columns);
    source_offset = base + ((long)(short)source * text_columns + (short)first_column) * 2;
    destination_offset = base + ((long)(short)destination * text_columns + (short)first_column) * 2;
    row_bytes = (short)((last_column - first_column + 1) * 2);
    while ((unsigned short)count) {
        void __far *dst = (__segment)selector :> (void *)destination_offset;
        const void __far *src = (__segment)selector :> (const void *)source_offset;
        _fmemcpy(dst, src, (unsigned)row_bytes);
        --count;
        source_offset += (long)stride * 2;
        destination_offset += (long)stride * 2;
    }
}
