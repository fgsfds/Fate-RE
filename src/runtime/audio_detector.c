/* HMI detector state, mapped image, and parameter exchange. */
#include "hmidrv.h"
#define DETECTOR_FILENAME "hmidet.386"

typedef struct {
    char reserved[0x5c];
    unsigned long ax, ch, cl, dx;
    char reserved6c[0xa8 - 0x6c];
    unsigned char flags;
    char reserveda9[0xb4 - 0xa9];
    short __far *windows_ids;
} DetectorSettings;

extern unsigned long detector_parameter_ax, detector_parameter_cl, detector_parameter_ch, detector_parameter_dx;
extern long seek_detector_file(long, long, int);
#pragma aux seek_detector_file "lseek_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void read_driver_parameters(unsigned long, unsigned, unsigned long, unsigned);
#pragma aux read_driver_parameters parm caller [] modify exact [eax];

extern void windows_driver_interrupt(long);
#pragma aux windows_driver_interrupt parm caller [] modify exact [eax];
extern void windows_driver_interrupt_stop(long);
#pragma aux windows_driver_interrupt_stop parm caller [] modify exact [eax];
extern int driver_command_3(unsigned long, unsigned, unsigned long, unsigned long, unsigned long, unsigned long, unsigned);
#pragma aux driver_command_3 parm caller [] modify exact [eax];
extern void close_detector_file(long);
#pragma aux close_detector_file "close_" parm [eax] modify exact [eax];
extern int unlock_memory_region(unsigned long, unsigned);
#pragma aux unlock_memory_region parm caller [] modify exact [eax];
extern void release_driver_memory(unsigned long, unsigned, unsigned long);
#pragma aux release_driver_memory parm caller [] modify exact [eax];

extern char *detector_strcpy(char *, const char *);
#pragma aux detector_strcpy "strcpy_" parm [eax] [edx] modify exact [eax edx];
extern char *detector_strcat(char *, const char *);
#pragma aux detector_strcat "strcat_" parm [eax] [edx] modify exact [eax edx];
extern int detector_open(const char *, int);
#pragma aux detector_open "open_" parm caller [] modify exact [eax];
extern int detector_read(int, void *, unsigned);
#pragma aux detector_read "read_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void __far *allocate_driver_memory(unsigned, unsigned long *, unsigned long *);
#pragma aux allocate_driver_memory parm caller [] modify exact [eax edx];
extern void __far *get_driver_alias(unsigned long, unsigned);
#pragma aux get_driver_alias parm caller [] modify exact [eax edx];
extern int lock_memory_region(unsigned long, unsigned);
#pragma aux lock_memory_region parm caller [] modify exact [eax];

/* In these unoptimized routines, listing GS suppresses Watcom's unused GS save. */

typedef struct {
    char reserved[0x5c];
    unsigned long driver_status;
    char reserved60[0xc];
    DriverCommands commands;
    char reservedd6[0x104 - 0xd6];
    unsigned long driver_record;
} DetectorCommands;

extern int read_driver_image(int, void __far *, unsigned, unsigned *);
#pragma aux read_driver_image parm routine [eax] [ebx ecx] [edx] [] modify exact [eax ebx ecx edx];
extern void read_driver_command_table(unsigned long, unsigned, unsigned long, unsigned, void *);
#pragma aux read_driver_command_table parm caller [] modify exact [eax];

/* GS is listed to suppress Watcom's unused save in the unoptimized frame. */

extern void get_driver_tables(unsigned long, unsigned, unsigned long, unsigned);
#pragma aux get_driver_tables parm caller [] modify exact [eax];
extern char *copy_driver_record(unsigned);
#pragma aux copy_driver_record parm caller [] modify exact [eax];
extern char *get_detector_callback(const char *);
#pragma aux get_detector_callback "getenv_" parm [eax] modify exact [eax];
extern void set_driver_callback(unsigned, char *);
#pragma aux set_driver_callback parm caller [] modify exact [eax];
extern unsigned long driver_command_0(unsigned long, unsigned, unsigned long, unsigned);
#pragma aux driver_command_0 parm caller [] modify exact [eax];

