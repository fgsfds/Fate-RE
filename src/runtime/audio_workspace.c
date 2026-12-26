/* Allocate and lock audio workspace or delegate to caller-provided hooks. */
#include "hmidrv.h"

extern int lock_memory_region(unsigned long, unsigned);
#pragma aux lock_memory_region parm caller [] modify exact [eax];

extern int unlock_memory_region(unsigned long,unsigned);
#pragma aux unlock_memory_region parm caller [] modify exact [eax];

/* In these unoptimized routines, listing GS suppresses Watcom's unused GS save. */

extern void *workspace_malloc(unsigned);
#pragma aux workspace_malloc "malloc_" parm [eax] modify exact [eax];
extern void workspace_free(void *);
#pragma aux workspace_free "free_" parm [eax] modify exact [eax];

void audio_empty_range_stub_661cd(void);
#pragma aux audio_empty_range_stub_661cd modify exact [eax gs];
void audio_empty_range_stub_661cd(void)
{
}

void *allocate_driver_workspace(unsigned);
#pragma aux allocate_driver_workspace parm [eax] modify exact [eax gs];
void *allocate_driver_workspace(unsigned bytes)
{
    void *buffer;
    if (audio_system.allocate)
        return audio_system.allocate(bytes);
    buffer = workspace_malloc(bytes);
    if (buffer != 0) {
        if (lock_memory_region((unsigned long)buffer, bytes))
            return 0;
    }
    return buffer;
}

void release_driver_workspace(void *, unsigned);
#pragma aux release_driver_workspace parm [eax] [edx] modify exact [eax edx gs];
void release_driver_workspace(void *buffer, unsigned bytes)
{
    if (audio_system.allocate) {
        audio_system.release(buffer, bytes);
    } else {
        unlock_memory_region((unsigned long)buffer, bytes);
        workspace_free(buffer);
    }
}

void set_workspace_allocate_hook(allocate_hook_type *);
#pragma aux set_workspace_allocate_hook parm [eax] modify exact [eax gs];
void set_workspace_allocate_hook(allocate_hook_type *hook)
{
    audio_system.allocate = hook;
}

void set_workspace_release_hook(release_hook_type *);
#pragma aux set_workspace_release_hook parm [eax] modify exact [eax gs];
void set_workspace_release_hook(release_hook_type *hook)
{
    audio_system.release = hook;
}

void audio_empty_range_stub_662cc(void);
#pragma aux audio_empty_range_stub_662cc modify exact [eax gs];
void audio_empty_range_stub_662cc(void)
{
}
