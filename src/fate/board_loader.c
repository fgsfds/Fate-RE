/* Board loading and tagged motion. The platform and revolving-sector logic
 * adapts GAME.C, Build Engine & Tools, copyright (c) 1993-1997 Ken Silverman.
 * See ../engine/BUILDLIC.TXT. Fate adds saved starts, doors and actor slots. */
/* The five compiler contexts implement this whole function. The default
 * is the ordinary loader. The others keep different register lifetimes
 * for the historical code layout. See tools/board_loader.py. */
#if defined(BOARD_CENTER)
#define initialize_destination destination_door_center
#elif defined(BOARD_PIVOT)
#define initialize_destination destination_pivot
#elif defined(BOARD_PLAYERS)
#define initialize_destination destination_players
#elif defined(BOARD_TAGS)
#define initialize_destination destination_tags
#endif

/* Watcom passes the fourth argument in ECX. The player uses its low word. */
#ifdef BOARD_TAGS
typedef long StartAngle;
#else
typedef short StartAngle;
#endif

#ifdef BOARD_PLAYERS
#define SLOT_INPUT volatile
#else
#define SLOT_INPUT
#endif

typedef unsigned long BoardWord;
typedef struct { BoardWord x, y, z; } BoardPosition;

#pragma pack(1)
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    unsigned char surfaces[22];
    short lotag, hitag, extra;
} Sector;

typedef struct {
    long x, y;
    short point2, nextwall, nextsector;
    unsigned char surface[12];
    short lotag, hitag, extra;
} Wall;

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;

typedef struct { unsigned char forward, strafe, turn; short buttons; } Input;
#pragma pack()
typedef char check_strides[sizeof(Sector) == 40 && sizeof(Wall) == 32 &&
                           sizeof(Sprite) == 44 && sizeof(Input) == 5 ? 1 : -1];

typedef struct { short id, active; } Door;
typedef struct { long x, y; } Center;
extern Door level_sector_ids[26][32];
extern Center level_sector_x[26][32];
extern short level_sector_count[];
extern char error_buffer[];
extern const char door_limit_message[], destination_map_extension[], modified_map_extension[];
extern const char numbered_board_extension[], custom_start_missing_board[];
extern const char default_start_missing_board[], level_names[][20];
extern char board_filename[];
extern signed char current_board;
extern short trigger_count, map_mode, button_latch_disabled, held_sprite;
extern short map_x, map_scale_or_y, player_sector[];
extern SLOT_INPUT short player_angle[];
extern SLOT_INPUT BoardWord player_x[], player_y[], player_z[], player_horizon[], frame_player_height[];
extern short actor_sprite_index[], sprite_actor_index[], player_sprite[];
extern short frame_previous_sector[], frame_old_angle[], board_state_7494c[], board_state_1cf6c[];
extern BoardWord board_state_62edc[], frame_old_x[], frame_old_y[], frame_old_z[];
extern BoardWord frame_old_horizon[], frame_old_height[];
extern short activation_sprite_count, board_state_7deca, activation_sprite_index[];
extern unsigned char activation_counter[];
extern short sintable[], connecthead, connectpoint2[];
extern short tilesizy[], numsectors, numwalls;
extern Sprite sprite[];
extern Sector sector[];
extern Wall wall[];
extern unsigned char message_length, board_state_3d02, input_mode;
extern long randomseed, animatecnt, numinterpolations;
extern long input_read_index, input_frame, event_write_index, received_write_index, event_read_index;
extern Input previous_local_input, previous_input[], frame_current_input[], current_input[];
extern short fountain_wall[], fountain_count[], slime_sound_count[];
extern short teleport_count, wall_pan_count, floor_pan_count, drag_count;
extern short swing_count, rotating_sector_count, subway_count, pan_sector_count, pan_wall_count;
extern short floor_pan_sectors[], teleport_sectors[], wall_pan_sectors[], pan_walls[];
extern short drag_dx[], drag_dy[], drag_sectors[];
extern long drag_min_x[], drag_min_y[], drag_max_x[], drag_max_y[], drag_z[];
extern short rotating_sectors[], rotating_angle[];
extern long rotating_x[], rotating_y[], rotating_wall_x[][16], rotating_wall_y[][16];

