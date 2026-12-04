/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern long view_stack_depth, window_left, window_right;
extern long restored_stereo_mode;
extern long saved_window_left[4], saved_window_top[4], saved_window_right[4], saved_window_bottom[4];
extern long saved_stereo_mode[4], saved_chainstat[4];
extern long saved_video_backend[4], saved_frameplace[4];
extern long saved_tile_width[], bytesperline, frameplace, ylookup[];
extern unsigned char startumost[], startdmost[], saved_startumost[], saved_startdmost[];
extern unsigned char chainstat;
extern unsigned char video_backend;

extern void setview(long left, long top, long right, long bottom);
#pragma aux setview parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void setvlinebpl(long stride);
#pragma aux setvlinebpl parm [eax] modify exact [eax];
extern void finish_restored_view(void);
#pragma aux finish_restored_view aborts modify exact [];

/* Preserve the registers expected by the shared graphics return. */
extern void begin_view_restore(void);
#pragma aux begin_view_restore = "push ebx" "push ecx" "push edx" "push esi" "push edi" "push ebp" modify exact [];
extern void require_saved_view(long depth);
#pragma aux require_saved_view = "test edx,edx" "jle finish_restored_view" parm [edx] modify exact [];
extern long saved_view_depth(void);
#pragma aux saved_view_depth = "lea ebx,[edx-1]" value [ebx] modify exact [ebx];
/* Keep the four saved bounds in the registers used by setview. */
extern long window_slot_in_ebx(void);
#pragma aux window_slot_in_ebx = value [ebx] modify exact [];
extern void copy_window_slot(void);
#pragma aux copy_window_slot = "mov eax,ebx" modify exact [eax];
extern long window_slot_in_eax(void);
#pragma aux window_slot_in_eax = value [eax] modify exact [];
extern void keep_window_bottom(long bottom);
#pragma aux keep_window_bottom = "" parm [ecx] modify exact [];
extern void keep_window_right(long right);
#pragma aux keep_window_right = "" parm [ebx] modify exact [];
extern void keep_window_top(long top);
#pragma aux keep_window_top = "" parm [edx] modify exact [];
extern void keep_window_left(long left);
#pragma aux keep_window_left = "" parm [eax] modify exact [];
extern long view_left_arg(void);
#pragma aux view_left_arg = value [eax] modify exact [];
extern long view_top_arg(void);
#pragma aux view_top_arg = value [edx] modify exact [];
extern long view_right_arg(void);
#pragma aux view_right_arg = value [ebx] modify exact [];
extern long view_bottom_arg(void);
#pragma aux view_bottom_arg = value [ecx] modify exact [];
/* Restore the saved clip bounds over the inclusive window X range. */
extern void keep_clip_work(unsigned long value);
#pragma aux keep_clip_work = "" parm [eax] modify exact [];
extern unsigned long clip_work(void);
#pragma aux clip_work = value [eax] modify exact [];
extern void keep_clip_count(unsigned long count);
#pragma aux keep_clip_count = "" parm [ecx] modify exact [];
extern void keep_clip_destination(unsigned long address);
#pragma aux keep_clip_destination = "" parm [edi] modify exact [];
extern unsigned long clip_destination(void);
#pragma aux clip_destination = value [edi] modify exact [];
extern void keep_clip_source(unsigned long address);
#pragma aux keep_clip_source = "" parm [esi] modify exact [];
extern unsigned long clip_source(void);
#pragma aux clip_source = value [esi] modify exact [];
extern unsigned long clip_count(void);
#pragma aux clip_count = value [ecx] modify exact [];
extern void keep_clip_left(unsigned long left);
#pragma aux keep_clip_left = "" parm [esi] modify exact [];
extern unsigned long clip_left(void);
#pragma aux clip_left = value [esi] modify exact [];
extern void copy_clip_span(void);
#pragma aux copy_clip_span = "test cl,1" "je align_word" "movsb" "align_word:" \
    "shr ecx,2" "jae copy_dwords" "movsw" "copy_dwords:" "rep movsd" modify exact [ecx esi edi];
/* The byte modes occupy the low octet of each saved long. */
#define SAVED_MODE_BYTE(table, slot) (*(const volatile unsigned char *)&(table)[(slot)])

