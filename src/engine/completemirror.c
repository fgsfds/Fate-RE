/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
extern unsigned char sector[], chainstat, pow2char[], mirror_scanline[];
extern long mirror_z, mirror_row, transarea;
extern short mirror_sector;
extern long window_top, window_bottom, window_left, window_right;
extern long chainplace, frameplace, ylookup[];

extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [eax];
extern void write_vga_byte(unsigned port, unsigned value);
#pragma aux write_vga_byte = "out dx, al" parm [edx] [eax] modify exact [];
extern void completemirror_restore(void);
#pragma aux completemirror_restore aborts modify exact [];

extern void check_planar_bounds(void);
#pragma aux check_planar_bounds aborts modify exact [];

extern void check_linear_bounds(void);
#pragma aux check_linear_bounds aborts modify exact [];

extern void check_linear_row(void);
#pragma aux check_linear_row modify exact [];

extern void reverse_linear_row(void);
#pragma aux reverse_linear_row aborts modify exact [];

/* Register bindings emit no instructions and preserve values shared with the
 * original stack-resident bounds and planar pixel-copy kernels. */
extern long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];

extern void in_ax(long value);
#pragma aux in_ax = "" parm [eax] modify exact [];

extern void in_al(unsigned char);
#pragma aux in_al = "" parm [al] modify exact [];
extern unsigned char from_al(void);
#pragma aux from_al = value [al] modify exact [];

extern long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];

extern void in_bx(long value);
#pragma aux in_bx = "" parm [ebx] modify exact [];

extern long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];

/* Keep the next clipping calculation in ECX. */
extern void set_width(long value);
#pragma aux set_width = parm [ecx] modify exact [ecx];
extern void in_cx(long value);
#pragma aux in_cx = "" parm [ecx] modify exact [];

extern long from_dx(void);
#pragma aux from_dx = value [edx] modify exact [];

extern void in_dx(long value);
#pragma aux in_dx = "" parm [edx] modify exact [];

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

extern void begin_mirror_reversal(void);
#pragma aux begin_mirror_reversal = "push ebx" "push ecx" "push edx" "push esi" "push edi" "push ebp" "sub esp, 0x10" \
    modify exact [eax edx];

/* The original mirror cursor slots survive the VGA port and byte reads. */
extern void advance_planar_left_bound(void);
#pragma aux advance_planar_left_bound = "lea ecx, [ebp + 1]" "mov [esp + 8], ecx" modify exact [ecx];

/* The source span is in EAX before EDX becomes the VGA port. */
extern void plane_span(long);
#pragma aux plane_span = parm [eax] modify exact [edx];
extern void begin_plane_iteration(void);
#pragma aux begin_plane_iteration = "xor ebp, ebp" modify exact [eax ecx];

extern void read_planar_bytes(void);
#pragma aux read_planar_bytes = "test cl, 1" "je local_branch_1b6" "movsb" "local_branch_1b6:" \
    "shr ecx, 2" "jae local_branch_1bd" "movsw" "local_branch_1bd:" "rep movsd" \
    modify exact [edi esi ecx ebx];

extern void advance_plane_buffer(void);
#pragma aux advance_plane_buffer = "add ebp, edi" modify exact [eax ebx ecx];

extern void advance_planar_write_scratch(void);
#pragma aux advance_planar_write_scratch = "add ebp, ecx" modify exact [eax edi edx esi];
extern void load_planar_write_scratch(void);
#pragma aux load_planar_write_scratch = "lea esi, [ebp - 1]" modify exact [esi ebx];

/* Keep EDX out of the loop count allocation so Watcom uses ECX. */
extern long reverse_scanline_dword(long value);
#pragma aux reverse_scanline_dword = "bswap eax" parm [eax] value [eax] modify exact [eax edx];
extern void reverse_bytes_on_plane(void);
#pragma aux reverse_bytes_on_plane = "shr ecx, 1" "jae local_branch_259" "mov al, byte ptr [esi]" "dec esi" \
    "mov byte ptr [edi], al" "inc edi" "local_branch_259:" "shr ecx, 1" "jae local_branch_26e" \
    "mov ax, word ptr [esi - 1]" "sub esi, 2" "ror ax, 8" "mov word ptr [edi], ax" "add edi, 2" \
    "local_branch_26e:" modify exact [eax ecx edi esi];

extern void read_next_planar_row(void);
#pragma aux read_next_planar_row = "mov ebp, [esp + 4]" "inc ebp" modify exact [eax];

/* Cursor slots are shared with the later reversal loops. */
extern void advance_right_cursor(void);
#pragma aux advance_right_cursor = "lea ebp, [eax - 1]" modify exact [eax];
extern void read_marker_byte(void);
#pragma aux read_marker_byte = "mov al, byte ptr [edx + eax]" modify exact [eax];

