/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
/* The frame begins at ESP after save_scan_frame pushes the two
 * register arguments. Watcom 10.5 aborts places the overlay at ESP+0.
 * All continuations share the same slots until wallfront_return. */
struct wall_slots {
    long wall_address, scan, first_scale, scale_factor, scale_base;
    long numerator_step, denominator_step, repeat, previous_texture, numerator;
};
extern long rx1[], rx2[], view_x1[], view_x2[], xb1[], xb2[], lwall[], swall[];
extern long xdimen, half_view_width, viewingrange_reciprocal_scaled;

/* The shared frame keeps several column indexes as byte offsets. */
#define COLUMN_AT_BYTE_OFFSET(columns, offset) (*(long *)((char *)(columns) + (offset)))

/* Follow the original internal entry points within the same stack frame.
 * The renderer's shared return removes this frame and restores registers.
 */
extern void prepwall_more_columns(volatile struct wall_slots slots);
extern void prepwall_last_pair(volatile struct wall_slots slots);
extern void prepwall_last_column(volatile struct wall_slots slots);
extern void wallfront_return(void);
#pragma aux wallfront_return aborts modify exact [];

extern long initial_numerator(void);
#pragma aux initial_numerator = value [eax] modify exact [eax];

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

extern void save_scan_frame(void);
#pragma aux save_scan_frame = "push ebx" "push ecx" "push esi" "push edi" "push ebp" "sub esp, 0x20" "push eax" \
    "push edx" "xor eax, eax" "mov al, byte ptr [edx + 0x16]" modify exact [eax ecx];

extern void read_scan_endpoints(void);
#pragma aux read_scan_endpoints = "mov eax, dword ptr [ecx*4 + view_x2]" \
    "mov ebp, dword ptr [ecx*4 + view_x2]" modify exact [eax];

extern void scale_start_numerator(void);
#pragma aux scale_start_numerator = "imul ebx" "shrd eax, edx, 5" "mov ebp, eax" "mov ebx, esi" \
    "mov eax, dword ptr [esp + 0x14]" \
    "imul ebx" "shrd eax, edx, 2" "mov edx, dword ptr [ecx*4 + rx2]" "add ebp, eax" modify exact [eax ebx edx];

extern void scale_start_denominator(void);
#pragma aux scale_start_denominator = "imul ebx" "shrd eax, edx, 0xb" "mov ebp, eax" "mov ebx, esi" \
    "mov eax, dword ptr [esp + 0x18]" "imul ebx" "shrd eax, edx, 2" \
    "mov ebx, dword ptr [viewingrange_reciprocal_scaled]" "lea esi, [eax + ebp]" \
    "mov eax, dword ptr [ecx*4 + view_x2]" "imul ebx" "shrd eax, edx, 0x13" modify exact [eax ebx edx esi];

extern void load_view_x2_for_scale(void);
#pragma aux load_view_x2_for_scale = "mov ebp, dword ptr [ecx*4 + view_x2]" modify exact [];

extern void begin_projection_samples(void);
#pragma aux begin_projection_samples = "imul ebx" "shrd eax, edx, 0x10" "mov ebp, eax" "mov dword ptr [esp + 0xc], eax" \
    "mov ecx, dword ptr [ecx*4 + xb1]" "test esi, esi" "db 74h, 3ah" /* marker-rel8 +1,+2 */ modify exact [eax ecx edx];

extern void project_first_column(void);
#pragma aux project_first_column = "mov edx, eax" "sar edx, 0x14" "shl eax, 0xc" "idiv ebx" "mov ebx, ebp" \
    "mov edi, eax" "imul ebx" "shrd eax, edx, 0x15" modify exact [eax ebx edx edi];

void prepwall(volatile struct wall_slots slots);
#pragma aux prepwall parm caller [] aborts;

void prepwall(volatile struct wall_slots slots)
{
    /* Set up the fixed-point texture-coordinate numerator, denominator and scale. */
    save_scan_frame();
    in_cx(slots.scan);
    in_ax(from_ax() << 3);
    in_si(xb1[from_cx()]);
    slots.repeat = from_ax();
    read_scan_endpoints();
    in_ax(from_ax() >> 2);
    in_dx(half_view_width);
    slots.numerator_step = from_ax();
    in_bx(initial_numerator());
    in_ax(view_x1[from_cx()]);
    in_bx(-from_bx());
    in_ax(from_ax() - from_bp());
    slots.numerator_step = from_bx();
    in_ax(from_ax() >> 8);
    in_bx(xdimen);
    slots.denominator_step = from_ax();
    in_ax(rx1[from_cx()]);
    in_si(from_si() - from_dx());
    scale_start_numerator();
    in_ax(rx1[from_cx()]);
    in_bx(xdimen);
    in_ax(from_ax() - from_dx());
    slots.numerator = from_bp();
    scale_start_denominator();
    slots.first_scale = from_ax();
    slots.scale_base = from_ax();
    load_view_x2_for_scale();
    in_ax(view_x1[from_cx()]);
    in_bx(viewingrange_reciprocal_scaled);
    in_ax(from_ax() - from_bp());
    begin_projection_samples();
    in_ax(slots.numerator);
    in_bx(from_si());
    project_first_column();
    in_dx(slots.first_scale);
    in_dx((unsigned long)from_dx() + from_ax());
    swall[from_cx()] = from_dx();
    in_dx(slots.repeat);
    in_di(from_di() * from_dx());
    in_dx(from_di() >> 18);
    lwall[from_cx()] = from_dx();
}

