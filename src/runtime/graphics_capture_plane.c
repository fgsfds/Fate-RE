/* Capture a VGA plane, either directly or with a pixel shift.
   ESI and EDI address the source and destination, CL holds the shift,
   and EBP holds the remaining pixel count. */
extern void save_regs(void);
#pragma aux save_regs = "push ebp" "push esi" modify exact [];
extern void restore_regs(void);
#pragma aux restore_regs = "pop esi" "pop ebp" modify exact [];
extern void select_plane(void);
#pragma aux select_plane = "out dx,al" modify exact [];
extern unsigned char shift_count(void);
#pragma aux shift_count = "" value [cl] modify exact [];
extern void copy_unshifted(unsigned);
#pragma aux copy_unshifted = "rep movsb" parm [ecx] modify exact [ecx esi edi];
extern unsigned char *source(void);
#pragma aux source = "" value [esi] modify exact [];
extern unsigned char *source_reg(unsigned char *);
#pragma aux source_reg = "" parm [esi] value [esi] modify exact [];
extern void high_byte(unsigned char);
#pragma aux high_byte = "" parm [ah] modify exact [];
extern void low_byte(unsigned char);
#pragma aux low_byte = "" parm [al] modify exact [];
extern void shifted_byte(void);
#pragma aux shifted_byte = 0x8a 0xf8 "shl eax,cl" "mov byte ptr es:[edi],ah" "inc edi" 0x8a 0xe7 modify exact [eax ebx edi];
extern unsigned remaining(void);
#pragma aux remaining = "" value [ebp] modify exact [];
extern unsigned count_reg(void);
#pragma aux count_reg = "sub ebp,8" value [ebp] modify exact [];
extern unsigned seed_count(void);
#pragma aux seed_count = 0x8b 0xcd value [ecx] modify exact [ecx];
extern unsigned copy_count(unsigned);
#pragma aux copy_count = "" parm [ecx] value [ecx] modify exact [];
void capture_plane(void);
#pragma aux capture_plane modify exact [eax ebx ecx edx esi edi];
void capture_plane(void)
{
    unsigned count;
    save_regs();
    select_plane();
    if (shift_count() == 0) {
        count = seed_count();
        count += 7;
        count = copy_count(count >> 1);
        count = copy_count(count >> 1);
        count = copy_count(count >> 1);
        copy_unshifted(count);
    } else {
        high_byte(*source());
        source_reg(source() + 1);
        count = remaining();
        do {
            low_byte(*source());
            source_reg(source() + 1);
            shifted_byte();
            count = count_reg();
        } while ((int)count > 0);
    }
    restore_regs();
}