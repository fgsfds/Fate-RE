/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
/* setup_projection_frame reserves 56 bytes. The jump continuations
 * share that frame, which starts at ESP+0 for Watcom 10.5 aborts.
 * The original caller passes no structure and owallmost_return frees it. */
struct wall_slots {
    long span, top_left, bottom_left, top_flags;
    long top_right, output_start, bottom_right, right_depth;
    long left_depth, right_column, scan, left_column;
    long intersection_depth, clip_flags;
};
extern long globalhoriz, view_height, viewingrange_scaled;
extern long wall_clip_top, wall_clip_bottom;
extern long xb1[], xb2[], yb1[], yb2[];

#define AT_BYTE_OFFSET(values, offset) (*(long *)((char *)(values) + (offset)))

/* The paths below share the register save and clipping coordinates. */
extern void owallmost_fill_clipped(void);
extern void owallmost_check_bottom(volatile struct wall_slots slots);
extern void owallmost_clip_top(volatile struct wall_slots slots);
extern void owallmost_fill_top(void);
extern void owallmost_clip_bottom(volatile struct wall_slots slots);
extern void owallmost_fill_bottom(void);
extern void owallmost_interpolate(volatile struct wall_slots slots);
extern void owallmost_return(volatile struct wall_slots slots);

extern long left_scan(void);
#pragma aux left_scan = value [ecx] modify exact [ecx];
extern void column_count(long);
#pragma aux column_count = parm [ecx] modify exact [ecx];
extern void span_width(long);
#pragma aux span_width = parm [eax] modify exact [eax];

extern long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];

extern void in_ax(long value);
#pragma aux in_ax = "" parm [eax] modify exact [];

extern long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];

extern void in_bx(long value);
#pragma aux in_bx = "" parm [ebx] modify exact [];

extern long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];

extern void in_cx(long value);
#pragma aux in_cx = "" parm [ecx] modify exact [];

extern long from_dx(void);
#pragma aux from_dx = value [edx] modify exact [];

extern void in_dx(long value);
#pragma aux in_dx = "" parm [edx] modify exact [];

extern long scan_index(void);
#pragma aux scan_index = value [edi] modify exact [edi];
extern long from_di(void);
#pragma aux from_di = value [edi] modify exact [];

extern void in_di(long value);
#pragma aux in_di = "" parm [edi] modify exact [];

extern long from_si(void);
#pragma aux from_si = value [esi] modify exact [];

extern void in_si(long value);
#pragma aux in_si = "" parm [esi] modify exact [];

extern long from_bp(void);
#pragma aux from_bp = value [ebp] modify exact [];

/* The byte and word stores align EDI before a doubleword fill. */
extern void align_clear_dwords(void);
#pragma aux align_clear_dwords = "test edi, 1" "je check_word_alignment" "stosb" "dec ecx" \
    "check_word_alignment:" "test edi, 2" "je aligned" "stosw" "sub ecx, 2" "aligned:" \
   modify exact [ecx edi];

extern void store_clear_byte(void);
#pragma aux store_clear_byte = "stosb" modify exact [edi];

extern void store_clear_word(void);
#pragma aux store_clear_word = "stosw" modify exact [edi];

extern void store_clear_words(void);
#pragma aux store_clear_words = "db 0f3h" "stosw" modify exact [ecx edi];

extern void store_clear_dwords(void);
#pragma aux store_clear_dwords = "rep stosd" modify exact [ecx edi];

extern long scale20(long value, long factor);
#pragma aux scale20 = "imul ebx" "shrd eax, edx, 20" \
    parm nomemory [eax] [ebx] value [eax] modify exact [eax edx];

extern long scale30(long value, long factor);
#pragma aux scale30 = "imul ebx" "shrd eax, edx, 30" \
    parm nomemory [eax] [ebx] value [eax] modify exact [eax edx];

#define FILL_CLIPPED_COLUMNS() do { \
    if ((unsigned long)from_cx() < 4) { \
        if (from_cx() & 1) \
            store_clear_byte(); \
        in_cx((unsigned long)from_cx() >> 1); \
        store_clear_words(); \
    } else { \
        align_clear_dwords(); \
        in_bx(from_cx()); \
        in_cx((unsigned long)from_cx() >> 2); \
        store_clear_dwords(); \
        if (from_bx() & 2) \
            store_clear_word(); \
        if (from_bx() & 1) \
            store_clear_byte(); \
    } \
} while (0)

