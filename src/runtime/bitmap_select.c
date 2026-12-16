extern volatile unsigned long masked_byte_op, byte_run_op;
extern void replace_masked_byte(void);
extern void replace_byte_run(void);
extern void and_masked_byte(void);
extern void and_byte_run(void);
extern void or_masked_byte(void);
extern void or_byte_run(void);
extern void xor_masked_byte(void);
extern void xor_byte_run(void);
void select_bitmap_replace(void)
{
    masked_byte_op = (unsigned long)replace_masked_byte - 0x10000UL;
    byte_run_op = (unsigned long)replace_byte_run - 0x10000UL;
}
void select_bitmap_and(void)
{
    masked_byte_op = (unsigned long)and_masked_byte - 0x10000UL;
    byte_run_op = (unsigned long)and_byte_run - 0x10000UL;
}
void select_bitmap_or(void)
{
    masked_byte_op = (unsigned long)or_masked_byte - 0x10000UL;
    byte_run_op = (unsigned long)or_byte_run - 0x10000UL;
}
void select_bitmap_xor(void)
{
    masked_byte_op = (unsigned long)xor_masked_byte - 0x10000UL;
    byte_run_op = (unsigned long)xor_byte_run - 0x10000UL;
}
