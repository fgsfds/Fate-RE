#include "sndslot.h"
#include "dosio.h"

typedef struct {
    volatile unsigned archive_index_bytes;
    volatile long x;
} PlaybackScratch;

extern unsigned long audio_flag_a, audio_flag_b;
extern char error_buffer[];
extern const char invalid_sound_number[];
extern volatile int cache_scan_index, playback_slot;
extern long sample_bytes_read;

extern int sound_error_format(char *, const char *, ...);
#pragma aux sound_error_format "sprintf_" parm caller [] modify exact [eax];
extern void clear_playback_descriptor(void *, int, unsigned);
#pragma aux clear_playback_descriptor "memset_" parm [eax] [edx] [ebx] modify exact [edx];

extern long queue_audio_sample(unsigned, const PlaybackDescriptor *);
#pragma aux queue_audio_sample parm [eax] [edx] modify exact [eax edx gs];
extern int echo_eax(int);
#pragma aux echo_eax = "" parm nomemory [eax] value [eax] modify exact nomemory [];
extern SoundSlot *slot_eax(SoundSlot *);
#pragma aux slot_eax = "" parm nomemory [eax] value [eax] modify exact nomemory [];

extern int selected_ebx(int);
#pragma aux selected_ebx = "" parm nomemory [ebx] value [ebx] modify exact nomemory [];
extern int value_edx(int);
#pragma aux value_edx = "" parm nomemory [edx] value [edx] modify exact nomemory [];
extern SoundIndexEntry *entry_edx(SoundIndexEntry *);
#pragma aux entry_edx = "" parm nomemory [edx] value [edx] modify exact nomemory [];

/* The spilled archive index is a byte displacement. */
#define ARCHIVE_ENTRY(offset) \
    (*(SoundIndexEntry **)((unsigned char *)sound_index_entries + (offset)))
#define CACHED_SAMPLE(offset) \
    ((SoundPlaybackCache *)((unsigned char *)sound_playback + (offset)))
#define SELECTED_SLOT() slot_eax(sound_slots[echo_eax(playback_slot)])

int play_sound(int, long, long, long);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx gs];
int play_sound(int sound, long x, long incoming_y, long flags)
{
    PlaybackScratch scratch;
    PlaybackDescriptor *descriptor;
    unsigned char *sample;
    SoundIndexEntry *entry;
    SoundSlot *slot;
    int index;
    int result;
    long initial_x, y;
    unsigned first_offset;

    /* X stays in the stack frame while the incoming Y moves from EBX to EBP. */
    scratch.x = x;
    y = incoming_y;
    if (!audio_enabled) {
    failed:
        return -1;
    }
    if (!audio_flag_a || !audio_flag_b)
        goto failed;
    /* The original comparison is signed and has no lower bound. */
    if (sound > 163) {
        sound_error_format(error_buffer, invalid_sound_number);
        return -1;
    }

    playback_slot = echo_eax(0);
    do {
        slot = SELECTED_SLOT();
        if (slot->handle == -1) {
            descriptor = &playback_descriptors[playback_slot];
            clear_playback_descriptor(descriptor, 0, sizeof(*descriptor));
            break;
        }
        if ((flags & 4) && sound == slot->sound_id)
            goto failed;
        index = echo_eax(playback_slot + 1);
        playback_slot = index;
    } while (index < 16);

    index = selected_ebx(playback_slot);
    if (index == 16)
        goto failed;
    /* A previously occupied slot can reuse a cached copy from any slot. */
    if (sound_playback[index].sound_id != -1) {
        cache_scan_index = selected_ebx(0);
        do {
            unsigned offset = echo_eax(cache_scan_index * sizeof(*sound_playback));
            if (sound == CACHED_SAMPLE(offset)->sound_id) {
                sample = CACHED_SAMPLE(offset)->data;
                goto describe;
            }
            index = selected_ebx(cache_scan_index + 1);
            cache_scan_index = index;
        } while (index < 16);
    }
    if (playback_slot == 16)
        goto failed;

    first_offset = (unsigned)sound * sizeof(*sound_index_entries);
    scratch.archive_index_bytes = first_offset;
    entry = ARCHIVE_ENTRY(first_offset);
    lseek(sound_archive_handle, entry->offset, 0);
    entry = ARCHIVE_ENTRY(scratch.archive_index_bytes);
    result = read(sound_archive_handle, sound_playback[playback_slot].data, entry->length);
    entry = entry_edx(ARCHIVE_ENTRY(scratch.archive_index_bytes));
    sample_bytes_read = result;
    if ((unsigned)result != entry->length)
        goto failed;
    index = playback_slot;
    sound_playback[index].sound_id = sound;
    sample = sound_playback[index].data;

describe:
    descriptor->sample = sample;
    descriptor->length = sound_index_entries[sound]->length;
    descriptor->status = 0;
    descriptor->slot = playback_slot;
    descriptor->loop_count = 0;
    descriptor->rate = 11025;
    descriptor->sample_bits = 8;
    descriptor->channels = 1;
    initial_x = echo_eax(scratch.x);
    descriptor->pitch = 32768;
    if (!initial_x && !y) {
        descriptor->pan = 32768;
        descriptor->volume = 0x7fff7fffL;
    } else {
        descriptor->pan = audio_pan(scratch.x, y);
        if (flags & 4)
            descriptor->volume = 0x6fff6fffL;
        else
            descriptor->volume = audio_volume(scratch.x, y);
    }

    descriptor->on_done = (SampleCallback)sound_sample_done;
    descriptor->on_start = sound_callback_return;
    descriptor->on_loop = sound_callback_return;
    if (flags & 1) {
        long sprite = value_edx(echo_eax(echo_eax(flags) >> 16));
        SELECTED_SLOT()->sprite = (short)sprite;
        descriptor->loop_count = -1;
    }
    if ((flags & 8) || (flags & 16)) {
        descriptor->loop_count = -1;
        descriptor->volume = 0;
    }

    SELECTED_SLOT()->sound_id = sound;
    SELECTED_SLOT()->flags = flags;
    slot = SELECTED_SLOT();
    slot->x = value_edx(scratch.x);
    SELECTED_SLOT()->y = y;

    result = queue_audio_sample((unsigned)audio_driver, descriptor);
    SELECTED_SLOT()->handle = result;
    result = value_edx(SELECTED_SLOT()->handle);
    if (result == -1) {
        SELECTED_SLOT()->sprite = 0;
        SELECTED_SLOT()->flags = 0;
        return echo_eax(result);
    }
    return echo_eax(playback_slot);
}

#undef SELECTED_SLOT
#undef CACHED_SAMPLE
#undef ARCHIVE_ENTRY
