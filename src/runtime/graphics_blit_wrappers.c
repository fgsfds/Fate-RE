extern unsigned int double_count(unsigned int n);
#pragma aux double_count = "shl ecx,1" parm [ecx] value [ecx] modify exact [ecx];
extern void enter_source(unsigned int segment);
#pragma aux enter_source = "push ds" "mov ds,si" parm [esi] modify exact [];
extern void source_offset(unsigned int source);
#pragma aux source_offset = 0x8b 0xf0 parm [eax] modify exact [esi];
extern void leave_source(void);
#pragma aux leave_source = "pop ds" modify exact [];
extern void blit_bitmap_bits(void);
#pragma aux blit_bitmap_bits modify exact [eax ebx ecx edx esi edi];
extern void select_bitmap_action(void);
#pragma aux select_bitmap_action modify exact [ebx];
extern void select_bitmap_replace(void);
#pragma aux select_bitmap_replace modify exact [];
void blit_two_bit(unsigned int source, unsigned int segment, unsigned int count);
#pragma aux blit_two_bit parm [eax] [esi] [ecx] modify exact [eax ebx ecx edx esi edi];
void blit_two_bit(unsigned int source, unsigned int segment, unsigned int count)
{
    double_count(count);
    enter_source(segment);
    source_offset(source);
    blit_bitmap_bits();
    leave_source();
}
void blit_two_bit_with_action(unsigned int source, unsigned int segment, unsigned int count);
#pragma aux blit_two_bit_with_action parm [eax] [esi] [ecx] modify exact [eax ebx ecx edx esi edi];
void blit_two_bit_with_action(unsigned int source, unsigned int segment, unsigned int count)
{
    double_count(count);
    enter_source(segment);
    source_offset(source);
    select_bitmap_action();
    blit_bitmap_bits();
    select_bitmap_replace();
    leave_source();
}
