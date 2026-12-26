/* The forward copy takes the destination in ES:EDI and the source in SI:EAX.
   Keep the operand-size prefix before REP for the word copy. */
extern unsigned begin_forward_copy(unsigned char __far *, const unsigned char __far *, unsigned);
#pragma aux begin_forward_copy = \
    "push ds" \
    "xchg eax, esi" \
    "mov ds, ax" \
    parm [es edi] [si eax] [ecx] value [ecx] modify exact [eax esi];

/* REP MOVSW preserves carry from the word count shift. ADC uses it
   for the final odd byte before restoring the caller's data segment. */
extern void copy_words_and_tail(unsigned);
#pragma aux copy_words_and_tail = \
    0x66 "rep movsd" \
    "adc ecx, ecx" \
    "rep movsb" \
    "pop ds" \
    parm [ecx] modify exact [ecx edi esi];

void __far *_fmemmove(unsigned char __far *to, const unsigned char __far *from,
                      unsigned count)
{
    if (from == to)
        return to;

    /* Copy backwards when the destination starts inside the source range. */
    if (from < to && from + count > to) {
        to += count;
        from += count;
        while (count) {
            --to;
            --from;
            *to = *from;
            --count;
        }
    } else {
        count = begin_forward_copy(to, from, count);
        copy_words_and_tail(count >> 1);
    }
    return to;
}