extern char *strcpy(char *, const char *);
#pragma aux strcpy parm [eax] [edx] value [eax] modify exact [eax edx];
extern char *strcat(char *, const char *);
#pragma aux strcat parm [eax] [edx] value [eax] modify exact [eax];
extern int sprintf(char *, const char *, ...);
#pragma aux sprintf parm caller [] value [eax] modify exact [eax edx];
extern int loadboard(const char *, SLOT_INPUT BoardWord *, SLOT_INPUT BoardWord *,
                    SLOT_INPUT BoardWord *, SLOT_INPUT short *, short *);
#pragma aux loadboard parm routine [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern void report_game_error(const char *);
#pragma aux report_game_error parm [eax] modify exact [eax];
extern void updatesector(BoardWord, BoardWord, short *);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void restore_board_actor_sprites(void);
#pragma aux restore_board_actor_sprites modify exact [eax];
extern int lookup_type_index(short);
#pragma aux lookup_type_index parm [eax] value [eax] modify exact [eax];
extern short spawn_sprite_at_position(short, const BoardPosition *, short);
#pragma aux spawn_sprite_at_position parm [eax] [edx] [ebx] value [ax] modify exact [eax ebx edx];
extern void set_sprite_motion(int, BoardWord, BoardWord, int, int, int, int);
#pragma aux set_sprite_motion parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void main_initialize_player(short);
#pragma aux main_initialize_player parm [eax] modify exact [eax];

extern void setinterpolation(long *);
#pragma aux setinterpolation parm [eax] modify exact [eax];
extern void register_pan_sector(int);
#pragma aux register_pan_sector parm [eax] modify exact [eax];
extern void init_crush_bank(int);
#pragma aux init_crush_bank parm [eax] modify exact [eax];
extern void activate_initial_crushers(int);
#pragma aux activate_initial_crushers parm [eax] modify exact [eax];

/* Empty identities constrain Watcom's register allocator. */
extern long keep_eax(long), keep_ebx(long), keep_edi(long), keep_esi(long);
#pragma aux keep_eax = parm [eax] value [eax] modify exact [];
#pragma aux keep_ebx = parm [ebx] value [ebx] modify exact [];
#pragma aux keep_edi = parm [edi] value [edi] modify exact [];
#pragma aux keep_esi = parm [esi] value [esi] modify exact [];
#ifdef BOARD_PLAYERS
extern BoardWord in_ebx(BoardWord), in_edx(BoardWord);
extern short in_ax(short), in_bx(short);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
#pragma aux in_bx = parm [bx] value [bx] modify exact [];
#endif

