// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Present the visible parts of the software screen, then select the VBE page.
 * The linear path uses the engine's horizontal span traversal. The banked
 * path splits a row if it crosses the end of the 64 KiB window. */
#pragma pack(1)
typedef struct {
    unsigned short ax, bx, cx, dx, si, di, carry;
} BiosRegisters;
#pragma pack()
typedef struct { unsigned short x, y; } PageOffset;
typedef void (*VesaEntry)(long, long, long, long);
extern VesaEntry vesa_pm_set_window, vesa_pm_set_display_start;
extern unsigned char bank_shift, draw_single_page_sprite;
extern long skip_bank_switch, linear_framebuffer_enabled, use_software_framebuffer;
extern long windowx1, windowx2, windowy1, windowy2, xdim, ydim;
extern unsigned long screen, linear_page_addresses[];
extern long display_page_bytes, current_vesa_bank;
extern long ylookup[], source_rows[];
extern PageOffset page_offsets[];
extern short startumost[], startdmost[];

extern void faketimerhandler(void);
extern int dpmi_real_mode_interrupt(int, const BiosRegisters *, BiosRegisters *);
#pragma aux dpmi_real_mode_interrupt parm [eax] [edx] [ebx] modify exact [eax ebx edx];

/* Poll the VGA display status and copy unaligned spans with the same
 * register contract as the other Build byte-copy sites. */
extern void wait_horizontal_blank(void);
#pragma aux wait_horizontal_blank = "mov dx, 3dah" "poll: in al, dx" "test al, 1" "jnz poll" modify exact [eax edx];
extern void copy_screen_bytes(unsigned long, unsigned long, long);
#pragma aux copy_screen_bytes = \
    "test cl, 1" "jz skip1" "movsb" "skip1: shr ecx, 2" \
    "jnc skip2" "movsw" "skip2: rep movsd" \
    parm [esi][edi][ecx] modify [ecx esi edi]

/* source_rows holds the first open column of each visible row. Close
 * a span at the exclusive end column. One scratch register holds its
 * address, the bank overflow or the display offset on disjoint paths. */
#define COPY_SPAN(row, end) do { \
    if (((row) & 31) == 0) faketimerhandler(); \
    offset = source + ylookup[row] + source_rows[row]; \
    copy_screen_bytes(offset, offset + delta, (end) - source_rows[row]); \
} while (0)

#define SELECT_BANK(bank) do { \
    current_vesa_bank = (bank); \
    if (vesa_pm_set_window) \
        vesa_pm_set_window(0, current_vesa_bank << bank_shift, 0, 0); \
    else { \
        unsigned short bank_word; \
        regs.ax = 0x4f05; \
        regs.bx = 0; \
        bank_word = current_vesa_bank; \
        regs.dx = bank_word << bank_shift; \
        dpmi_real_mode_interrupt(0x10, &regs, &regs); \
    } \
    faketimerhandler(); \
} while (0)

#ifndef FATE_ENGINE_UNIT
/* The common six-register restore expects the 52 local bytes and
 * saved page argument to be released by the caller. */
extern void finish_restored_view(void);
#pragma aux finish_restored_view aborts modify exact [];
#endif
extern void release_present_frame(void);
#pragma aux release_present_frame = "add esp, 38h" modify exact [];

void present_regions(long page)
{
    /* Group the column cursor with the inclusive viewport limits. */
    struct {
        long x;
        long last_row;
        long last_column;
    } clip;
    long x1, y1, y, width, top, bottom, last, first, source, offset;
    unsigned long delta;
    BiosRegisters regs;

    if (use_software_framebuffer) {
        x1 = windowx1;
        y1 = windowy1;
        clip.last_column = windowx2;
        clip.last_row = windowy2;
        if (draw_single_page_sprite) {
            x1 = 0;
            y1 = 0;
            clip.last_column = xdim - 1;
            clip.last_row = ydim - 1;
        }
        width = clip.last_column - x1 + 1;
        if (linear_framebuffer_enabled) {
            source = screen;
            delta = linear_page_addresses[page] - source;
            if (!draw_single_page_sprite) {
                /* The open rows are strictly between top and bottom. */
                bottom = top = startumost[x1];
                for (clip.x = x1; clip.x <= clip.last_column; clip.x++) {
                    first = startumost[clip.x] - 1;
                    last = startdmost[clip.x];
                    if (first < last - 1) {
                        if (first >= bottom) {
                            while (top < bottom - 1) {
                                top++;
                                COPY_SPAN(top, clip.x);
                            }
                            top = first;
                        } else {
                            while (top < first) {
                                top++;
                                COPY_SPAN(top, clip.x);
                            }
                            while (top > first) source_rows[top--] = clip.x;
                        }
                        while (bottom > last) {
                            bottom--;
                            COPY_SPAN(bottom, clip.x);
                        }
                        while (bottom < last) source_rows[bottom++] = clip.x;
                    } else {
                        while (top < bottom - 1) {
                            top++;
                            COPY_SPAN(top, clip.x);
                        }
                        if (clip.x == clip.last_column) break;
                        bottom = top = startumost[clip.x + 1];
                    }
                }
                while (top < bottom - 1) {
                    top++;
                    COPY_SPAN(top, clip.last_column + 1);
                }
            } else {
                source = screen + (x1 + ylookup[y1]);
                delta = linear_page_addresses[page] - screen;
                for (y = y1; y <= clip.last_row; y++) {
                    copy_screen_bytes(source, source + delta, width);
                    source += ylookup[1];
                    if ((y & 31) == 0) faketimerhandler();
                }
            }
        } else {
            source = ylookup[y1] + x1;
            for (y = y1; y <= clip.last_row; y++) {
                if ((source >> 16) != current_vesa_bank)
                    SELECT_BANK(source >> 16);

                offset = (source & 65535) + width - 65536;

                if (offset <= 0)
                    copy_screen_bytes(source + screen, 0xa0000 + (source & 65535), width);
                else {
                    copy_screen_bytes(source + screen, 0xb0000 - (width - offset), width - offset);
                    SELECT_BANK((source + width - 1) >> 16);
                    copy_screen_bytes(screen + (source + (width - offset)), 0xa0000, offset);
                }
                source += ylookup[1];
            }
        }
        draw_single_page_sprite = 0;
    }
    if (!skip_bank_switch) {
        if (vesa_pm_set_display_start) {
            offset = display_page_bytes * page;
            wait_horizontal_blank();
            {
                long high = offset >> 18, low = offset >> 2;
                vesa_pm_set_display_start(0, high, 0, low);
            }
        } else {
            regs.ax = 0x4f07;
            regs.bx = 0;
            regs.cx = page_offsets[page].x;
            regs.dx = page_offsets[page].y;
            wait_horizontal_blank();
            dpmi_real_mode_interrupt(0x10, &regs, &regs);
        }
        faketimerhandler();
    }
#ifndef FATE_ENGINE_UNIT
    release_present_frame();
    finish_restored_view();
#endif
}
