/* Open an HMI driver and initialize its DMA ring and mixer workspace. */
#include "hmidrv.h"
typedef struct {
    unsigned char flags;
    char reserved01[3];
    unsigned long rate, channels, bits, pan, minimum_block, dma_count_port;
    unsigned long next_cursor, cursor, samples_due;
    unsigned char *write_cursor;
    unsigned long mix_block;
    void *queue;
    DriverAddress position;
    unsigned char *ring, *ring_end;
    unsigned long ring_size;
    unsigned char *workspace, *workspace_end;
    unsigned long workspace_size;
    long active_samples;
    void *samples;
    unsigned long io_base, irq, dma, extra_dma;
    char interface_prefix[0x24];
    unsigned long format_bits, format_stereo;
    char interface_middle[0x11];
    unsigned char interface_flags;
    char interface_end[0x2e];
    DriverAddress data, code;
    unsigned char image_size;
    char image_size_padding[3];
    unsigned long image_base, buffer_base;
    DriverAddress dma_buffer;
    unsigned long image_handle, physical, id;
    void (*service)(void);
} Driver;

extern int load_audio_driver_image(unsigned, unsigned, DriverAddress *, DriverAddress *,
                                   unsigned long *, unsigned char *, unsigned long *);
#pragma aux load_audio_driver_image modify exact [eax ebx ecx edx];
extern void *allocate_driver_workspace(unsigned long);
#pragma aux allocate_driver_workspace parm [eax] modify exact [eax];
extern void *clear_driver_memory(void *, int, unsigned);
#pragma aux clear_driver_memory "memset_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int query_driver_interface(unsigned, void *);
#pragma aux query_driver_interface parm [eax] [edx] modify exact [eax edx];
unsigned long allocate_audio_buffer(unsigned long, unsigned long *, unsigned long *, DriverAddress *);
#pragma aux allocate_audio_buffer modify exact [eax ebx ecx edx gs];
extern int unload_audio_driver_image(unsigned);
#pragma aux unload_audio_driver_image parm [eax] modify exact [eax];

extern void __far *driver_command_11(unsigned long, unsigned, unsigned long, unsigned);
#pragma aux driver_command_11 parm caller [] modify exact [eax edx];
extern void windows_driver_interrupt(unsigned long);
#pragma aux windows_driver_interrupt parm caller [] modify exact [eax];
extern void driver_configure_secondary(unsigned long, unsigned, unsigned long, unsigned,
                                      unsigned long, unsigned long, unsigned long,
                                      unsigned long, unsigned long, unsigned long);
#pragma aux driver_configure_secondary parm caller [] modify exact [eax];
extern void driver_secondary_command_3(unsigned long, unsigned, unsigned long, unsigned);
#pragma aux driver_secondary_command_3 parm caller [] modify exact [eax];
extern void driver_secondary_command_2(unsigned long, unsigned, unsigned long, unsigned, unsigned long);
#pragma aux driver_secondary_command_2 parm caller [] modify exact [eax];
extern void driver_secondary_command_4(unsigned long, unsigned, unsigned long, unsigned, unsigned long, unsigned long);
#pragma aux driver_secondary_command_4 parm caller [] modify exact [eax];

#define DRIVER_ADDRESS(driver) \
    (driver)->code.address.offset, (driver)->code.address.selector, \
    (driver)->data.address.offset, (driver)->data.address.selector

/* The historical null test loads the ring into EAX before testing it. */
/* Reload the allocated ring through EAX before checking for failure. */
extern unsigned char *test_ring(unsigned char *);
#pragma aux test_ring = "" parm [eax] value [eax] modify exact [];

void audio_noop_6182b(void);
#pragma aux audio_noop_6182b modify exact [eax gs];
void audio_noop_6182b(void)
{
}

