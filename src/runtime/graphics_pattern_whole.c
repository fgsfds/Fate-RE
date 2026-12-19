/* Write complete bytes of a patterned planar span.
   EBP holds the remaining pixels, AH the pattern mask and BH the color. */
extern void start_whole(void);
#pragma aux start_whole = 0x8a 0xe3 0x8b 0xcd modify exact [ah ecx];
extern unsigned byte_count(void);
#pragma aux byte_count = "" value [ecx] modify exact [];
extern unsigned count_reg(unsigned);
#pragma aux count_reg = "" parm [ecx] value [ecx] modify exact [];
extern void advance_dest(void);
#pragma aux advance_dest = "inc edi" modify exact [edi];
extern unsigned short pattern_transparent;
extern unsigned char transparent(void);
#pragma aux transparent = "cmp word ptr ss:[pattern_transparent],0" "setne al" value [al] modify exact [al];
extern void save_work(void);
#pragma aux save_work = "push edi" "push ecx" "push eax" modify exact [];
extern void restore_work(void);
#pragma aux restore_work = "pop eax" "pop ecx" "pop edi" modify exact [];
extern unsigned char color_mask(void);
#pragma aux color_mask = "" value [ah] modify exact [];
extern unsigned char color_reg(unsigned char);
#pragma aux color_reg = "" parm [ah] value [ah] modify exact [];
extern void low_index(unsigned char);
#pragma aux low_index = "" parm [al] modify exact [];
extern void clear_mask(void);
#pragma aux clear_mask = "out dx,ax" modify exact [];
extern void clear_byte(void);
#pragma aux clear_byte = 0x32 0xc0 "xchg byte ptr es:[edi],al" modify exact [al];
extern void set_mask(void);
#pragma aux set_mask = "out dx,ax" modify exact [];
extern void write_byte(void);
#pragma aux write_byte = 0x8a 0xc7 "xchg byte ptr es:[edi],al" modify exact [al];
void draw_pattern_whole(void);
#pragma aux draw_pattern_whole modify exact [eax ecx edi];
void draw_pattern_whole(void)
{
    unsigned count;
    start_whole();
    count = byte_count();
    count = count_reg(count >> 1);
    count = count_reg(count >> 1);
    count = count_reg(count >> 1);
    if (count) {
        if (!transparent()) {
            save_work();
            color_reg(~color_mask());
            low_index(8);
            clear_mask();
            do {
                clear_byte();
                advance_dest();
                count = count_reg(count - 1);
            } while (count);
            restore_work();
        }
        low_index(8);
        set_mask();
        do {
            write_byte();
            advance_dest();
            count = count_reg(count - 1);
        } while (count);
    }
}