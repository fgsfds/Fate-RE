#include "vesa.h"

int set_vesa_dac_width(int width)
{
    BiosRegisters registers;

    if ((unsigned char)(vesa_controller_info.capabilities[0] & 1) == 0)
        return 6;
    registers.ax = 0x4f08;
    registers.bx = width << 8;
    dpmi_real_mode_interrupt(0x10, &registers, &registers);
    /* VBE returns the actual width in BH. */
    return ((unsigned char *)&registers.bx)[1];
}

/* Keep AX and the bank shift live until the BIOS packet is filled.
 * Reopen EBX for the window number after the framebuffer flag test. */
extern unsigned hold_window_number(unsigned);
#pragma aux hold_window_number = parm [ebx] value [ebx] modify exact [];
extern unsigned hold_window_ax(unsigned);
#pragma aux hold_window_ax = parm [edx] value [edx] modify exact [];
extern unsigned char hold_bank_shift(unsigned char);
#pragma aux hold_bank_shift = parm [cl] value [cl] modify exact [ebx];

#ifndef FATE_ENGINE_UNIT
/* The shared epilogue only restores the saved registers. */
extern void release_graphics_frame(void);
#pragma aux release_graphics_frame = "add esp, 10h" modify exact [];
extern void shared_graphics_epilogue(void);
#pragma aux shared_graphics_epilogue aborts modify exact [];
#endif

void select_vesa_draw_page(unsigned page)
{
    BiosRegisters regs;

    if (!skip_bank_switch && !linear_framebuffer_enabled) {
        draw_page_address = (char *)0xa0000;
        if (vesa_pm_set_window) {
            vesa_pm_set_window(0, page << bank_shift, 0, 0);
        } else {
            unsigned ax;
            unsigned char shift;
            unsigned window_number;

            ax = hold_window_ax(0x4f05);
            shift = hold_bank_shift(bank_shift);
            window_number = hold_window_number(0);
            regs.ax = ax;
            regs.bx = window_number;
            regs.dx = page << shift;
            dpmi_real_mode_interrupt(0x10, &regs, &regs);
        }
    }

    if (use_software_framebuffer)
        draw_page_address = software_framebuffer;
    else if (linear_framebuffer_enabled)
        draw_page_address = (char *)linear_page_addresses[page];

#ifndef FATE_ENGINE_UNIT
    release_graphics_frame();
    shared_graphics_epilogue();
#endif
}
