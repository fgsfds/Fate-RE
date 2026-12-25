#include "seqctx.h"

/* The pinned Watcom x86 target reads the initialized dword's low short
 * from the same little-endian union storage. */
typedef union {
    int full;
    short low;
} SequenceFrameWord;

typedef struct {
    SequencePosition position;
    SequenceFrameWord spawned;
    SequenceFrameWord sign_y, sign_x;
    SequenceFrameWord sequence;
    volatile SequenceFrameWord debris;
} SequenceFrame;

typedef char CheckSequenceFrameWord[sizeof(SequenceFrameWord) == 4 ? 1 : -1];
typedef char CheckSequenceFrame[sizeof(SequenceFrame) == 32 ? 1 : -1];

/* Empty Watcom register bindings emit no instructions. Keep the spread
 * in CX through the second roll. Reserve EBX for the sprite
 * reload after each scan index has been promoted. */
extern int in_eax(int);
#pragma aux in_eax = "" parm nomemory [eax] value [eax] modify exact [];
extern int in_ecx(int);
#pragma aux in_ecx = "" parm nomemory [ecx] value [ecx] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = "" parm nomemory [edx] value [edx] modify exact [];
extern int y_roll(int, short);
#pragma aux y_roll = "" parm nomemory [eax] [cx] value [eax] modify exact [];
extern int in_ebx(int);
#pragma aux in_ebx = "" parm nomemory [ebx] value [ebx] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = "" parm nomemory [dx] value [dx] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = "" parm nomemory [ax] value [ax] modify exact [];
extern short in_si(short);
#pragma aux in_si = "" parm nomemory [si] value [si] modify exact [];
extern short in_di(short);
#pragma aux in_di = "" parm nomemory [di] value [di] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = "" parm nomemory [dl] value [dl] modify exact [];
extern unsigned char in_dh(unsigned char);
#pragma aux in_dh = "" parm nomemory [dh] value [dh] modify exact [];

extern int scan_slot(int);
#pragma aux scan_slot = "" parm nomemory [edx] value [edx] modify exact [ebx];

/* A row contains a four-word header, twelve four-word debris descriptors
 * and eight sounds. The compiler shares each descriptor's byte offset. */
enum { FIRST_DEBRIS = 4, DEBRIS_WORDS = 4, FIRST_SOUND = 52 };
#define DEBRIS_WORD(n) \
    (*(short *)((char *)&start_sequence_rows + offset + (n) * sizeof(short)))
#define PIECE \
    (*(StartSequenceSprite *)((char *)&start_sequence_sprites + index))
#define FLAGS_LOW(sprite) (*(unsigned char *)&(sprite).cstat)

/* Both builds compile this complete function. The 386 speed build has
 * a different frame but keeps X at ESP+12 and the signed slot in EBP
 * at the two movement loads. The 486 build supplies everything else. */
#ifdef SEQUENCE_MOVE_LAYOUT
#define start_sequence sequence_move_layout
#endif

