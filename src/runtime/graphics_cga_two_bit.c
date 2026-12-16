extern unsigned short pixel_bit_offset, pixel_color, pixel_selector, pixel_mask;
extern unsigned short current_buffer_selector;
extern unsigned long pixel_address, current_buffer_offset;
extern int coordinate_in_eax(int);
#pragma aux coordinate_in_eax = "" parm [eax] value [eax] modify exact [];
extern int byte_offset_in_edx(int);
#pragma aux byte_offset_in_edx = "" parm [edx] value [edx] modify exact [];
extern short x_in_ecx(short);
#pragma aux x_in_ecx = parm [cx] value [cx] modify exact [];
extern unsigned short load_selector_in_dx(short);
#pragma aux load_selector_in_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned long offset_to_eax(unsigned short);
#pragma aux offset_to_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long bank_address_in_eax(unsigned long);
#pragma aux bank_address_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned rotate_vga_mask_byte(unsigned char, unsigned char);
#pragma aux rotate_vga_mask_byte = 0x66 "ror al,cl" "movzx ax,al" parm [al] [cl] value [eax] modify exact [ecx];
extern unsigned short rotate_vga_byte(unsigned char, unsigned char);
#pragma aux rotate_vga_byte = 0x66 "ror al,cl" "movzx ax,al" parm [al] [cl] value [ax] modify exact [];
extern unsigned char count_in_dl(unsigned char);
#pragma aux count_in_dl = "" parm [dl] value [dl] modify exact [];
extern unsigned char color_count_in_cl(unsigned char);
#pragma aux color_count_in_cl = parm [cl] value [cl] modify exact [];

void address_cga_two_bit_pixel(short x, short y, short color);
#pragma aux address_cga_two_bit_pixel parm [eax] [edx] [ebx] modify exact [eax edx];
void address_cga_two_bit_pixel(short x, short y, short color)
{
    int row, column;
    short saved_x, scanline;
    unsigned short bit, selector, offset;
    unsigned long address;
    unsigned char count, color_count;
    unsigned mask;

    saved_x = x_in_ecx(x);
    scanline = y;
    row = byte_offset_in_edx((coordinate_in_eax(y) >> 1) * 80);
    column = coordinate_in_eax(saved_x) >> 2;
    offset = row + column;
    /* Odd scanlines occupy the second 8 KiB CGA bank. */
    if (scanline & 1)
        offset += 0x2000;
    address = offset_to_eax(offset);
    selector = load_selector_in_dx(current_buffer_selector);
    bit = (saved_x * 2) & 6;
    pixel_bit_offset = bit;
    address = bank_address_in_eax(address + current_buffer_offset);
    pixel_selector = selector;
    count = count_in_dl(*(volatile unsigned char *)&pixel_bit_offset);
    pixel_address = address;
    count = count_in_dl(count + 2);
    mask = rotate_vga_mask_byte(0xfc, count);
    mask = bank_address_in_eax((mask << 8) + 2);
    color_count = color_count_in_cl(count);
    pixel_mask = mask;
    pixel_color = rotate_vga_byte(color, color_count);
}
