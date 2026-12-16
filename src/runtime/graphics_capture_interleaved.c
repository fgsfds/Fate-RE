/* Capture the two interleaved VGA plane pairs in descending order.
   The device ABI supplies ESI, EDI, EBP, CL and the VGA data port. */
extern void save_frame(void);
#pragma aux save_frame = "push ebp" "push ds" modify exact [];
extern void restore_frame(void);
#pragma aux restore_frame = "pop ds" "pop ebp" modify exact [];
extern void prepare_planar_capture(void);
#pragma aux prepare_planar_capture modify exact [eax ecx edx esi];
extern void save_pair(void);
#pragma aux save_pair = "push ebp" "push esi" modify exact [];
extern void restore_pair(void);
#pragma aux restore_pair = "pop esi" "pop ebp" modify exact [];
extern unsigned char first_pair(void);
#pragma aux first_pair = "mov ah,2" value [ah] modify exact [eax];
extern unsigned char pair_reg(unsigned char);
#pragma aux pair_reg = "" parm [ah] value [ah] modify exact [];
extern void load_pair(void);
#pragma aux load_pair = 0x32 0xc0 "ror esi,1" 0x12 0xc4 "rol esi,1" "out dx,al" modify exact [eax ebx esi];
extern void select_next_pair(void);
#pragma aux select_next_pair = 0x32 0xc0 "ror esi,1" 0x12 0xc4 "out dx,al" "rol esi,1" modify exact [eax esi];
extern void save_low(void);
#pragma aux save_low = 0x8a 0xeb modify exact [ch];
extern unsigned bits(void);
#pragma aux bits = "" value [ebx] modify exact [];
extern unsigned shift_bits(void);
#pragma aux shift_bits = "" value [ecx] modify exact [];
extern unsigned bits_reg(unsigned);
#pragma aux bits_reg = "" parm [ebx] value [ebx] modify exact [];
extern void store_shifted(unsigned);
#pragma aux store_shifted = "mov byte ptr es:[edi],bh" 0x8a 0xfd parm [edi] modify exact [bh];
extern unsigned char *source_ptr(void);
#pragma aux source_ptr = "" value [esi] modify exact [];
extern unsigned char *source_reg(unsigned char *);
#pragma aux source_reg = "" parm [esi] value [esi] modify exact [];
extern void high_byte(unsigned char);
#pragma aux high_byte = "" parm [bh] modify exact [];
extern void low_byte(unsigned char);
#pragma aux low_byte = "" parm [bl] modify exact [];
extern unsigned destination(void);
#pragma aux destination = "" value [edi] modify exact [];
extern unsigned destination_reg(unsigned);
#pragma aux destination_reg = "" parm [edi] value [edi] modify exact [];
extern unsigned remaining(void);
#pragma aux remaining = "" value [ebp] modify exact [];
extern unsigned count_reg(void);
#pragma aux count_reg = "sub ebp,8" value [ebp] modify exact [];
void capture_interleaved_planes(void);
#pragma aux capture_interleaved_planes modify exact [eax ebx ecx edx esi edi];
void capture_interleaved_planes(void)
{
    unsigned char pair;
    unsigned count;
    save_frame();
    prepare_planar_capture();
    pair = first_pair();
    do {
        save_pair();
        load_pair();
        high_byte(*source_ptr());
        source_reg(source_ptr() + 1);
        count = remaining();
        do {
            select_next_pair();
            low_byte(*source_ptr());
            source_reg(source_ptr() + 1);
            save_low();
            bits_reg(bits() << shift_bits());
            store_shifted(destination());
            destination_reg(destination() + 1);
            count = count_reg();
        } while ((int)count > 0);
        restore_pair();
        pair = pair_reg(pair - 2);
    } while ((signed char)pair >= 0);
    restore_frame();
}