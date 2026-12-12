/* Set the reaction window and read the tile. The private frame models
   the caller's signed actor slot at ESP. Place only the load through the
   tile read, preserving the scaled index for the following dispatch. */
extern unsigned char actor_engaged[], actor_visibility_timer[];
extern short mode_five_tile[];
extern int keep_index(int);
extern int scaled_index(int);
extern int store_index(int);

#ifdef INDEX_EDX
#pragma aux response_abi parm [edx] modify exact [eax ebx ecx edx]
#pragma aux keep_index = parm [eax] value [eax] modify exact [];
#pragma aux scaled_index = parm [edx] value [edx] modify exact [edx];
#elif defined(INDEX_ESI)
#pragma aux response_abi parm [esi] modify exact [eax ebx ecx esi]
#pragma aux keep_index = parm [eax] value [eax] modify exact [];
#pragma aux scaled_index = parm [esi] value [esi] modify exact [esi];
#elif defined(SAVE_EDX)
#pragma aux response_abi parm [eax] modify exact [eax ebx ecx edx]
#pragma aux keep_index = parm [edx] value [edx] modify exact [];
#pragma aux scaled_index = parm [eax] value [eax] modify exact [eax];
#else
#pragma aux response_abi parm [eax] modify exact [eax ebx ecx esi]
#pragma aux keep_index = parm [ebx] value [ebx] modify exact [];
#pragma aux scaled_index = parm [eax] value [eax] modify exact [eax];
#endif

#ifdef TIMER_REGISTER
/* End the previous lifetime of the byte register at the first store. */
extern unsigned char saved_timer(unsigned char);
#ifdef INDEX_EDX
#pragma aux store_index = parm [edx] value [edx] modify exact [edx bh];
#pragma aux saved_timer = parm [bh] value [bh] modify exact [];
#elif defined(INDEX_ESI)
#pragma aux store_index = parm [esi] value [esi] modify exact [esi bh];
#pragma aux saved_timer = parm [bh] value [bh] modify exact [];
#else
#pragma aux store_index = parm [eax] value [eax] modify exact [eax ch];
#pragma aux saved_timer = parm [ch] value [ch] modify exact [];
#endif
#elif defined(BOTH_REGISTERS)
extern unsigned char saved_active(unsigned char);
#pragma aux saved_active = parm [ch] value [ch] modify exact [];
extern unsigned char saved_timer(unsigned char);
#ifdef INDEX_ESI
#pragma aux saved_timer = parm [al] value [al] modify exact [];
#else
#pragma aux saved_timer = parm [bl] value [bl] modify exact [];
#endif
#endif

#ifdef BOTH_REGISTERS
#pragma aux (response_abi) start_response "response_bytes_"
#elif defined(TIMER_REGISTER)
#pragma aux (response_abi) start_response "response_timer_"
#else
#pragma aux (response_abi) start_response "response_direct_"
#endif
short start_response(int slot)
{
    volatile short stacked = (short)slot;
    int actor = scaled_index(stacked);
    int saved;
#ifdef BOTH_REGISTERS
    unsigned char active = saved_active(1);
    unsigned char timer = saved_timer(30);
    actor_engaged[actor] = active;
    actor_visibility_timer[actor] = timer;
    saved = keep_index(actor);
#elif defined(TIMER_REGISTER)
    unsigned char timer;
    actor_engaged[actor] = 1;
    actor = store_index(actor);
    timer = saved_timer(30);
    saved = keep_index(actor);
    actor_visibility_timer[actor] = timer;
#else
    actor_engaged[actor] = 1;
    actor_visibility_timer[actor] = 30;
    actor = scaled_index(actor);
    saved = keep_index(actor);
#endif
    /* The selected tile is in a nine-word record. */
    actor = scaled_index((unsigned)actor << 3);
    return mode_five_tile[scaled_index(actor + saved)];
}
