#ifndef FATE_TIMDATA_H
#define FATE_TIMDATA_H

/* The interrupt routines test all 32 bits. The scheduler updates the low byte. */
typedef union {
    int value;
    unsigned char enabled;
} TimerFlag;

extern TimerFlag pit_programming_enabled, use_dpmi_vector;
#endif
