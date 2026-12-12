/* Provisional names for the original helper called by the START map hook.
 * Remove the sprite, then compact every matching entry by taking the last slot.
 * The loop deliberately continues forward after replacement.
 */
extern short listed_sprite_count, listed_sprites[];
extern int deletesprite(short);

void remove_listed_sprite(short sprite)
{
    short i;
    deletesprite(sprite);
    for (i = 1; i <= listed_sprite_count; i++)
        if (listed_sprites[i] == sprite) {
            listed_sprites[i] = listed_sprites[listed_sprite_count];
            listed_sprite_count--;
        }
}

/* Joint reconstruction of the contiguous GET_ICON / GET_TYPE lookup pair.
 * This packed view starts at the icon-key field, not necessarily at the start
 * of the game's full logical record. Names are provisional.
 */
#pragma pack(1)
typedef struct {
    short icon_key;
    char unknown[18];
    short sprite_type;
    char rest[9];
} RecordLookupView;
#pragma pack()
extern RecordLookupView record_lookup_entries[129];
extern char record_icon_error[], record_type_error[];
extern void report_game_error(const char *);

int lookup_record_value(short key)
{
    short i;
    long index;
    for (i = 0; (index = i) <= 128; i++)
        if (record_lookup_entries[index].icon_key == key)
            return record_lookup_entries[index].sprite_type;
    report_game_error(record_icon_error);
    return -1;
}

int lookup_type_index(short type)
{
    long index;
    short i;
    for (i = 0; (index = i) <= 128; i++)
        if (record_lookup_entries[index].sprite_type == type)
            return index;
    report_game_error(record_type_error);
    return -1;
}
