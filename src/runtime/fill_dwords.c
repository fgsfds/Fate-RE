/* Fill dwords, advancing the destination in EAX for the byte-fill caller.
   The count is measured in dwords. */
unsigned *fill_dwords(unsigned *destination, unsigned pattern, unsigned count);
#pragma aux fill_dwords parm [eax] [edx] [ecx] value [eax] modify exact [eax ecx];
unsigned *fill_dwords(unsigned *destination, unsigned pattern, unsigned count)
{
    while (count && ((unsigned)destination & 31)) {
        *destination++ = pattern;
        --count;
    }
    while (count >= 8) {
        destination[0] = pattern;
        destination[1] = pattern;
        destination[2] = pattern;
        destination[3] = pattern;
        destination[4] = pattern;
        destination[5] = pattern;
        destination[6] = pattern;
        destination[7] = pattern;
        destination += 8;
        count -= 8;
    }
    if (count >= 4) {
        destination[0] = pattern;
        destination[1] = pattern;
        destination[2] = pattern;
        destination[3] = pattern;
        destination += 4;
        count -= 4;
    }
    while (count) {
        *destination++ = pattern;
        --count;
    }
    return destination;
}
