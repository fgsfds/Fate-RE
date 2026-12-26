#ifndef FATE_HMISAMP_H
#define FATE_HMISAMP_H

#include "hmidrv.h"

typedef struct AudioSample {
    long source, cursor;
    char reserved08[0x1c - 8];
    long identifier;
    char reserved20;
    unsigned char flags;
    char reserved22[6];
    long handle;
    long field_2c, field_30, field_34;
    char reserved38[12];
    long field_44, field_48;
    char reserved4c[12];
    long field_58;
    char reserved5c[0xec - 0x5c];
    struct AudioSample *next;
} AudioSample;

typedef struct AudioDriver {
    char reserved[0x14];
    unsigned sample_count;
    char reserved18[4];
    long field_1c;
    char reserved20[0x30 - 0x20];
    AudioSample *queue;
    char reserved34[0x54 - 0x34];
    long field_54;
    AudioSample *samples;
} AudioDriver;

enum { SAMPLE_ACTIVE = 0x80, SAMPLE_STOP_PENDING = 0x40, INVALID_SAMPLE = 10 };

#endif