int audio_driver_init(Driver *, unsigned *);
#pragma aux audio_driver_init parm [eax] [edx] modify exact [eax edx gs];
int audio_driver_init(Driver *driver, unsigned *out_slot)
{
    unsigned slot, i;
    int status;

    for (slot = 0; slot < 5; ++slot) {
        if (!audio_system.drivers[slot])
            break;
    }
    /* Preserve the historical slot-exhaustion check. */
    if (slot == 6)
        return 11;
    audio_system.drivers[slot] = driver;
    if (!driver->data.address.offset) {
        if (!driver->data.address.selector) {
            status = load_audio_driver_image(driver->id, slot, &driver->code, &driver->data,
                                             &driver->image_handle, &driver->image_size, &driver->image_base);
            if (status)
                return status;
            driver->samples = allocate_driver_workspace(0x1e00);
            driver->workspace = allocate_driver_workspace(0x4000);
            driver->flags |= 2;
        }
    }

    clear_driver_memory(driver->samples, 0, 0x1e00);
    status = query_driver_interface(slot, driver->interface_prefix);
    if (status)
        return status;

    if (!driver->ring) {
        driver->flags |= 4;
        driver->ring = (unsigned char *)allocate_audio_buffer(driver->ring_size, &driver->buffer_base,
                                             &driver->physical, &driver->dma_buffer);
        if (!test_ring(driver->ring)) {
            unload_audio_driver_image(slot);
            return 5;
        }

        if (driver->format_bits == 8) {
            if (driver->interface_flags & 0x80) {
                for (i = 0; i < driver->ring_size; ++i)
                    driver->ring[i] = 0;
            } else {
                for (i = 0; i < driver->ring_size; ++i)
                    driver->ring[i] = 0x80;
            }
        } else {
            for (i = 0; i < driver->ring_size; ++i)
                driver->ring[i] = 0;
        }
    }

    driver->ring_end = driver->ring + driver->ring_size;
    driver->dma_count_port = dma_count_ports[driver->dma];
    driver->write_cursor = driver->ring;
    driver->workspace_end = driver->workspace + 0x4000;
    driver->workspace_size = 0x4000;
    driver->queue = 0;
    driver->active_samples = -1;
    driver->mix_block = 0x400;
    driver->minimum_block = 0x20;
    driver->bits = driver->format_bits;
    driver->channels = driver->format_stereo + 1;
    driver->pan = 0x8000;
    driver->service = audio_driver_services[slot];
    driver->next_cursor = 0;
    driver->cursor = 0;
    driver->samples_due = 0;

    if (driver->interface_flags & 2)
        driver->position.pointer = driver_command_11(DRIVER_ADDRESS(driver));
    windows_driver_interrupt(driver->dma);
    driver_configure_secondary(DRIVER_ADDRESS(driver), driver->io_base, driver->irq,
                               driver->dma, driver->extra_dma, driver->extra_dma, driver->extra_dma);
    driver_secondary_command_3(DRIVER_ADDRESS(driver));
    driver_secondary_command_2(DRIVER_ADDRESS(driver), driver->rate);
    driver_secondary_command_4(DRIVER_ADDRESS(driver), driver->buffer_base, driver->ring_size);
    driver->flags |= 1;
    *out_slot = slot;
    return 0;
}

/* Allocate audio buffers and release the resources owned by a digital driver. */
extern int query_extender(void);
#pragma aux query_extender modify exact [eax];
/* Caller views of the register entry points below. The two callees read
   those registers directly to keep the original Watcom stack slots. */
extern int request_dma_page(DriverAddress *, unsigned long *, unsigned long *);
#pragma aux request_dma_page "allocate_dpmi_audio_buffer_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void allocate_dos_buffer(unsigned, unsigned long *, unsigned long *);
#pragma aux allocate_dos_buffer parm caller [] modify exact [eax];
extern int lock_memory_region(unsigned long, unsigned long);
#pragma aux lock_memory_region parm caller [] modify exact [eax];
extern int driver_command_5(unsigned long, unsigned, unsigned long, unsigned);
#pragma aux driver_command_5 parm caller [] modify exact [eax];
extern int driver_secondary_command_1(unsigned long, unsigned, unsigned long, unsigned);
#pragma aux driver_secondary_command_1 parm caller [] modify exact [eax];
extern void windows_driver_interrupt_stop(long);
#pragma aux windows_driver_interrupt_stop parm caller [] modify exact [eax];
void release_dpmi_audio_buffer(unsigned, unsigned long);
#pragma aux release_dpmi_audio_buffer parm [eax] [edx] modify exact [eax ebx edx gs];
extern void release_dos_buffer(unsigned);
#pragma aux release_dos_buffer parm caller [] modify exact [eax];
extern void release_driver_workspace(void *, unsigned long);
#pragma aux release_driver_workspace parm [eax] [edx] modify exact [eax edx];

