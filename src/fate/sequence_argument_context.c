/* Private sequence context with the original argument and local homes. */
#include "seqctx.h"

/* The pinned Watcom x86 target reads the initialized dword's low short
 * from the same little-endian union storage. */
typedef union {
    int full;
    short low;
} SequenceFrameWord;

typedef struct {
    SequencePosition position;
    volatile SequenceFrameWord spawned;
    volatile SequenceFrameWord sign_y, sign_x;
    volatile SequenceFrameWord sequence;
    volatile SequenceFrameWord debris;
} SequenceFrame;

typedef char CheckSequenceFrameWord[sizeof(SequenceFrameWord) == 4 ? 1 : -1];
typedef char CheckSequenceFrame[sizeof(SequenceFrame) == 32 ? 1 : -1];

void sequence_argument_context(volatile short sprite)
{
    short i, type, sector, speed, spread, start_tile;
    long count;
    SequenceFrame frame;

    if (!(short)(frame.sequence.full = (start_sequence_sprites[sprite].lotag & 0xff00) >> 8))
        return;

    for (i = 1; i <= start_sequence_count; i++)
        if (start_sequence_list[i] == sprite)
            return;

    {
        short sound_sequence = frame.sequence.low;
        if (start_sequence_rows[sound_sequence][52]) {
            short sound = start_sequence_rows[sound_sequence][52 + (sequence_random() & 7)];
            sequence_sound(sound, start_sequence_sprites[sprite].x,
                           start_sequence_sprites[sprite].y, 2);
        }
    }

    count = ++start_sequence_count;
    if (count > 511) {
        format_sequence_error(start_sequence_error_buffer, start_sequence_overflow_text);
        report_sequence_error(start_sequence_error_buffer);
    }
    start_sequence_list[start_sequence_count] = sprite;

    start_tile = start_sequence_rows[frame.sequence.low][0];
    if (start_tile > 0) {
        start_sequence_sprites[sprite].picnum = start_tile;
        if (start_sequence_sprites[sprite].picnum == 807 ||
            start_sequence_sprites[sprite].picnum == 803 ||
            start_sequence_sprites[sprite].picnum == 827 ||
            start_sequence_sprites[sprite].picnum == 910 ||
            start_sequence_sprites[sprite].picnum == 771 ||
            start_sequence_sprites[sprite].picnum == 866) {
            start_sequence_sprites[sprite].shade = -64;
            if (start_sequence_sprites[sprite].owner == 1) {
                start_sequence_sprites[sprite].xrepeat *= 2;
                start_sequence_sprites[sprite].yrepeat *= 2;
            }
            if (start_sequence_sprites[sprite].extra & 0x2000) {
                start_sequence_sprites[sprite].cstat &= ~128;
                start_sequence_sprites[sprite].z =
                    start_sequence_sectors[start_sequence_sprites[sprite].sectnum].floorz;
            }
        } else if (start_sequence_sprites[sprite].cstat & 128) {
            start_sequence_sprites[sprite].cstat &= ~128;
            start_sequence_sprites[sprite].z =
                start_sequence_sectors[start_sequence_sprites[sprite].sectnum].floorz;
        }
    }

    for (frame.debris.full = 4; frame.debris.low <= 51; frame.debris.full += 4) {
        type = start_sequence_rows[frame.sequence.low][frame.debris.low];
        if (!type)
            return;
        frame.sign_x.full = (sequence_random() & 1) ? -1 : 1;
        frame.sign_y.full = (sequence_random() & 1) ? -1 : 1;
        frame.position.x = start_sequence_sprites[sprite].x;
        frame.position.y = start_sequence_sprites[sprite].y;
        frame.position.z = start_sequence_sprites[sprite].z;
        sector = start_sequence_sprites[sprite].sectnum;
        frame.spawned.full = sequence_spawn(type, &frame.position, sector);
        speed = start_sequence_rows[frame.sequence.low][frame.debris.low + 2];
        if (!speed) {
            long height = 0;
            if (start_sequence_sprites[frame.spawned.low].cstat & 128) {
                height = start_sequence_tile_heights[start_sequence_sprites[frame.spawned.low].picnum]
                         * start_sequence_sprites[frame.spawned.low].yrepeat * 2;
            }
            start_sequence_sprites[frame.spawned.low].z =
                (long)((unsigned long)start_sequence_sectors[sector].floorz - height);
        } else {
            spread = start_sequence_rows[frame.sequence.low][frame.debris.low + 1];
            frame.position.x = DEBRIS_OFFSET(sequence_random(), frame.sign_x.low, spread);
            frame.position.y = DEBRIS_OFFSET(sequence_random(), frame.sign_y.low, spread);
            frame.position.z = 0;
            sequence_move(frame.spawned.low, frame.position.x, frame.position.y, frame.position.z, 1024, 1024, 0);
            start_sequence_sprites[frame.spawned.low].xvel = (short)((sequence_random() & 255) * frame.sign_x.full * speed);
            start_sequence_sprites[frame.spawned.low].yvel = (short)((sequence_random() & 255) * frame.sign_y.full * speed);
            start_sequence_sprites[frame.spawned.low].zvel = (short)(-(sequence_random() & 511) * speed);
            if (start_sequence_rows[frame.sequence.low][frame.debris.low + 3] == 1)
                start_sequence_sprites[frame.spawned.low].extra |= 32768U;
            sequence_append_movement(frame.spawned.low);
        }
    }
}
