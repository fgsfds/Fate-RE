/* Whole-routine research candidate for FATE CODE 0x13860. */
typedef unsigned long U32;

/* Each field has a typed view rooted at its first record.  All views
 * preserve the 44-byte sprite / 32-byte wall strides of the original data.
 */
#pragma pack(push, 1)
typedef struct { long coordinates[3]; unsigned char rest[32]; } SpritePosition;
typedef struct { long value; unsigned char rest[40]; } SpriteLong;
typedef struct { short value; unsigned char rest[42]; } SpriteShort;
typedef struct { unsigned short value; unsigned char rest[42]; } SpriteBits;
typedef struct { unsigned char value; unsigned char rest[43]; } SpriteByte;
typedef struct { long value; unsigned char rest[28]; } WallLong;
typedef struct { short value; unsigned char rest[30]; } WallShort;
#pragma pack(pop)

typedef char check_sprite_stride[
    sizeof(SpritePosition) == 44 && sizeof(SpriteLong) == 44 &&
    sizeof(SpriteShort) == 44 && sizeof(SpriteBits) == 44 &&
    sizeof(SpriteByte) == 44 ? 1 : -1
];
typedef char check_wall_stride[sizeof(WallLong) == 32 && sizeof(WallShort) == 32 ? 1 : -1];

extern SpritePosition moving_sprite_position[4096];
extern SpriteLong moving_sprite_x[4096], moving_sprite_y[4096], moving_sprite_z[4096];
extern SpriteShort moving_sprite_tile[4096], moving_sprite_sector[4096];
extern SpriteShort moving_sprite_xvel[4096], moving_sprite_yvel[4096], moving_sprite_zvel[4096];
extern SpriteShort moving_sprite_lotag[4096];
extern SpriteBits moving_sprite_cstat[4096], moving_sprite_hitag[4096], moving_sprite_extra[4096];
extern SpriteByte moving_sprite_clip_distance[4096], moving_sprite_yrepeat[4096], moving_sprite_extra_high[4096];
extern WallLong moving_wall_x[8192], moving_wall_y[8192];
extern WallShort moving_wall_point2[8192];

#define SPRITE(index, field) (moving_sprite_##field[(index)].value)
#define WALL(index, field) (moving_wall_##field[(index)].value)
extern volatile short moving_sprite_count;
extern short moving_sprites[1024];
extern short tile_height[4096], sine_table[2048];
extern long ticks_per_step;

extern int clipmove(long *, long *, long *, short *,
                               long, long, long, long, long, unsigned long);
#pragma aux clipmove parm routine [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern int getangle(long, long);
#pragma aux getangle parm [eax] [edx] value [eax] modify exact [eax edx];
extern int change_sprite_sector(short, short);
#pragma aux change_sprite_sector parm [eax] [edx] modify exact [eax ebx ecx edx];
extern void get_z_range(long, long, long, short,
                        long *, long *, long *, long *,
                        long, unsigned long);
#pragma aux get_z_range parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern int random_value(void);
#pragma aux random_value parm [] value [eax] modify exact [eax];
extern int absolute_int(int);
#pragma aux absolute_int parm [eax] value [eax] modify exact [eax];
extern void remove_sprite(long);
#pragma aux remove_sprite parm [eax] modify exact [eax];
extern void start_sequence(short);
#pragma aux start_sequence parm [eax] modify exact [eax];
extern void append_sprite_event(short, unsigned short);
#pragma aux append_sprite_event parm [eax] [edx] modify exact [eax edx];
extern void apply_sprite_blast(long);
#pragma aux apply_sprite_blast parm [eax] modify exact [eax];

#define WRAP_ADD(a, b) ((long)((U32)(a) + (U32)(b)))
#define WRAP_SUB(a, b) ((long)((U32)(a) - (U32)(b)))
#define WRAP_MUL(a, b) ((long)((U32)(a) * (U32)(b)))
#define IMPACT_TILE(tile) ((tile) == 0x23e || (tile) == 0x262 || (tile) == 0x353)

void update_moving_sprite_physics(void);
#pragma aux update_moving_sprite_physics modify exact [eax];