/* Watcom passes a far pointer in DX:EAX. Its selector is the word in DX. */
extern unsigned short buffer_selector(const void __far *);
#pragma aux buffer_selector = "" parm caller [eax dx] value [dx] modify exact [];

extern void release_buffer_page(unsigned, unsigned long, unsigned long);
#pragma aux release_buffer_page "release_dpmi_audio_buffer_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];

/* GS is listed to suppress Watcom's unused save in the unoptimized frame. */
int audio_driver_shutdown(unsigned, int, int);
#pragma aux audio_driver_shutdown modify exact [eax ebx edx gs];
int audio_driver_shutdown(unsigned slot, int release_buffer, int release_image)
{
    Driver *driver = audio_system.drivers[slot];
    if (!driver)
        return 10;
    if (!(driver->flags & 2))
        return 1;
    driver->queue = 0;
    driver_command_5(driver->code.address.offset, driver->code.address.selector,
                     driver->data.address.offset, driver->data.address.selector);
    driver_secondary_command_1(driver->code.address.offset, driver->code.address.selector,
                                driver->data.address.offset, driver->data.address.selector);
    windows_driver_interrupt_stop(driver->dma);
    if ((driver->flags & 4) && release_buffer) {
        driver->flags &= ~4;
        if ((query_extender() & 0xff) == 3) {
            release_buffer_page(buffer_selector(driver->dma_buffer.pointer),
                                  driver->physical, driver->buffer_base);
        } else {
            release_dos_buffer(buffer_selector(driver->dma_buffer.pointer));
            driver->flags &= ~4;
        }
    }
    if ((driver->flags & 2) && release_image) {
        unload_audio_driver_image(slot);
        driver->data.pointer = 0;
        driver->code.pointer = 0;
        release_driver_workspace(driver->workspace, driver->workspace_size);
        release_driver_workspace(driver->samples, 0x1e00);
        driver->flags &= ~2;
    }
    audio_system.drivers[slot] = 0;
    driver->flags &= ~1;
    return 0;
}

unsigned long allocate_audio_buffer(unsigned long bytes, unsigned long *base,
                                    unsigned long *physical, DriverAddress *buffer)
{
    unsigned long selector;

    if ((query_extender() & 0xff) == 3) {
        if (request_dma_page(buffer, physical, base) != 0)
            return 0;
        lock_memory_region(buffer->address.offset, bytes);
        return buffer->address.offset;
    } else {
        allocate_dos_buffer((bytes >> 4) + 4, base, &selector);
        while ((*base & 0xffff) > 0xffff - bytes)
            allocate_dos_buffer((bytes >> 4) + 4, base, &selector);
        buffer->pointer = (void __far *)((__segment)selector :> (void *)0);
        return *base;
    }
}

/* Use the DOS exchange block to request a DPMI audio buffer. */
extern int allocate_exchange_block(unsigned, unsigned long *, unsigned long *);
#pragma aux allocate_exchange_block parm caller [] modify exact [eax];
extern int release_exchange_block(unsigned long, unsigned long);
#pragma aux release_exchange_block parm caller [] modify exact [eax];
extern int free_dpmi_buffer(unsigned long);
#pragma aux free_dpmi_buffer parm caller [] modify exact [eax];
extern void __far *copy_audio_exchange(void __far *, const void __far *, unsigned);
#pragma aux copy_audio_exchange "_fmemcpy_" parm routine [dx eax] [cx ebx] [] modify exact [eax ebx ecx edx];
/* The original register ABI supplies an additional input in EBX. */
extern unsigned long current_buffer_cookie(void);
#pragma aux current_buffer_cookie = "" value [ebx] modify exact [];
typedef void __far *AudioFarBuffer;

