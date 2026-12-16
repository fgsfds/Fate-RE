/* Shift adjacent source bytes and combine them with the planar destination.
   The device ABI supplies ESI, EDI, CL and EBX. */
extern unsigned char next_shifted(void);
#pragma aux next_shifted = "lodsw" "dec esi" "xchg al,ah" "shr ax,cl" value [al] modify exact [eax esi];
extern void write_pixel(unsigned char);
#pragma aux write_pixel = "xor byte ptr es:[edi],al" parm [al] modify exact [];
extern unsigned get_dest(void);
#pragma aux get_dest = "" value [edi] modify exact [];
extern unsigned get_count(void);
#pragma aux get_count = "" value [ebx] modify exact [];
extern unsigned dest_reg(unsigned);
#pragma aux dest_reg = "" parm [edi] value [edi] modify exact [];
extern unsigned count_reg(unsigned);
#pragma aux count_reg = "" parm [ebx] value [ebx] modify exact [];
void xor_byte_run(void);
#pragma aux xor_byte_run modify exact [eax ebx esi edi];
void xor_byte_run(void)
{
    unsigned destination = get_dest();
    unsigned count = get_count();
    do {
        write_pixel(next_shifted());
        destination = dest_reg(destination + 1);
        count = count_reg(count - 1);
    } while (count);
}
