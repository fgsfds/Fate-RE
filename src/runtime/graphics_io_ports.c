/* Port addresses used by the VGA and extended graphics register interfaces. */
unsigned vga_data_port(void);
#pragma aux vga_data_port value [edx] modify exact [edx];
unsigned vga_data_port(void)
{
    return 0x3c5;
}

unsigned extended_graphics_index_port(void);
#pragma aux extended_graphics_index_port value [edx] modify exact [edx];
unsigned extended_graphics_index_port(void)
{
    return 0x1ce;
}
