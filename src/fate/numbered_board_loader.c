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
extern BoardWord player_x, player_y, player_z;
extern short numbered_actor_sprite[], numbered_sprite_actor[];
/* The scalar player fields above are element zero of the frame arrays.
 * Limit the volatile view to the slot copy, which reads them between stores. */
extern volatile short player_sprite[], frame_player_angle[], frame_player_sector[];
extern volatile short frame_previous_sector[], frame_old_angle[];
extern volatile BoardWord frame_player_x[], frame_player_y[], frame_player_z[];
extern volatile BoardWord frame_player_horizon[], frame_player_height[], board_state_62edc[];
extern volatile BoardWord frame_old_x[], frame_old_y[], frame_old_z[];
extern volatile BoardWord frame_old_horizon[], frame_old_height[];
extern short board_state_7494c[], board_state_1cf6c[];
extern short activation_sprite_count, board_state_7deca, activation_sprite_index[];
extern unsigned char activation_counter[];
extern short sine_table[], first_player, next_player[];
/* Each alias starts at the named field, with the engine's original record stride. */
extern BoardSpriteFields sprite_tile[];
extern SectorDwordField sector_floor_z[];

/* These identities constrain register allocation without emitting instructions. */
extern BoardWord in_ebx(BoardWord), in_edx(BoardWord);
extern short in_ax(short), in_bx(short), in_di(short);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
#pragma aux in_bx = parm [bx] value [bx] modify exact [];
#pragma aux in_di = parm [di] value [di] modify exact [];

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
    int index, tile, tag;
    short sprite_id;
    BoardPosition position;
    char suffix[8];
    union { BoardWord word; short half; } ignored_origin;

    (void)unused_stack_argument;
    /* Keep the initial jump to each bottom test and the signed back edges. */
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
    if (index < 4096) goto clear_sprite;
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

    index = 0;
    goto actor_check;
actor_clear:
    numbered_actor_sprite[index] = -1;
    ++index;
actor_check:
    if (index <= 500) goto actor_clear;
    index = 0;
    goto sprite_check;
sprite_clear:
    numbered_sprite_actor[index] = -1;
    ++index;
sprite_check:
    if (index < 4096) goto sprite_clear;
    restore_board_actor_sprites();

    if (map_mode != 0) {
        sprite_id = (short)find_sprite_type(button_latch_disabled);
        position.x = player_x;
        position.y = player_y;
        position.z = player_z;
        sprite_id = spawn_sprite_at_position(sprite_id, &position, player_sector);
        /* Unsigned multiplication retains the original wrapped shift for negatives. */
        position.x = (BoardWord)sine_table[((unsigned)player_angle + 512U) & 2047U] * 512UL;
        position.y = (BoardWord)sine_table[(short)(player_angle & 2047)] * 512UL;
        held_sprite = sprite_id;
        set_sprite_motion(sprite_id, position.x, position.y, 0, 1024, 1024, 0);
        map_x = 0;
        map_scale_or_y = 0;
    }

    /* Slot zero copies to itself. Re-read the saved fields in their original order. */
    index = 0;
    goto mirror_check;
mirror_player:
    {
        BoardWord x, y, z, horizon, extra, zero;
        short angle, saved_angle, sector;

        ++index;
        x = in_edx(frame_player_x[0]);
        angle = frame_player_angle[0];
        player_sprite[index - 1] = in_di(-1);
        frame_player_x[index - 1] = x;
        frame_player_angle[index - 1] = angle;
        y = in_edx(frame_player_y[0]);
        sector = in_bx(frame_player_sector[0]);
        saved_angle = in_ax(frame_player_angle[0]);
        frame_player_sector[index - 1] = sector;
        frame_previous_sector[index - 1] = sector;
        zero = in_ebx(0);
        frame_player_y[index - 1] = y;
        board_state_62edc[index - 1] = zero;

        x = in_ebx(frame_player_x[0]);
        frame_old_angle[index - 1] = saved_angle;
        frame_old_x[index - 1] = x;
        y = in_ebx(frame_player_y[0]);
        z = in_edx(frame_player_z[0]);
        frame_old_y[index - 1] = y;
        horizon = in_ebx(frame_player_horizon[0]);
        frame_player_z[index - 1] = z;
        frame_old_horizon[index - 1] = horizon;
        extra = in_ebx(frame_player_height[0]);
        frame_old_z[index - 1] = z;
        frame_old_height[index - 1] = extra;
    }
mirror_check:
    if (index < 16) goto mirror_player;

    activation_sprite_count = 0;
    board_state_7deca = 0;
    index = 0;
    goto check_tags;
read_tags:
    {
        tile = sprite_tile[index].tile;
        if (tile >= 934 && tile <= 937) {
            short count = activation_sprite_count;
            ++count;
            activation_sprite_count = count;
            activation_sprite_index[count] = (short)index;
            activation_counter[count] = 0;
        }
        tag = (short)(sprite_tile[index].hitag & 255);
        if (tag >= 1 && tag <= 15)
            board_state_7494c[tag] = (short)index;
        tag = (short)(sprite_tile[index].lotag & 255);
        if (tag == 3) {
            short next = board_state_7deca;
            board_state_1cf6c[next++] = (short)index;
            board_state_7deca = next;
        }
        ++index;
    }
check_tags:
    if (index < 4096) goto read_tags;

    for (index = first_player; index >= 0; index = next_player[index])
        initialize_board_entry((short)index);
}
