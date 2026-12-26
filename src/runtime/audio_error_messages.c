/* Translate the HMI status code to its resident message. */
#include "hmidrv.h"

void audio_detection_lookup_start(void);
#pragma aux audio_detection_lookup_start modify exact [eax gs];
void audio_detection_lookup_start(void)
{
}

const char *lookup_audio_detector_value(unsigned);
#pragma aux lookup_audio_detector_value parm [eax] modify exact [eax gs];
const char *lookup_audio_detector_value(unsigned index)
{
    return audio_errors[index];
}

void audio_detection_lookup_end(void);
#pragma aux audio_detection_lookup_end modify exact [eax gs];
void audio_detection_lookup_end(void)
{
}
