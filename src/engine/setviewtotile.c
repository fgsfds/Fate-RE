/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern short tilesizx[], tilesizy[];
extern long view_stack_depth, window_left, window_top, window_right, window_bottom;
extern long saved_window_left[4], saved_window_top[4], saved_window_right[4], saved_window_bottom[4];
extern long restored_stereo_mode, saved_stereo_mode[], saved_chainstat[], saved_video_backend[];
extern long saved_tile_width[], saved_tile_height[], frameplace, saved_frameplace[4], ylookup[], waloff[];
extern unsigned char startumost[], startdmost[], saved_startumost[], saved_startdmost[];
extern unsigned char chainstat, video_backend;

extern void setview(long left, long top, long right, long bottom);
#pragma aux setview parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void setaspect(long aspect);
#pragma aux setaspect parm [eax] modify exact [eax ebx ecx edx];
extern void setvlinebpl(long stride);
#pragma aux setvlinebpl parm [eax] modify exact [eax];
extern void finish_tile_view(void);
#pragma aux finish_tile_view aborts modify exact [];

/* Keep the register frame and stacked dimensions consumed by the shared return. */
extern void begin_tile_view(short tile, long width, long height);
#pragma aux begin_tile_view = "push ecx" "push esi" "push edi" "push ebp" "push edx" "push ebx" \
    "movsx edx,ax" parm [ax] [edx] [ebx] modify exact [edx];
extern long view_tile_index(void);
#pragma aux view_tile_index = value [edx] modify exact [];
extern long view_tile_width(void);
#pragma aux view_tile_width = "mov ebx,[esp+4]" value [ebx] modify exact [ebx];
extern long view_tile_height(void);
#pragma aux view_tile_height = "mov ebx,[esp]" value [ebx] modify exact [ebx];
extern void preserve_tile_stack_index(long depth);
#pragma aux preserve_tile_stack_index = "" parm [eax] modify exact [];
extern long current_tile_stack_index(void);
#pragma aux current_tile_stack_index = value [eax] modify exact [];

extern void redirect_tile_framebuffer(void);
#pragma aux redirect_tile_framebuffer = "xor ebx,ebx" "mov bl,video_backend" \
    "mov [eax*4+saved_video_backend],ebx" "mov bh,2" "mov edx,[edx*4+waloff]" "mov video_backend,bh" \
    "mov ebx,frameplace" "mov frameplace,edx" modify exact [ebx edx];
/* Snapshot the window and keep its left edge available for the clip copy. */
extern void keep_window_edge(long edge);
#pragma aux keep_window_edge = "" parm [edx] modify exact [];
extern long window_edge(void);
#pragma aux window_edge = value [edx] modify exact [];
extern void keep_clip_left_for_count(long left);
#pragma aux keep_clip_left_for_count = "" parm [ecx] modify exact [];
extern void keep_clip_left_for_offset(long left);
#pragma aux keep_clip_left_for_offset = "" parm [esi] modify exact [];
extern void keep_clip_destination(unsigned long address);
#pragma aux keep_clip_destination = "" parm [edi] modify exact [];
extern long prior_tile_frame(void);
#pragma aux prior_tile_frame = value [ebx] modify exact [];
/* Keep the old framebuffer store in the shared register frame. */
extern void save_prior_tile_frame(long slot, long frame);
#pragma aux save_prior_tile_frame = "mov [eax*4+saved_frameplace],ebx" parm [eax] [ebx] modify exact [];
/* The string copy consumes ECX bytes from ESI into EDI. */
extern void keep_clip_work(unsigned long value);
#pragma aux keep_clip_work = "" parm [eax] modify exact [];
extern unsigned long clip_work(void);
#pragma aux clip_work = value [eax] modify exact [];
extern void keep_clip_count(unsigned long count);
#pragma aux keep_clip_count = "" parm [ecx] modify exact [];
extern unsigned long clip_left_for_count(void);
#pragma aux clip_left_for_count = value [ecx] modify exact [];
extern void keep_clip_source(unsigned long address);
#pragma aux keep_clip_source = "" parm [esi] modify exact [];
extern unsigned long clip_source(void);
#pragma aux clip_source = value [esi] modify exact [];
extern unsigned long clip_destination(void);
#pragma aux clip_destination = value [edi] modify exact [];
extern void keep_tile_right(unsigned long right);
#pragma aux keep_tile_right = "" parm [ebx] modify exact [];
extern unsigned long tile_height_for_window(void);
#pragma aux tile_height_for_window = value [ebx] modify exact [];
extern void clear_tile_top(void);
#pragma aux clear_tile_top = "xor edx,edx" modify exact [edx];
extern void copy_clip_span(void);
#pragma aux copy_clip_span = "test cl,1" "je align_word" "movsb" "align_word:" \
    "shr ecx,2" "jae copy_dwords" "movsw" "copy_dwords:" "rep movsd" modify exact [ecx esi edi];

