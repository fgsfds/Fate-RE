/* Read and update active sample properties. */
#include "hmisamp.h"

#define SAMPLE_GETTER(name, field, require_active) \
    long name(unsigned slot, unsigned index) \
    { \
        AudioDriver *driver = audio_system.drivers[slot]; \
        AudioSample *sample; \
        if (driver == 0) \
            return INVALID_SAMPLE; \
        sample = driver->samples + index; \
        if (sample == 0) \
            return INVALID_SAMPLE; \
        if (require_active) { \
            if (sample->flags & SAMPLE_ACTIVE) \
                return sample->field; \
            return INVALID_SAMPLE; \
        } \
        return sample->field; \
    }

#define SAMPLE_SETTER(name, field, delayed_return) \
    long name(unsigned slot, unsigned index, long value) \
    { \
        AudioDriver *driver = audio_system.drivers[slot]; \
        AudioSample *sample; \
        long previous; \
        if (driver == 0) \
            return INVALID_SAMPLE; \
        sample = driver->samples + index; \
        if (sample == 0) \
            return INVALID_SAMPLE; \
        if (sample->flags & SAMPLE_ACTIVE) { \
            previous = sample->field; \
            sample->field = value; \
            if (!delayed_return) \
                return previous; \
        } else { \
            return INVALID_SAMPLE; \
        } \
        return previous; \
    }

#define DRIVER_GETTER(name, field) \
    long name(unsigned slot) \
    { \
        AudioDriver *driver = audio_system.drivers[slot]; \
        if (driver == 0) \
            return INVALID_SAMPLE; \
        return driver->field; \
    }

void audio_noop_62429(void);
#pragma aux audio_noop_62429 modify exact [eax gs];
void audio_noop_62429(void)
{
}

long read_driver_field_1c(unsigned);
#pragma aux read_driver_field_1c parm [eax] modify exact [eax gs];
DRIVER_GETTER(read_driver_field_1c, field_1c)

long set_sample_field_2c(unsigned, unsigned, long);
#pragma aux set_sample_field_2c parm [eax] [edx] [ebx] modify exact [eax ebx edx gs];
SAMPLE_SETTER(set_sample_field_2c, field_2c, 1)

long get_sample_field_2c(unsigned, unsigned);
#pragma aux get_sample_field_2c parm [eax] [edx] modify exact [eax edx gs];
SAMPLE_GETTER(get_sample_field_2c, field_2c, 1)

long get_sample_field_58(unsigned, unsigned);
#pragma aux get_sample_field_58 parm [eax] [edx] modify exact [eax edx gs];
SAMPLE_GETTER(get_sample_field_58, field_58, 1)

long get_sample_field_30(unsigned, unsigned);
#pragma aux get_sample_field_30 parm [eax] [edx] modify exact [eax edx gs];
SAMPLE_GETTER(get_sample_field_30, field_30, 1)

long set_sample_field_44(unsigned, unsigned, long);
#pragma aux set_sample_field_44 parm [eax] [edx] [ebx] modify exact [eax ebx edx gs];
SAMPLE_SETTER(set_sample_field_44, field_44, 0)

long get_sample_field_44(unsigned, unsigned);
#pragma aux get_sample_field_44 parm [eax] [edx] modify exact [eax edx gs];
SAMPLE_GETTER(get_sample_field_44, field_44, 1)

long set_sample_field_34(unsigned, unsigned, long);
#pragma aux set_sample_field_34 parm [eax] [edx] [ebx] modify exact [eax ebx edx gs];
SAMPLE_SETTER(set_sample_field_34, field_34, 0)

long get_sample_field_34(unsigned, unsigned);
#pragma aux get_sample_field_34 parm [eax] [edx] modify exact [eax edx gs];
SAMPLE_GETTER(get_sample_field_34, field_34, 1)

long get_sample_field_48(unsigned, unsigned);
#pragma aux get_sample_field_48 parm [eax] [edx] modify exact [eax edx gs];
SAMPLE_GETTER(get_sample_field_48, field_48, 1)

long get_sample_identifier(unsigned, unsigned);
#pragma aux get_sample_identifier parm [eax] [edx] modify exact [eax edx gs];
SAMPLE_GETTER(get_sample_identifier, identifier, 0)

long find_sample_by_identifier(unsigned, long);
#pragma aux find_sample_by_identifier parm [eax] [edx] modify exact [eax edx gs];
long find_sample_by_identifier(unsigned slot, long identifier)
{
    AudioDriver *driver = audio_system.drivers[slot];
    unsigned index;
    if (driver == 0)
        return INVALID_SAMPLE;
    for (index = 0; index < driver->sample_count; ++index)
        if (driver->samples[index].identifier == identifier)
            return driver->samples[index].handle;
    return -1;
}

long read_driver_field_54(unsigned);
#pragma aux read_driver_field_54 parm [eax] modify exact [eax gs];
DRIVER_GETTER(read_driver_field_54, field_54)

long sample_is_inactive(unsigned, unsigned);
#pragma aux sample_is_inactive parm [eax] [edx] modify exact [eax edx gs];
long sample_is_inactive(unsigned slot, unsigned index)
{
    AudioDriver *driver = audio_system.drivers[slot];
    AudioSample *sample;
    if (driver == 0)
        return INVALID_SAMPLE;
    sample = driver->samples + index;
    if (sample == 0)
        return INVALID_SAMPLE;
    return (sample->flags & SAMPLE_ACTIVE) == 0 ? 1 : 0;
}

void audio_noop_62a82(void);
#pragma aux audio_noop_62a82 modify exact [eax gs];
void audio_noop_62a82(void)
{
}
