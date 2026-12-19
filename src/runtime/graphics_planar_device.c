/* Step the planar cursor with the original instruction sequences. */
extern void step_planar_right_body(void);
#pragma aux step_planar_right_body = 0x05 0xd0 0xc5 0x83 0xdf 0x00 modify exact [eax];

void step_planar_right(void);
#pragma aux step_planar_right modify exact [eax];
void step_planar_right(void)
{
    step_planar_right_body();
}

extern void step_planar_left_body(void);
#pragma aux step_planar_left_body = 0x05 0xd0 0xcd 0x83 0xd7 0x00 modify exact [eax];

void step_planar_left(void);
#pragma aux step_planar_left modify exact [eax];
void step_planar_left(void)
{
    step_planar_left_body();
}

/* Step the interleaved plane cursor. */
typedef union {
    unsigned whole;
    unsigned short word[2];
    short signed_word[2];
} PlanarCursor;

unsigned step_interleaved_up(unsigned);
#pragma aux step_interleaved_up parm [edi] value [edi] modify exact [edi];
unsigned step_interleaved_up(unsigned pixel)
{
    PlanarCursor cursor;
    cursor.whole = pixel;
    if ((short)(cursor.word[0] + 0x6000) < 0) {
        cursor.word[0] += 0x6000;
        cursor.word[0] -= 0x7fa6;
    } else {
        cursor.word[0] += 0x6000;
    }
    cursor.word[0] -= 0x5a;
    return cursor.whole;
}

unsigned step_interleaved_down(unsigned);
#pragma aux step_interleaved_down parm [edi] value [edi] modify exact [edi];
unsigned step_interleaved_down(unsigned pixel)
{
    PlanarCursor cursor;
    cursor.whole = pixel;
    cursor.word[0] -= 0x6000;
    if (cursor.signed_word[0] < 0)
        cursor.word[0] += 0x7fa6;
    cursor.word[0] += 0x5a;
    return cursor.whole;
}

/* Prepare the VGA read-map selector for even and interleaved planes. */
extern void set_plane_selector(unsigned);
#pragma aux set_plane_selector = "" parm [ebx] modify exact [];
extern unsigned plane_index(void);
#pragma aux plane_index = value [edi] modify exact [];
extern unsigned char plane_number(void);
#pragma aux plane_number = value [bh] modify exact [];
extern void set_plane_number(unsigned char);
#pragma aux set_plane_number = "" parm [bh] modify exact [];

void select_interleaved_plane(void);
#pragma aux select_interleaved_plane modify exact [eax ebx];
void select_interleaved_plane(void)
{
    set_plane_selector(0x202);
    if (plane_index() & 1)
        set_plane_number(plane_number() + 1);
}

unsigned four_plane_selector(void);
#pragma aux four_plane_selector value [ebx] modify exact [ebx];
unsigned four_plane_selector(void)
{
    return 0x301;
}
