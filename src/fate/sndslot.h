#ifndef FATE_SOUND_SLOT_H
#define FATE_SOUND_SLOT_H

typedef struct {
    int handle;
    int sound_id;
    unsigned char *cache;
    unsigned char cache_lock;
    unsigned char reserved;
    short sprite;
    long x, y;
    long flags;
} SoundSlot;

typedef struct {
    unsigned metadata;
    unsigned offset;
    unsigned length;
} SoundIndexEntry;

typedef struct {
    unsigned char *data;
    int sound_id;
} SoundPlaybackCache;

typedef void (*SampleCallback)(void);
typedef struct {
    unsigned char *sample;
    unsigned char format_header[8];
    unsigned long length, status;
    unsigned char client_header[8];
    int slot;
    unsigned char client_data[12];
    long volume, loop_count;
    unsigned long rate, sample_bits, channels, pitch, pan;
    unsigned char callback_fields[0x14];
    SampleCallback on_start, on_done, on_loop;
    unsigned char tail[0x88];
} PlaybackDescriptor;

typedef char SoundSlotSize[sizeof(SoundSlot) == 28 ? 1 : -1];
typedef char SoundEntrySize[sizeof(SoundIndexEntry) == 12 ? 1 : -1];
typedef char SoundCacheSize[sizeof(SoundPlaybackCache) == 8 ? 1 : -1];
typedef char PlaybackSize[sizeof(PlaybackDescriptor) == 240 ? 1 : -1];

extern volatile unsigned char audio_enabled;
extern int audio_driver, sound_archive_handle;
extern volatile int audio_timer_handle;
extern SoundSlot *sound_slots[];
extern SoundPlaybackCache sound_playback[];
extern SoundIndexEntry *sound_index_entries[];
extern PlaybackDescriptor playback_descriptors[16];

#endif