extern void load_left_clamp(void);
#pragma aux load_left_clamp = "mov ebp, [esp + 8]" modify exact [];

extern unsigned char read_right_alignment_byte(void);
#pragma aux read_right_alignment_byte = value [dl] modify exact [];
extern void keep_right_alignment_byte(unsigned char value);
#pragma aux keep_right_alignment_byte = "" parm [dl] modify exact [];

extern void load_linear_window_top(void);
#pragma aux load_linear_window_top = "mov esi, [window_top]" modify exact [ebx ecx esi];

extern void load_linear_y_offset(void);
#pragma aux load_linear_y_offset = "mov ebp, [esi*4 + ylookup]" modify exact [edx esi];
extern void save_linear_row_count(void);
#pragma aux save_linear_row_count = "mov [esp + 4], ecx" modify exact [edi];

extern void load_window_right(void);
#pragma aux load_window_right = "mov ebp, dword ptr [window_right]" modify exact [];

extern void reflect_linear_destination_start(void);
#pragma aux reflect_linear_destination_start = "sub ebp, esi" modify exact [ebx];

extern void begin_linear_row_loop(void);
#pragma aux begin_linear_row_loop = "sub ebp, edi" "jmp check_linear_row" modify exact [eax];

extern void copy_linear_row_to_scratch(void);
#pragma aux copy_linear_row_to_scratch = "test cl, 1" "je local_branch_426" "movsb" "local_branch_426:" "shr ecx, 2" \
    "jae local_branch_42d" "movsw" "local_branch_42d:" "rep movsd" modify exact [ecx edi esi];

extern void reverse_linear_bytes(void);
#pragma aux reverse_linear_bytes = "shr ecx, 1" "jae local_branch_459" "mov al, byte ptr [esi]" "dec esi" \
    "mov byte ptr [edi], al" "inc edi" "local_branch_459:" "shr ecx, 1" "jae local_branch_46e" \
    "mov ax, word ptr [esi - 1]" "sub esi, 2" "ror ax, 8" "mov word ptr [edi], ax" "add edi, 2" \
    "local_branch_46e:" modify exact [eax ecx edi esi];

extern void finish_linear_row_loop(void);
#pragma aux finish_linear_row_loop = "jmp near completemirror_restore" aborts modify exact [eax];

/* This entry reserves 16 bytes itself in begin_mirror_reversal. Watcom
 * models an aborts routine's first stack argument at ESP+0, so this
 * volatile overlay addresses that private frame after the pushes.
 * Real callers pass no arguments. The shared restore tail frees the frame. */
struct mirror_slots { long scratch, row, left, right; };
void completemirror(volatile struct mirror_slots slots);
#pragma aux completemirror parm caller [] aborts;

