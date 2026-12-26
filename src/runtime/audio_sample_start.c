/* Queue and stop driver samples. */
#include "hmisamp.h"

extern void *sample_copy(void *, const void *, unsigned);
#pragma aux sample_copy "memcpy_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];

void audio_noop_6219f(void);
#pragma aux audio_noop_6219f modify exact [eax gs];
void audio_noop_6219f(void)
{
}

long queue_audio_sample(unsigned, const AudioSample *);
#pragma aux queue_audio_sample parm [eax] [edx] modify exact [eax edx gs];
long queue_audio_sample(unsigned slot, const AudioSample *source)
{
    unsigned index;
    AudioSample *tail;
    AudioDriver *driver = audio_system.drivers[slot];

    if (driver == 0)
        return INVALID_SAMPLE;
    for (index = 0; index < driver->sample_count; ++index) {
        if (!(driver->samples[index].flags & SAMPLE_ACTIVE))
            break;
    }
    if (index == driver->sample_count)
        return -1;

    sample_copy(&driver->samples[index], source, sizeof(*source));
    driver->samples[index].cursor = source->source;
    driver->samples[index].handle = index;
    tail = driver->queue;
    if (tail == 0) {
        driver->samples[index].next = 0;
        driver->samples[index].flags |= SAMPLE_ACTIVE;
        driver->queue = &driver->samples[index];
    } else {
        while (tail->next != 0)
            tail = tail->next;
        driver->samples[index].next = 0;
        driver->samples[index].flags |= SAMPLE_ACTIVE;
        tail->next = &driver->samples[index];
    }
    return index;
}

long request_sample_stop(unsigned, unsigned);
#pragma aux request_sample_stop parm [eax] [edx] modify exact [eax edx gs];
long request_sample_stop(unsigned slot, unsigned index)
{
    AudioDriver *driver = audio_system.drivers[slot];
    if (driver == 0)
        return INVALID_SAMPLE;
    if (!(driver->samples[index].flags & SAMPLE_ACTIVE))
        return 0;
    driver->samples[index].flags |= SAMPLE_STOP_PENDING;
    return 0;
}

long request_all_samples_stop(unsigned);
#pragma aux request_all_samples_stop parm [eax] modify exact [eax gs];
long request_all_samples_stop(unsigned slot)
{
    AudioDriver *driver = audio_system.drivers[slot];
    unsigned index;
    if (driver == 0)
        return INVALID_SAMPLE;
    for (index = 0; index < driver->sample_count; ++index)
        driver->samples[index].flags |= SAMPLE_STOP_PENDING;
    return 0;
}

void audio_noop_62414(void);
#pragma aux audio_noop_62414 modify exact [eax gs];
void audio_noop_62414(void)
{
}
