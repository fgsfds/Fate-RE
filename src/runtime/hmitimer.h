#ifndef FATE_HMITIMER_H
#define FATE_HMITIMER_H

#include "timdata.h"
#define TIMER_SLOTS 16

typedef void TimerCallback(void);
#pragma aux TimerCallback modify exact [eax];

typedef union {
    unsigned long value;
    struct { unsigned short fraction, ticks; } words;
} TickAccumulator;

typedef union {
    unsigned long initial;
    unsigned char value;
} TimerContext;

typedef struct {
    TimerFlag flags;
    unsigned long divisor;
    TimerCallback *callbacks[TIMER_SLOTS];
    unsigned long frequencies[TIMER_SLOTS];
    unsigned long increments[TIMER_SLOTS];
    TickAccumulator accumulators[TIMER_SLOTS];
    TimerContext contexts[TIMER_SLOTS];
    unsigned long current_context;
} AudioTimers;

extern AudioTimers audio_timers;
#endif
