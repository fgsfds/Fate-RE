/* Copy aligned bytes directly or shift adjacent source bytes into the destination.
   The device ABI supplies ESI, EDI, CL and EBX. */
extern unsigned char next_shifted(void);
#pragma aux next_shifted = "lodsw" "dec esi" "xchg al,ah" "shr ax,cl" value [al] modify exact [eax esi];
extern void store_next(unsigned char);
#pragma aux store_next = "stosb" parm [al] modify exact [edi];
extern unsigned char get_shift(void);
#pragma aux get_shift = "" value [cl] modify exact [];
extern unsigned get_count(void);
#pragma aux get_count = "" value [ebx] modify exact [];
extern unsigned count_reg(unsigned);
#pragma aux count_reg = "" parm [ebx] value [ebx] modify exact [];
extern void copy_aligned(void);
#pragma aux copy_aligned = "xchg ebx,ecx" "rep movsb" "xchg ebx,ecx" modify exact [esi edi];
void replace_byte_run(void);
#pragma aux replace_byte_run modify exact [eax ebx esi edi];
void replace_byte_run(void)
{
    unsigned count;
    if (get_shift() == 8) {
        copy_aligned();
        return;
    }
    count = get_count();
    do {
        store_next(next_shifted());
        count = count_reg(count - 1);
    } while (count);
}
