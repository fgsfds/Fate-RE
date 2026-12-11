typedef unsigned long U32;
typedef unsigned char U8;

/* Integer-address C adds SUB; negative pointer indexing escapes object bounds. */
U8 palette_byte(U32 texel_address);
#pragma aux palette_byte = "mov al, byte ptr [eax+88888888h]" parm [eax] value [al] modify exact [eax];

/* msetupspritevline and setvlinebpl patch the immediates at 0x74994/0x7499c. */
U8 *mspritevline_pixel_stride(U32 texel_address, U8 *destination);
#pragma aux mspritevline_pixel_stride parm [eax] [edi] value [edi] modify exact [eax edi];
U8 *mspritevline_pixel_stride(U32 texel_address, U8 *destination)
{
    if ((U8)texel_address != 0xff)
        *destination = palette_byte(texel_address);
    return destination + 320;
}
