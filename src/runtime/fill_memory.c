/* The Watcom fill primitive advances EAX and consumes ECX. */
extern void preserve_fill_registers(void *);
#pragma aux preserve_fill_registers = "push eax" "push ecx" parm [eax] modify exact [];
extern void *restore_fill_registers(void);
#pragma aux restore_fill_registers = "pop ecx" "pop eax" value [eax] modify exact [ecx eax];
extern void *fill_destination(void);
#pragma aux fill_destination = value [eax] modify exact [];
extern unsigned low_byte_pattern(void);
#pragma aux low_byte_pattern = value [edx] modify exact [];
/* Replicate the low input byte into the entire 32-bit pattern. */
extern unsigned char high_byte(void);
#pragma aux high_byte = value [dh] modify exact [];
extern void low_byte(unsigned char);
#pragma aux low_byte = parm [dl] modify exact [];
/* Conservatively invalidate ECX before loading the fill count. */
extern void finish_low_byte(unsigned char);
#pragma aux finish_low_byte = parm [dl] modify exact [ecx];
extern unsigned pattern_in_edx(unsigned);
#pragma aux pattern_in_edx = parm [edx] value [edx] modify exact [];
extern unsigned fill_count(void);
#pragma aux fill_count = value [ebx] modify exact [];
extern void fill_byte_pattern(void *, unsigned, unsigned);
#pragma aux fill_byte_pattern "__STOSB" parm [eax] [edx] [ecx] modify exact [eax edx ecx];

void *memset(void *, int, unsigned);
#pragma aux memset modify exact [eax edx ecx];
void *memset(void *destination, int value, unsigned size)
{
    unsigned pattern;
    union { unsigned word; unsigned char byte[sizeof(unsigned)]; } u;
    preserve_fill_registers(destination);
    u.word = low_byte_pattern();
    u.byte[1] = u.byte[0];
    pattern = pattern_in_edx(u.word);
    pattern = pattern_in_edx(pattern << 8);
    low_byte(high_byte());
    pattern = low_byte_pattern();
    pattern = pattern_in_edx(pattern << 8);
    finish_low_byte(high_byte());
    pattern = low_byte_pattern();
    fill_byte_pattern(fill_destination(), pattern, fill_count());
    return restore_fill_registers();
}
