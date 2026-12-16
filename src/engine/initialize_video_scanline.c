/* Initialize the linear scanline offsets for the selected video mode. */
typedef long S32;
typedef unsigned long U32;
extern S32 ylookup[];

/* The preceding setup supplies offset, pitch and final row in EDX, ESI, EDI.
 * The original control flow continues after the loop without a return. */
void initialize_video_scanline_loop(U32 offset, U32 pitch, S32 last);
#pragma aux initialize_video_scanline_loop parm [edx] [esi] [edi] modify exact [eax edx] aborts;
void initialize_video_scanline_loop(U32 offset, U32 pitch, S32 last)
{
    U32 row = 0;
    goto test;
loop:
    ylookup[row] = (S32)offset;
    ++row;
    offset += pitch;
test:
    if ((S32)row <= last)
        goto loop;
}
