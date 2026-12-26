/* Load and release a mapped digital driver image. */
#include "hmidrv.h"

/* Test both halves of the far pointer. Watcom keeps the selector in AX
   across the offset load through ECX. These declarations emit no code. */
extern void hold_selector(unsigned short);
#pragma aux hold_selector = "" parm [ax] modify exact [];
extern unsigned short saved_selector(void);
#pragma aux saved_selector = "" value [ax] modify exact [];
extern unsigned long address_offset(unsigned long);
#pragma aux address_offset = "" parm [edx] value [edx] modify exact [];

typedef struct {
    char reserved[0xd8];
    DriverAddress data, code;
    unsigned long image_size, linear_base;
    char reservedf0[0xc];
    unsigned long memory_handle;
} DriverImage;

extern DriverAddress *offset_source(DriverAddress *);
#pragma aux offset_source = "" parm [ecx] value [ecx] modify exact [];

#define DRIVER_FILENAME "hmidrv.386"

extern char *driver_strcpy(char *, const char *);
#pragma aux driver_strcpy "strcpy_" parm [eax] [edx] modify exact [eax edx];
extern char *driver_strcat(char *, const char *);
#pragma aux driver_strcat "strcat_" parm [eax] [edx] modify exact [eax edx];
extern int driver_open(const char *, int);
#pragma aux driver_open "open_" parm caller [] modify exact [eax];
extern int driver_read(int, void *, unsigned);
#pragma aux driver_read "read_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern long driver_seek(int, long, int);
#pragma aux driver_seek "lseek_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void driver_close(int);
#pragma aux driver_close "close_" parm [eax] modify exact [eax];
extern void __far *allocate_driver_memory(unsigned, unsigned long *, unsigned long *);
#pragma aux allocate_driver_memory parm caller [] modify exact [eax edx];
extern void __far *get_driver_alias(unsigned long, unsigned);
#pragma aux get_driver_alias parm caller [] modify exact [eax edx];
extern int lock_memory_region(unsigned long, unsigned);
#pragma aux lock_memory_region parm caller [] modify exact [eax];
extern int unlock_memory_region(unsigned long, unsigned);
#pragma aux unlock_memory_region parm caller [] modify exact [eax];
extern void release_driver_memory(unsigned long, unsigned, unsigned long);
#pragma aux release_driver_memory parm caller [] modify exact [eax];
extern int read_driver_image(int, void __far *, unsigned, unsigned *);
#pragma aux read_driver_image parm routine [eax] [ebx ecx] [edx] [] modify exact [eax ebx ecx edx];

/* GS is listed to suppress Watcom's unused save in the unoptimized frame. */

void audio_empty_range_stub_65efb(void);
#pragma aux audio_empty_range_stub_65efb modify exact [eax gs];
void audio_empty_range_stub_65efb(void)
{
}

int load_audio_driver_image(unsigned, unsigned, DriverAddress *, DriverAddress *,
                            unsigned long *, unsigned char *, unsigned long *);
#pragma aux load_audio_driver_image modify exact [eax ebx ecx edx gs];
int load_audio_driver_image(unsigned id, unsigned slot, DriverAddress *code, DriverAddress *data,
                            unsigned long *handle, unsigned char *image_size_byte, unsigned long *linear)
{
    int file;
    unsigned index;
    int found;
    unsigned image_state;
    index = 0;
    found = 0;
    if (slot > 5)
        return 10;
    if (id < 0xe000 || id > 0xe200)
        return 6;

    driver_strcpy(audio_system.path, audio_system.directory);
    driver_strcat(audio_system.path, DRIVER_FILENAME);
    file = driver_open(audio_system.path, 0x200);
    if (file == -1)
        return 15;
    driver_read(file, &audio_system.header, sizeof(audio_system.header));
    while (index <= audio_system.header.entry_count && !found) {
        driver_read(file, &audio_system.entry, sizeof(audio_system.entry));
        if (audio_system.entry.id == id && (audio_system.entry.flags & 0x80)) {
            found = 1;
            data->pointer = allocate_driver_memory(audio_system.entry.size, handle, linear);
            hold_selector(data->address.selector);
            if (!address_offset(offset_source(data)->address.offset)) {
                if (!saved_selector())
                    return 5;
            }
            code->pointer = get_driver_alias(data->address.offset, data->address.selector);
            if (lock_memory_region(*linear, audio_system.entry.size))
                return 5;
            read_driver_image(file, data->pointer, audio_system.entry.size, &image_state);
            *image_size_byte = (unsigned char)audio_system.entry.size;
        } else {
            driver_seek(file, audio_system.entry.size, 1);
        }
        ++index;
    }
    driver_close(file);
    return 0;
}

int unload_audio_driver_image(unsigned);
#pragma aux unload_audio_driver_image parm [eax] modify exact [eax gs];
int unload_audio_driver_image(unsigned slot)
{
    DriverImage *driver;
    if (slot > 5)
        return 10;
    driver = audio_system.drivers[slot];
    if (!driver)
        return 10;
    if (unlock_memory_region(driver->linear_base, driver->image_size))
        return 5;
    release_driver_memory(driver->data.address.offset, driver->data.address.selector, driver->memory_handle);
    release_driver_memory(driver->code.address.offset, driver->code.address.selector, driver->memory_handle);
    return 0;
}

void audio_empty_range_stub_661b8(void);
#pragma aux audio_empty_range_stub_661b8 modify exact [eax gs];
void audio_empty_range_stub_661b8(void)
{
}
