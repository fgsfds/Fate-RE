/* Set the parallax column depths for the active projected wall span.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_scan[0x40];
    long scan;
} SkyDepthFrame;

extern const volatile unsigned char parallax_type;
extern const volatile short per_column_angles[], sine_table[], scan_next[];
extern const volatile long left_bound[], right_bound[], viewing_range;
extern volatile long sky_values[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_edi(void), from_ebp(void), from_edx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
extern short ax(short), read_ax(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux read_ax = "" value [ax] modify exact [];
extern unsigned char al(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];

extern void sky_depth_frame(volatile SkyDepthFrame *);
#pragma aux sky_depth_frame = "" parm [ebx] modify exact [];

int sky_depth_uses_cosine(void)
{
    volatile SkyDepthFrame frame;
    Dword span;
    sky_depth_frame(&frame);
    eax(0);
    span = edi(frame.scan);
    al(parallax_type);
    edi(span * 4);
    return from_eax() == 2;
}

extern long scale_cosine_depth(long, long);
#pragma aux scale_cosine_depth parm [eax] [ebx] value [eax] modify exact [eax edx];

void calculate_cosine_depth(void)
{
    Dword column = from_edi();
    Dword angle = eax(per_column_angles[column]);
    Dword scale, value;
    angle = eax(angle + 512u);
    angle = eax(angle & 2047u);
    ax(sine_table[angle]);
    scale = ebx(viewing_range);
    angle = eax(read_ax());
    column = edi(column + 1);
    value = scale_cosine_depth(angle, scale);
    sky_values[column - 1] = value;
}

#pragma aux read_sky_depth_left parm [edi] value [ebp];
long read_sky_depth_left(Dword scan_bytes)
{
    return *(const volatile long *)((const volatile unsigned char *)left_bound + scan_bytes);
}

void load_flat_depth_bounds(void)
{
    Dword scan_bytes = from_edi();
    edx(viewing_range);
    eax(*(const volatile long *)((const volatile unsigned char *)right_bound + scan_bytes));
}

void setup_flat_depth_fill(void)
{
    Dword first = from_ebp(), last = from_eax();
    Dword destination, length;
    destination = edi(first);
    length = eax(last - first);
    destination = edi(destination * 4);
    ecx(length + 1);
    edi(destination + (Dword)sky_values);
    eax(from_edx());
}

void next_sky_scan(void)
{
    volatile SkyDepthFrame frame;
    Dword scan;
    sky_depth_frame(&frame);
    scan = eax(frame.scan);
    eax(scan_next[scan]);
}
