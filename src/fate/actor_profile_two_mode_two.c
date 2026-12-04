/* Private whole-routine compiler context for FATE address 0x15e07.
 * The final argument supplies the inherited low word at original local
 * ESP+0x20. Its transfer into the defined C local is private setup.
 */
typedef unsigned long Dword;

/* Each external names field zero and advances by the real record stride.
 * Only its typed value member is accessed. The other fields leave that same
 * stride available for each distinct original DATA base.
 */
#pragma pack(push, 1)
typedef struct { long value; unsigned char rest[40]; } SpriteDword;
typedef struct { short value; unsigned char rest[42]; } SpriteWord;
typedef struct { unsigned short value; unsigned char rest[42]; } SpriteBits;
typedef struct { unsigned char value; unsigned char rest[43]; } SpriteByte;
typedef struct { long value; unsigned char rest[36]; } SectorDword;
typedef struct { unsigned short value; unsigned char rest[38]; } SectorBits;
#pragma pack(pop)

typedef char check_sprite_stride[
    sizeof(SpriteDword) == 44 && sizeof(SpriteWord) == 44 &&
    sizeof(SpriteBits) == 44 && sizeof(SpriteByte) == 44 ? 1 : -1
];
typedef char check_sector_stride[
    sizeof(SectorDword) == 40 && sizeof(SectorBits) == 40 ? 1 : -1
];

extern volatile SpriteDword mode_two_sprite_x[], mode_two_sprite_y[], mode_two_sprite_z[];
extern volatile SpriteWord mode_two_sprite_tile[], mode_two_sprite_sector[];
extern volatile SpriteBits mode_two_sprite_cstat[];
extern volatile SpriteByte mode_two_sprite_repeat[], mode_two_sprite_clip_distance[];
extern volatile SectorDword mode_two_sector_floor_z[];
extern volatile SectorBits mode_two_sector_hitag[];
#define SPRITE(slot, field) (mode_two_sprite_##field[(slot)].value)
#define SECTOR(slot, field) (mode_two_sector_##field[(slot)].value)
extern volatile short actor_sprite_index[], actor_sector[], tile_height[];
extern volatile unsigned char actor_kind[], actor_projectile_type[];
extern volatile unsigned char actor_has_fired[], actor_recovery_counter[];
extern volatile long actor_x[], actor_y[], player_x, player_y;
extern volatile short advance_clock;

extern void activate_sprite_at_position(int, long, long, long, int, int);
#pragma aux activate_sprite_at_position parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];
extern int cansee(long, long, long, short, long, long, long, short);
#pragma aux cansee parm routine [eax] [edx] [ebx] [ecx] value [eax] \
    modify exact [eax ebx ecx edx];
extern void get_z_range(long, long, long, short, long *, long *, long *, long *, long, unsigned long);
#pragma aux get_z_range parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];
extern int updatesector(long, long, short *);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int random_value(void);
#pragma aux random_value parm [] value [eax] modify exact [eax];
extern int integer_square_root(long);
#pragma aux integer_square_root parm [eax] value [eax] modify exact [eax];
extern void move_actor(int, long, long, int, long, long);
#pragma aux move_actor parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];

/* Watcom's signed conversions keep the low word/dword. Its signed right
 * shift is arithmetic. Do wraparound arithmetic as unsigned before casting.
 */
#define WRAPPED_ADD(x, y) ((long)((Dword)(x) + (Dword)(y)))
#define WRAPPED_SUB(x, y) ((long)((Dword)(x) - (Dword)(y)))
#define SQUARE(x) ((Dword)(x) * (Dword)(x))
#define SAMPLE_OFFSET(bits) ((short)(((short)((bits) * 2UL) >> 3) & 0xf880U))

void profile_two_mode_two_context(int, int, long, long, long, int, int, int);
#pragma aux profile_two_mode_two_context parm caller [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];

