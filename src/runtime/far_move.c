/* Move bytes between two protected-mode far pointers. */
#pragma pack(1)
typedef union {
    unsigned char __far *pointer;
    struct { unsigned offset; unsigned short selector; } parts;
} FarAddress;
#pragma pack()

void __far *far_memmove(void __far *, const void __far *, unsigned);
#pragma aux far_memmove parm [dx eax] [cx ebx] [] value [dx eax] modify exact [eax ebx ecx edx];
void __far *far_memmove(void __far *destination, const void __far *source, unsigned count)
{
    FarAddress d, s;
    d.pointer = destination;
    s.pointer = (unsigned char __far *)source;
    if (d.parts.offset == s.parts.offset && d.parts.selector == s.parts.selector)
        return destination;
    if (s.parts.offset < d.parts.offset && s.parts.offset + count > d.parts.offset) {
        while (count) {
            --count;
            d.pointer[count] = s.pointer[count];
        }
    } else {
        while (count--) {
            *d.pointer++ = *s.pointer++;
        }
    }
    return destination;
}
