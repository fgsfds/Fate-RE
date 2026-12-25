/* Sector crushers. The save stream stores all 25 packed banks, including
 * inactive entries and their padding. The tag on a sector selects the
 * initial speed and whether a trigger or the bank itself starts the cycle.
 *
 * klabs from Build Engine & Tools, Copyright (c) 1993-1997 Ken Silverman.
 * See ../engine/BUILDLIC.TXT.
 */
#include "crush.h"

extern const char crush_invalid_sector_text[], crush_invalid_bank_text[];
extern const char crush_init_invalid_text[], crush_init_limit_text[];
extern const char dispatch_invalid_bank[], dispatch_disabled_bank[];
extern const char lookup_invalid_bank[], lookup_disabled_bank[];
extern const char crusher_index_error[], crusher_inactive_error[];
extern const char crusher_sector_error[], crusher_lookup_error[];
extern const char crusher_bad_sector[], crusher_null_record[];
extern const char crusher_update_bad_bank[], crusher_update_disabled[];
extern const char crusher_update_bad_sector[];
extern const char activate_bad_bank[], activate_disabled[], activate_bad_sector[], activate_bad_slot[];
extern long animategoal[], animatevel[];
extern int setanimation(long *, long, long, long);
extern int getanimationgoal(long);
extern void report_game_error(const char *);
#pragma aux report_game_error modify exact [eax];
extern void activate_crush_sector(long, short);
extern long klabs(long);
#pragma aux klabs = "test eax,eax" "jns positive" "neg eax" "positive:" \
    parm nomemory [eax] value [eax] modify exact [eax];

int is_crush_sector(short sector_index)
{
    int result;
    unsigned short tag;
    if (sector_index < 0 || sector_index >= numsectors)
        report_game_error(crush_invalid_sector_text);
    result = 0;
    tag = sector[sector_index].lotag;
    /* Narrow both limits to retain Watcom 10.0a's two word compares. */
    if (tag >= (unsigned short)100 && tag <= (unsigned short)114)
        result = 1;
    return result;
}

/* Clear entries without changing the enable flag or the three padding bytes. */
void clear_crush_bank(long index)
{
    CrusherBank *bank;
    long i;
    if (index < 0 || index >= 25)
        report_game_error(crush_invalid_bank_text);
    bank = &crush_banks[index];
    for (i = 0; i < 16; i++) {
        bank->entries[i].sector = 0;
        bank->entries[i].ceiling_z = 0;
        bank->entries[i].open_z = 0;
        bank->entries[i].last_shade_z = 0;
        bank->entries[i].floor_z = 0;
        bank->entries[i].visibility = 0;
        bank->entries[i].shade = 0;
        bank->entries[i].darkest_shade = 0;
        bank->entries[i].shade_interval = 0;
        bank->entries[i].active = 0;
        bank->entries[i].direction = 0;
        bank->entries[i].speed = 0;
        bank->entries[i].acceleration = 0;
        bank->entries[i].x = 0;
        bank->entries[i].y = 0;
        bank->entries[i].automatic = 0;
        bank->entries[i].reopen = 0;
        bank->entries[i].restart = 0;
    }
    bank->count = 0;
}

/* The tag switch fills the next entry before committing the count.
 * A manual crusher starts with both flags cleared by clear_crush_bank. */
#define NEW_CRUSHER (bank->entries[bank->count])
#define SET_SPEED(value) \
    do { NEW_CRUSHER.speed = (value); NEW_CRUSHER.acceleration = (value); } while (0)
#define SET_CYCLE(value, enabled) \
    do { SET_SPEED(value); NEW_CRUSHER.automatic = 1; NEW_CRUSHER.reopen = (enabled); } while (0)

