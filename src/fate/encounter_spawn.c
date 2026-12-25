/* Trigger scanning and encounter spawning in the six-save, 184-byte frame.
 * The clock, all five draws, placement and clip distance share one caller.
 * The first draw also has a checked C byte-conversion context.
 * The following actor and exit paths retain separate placement checks. */
#pragma pack(1)
typedef struct { long x, y; } SpawnPosition;
typedef struct { unsigned char x, y; } SpawnRepeats;
typedef struct { long x, y, z; } EncounterPosition;
typedef struct { short sprite, target; } EncounterTrigger;
typedef struct { short sector, active; } EncounterSectorEvent;
typedef struct { char reserved[34]; short lotag; char tail[4]; } EncounterSector;
typedef struct {
    long x, y, z;
    short cstat, tile;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    char reserved[16];
    short lotag, hitag, extra;
} EncounterSprite;
#pragma pack()

typedef union { unsigned long full; short word; } EncounterShift;

typedef struct {
    EncounterPosition position;
    short sector_hint;
    unsigned short padding;
    EncounterShift y_shift;
    unsigned long number;
} EncounterSpawn;

typedef char CheckEncounterSprite[sizeof(EncounterSprite) == 44 ? 1 : -1];
typedef char CheckEncounterSpawn[sizeof(EncounterSpawn) == 24 ? 1 : -1];
typedef char CheckEncounterTables[16 * (sizeof(SpawnPosition) + sizeof(SpawnRepeats)) == 160 ? 1 : -1];

extern EncounterSprite sprite[];
extern EncounterSector sector[];
extern EncounterTrigger trigger_sprite[];
extern EncounterSectorEvent board4_sector_events[];
extern short numsectors, trigger_count, tilesizx[];
extern long ticks_per_step;
extern short advance_clock, encounter_clock, rotating_sector_count;
extern short first_trigger_state, second_trigger_state, exit_scan_initialized, exit_scan_index;
extern short encounter_position, first_trigger_sprite, second_trigger_sprite, encounter_sprite_index;
extern const short encounter_sequence[], exit_sequence[];
extern unsigned char first_actor_state, second_actor_state;
extern unsigned char first_actor_kind, second_actor_kind;
extern unsigned char first_actor_mode, second_actor_mode;

extern int random_value(void);
#pragma aux random_value value [eax] modify exact [eax];
extern void play_sound(int, long, long, int);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void updatesector(long, long, short *);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern short spawn_sprite_at_position(int, const EncounterPosition *, int);
#pragma aux spawn_sprite_at_position parm [eax] [edx] [ebx] value [ax] modify exact [eax ebx edx];

/* The listed-sprite routine saves EDX and returns it intact. */
extern unsigned long add_listed_sprite_keep_number(int, unsigned long);
#pragma aux add_listed_sprite_keep_number "add_listed_sprite_" parm [eax] [edx] value [edx] modify exact [eax];

extern int near_encounter_position(long, long);
#pragma aux near_encounter_position parm [eax] [edx] value [eax] modify exact [eax];
extern void update_actor_common(int);
#pragma aux update_actor_common parm [eax] modify exact [eax];
extern void update_sprite_sequence_state(int, long, long, long, long, const short *);
#pragma aux update_sprite_sequence_state parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];
extern void activate_sector(int);
#pragma aux activate_sector parm [eax] modify exact [eax];
/* Native ABI alias: the callee consumes AX and sign-extends it internally.
 * The caller supplies a sign-extended short in EAX; ECX and EBX survive. */
extern int delete_sprite_low_word(int sprite_word);
#pragma aux delete_sprite_low_word "deletesprite_" parm [eax] value [eax] modify exact [eax];

extern int exit_int_eax(int);
#pragma aux exit_int_eax = "" parm [eax] value [eax] modify exact [];
extern int exit_int_ecx(int);
#pragma aux exit_int_ecx = "" parm [ecx] value [ecx] modify exact [];
/* The trigger comparison uses the fully sign-extended hitag in EDX. */
extern int spawn_hitag_edx(int);
#pragma aux spawn_hitag_edx = "" parm nomemory [edx] value [edx] modify exact nomemory [];
/* The sector tag and cleared word use the same EBX stage. */
extern int spawn_lotag_ebx(int);
#pragma aux spawn_lotag_ebx = "" parm nomemory [ebx] value [ebx] modify exact nomemory [];
/* Consume the signed clock in CX and expose that same ECX register.
 * Its upper bits are unspecified and never affect the comparison or
 * the low-word store after unsigned addition. */
