/* Load a numbered board, replace its origin if requested, and restore board actors. */
typedef unsigned long BoardWord;
typedef struct { short tile; unsigned char gap[22]; short lotag, hitag, extra; unsigned char tail[14]; } BoardSpriteFields;
typedef struct { BoardWord value; unsigned char gap[36]; } SectorDwordField;
typedef struct { BoardWord x, y, z; } BoardPosition;

extern const char numbered_extension[], custom_start_missing_numbered_board[];
extern const char default_start_missing_numbered_board[], level_names[][20];
extern char board_filename[];
extern signed char current_level;
extern short trigger_count, map_mode, button_latch_disabled, held_sprite;
extern short map_x, map_scale_or_y, player_sector, player_angle;
extern BoardWord player_x, player_y, player_z, player_horizon, board_state_5ae1c;
extern short numbered_actor_sprite[], numbered_sprite_actor[], board_state_62f2a[];
extern short board_state_6308a[], board_state_5acfa[], board_state_5acda[];
extern short board_state_209fa[], board_state_7494c[], board_state_1cf6c[];
extern BoardWord board_state_5ad98[], board_state_5ad58[], board_state_62ed8[];
extern BoardWord board_state_2caa8[], board_state_2cae8[], board_state_5ad18[];
extern BoardWord board_state_2ca28[], board_state_2ca68[], board_state_2cb28[];
extern short activation_sprite_count, board_state_7deca, activation_sprite_index[];
extern unsigned char activation_counter[];
extern short sine_table[], first_player, next_player[];
/* Each alias starts at the named field, with the engine's original record stride. */
extern BoardSpriteFields sprite_tile[];
extern SectorDwordField sector_floor_z[];

extern char *copy_string(char *, const char *);
#pragma aux copy_string parm [eax] [edx] value [eax] modify exact [eax edx];
extern char *append_string(char *, const char *);
#pragma aux append_string parm [eax] [edx] value [eax] modify exact [eax];
extern int format_string(char *, const char *, ...);
#pragma aux format_string parm caller [] value [eax] modify exact [eax edx];
extern int load_map(const char *, BoardWord *, BoardWord *, BoardWord *, short *, short *);
#pragma aux load_map parm routine [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern void report_error(const char *);
#pragma aux report_error parm [eax] modify exact [eax];
extern void update_sector(BoardWord, BoardWord, short *);
#pragma aux update_sector parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void restore_board_actor_sprites(void);
#pragma aux restore_board_actor_sprites modify exact [eax];
extern int find_sprite_type(short);
#pragma aux find_sprite_type parm [eax] value [eax] modify exact [eax];
extern short spawn_sprite_at_position(short, const BoardPosition *, short);
#pragma aux spawn_sprite_at_position parm [eax] [edx] [ebx] value [ax] modify exact [eax ebx edx];
extern void set_sprite_motion(int, BoardWord, BoardWord, int, int, int, int);
#pragma aux set_sprite_motion parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void initialize_board_entry(int);
#pragma aux initialize_board_entry parm [eax] modify exact [eax];