#define LOAD_COMMANDS(out) \
    read_driver_command_table(audio_detector.code.address.offset, audio_detector.code.address.selector, \
                              audio_detector.data.address.offset, audio_detector.data.address.selector, out)

#define INSTALL_CALLBACKS(callback_index, callback) \
    if (audio_detector.commands.flags & 1) { \
        get_driver_tables(audio_detector.code.address.offset, audio_detector.code.address.selector, \
                          audio_detector.data.address.offset, audio_detector.data.address.selector); \
        callback_index = 0; \
        while (copy_driver_record(callback_index)) { \
            callback = get_detector_callback(copy_driver_record(callback_index)); \
            set_driver_callback(callback_index, callback); \
            ++callback_index; \
        } \
    }

#define SAVE_WORKING_INTERFACE(out, status) \
    LOAD_COMMANDS(&(out)->commands); \
    audio_detector.active_commands = &(out)->commands; \
    (out)->driver_status = status; \
    (out)->driver_record = (out)->commands.driver_record

void audio_detection_noop(void);
#pragma aux audio_detection_noop modify exact [eax gs];
void audio_detection_noop(void)
{
}

int open_audio_detector(const char *);
#pragma aux open_audio_detector parm [eax] modify exact [eax gs];
int open_audio_detector(const char *directory)
{
    /* Retain the original unused frame slots. */
    volatile long reserved_4, reserved_8;
    if (audio_detector.flags & 1)
        return 3;
    if (directory) {
        detector_strcpy(audio_detector.path, directory);
        detector_strcat(audio_detector.path, DETECTOR_FILENAME);
    } else {
        detector_strcpy(audio_detector.path, DETECTOR_FILENAME);
    }
    audio_detector.file = detector_open(audio_detector.path, 0x200);
    if (audio_detector.file == -1)
        return 15;
    detector_read(audio_detector.file, &audio_detector.header, sizeof(audio_detector.header));
    audio_detector.data.pointer = allocate_driver_memory(4096, &audio_detector.memory_handle, &audio_detector.linear_base);
    if (audio_detector.data.pointer == 0)
        return 5;
    audio_detector.code.pointer = get_driver_alias(audio_detector.data.address.offset, audio_detector.data.address.selector);
    if (lock_memory_region(audio_detector.linear_base, 4096) != 0)
        return 5;
    seek_detector_file(audio_detector.file, 0, 0);
    audio_detector.flags |= 1;
    return 0;
}

int close_audio_detector(void);
#pragma aux close_audio_detector modify exact [eax gs];
int close_audio_detector(void)
{
    audio_detector.flags &= ~1;
    close_detector_file(audio_detector.file);
    if (unlock_memory_region(audio_detector.linear_base, 4096) != 0)
        return 5;
    release_driver_memory(audio_detector.data.address.offset, audio_detector.data.address.selector,
                          audio_detector.memory_handle);
    release_driver_memory(audio_detector.code.address.offset, audio_detector.code.address.selector,
                          audio_detector.memory_handle);
    return 0;
}