extern unsigned spawn_clock_cx(short);
#pragma aux spawn_clock_cx = "" parm nomemory [cx] value [ecx] modify exact nomemory [];
extern unsigned spawn_clock_edi(unsigned);
#pragma aux spawn_clock_edi = "" parm nomemory [edi] value [edi] modify exact nomemory [];
/* Preserve the entire unsigned spawn counter in EAX. */
extern unsigned long spawn_number_eax(unsigned long);
#pragma aux spawn_number_eax = "" parm nomemory [eax] value [eax] modify exact nomemory [];
extern short exit_short_dx(short);
#pragma aux exit_short_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned char exit_byte_bl(unsigned char);
#pragma aux exit_byte_bl = "" parm [bl] value [bl] modify exact [];
extern unsigned char exit_byte_cl(unsigned char);
#pragma aux exit_byte_cl = "" parm [cl] value [cl] modify exact [];
extern int exit_int_ebx(int);
#pragma aux exit_int_ebx = "" parm [ebx] value [ebx] modify exact [];

extern unsigned short encounter_draw_dx(unsigned short);
#pragma aux encounter_draw_dx = "" parm [dx] value [dx] modify exact [];
extern short encounter_slot_di(short);
#pragma aux encounter_slot_di = "" parm [di] value [di] modify exact [];

/* Actor-63 stages carry the signed word or full-width C value in its use register. */
extern short encounter_actor_state_si(short);
#pragma aux encounter_actor_state_si = "" parm [si] value [si] modify exact [];
extern short encounter_actor_sprite_ax(short);
#pragma aux encounter_actor_sprite_ax = "" parm [ax] value [ax] modify exact [];
extern unsigned char encounter_actor_kind_dh(unsigned char);
#pragma aux encounter_actor_kind_dh = "" parm [dh] value [dh] modify exact [];
extern int encounter_actor_test_edx(int);
#pragma aux encounter_actor_test_edx = "" parm [edx] value [edx] modify exact [];

/* Activation consumes EAX and preserves the arguments prepared for the sound call. */
extern int encounter_activate_keep_flags(int, int);
#pragma aux encounter_activate_keep_flags "activate_sector_" parm [eax] [ecx] value [ecx] modify exact [eax];
extern long encounter_activate_keep_x(int, long);
#pragma aux encounter_activate_keep_x "activate_sector_" parm [eax] [edx] value [edx] modify exact [eax];

/* The tile store uses only the low word of the unsigned sum. */
extern unsigned encounter_tile_edx(unsigned short);
#pragma aux encounter_tile_edx = "" parm nomemory [dx] value [edx] modify exact nomemory [];
/* Each instruction-free auxiliary returns an input unchanged or one of its bytes. */
extern unsigned in_edx(unsigned);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned in_ebx(unsigned);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned char high_ah(unsigned);
#pragma aux high_ah = "" parm [eax] value [ah] modify exact [];
extern unsigned char low_dl(unsigned);
#pragma aux low_dl = "" parm [edx] value [dl] modify exact [];
extern unsigned char high_dh(unsigned);
#pragma aux high_dh = "" parm [edx] value [dh] modify exact [];
extern unsigned char low_bl(unsigned);
#pragma aux low_bl = "" parm [ebx] value [bl] modify exact [];
extern unsigned char high_bh(unsigned);
#pragma aux high_bh = "" parm [ebx] value [bh] modify exact [];

/* Join the prescribed low and high byte lanes of the output word. */
extern unsigned short join_dx(unsigned char, unsigned char);
#pragma aux join_dx = "" parm [dl] [dh] value [dx] modify exact [];
extern unsigned short join_bx(unsigned char, unsigned char);
#pragma aux join_bx = "" parm [bl] [bh] value [bx] modify exact [];

/* The real rand_ returns 0..32767 in EAX (src/runtime/random.c).
 * Loading its low byte into AX clears AH. Masking bit zero therefore
 * gives a full, zero-extended dword in the same EAX for y_shift. */