extern unsigned long *current_physical_output(void);
#pragma aux current_physical_output = "" value [ebx] modify exact [];
extern int query_dpmi_buffer(unsigned long);
#pragma aux query_dpmi_buffer parm caller [] modify exact [eax];
extern unsigned long map_dpmi_buffer(unsigned long);
#pragma aux map_dpmi_buffer parm caller [] modify exact [eax];

extern AudioFarBuffer *current_audio_buffer(void);
#pragma aux current_audio_buffer = "" value [eax] modify exact [];
extern unsigned long *current_auxiliary_output(void);
#pragma aux current_auxiliary_output = "" value [edx] modify exact [];
/* EAX, EDX and EBX carry the output pointers. The register accessors keep
 * their frame slots in the order used by the original ABI. */
int allocate_dpmi_audio_buffer(void);
#pragma aux allocate_dpmi_audio_buffer modify exact [eax ebx edx gs];
int allocate_dpmi_audio_buffer(void)
{
    unsigned long exchange_handle;
    /* Preserve the original unused slot in the unoptimized frame. */
    volatile unsigned long reserved;
    unsigned long exchange_segment;
    unsigned long * volatile physical_output;
    unsigned long physical;
    int query_status;
    unsigned long mapped;
    unsigned long __far *exchange;
    unsigned long *auxiliary;
    AudioFarBuffer *buffer;

    buffer = current_audio_buffer();
    auxiliary = current_auxiliary_output();
    physical_output = current_physical_output();
    physical = 0;
    query_status = 0;
    *buffer = 0;
    *auxiliary = 0;
    *physical_output = 0;
    exchange_handle = 0;
    if (allocate_exchange_block(0x20, &exchange_segment, &exchange_handle) != 0)
        return 0;

    exchange = (unsigned long __far *)((__segment)exchange_segment :> (void *)0);
    *exchange = 0x1000;
    query_status = query_dpmi_buffer(exchange_handle);
    copy_audio_exchange(&audio_system.exchange, exchange, sizeof(audio_system.exchange));
    release_exchange_block(exchange_segment, exchange_handle);
    if (query_status == 0) {
        audio_system.exchange.physical.low &= 0xf000;
        mapped = map_dpmi_buffer(audio_system.exchange.physical.address);
        physical = audio_system.exchange.physical.address;
        *buffer = (void __far *)((__segment)0 :> (void *)mapped);
        *physical_output = physical;
        return 0;
    }
    return 5;
}

void release_dpmi_audio_buffer(unsigned selector, unsigned long physical)
{
    volatile unsigned long cookie = current_buffer_cookie();
    unsigned long exchange_segment, exchange_handle;
    void __far *exchange;
    allocate_exchange_block(0x20, &exchange_segment, &exchange_handle);
    exchange = (void __far *)((__segment)exchange_segment :> (void *)0);
    copy_audio_exchange(exchange, &audio_system.exchange, sizeof(audio_system.exchange));
    free_dpmi_buffer(exchange_handle);
    release_exchange_block(exchange_segment, exchange_handle);
}

extern void service_driver(Driver *);
#pragma aux service_driver "service_driver_" parm caller [] modify exact [eax];

void service_audio_driver_0(void);
#pragma aux service_audio_driver_0 modify exact [eax gs];
void service_audio_driver_0(void)
{
    service_driver(audio_system.drivers[0]);
}

void service_audio_driver_1(void);
#pragma aux service_audio_driver_1 modify exact [eax gs];
void service_audio_driver_1(void)
{
    service_driver(audio_system.drivers[1]);
}

void service_audio_driver_2(void);
#pragma aux service_audio_driver_2 modify exact [eax gs];
void service_audio_driver_2(void)
{
    service_driver(audio_system.drivers[2]);
}

void service_audio_driver_3(void);
#pragma aux service_audio_driver_3 modify exact [eax gs];
void service_audio_driver_3(void)
{
    service_driver(audio_system.drivers[3]);
}

void service_audio_driver_4(void);
#pragma aux service_audio_driver_4 modify exact [eax gs];
void service_audio_driver_4(void)
{
    service_driver(audio_system.drivers[4]);
}

void audio_noop_62185(void);
#pragma aux audio_noop_62185 modify exact [eax gs];
void audio_noop_62185(void)
{
}
