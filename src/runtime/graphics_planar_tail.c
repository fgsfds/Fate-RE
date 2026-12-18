/* Restore the final planar pixel with the inverted VGA write mask. */
extern unsigned char count_from_frame(void);
#pragma aux count_from_frame = 0x8b 0xcd "mov al,0ffh" value [al] modify exact [eax ecx];
extern unsigned char shift_mask(unsigned char);
#pragma aux shift_mask = "shr al,cl" parm [al] value [al] modify exact [al];
extern unsigned char mask_in_al(unsigned char);
#pragma aux mask_in_al = "" parm [al] value [al] modify exact [];
extern void send_mask(void);
#pragma aux send_mask = 0x8a 0xee "mov dx,3cfh" "out dx,al" "xchg byte ptr es:[edi],ch" modify exact [ecx edx];

void write_plane_tail_mask(void);
#pragma aux write_plane_tail_mask modify exact [eax ecx edx];
void write_plane_tail_mask(void)
{
    unsigned char mask = count_from_frame();
    mask = shift_mask(mask);
    mask_in_al((unsigned char)~mask);
    send_mask();
}
