/* Establish and release the resident audio backend. */
#include "hmidrv.h"

extern int initialize_audio_backend(void);
#pragma aux initialize_audio_backend modify exact [eax];
extern int shutdown_audio_backend(void);
#pragma aux shutdown_audio_backend modify exact [eax];

extern char *detector_strcpy(char *, const char *);
#pragma aux detector_strcpy "strcpy_" parm [eax] [edx] modify exact [eax edx];

/* In these unoptimized routines, listing GS suppresses Watcom's unused GS save. */

void audio_init_noop(void);
#pragma aux audio_init_noop modify exact [eax gs];
void audio_init_noop(void)
{
}

int audio_system_init(const char *, unsigned);
#pragma aux audio_system_init parm [eax] [edx] modify exact [eax edx gs];
int audio_system_init(const char *path, unsigned unused)
{
    int status = initialize_audio_backend();
    if (status != 0)
        return status;
    audio_system.flags |= 1;
    if (path)
        detector_strcpy(audio_system.directory, path);
    else
        *audio_system.directory = 0;
    return 0;
}

int audio_system_shutdown(void);
#pragma aux audio_system_shutdown modify exact [eax gs];
int audio_system_shutdown(void)
{
    int status = shutdown_audio_backend();
    if (status != 0)
        return 0;
    audio_system.flags &= ~1;
    return 0;
}

void audio_noop_61816(void);
#pragma aux audio_noop_61816 modify exact [eax gs];
void audio_noop_61816(void)
{
}
