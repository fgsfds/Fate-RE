extern unsigned long publish_address_cursor(unsigned long value,
                                            const unsigned long *cursor);
#pragma aux publish_address_cursor = "" \
    parm nomemory [ebx] [esi] value [ebx] modify exact [];

unsigned long fpu_address_absolute_context(const unsigned long *cursor);
#pragma aux fpu_address_absolute_context parm [esi] value [ebx] \
    modify exact [ebx esi];

unsigned long fpu_address_absolute_context(const unsigned long *cursor)
{
    unsigned long value = *cursor;
    cursor++;
    return publish_address_cursor(value, cursor);
}
