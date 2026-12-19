/* VBE controller discovery, mode selection and page addressing.
 * The frame spans 0x120 bytes. The register bindings below
 * preserve Watcom's allocation across the BIOS calls and the two paths. */
#pragma pack(1)
typedef struct {
    unsigned short attributes;
    unsigned char window_a, window_b;
    unsigned short granularity;
    unsigned char window_fields[10];
    short pitch, width, height;
    unsigned char character_x, character_y, planes, depth, banks, model;
    unsigned char bank_size, extra_pages, reserved[10];
    long video_base;
    unsigned char other[212];
} VesaModeInfo;

typedef struct {
    unsigned char signature[4], general[10];
    unsigned long mode_list;
    unsigned char other[494];
} VesaController;

typedef struct {
    unsigned short ax, bx, cx, dx, si, di, carry, reserved;
} VesaRegisters;
typedef struct { unsigned short es, cs, ss, ds; } VesaSegments;
typedef struct { short x, y; } PageLocation;
#pragma pack()

typedef struct { int quot, rem; } RuntimeDivision;
extern RuntimeDivision div(int, int);
extern int printf(const char *, ...);
#pragma aux printf parm caller [] modify exact [eax];
extern void exit(int);
extern char *strncpy(char *, const char *, unsigned);
extern int strncmp(const char *, const char *, unsigned);
extern int query_vesa_mode(short, unsigned short *);
extern void get_vesa_mode_info(VesaRegisters *, void *, unsigned);
#pragma aux get_vesa_mode_info parm routine [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int dpmi_real_mode_interrupt(int, const VesaRegisters *, VesaRegisters *);
#pragma aux dpmi_real_mode_interrupt parm routine [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int dpmi_real_mode_far_call(int, const VesaRegisters *, VesaRegisters *, VesaSegments *);
extern void __far *map_video_memory(long);
#pragma aux map_video_memory parm routine [eax] value [dx eax] modify exact [eax edx];

extern char vesa_request_signature[], vesa_reply_signature[];
extern char vesa_not_supported_message[], vesa_mode_not_found_message[];
extern unsigned char vesa_probe_attempted;
extern VesaController vesa_controller_info;
extern short vesa_mode_list[];
extern char *vesa_pm_set_window, *vesa_pm_set_display_start;
extern long video_width, video_height, video_pitch, video_page_count;
extern long bank_shift, linear_framebuffer_enabled, use_software_framebuffer;
extern long skip_bank_switch, display_page_bytes;
extern char *software_framebuffer, *mapped_video_base, *draw_page_address;
extern char *linear_page_addresses[];
extern PageLocation page_offsets[];
extern void __far *framebuffer;

/* Empty identities emit no instructions. In the banked fallback the size
 * and flag are live together across the first store. */
extern long requested_width(long);
#pragma aux requested_width = "" parm [esi] value [esi] modify exact [];
extern long segment_base(long);
#pragma aux segment_base = "" parm [eax] value [eax] modify exact [];
extern char *service_table(char *);
#pragma aux service_table = "" parm [ebx] value [ebx] modify exact [];
extern char *service_entry(char *);
#pragma aux service_entry = "" parm [eax] value [eax] modify exact [];
extern long buffer_size(long, long);
#pragma aux buffer_size = "" parm [eax] [edi] value [eax] modify exact [];