int detect_audio_driver(unsigned, DetectorCommands *);
#pragma aux detect_audio_driver parm [eax] [edx] modify exact [eax edx gs];
int detect_audio_driver(unsigned id, DetectorCommands *output)
{
    int found = 0;
    unsigned long driver_status = 0;
    long entry_offset;
    unsigned image_state;
    unsigned long bytes;
    unsigned callback_index = 0;
    char *callback = 0;

    if (!output)
        return 2;
    if (id < 0xe000 || id > 0xe200)
        return 6;
    audio_detector.entry_index = 0;
    seek_detector_file(audio_detector.file, 0, 0);
    detector_read(audio_detector.file, &audio_detector.header, sizeof(audio_detector.header));
    while (audio_detector.entry_index <= audio_detector.header.entry_count && !found) {
        entry_offset = seek_detector_file(audio_detector.file, 0, 1);
        detector_read(audio_detector.file, &audio_detector.entry, sizeof(audio_detector.entry));
        bytes = audio_detector.entry.size;
        if (audio_detector.entry.id == id && (audio_detector.entry.flags & 0x80)) {
            found = 1;
            read_driver_image(audio_detector.file, audio_detector.data.pointer, bytes, &image_state);
        } else {
            seek_detector_file(audio_detector.file, bytes, 1);
        }
        ++audio_detector.entry_index;
    }
    if (found) {
        LOAD_COMMANDS(&audio_detector.commands);
        INSTALL_CALLBACKS(callback_index, callback)
        driver_status = driver_command_0(audio_detector.code.address.offset, audio_detector.code.address.selector,
                                        audio_detector.data.address.offset, audio_detector.data.address.selector);
        if (driver_status) {
            SAVE_WORKING_INTERFACE(output, driver_status);
            audio_detector.active_offset = entry_offset;
            return 0;
        }
        return 8;
    }
    return 7;
}

int load_detector_command_table(unsigned, DetectorCommands *);
#pragma aux load_detector_command_table parm [eax] [edx] modify exact [eax edx gs];
int load_detector_command_table(unsigned id, DetectorCommands *output)
{
    unsigned long bytes;
    int found = 0;
    long entry_offset;
    unsigned image_state;

    if (!output)
        return 2;
    if (id < 0xe000 || id > 0xe200)
        return 6;
    audio_detector.entry_index = 0;
    seek_detector_file(audio_detector.file, 0, 0);
    detector_read(audio_detector.file, &audio_detector.header, sizeof(audio_detector.header));
    while (audio_detector.entry_index <= audio_detector.header.entry_count && !found) {
        entry_offset = seek_detector_file(audio_detector.file, 0, 1);
        detector_read(audio_detector.file, &audio_detector.entry, sizeof(audio_detector.entry));
        bytes = audio_detector.entry.size;
        if (audio_detector.entry.id == id && (audio_detector.entry.flags & 0x80)) {
            found = 1;
            read_driver_image(audio_detector.file, audio_detector.data.pointer, bytes, &image_state);
        } else {
            seek_detector_file(audio_detector.file, bytes, 1);
        }
        ++audio_detector.entry_index;
    }
    if (found) {
        read_driver_command_table(audio_detector.code.address.offset, audio_detector.code.address.selector,
                                  audio_detector.data.address.offset, audio_detector.data.address.selector,
                                  &output->commands);
        audio_detector.active_commands = &output->commands;
        audio_detector.active_offset = entry_offset;
        return 0;
    }
    return 7;
}

int find_working_audio_driver(DetectorCommands *);
#pragma aux find_working_audio_driver parm [eax] modify exact [eax gs];
int find_working_audio_driver(DetectorCommands *output)
{
    unsigned long bytes;
    int found = 0;
    unsigned long driver_status = 0;
    long entry_offset;
    unsigned image_state;
    unsigned callback_index = 0;
    char *callback = 0;

    if (!output)
        return 2;
    driver_status = 0;
    audio_detector.entry_index = 0;
    seek_detector_file(audio_detector.file, 0, 0);
    detector_read(audio_detector.file, &audio_detector.header, sizeof(audio_detector.header));

    while (audio_detector.entry_index <= audio_detector.header.entry_count && !found) {
        entry_offset = seek_detector_file(audio_detector.file, 0, 1);
        detector_read(audio_detector.file, &audio_detector.entry, sizeof(audio_detector.entry));
        bytes = audio_detector.entry.size;
        if (audio_detector.entry.flags & 0x80) {
            read_driver_image(audio_detector.file, audio_detector.data.pointer, bytes, &image_state);
            LOAD_COMMANDS(&audio_detector.commands);
            INSTALL_CALLBACKS(callback_index, callback)
            driver_status = driver_command_0(audio_detector.code.address.offset, audio_detector.code.address.selector,
                                            audio_detector.data.address.offset, audio_detector.data.address.selector);
            if (driver_status) {
                audio_detector.active_offset = entry_offset;
                SAVE_WORKING_INTERFACE(output, driver_status);
                return 0;
            }
        } else {
            seek_detector_file(audio_detector.file, bytes, 1);
        }
        ++audio_detector.entry_index;
    }
    return 7;
}

