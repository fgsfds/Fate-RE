/* Skip occluded columns and calculate the first masked-wall destination. */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_first[0x20];
    long first;
    unsigned char before_last[4];
    long last;
    unsigned char before_step[0x18];
    long step;
    Dword destination;
    unsigned char before_column[4];
    long column;
    unsigned char trailing[0x10];
} MaskWallFrame;

extern const volatile long windowx1, viewoffset;
extern const volatile Dword chainplace, frameplace;
extern const volatile short startumost[], startdmost[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), from_eax(void), from_ebx(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
extern short dx(short);
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
extern void use_frame(volatile MaskWallFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];

void trim_wall_start_column_scan(void)
{
    volatile MaskWallFrame frame;
    long first;
    use_frame(&frame);
    first = eax(frame.first);
    ebx(frame.last);
    frame.column = first;
}

int trim_wall_column_is_open(void)
{
    volatile MaskWallFrame frame;
    long x;
    short upper;
    use_frame(&frame);
    x = eax(frame.column);
    x = eax(x + windowx1);
    upper = dx(startumost[x]);
    return upper <= startdmost[x];
}

int trim_wall_passed_last_column(void)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    return (long)from_ebx() < frame.column;
}

void trim_wall_advance_column(void)
{
    volatile MaskWallFrame frame;
    long step;
    use_frame(&frame);
    step = eax(frame.step);
    frame.column += step;
}

void trim_wall_locate_planar_column(void)
{
    volatile MaskWallFrame frame;
    long x;
    Dword base;
    use_frame(&frame);
    x = eax(frame.column);
    x = eax(x + viewoffset);
    base = edx(chainplace);
    x = eax(x >> 2);
    frame.destination = edx(base + x);
}

void trim_wall_locate_linear_column(void)
{
    volatile MaskWallFrame frame;
    Dword x, buffer;
    use_frame(&frame);
    x = eax(frame.column);
    buffer = ecx(frameplace);
    edx(viewoffset);
    eax(x + buffer);
}

#pragma aux trim_wall_store_column_destination parm [edx];
void trim_wall_store_column_destination(Dword base)
{
    volatile MaskWallFrame frame;
    use_frame(&frame);
    frame.destination = edx(base + from_eax());
}
