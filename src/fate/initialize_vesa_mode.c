extern void copy_vesa_mode_list(const volatile short *source, short *destination);
#pragma aux copy_vesa_mode_list parm routine [eax] [edx] modify exact [eax ebx edx];

void copy_vesa_mode_list(const volatile short *source, short *destination)
{
    short mode;

    while (*source != -1) {
        mode = *source;
        *destination = mode;
        ++source;
        ++destination;
    }
    *destination = -1;
}

extern unsigned video_pitch, video_height;
extern volatile unsigned display_page_bytes, use_software_framebuffer;
extern void * volatile software_framebuffer, * volatile draw_page_address;
extern unsigned multiply_video_pitch_by_height(unsigned);
extern unsigned flags_from_edi(void);
#pragma aux flags_from_edi = "" value [edi] modify exact [];
#pragma aux multiply_video_pitch_by_height = "imul eax,dword ptr video_height" "mov edi,1" parm [eax] value [eax] modify exact [edi];

extern void setup_software_framebuffer(void);
#pragma aux setup_software_framebuffer parm routine [] modify exact [eax edx edi];
void setup_software_framebuffer(void)
{
    unsigned long page_size;
    void *page;

    page_size = multiply_video_pitch_by_height(video_pitch);
    display_page_bytes = page_size;
    page = software_framebuffer;
    use_software_framebuffer = flags_from_edi();
    draw_page_address = page;
}