void start_sequence(short sprite)
{
    short i, type, sector, speed, spread, start_tile;
    long count;
    short spawned;
    int number, j, offset, index;
    long raw_slot;
    SequenceFrame frame;

    number = (start_sequence_sprites[sprite].lotag & 0xff00) >> 8;
    frame.sequence.full = number;
    if (!(short)number)
        return;

    for (i = in_ax(1); i <= *(volatile short *)&start_sequence_count; i++)
        if (sprite == start_sequence_list[scan_slot(i)])
            return;

    {
        int sound_sequence = in_edx(frame.sequence.low);
        if (start_sequence_rows[sound_sequence][FIRST_SOUND]) {
            short sound = start_sequence_rows[sound_sequence][FIRST_SOUND + (sequence_random() & 7)];
            sequence_sound(sound, start_sequence_sprites[sprite].x,
                           start_sequence_sprites[sprite].y, 2);
        }
    }

    i = in_si(start_sequence_count + 1);
    count = in_eax(i);
    start_sequence_count = i;
    if (count > 511) {
        format_sequence_error(start_sequence_error_buffer, start_sequence_overflow_text);
        report_sequence_error(start_sequence_error_buffer);
    }
    /* A returning error handler can change the count. */
    start_sequence_list[start_sequence_count] = sprite;

    start_tile = in_dx(start_sequence_rows[frame.sequence.low][0]);
    if (start_tile > 0) {
        start_sequence_sprites[sprite].picnum = start_tile;
        number = in_edx(start_tile);
        if (number == 807 || number == 803 || number == 827 ||
            number == 910 || number == 771 || number == 866)
            goto special_tile;
        if (!in_edx((short)(start_sequence_sprites[sprite].cstat & 128)))
            goto debris;
        (*(volatile unsigned char *)&start_sequence_sprites[sprite].cstat) &= 127;

        start_sequence_sprites[sprite].z =
            start_sequence_sectors[start_sequence_sprites[sprite].sectnum].floorz;
        goto debris;

special_tile:
        start_sequence_sprites[sprite].shade = -64;
        if (in_edx(start_sequence_sprites[sprite].owner) == 1) {
            start_sequence_sprites[sprite].xrepeat = in_dl(start_sequence_sprites[sprite].xrepeat) * 2;
            start_sequence_sprites[sprite].yrepeat = in_dl(start_sequence_sprites[sprite].yrepeat) * 2;
        }
        if (!in_edx((short)(in_dx(start_sequence_sprites[sprite].extra) & 0x2000)))
            goto debris;
        FLAGS_LOW(start_sequence_sprites[sprite]) = in_dh(FLAGS_LOW(start_sequence_sprites[sprite]) & 127);
        start_sequence_sprites[sprite].z =
            start_sequence_sectors[start_sequence_sprites[sprite].sectnum].floorz;
    }

debris:
    for (frame.debris.full = FIRST_DEBRIS;
         (j = in_edx(frame.debris.low)) <= FIRST_SOUND - 1;
         frame.debris.full += DEBRIS_WORDS) {
        type = start_sequence_rows[frame.sequence.low][j];
        if (!type)
            return;
        if (!(sequence_random() & 1))
            frame.sign_x.full = 1;
        else
            frame.sign_x.full = -1;
        if (!(sequence_random() & 1))
            frame.sign_y.full = 1;
        else
            frame.sign_y.full = -1;
        frame.position.x = start_sequence_sprites[sprite].x;
        frame.position.y = start_sequence_sprites[sprite].y;
        frame.position.z = start_sequence_sprites[sprite].z;
        sector = start_sequence_sprites[sprite].sectnum;
        raw_slot = sequence_spawn(in_si(type), &frame.position, sector);
        frame.spawned.full = raw_slot;
        spawned = (short)raw_slot;

        index = in_ebx(frame.sequence.low);
        offset = frame.debris.low * sizeof(short) + index * sizeof(start_sequence_rows[0]);
        speed = in_di(DEBRIS_WORD(2));
        if (!speed) {
            long height;
            if (in_edx((short)(in_dx(start_sequence_sprites[spawned].cstat) & 128))) {
                height = start_sequence_tile_heights[in_edx(start_sequence_sprites[spawned].picnum)]
                       * in_ebx(*(volatile unsigned char *)&start_sequence_sprites[spawned].yrepeat) * 2;
            } else {
                height = 0;
            }
            start_sequence_sprites[frame.spawned.low].z =
                (long)((unsigned long)start_sequence_sectors[sector].floorz - height);
        } else {
            int sign_x, sign_y, dir_y;
            short vx;

            sign_x = in_ebx(frame.sign_x.low);
            spread = DEBRIS_WORD(1);
            frame.position.x = DEBRIS_OFFSET(sequence_random(), sign_x, spread);
            sign_y = frame.sign_y.low;
            frame.position.y = in_ebx((long)((unsigned long)(spread *
                in_eax((y_roll(sequence_random(), spread) & 32767) * sign_y)) << 6));
            frame.position.z = in_ebx(0);
            sequence_move(spawned, frame.position.x, frame.position.y,
                          0, 1024, 1024, 0);

            index = (int)spawned * sizeof(StartSequenceSprite);
            vx = (short)((sequence_random() & 255) * in_ecx(frame.sign_x.full) * speed);
            dir_y = frame.sign_y.full;
            PIECE.xvel = in_ax(vx);
            PIECE.yvel = (short)(dir_y * (sequence_random() & 255) * speed);
            PIECE.zvel = (short)(speed * ((sequence_random() & 511) * -1));
            if (in_eax(DEBRIS_WORD(3)) == 1)
                PIECE.extra = in_ax((short)(in_ax(PIECE.extra) | 32768U));
            sequence_append_movement(frame.spawned.low);
        }
    }
}