void init_crush_bank(long index)
{
    CrusherBank *bank;
    long sector_index, wall_index, y, x, count, divisor, shade, numerator;
    short first, last;
    if (index < 0 || index >= 25)
        report_game_error(crush_init_invalid_text);
    bank = &crush_banks[index];
    if (bank->enabled == 1)
        return;
    clear_crush_bank(index);
    for (sector_index = 0; sector_index < numsectors; sector_index++) {
        crush_current_sector = &sector[sector_index];
        if (bank->count == 16)
            report_game_error(crush_init_limit_text);
        if (is_crush_sector(sector_index) == 1) {
            shade = sector[sector_index].floor_shade;
            if (shade > 32)
                sector[sector_index].floor_shade = 32;
            else if (shade < -32)
                sector[sector_index].floor_shade = -32;
            NEW_CRUSHER.sector = sector_index;
            NEW_CRUSHER.ceiling_z = sector[sector_index].ceiling_z;
            NEW_CRUSHER.open_z = sector[sector_index].ceiling_z;
            NEW_CRUSHER.last_shade_z = sector[sector_index].ceiling_z;
            NEW_CRUSHER.floor_z = sector[sector_index].floor_z;
            NEW_CRUSHER.visibility = sector[sector_index].visibility;
            NEW_CRUSHER.shade = sector[sector_index].floor_shade;
            NEW_CRUSHER.darkest_shade = sector[sector_index].floor_shade;
            numerator = NEW_CRUSHER.floor_z - NEW_CRUSHER.open_z;
            divisor = klabs(32 - NEW_CRUSHER.darkest_shade);
            if (divisor == 0)
                divisor = 1;
            NEW_CRUSHER.shade_interval = numerator / divisor;
            switch (sector[sector_index].lotag) {
            case 100: SET_SPEED(1); break;
            case 101: SET_SPEED(4); break;
            case 102: SET_SPEED(12); break;
            case 103: SET_SPEED(32); break;
            case 104: SET_SPEED(128); break;
            case 105: SET_CYCLE(1, 1); break;
            case 106: SET_CYCLE(6, 1); break;
            case 107: SET_CYCLE(32, 1); break;
            case 108: SET_CYCLE(64, 1); break;
            case 109: SET_CYCLE(160, 1); break;
            case 110: SET_CYCLE(1, 0); break;
            case 111: SET_CYCLE(6, 0); break;
            case 112: SET_CYCLE(32, 0); break;
            case 113: SET_CYCLE(64, 0); break;
            case 114: SET_CYCLE(160, 0); break;
            }
            first = sector[sector_index].wallptr;
            last = first + sector[sector_index].wallnum;
            y = x = 0;
            for (wall_index = first; wall_index < last; wall_index++) {
                x += wall[wall_index].x;
                y += wall[wall_index].y;
            }
            count = last - first;
            if (count) {
                x /= count;
                y /= count;
            }
            NEW_CRUSHER.x = x;
            NEW_CRUSHER.y = y;
            bank->count++;
        }
    }
    bank->enabled = 1;
}

#undef SET_CYCLE
#undef SET_SPEED
#undef NEW_CRUSHER

void activate_initial_crushers(long index)
{
    CrusherBank *bank;
    long i;
    if (index < 0 || index >= 25)
        report_game_error(dispatch_invalid_bank);
    bank = &crush_banks[index];
    if (bank->enabled == 0)
        report_game_error(dispatch_disabled_bank);
    for (i = 0; i < bank->count; i++) {
        if (bank->entries[i].automatic == 1 && bank->entries[i].reopen == 1) {
            dispatch_crush_silent = 1;
            activate_crush_sector(index, bank->entries[i].sector);
        }
    }
}

long find_crush_sector(long index, short sector_index)
{
    CrusherBank *bank;
    long i;
    if (index < 0 || index >= 25)
        report_game_error(lookup_invalid_bank);
    bank = &crush_banks[index];
    if (bank->enabled == 0)
        report_game_error(lookup_disabled_bank);
    for (i = 0; i < bank->count; i++)
        if (bank->entries[i].sector == sector_index)
            return i;
    return -1;
}

typedef struct SaveStream SaveStream;

extern unsigned fread(void *destination, unsigned size, unsigned count, SaveStream *stream);
extern unsigned fwrite(const void *source, unsigned size, unsigned count, SaveStream *stream);
extern short first_player_sprite;

int write_crusher_state(SaveStream *stream)
{
    if (stream == 0)
        return 0;
    fwrite(crush_banks, sizeof(crush_banks), 1, stream);
    return 1;
}

int read_crusher_state(SaveStream *stream)
{
    if (stream == 0)
        return 0;
    fread(crush_banks, sizeof(crush_banks), 1, stream);
    return 1;
}

int is_first_player_sprite(short sprite)
{
    return sprite == first_player_sprite;
}

extern short player_sector;
extern long player_horizon[];
extern void adjust_status_value(short);
#pragma aux adjust_status_value modify exact [eax ebx ecx edx];

