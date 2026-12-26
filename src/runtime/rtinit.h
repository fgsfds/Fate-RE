void runtime_init_thunk(void);
#pragma aux runtime_init_thunk "__init_387_emulator";
void runtime_fini_thunk(void);
#pragma aux runtime_fini_thunk "__fini_387_emulator";
