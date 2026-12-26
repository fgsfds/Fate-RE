#include "dosmode.h"

extern int isatty(int);
#pragma aux isatty modify exact [eax];

/* Preserve the original registers for mode table addressing and the flag byte. */
extern int keep_mode_offset(int);
#pragma aux keep_mode_offset = parm [ebx] value [ebx] modify exact [];
extern unsigned char keep_mode_flags(unsigned char);
#pragma aux keep_mode_flags = parm [cl] value [cl] modify exact [];
extern unsigned char keep_detected_flags(unsigned char);
#pragma aux keep_detected_flags = parm [ch] value [ch] modify exact [];

extern int keep_descriptor_index(int);
#pragma aux keep_descriptor_index = parm [edx] value [edx] modify exact [];

extern DescriptorMode *keep_mode_table(DescriptorMode *);
#pragma aux keep_mode_table = parm [eax] value [eax] modify exact [];
extern unsigned long keep_new_mode(unsigned long);
#pragma aux keep_new_mode = parm [ebx] value [ebx] modify exact [];

unsigned long get_io_mode(int descriptor)
{
    if ((unsigned)descriptor >= descriptor_defaults.count)
        return 0;
    if (descriptor <= 5) {
        int offset = keep_mode_offset(descriptor);
        DescriptorMode *table = keep_mode_table(descriptor_defaults.mode_table);
        DescriptorMode *mode;
        unsigned char flags;
        offset = keep_mode_offset(offset * sizeof(DescriptorMode));
        mode = (DescriptorMode *)((unsigned char *)table + offset);
        flags = keep_mode_flags(mode->bytes[1]);
        if (!(flags & 0x40)) {
            mode->bytes[1] = keep_detected_flags(flags) | 0x40;
            if (isatty(descriptor))
                ((DescriptorMode *)((unsigned char *)descriptor_defaults.mode_table + offset))->bytes[1] |= 0x20;
        }
    }
    return keep_mode_table(descriptor_defaults.mode_table)[keep_descriptor_index(descriptor)].value;
}

void set_io_mode(int descriptor, DescriptorMode mode)
{
    unsigned long value;
    int offset;
    DescriptorMode *table;
    mode.bytes[1] |= 0x40;
    value = keep_new_mode(mode.value);
    offset = keep_descriptor_index(descriptor);
    table = keep_mode_table(descriptor_defaults.mode_table);
    offset = keep_descriptor_index(offset * sizeof(DescriptorMode));
    ((DescriptorMode *)((unsigned char *)table + offset))->value = value;
}
