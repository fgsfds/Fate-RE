#include "dpmiregs.h"
#include "dosio.h"

/* A packet clear can clobber GS before the next far access. */
#pragma aux memset modify exact [eax ebx edx gs];

typedef char RealModeRegisterSize[sizeof(RealModeRegisters) == 50 ? 1 : -1];

extern unsigned short FP_SEG(const void __far *);
#pragma aux FP_SEG = parm caller [eax dx] value [dx];

extern int int386(int, DpmiRegisters *, DpmiRegisters *);
#pragma aux int386 modify exact [eax ebx edx];

#pragma pack(1)
typedef union {
    unsigned char __far *pointer;
    struct {
        unsigned long offset;
        unsigned short selector;
    } parts;
} CdFarAddress;
#pragma pack()
typedef char CdFarAddressSize[sizeof(CdFarAddress) == 6 ? 1 : -1];

extern RealModeRegisters cd_registers;
extern short cd_drive_letter, cd_probe_result, cd_device_handle;
extern unsigned short dos_segment, dos_buffer_offset;
extern unsigned short cd_request_segment, cd_driver_offset;
extern unsigned short cd_buffers_segment, cd_buffer_offset;
extern unsigned short cd_header_segment, cd_header_offset;
extern void __far *cd_request_address;
extern CdFarAddress cd_header_address;
extern char cd_driver_name[];
extern short first_cd_track, last_cd_track;
extern int selected_cd_track;
extern short active_cd_track, cd_playback_pending;
extern unsigned char cd_track_start[][5], cd_lead_out[4];

extern void __far *_fmemmove(unsigned char __far *, const unsigned char __far *, unsigned);
#pragma aux _fmemmove modify exact [eax ebx ecx edx];

extern int format_cd_status(char *, const char *, ...);
#pragma aux format_cd_status "sprintf_" parm caller [] modify exact [eax];
extern char error_buffer[];

#pragma data_seg("CONST", "DATA")
const char cd_paused_message[] = "CD PAUSED";
const char cd_resumed_message[] = "CD MUSIC RESUMED";
const char cd_stopped_message[] = "CD MUSIC STOPPED";
const char cd_reset_message[] = "CD DISC RESET";
static const char cd_padding[2] = { 0 };
#pragma data_seg()

int simulate_real_mode_interrupt(int interrupt_no, RealModeRegisters *real_regs)
{
    DpmiRegisters regs;
    DpmiSegments segs;
    memset(&regs, 0, sizeof(regs));
    segread(&segs);
    regs.eax.value = 0x300;
    regs.ebx.value = (short)interrupt_no;
    regs.ecx.value = 0;
    segs.es = FP_SEG((void __far *)real_regs);
    regs.edi.value = (unsigned long)real_regs;
    real_regs->sp = 0;
    real_regs->flags = 0;
    real_regs->ss = real_regs->sp;
    return int386x(0x31, &regs, &regs, &segs);
}

void __far *allocate_dos_memory(short size)
{
    DpmiRegisters regs;
    regs.eax.value = 0x100;
    regs.ebx.value = (size + 16) / 16;
    int386(0x31, &regs, &regs);
    if (!regs.carry.value) {
        dos_segment = regs.eax.words.low;
        dos_buffer_offset = 0;
        return (void __far *)(void *)((unsigned long)regs.eax.words.low << 4);
    }
    return 0;
}

int detect_cd_drives(void)
{
    memset(&cd_registers, 0, sizeof(cd_registers));
    cd_registers.eax = 0x1500;
    cd_registers.ebx = 0;
    simulate_real_mode_interrupt(0x2f, &cd_registers);
    if (cd_registers.ebx) {
        cd_drive_letter = (short)cd_registers.ecx + 'A';
        return cd_registers.ecx + 'A';
    }
    return 0;
}

void prepare_cd_request_buffers(void)
{
    if (allocate_dos_memory(cd_probe_result * 5) != 0) {
        cd_buffers_segment = dos_segment;
        cd_buffer_offset = dos_buffer_offset;
        cd_request_address = (void __far *)(void *)((unsigned long)cd_buffers_segment << 4);
    }
    memset(&cd_registers, 0, sizeof(cd_registers));
    cd_registers.eax = 0x1501;
    cd_registers.ebx = cd_buffer_offset;
    cd_registers.es = cd_buffers_segment;
    simulate_real_mode_interrupt(0x2f, &cd_registers);
}

int send_cd_driver_request(short handle, short length, short command);
#pragma aux send_cd_driver_request modify exact [eax edx ebx gs];
int send_cd_driver_request(short handle, short length, short command)
{
    memset(&cd_registers, 0, sizeof(cd_registers));
    cd_registers.ebx = handle;
    cd_registers.ds = cd_request_segment;
    cd_registers.edx = cd_driver_offset;
    cd_registers.ecx = length;
    cd_registers.eax = command;
    return simulate_real_mode_interrupt(0x21, &cd_registers);
}