extern void setup_projection_frame(void);
#pragma aux setup_projection_frame = "push ecx" "push esi" "push edi" "push ebp" "sub esp, 0x38" "mov ebp, eax" \
    modify exact [eax ebx ecx edx esi edi];

extern void select_top_fill(void);
#pragma aux select_top_fill = "cmp eax, 3" "db 75h, 46h" /* marker-rel8 +7,+8 */ modify exact [eax ebx ecx edx esi edi];

extern void in_al(unsigned char);
#pragma aux in_al = parm [al] modify exact [];

void owallmost(volatile struct wall_slots slots);
#pragma aux owallmost parm caller [] aborts;

void owallmost(volatile struct wall_slots slots)
{
    /* Compare the projected endpoints with the top and bottom clip limits. */
    setup_projection_frame();
    slots.scan = from_dx();
    in_si(from_bx());
    in_ax(wall_clip_top);
    in_bx(yb2[from_dx()]);
    in_di(from_dx());
    in_ax(scale20(from_ax(), from_bx()));
    slots.top_right = from_ax();
    in_bx(yb1[scan_index()]);
    in_ax(wall_clip_top);
    in_ax(scale20(from_ax(), from_bx()));
    in_cx(from_ax());
    slots.top_left = from_ax();
    in_bx(yb2[from_di()]);
    in_ax(wall_clip_bottom);
    in_ax(scale20(from_ax(), from_bx()));
    slots.bottom_right = from_ax();
    in_di(from_di());
    in_bx(yb1[from_di()]);
    in_ax(wall_clip_bottom);
    in_si((unsigned long)from_si() << 7);
    in_ax(scale20(from_ax(), from_bx()));
    slots.bottom_left = from_ax();
    in_al(from_si() < from_cx());
    in_dx(from_ax());
    in_dx(from_dx() & 0xff);
    in_bx(slots.top_right);
    in_dx(from_dx() * 2);
    in_al(from_si() < from_bx());
    in_ax(from_ax() & 0xff);
    in_cx(slots.bottom_right);
    in_dx(from_dx() + from_ax());
    in_al(from_si() > from_cx());
    in_ax(from_ax() & 0xff);
    in_ax(from_ax() << 2);
    in_di(slots.bottom_left);
    in_dx(from_dx() + from_ax());
    in_al(from_si() > from_di());
    in_ax(from_ax() & 0xff);
    in_di(slots.scan);
    in_ax(from_ax() << 3);
    in_di(from_di() << 2);
    in_dx(from_dx() + from_ax());
    in_ax(AT_BYTE_OFFSET(xb1, from_di()));
    slots.left_column = from_ax();
    in_ax(AT_BYTE_OFFSET(yb2, from_di()));
    slots.right_depth = from_ax();
    in_ax(AT_BYTE_OFFSET(xb2, from_di()));
    slots.right_column = from_ax();
    in_ax(AT_BYTE_OFFSET(yb1, from_di()));
    slots.left_depth = from_ax();
    in_ax(from_dx());
    slots.clip_flags = from_dx();
    in_ax(from_ax() & 3);
    in_dx(slots.left_column);
    slots.top_flags = from_ax();
    in_ax(slots.right_column);
    span_width(from_ax() - from_dx());
    in_ax(from_ax() * 2);
    in_cx(from_ax() + 2);
    in_bx(from_dx() * 2);
    in_ax(slots.top_flags);
    in_bx(from_bx() + from_bp());
    select_top_fill();
    in_di(from_bx());
    in_ax(0);
}

extern void finish_fully_clipped_wall(void);
#pragma aux finish_fully_clipped_wall = "jmp owallmost_return" aborts modify exact [];

void owallmost_fill_clipped(void);
#pragma aux owallmost_fill_clipped aborts;

void owallmost_fill_clipped(void)
{
    /* Fill all columns of a wall outside the visible height. */
    FILL_CLIPPED_COLUMNS();
    finish_fully_clipped_wall();
}

extern void select_full_height_destination(void);
#pragma aux select_full_height_destination = "mov edi, ebx" modify exact [eax edi];

extern void fill_bottom_clipped_wall(void);
#pragma aux fill_bottom_clipped_wall = "db 0ebh, 9eh" /* marker-rel8 -9,-8 */ aborts modify exact [];

void owallmost_check_bottom(volatile struct wall_slots slots);
#pragma aux owallmost_check_bottom parm caller [] aborts;