void initialize_vesa_mode(long width, long height)
{
    struct {
        VesaModeInfo info;
        VesaRegisters regs;
        VesaSegments segments;
        RuntimeDivision location;
    } frame;
    short *mode, *copy;
    const volatile short *source;
    char *pm;
    long i, offset, bytes, software;

    width = requested_width(width);
    if (!vesa_probe_attempted) {
        vesa_probe_attempted = 1;
        strncpy((char *)&vesa_controller_info, vesa_request_signature, 4);
        frame.regs.ax = 0x4f00;
        get_vesa_mode_info(&frame.regs, &vesa_controller_info, sizeof(vesa_controller_info));
        if ((long)frame.regs.ax != 0x4f ||
            strncmp((const char *)&vesa_controller_info, vesa_reply_signature, 4) != 0) {
            printf(vesa_not_supported_message);
            return;
        }

        /* Copy the terminated BIOS list before the next transfer reuses
         * the DOS buffer. Its address is a real-mode segment:offset pair. */
        source = (const volatile short *)((vesa_controller_info.mode_list & 0xffff)
                                       + ((vesa_controller_info.mode_list & 0xffff0000UL) >> 12));
        copy = vesa_mode_list;
        while (*source != -1) {
            *copy = *source;
            ++source;
            ++copy;
        }
        *copy = -1;
    }

    video_width = width;
    video_height = height;
    for (mode = vesa_mode_list; *mode != -1; ++mode) {
        if (!query_vesa_mode(*mode, &frame.info.attributes))
            continue;
        if ((long)frame.info.model != 4 || (long)frame.info.depth != 8 ||
            (long)frame.info.planes != 1)
            continue;
        if (frame.info.width != width || frame.info.height != height)
            continue;

        video_pitch = frame.info.pitch;
        video_page_count = frame.info.extra_pages + 1 < 64 ? frame.info.extra_pages + 1 : 64;
        frame.regs.ax = 0x4f02;
        frame.regs.bx = *mode | ((frame.info.attributes & 0x80) << 7);
        dpmi_real_mode_interrupt(0x10, &frame.regs, &frame.regs);

        /* Offsets in the protected-mode interface are relative to ES:DI. */
        frame.regs.ax = 0x4f0a;
        frame.regs.bx = 0;
        frame.regs.cx = 0;
        frame.regs.dx = 0;
        dpmi_real_mode_far_call(0x10, &frame.regs, &frame.regs, &frame.segments);
        if ((long)frame.regs.ax == 0x4f) {
            pm = service_table((char *)(frame.regs.di + segment_base(frame.segments.es << 4)));
            vesa_pm_set_window = service_entry(pm + ((short *)pm)[0]);
            vesa_pm_set_display_start = service_entry(pm + ((short *)pm)[1]);
        }

        if ((long)(short)(frame.info.attributes & 0x80)) {
            framebuffer = map_video_memory(frame.info.video_base);
            linear_framebuffer_enabled = 1;
            use_software_framebuffer = (video_page_count <= 1);
            display_page_bytes = video_pitch * video_height;
            draw_page_address = mapped_video_base;
            offset = 0;
            for (i = 0; i < video_page_count; ++i) {
                linear_page_addresses[i] = mapped_video_base + offset;
                offset += display_page_bytes;
            }
        } else {
            switch (frame.info.granularity) {
            case 64: bank_shift = 0; break;
            case 32: bank_shift = 1; break;
            case 16: bank_shift = 2; break;
            case 8:  bank_shift = 3; break;
            case 4:  bank_shift = 4; break;
            case 2:  bank_shift = 5; break;
            case 1:  bank_shift = 6; break;
            }
            linear_framebuffer_enabled = 0;
            if (width == 320 && height == 200 && video_page_count >= 2) {
                use_software_framebuffer = 0;
                display_page_bytes = 0x10000;
                draw_page_address = (char *)0xa0000;
            } else {
                bytes = video_pitch * video_height;
                software = 1;
                display_page_bytes = buffer_size(bytes, software);
                use_software_framebuffer = software;
                draw_page_address = software_framebuffer;
            }
            video_page_count = 1;
        }

        skip_bank_switch = use_software_framebuffer;
        offset = 0;
        for (i = 0; i < video_page_count; ++i) {
            frame.location = div(offset, video_pitch);
            page_offsets[i].x = frame.location.rem;
            page_offsets[i].y = frame.location.quot;
            offset += display_page_bytes;
        }
        return;
    }

    printf(vesa_mode_not_found_message, width, height);
    exit(0);
}
