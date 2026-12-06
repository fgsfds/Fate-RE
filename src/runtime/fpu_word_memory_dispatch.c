extern void dispatch_next_fpu_instruction(void);
#pragma aux dispatch_next_fpu_instruction "decode_next" aborts modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void skip_bcd_load(void);
#pragma aux skip_bcd_load aborts modify exact [];
void skip_bcd_load(void)
{
    dispatch_next_fpu_instruction();
}

void pop_without_bcd_store(void);
#pragma aux pop_without_bcd_store aborts modify exact [];
void pop_without_bcd_store(void)
{
    mark_empty_and_pop();
}
