/* Finish the masked-wall depth calculation with the incoming product.
 * Keep the original intermediate stores and memory reads. The empty
 * Watcom identities select the live registers without emitting code. */
extern volatile unsigned long masked_depth, masked_yscale, masked_ypanning;
extern volatile unsigned char masked_vertical_flip;
extern unsigned long as_ecx(unsigned long);
#pragma aux as_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long as_esi(unsigned long);
#pragma aux as_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long as_edi(unsigned long);
#pragma aux as_edi = "" parm [edi] value [edi] modify exact [];

void masked_wall_depth(unsigned long depth_product)
{
    unsigned long panning, base;
    masked_depth = depth_product << 8;
    panning = masked_ypanning;
    base = as_ecx(masked_depth);
    masked_depth = as_ecx(base + (panning << 24));
    if (masked_vertical_flip & 1) {
        unsigned long scale = as_esi(masked_yscale);
        unsigned long depth = as_edi(masked_depth);
        scale = as_esi(0UL - scale);
        depth = as_edi(0UL - depth);
        masked_yscale = scale;
        masked_depth = depth;
    }
}
