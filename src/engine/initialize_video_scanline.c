/* Initialize the linear scanline offsets for the selected video mode. */
typedef long S32;
typedef unsigned long U32;
extern S32 ylookup[];
extern S32 video_pitch, presentation_height;
extern unsigned char chainstat;
extern S32 display_page_count, numpages_fate;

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

/* These values are consumed in place by the scanline loop. */
S32 initialize_video_scanline_zero(void);
#pragma aux initialize_video_scanline_zero value [edx] modify exact [edx];
S32 initialize_video_scanline_zero(void) { return 0; }

S32 initialize_video_scanline_pitch(void);
#pragma aux initialize_video_scanline_pitch value [esi] modify exact [esi];
S32 initialize_video_scanline_pitch(void) { return video_pitch; }

S32 initialize_video_scanline_last(void);
#pragma aux initialize_video_scanline_last value [edi] modify exact [edi];
S32 initialize_video_scanline_last(void) { return presentation_height; }

S32 initialize_video_page_one(void);
#pragma aux initialize_video_page_one value [ebp];
S32 initialize_video_page_one(void) { return 1; }

unsigned char initialize_video_page_chain(void);
#pragma aux initialize_video_page_chain value [dh];
unsigned char initialize_video_page_chain(void) { return chainstat; }

extern S32 video_from_ebp(void);
#pragma aux video_from_ebp = "" value [ebp] modify exact [];
void initialize_video_page_store(void);
#pragma aux initialize_video_page_store aborts;
void initialize_video_page_store(void) { display_page_count = video_from_ebp(); }

extern unsigned char video_high_byte(U32);
extern S32 video_in_eax(S32);
#pragma aux video_high_byte = "" parm [edx] value [dh] modify exact [];
#pragma aux video_in_eax = "" parm [eax] value [eax] modify exact [];
void initialize_video_page_update(U32 flags);
#pragma aux initialize_video_page_update parm [edx] modify exact [eax] aborts;
void initialize_video_page_update(U32 flags)
{
    if (video_high_byte(flags))
        display_page_count = video_in_eax(numpages_fate);
}

extern unsigned char video_backend;
extern S32 video_page_count;
void initialize_video_clamp_pages(void);
#pragma aux initialize_video_clamp_pages modify exact [eax] aborts;
void initialize_video_clamp_pages(void)
{
    if (video_in_eax((S32)video_backend) == 1) {
        S32 pages = video_page_count;
        if (pages >= 8) pages = 8;
        display_page_count = video_in_eax(pages);
    }
}


void initialize_video_stereo_pages(void);
#pragma aux initialize_video_stereo_pages modify exact [eax] aborts;
void initialize_video_stereo_pages(void)
{
    if (video_in_eax((S32)video_backend) >= 3)
        display_page_count = 4;
}

extern S32 picking_x, picking_y, half_view_width, view_height;
void initialize_video_picking_center(void);
#pragma aux initialize_video_picking_center modify exact [eax] aborts;
void initialize_video_picking_center(void)
{
    if (picking_x < 0) {
        picking_x = half_view_width;
        picking_y = view_height >> 1;
    }
}

extern S32 qsetmode;
void initialize_video_mode_number(void);
#pragma aux initialize_video_mode_number modify exact [] aborts;
void initialize_video_mode_number(void) { qsetmode = 200; }