extern void check_for_four_columns(void);
#pragma aux check_for_four_columns = "lea edx, [ecx + 4]" "shl eax, 2" "mov ebp, ecx" \
    "mov ebx, dword ptr [eax + xb2]" "shl ebp, 2" "cmp edx, ebx" "jg prepwall_last_pair" modify exact [eax ebx edx];

extern void divide_column(void);
#pragma aux divide_column = "mov edx, eax" "sar edx, 0x14" "shl eax, 0xc" "idiv ebx" modify exact [eax edx];
extern void scale_column(void);
#pragma aux scale_column = "imul ebx" "shrd eax, edx, 0x15" modify exact [eax edx];

/* ESI holds the checked divisor and EDX the accumulated numerator.
 * Preserve the previous texture coordinate before projecting the next. */
#define PROJECT_NEXT_COLUMN() do { \
    in_bx(from_si()); \
    in_ax(from_dx()); \
    slots.previous_texture = from_di(); \
    divide_column(); \
    in_bx(slots.scale_factor); \
    in_di(from_ax()); \
    scale_column(); \
} while (0)

extern void initialize_texture_midpoint(void);
#pragma aux initialize_texture_midpoint = "mov ebp, eax" modify exact [];

extern void read_texture_midpoint(void);
#pragma aux read_texture_midpoint = "sar ebp, 1" modify exact [];

extern void average_texture_right(void);
#pragma aux average_texture_right = "add ebp, edi" modify exact [];

extern void compute_right_texture(void);
#pragma aux compute_right_texture = "sar ebp, 0x13" modify exact [];

extern void read_center_scale(void);
#pragma aux read_center_scale = "mov ebp, dword ptr [ecx*4 + swall]" "add ebp, edx" "sar ebp, 1" modify exact [];

extern void load_right_midpoint_scale(void);
#pragma aux load_right_midpoint_scale = "mov ebp, dword ptr [ecx*4 + swall+16]" \
    "add ebp, dword ptr [ecx*4 + swall+8]" "add ecx, 4" modify exact [ecx];

extern void store_right_midpoint_scale(void);
#pragma aux store_right_midpoint_scale = "sar ebp, 1" "mov dword ptr [ecx*4 + swall-4], ebp" \
    "jmp prepwall_more_columns" aborts modify exact [];

void prepwall_more_columns(volatile struct wall_slots slots);
#pragma aux prepwall_more_columns parm caller [] aborts;

void prepwall_more_columns(volatile struct wall_slots slots)
{
    unsigned long divisor;
    /* Project every fourth column and interpolate the three intervening columns. */
    in_ax(slots.scan);
    check_for_four_columns();
    in_ax(slots.numerator_step);
    in_dx(slots.numerator);
    in_dx((unsigned long)from_dx() + from_ax());
    in_bx(slots.denominator_step);
    slots.numerator = from_dx();
    divisor = (unsigned long)from_bx() + from_si();
    if (divisor) {
        in_si(divisor);
        PROJECT_NEXT_COLUMN();
        in_di((unsigned long)from_di() * slots.repeat);
        in_dx(slots.scale_base);
        in_ax(from_ax() + from_dx());
        COLUMN_AT_BYTE_OFFSET(swall, from_bp() + 16) = from_ax();
        in_ax(from_di());
        in_ax(from_ax() >> 18);
        COLUMN_AT_BYTE_OFFSET(lwall, from_bp() + 16) = from_ax();
    }
    in_ax(slots.previous_texture);
    in_ax(from_ax() + from_di());
    in_dx(from_ax());
    initialize_texture_midpoint();
    in_dx(from_dx() >> 19);
    read_texture_midpoint();
    lwall[from_cx() + 2] = from_dx();
    in_dx(slots.previous_texture);
    in_dx(from_dx() + from_bp());
    average_texture_right();
    in_dx(from_dx() >> 19);
    compute_right_texture();
    lwall[from_cx() + 1] = from_dx();
    in_dx(swall[from_cx() + 4]);
    lwall[from_cx() + 3] = from_bp();
    read_center_scale();
    in_dx(swall[from_cx()]);
    in_dx(from_dx() + from_bp());
    swall[from_cx() + 2] = from_bp();
    swall[from_cx() + 1] = from_dx() >> 1;
    load_right_midpoint_scale();
    store_right_midpoint_scale();
}

extern void check_for_two_columns(void);
#pragma aux check_for_two_columns = "lea edx, [ecx + 2]" "cmp edx, ebx" "jg prepwall_last_column" modify exact [eax edx];

