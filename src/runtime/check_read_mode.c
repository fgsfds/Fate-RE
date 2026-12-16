extern unsigned long get_io_mode(int);
#pragma aux get_io_mode modify exact [eax];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];

int readable_descriptor_mode(int descriptor)
{
    unsigned long mode = get_io_mode(descriptor);
    if (!mode) {
        set_errno(4);
        return -1;
    }
    if (!(mode & 1)) {
        set_errno(6);
        return -1;
    }
    return (int)mode;
}
