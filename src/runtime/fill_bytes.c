/* Fill bytes with a repeating little-endian dword. The dword helper advances
   the aligned destination and may consume the count register. */
extern unsigned *fill_dword_pattern(unsigned *, unsigned, unsigned);
#pragma aux fill_dword_pattern parm [eax] [edx] [ecx] value [eax] modify exact [eax ecx];
extern unsigned pattern_register(unsigned);
#pragma aux pattern_register = "" parm [edx] value [edx] modify exact [];
extern unsigned count_register(unsigned);
#pragma aux count_register = "" parm [ecx] value [ecx] modify exact [];
extern unsigned char *destination_register(unsigned char *);
#pragma aux destination_register = "" parm [eax] value [eax] modify exact [];
unsigned char *fill_bytes(unsigned char *, unsigned, unsigned);
#pragma aux fill_bytes parm [eax] [edx] [ecx] value [eax] modify exact [eax edx ecx];
unsigned char *fill_bytes(unsigned char *destination, unsigned pattern, unsigned count)
{
    if (count_register(count)) {
        while (count_register(count) && ((unsigned)destination & 3)) {
            *destination = (unsigned char)pattern;
            destination = destination_register(destination + 1);
            pattern = pattern_register((pattern >> 8) | (pattern << 24));
            count = count_register(count - 1);
        }
        if (count_register(count) >= 4) {
            destination = (unsigned char *)fill_dword_pattern(
                (unsigned *)destination, pattern, count >> 2);
        }
        count = count_register(count & 3);
        if (count) {
            destination[0] = (unsigned char)pattern;
            if (count_register(count) > 1) {
                destination[1] = (unsigned char)(pattern >> 8);
                if (count_register(count) > 2)
                    destination[2] = (unsigned char)pattern;
            }
        }
    }
    return destination_register(destination);
}