void completemirror(volatile struct mirror_slots slots)
{
    long remaining;
    begin_mirror_reversal();
    if (!chainstat)
        goto linear_backend;
    write_vga_byte(0x3ce, 4);
    write_vga_byte(0x3c4, 2);
    /* Find the marked bounds in the four VGA planes. */
    in_ax(window_left);
    slots.left = from_ax();
    in_ax(window_right);
    in_dx(mirror_sector);
    slots.right = from_ax();
    in_ax(40 * from_dx());
    in_dx(mirror_z);
    if (from_dx() <= *(const long *)(sector + from_ax() + 4))
        check_planar_bounds();
    if (from_dx() >= *(const long *)(sector + from_ax() + 8))
        check_planar_bounds();
    /* Locate the first visible pixel using the planar read selector. */
    for (;;) {
        in_ax(slots.right);
        load_left_clamp();
        if (from_ax() < from_bp())
            break;
        in_ax(from_bp());
        in_dx(0x3cf);
        in_ax(from_ax() & 3);
        write_vga_byte(from_dx(), from_ax());
        in_dx(mirror_row);
        in_ax(chainplace);
        in_bx(ylookup[from_dx()]);
        in_dx(from_bp());
        in_ax(from_ax() + from_bx());
        in_dx(from_dx() >> 2);
        in_dx(from_dx() + from_ax());
        in_ax(0);
        in_al(*(const volatile unsigned char *)from_dx());
        if (from_ax() != 255)
            break;
        advance_planar_left_bound();
    }

    /* Scan the opposite edge without changing the left limit. */
    in_si(slots.left);
    for (;;) {
        in_ax(slots.right);
        if (from_ax() < from_si())
            break;
        in_dx(0x3cf);
        in_ax(from_ax() & 3);
        write_vga_byte(from_dx(), from_ax());
        in_dx(mirror_row);
        in_ax(chainplace);
        in_di(ylookup[from_dx()]);
        in_dx(slots.right);
        in_ax(from_ax() + from_di());
        in_dx(from_dx() >> 2);
        in_dx(from_dx() + from_ax());
        in_ax(0);
        in_al(*(const volatile unsigned char *)from_dx());
        if (from_ax() != 255)
            break;
        --slots.right;
    }

    /* Restore one border pixel where the marker narrowed the span. */
    in_ax(slots.left);
    if (from_ax() > window_left) {
        in_bx(from_ax() - 1);
        slots.left = from_bx();
    }
    in_ax(slots.right);
    if (from_ax() < window_right) {
        in_si(from_ax() + 1);
        slots.right = from_si();
    }
    /* Account for the visible mirror rectangle. */
    in_ax(slots.right);
    in_di(slots.left);
    if (from_ax() < from_di())
        completemirror_restore();
    in_bx(window_top);
    in_dx(from_ax());
    in_ax(window_bottom);
    in_dx(from_dx() - from_di());
    in_ax(from_ax() - from_bx());
    in_ax(from_ax() * from_dx());
    in_cx(transarea);
    in_cx(from_cx() + from_ax());
    slots.row = from_bx();
    transarea = from_cx();
    goto test_planar_row;
planar_row:
    /* Read the row into scratch one plane at a time. */
    in_bx(slots.right);
    in_bx(from_bx() - slots.left);
    begin_plane_iteration();
    if (from_bx() >= 3)
        in_bx(3);
    goto test_plane_read;
copy_plane_in:
    in_ax(slots.right);
    in_cx(slots.left);
    in_ax(from_ax() + 1);
    in_cx(from_cx() + from_bx());
    in_ax(from_ax() - from_cx());
    plane_span(from_ax());
    in_ax(from_ax() + 3);
    in_ax(from_ax() >> 2);
    /* Retain the original read count across the port selection. */
    slots.scratch = from_ax();
    in_ax(from_cx());
    in_dx(0x3cf);
    in_ax(from_ax() & 3);
    write_vga_byte(from_dx(), from_ax());
    in_ax(slots.row);
    in_di((long)mirror_scanline);
    in_dx(chainplace);
    in_si(ylookup[from_ax()]);
    in_cx(from_cx() >> 2);
    in_si(from_si() + from_dx());
    in_di(from_di() + from_bp());
    in_si(from_si() + from_cx());
    in_cx(slots.scratch);
    read_planar_bytes();
    in_di(slots.scratch);
    in_bx(from_bx() - 1);
    advance_plane_buffer();
test_plane_read:
    if (from_bx() >= 0)
        goto copy_plane_in;
    /* Recalculate the destination plane and write pixels in reverse order. */
    in_bx(slots.right);
    in_bx(from_bx() - slots.left);
    begin_plane_iteration();
    if (from_bx() >= 3)
        in_bx(3);
    goto test_plane_write;
copy_plane_out:
    in_cx(slots.right);
    in_ax(slots.left);
    in_cx(from_cx() + 1);
    in_ax(from_ax() + from_bx());
    in_dx(window_left);
    set_width(from_cx() - from_ax());
    in_si(window_right);
    in_cx(from_cx() + 3);
    in_si(from_si() + from_dx());
    in_cx(from_cx() >> 2);
    in_si(from_si() - from_ax());
    in_ax(from_cx());
    in_ax(from_ax() << 2);
    in_ax(from_ax() - 4);
    in_si(from_si() - from_ax());
    in_dx(from_si() & 3);
    in_al(pow2char[from_dx()]);
    in_dx(0x3c5);
    in_ax(from_ax() & 255);
    in_di(slots.row);
    write_vga_byte(from_dx(), from_ax());
    /* Address the destination plane and end of the buffered source. */
    advance_planar_write_scratch();
    in_dx(chainplace);
    in_ax(ylookup[from_di()]);
    in_di(from_si());
    in_ax(from_ax() + from_dx());
    load_planar_write_scratch();
    in_di(from_di() >> 2);
    in_si(from_si() + (long)mirror_scanline);
    in_di(from_di() + from_ax());
    in_bx(from_bx() - 1);
    reverse_bytes_on_plane();
    remaining = from_cx();
    if (remaining != 0) {
        do {
            in_ax(*(const long *)(from_si() - 3));
            in_si(from_si() - 4);
            in_ax(reverse_scanline_dword(from_ax()));
            *(long *)from_di() = from_ax();
            in_di(from_di() + 4);
        } while (--remaining != 0);
    }
test_plane_write:
    if (from_bx() >= 0)
        goto copy_plane_out;
    read_next_planar_row();
    faketimerhandler();
    slots.row = from_bp();
test_planar_row:
    in_ax(slots.row);
    if (from_ax() <= window_bottom)
        goto planar_row;
    completemirror_restore();

linear_backend:
    /* The linear framebuffer uses byte offsets and the row stride. */
    in_ax(window_right);
    in_dx(0);
    in_bx(window_left);
    slots.left = from_dx();
    in_ax(from_ax() - from_bx());
    in_dx(mirror_sector);
    slots.right = from_ax();
    in_ax(40 * from_dx());
    in_dx(mirror_z);
    if (from_dx() <= *(const long *)(sector + from_ax() + 4))
        check_linear_bounds();
    if (from_dx() >= *(const long *)(sector + from_ax() + 8))
        check_linear_bounds();
    in_dx(mirror_row);
    in_ax(frameplace);
    in_ax(from_ax() + ylookup[from_dx()]);
    in_dx(from_bx() + from_ax());
    /* Trim the linear rectangle to the marker edges. */
    for (;;) {
        in_ax(slots.left);
        read_marker_byte();
        if ((from_ax() & 255) != 255)
            break;
        in_ax(slots.right);
        in_cx(slots.left);
        if (from_ax() < from_cx())
            break;
        in_si(from_cx() + 1);
        slots.left = from_si();
    }

    in_di(slots.left);
    for (;;) {
        in_ax(slots.right);
        read_marker_byte();
        if ((from_ax() & 255) != 255)
            break;
        in_ax(slots.right);
        if (from_ax() < from_di())
            break;
        advance_right_cursor();
        slots.right = from_bp();
    }

    load_left_clamp();
    if (from_bp() > 0) {
        in_ax(from_bp() - 1);
        slots.left = from_ax();
    }
    in_ax(window_right);
    in_dx(window_left);
    in_bx(slots.right);
    in_ax(from_ax() - from_dx());
    if (from_ax() > from_bx()) {
        in_cx(from_bx() + 1);
        slots.right = from_cx();
    }
    keep_right_alignment_byte((unsigned char)slots.right);
    in_ax(window_right);
    keep_right_alignment_byte(read_right_alignment_byte() | 3);
    in_si(window_left);
    *(volatile unsigned char *)&slots.right = read_right_alignment_byte();
    in_ax(from_ax() - from_si());
    if (from_ax() < slots.right)
        slots.right = from_ax();
    in_ax(slots.right);
    in_dx(slots.left);
    if (from_ax() < from_dx())
        completemirror_restore();
    in_cx(window_bottom);
    in_bx(from_ax());
    load_linear_window_top();
    in_bx(from_bx() - from_dx());
    in_cx(from_cx() - from_si());
    in_ax(from_bx() * from_cx());
    in_di(transarea);
    load_linear_y_offset();
    in_dx(window_left);
    in_si(window_left);
    save_linear_row_count();
    in_di(from_di() + from_ax());
    in_ax(frameplace);
    transarea = from_di();
    in_di(slots.right);
    in_ax(from_ax() + from_bp());
    load_window_right();
    slots.right = from_bx();
    in_dx(from_dx() + from_ax());
    reflect_linear_destination_start();
    in_bx(from_bx() + 1);
    begin_linear_row_loop();
    /* Copy into scratch before reversing the overlapping destination. */
    in_si(slots.left);
    in_di((long)mirror_scanline);
    in_si(from_si() + 1);
    in_cx(from_bx());
    in_si(from_si() + from_dx());
    copy_linear_row_to_scratch();
    in_ax(slots.right);
    in_cx(slots.right);
    in_si((long)mirror_scanline);
    in_di(from_dx() + from_bp());
    in_al(mirror_scanline[from_ax() - 1]);
    in_si(from_si() + from_cx());
    /* Duplicate the final visible sample before reversing the row. */
    mirror_scanline[from_cx()] = from_al();
    in_cx(from_bx());
    reverse_linear_bytes();
    remaining = from_cx();
    if (remaining != 0) {
        do {
            in_ax(*(const long *)(from_si() - 3));
            in_si(from_si() - 4);
            in_ax(reverse_scanline_dword(from_ax()));
            *(long *)from_di() = from_ax();
            in_di(from_di() + 4);
        } while (--remaining != 0);
    }
    in_di(slots.row);
    in_si(ylookup[1]);
    faketimerhandler();
    in_di(from_di() - 1);
    in_dx(from_dx() + from_si());
    slots.row = from_di();
    if (slots.row >= 0)
        reverse_linear_row();
    finish_linear_row_loop();
}