void owallmost_check_bottom(volatile struct wall_slots slots)
{
    /* Fill a wholly bottom-clipped wall with the pixel height. */
    in_ax(slots.clip_flags);
    in_ax(from_ax() & 0xc);
    if (from_ax() == 0xc) {
        in_ax(view_height);
        in_si(view_height);
        in_ax((unsigned long)from_ax() << 16);
        select_full_height_destination();
        in_ax(from_ax() + from_si());
        fill_bottom_clipped_wall();
    }
}

extern void read_top_boundary(void);
#pragma aux read_top_boundary = "test byte ptr [esp + 0x34], 3" "je owallmost_clip_bottom" modify exact [ebx edx eax];

extern void divide_top_clip_fraction(void);
#pragma aux divide_top_clip_fraction = "mov edx, eax" "sar edx, 2" "shl eax, 0x1e" "idiv ebx" modify exact [eax edx];

extern void project_top_intersection(void);
#pragma aux project_top_intersection = "imul ebx" "idiv ecx" modify exact [eax ebx edx];

void owallmost_clip_top(volatile struct wall_slots slots);
#pragma aux owallmost_clip_top parm caller [] aborts;

void owallmost_clip_top(volatile struct wall_slots slots)
{
    /* Project the top clipping intersection and trim the visible column range. */
    read_top_boundary();
    in_bx(slots.top_left);
    in_dx(slots.top_right);
    in_ax(from_si());
    in_bx(from_bx() - from_dx());
    in_ax(from_ax() - from_dx());
    divide_top_clip_fraction();
    in_cx(from_ax());
    in_dx(AT_BYTE_OFFSET(yb2, from_di()));
    in_ax(AT_BYTE_OFFSET(yb1, from_di()));
    in_bx(from_cx());
    in_ax(from_ax() - from_dx());
    in_ax(scale30(from_ax(), from_bx()));
    in_dx(AT_BYTE_OFFSET(yb2, from_di()));
    in_bx(AT_BYTE_OFFSET(xb1, from_di()));
    in_dx(from_dx() + from_ax());
    in_ax(AT_BYTE_OFFSET(xb2, from_di()));
    in_ax(from_ax() - from_bx());
    slots.intersection_depth = from_dx();
    slots.span = from_ax();
    in_bx(from_cx());
    in_ax(AT_BYTE_OFFSET(yb1, from_di()));
    in_cx(slots.intersection_depth);
    in_ax(scale30(from_ax(), from_bx()));
    in_bx(slots.span);
    project_top_intersection();
    in_cx(AT_BYTE_OFFSET(xb1, from_di()));
    in_dx(slots.top_flags);
    in_ax(from_ax() + from_cx());
    if (from_dx() == 2) {
        if (from_ax() >= from_cx()) {
            in_dx(slots.intersection_depth);
            slots.right_column = from_ax();
            slots.left_depth = from_dx();
        }
        in_dx(slots.scan);
        in_dx(from_dx());
        in_cx(xb2[from_dx()]);
        column_count(from_cx() - from_ax());
        in_ax(from_ax() * 2);
        in_ax(from_ax() + 2);
        in_cx(from_cx() * 2);
        in_di(from_ax() + from_bp());
    } else {
        if (from_ax() <= AT_BYTE_OFFSET(xb2, from_di())) {
            in_dx(slots.intersection_depth);
            slots.left_column = from_ax();
            slots.right_depth = from_dx();
        }
        in_cx(slots.scan);
        in_di(xb1[left_scan()]);
        span_width(from_ax() - from_di());
        in_ax(from_ax() * 2);
        in_di(from_di() * 2);
        in_cx(from_ax() + 2);
        in_di(from_di() + from_bp());
    }
}

void owallmost_fill_top(void);
#pragma aux owallmost_fill_top aborts;

void owallmost_fill_top(void)
{
    /* Clear columns above the visible top edge. */
    in_ax(0);
    FILL_CLIPPED_COLUMNS();
}

extern void read_bottom_boundary(void);
#pragma aux read_bottom_boundary = "test byte ptr [esp + 0x34], 0xc" "je owallmost_interpolate" modify exact [eax ebx ecx];

extern void divide_bottom_clip_fraction(void);
#pragma aux divide_bottom_clip_fraction = "mov edx, eax" "sar edx, 2" "shl eax, 0x1e" "idiv ebx" modify exact [edi eax edx];

extern void project_bottom_intersection(void);
#pragma aux project_bottom_intersection = "imul ebx" "idiv ecx" modify exact [eax ebx edx];

