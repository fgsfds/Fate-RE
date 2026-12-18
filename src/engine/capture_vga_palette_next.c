/* Advance the VGA palette index and test the 768-component limit.
 * The capture loop uses the comparison flags directly. */
int capture_vga_palette_next(int);
#pragma aux capture_vga_palette_next parm [ecx] value [eax] modify exact [eax ecx];
int capture_vga_palette_next(int index)
{
    return ++index < 768;
}
