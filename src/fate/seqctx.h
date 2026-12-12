#ifndef FATE_SEQUENCE_CONTEXT_H
#define FATE_SEQUENCE_CONTEXT_H

#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} StartSequenceSprite;

typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat, ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    unsigned char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    unsigned char floorpal, floorxpanning, floorypanning, visibility, filler;
    short lotag, hitag, extra;
} SequenceSector;

typedef struct { long x, y, z; } SequencePosition;
#pragma pack()

typedef char CheckSequenceSprite[sizeof(StartSequenceSprite) == 44 ? 1 : -1];
typedef char CheckSequenceSector[sizeof(SequenceSector) == 40 ? 1 : -1];
typedef char CheckSequencePosition[sizeof(SequencePosition) == 12 ? 1 : -1];

extern StartSequenceSprite start_sequence_sprites[];
extern SequenceSector start_sequence_sectors[];
/* The initializer uses named fields for the same 120-byte records. */
extern short start_sequence_rows[][60], start_sequence_count, start_sequence_list[];
extern short start_sequence_tile_heights[];
extern char start_sequence_error_buffer[];
extern const char start_sequence_overflow_text[];

extern int sequence_random(void);
#pragma aux sequence_random parm [] value [eax] modify exact [eax];
extern int sequence_sound(int, long, long, unsigned long);
#pragma aux sequence_sound parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx gs];
extern int format_sequence_error(char *, const char *, ...);
#pragma aux format_sequence_error parm caller [] value [eax] modify exact [eax];
extern void report_sequence_error(const char *);
#pragma aux report_sequence_error parm [eax] modify exact [eax];
/* The caller saves the returned EAX, then uses only its signed low word. */
extern int sequence_spawn(short, const SequencePosition *, short);
#pragma aux sequence_spawn parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern int sequence_move(short, long, long, long, int, int, int);
#pragma aux sequence_move parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void sequence_append_movement(short);
#pragma aux sequence_append_movement parm [eax] modify exact [eax];

/* Watcom's signed conversions preserve the low 16 or 32 bits. */
#define DEBRIS_OFFSET(roll, sign, spread) \
    ((long)((unsigned long)(((roll) & 32767) * (sign) * (spread)) << 6))

#endif