extern unsigned char random_low(void);
#pragma aux random_low "random_value_" value [al] modify exact [eax];
extern unsigned short in_ax(unsigned short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
extern unsigned int draw_dword(unsigned short);
#pragma aux draw_dword = "" parm [ax] value [eax] modify exact [];

/* Ken Silverman's Build PRAGMAS.H (BUILDLIC.TXT), signed product bits 7..38.
 * This remains hand-written inline assembly in both profiles. */
extern long mulscale7(long, long);
#pragma aux mulscale7 = "imul ebx" "shrd eax, edx, 7" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern void encounter_spawn_context(void);
#pragma aux encounter_spawn_context modify exact [eax];

void encounter_spawn_context(void)
{
    const SpawnPosition positions[16] = {
        {-10240, -6400}, {-9728, -5632}, {-8960, -5376}, {-7936, -5888},
        {-7424, -5376}, {-9984, -7168}, {-8704, -6656}, {-7936, -7424},
        {-7424, -7168}, {-10752, -9216}, {-10240, -8192}, {-6912, -8448},
        {-9984, -9728}, {-7680, -9728}, {-8704, -10240}, {-9216, -10752}
    };
    const SpawnRepeats repeats[16] = {
        {60, 60}, {30, 30}, {30, 30}, {15, 15},
        {15, 15}, {15, 15}, {15, 15}, {15, 15},
        {15, 15}, {15, 15}, {15, 15}, {7, 7},
        {7, 7}, {7, 7}, {7, 7}, {7, 7}
    };
    EncounterSpawn spawn;
    short index, slot, sector_index;
    short repeat_choice;
    unsigned short position_draw, tile_draw, y_draw;
    unsigned raw, staged;
    unsigned char low, high;
    int position_index;
    short near_first, near_second;
    short x_shift;
    unsigned clock_bits;
    unsigned long first_spawn_number;
    unsigned short repeat_draw, x_draw;
    long spawn_height;

    if ((long)encounter_clock == 10)
        goto check_second_trigger_tile;

    if (encounter_clock == 0) {
        for (index = 1; index <= trigger_count; index = (short)((unsigned short)index + 1U)) {
            slot = trigger_sprite[index].sprite;
            if (spawn_hitag_edx((int)sprite[slot].hitag) != 0x203)
                continue;
            if (sprite[slot].x <= -0x3002L || sprite[slot].x >= -0x1403L)
                continue;
            if (sprite[slot].y <= -0x2d0bL || sprite[slot].y >= -0x1206L)
                continue;

            encounter_clock = 1;
            play_sound(0x88, 0, 0, 0);
            play_sound(0x87, 0, 0, 0);
            rotating_sector_count = 0;
            for (sector_index = 0; sector_index < numsectors; ++sector_index) {
                if (spawn_lotag_ebx((int)sector[sector_index].lotag) == 0xe)
                    sector[sector_index].lotag = (short)spawn_lotag_ebx(0);
            }
        }
    }

    clock_bits = spawn_clock_cx(encounter_clock);
    if ((short)clock_bits > 0) {
        if (advance_clock != 0) {
            unsigned next_clock = spawn_clock_edi(clock_bits);
            encounter_clock = (short)(next_clock + 1U);
        }

        first_spawn_number = spawn_number_eax(1UL);
        spawn_height = -0xc3faL;
        spawn.number = first_spawn_number;
        goto check_spawn_count;
        do {
            position_draw = encounter_draw_dx((unsigned char)random_value());
            position_draw &= 15U;
            position_index = exit_int_ebx((short)position_draw);
            spawn.position.x = positions[position_index].x;
            spawn.position.y = positions[position_index].y;
            spawn.position.z = spawn_height;

            /* The original passes untouched stack bytes as the first input hint.
             * updatesector tests those bytes and leaves its resulting sector here.
             */
            updatesector(spawn.position.x, spawn.position.y, &spawn.sector_hint);
            slot = encounter_slot_di(spawn_sprite_at_position(0x2b, &spawn.position, spawn.sector_hint));

            /* The copied high byte XOR the original is zero. The masks
             * below touch only the low byte of the resulting word. */
            raw = random_value();
            staged = in_edx(raw);
            low = low_dl(staged);
            high = high_dh(staged) ^ high_ah(raw);
            tile_draw = join_dx(low, high);
            tile_draw &= 0xff01U;
            sprite[slot].tile = (short)(encounter_tile_edx(tile_draw) + 0x350U);

            raw = random_value();
            staged = in_edx(raw);
            low = low_dl(staged);
            high = high_dh(staged) ^ high_ah(raw);
            repeat_draw = join_dx(low, high);

            raw = random_value();
            staged = in_ebx(raw);
            low = low_bl(staged);
            high = high_bh(staged) ^ high_ah(raw);
            x_draw = join_bx(low, high);

            y_draw = in_ax(random_low());
            repeat_choice = (short)(repeat_draw & 0xff0fU);
            x_shift = (short)(x_draw & 0xff01U);
            spawn.y_shift.full = draw_dword(in_ax(y_draw & 1U));

            sprite[slot].xrepeat = (unsigned char)(repeats[repeat_choice].x >> x_shift);
            sprite[slot].yrepeat = (unsigned char)(repeats[repeat_choice].y >> spawn.y_shift.word);

            {
                unsigned char repeat = sprite[slot].xrepeat;
                short width = tilesizx[sprite[slot].tile];
                sprite[slot].clipdist = (unsigned char)mulscale7(repeat, width);
            }
            spawn.number = add_listed_sprite_keep_number(exit_int_eax(slot),
                                                        spawn.number + 1UL);
check_spawn_count:
            ;
        } while ((short)spawn.number <= (long)(2UL * (unsigned long)ticks_per_step));
    }

check_second_trigger_tile:
    if (exit_int_eax(sprite[first_trigger_sprite].tile) == 0x568 &&
        exit_int_eax(second_trigger_state) != 3) {
        int activated, sector_number, sound_flags;
        long sound_x, sound_y;

        if (exit_int_eax(second_actor_kind) != 3)
            second_actor_mode = 2;
        activated = exit_int_ebx(3);
        sector_number = exit_int_eax(0x96);
        sound_flags = exit_int_ecx(0);
        second_trigger_state = (short)activated;
        sound_flags = encounter_activate_keep_flags(sector_number, sound_flags);

        sector_number = exit_int_eax(0x99);
        sound_x = encounter_actor_test_edx(0);
        sound_x = encounter_activate_keep_x(sector_number, sound_x);
        sound_y = exit_int_ebx(0);
        play_sound(0x7e, sound_x, sound_y, sound_flags);
        play_sound(0x8e, 0, 0, 0);
        sprite[first_trigger_sprite].lotag = (short)exit_int_ecx(0);
    }

    {
        short state = encounter_actor_state_si(second_trigger_state);
        int kind, actor_sprite;

        if (state != 0)
            goto update_second_actor;
        near_first = (short)near_encounter_position(0x2a00, 0x1000);
        near_second = (short)near_encounter_position(0x2a00, 0x2000);
        if (encounter_actor_test_edx(near_first | near_second) != 0)
            goto reset_second_actor;
        kind = exit_int_eax(second_actor_kind);
        if (kind != 4 && kind != 5)
            goto check_exit_scan;

reset_second_actor:
        second_actor_kind = encounter_actor_kind_dh(0);
        second_trigger_state = 1;
        goto check_exit_scan;

update_second_actor:
        if (exit_int_eax(encounter_actor_state_si(state)) != 1)
            goto check_exit_scan;
        update_actor_common(0x3f);
        update_sprite_sequence_state(0x3f, 0x3100, 0x1800, 0x410a, 0x1800, encounter_sequence);
        actor_sprite = exit_int_eax(encounter_actor_sprite_ax(encounter_sprite_index));
        if (exit_int_eax(sprite[actor_sprite].tile) == 0x34b)
            sprite[first_trigger_sprite].tile = 0x568;
        if (second_actor_state != 0)
            goto check_exit_scan;
        second_trigger_state = 2;
    }

check_exit_scan:
    {

    int exit_index;
    short exit_state;
    if (exit_scan_initialized == 0) {
        int enabled = exit_int_ecx(1);
        exit_scan_initialized = (short)enabled;
        exit_scan_index = (short)enabled;
        goto check_scan;
scan:
        if (exit_int_eax(board4_sector_events[exit_index].sector) == 11)
            goto check_actor;
        ++exit_scan_index;
check_scan:
        exit_index = exit_int_eax(exit_scan_index);
        if (exit_index <= 31)
            goto scan;
    }
check_actor:
    if (exit_int_eax(first_actor_kind) == 3 || exit_int_eax(first_trigger_state) == 2)
        return;
    if (exit_int_eax(encounter_position) == 1) {
        int next_state = exit_int_eax(2);
        unsigned char next_mode = exit_byte_bl(1);
        first_trigger_state = (short)next_state;
        first_actor_mode = next_mode;
    }
    exit_state = exit_short_dx(first_trigger_state);
    if (exit_state == 0) {
        if (board4_sector_events[exit_scan_index].active != 0)
            first_trigger_state = 1;
        return;
    }
    if (exit_int_eax(exit_state) == 1) {
        update_actor_common(0x3e);
        update_sprite_sequence_state(0x3e, 0x1df4, 0x18f8, 0x410a, 0x1800, exit_sequence);
        if (first_actor_state == 0) {
            unsigned char next_mode = exit_byte_cl(2);
            int dying_sprite = exit_int_eax(second_trigger_sprite);
            int next_state = exit_int_ebx(2);
            delete_sprite_low_word(dying_sprite);
            first_actor_mode = next_mode;
            first_trigger_state = (short)next_state;
        }
    }
    }
}