void owallmost_clip_bottom(volatile struct wall_slots slots);
#pragma aux owallmost_clip_bottom parm caller [] aborts;

void owallmost_clip_bottom(volatile struct wall_slots slots)
{
    /* Project the bottom clipping intersection and trim the visible column range. */
    read_bottom_boundary();
    in_bx(slots.bottom_left);
    in_cx(slots.bottom_right);
    in_ax(from_si());
    in_bx(from_bx() - from_cx());
    in_ax(from_ax() - from_cx());
    in_di(slots.scan);
    divide_bottom_clip_fraction();
    in_di(from_di() << 2);
    in_cx(from_ax());
    in_dx(AT_BYTE_OFFSET(yb2, from_di()));
    in_ax(AT_BYTE_OFFSET(yb1, from_di()));
    in_bx(from_cx());
    in_ax(from_ax() - from_dx());
    in_ax(scale30(from_ax(), from_bx()));
    in_dx(AT_BYTE_OFFSET(yb2, from_di()));
    in_bx(AT_BYTE_OFFSET(xb1, from_di()));
    in_dx(from_dx() + from_ax());
    in_ax(AT_BYTE_OFFSET(xb2, from_di()));
    in_ax(from_ax() - from_bx());
    slots.intersection_depth = from_dx();
    slots.span = from_ax();
    in_bx(from_cx());
    in_ax(AT_BYTE_OFFSET(yb1, from_di()));
    in_cx(slots.intersection_depth);
    in_ax(scale30(from_ax(), from_bx()));
    in_bx(slots.span);
    project_bottom_intersection();
    in_dx(slots.clip_flags);
    in_cx(AT_BYTE_OFFSET(xb1, from_di()));
    in_dx(from_dx() & 0xc);
    in_ax(from_ax() + from_cx());
    if (from_dx() == 8) {
        if (from_ax() >= from_cx()) {
            in_dx(slots.intersection_depth);
            slots.right_column = from_ax();
            slots.left_depth = from_dx();
        }
        in_dx(view_height);
        in_bx(view_height);
        in_dx((unsigned long)from_dx() << 16);
        in_dx(from_dx() + from_bx());
        in_bx(slots.scan);
        in_cx(xb2[from_bx()]);
        in_cx(from_cx() - from_ax());
        in_ax(from_ax() * 2);
        in_di(from_ax() + 2);
        in_cx(from_cx() * 2);
        in_ax(from_dx());
        in_di(from_di() + from_bp());
    } else {
        if (from_ax() <= AT_BYTE_OFFSET(xb2, from_di())) {
            in_dx(slots.intersection_depth);
            slots.left_column = from_ax();
            slots.right_depth = from_dx();
        }
        in_dx(slots.scan);
        in_bx(view_height);
        in_cx(view_height);
        in_dx(from_dx());
        in_di(xb1[from_dx()]);
        in_bx((unsigned long)from_bx() << 16);
        span_width(from_ax() - from_di());
        in_bx(from_bx() + from_cx());
        in_ax(from_ax() * 2);
        in_di(from_di() * 2);
        in_cx(from_ax() + 2);
        in_di(from_di() + from_bp());
        in_ax(from_bx());
    }
}

void owallmost_fill_bottom(void);
#pragma aux owallmost_fill_bottom aborts;

void owallmost_fill_bottom(void)
{
    /* Fill columns below the visible bottom edge with the pixel height. */
    FILL_CLIPPED_COLUMNS();
}

extern void project_right_endpoint(void);
#pragma aux project_right_endpoint = "imul ebx" "idiv ecx" modify exact [eax ecx edx];

extern void project_left_endpoint(void);
#pragma aux project_left_endpoint = "imul ebx" "idiv ecx" modify exact [eax ecx edx];

extern void compute_column_step(void);
#pragma aux compute_column_step = "mov eax, edx" "sar edx, 0x1f" "idiv ecx" modify exact [eax edx];

extern void check_output_word_alignment(void);
#pragma aux check_output_word_alignment = "test ecx, ecx" "db 74h, 43h" /* marker-rel8 +5,+6 */ "test al, 2" "db 74h, 10h" /* marker-rel8 +2 */ modify exact [eax ecx edx];

extern void step_left_output_pixel(void);
#pragma aux step_left_output_pixel = "add edx, esi" modify exact [edx];

extern void advance_aligned_start(void);
#pragma aux advance_aligned_start = "dec ecx" "db 74h, 2fh" /* marker-rel8 +3,+4 */ "sub ecx, 2" "db 72h, 22h" /* marker-rel8 +3,+4 */ modify exact [eax ecx edx];