int find_next_working_audio_driver(DetectorCommands *);
#pragma aux find_next_working_audio_driver parm [eax] modify exact [eax gs];
int find_next_working_audio_driver(DetectorCommands *output)
{
    unsigned long bytes;
    int found = 0;
    unsigned long driver_status = 0;
    long entry_offset;
    unsigned image_state;
    unsigned callback_index = 0;
    char *callback = 0;

    if (!output)
        return 2;
    driver_status = 0;

    while (audio_detector.entry_index <= audio_detector.header.entry_count && !found) {
        entry_offset = seek_detector_file(audio_detector.file, 0, 1);
        detector_read(audio_detector.file, &audio_detector.entry, sizeof(audio_detector.entry));
        bytes = audio_detector.entry.size;
        if (audio_detector.entry.flags & 0x80) {
            read_driver_image(audio_detector.file, audio_detector.data.pointer, bytes, &image_state);
            LOAD_COMMANDS(&audio_detector.commands);
            INSTALL_CALLBACKS(callback_index, callback)
            driver_status = driver_command_0(audio_detector.code.address.offset, audio_detector.code.address.selector,
                                            audio_detector.data.address.offset, audio_detector.data.address.selector);
            if (driver_status) {
                audio_detector.active_offset = entry_offset;
                SAVE_WORKING_INTERFACE(output, driver_status);
                return 0;
            }
        } else {
            seek_detector_file(audio_detector.file, bytes, 1);
        }
        ++audio_detector.entry_index;
    }
    return 7;
}

int query_detected_audio_parameters(DetectorSettings *);
#pragma aux query_detected_audio_parameters parm [eax] modify exact [eax gs];
int query_detected_audio_parameters(DetectorSettings *settings)
{
    unsigned i;
    if (settings == 0)
        return 2;
    seek_detector_file(audio_detector.file, audio_detector.active_offset, 0);
    i = 0;
    while (settings->windows_ids[i] != (short)-1) {
        windows_driver_interrupt(settings->windows_ids[i]);
        ++i;
    }
    read_driver_parameters(audio_detector.code.address.offset, audio_detector.code.address.selector,
                           audio_detector.data.address.offset, audio_detector.data.address.selector);
    i = 0;
    while (settings->windows_ids[i] != (short)-1) {
        windows_driver_interrupt_stop(settings->windows_ids[i]);
        ++i;
    }
    settings->ax = detector_parameter_ax;
    settings->cl = detector_parameter_cl;
    settings->ch = detector_parameter_ch;
    settings->dx = detector_parameter_dx;
    if (!(settings->flags & 1)) {
        if (detector_parameter_ch > 1 && detector_parameter_ch < 16)
            return 0;
        return 17;
    }
    return 0;
}

int apply_detected_audio_parameters(DetectorSettings *);
#pragma aux apply_detected_audio_parameters parm [eax] modify exact [eax gs];
int apply_detected_audio_parameters(DetectorSettings *settings)
{
    unsigned long ax, ch, cl;
    /* Retain the original unused frame slots. */
    volatile long reserved_10, reserved_14;
    int status;
    if (settings == 0)
        return 2;
    ax = settings->ax;
    cl = settings->cl;
    ch = settings->ch;
    if (!(settings->flags & 1)) {
        if (ch < 2 || ch > 15)
            return 17;
    }
    windows_driver_interrupt(settings->cl);
    status = driver_command_3(audio_detector.code.address.offset, audio_detector.code.address.selector,
                              ax, ch, cl, audio_detector.data.address.offset, audio_detector.data.address.selector);
    windows_driver_interrupt_stop(settings->cl);
    return status;
}

void audio_detection_end(void);
#pragma aux audio_detection_end modify exact [eax gs];
void audio_detection_end(void)
{
}