void profile_two_mode_two_context(int actor_word, int target_actor_word,
                                  long target_x, long target_y, long target_z,
                                  int target_sector_word, int base_tile_word,
                                  int inherited_sector_word)
{
    int actor = (short)actor_word;
    short slot = actor_sprite_index[actor];
    unsigned kind = actor_kind[actor];
    int base_tile = (short)base_tile_word;
    int base_idle_tile = base_tile + 25;
    short target_sector = (short)target_sector_word;
    int current_tile;
    int retarget = 0;

    if (kind == 3)
        return;
    if (kind == 4 || kind == 5) {
        long x = SPRITE(slot, x);
        long y;
        short sector;
        SPRITE(slot, tile) = (short)((unsigned)base_tile_word + 59U);
        actor_x[actor] = x;
        y = SPRITE(slot, y);
        sector = SPRITE(slot, sector);
        actor_y[actor] = y;
        actor_sector[actor] = sector;
        return;
    }

    if ((short)target_actor_word != 0) {
        short target_slot = actor_sprite_index[(short)target_actor_word];
        long height;
        target_x = SPRITE(target_slot, x);
        height = tile_height[SPRITE(target_slot, tile)];
        height *= SPRITE(target_slot, repeat);
        target_y = SPRITE(target_slot, y);
        target_z = SPRITE(target_slot, z);
        target_sector = SPRITE(target_slot, sector);
        target_z = WRAPPED_SUB(target_z, height);
    }

    current_tile = SPRITE(slot, tile);
    if (current_tile >= base_tile + 30 && current_tile <= base_tile + 40) {
        if (advance_clock != 0) {
            short next_tile = (short)((unsigned short)SPRITE(slot, tile) + 5U);
            SPRITE(slot, tile) = next_tile;
            if (next_tile == base_tile + 40) {
                int type = actor_projectile_type[actor];
                int shooter = actor_sprite_index[actor];
                activate_sprite_at_position(shooter, target_x, target_y, target_z, 512, type);
                actor_has_fired[actor] = 1;
            }
            if (SPRITE(slot, tile) > base_tile + 40)
                SPRITE(slot, tile) = (short)base_idle_tile;
        }
        return;
    }

    if (actor_kind[actor] == 0) {
        if (advance_clock != 0) {
            short sector = SPRITE(slot, sector);
            long z = SPRITE(slot, z);
            long y = SPRITE(slot, y);
            long x = SPRITE(slot, x);
            short visible = (short)cansee(x, y, z, sector, target_x, target_y,
                                          target_z, target_sector);
            Dword random = random_value();
            retarget = ((random & 15UL) == 7UL && actor_has_fired[actor] == 1)
                       || visible != 1 || actor_sector[actor] == -1;

            if (SPRITE(slot, tile) == base_idle_tile) {
                random = random_value();
                if ((random & 255UL) < 80UL && visible == 1) {
                    SPRITE(slot, tile) = (short)(base_tile + 30);
                    actor_recovery_counter[actor] = 1;
                }
            }
        }
    } else {
        short sector = actor_sector[actor];
        long z = WRAPPED_SUB(SECTOR(sector, floor_z), 3000);
        long y = actor_y[actor];
        long x = actor_x[actor];

        retarget = 1;
        if ((short)cansee(x, y, z, sector, target_x, target_y, target_z,
                          target_sector) == 1) {
            unsigned short saved_cstat = SPRITE(slot, cstat);
            long radius, ceiling_z, ceiling_hit, floor_z, floor_hit;
            SPRITE(slot, cstat) = saved_cstat & 0xfffeU;
            radius = (long)SPRITE(slot, clip_distance) * 2L;
            y = actor_y[actor];
            sector = actor_sector[actor];
            x = actor_x[actor];
            get_z_range(x, y, z, sector, &ceiling_z, &ceiling_hit, &floor_z,
                        &floor_hit, radius, 0UL);
            SPRITE(slot, cstat) = saved_cstat;
            if ((Dword)floor_hit < 0xc000UL
                || (Dword)floor_hit - 0xc000UL == (Dword)(long)slot)
                retarget = 0;
        }
    }

    if (retarget) {
        short sector = (short)inherited_sector_word;
        int attempt;
        for (attempt = 0; attempt < 2; ++attempt) {
            Dword random = random_value();
            short offset_x = SAMPLE_OFFSET(random);
            short offset_y;
            long x, y, dx, dy, player, current_distance, candidate_distance;

            random = random_value();
            offset_y = SAMPLE_OFFSET(random);
            if (offset_x == 0 && offset_y == 0)
                continue;

            x = WRAPPED_ADD(SPRITE(slot, x), offset_x);
            y = WRAPPED_ADD(SPRITE(slot, y), offset_y);
            updatesector(x, y, &sector);
            if (sector < 0 || (SECTOR(sector, hitag) & 0x8000U) != 0)
                continue;

            player = player_x;
            dx = WRAPPED_SUB(SPRITE(slot, x), player);
            player = player_y;
            dy = WRAPPED_SUB(SPRITE(slot, y), player);
            current_distance = integer_square_root((long)(SQUARE(dx) + SQUARE(dy)));

            player = player_x;
            dx = WRAPPED_SUB(x, player);
            player = player_y;
            dy = WRAPPED_SUB(y, player);
            candidate_distance = integer_square_root((long)(SQUARE(dx) + SQUARE(dy)));
            if (candidate_distance > current_distance)
                continue;

            actor_has_fired[actor] = 0;
            actor_x[actor] = x;
            actor_y[actor] = y;
            actor_sector[actor] = sector;
            break;
        }
    }

    {
        int sector = actor_sector[actor];
        if (sector != -1) {
            kind = actor_kind[actor];
            if (kind != 4 && kind != 5) {
                long y = actor_y[actor];
                long x = actor_x[actor];
                move_actor(actor, x, y, sector, target_x, target_y);
                if (actor_kind[actor] == 1)
                    SPRITE(slot, tile) = (short)((unsigned)base_tile_word + 5U);
            }
        }
    }

    if (actor_recovery_counter[actor] == 0) {
        long height, floor;
        short frame;
        int sector;

        kind = actor_kind[actor];
        if (kind == 1) {
            SPRITE(slot, tile) = (short)((unsigned)base_tile_word + 5U);
            return;
        }
        if (kind == 0) {
            if (SPRITE(slot, tile) == base_idle_tile)
                return;
            frame = (short)base_idle_tile;
            SPRITE(slot, tile) = frame;
        } else {
            frame = (short)base_tile_word;
            if (frame == SPRITE(slot, tile))
                return;
            actor_recovery_counter[actor] = 1;
        }

        height = tile_height[frame];
        height *= SPRITE(slot, repeat);
        sector = SPRITE(slot, sector);
        floor = SECTOR(sector, floor_z);
        if (kind != 0)
            SPRITE(slot, tile) = frame;
        SPRITE(slot, z) = WRAPPED_SUB(floor, height * 2L);
    }
}