void update_moving_sprite_physics(void)
{
    int position;

    for (position = 1; (short)position <= moving_sprite_count; ++position) {
        short index = moving_sprites[(short)position];
        long ceiling_z, floor_z, height_offset, tick;
        long *coordinates;
        long ceiling_hit = 0, floor_hit = 0;
        unsigned long collision = 0;
        short sector;
        long tile;

        if (SPRITE(index, cstat) & 0x80)
            height_offset = (long)tile_height[SPRITE(index, tile)] * SPRITE(index, yrepeat) * 2;
        else
            height_offset = 0;

        tick = ticks_per_step;
        SPRITE(index, z) = WRAP_ADD(SPRITE(index, z), WRAP_MUL(SPRITE(index, zvel), tick));
        SPRITE(index, zvel) = (short)((unsigned short)SPRITE(index, zvel) + (U32)tick * 100);
        sector = SPRITE(index, sector);
        coordinates = moving_sprite_position[index].coordinates;
        collision = (unsigned short)clipmove(coordinates, coordinates + 1, coordinates + 2, &sector,
                             WRAP_MUL((U32)SPRITE(index, xvel) << 9, tick),
                             WRAP_MUL((U32)SPRITE(index, yvel) << 9, tick),
                             SPRITE(index, clip_distance) * 2, height_offset, height_offset, 0);

        if (collision) {
            long vx = SPRITE(index, xvel);
            long vy = SPRITE(index, yvel);
            if (WRAP_ADD(WRAP_MUL(vx, vx), WRAP_MUL(vy, vy)) >= 512) {
                unsigned int wall = (unsigned int)collision & 4095;
                short next = WALL(wall, point2);
                unsigned long angle = (U32)getangle(WRAP_SUB(WALL(next, x), WALL(wall, x)),
                                                   WRAP_SUB(WALL(next, y), WALL(wall, y))) + 512;
                long sin2 = ((long)sine_table[angle & 2047] *
                             sine_table[(angle + 512) & 2047]) >> 13;
                long cos2 = sine_table[(angle * 2 + 512) & 2047];
                vx = SPRITE(index, xvel);
                vy = SPRITE(index, yvel);

                /* The output words need bits 16..31 of each full product sum. */
                SPRITE(index, xvel) = (short)((0UL - (U32)vx * cos2 - (U32)vy * sin2) >> 16);
                SPRITE(index, yvel) = (short)(((U32)vy * cos2 - (U32)vx * sin2) >> 16);
            }
        }

        if (sector >= 0 && sector != SPRITE(index, sector))
            change_sprite_sector(index, sector);

        if (SPRITE(index, zvel) >= 0) {
            unsigned short cstat = SPRITE(index, cstat);
            SPRITE(index, cstat) = cstat & 0xfffeU;
            get_z_range(SPRITE(index, x), SPRITE(index, y), SPRITE(index, z), SPRITE(index, sector),
                        &ceiling_z, &ceiling_hit, &floor_z, &floor_hit,
                        SPRITE(index, clip_distance) * 2, 0);
            SPRITE(index, cstat) = cstat;

            if (WRAP_MUL(SPRITE(index, zvel), ticks_per_step) >
                WRAP_SUB(WRAP_SUB(floor_z, height_offset), SPRITE(index, z))) {
                if (!collision)
                    collision = floor_hit;
                tile = SPRITE(index, tile);
                if (!IMPACT_TILE(tile)) {
                    if ((U32)floor_hit >= 0xc000UL) {
                        unsigned long angle = random_value() & 2047;
                        SPRITE(index, xvel) = (short)(sine_table[(angle + 512) & 2047] >> 4);
                        SPRITE(index, zvel) = -300;
                        SPRITE(index, yvel) = (short)(sine_table[angle] >> 4);
                        SPRITE(index, z) = WRAP_SUB(floor_z, height_offset);
                    } else {
                        SPRITE(index, zvel) = (short)(-(SPRITE(index, zvel) >> 1));
                        SPRITE(index, z) = WRAP_SUB(floor_z, height_offset);
                        if ((SPRITE(index, lotag) & 0xff00U) ||
                            absolute_int(SPRITE(index, zvel)) <= WRAP_MUL(ticks_per_step, 65)) {
                            if (SPRITE(index, extra) & 0x8000U) {
                                remove_sprite(index);
                            } else {
                                short last_position, tail;
                                SPRITE(index, xvel) = 0;
                                SPRITE(index, yvel) = 0;
                                SPRITE(index, z) = WRAP_SUB(floor_z, height_offset);
                                SPRITE(index, zvel) = 0;
                                SPRITE(index, extra_high) &= 0xbf;
                                last_position = moving_sprite_count;
                                tail = moving_sprites[moving_sprite_count];
                                moving_sprite_count = (short)(last_position - 1);
                                moving_sprites[(short)position] = tail;
                                start_sequence(index);
                            }
                        }
                    }
                }
            }
        }

        if (collision) {
            if (SPRITE(index, hitag) & 0x200)
                append_sprite_event(index, (unsigned short)collision);
            tile = SPRITE(index, tile);
            if (IMPACT_TILE(tile)) {
                short last_position, tail;
                if (collision < 0x8000UL)
                    SPRITE(index, extra_high) |= 0x20;
                start_sequence(index);
                apply_sprite_blast(index);
                last_position = moving_sprite_count;
                tail = moving_sprites[moving_sprite_count];
                moving_sprite_count = (short)(last_position - 1);
                moving_sprites[(short)position] = tail;
                SPRITE(index, extra_high) &= 0xbf;
            }
        }
    }
}