/* Keep the original register allocation for the two sector lookups. */
extern short keep_current_sector(short);
#pragma aux keep_current_sector = "" parm [si] value [si] modify exact [];
void check_crushed_player(const Crusher *crusher, short sector_index)
{
    short current;
    if (sector_index < 0 || sector_index >= numsectors)
        report_game_error(crusher_bad_sector);
    if (!crusher)
        report_game_error(crusher_null_record);
    current = keep_current_sector(player_sector);
    if (sector_index == current &&
        sector[current].floor_z - 0x4000 < sector[sector_index].ceiling_z) {
        if (player_horizon[0] > 100)
            player_horizon[0] = 100;
        player_horizon[0] -= (crusher->speed >> 1) + 8;
        if (player_horizon[0] < 0)
            player_horizon[0] = 0;
        adjust_status_value((short)(-((unsigned long)crusher->speed << 4)));
    }
}

enum { SPRITE_BYTES = sizeof(CrusherSprite), SECTOR_BYTES = sizeof(CrusherSector) };

extern short headspritesect[], nextspritesect[], tilesizy[];
extern const char crushed_sprite_bad_sector[], crushed_sprite_null_record[];
/* These calls pass a sign-extended sprite index in EAX. */
extern int check_player_index(int);
#pragma aux check_player_index "is_first_player_sprite_" modify exact [eax];
extern void crush_sprite_index(int);
#pragma aux crush_sprite_index "crush_sprite_" modify exact [eax];

/* Preserve the next link while processing the current sprite. */
extern int keep_next_sprite(int);
#pragma aux keep_next_sprite = "" parm [ecx] value [ecx] modify exact [];
extern long keep_sprite_height(long);
#pragma aux keep_sprite_height = "" parm [esi] value [esi] modify exact [];
extern long keep_projected_clearance(long);
#pragma aux keep_projected_clearance = "" parm [edx] value [edx] modify exact [];
extern int keep_sprite_index(int);
#pragma aux keep_sprite_index = "" parm [eax] value [eax] modify exact [];
/* Only the low byte is loaded, so mask the register after reading it. */
extern unsigned extract_repeat_register(unsigned char);
#pragma aux extract_repeat_register = "" parm [dl] value [edx] modify exact [];
extern int keep_crusher_walker(int);
#pragma aux keep_crusher_walker = "" parm [edx] value [edx] modify exact [];
extern long keep_crusher_sector_size(long);
#pragma aux keep_crusher_sector_size = "" parm [eax] value [eax] modify exact [];

extern short keep_crush_sector(short);
#pragma aux keep_crush_sector = "" parm [di] value [di] modify exact [];

/* A shared byte displacement indexes two fields in each packed array. */
#define crusher_sprite_tile ((const unsigned char *)&sprite[0].tile)
#define crusher_sprite_repeat ((const unsigned char *)&sprite[0].yrepeat)

#define crusher_floor ((const unsigned char *)&sector[0].floor_z)
#define crusher_ceiling ((const unsigned char *)&sector[0].ceiling_z)

void check_crushed_sprites(const Crusher *crusher, short sector_index)
{
    int index;

    if (sector_index < 0 || sector_index >= numsectors)
        report_game_error(crushed_sprite_bad_sector);
    if (!crusher)
        report_game_error(crushed_sprite_null_record);
    sector_index = keep_crush_sector(sector_index);
    index = headspritesect[sector_index];
    goto test_sprite;
    do {
        int sprite_index = (short)index;
        int player_index = keep_sprite_index(sprite_index);
        int next = keep_next_sprite(nextspritesect[index]);
        if (!check_player_index(player_index)) {
            long displacement = keep_crusher_walker(index * (unsigned)SPRITE_BYTES);
            long height = keep_sprite_height((long)tilesizy[*(const short *)(crusher_sprite_tile + displacement)]);
            unsigned repeat = extract_repeat_register(crusher_sprite_repeat[displacement]) & 0xff;
            height *= repeat;
            {
                long sector_scale = keep_crusher_sector_size(((unsigned)SECTOR_BYTES / 8) * sector_index);
                long clearance;
                height = keep_sprite_height(height * 2);
                clearance = keep_projected_clearance(*(const long *)(crusher_floor + sector_scale * 8));
                if (clearance - height < *(const volatile long *)(crusher_ceiling + sector_scale * 8))
                    crush_sprite_index(sprite_index);
            }
        }
        index = next;
    test_sprite:
        ;
    } while (index >= 0);
}

