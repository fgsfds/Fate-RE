/* Copy the driver interface from the mapped driver image. */
#include "hmidrv.h"

typedef struct {
    char reserved[0xd8];
    unsigned long data_offset;
    unsigned short data_selector;
    unsigned short reservedde;
    unsigned long code_offset;
    unsigned short code_selector;
} AudioDriverInterface;

extern void copy_far_driver_interface(unsigned long, unsigned, unsigned long, unsigned, void *);
#pragma aux copy_far_driver_interface parm caller [] modify exact [eax];

void audio_empty_range_stub_662e1(void);
#pragma aux audio_empty_range_stub_662e1 modify exact [eax gs];
void audio_empty_range_stub_662e1(void)
{
}

int query_driver_interface(unsigned, void *);
#pragma aux query_driver_interface parm [eax] [edx] modify exact [eax edx gs];
int query_driver_interface(unsigned slot, void *output)
{
    AudioDriverInterface *driver = audio_system.drivers[slot];
    if (driver == 0)
        return 1;
    if (output != 0) {
        copy_far_driver_interface(driver->code_offset, driver->code_selector,
                                  driver->data_offset, driver->data_selector, output);
    } else {
        return 2;
    }
    return 0;
}

void audio_dispatch_noop(void);
#pragma aux audio_dispatch_noop modify exact [eax gs];
void audio_dispatch_noop(void)
{
}
