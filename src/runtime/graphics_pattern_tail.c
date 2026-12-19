/* Form the trailing mask for a patterned planar span.
   EBP contains the remaining pixels and AH contains the pattern byte. */
extern unsigned tail_count(void);
#pragma aux tail_count = "and ebp,7" value [ebp] modify exact [];
extern void low_index(unsigned char);
#pragma aux low_index = "" parm [al] modify exact [];
extern void start_tail(void);
#pragma aux start_tail = 0x8b 0xcd modify exact [ecx];
extern void high_mask(unsigned char);
#pragma aux high_mask = "" parm [ch] modify exact [];
extern unsigned char shift_tail(void);
#pragma aux shift_tail = "shr ch,cl" value [ch] modify exact [ch];
extern unsigned char tail_mask(unsigned char);
#pragma aux tail_mask = "" parm [ch] value [ch] modify exact [];
extern void send_tail(void);
#pragma aux send_tail = 0x22 0xe5 "out dx,ax" "xchg byte ptr es:[edi],bh" modify exact [ah bh];
extern unsigned short pattern_transparent;
extern unsigned char pattern_is_transparent(void);
#pragma aux pattern_is_transparent = "cmp word ptr ss:[pattern_transparent],0" "setne al" value [al] modify exact [al];
extern unsigned char color_mask(void);
#pragma aux color_mask = "" value [ah] modify exact [];
extern unsigned char color_reg(unsigned char);
#pragma aux color_reg = "" parm [ah] value [ah] modify exact [];
extern unsigned char tail_ch(void);
#pragma aux tail_ch = "" value [ch] modify exact [];
extern void restore_index(unsigned char);
#pragma aux restore_index = "" parm [al] modify exact [];
extern void combine_mask(void);
#pragma aux combine_mask = 0x22 0xe5 modify exact [ah];
extern void clear_tail(void);
#pragma aux clear_tail = "out dx,ax" 0x32 0xc0 "xchg byte ptr es:[edi],al" modify exact [ax];
extern void restore_frame(void);
#pragma aux restore_frame = "pop ebp" modify exact [];
void prepare_pattern_tail(void);
#pragma aux prepare_pattern_tail modify exact [eax ebx ecx];
void prepare_pattern_tail(void)
{
    unsigned count = tail_count();
    if (count) {
        unsigned char mask;
        low_index(8);
        start_tail();
        high_mask(0xff);
        mask = shift_tail();
        mask = tail_mask(~mask);
        send_tail();
        if (!pattern_is_transparent()) {
            restore_index(8);
            color_reg(~color_mask());
            combine_mask();
            clear_tail();
        } else {
            restore_index(8);
        }
    }
    restore_frame();
}