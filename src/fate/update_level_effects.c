/* Advance the active crusher bank and restart completed automatic crushers. */
#pragma pack(1)
typedef struct {
    short sector;
    long ceiling_z, floor_z, open_z, last_shade_z;
    unsigned char visibility;
    signed char shade, darkest_shade;
    long active, direction, shade_interval;
    long speed, acceleration, x, y;
    long automatic, reopen, restart;
    unsigned char reserved[3];
} LevelCrusher;
typedef struct {
    long enabled, count;
    LevelCrusher entries[16];
} LevelCrusherBank;
typedef struct {
    short wall_index, wall_count;
    long ceiling_z;
    unsigned char padding[20];
    signed char floor_shade;
    unsigned char suffix[11];
} LevelCrusherSector;

typedef char crusher_size[sizeof(LevelCrusher) == 64 ? 1 : -1];
typedef char bank_size[sizeof(LevelCrusherBank) == 1032 ? 1 : -1];
typedef char sector_size[sizeof(LevelCrusherSector) == 40 ? 1 : -1];

extern const char crusher_update_bad_bank[], crusher_update_disabled[];
extern const char crusher_update_bad_sector[];
extern LevelCrusherBank update_crusher_banks[];
extern LevelCrusherSector crusher_update_sectors[];
extern short numsectors;
extern void report_game_error(const char *);
extern int get_animation_goal(long *);
extern void check_crushed_player(LevelCrusher *, int);
extern void check_crushed_sprites(LevelCrusher *, int);
extern void play_crusher_sound(LevelCrusher *, int);
extern void activate_crush_sector(long, short);
extern void restore_crusher_registers(void);
#pragma aux restore_crusher_registers aborts modify exact [];

/* The original signed magnitude uses the same six-byte sequence as klabs. */
extern long absolute_delta(long);
#pragma aux absolute_delta = "test eax,eax" "jns positive" "neg eax" "positive:" \
    parm nomemory [eax] value [eax] modify exact [eax];

/* Discard the saved bank index before restoring six registers at 0x40261. */
extern void release_bank(void);
#pragma aux release_bank = "add esp,4" modify exact [];

void update_level_effects(int index)
{
    long i;
    short sector;
    LevelCrusher *crusher;
    long direction;
    LevelCrusherBank *bank;

    if (index < 0 || index >= 25)
        report_game_error(crusher_update_bad_bank);
    bank = &update_crusher_banks[index];
    if (!bank->enabled)
        report_game_error(crusher_update_disabled);

    /* Finish both collision callbacks before rescheduling any entry. */
    for (i = 0; i < bank->count; i++) {
        crusher = &bank->entries[i];
        sector = crusher->sector;
        if (sector < 0 || sector >= numsectors)
            report_game_error(crusher_update_bad_sector);
        if (crusher->active != 1)
            continue;

        crusher->ceiling_z = crusher_update_sectors[sector].ceiling_z;
        if (crusher->ceiling_z > crusher->open_z &&
                crusher->ceiling_z != crusher->floor_z - 1024) {
            if (absolute_delta(crusher->ceiling_z - crusher->last_shade_z) >= crusher->shade_interval) {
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
            crusher_update_sectors[sector].floor_shade = crusher->shade;
            if (crusher->direction == 2) {
                check_crushed_player(crusher, sector);
                check_crushed_sprites(crusher, sector);
            }
        }
        if (get_animation_goal(&crusher_update_sectors[sector].ceiling_z) >= 0)
            continue;
        direction = crusher->direction;
        crusher->active = 0;
        if (direction == 2) {
            check_crushed_player(crusher, sector);
            check_crushed_sprites(crusher, sector);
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

    /* Activation may change other entries. Run it in a separate pass. */
    for (i = 0; i < bank->count; i++) {
        crusher = &bank->entries[i];
        if (crusher->restart == 1) {
            activate_crush_sector(index, crusher->sector);
            crusher->restart = 0;
        }
    }
    release_bank();
    restore_crusher_registers();
}