/* Tile rendering uses transposed screen bounds for column-major pixels. */
extern void prepare_tile_bounds(void);
#pragma aux prepare_tile_bounds = "mov ecx,[esp+4]" "xor eax,eax" "dec ecx" "mov ebp,[esp]" \
    modify exact [eax ecx];
extern long tile_left_arg(void);
#pragma aux tile_left_arg = value [eax] modify exact [];
extern long tile_top_arg(void);
#pragma aux tile_top_arg = value [edx] modify exact [];
extern long tile_right_arg(void);
#pragma aux tile_right_arg = value [ebx] modify exact [];
extern long tile_bottom_arg(void);
#pragma aux tile_bottom_arg = value [ecx] modify exact [];
extern long prepare_tile_aspect(long aspect);
#pragma aux prepare_tile_aspect = "mov edi,[esp+4]" parm [eax] value [eax] modify exact [edi];
extern long tile_stride(void);
#pragma aux tile_stride = "mov eax,[esp]" value [eax] modify exact [eax];
extern void begin_tile_row_offsets(void);
#pragma aux begin_tile_row_offsets = "xor edx,edx" "xor eax,eax" modify exact [eax edx];
extern long tile_row(void);
#pragma aux tile_row = value [eax] modify exact [];
extern long tile_last_row(void);
#pragma aux tile_last_row = value [edi] modify exact [];
extern long tile_row_offset(void);
#pragma aux tile_row_offset = value [edx] modify exact [];
extern void next_tile_row(void);
#pragma aux next_tile_row = "inc eax" "add edx,ebp" modify exact [eax edx];
#pragma aux setviewtotile modify exact [eax ebx ecx edx esi edi];

void setviewtotile(short tile, long width, long height)
{
    long dimension;

    begin_tile_view(tile, width, height);
    dimension = view_tile_width();
    tilesizx[view_tile_index()] = (short)dimension;
    dimension = view_tile_height();
    preserve_tile_stack_index(view_stack_depth);
    tilesizy[view_tile_index()] = (short)dimension;
    saved_tile_width[current_tile_stack_index()] = view_tile_width();
    saved_tile_height[current_tile_stack_index()] = view_tile_height();

    /* Save the old framebuffer and window before redirecting the renderer. */
    /* The linker inserts tile_view_modes.c here between retained owner spans. */
    redirect_tile_framebuffer();
    keep_window_edge(*(const volatile long *)&window_left);
    keep_clip_destination((unsigned long)saved_startumost);
    *(volatile long *)&saved_window_left[current_tile_stack_index()] = window_edge();
    keep_window_edge(*(const volatile long *)&window_top);
    keep_clip_left_for_count(*(const volatile long *)&window_left);
    *(volatile long *)&saved_window_top[current_tile_stack_index()] = window_edge();
    keep_window_edge(*(const volatile long *)&window_right);
    keep_clip_left_for_offset(*(const volatile long *)&window_left);
    *(volatile long *)&saved_window_right[current_tile_stack_index()] = window_edge();
    keep_window_edge(*(const volatile long *)&window_bottom);
    save_prior_tile_frame(current_tile_stack_index(), prior_tile_frame());
    *(volatile long *)&saved_window_bottom[current_tile_stack_index()] = window_edge();
    /* Save the 16-bit clip entries across the inclusive window. */
    keep_clip_work((unsigned long)*(const volatile long *)&window_right);
    keep_clip_source(2UL * clip_source());
    keep_clip_work(clip_work() - clip_left_for_count());
    keep_clip_destination(clip_destination() + clip_source());
    keep_clip_work(2UL * clip_work());
    keep_clip_source(clip_source() + (unsigned long)startumost);
    keep_clip_count(clip_work() + 2UL);
    keep_tile_right((unsigned long)view_tile_height());
    copy_clip_span();
    keep_clip_work((unsigned long)*(const volatile long *)&window_right);
    keep_clip_left_for_offset(*(const volatile long *)&window_left);
    keep_tile_right(tile_height_for_window() - 1UL);
    keep_clip_work(clip_work() - clip_source());
    keep_clip_destination((unsigned long)saved_startdmost);
    keep_clip_work(2UL * clip_work());
    keep_clip_source(2UL * clip_source());
    keep_clip_count(clip_work() + 2UL);
    keep_clip_destination(clip_destination() + clip_source());
    keep_clip_source(clip_source() + (unsigned long)startdmost);
    clear_tile_top();
    copy_clip_span();
    prepare_tile_bounds();
    setview(tile_left_arg(), tile_top_arg(), tile_right_arg(), tile_bottom_arg());
    setaspect(prepare_tile_aspect(0x10000L));

    begin_tile_row_offsets();
    goto check_row;
    do {
        ylookup[tile_row()] = tile_row_offset();
        next_tile_row();
check_row:;
    } while (tile_row() <= tile_last_row());
    setvlinebpl(tile_stride());
    ++view_stack_depth;
    finish_tile_view();
}
