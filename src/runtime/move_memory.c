extern void save_source(const void *);
#pragma aux save_source = parm [esi] modify exact [];
extern void save_count(unsigned);
#pragma aux save_count = parm [ecx] modify exact [];
extern const unsigned char *move_source(void);
#pragma aux move_source = value [esi] modify exact [];
extern unsigned move_count(void);
#pragma aux move_count = value [ecx] modify exact [];
extern void *move_destination(void);
#pragma aux move_destination = value [eax] modify exact [];
/* Before the overlap test, EDX holds the incoming source. It then holds its end. */
extern const unsigned char *source_or_end_in_edx(void);
#pragma aux source_or_end_in_edx = value [edx] modify exact [];
extern const unsigned char *pointer_in_edx(const unsigned char *);
#pragma aux pointer_in_edx = parm [edx] value [edx] modify exact [];
extern unsigned char *destination_in_edi(unsigned char *);
#pragma aux destination_in_edi = parm [edi] value [edi] modify exact [];
extern const unsigned char *source_in_esi(const unsigned char *);
#pragma aux source_in_esi = parm [esi] value [esi] modify exact [];

/* Establish the original flat ES mapping and restore the direction flag. */
extern void begin_backward_copy(unsigned char *, const unsigned char *, unsigned);
#pragma aux begin_backward_copy = 0x8c 0xda "push es" 0x8e 0xc2 "std" parm [edi] [esi] [ecx] modify exact [edx];
extern const unsigned char *backward_source(void);
#pragma aux backward_source = value [esi] modify exact [];
extern unsigned char *backward_destination(void);
#pragma aux backward_destination = value [edi] modify exact [];
extern void backward_words(void);
#pragma aux backward_words = 0x66 0xf3 0xa5 modify exact [esi edi ecx];
/* ADC consumes the carry from the preceding count shift across REP MOVSW. */
extern void backward_tail_count(void);
#pragma aux backward_tail_count = "adc ecx,ecx" modify exact [ecx];
extern void backward_bytes(void);
#pragma aux backward_bytes = 0x66 0xf3 0xa4 "pop es" "cld" modify exact [esi edi ecx];
extern void load_copy_segment(void);
#pragma aux load_copy_segment = 0x8c 0xda modify exact [edx edi];
extern void begin_forward_copy(unsigned char *, const unsigned char *, unsigned);
#pragma aux begin_forward_copy = "push es" 0x8e 0xc2 "push ecx" parm [edi] [esi] [ecx] modify exact [];
extern void copy_forward_dwords(void);
#pragma aux copy_forward_dwords = "rep movsd" modify exact [esi edi ecx];
extern void restore_forward_count(void);
#pragma aux restore_forward_count = "pop ecx" modify exact [ecx];
extern void finish_forward_copy(void);
#pragma aux finish_forward_copy = "rep movsb" "pop es" modify exact [esi edi ecx];

void *memmove(void *, const void *, unsigned);
#pragma aux memmove modify exact [eax edx ebx];
void *memmove(void *destination, const void *source, unsigned count)
{
    const unsigned char *end, *from, *to;

    save_source(source);
    save_count(count);
    from = source_or_end_in_edx();
    to = move_destination();
    if (from == to)
        goto done;
    if ((unsigned long)from < (unsigned long)to) {
        end = pointer_in_edx(source_or_end_in_edx() + count);
        if ((unsigned long)end > (unsigned long)move_destination()) {
            unsigned char *last = destination_in_edi((unsigned char *)move_destination() + count);
            const unsigned char *last_source = source_in_esi(source_or_end_in_edx() - 1);
            --last;
            begin_backward_copy(last, last_source, move_count());
            source_in_esi(backward_source() - 1);
            destination_in_edi(backward_destination() - 1);
            save_count(move_count() >> 1);
            backward_words();
            backward_tail_count();
            source_in_esi(backward_source() + 1);
            destination_in_edi(backward_destination() + 1);
            backward_bytes();
            return move_destination();
        }
    }
    load_copy_segment();
    begin_forward_copy(destination_in_edi((unsigned char *)move_destination()), move_source(), move_count());
    save_count(move_count() >> 2);
    copy_forward_dwords();
    restore_forward_count();
    save_count(move_count() & 3);
    finish_forward_copy();
done:
    return move_destination();
}