/* The MSCDEX request packet starts at offset zero of the DOS segment. */
#define CD_REQUEST ((unsigned char __far *)(void *)((unsigned long)cd_request_segment << 4))

int request_cd_device_status(short handle)
{
    unsigned char __far *packet = CD_REQUEST;
    packet[0] = 0;
    return send_cd_driver_request(handle, 1, 0x4403);
}

int request_cd_device_control(int handle)
{
    unsigned char __far *packet = CD_REQUEST;
    packet[0] = 5;
    return send_cd_driver_request(handle, 1, 0x4403);
}

int request_cd_disk_info(int handle)
{
    unsigned char __far *packet = CD_REQUEST;
    packet[0] = 2;
    return send_cd_driver_request(handle, 1, 0x4403);
}

void read_cd_track_info(short handle)
{
    unsigned first, last;
    unsigned char __far *packet = CD_REQUEST;
    packet[0] = 0x0a;
    send_cd_driver_request(handle, 8, 0x4402);
    first = packet[1];
    first_cd_track = first;
    last = packet[2];
    last_cd_track = last;
    cd_lead_out[0] = packet[3];
    cd_lead_out[1] = packet[4];
    cd_lead_out[2] = packet[5];
    cd_lead_out[3] = packet[6];
}

void read_cd_track_start(short handle, unsigned char track)
{
    unsigned char __far *packet = CD_REQUEST;
    packet[1] = track;
    packet[0] = 0x0b;
    send_cd_driver_request(handle, 8, 0x4402);
    cd_track_start[track][0] = packet[2];
    cd_track_start[track][1] = packet[3];
    cd_track_start[track][2] = packet[4];
    cd_track_start[track][3] = packet[5];
    cd_track_start[track][4] = packet[6];
}

/* Discover the driver and cache its track table. */
int initialize_cd_audio(void)
{
    unsigned char __far *packet;
    int track;
    cd_probe_result = (short)detect_cd_drives();
    if (!cd_probe_result)
        return 0;
    if (!allocate_dos_memory(0x16))
        return 0;
    cd_request_segment = dos_segment;
    cd_driver_offset = dos_buffer_offset;
    prepare_cd_request_buffers();
    packet = cd_request_address;
    cd_header_segment = (packet[4] << 8) + packet[3];
    cd_header_offset = (packet[2] << 8) + packet[1];
    cd_header_address.pointer = (unsigned char __far *)(void *)((unsigned long)cd_header_segment << 4);
    _fmemmove((unsigned char __far *)cd_driver_name, cd_header_address.pointer + 10, 8);
    if ((cd_device_handle = (short)dos_open(cd_driver_name, 2)) == -1)
        return 0;
    request_cd_disk_info(cd_device_handle);
    read_cd_track_info(cd_device_handle);
    for (track = first_cd_track; track <= last_cd_track; ++track)
        read_cd_track_start(cd_device_handle, (unsigned char)track);
    selected_cd_track = first_cd_track;
    return 1;
}

int shutdown_cd_audio(void)
{
    stop_cd_driver_playback();
    request_cd_disk_info(cd_device_handle);
    return close(cd_device_handle);
}

void stop_cd_driver_playback(void)
{
    unsigned char __far *packet = CD_REQUEST;
    memset((void *)packet, 0, 0x16);
    packet[0] = 0x16;
    packet[1] = 0;
    packet[2] = 0x85;
    memset(&cd_registers, 0, sizeof(cd_registers));
    cd_registers.es = cd_request_segment;
    cd_registers.ebx = cd_driver_offset;
    cd_registers.eax = 0x1510;
    cd_registers.ecx = (long)cd_drive_letter - 'A';
    simulate_real_mode_interrupt(0x2f, &cd_registers);
    cd_playback_pending = active_cd_track = 0;
}

/* Keep the CD frame calculations in their original Watcom registers. */
extern long hold_frame_count(long);
#pragma aux hold_frame_count = parm [eax] value [eax] modify exact [];

/* Preserve the whole seconds in EAX and the last partial second in EBX.
 * Both constraints are empty. Watcom emits the frame addition in C. */
extern long lead_out_seconds(long whole_frames, unsigned frame);
#pragma aux lead_out_seconds = "" parm [eax] [ebx] value [eax] modify exact [];
extern unsigned lead_out_frames(void);
#pragma aux lead_out_frames = "" value [ebx] modify exact [];

