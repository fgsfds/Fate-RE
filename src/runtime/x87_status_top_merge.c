/* Merge the x87 stack-top bits into the emulator status word. */
extern void data_segment(void);
#pragma aux data_segment = "db 3eh" modify exact [];
extern unsigned short *current_frame(void);
#pragma aux current_frame = "" value [ebp] modify exact [];
extern unsigned short current_top_bits(void);
#pragma aux current_top_bits = "" value [bx] modify exact [];
void set_x87_top(void);
#pragma aux set_x87_top modify exact [];
void set_x87_top(void)
{
    data_segment();
    current_frame()[2] |= current_top_bits();
}

/* Apply the selected stack slot's clear and empty masks to the tag word. */
extern unsigned short current_tag_mask(void);
#pragma aux current_tag_mask = "" value [bx] modify exact [];
void clear_x87_tag(void);
#pragma aux clear_x87_tag modify exact [];
void clear_x87_tag(void)
{
    data_segment();
    current_frame()[4] &= current_tag_mask();
}
void set_x87_tag(void);
#pragma aux set_x87_tag modify exact [];
void set_x87_tag(void)
{
    data_segment();
    current_frame()[4] |= current_tag_mask();
}

/* The slot index is a byte offset into the code-segment tables. */
extern const unsigned short x87_top_bits[], x87_tag_clear[], x87_tag_empty[];
extern unsigned current_slot(void);
#pragma aux current_slot = "" value [edi] modify exact [];
extern void code_segment(void);
#pragma aux code_segment = "db 2eh" modify exact [];
extern void word_in_bx(unsigned short);
#pragma aux word_in_bx = "" parm [bx] modify exact [];
void load_x87_top_bits(void);
#pragma aux load_x87_top_bits modify exact [ebx];
void load_x87_top_bits(void)
{
    code_segment();
    word_in_bx(*(const unsigned short *)((const char *)x87_top_bits + current_slot()));
}
void load_x87_tag_clear(void);
#pragma aux load_x87_tag_clear modify exact [ebx];
void load_x87_tag_clear(void)
{
    code_segment();
    word_in_bx(*(const unsigned short *)((const char *)x87_tag_clear + current_slot()));
}
void load_x87_tag_empty(void);
#pragma aux load_x87_tag_empty modify exact [ebx];
void load_x87_tag_empty(void)
{
    code_segment();
    word_in_bx(*(const unsigned short *)((const char *)x87_tag_empty + current_slot()));
}

/* Read the status word into the emulator's DX working register. */
unsigned short load_x87_status_dx(void);
#pragma aux load_x87_status_dx value [dx] modify exact [edx];
unsigned short load_x87_status_dx(void)
{
    data_segment();
    return current_frame()[2];
}

/* Extract the x87 stack-top index from the status word. */
unsigned load_x87_top_index(void);
#pragma aux load_x87_top_index value [edi] modify exact [edi];
unsigned load_x87_top_index(void)
{
    data_segment();
    return (((unsigned long *)current_frame())[1] & 0x3800UL) >> 11;
}

/* Store the updated status word and merge a tag mask from AX. */
extern unsigned short status_in_dx(void);
#pragma aux status_in_dx = "" value [dx] modify exact [];
void store_x87_status_dx(void);
#pragma aux store_x87_status_dx modify exact [];
void store_x87_status_dx(void)
{
    data_segment();
    current_frame()[2] = status_in_dx();
}
extern unsigned short tag_in_ax(void);
#pragma aux tag_in_ax = "" value [ax] modify exact [];
void merge_x87_tag_ax(void);
#pragma aux merge_x87_tag_ax modify exact [];
void merge_x87_tag_ax(void)
{
    data_segment();
    current_frame()[4] |= tag_in_ax();
}
