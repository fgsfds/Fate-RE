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
extern void load_first(void);
#pragma aux load_first = "mov ah,byte ptr [esi]" "inc esi" modify exact [eax esi];
extern void shifted_byte(void);
#pragma aux shifted_byte = "mov al,byte ptr [esi]" "inc esi" 0x8a 0xf8 "shl eax,cl" "mov byte ptr es:[edi],ah" "inc edi" 0x8a 0xe7 modify exact [eax ebx esi edi];
extern unsigned remaining(void);
#pragma aux remaining = "" value [ebp] modify exact [];
extern unsigned count_reg(void);
#pragma aux count_reg = "sub ebp,8" value [ebp] modify exact [];
extern unsigned seed_count(void);
#pragma aux seed_count = 0x8b 0xcd "add ecx,7" value [ecx] modify exact [ecx];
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
        count = copy_count(count >> 1);
        count = copy_count(count >> 1);
        count = copy_count(count >> 1);
        copy_unshifted(count);
    } else {
        load_first();
        count = remaining();
        do {
            shifted_byte();
            count = count_reg();
        } while ((int)count > 0);
    }
    restore_regs();
}