extern void keep_mode_slot(long slot);
#pragma aux keep_mode_slot = "" parm [eax] modify exact [];
extern long mode_slot(void);
#pragma aux mode_slot = value [eax] modify exact [];
extern void keep_stereo_mode(long mode);
#pragma aux keep_stereo_mode = "" parm [edx] modify exact [];
extern long stereo_mode(void);
#pragma aux stereo_mode = value [edx] modify exact [];
extern void keep_mode_byte(unsigned char mode);
#pragma aux keep_mode_byte = "" parm [dl] modify exact [];
extern unsigned char mode_byte(void);
#pragma aux mode_byte = value [dl] modify exact [];
extern void keep_depth_for_rows(long depth);
#pragma aux keep_depth_for_rows = "" parm [edi] modify exact [];
extern void keep_saved_frame(long frame);
#pragma aux keep_saved_frame = "" parm [eax] modify exact [];
extern long saved_frame(void);
#pragma aux saved_frame = value [eax] modify exact [];
extern long remaining_view_depth(void);
#pragma aux remaining_view_depth = value [edi] modify exact [];
extern void load_nested_widths(void);
#pragma aux load_nested_widths = "mov eax,edi" "shl eax,2" "mov edx,[eax+saved_tile_width-4]" \
    "mov ebp,[eax+saved_tile_width]" modify exact [eax edx];
extern long preceding_tile_width(void);
#pragma aux preceding_tile_width = value [edx] modify exact [];
extern long current_tile_width(void);
#pragma aux current_tile_width = value [ebp] modify exact [];
extern void row_bound_in_ecx(long rows);
#pragma aux row_bound_in_ecx = "" parm [ecx] modify exact [];
extern long row_bound(void);
#pragma aux row_bound = value [ecx] modify exact [];
/* The register-only carriers keep the row limit in ECX and the stride in EBX. */
extern void hold_row_stride(unsigned long stride);
#pragma aux hold_row_stride = "" parm [ebx] modify exact [];
extern unsigned long held_row_stride(void);
#pragma aux held_row_stride = value [ebx] modify exact [];
#pragma aux setviewback modify exact [eax ebx ecx edx esi edi];

void setviewback(void)
{
    long row;
    unsigned long offset;

    begin_view_restore();
    require_saved_view(view_stack_depth);
    view_stack_depth = saved_view_depth();
    copy_window_slot();
    keep_window_bottom(saved_window_bottom[window_slot_in_ebx()]);
    keep_window_right(saved_window_right[window_slot_in_ebx()]);
    keep_window_top(saved_window_top[window_slot_in_eax()]);
    keep_window_left(saved_window_left[window_slot_in_eax()]);
    setview(view_left_arg(), view_top_arg(), view_right_arg(), view_bottom_arg());
    /* Clip columns are 16-bit entries in an inclusive window. */
    keep_clip_work((unsigned long)*(const volatile long *)&window_right);
    keep_clip_work(clip_work() - (unsigned long)*(const volatile long *)&window_left);
    keep_clip_work(2UL * clip_work());
    keep_clip_count(clip_work() + 2UL);
    keep_clip_work((unsigned long)*(const volatile long *)&window_left);
    keep_clip_destination((unsigned long)startumost);
    keep_clip_work(2UL * clip_work());
    keep_clip_source((unsigned long)saved_startumost);
    keep_clip_destination(clip_destination() + clip_work());
    keep_clip_source(clip_source() + clip_work());
    copy_clip_span();
    keep_clip_count((unsigned long)*(const volatile long *)&window_right);
    keep_clip_left((unsigned long)*(const volatile long *)&window_left);
    keep_clip_destination((unsigned long)startdmost);
    keep_clip_count(clip_count() - clip_left());
    keep_clip_work(2UL * clip_left());
    keep_clip_count(2UL * clip_count());
    keep_clip_source((unsigned long)saved_startdmost);
    keep_clip_count(clip_count() + 2UL);
    keep_clip_destination(clip_destination() + clip_work());
    keep_clip_source(clip_source() + clip_work());
    copy_clip_span();
    keep_mode_slot(*(const volatile long *)&view_stack_depth);
    keep_stereo_mode(*(const volatile long *)&saved_stereo_mode[mode_slot()]);
    *(volatile long *)&restored_stereo_mode = stereo_mode();
    keep_mode_byte(SAVED_MODE_BYTE(saved_chainstat, mode_slot()));
    keep_depth_for_rows(*(const volatile long *)&view_stack_depth);
    *(volatile unsigned char *)&chainstat = mode_byte();
    keep_mode_byte(SAVED_MODE_BYTE(saved_video_backend, mode_slot()));
    keep_saved_frame(*(const volatile long *)&saved_frameplace[mode_slot()]);
    *(volatile unsigned char *)&video_backend = mode_byte();
    *(volatile long *)&frameplace = saved_frame();

    /* A nested view keeps the row lookup large enough for both tiles. */
    if (!remaining_view_depth())
        row_bound_in_ecx(saved_tile_width[0]);
    else {
        load_nested_widths();
        if (preceding_tile_width() > current_tile_width())
            row_bound_in_ecx(preceding_tile_width());
        else
            row_bound_in_ecx(current_tile_width());
    }

    hold_row_stride((unsigned long)bytesperline);
    for (offset = 0, row = 0; row <= row_bound(); ++row, offset += held_row_stride())
        ylookup[row] = (long)offset;
    setvlinebpl(bytesperline);
    finish_restored_view();
}
