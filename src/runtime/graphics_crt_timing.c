/* Hercules CRT controller registers 0 through 11. */
#pragma data_seg("_DATA", "DATA")
unsigned char graphics_crt_timing[12] = {
    0x35, 0x2d, 0x2e, 0x07, 0x5b, 0x02, 0x58, 0x58, 0x02, 0x03, 0, 0
};
#pragma data_seg()
