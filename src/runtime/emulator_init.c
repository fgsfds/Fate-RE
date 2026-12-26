/* Watcom's priority-one callbacks are tail jumps to the math runtime. */
#include "rtinit.h"

extern void runtime_init(void);
#pragma aux runtime_init "__sys_init_387_emulator" aborts modify exact [eax];
extern void runtime_fini(void);
#pragma aux runtime_fini "__sys_fini_387_emulator" aborts modify exact [eax];

void runtime_init_thunk(void)
{
    runtime_init();
}

void runtime_fini_thunk(void)
{
    runtime_fini();
}