/* The unused fifth slot accounts for the original RET 4. */
void load_numbered_board(int, BoardWord, BoardWord, int, BoardWord);
#pragma aux load_numbered_board parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void load_numbered_board(int board_number, BoardWord start_x, BoardWord start_y,
                         int start_angle, BoardWord unused_stack_argument)
{
    int index, tile;
    short tag;
    short sprite_id;
    BoardWord vertical;
    union {
        BoardPosition position;
        BoardWord horizontal;
    } spawn_storage;
    char suffix[8];
    union { BoardWord word; short half; } ignored_origin;

    (void)unused_stack_argument;
    index = 0;
    goto check_clear;
clear_sprite:
    {
        sprite_tile[index].hitag = 0;
        sprite_tile[index].lotag = 0;
        sprite_tile[index].extra = 0;
        ++index;
    }
check_clear:
    if(index < 4096) goto clear_sprite;
    trigger_count = 0;
    copy_string(board_filename, level_names[current_level]);
    format_string(suffix, numbered_extension, board_number);
    append_string(board_filename, suffix);

    if (start_x != 0 && start_y != 0) {
        /* All five outputs intentionally alias the same four-byte stack cell. */
        if (load_map(board_filename, &ignored_origin.word, &ignored_origin.word,
                     &ignored_origin.word, &ignored_origin.half, &ignored_origin.half) == -1)
            report_error(custom_start_missing_numbered_board);
        player_x = start_x;
        player_y = start_y;
        player_angle = (short)start_angle;
    } else {
        if (load_map(board_filename, &player_x, &player_y, &player_z,
                     &player_angle, &player_sector) == -1)
            report_error(default_start_missing_numbered_board);
    }
    update_sector(player_x, player_y, &player_sector);
    player_z = sector_floor_z[player_sector].value - 8192UL;

    index=0;
    goto actor_check;
actor_clear:
    numbered_actor_sprite[index] = -1;
    ++index;
actor_check:
    if(index<=500) goto actor_clear;
    index=0;
    goto sprite_check;
sprite_clear:
    numbered_sprite_actor[index] = -1;
    ++index;
sprite_check:
    if(index<4096) goto sprite_clear;
    restore_board_actor_sprites();

    if (map_mode != 0) {
        sprite_id = (short)find_sprite_type(button_latch_disabled);
        spawn_storage.position.x = player_x;
        spawn_storage.position.y = player_y;
        spawn_storage.position.z = player_z;
        sprite_id = spawn_sprite_at_position(sprite_id, &spawn_storage.position, player_sector);
        /* Unsigned multiplication retains the original wrapped shift for negatives. */
        spawn_storage.horizontal = (BoardWord)sine_table[((unsigned)player_angle + 512U) & 2047U] * 512UL;
        vertical = (BoardWord)sine_table[(unsigned)player_angle & 2047U] * 512UL;
        held_sprite = sprite_id;
        set_sprite_motion(sprite_id, spawn_storage.horizontal, vertical, 0, 1024, 1024, 0);
        map_x = 0;
        map_scale_or_y = 0;
    }

    index=0;
    goto mirror_check;
mirror_player:
    {
        ++index;
        board_state_62f2a[index] = -1;
        board_state_5ad98[index] = player_x;
        board_state_6308a[index] = player_angle;
        board_state_5acfa[index] = player_sector;
        board_state_5acda[index] = player_sector;
        board_state_5ad58[index] = player_y;
        board_state_62ed8[index] = 0;
        board_state_209fa[index] = player_angle;
        board_state_2caa8[index] = player_x;
        board_state_2cae8[index] = player_y;
        board_state_5ad18[index] = player_z;
        board_state_2ca28[index] = player_horizon;
        board_state_2ca68[index] = player_z;
        board_state_2cb28[index] = board_state_5ae1c;
    }
mirror_check:
    if(index<16) goto mirror_player;
    activation_sprite_count = 0;
    board_state_7deca = 0;
    for (index = 0; index < 4096; ++index) {
        tile = sprite_tile[index].tile;
        if (tile >= 934 && tile <= 937) {
            ++activation_sprite_count;
            activation_sprite_index[activation_sprite_count] = (short)index;
            activation_counter[activation_sprite_count] = 0;
        }
        tag = sprite_tile[index].hitag;
        tag &= 255;
        if (tag >= 1 && tag <= 15)
            board_state_7494c[tag] = (short)index;
        tag = sprite_tile[index].lotag;
        tag &= 255;
        if (tag == 3) {
            board_state_1cf6c[board_state_7deca] = (short)index;
            ++board_state_7deca;
        }
    }
    for (index = first_player; index >= 0; index = next_player[index])
        initialize_board_entry((short)index);
}
