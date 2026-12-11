typedef unsigned long U32;
typedef unsigned char U8;

/* The palette operand is patched by sprite-column setup. */
U8 spritevline_palette_byte(U32 texel_address);
#pragma aux spritevline_palette_byte = "mov al, byte ptr [eax+88888888h]" parm [eax] value [al] modify exact [eax];

/* setvlinebpl patches the pitch immediate in the original pixel loop. */
U8 *spritevline_pixel_stride(U32 texel_address, U8 *destination);
#pragma aux spritevline_pixel_stride parm [eax] [edi] value [edi] modify exact [eax edi];
U8 *spritevline_pixel_stride(U32 texel_address, U8 *destination)
{
    *destination = spritevline_palette_byte(texel_address);
    return destination + 320;
}
