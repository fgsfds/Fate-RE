#include "dosmode.h"

extern int keep_descriptor_index(int);
#pragma aux keep_descriptor_index = parm [edx] value [edx] modify exact [];

/* DOS close reports failure in carry. Move it to the sign bit. */
extern int dos_close_descriptor(int, int);
#pragma aux dos_close_descriptor = "mov ah,3eh" "int 21h" "rcl eax,1" "ror eax,1" parm [eax] [ebx] value [eax] modify exact [eax];
extern void reset_descriptor_mode(DescriptorMode, int);
#pragma aux reset_descriptor_mode "set_io_mode_" parm [edx] [eax] modify exact [eax edx];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];

int close_descriptor(int descriptor)
{
    int saved = keep_descriptor_index(descriptor);
    DescriptorMode mode;
    if (dos_close_descriptor(descriptor, descriptor) >= 0) {
        mode.value = 0;
        reset_descriptor_mode(mode, keep_descriptor_index(saved));
        return 0;
    }
    set_errno(4);
    return -1;
}

/* Preserve the standalone tail entry used by the C runtime. */
extern int dos_remove_transfer(const char *);
#pragma aux dos_remove_transfer "remove_file_dos_" aborts modify exact [eax];
int remove(const char *filename)
{
    return dos_remove_transfer(filename);
}