void prepwall_last_pair(volatile struct wall_slots slots);
#pragma aux prepwall_last_pair parm caller [] aborts;

void prepwall_last_pair(volatile struct wall_slots slots)
{
    unsigned long divisor;
    /* Use the same interpolation for a final group of two columns. */
    check_for_two_columns();
    in_ax(slots.numerator_step);
    in_dx(slots.numerator);
    in_ax(from_ax() >> 1);
    in_dx((unsigned long)from_dx() + from_ax());
    in_ax(slots.denominator_step);
    in_ax(from_ax() >> 1);
    slots.numerator = from_dx();
    divisor = (unsigned long)from_ax() + from_si();
    if (divisor) {
        in_si(divisor);
        PROJECT_NEXT_COLUMN();
        in_bx(slots.scale_base);
        in_ax(from_ax() + from_bx());
        COLUMN_AT_BYTE_OFFSET(swall, from_bp() + 8) = from_ax();
        in_ax(slots.repeat);
        in_di((unsigned long)from_di() * from_ax());
        in_ax(from_di() >> 18);
        COLUMN_AT_BYTE_OFFSET(lwall, from_bp() + 8) = from_ax();
    }
    in_dx(slots.previous_texture);
    in_bx(swall[from_cx() + 2]);
    in_di(from_di() + from_dx());
    in_dx(swall[from_cx()]);
    in_cx(from_cx() + 2);
    in_dx(from_dx() + from_bx());
    in_di(from_di() >> 19);
    in_dx(from_dx() >> 1);
    lwall[from_cx() - 1] = from_di();
    swall[from_cx() - 1] = from_dx();
}

extern void check_last_denominator(void);
#pragma aux check_last_denominator = "add esi, eax" \
    "db 74h, 43h" /* marker-rel8 +3,+4 */ "mov eax, dword ptr [esp + 0x14]" \
    "mov ebp, dword ptr [esp + 0x24]" modify exact [eax esi];

extern void scale_last_texture(void);
#pragma aux scale_last_texture = "mov eax, esi" "imul ebx" "shrd eax, edx, 0x12" modify exact [eax edx];

extern void check_horizontal_flip(void);
#pragma aux check_horizontal_flip = "mov ax, word ptr [eax + 0xe]" "xor ah, ah" "and al, 8" "cwde" \
    "test eax, eax" "je near wallfront_return" modify exact [eax ecx];

extern void read_flip_repeat(void);
#pragma aux read_flip_repeat = "mov ebp, dword ptr [esp + 0x1c]" modify exact [];
extern void decrement_repeat(void);
#pragma aux decrement_repeat = "dec ebp" modify exact [];

extern void finish_projection(void);
#pragma aux finish_projection = "jmp near wallfront_return" aborts modify exact [];

void prepwall_last_column(volatile struct wall_slots slots);
#pragma aux prepwall_last_column parm caller [] aborts;

void prepwall_last_column(volatile struct wall_slots slots)
{
    /* Project a final column, clamp the texture endpoints and apply horizontal flip. */
    in_ax(slots.scan);
    in_dx(from_cx() + 1);
    if (from_dx() <= xb2[from_ax()]) {
        in_ax(slots.denominator_step);
        in_ax(from_ax() >> 2);
        check_last_denominator();
        in_ax(from_ax() >> 2);
        in_bx(from_si());
        in_ax(from_ax() + from_bp());
        divide_column();
        in_bx(slots.scale_factor);
        in_si(from_ax());
        scale_column();
        in_ax(from_ax() + slots.scale_base);
        in_bx(slots.repeat);
        swall[from_cx() + 1] = from_ax();
        scale_last_texture();
        lwall[from_cx() + 1] = from_ax();
    }
    in_ax(slots.scan);
    in_ax(xb1[from_ax()] << 2);
    if (COLUMN_AT_BYTE_OFFSET(lwall, from_ax()) < 0) {
        in_cx(0);
        COLUMN_AT_BYTE_OFFSET(lwall, from_ax()) = from_cx();
    }
    in_ax(slots.scan);
    in_ax(xb2[from_ax()] << 2);
    in_si(slots.repeat);
    if (COLUMN_AT_BYTE_OFFSET(lwall, from_ax()) >= from_si() && from_si() != 0) {
        in_dx(from_si() - 1);
        COLUMN_AT_BYTE_OFFSET(lwall, from_ax()) = from_dx();
    }
    in_ax(slots.wall_address);
    check_horizontal_flip();
    in_cx(slots.scan);
    read_flip_repeat();
    in_ax(slots.scan);
    decrement_repeat();
    in_cx(xb1[from_cx()]);
    slots.repeat = from_bp();
    goto test_flip;
flip_column:
    in_dx(slots.repeat);
    in_si(lwall[from_cx()]);
    in_cx(from_cx() + 1);
    in_dx(from_dx() - from_si());
    lwall[from_cx() - 1] = from_dx();
test_flip:
    if (from_cx() <= xb2[from_ax()])
        goto flip_column;
    finish_projection();
}