extern void step_first_output_pixel(void);
#pragma aux step_first_output_pixel = "add edx, esi" modify exact [edx];

extern void keep_next_column_high_word(void);
#pragma aux keep_next_column_high_word = "and edi, 0xffff0000" modify exact [edi];

extern void advance_output_pair(void);
#pragma aux advance_output_pair = "sub ecx, 2" "db 73h, 0e3h" /* marker-rel8 -3,-2 */ "test cl, 1" "db 74h, 08h" /* marker-rel8 0,+1 */ modify exact [eax ecx edx];

extern void clamp_left_endpoint(void);
#pragma aux clamp_left_endpoint = "movsx edx, word ptr [eax]" "cmp edx, edi" "jle branch_495" "mov dx, word ptr [view_height]" \
    "mov word ptr [eax], dx" "branch_495:" modify exact [eax edx edi];

extern void clamp_right_endpoint(void);
#pragma aux clamp_right_endpoint = "add ebp, eax" "mov edx, dword ptr [view_height]" "movsx eax, word ptr [ebp]" "cmp eax, edx" \
    "db 7eh, 0ah" /* marker-rel8 0,+1 */ "mov ax, word ptr [view_height]" "mov word ptr [ebp], ax" modify exact [eax edx];

void owallmost_interpolate(volatile struct wall_slots slots);
#pragma aux owallmost_interpolate parm caller [] aborts;

void owallmost_interpolate(volatile struct wall_slots slots)
{
    /* Interpolate projected rows in column order and clamp both visible endpoints. */
    in_cx(slots.right_depth);
    in_bx(viewingrange_scaled);
    in_ax(from_si());
    project_right_endpoint();
    in_cx(slots.left_depth);
    in_bx(viewingrange_scaled);
    in_di(from_ax());
    in_ax(from_si());
    in_di((unsigned long)from_di() << 4);
    project_left_endpoint();
    in_cx(slots.right_column);
    in_dx(from_ax());
    in_si(slots.left_column);
    in_dx((unsigned long)from_dx() << 4);
    in_cx(from_cx() - from_si());
    in_dx(from_dx() - from_di());
    in_cx(from_cx() + 1);
    compute_column_step();
    in_bx(from_si() * 2);
    in_si(from_bx() + from_bp());
    slots.output_start = from_si();
    in_dx(globalhoriz);
    in_si(from_ax());
    in_dx((unsigned long)from_dx() << 16);
    in_ax(slots.output_start);
    in_dx(from_dx() + from_di());
    check_output_word_alignment();
    in_bx(from_dx());
    in_bx(from_bx() >> 16);
    *(short *)from_ax() = (short)from_bx();
    step_left_output_pixel();
    in_ax(from_ax() + 2);
    advance_aligned_start();
    in_bx(from_dx());
    step_first_output_pixel();
    in_bx(from_bx() >> 16);
    in_di(from_dx());
    keep_next_column_high_word();
    in_dx(from_dx() + from_si());
    in_bx(from_bx() + from_di());
    *(long *)from_ax() = from_bx();
    in_ax(from_ax() + 4);
    advance_output_pair();
    in_bx(from_dx());
    in_bx(from_bx() >> 16);
    *(short *)from_ax() = (short)from_bx();
    in_ax(slots.output_start);
    if (*(short *)from_ax() < 0)
        *(short *)from_ax() = 0;
    in_ax(slots.left_column);
    in_ax(from_ax() * 2);
    in_ax(from_ax() + from_bp());
    in_di(view_height);
    clamp_left_endpoint();
    in_ax(slots.right_column);
    in_ax(from_ax() * 2);
    in_ax(from_ax() + from_bp());
    if (*(short *)from_ax() < 0)
        *(short *)from_ax() = 0;
    in_ax(slots.right_column);
    in_ax(from_ax() * 2);
    clamp_right_endpoint();
}

extern void restore_wall_projection_frame(void);
#pragma aux restore_wall_projection_frame = "add esp, 0x38" "pop ebp" "pop edi" "pop esi" "pop ecx" \
    "ret" aborts modify exact [eax];

void owallmost_return(volatile struct wall_slots slots);
#pragma aux owallmost_return parm caller [] aborts;

void owallmost_return(volatile struct wall_slots slots)
{
    /* Return the clip flags and restore the caller registers. */
    in_ax(slots.clip_flags);
    restore_wall_projection_frame();
}