#undef crusher_floor
#undef crusher_ceiling
#undef crusher_sprite_tile
#undef crusher_sprite_repeat

extern long player_x[], player_y[];
extern const char null_crusher_sound[];
extern void play_sound(int sound, long x, long y, int repeat);
#pragma aux play_sound modify exact [eax];
extern int hold_sound_index(int);
#pragma aux hold_sound_index = parm [esi] value [esi] modify exact [];

/* Each klabs in the sound check has a two-byte compiler NEG.
 * Keep the sign test and its short branch together for marker accounting. */
extern unsigned long skip_nonnegative_distance(unsigned long);
#pragma aux skip_nonnegative_distance = "test eax,eax" "db 79h, 02h" /* marker-rel8 0,+1 */ parm nomemory [eax] value [eax] modify exact [];
extern unsigned long distance_in_eax(unsigned long);
#pragma aux distance_in_eax = parm [eax] value [eax] modify exact [];
extern unsigned long distance_in_edx(unsigned long);
#pragma aux distance_in_edx = parm [edx] value [edx] modify exact [];
extern unsigned long coordinate_in_ecx(unsigned long);
#pragma aux coordinate_in_ecx = parm [ecx] value [ecx] modify exact [];

void play_crusher_sound(const Crusher *crusher, int mode)
{
    int sound;
    unsigned long x_distance, y_distance;

    if (!crusher)
        report_game_error(null_crusher_sound);
    /* Both crusher modes use sample 4. Watcom retains the mode comparison. */
    sound = hold_sound_index(mode == 1 ? 4 : 4);
    /* Use unsigned subtraction/negation to retain 32-bit wrapping, even at LONG_MIN. */
    x_distance = skip_nonnegative_distance((unsigned long)player_x[0] - (unsigned long)crusher->x);
    x_distance = distance_in_edx(distance_in_eax(0UL - x_distance));
    y_distance = skip_nonnegative_distance((unsigned long)player_y[0] - coordinate_in_ecx((unsigned long)crusher->y));
    y_distance = distance_in_eax(0UL - y_distance);
    /* Watcom reinterprets the wrapped sum as a signed 32-bit value. */
    if ((long)(y_distance + x_distance) < 8674)
        play_sound(sound, crusher->x, crusher->y, 0);
}

void trigger_crusher_on_entry(long index, short sector_index)
{
    CrusherBank *bank;
    long entry;

    if (index < 0 || index >= 25)
        report_game_error(crusher_index_error);
    bank = &crush_banks[index];
    if (!bank->enabled)
        report_game_error(crusher_inactive_error);
    if (sector_index < 0 || sector_index >= numsectors)
        report_game_error(crusher_sector_error);
    entry = find_crush_sector(index, sector_index);
    if (entry < 0 || entry >= 16)
        report_game_error(crusher_lookup_error);
    if (bank->entries[entry].automatic != 1)
        activate_crush_sector(index, sector_index);
}

extern const char trigger_bad_bank[], trigger_inactive_bank[];
extern const char trigger_bad_sector[], trigger_bad_entry[];
/* This caller passes the signed sector as a full register. */
extern void activate_crusher_for_sector(long, int);
#pragma aux activate_crusher_for_sector "activate_crush_sector_" modify exact [eax edx];

extern long hold_crusher_mode(long);
#pragma aux hold_crusher_mode = "" parm [esi] value [esi] modify exact [];

extern int hold_activate_sector(int);
#pragma aux hold_activate_sector = "" parm [edx] value [edx] modify exact [];

void trigger_tagged_crushers(long index, short sector_index)
{
    CrusherBank *bank;
    long slot;
    long mode;
    int action_sector;
    if (index < 0 || index >= 25)
        report_game_error(trigger_bad_bank);
    bank = &crush_banks[index];
    if (!bank->enabled)
        report_game_error(trigger_inactive_bank);
    if (sector_index < 0 || sector_index >= numsectors)
        report_game_error(trigger_bad_sector);
    slot = find_crush_sector(index, sector_index);
    if (slot < 0 || slot >= 16)
        report_game_error(trigger_bad_entry);
    mode = bank->entries[slot].automatic;
    if (mode != 1) {
        action_sector = hold_activate_sector(sector_index);
    } else {
        /* Retain the original comparison of the mode with itself. */
        long prior_mode = mode;
        mode = hold_crusher_mode(mode);
        if (prior_mode != mode)
            return;
        if (bank->entries[slot].reopen == mode) {
            bank->entries[slot].reopen = 0;
            return;
        }
        action_sector = hold_activate_sector(sector_index);
        bank->entries[slot].reopen = mode;
    }
    activate_crusher_for_sector(index, action_sector);
}