void initialize_destination(long, BoardWord, BoardWord, StartAngle, char);
#pragma aux initialize_destination parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void initialize_destination(long board_number, BoardWord start_x, BoardWord start_y,
                            StartAngle start_angle, char modified)
{
    short neighbor, first, end;
    long index, j;
#ifdef BOARD_PLAYERS
    long k, tile, tag;
    volatile long count;
#elif defined(BOARD_TAGS)
    long k, tile, tag;
#else
    long count, k, tile, tag;
#endif
    long minx, miny, maxx, maxy, center_x, center_y;
    short sprite_id;
    BoardPosition position;
    char suffix[8];
    union { BoardWord word; short half; } ignored_origin;

    message_length = 0;
    board_state_3d02 = 0;
    randomseed = 17;
    animatecnt = 0;
    input_mode = 0;

    for (index = 0; index < 4096; ++index) {
        sprite[index].hitag = 0;
        sprite[index].lotag = 0;
        sprite[index].extra = 0;
    }
    trigger_count = 0;
    strcpy(board_filename, level_names[current_board]);
    if (board_number == -1) {
        if (!modified) strcat(board_filename, destination_map_extension);
        else strcat(board_filename, modified_map_extension);
    } else {
        sprintf(suffix, numbered_board_extension, board_number);
        strcat(board_filename, suffix);
    }
    if (!modified)
        level_sector_count[current_board] = 0;

    if (start_x != 0 && start_y != 0) {
        /* All five outputs intentionally alias the same four-byte stack cell. */
        if (loadboard(board_filename, &ignored_origin.word, &ignored_origin.word,
                     &ignored_origin.word, &ignored_origin.half, &ignored_origin.half) == -1)
            report_game_error(custom_start_missing_board);
        player_x[0] = start_x;
        player_y[0] = start_y;
        player_angle[0] = (short)start_angle;
    } else {
        if (loadboard(board_filename, &player_x[0], &player_y[0], &player_z[0],
                     &player_angle[0], &player_sector[0]) == -1)
            report_game_error(default_start_missing_board);
    }
    if (board_number == -1)
        for (index = 0; index < 4096; index++)
            sprite[index].extra = 0;
    updatesector(player_x[0], player_y[0], &player_sector[0]);
    player_z[0] = sector[player_sector[0]].floorz - 8192UL;

    for (index = 0; index <= 500; ++index)
        actor_sprite_index[index] = -1;
    for (index = 0; index < 4096; ++index)
        sprite_actor_index[index] = -1;
    restore_board_actor_sprites();

    if (map_mode != 0) {
        sprite_id = (short)lookup_type_index(button_latch_disabled);
        position.x = player_x[0];
        position.y = player_y[0];
        position.z = player_z[0];
        sprite_id = spawn_sprite_at_position(sprite_id, &position, player_sector[0]);
        /* Use unsigned shifts for negative sine values, reusing the position storage. */
        held_sprite = sprite_id;
        position.x = (BoardWord)sintable[((unsigned)player_angle[0] + 512U) & 2047U] << 9;
        position.y = (BoardWord)sintable[player_angle[0] & 2047] << 9;
        set_sprite_motion(sprite_id, position.x, position.y, 0, 1024, 1024, 0);
        map_x = 0;
        map_scale_or_y = 0;
    }

    /* The first iteration copies slot zero to itself. The player-copy context keeps
     * the original loads between stores even for the shared fields. */
    index = 0;
    /* An explicit bottom test preserves Watcom's backward JL. */
    goto mirror_check;
mirror_player:
    {
#ifdef BOARD_PLAYERS
        BoardWord x, y, z, horizon, extra, zero;
        short angle, saved_angle, sector;

        ++index;
        x = in_edx(player_x[0]);
        angle = in_bx(player_angle[0]);
        player_sprite[index - 1] = -1;
        player_x[index - 1] = x;
        player_angle[index - 1] = angle;
        y = in_edx(player_y[0]);
        sector = in_bx(player_sector[0]);
        saved_angle = in_ax(player_angle[0]);
        player_sector[index - 1] = sector;
        frame_previous_sector[index - 1] = sector;
        zero = in_ebx(0);
        player_y[index - 1] = y;
        board_state_62edc[index - 1] = zero;

        x = in_ebx(player_x[0]);
        frame_old_angle[index - 1] = saved_angle;
        frame_old_x[index - 1] = x;
        y = in_ebx(player_y[0]);
        z = in_edx(player_z[0]);
        frame_old_y[index - 1] = y;
        horizon = in_ebx(player_horizon[0]);
        player_z[index - 1] = z;
        frame_old_horizon[index - 1] = horizon;
        extra = in_ebx(frame_player_height[0]);
        frame_old_z[index - 1] = z;
        frame_old_height[index - 1] = extra;
#else
        ++index;
        player_sprite[index - 1] = -1;
        player_x[index - 1] = player_x[0];
        player_angle[index - 1] = player_angle[0];
        player_sector[index - 1] = player_sector[0];
        frame_previous_sector[index - 1] = player_sector[0];
        player_y[index - 1] = player_y[0];
        board_state_62edc[index - 1] = 0;
        frame_old_angle[index - 1] = player_angle[0];
        frame_old_x[index - 1] = player_x[0];
        frame_old_y[index - 1] = player_y[0];
        player_z[index - 1] = frame_old_z[index - 1] = player_z[0];
        frame_old_horizon[index - 1] = player_horizon[0];
        frame_old_height[index - 1] = frame_player_height[0];
#endif
    }
mirror_check:
    if (index < 16) goto mirror_player;

    input_read_index = 0;
    input_frame = 0;
    event_write_index = 0;
    received_write_index = 0;
    event_read_index = 0;
    numinterpolations = 0;
    previous_local_input.forward = previous_local_input.strafe = previous_local_input.turn =
        previous_local_input.buttons = 0;
    for (index = 0; index < 16; index++) {
        current_input[index].forward = frame_current_input[index].forward = previous_input[index].forward = 0;
        current_input[index].strafe = frame_current_input[index].strafe = previous_input[index].strafe = 0;
        current_input[index].turn = frame_current_input[index].turn = previous_input[index].turn = 0;
        current_input[index].buttons = frame_current_input[index].buttons = previous_input[index].buttons = 0;
    }
    for (index = 0; index < 16; index++) {
        fountain_wall[index] = -1;
        fountain_count[index] = 0;
    }
    /* The original uses the index after the loop, i.e. slot 16. */
    slime_sound_count[index] = 0;
    teleport_count = 0;
    wall_pan_count = 0;
    floor_pan_count = 0;
    drag_count = 0;
    swing_count = 0;
    rotating_sector_count = 0;
    subway_count = 0;
    pan_sector_count = 0;

    for (index = 0; index < numsectors; index++) {
        switch (sector[index].lotag) {
        case 6: case 7: case 8: case 16:
        case 61: case 62: case 63:
        case 71: case 72: case 73:
        case 81: case 82: case 83:
        case 161: case 162: case 163:
            if (modified)
                break;
            ++level_sector_count[current_board];
            if ((long)level_sector_count[current_board] > 31) {
                sprintf(error_buffer, door_limit_message, current_board);
                report_game_error(error_buffer);
            }
            level_sector_ids[current_board][level_sector_count[current_board]].id = index;
            level_sector_ids[current_board][level_sector_count[current_board]].active = 0;
            first = sector[index].wallptr;
            end = first + sector[index].wallnum;
            center_x = 0;
            center_y = 0;
            for (j = first; j < end; ++j) {
                center_x += wall[j].x;
                center_y += wall[j].y;
            }
#if !defined(BOARD_PLAYERS) && !defined(BOARD_PIVOT) && !defined(BOARD_TAGS)
#ifdef BOARD_CENTER
            count = keep_eax(end - first);
#else
            count = end - first;
#endif
            center_x /= count;
            center_y /= count;
            count = level_sector_count[current_board];
            level_sector_x[current_board][count].x = center_x;
            level_sector_x[current_board][count].y = center_y;
#else
            center_x /= end - first;
            center_y /= end - first;
            level_sector_x[current_board][level_sector_count[current_board]].x = center_x;
            level_sector_x[current_board][level_sector_count[current_board]].y = center_y;
#endif
            break;

        case 4:
            floor_pan_sectors[floor_pan_count++] = index;
            break;
        case 10:
            teleport_sectors[teleport_count++] = index;
            break;
        case 11:
            wall_pan_sectors[wall_pan_count++] = index;
            break;

        case 12:
            /* Moving sectors require a wall tagged 3. The last such
             * wall determines direction on each axis. */
#if defined(BOARD_PLAYERS) || defined(BOARD_PIVOT)
            minx = keep_edi(0x7fffffff);
#else
            minx = 0x7fffffff;
#endif
            miny = 0x7fffffff;
            maxx = 0x80000000;
            maxy = 0x80000000;
            first = sector[index].wallptr;
            end = first + sector[index].wallnum;
            for (j = first; j < end; j++) {
                if (wall[j].x < minx) minx = wall[j].x;
                if (wall[j].y < miny) miny = wall[j].y;
                if (wall[j].x > maxx) maxx = wall[j].x;
                if (wall[j].y > maxy) maxy = wall[j].y;
                if ((long)wall[j].lotag == 3) k = j;
            }
            if (wall[k].x == minx) drag_dx[drag_count] = -16;
            if (wall[k].y == miny) drag_dy[drag_count] = -16;
            if (wall[k].x == maxx) drag_dx[drag_count] = 16;
            if (wall[k].y == maxy) drag_dy[drag_count] = 16;
            neighbor = wall[first].nextsector;
            drag_min_x[drag_count] = 0x7fffffff;
            drag_min_y[drag_count] = 0x7fffffff;
            drag_max_x[drag_count] = 0x80000000;
            drag_max_y[drag_count] = 0x80000000;
            first = sector[neighbor].wallptr;
            end = first + sector[neighbor].wallnum;
            for (j = first; j < end; j++) {
                if (wall[j].x < drag_min_x[drag_count]) drag_min_x[drag_count] = wall[j].x;
                if (wall[j].y < drag_min_y[drag_count]) drag_min_y[drag_count] = wall[j].y;
                if (wall[j].x > drag_max_x[drag_count]) drag_max_x[drag_count] = wall[j].x;
                if (wall[j].y > drag_max_y[drag_count]) drag_max_y[drag_count] = wall[j].y;
                setinterpolation(&sector[neighbor].floorz);
                setinterpolation(&wall[j].x);
                setinterpolation(&wall[j].y);
                setinterpolation(&wall[wall[j].nextwall].x);
                setinterpolation(&wall[wall[j].nextwall].y);
            }
            drag_min_x[drag_count] += wall[sector[index].wallptr].x - minx;
            drag_min_y[drag_count] += wall[sector[index].wallptr].y - miny;
            drag_max_x[drag_count] -= maxx - wall[sector[index].wallptr].x;
            drag_max_y[drag_count] -= maxy - wall[sector[index].wallptr].y;
            drag_z[drag_count] = sector[index].floorz;
            drag_sectors[drag_count++] = index;
            break;

        case 14:
            first = sector[index].wallptr;
            end = first + sector[index].wallnum;
#if defined(BOARD_CENTER) || defined(BOARD_PLAYERS)
            minx = miny = 0;
#else
            minx = 0;
            miny = 0;
#endif
            for (j = first; j < end; ++j) {
                minx += wall[j].x;
                miny += wall[j].y;
            }
#if defined(BOARD_CENTER) || defined(BOARD_PIVOT)
            count = keep_eax(end - first);
            rotating_x[rotating_sector_count] = minx / keep_ebx(count);
            rotating_y[rotating_sector_count] = miny / keep_edi(count);
#elif defined(BOARD_TAGS)
            rotating_x[rotating_sector_count] = minx / (end - first);
            rotating_y[rotating_sector_count] = miny / (end - first);
#else
            count = end - first;
            rotating_x[rotating_sector_count] = minx / count;
            rotating_y[rotating_sector_count] = miny / count;
#endif
            k = 0;
            for (j = first; j < end; ++j) {
                rotating_wall_x[rotating_sector_count][k] = wall[j].x;
                rotating_wall_y[rotating_sector_count][k] = wall[j].y;
                setinterpolation(&wall[j].x);
                setinterpolation(&wall[j].y);
                setinterpolation(&wall[wall[j].nextwall].x);
                setinterpolation(&wall[wall[j].nextwall].y);
                ++k;
            }
            rotating_sectors[rotating_sector_count] = index;
#if defined(BOARD_PIVOT) || defined(BOARD_TAGS)
            rotating_angle[rotating_sector_count++] = 0;
#else
            rotating_angle[rotating_sector_count] = 0;
            ++rotating_sector_count;
#endif
            break;
        }
        tag = sector[index].lotag;
        if (tag >= 18 && tag <= 29)
            register_pan_sector(index);
    }
    init_crush_bank(current_board);
    activate_initial_crushers(current_board);

    pan_wall_count = 0;
    for (index = 0; index < numwalls; index++)
        if ((long)wall[index].lotag == 1)
            pan_walls[pan_wall_count++] = index;

    if (!modified) {
        for (index = 0; index < 4096; ++index) {
            if ((long)(short)(sprite[index].lotag & 255) == 100) {
                sprite[index].z -= sprite[index].yrepeat * tilesizy[sprite[index].picnum] * 2;
                sprite[index].cstat = (long)sprite[index].cstat | 0x181L;
            }
        }
    }
#ifdef BOARD_TAGS
    board_state_7deca = activation_sprite_count = keep_ebx(0);
#else
    activation_sprite_count = 0;
    board_state_7deca = 0;
#endif
    for (index = 0; index < 4096; ++index) {
        tile = sprite[index].picnum;
        if (tile >= 934 && tile <= 937) {
#ifdef BOARD_TAGS
            activation_sprite_count = keep_esi(activation_sprite_count + 1);
#else
            ++activation_sprite_count;
#endif
            activation_sprite_index[activation_sprite_count] = (short)index;
            activation_counter[activation_sprite_count] = 0;
        }
        tag = (short)(sprite[index].hitag & 255);
        if (tag >= 1 && tag <= 15)
            board_state_7494c[tag] = (short)index;
        tag = (short)(sprite[index].lotag & 255);
        if (tag == 3) {
            board_state_1cf6c[board_state_7deca++] = (short)index;
        }
    }
    for (index = connecthead; index >= 0; index = connectpoint2[index])
        main_initialize_player((short)index);
}