int play_cd_track(unsigned char track)
{
    unsigned char __far *packet;
    short last = last_cd_track;
    int index, status;
    long start, duration;

    /* Skip data tracks while looking for audio. */
    for (;;) {
        index = track;
        if ((int)(unsigned char)(cd_track_start[index][4] & 0x40) != 0x40)
            break;
        ++track;
        if ((short)track >= last)
            return 0;
    }

    stop_cd_driver_playback();
    packet = CD_REQUEST;
    memset((void *)packet, 0, 0x16);
    packet[0] = 0x16;
    packet[1] = 0;
    packet[2] = 0x84;
    packet[0xd] = 0;

    /* Convert the start time from minutes, seconds, and frames to an LBA. */
    start = cd_track_start[index][2] * 4500L + cd_track_start[index][1] * 75L;
    start = hold_frame_count(cd_track_start[index][0] + start) - 150;
    packet[0xf] = (unsigned char)(start >> 8);
    packet[0x10] = (unsigned char)(start >> 16);
    packet[0xe] = (unsigned char)start;
    packet[0x11] = (unsigned char)(start >> 24);

    /* Play from the track start to the disc lead-out. */
    duration = cd_lead_out[2] * 4500L + cd_lead_out[1] * 75L;
    duration = lead_out_seconds(duration, cd_lead_out[0]);
    duration = hold_frame_count(duration + lead_out_frames()) - 150;
    duration = hold_frame_count(duration - start);
    packet[0x13] = (unsigned char)(duration >> 8);
    packet[0x12] = (unsigned char)duration;
    packet[0x14] = (unsigned char)(duration >> 16);
    packet[0x15] = (unsigned char)(duration >> 24);

    memset(&cd_registers, 0, sizeof(cd_registers));
    cd_registers.es = cd_request_segment;
    cd_registers.ebx = cd_driver_offset;
    cd_registers.eax = 0x1510;
    cd_registers.ecx = (long)cd_drive_letter - 'A';
    simulate_real_mode_interrupt(0x2f, &cd_registers);
    status = (unsigned char)(packet[4] & 1);
    if (status) {
        status = 1;
        selected_cd_track = index;
    }
    return status;
}

void resume_cd_driver_playback(void)
{
    unsigned char __far *packet = CD_REQUEST;
    memset((void *)packet, 0, 0x16);
    packet[0] = 0x16;
    packet[1] = 0;
    packet[2] = 0x88;
    memset(&cd_registers, 0, sizeof(cd_registers));
    cd_registers.es = cd_request_segment;
    cd_registers.ebx = cd_driver_offset;
    cd_registers.eax = 0x1510;
    cd_registers.ecx = (long)cd_drive_letter - 'A';
    simulate_real_mode_interrupt(0x2f, &cd_registers);
}

/* Keep the two state assignments in their original Watcom registers. */
extern unsigned paused_flag(unsigned);
#pragma aux paused_flag = parm [edx] value [edx] modify exact [];
extern unsigned resume_flag(unsigned);
#pragma aux resume_flag = parm [edi] value [edi] modify exact [];

void toggle_cd_pause(void)
{
    short track = active_cd_track;
    if (track) {
        stop_cd_driver_playback();
        {
            unsigned paused;
            int idle;
            /* Preserve the original ordering of the state stores and argument setup. */
            format_cd_status((paused = paused_flag(1),
                              idle = 0,
                              active_cd_track = idle,
                              cd_playback_pending = paused,
                              error_buffer),
                             cd_paused_message);
        }
    } else if (cd_playback_pending) {
        unsigned playing = resume_flag(1);
        cd_playback_pending = track;
        active_cd_track = playing;
        resume_cd_driver_playback();
        format_cd_status(error_buffer, cd_resumed_message);
    } else {
        play_cd_track((unsigned char)selected_cd_track);
        cd_playback_pending = track;
        active_cd_track = (short)selected_cd_track;
    }
}

void stop_cd_music(void)
{
    stop_cd_driver_playback();
    format_cd_status(error_buffer, cd_stopped_message);
}

void next_cd_track(void)
{
    if (++selected_cd_track > last_cd_track)
        selected_cd_track = first_cd_track;
    play_cd_track((unsigned char)selected_cd_track);
    cd_playback_pending = 0;
    active_cd_track = (short)selected_cd_track;
}

void previous_cd_track(void)
{
    if (--selected_cd_track < first_cd_track)
        selected_cd_track = last_cd_track;
    play_cd_track((unsigned char)selected_cd_track);
    cd_playback_pending = 0;
    active_cd_track = (short)selected_cd_track;
}

void reset_cd_disc_state(void)
{
    int track;
    request_cd_disk_info(cd_device_handle);
    read_cd_track_info(cd_device_handle);
    for (track = first_cd_track; track <= last_cd_track; ++track)
        read_cd_track_start(cd_device_handle, (unsigned char)track);
    selected_cd_track = first_cd_track;
    cd_playback_pending = active_cd_track = 0;
    format_cd_status(error_buffer, cd_reset_message);
}