/* Activation can change other entries. Defer restarts to a second pass. */
void update_level_effects(int index)
{
    long i;
    short sector_index;
    Crusher *crusher;
    long direction;
    CrusherBank *bank;

    if (index < 0 || index >= 25)
        report_game_error(crusher_update_bad_bank);
    bank = &crush_banks[index];
    if (!bank->enabled)
        report_game_error(crusher_update_disabled);

    /* Finish both collision callbacks before rescheduling any entry. */
    for (i = 0; i < bank->count; i++) {
        crusher = &bank->entries[i];
        sector_index = crusher->sector;
        if (sector_index < 0 || sector_index >= numsectors)
            report_game_error(crusher_update_bad_sector);
        if (crusher->active != 1)
            continue;

        crusher->ceiling_z = sector[sector_index].ceiling_z;
        if (crusher->ceiling_z > crusher->open_z &&
                crusher->ceiling_z != crusher->floor_z - 1024) {
            if (klabs(crusher->ceiling_z - crusher->last_shade_z) >= crusher->shade_interval) {
                if (crusher->last_shade_z > crusher->ceiling_z) {
                    crusher->shade--;
                    if (crusher->shade < crusher->darkest_shade)
                        crusher->shade = crusher->darkest_shade;
                } else {
                    crusher->shade++;
                    if ((long)crusher->shade > 32)
                        crusher->shade = 32;
                }
                crusher->last_shade_z = crusher->ceiling_z;
            }
            sector[sector_index].floor_shade = crusher->shade;
            if (crusher->direction == 2) {
                check_crushed_player(crusher, sector_index);
                check_crushed_sprites(crusher, sector_index);
            }
        }
        if (getanimationgoal((long)&sector[sector_index].ceiling_z) >= 0)
            continue;
        direction = crusher->direction;
        crusher->active = 0;
        if (direction == 2) {
            check_crushed_player(crusher, sector_index);
            check_crushed_sprites(crusher, sector_index);
            crusher->ceiling_z = crusher->floor_z - 1024;
        }
        crusher->direction = 0;
        play_crusher_sound(crusher, 0);

        if (crusher->automatic == 1 && crusher->reopen == 1)
            crusher->restart = 1;
        else if (crusher->automatic == 1 && !crusher->reopen &&
                 crusher->ceiling_z == crusher->floor_z - 1024)
            crusher->restart = 1;
    }

    for (i = 0; i < bank->count; i++) {
        crusher = &bank->entries[i];
        if (crusher->restart == 1) {
            activate_crush_sector(index, crusher->sector);
            crusher->restart = 0;
        }
    }
}

void activate_crush_sector(long index, short sector_index)
{
    CrusherBank *bank;
    Crusher *entry;
    long slot, goal, animation, acceleration;

    if (index < 0 || index >= 25)
        report_game_error(activate_bad_bank);
    bank = &crush_banks[index];
    if (bank->enabled == 0)
        report_game_error(activate_disabled);
    if (sector_index < 0 || sector_index >= numsectors)
        report_game_error(activate_bad_sector);
    slot = find_crush_sector(index, sector_index);
    if (slot < 0 || slot >= 16)
        report_game_error(activate_bad_slot);
    entry = &bank->entries[slot];
    animation = getanimationgoal((long)&sector[sector_index].ceiling_z);
    if (animation >= 0) {
        /* Reverse an animation already in progress. */
        if (animategoal[animation] == sector[sector_index].floor_z - 1024)
            animategoal[animation] = entry->open_z;
        else
            animategoal[animation] = sector[sector_index].floor_z - 1024;
        animatevel[animation] = 0;
        play_crusher_sound(entry, 1);
        entry->active = 1;
    } else {
        goal = entry->floor_z - 1024;
        if (goal == entry->ceiling_z) {
            goal = entry->open_z;
            entry->direction = 1;
        } else {
            entry->direction = 2;
        }
        acceleration = entry->acceleration;
        animation = setanimation(&sector[sector_index].ceiling_z, goal,
                                           entry->speed, acceleration);
        if (animation >= 0) {
            entry->active = 1;
            if (dispatch_crush_silent == 0)
                play_crusher_sound(entry, 1);
        }
    }
}
