/* Prepare the initial map and player slots. The platform and revolving
 * sector logic adapts GAME.C, Build Engine & Tools, copyright (c) 1993-1997
 * Ken Silverman. See ../engine/BUILDLIC.TXT.
 *
 * Each build compiles the entire function. The alternate entry names let
 * the verifier check the original ABI and the different Watcom register
 * lifetimes independently. See tools/board_setup.py for placements. */
#if defined(SETUP_SLOTS)
#define prepare_loaded_board setup_slots
#elif defined(SETUP_DEPTH)
#define prepare_loaded_board setup_depth
#elif defined(SETUP_WALLS)
#define prepare_loaded_board setup_walls
#elif defined(SETUP_CENTER)
#define prepare_loaded_board setup_center
#elif defined(SETUP_MODE)
#define prepare_loaded_board setup_mode
#elif defined(SETUP_HEIGHT)
#define prepare_loaded_board setup_height
#elif defined(SETUP_ANGLE)
#define prepare_loaded_board setup_angle
#endif

#if defined(SETUP_SLOTS) || defined(SETUP_MODE)
#define ORDER_SLOTS
#define SLOT_ORDER volatile
#else
#define SLOT_ORDER
#endif
#if defined(SETUP_WALLS) || defined(SETUP_CENTER)
#define STEP_WALL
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
    BoardPosition position;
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
extern signed char current_board;
extern short player_sector[], player_angle[];
extern BoardWord player_x[], player_y[], player_z[], player_horizon[];
extern short actor_sprite_index[], sprite_actor_index[];
extern short board_state_7494c[], board_state_1cf6c[];
extern BoardWord frame_old_x[], frame_old_y[], frame_old_z[], frame_old_horizon[], frame_old_height[];
extern short frame_old_angle[];
extern short activation_sprite_count, board_state_7deca, activation_sprite_index[];
extern unsigned char activation_counter[];
extern short connecthead;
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

extern int sprintf(char *, const char *, ...);
#pragma aux sprintf parm caller [] value [eax] modify exact [eax edx];
extern int loadboard(const char *, BoardWord *, BoardWord *, BoardWord *, short *, short *);
#pragma aux loadboard parm routine [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern void report_game_error(const char *);
#pragma aux report_game_error parm [eax] modify exact [eax];
extern void restore_board_actor_sprites(void);
#pragma aux restore_board_actor_sprites modify exact [eax];
extern void setinterpolation(long *);
#pragma aux setinterpolation parm [eax] modify exact [eax];
extern void register_pan_sector(int);
#pragma aux register_pan_sector parm [eax] modify exact [eax];
extern void init_crush_bank(int);
#pragma aux init_crush_bank parm [eax] modify exact [eax];
extern void activate_initial_crushers(int);
#pragma aux activate_initial_crushers parm [eax] modify exact [eax];

extern const char board_not_found_message[], board_door_limit_message[];
extern int selection, second_player_selection;
extern SLOT_ORDER BoardWord status_right_tenths[], board_state_630bc[], board_state_62edc[];
extern SLOT_ORDER BoardWord frame_player_height[];
#ifdef SETUP_ANGLE
extern volatile unsigned char player_mode[];
#else
extern unsigned char player_mode[];
#endif
extern short frame_previous_sector[], player_sprite[], status_minimum_width;
extern short board_state_6304c[], board_state_6317c[];
extern long xdim;
extern BoardPosition frame_sprite_positions[];
extern long actor_clock, last_tick, rotate_saved_clock, startofdynamicinterpolations;

extern void initialize_board_sprite_state(void);
#pragma aux initialize_board_sprite_state modify exact [eax];
extern void finalize_board_state(long);
#pragma aux finalize_board_state parm [eax] modify exact [eax];
extern void uninitmultiplayers(void), shutdown_step_b(void), shutdown_step_d(void);
extern void shutdown_step_e(void), uninitengine(void), uninitgroupfile(void);
extern int printf(const char *, ...);
extern void exit(int);
#pragma aux uninitmultiplayers modify exact [eax];
#pragma aux shutdown_step_b modify exact [eax];
#pragma aux shutdown_step_d modify exact [eax];
#pragma aux shutdown_step_e modify exact [eax];
#pragma aux uninitengine modify exact [eax];
#pragma aux uninitgroupfile modify exact [eax];
#pragma aux printf parm caller [] value [eax] modify exact [eax edx];
#pragma aux exit parm [eax] modify exact [eax];
extern void set_video_mode(int);
#pragma aux set_video_mode = "int 10h" parm [eax] modify exact [eax];
extern void copybuf(const void *, void *, int);
#if defined(SETUP_DEPTH) || defined(SETUP_MODE)
#pragma aux copybuf = "rep movsd" parm [esi] [edi] [ecx] modify exact [eax ecx esi edi];
#else
#pragma aux copybuf = "rep movsd" parm [esi] [edi] [ecx] modify exact [ecx esi edi];
#endif

/* These identity constraints select registers and emit no instructions. */
extern long use_eax(long);
#pragma aux use_eax = parm [eax] value [eax] modify exact [];
extern long use_ebx(long);
#pragma aux use_ebx = parm [ebx] value [ebx] modify exact [];
extern long use_ecx(long);
#ifdef SETUP_SLOTS
#pragma aux use_ecx = parm [ecx] value [ecx] modify exact [ecx];
#else
#pragma aux use_ecx = parm [ecx] value [ecx] modify exact [];
#endif
extern long use_edx(long);
#pragma aux use_edx = parm [edx] value [edx] modify exact [];
extern long use_esi(long);
#pragma aux use_esi = parm [esi] value [esi] modify exact [];
extern long use_edi(long);
#pragma aux use_edi = parm [edi] value [edi] modify exact [];
extern short use_bx(short);
#pragma aux use_bx = parm [bx] value [bx] modify exact [];
extern short use_di(short);
#pragma aux use_di = parm [di] value [di] modify exact [];
extern unsigned char use_ch(unsigned char);
#pragma aux use_ch = parm [ch] value [ch] modify exact [];

extern short use_si(short);
#pragma aux use_si = parm [si] value [si] modify exact [];

void prepare_loaded_board(const char *);
#pragma aux prepare_loaded_board parm [eax] modify exact [eax];
void prepare_loaded_board(const char *path)
{
    short neighbor, first, end;
    long index, j, k, tile, tag;
#if !defined(SETUP_WALLS) && !defined(SETUP_HEIGHT) && !defined(SETUP_CENTER)
    long starting_status;
#endif
    long minx, miny, maxx, maxy, center_x, center_y;

    message_length = 0;
    board_state_3d02 = 0;
    randomseed = 17;
    animatecnt = 0;
    selection = 0;
    second_player_selection = 0;
    input_mode = 0;
    for (index = 0; index < 4096; ++index) {
        sprite[index].hitag = 0;
        sprite[index].lotag = 0;
        sprite[index].extra = 0;
    }
    if (loadboard(path, &player_x[0], &player_y[0], &player_z[0],
                 &player_angle[0], &player_sector[0]) == -1) {
        uninitmultiplayers();
        shutdown_step_b();
        shutdown_step_d();
        shutdown_step_e();
        uninitengine();
        uninitgroupfile();
        set_video_mode(3);
        printf(board_not_found_message);
        exit(0);
    }
    for (index = 0; index < 4096; ++index)
        sprite[index].extra = 0;
    for (index = 0; index <= 500; ++index)
        actor_sprite_index[index] = -1;
    for (index = 0; index < 4096; ++index)
        sprite_actor_index[index] = -1;
    restore_board_actor_sprites();
#if !defined(SETUP_WALLS) && !defined(SETUP_HEIGHT) && !defined(SETUP_CENTER)
    starting_status = use_esi(1000);
#endif

    for (index = 0; index < 16; ++index) {
#ifdef SETUP_DEPTH
        BoardWord z;
#endif
#ifdef ORDER_SLOTS
        long x, height, zero;
        short angle;
#ifdef SETUP_MODE
        unsigned char mode;
#endif
        height = use_edi(768);
        x = use_edx(player_x[0]);
        angle = use_bx(player_angle[0]);
        zero = use_ecx(0);
        status_right_tenths[use_eax(index)] = starting_status;
        player_x[use_eax(index)] = x;
#ifdef SETUP_MODE
        mode = use_ch(3);
        board_state_62edc[use_eax(index)] = 0;
#endif
        player_angle[use_eax(index)] = angle;
        board_state_630bc[use_eax(index)] = zero;
        frame_player_height[use_eax(index)] = height;
#ifndef SETUP_MODE
        board_state_62edc[use_eax(index)] = 0;
#endif
#elif defined(SETUP_CENTER)
        status_right_tenths[index] = use_esi(1000);
        player_x[index] = use_edx(player_x[0]);
        player_angle[index] = use_bx(player_angle[0]);
        board_state_630bc[index] = use_ecx(0);
        frame_player_height[index] = use_edi(768);
        board_state_62edc[index] = 0;
#else
#if defined(SETUP_WALLS) || defined(SETUP_HEIGHT)
        status_right_tenths[index] = 1000;
#else
        status_right_tenths[index] = starting_status;
#endif
        player_x[index] = player_x[0];
        player_angle[index] = player_angle[0];
        board_state_630bc[index] = 0;
#if defined(SETUP_HEIGHT) || defined(SETUP_WALLS)
        frame_player_height[index] = use_edi(768);
#else
        frame_player_height[index] = 768;
#endif
        board_state_62edc[index] = 0;
#endif
#ifdef SETUP_CENTER
        player_y[index] = use_edx(player_y[0]);
#else
        player_y[index] = player_y[0];
#endif
        player_sector[index] = player_sector[0];
        frame_previous_sector[index] = player_sector[0];
#ifdef SETUP_MODE
        player_mode[index] = mode;
#elif defined(SETUP_SLOTS) || defined(SETUP_DEPTH)
        player_mode[index] = use_ch(3);
#else
        player_mode[index] = 3;
#endif
        player_horizon[index] = 100;
#if defined(ORDER_SLOTS) || defined(SETUP_DEPTH)
        player_sprite[index] = use_di(-1);
#else
        player_sprite[index] = -1;
#endif
        status_minimum_width = (short)xdim + 1;
#ifdef SETUP_DEPTH
        z = use_edx(player_z[0]);
        frame_old_x[index] = use_ebx(player_x[0]);
        player_z[index] = z;
#else
        frame_old_x[index] = player_x[0];
        player_z[index] = player_z[0];
#endif
        frame_old_y[index] = player_y[0];
        board_state_6304c[index] = 0;
        frame_old_z[index] = player_z[0];
        board_state_6317c[index] = 0;
        frame_old_horizon[index] = player_horizon[0];
        frame_old_height[index] = frame_player_height[0];
        frame_old_angle[index] = player_angle[0];
    }

    input_read_index = 0;
    input_frame = 0;
    event_write_index = 0;
    received_write_index = 0;
    event_read_index = 0;
    numinterpolations = 0;
    initialize_board_sprite_state();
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
            ++level_sector_count[current_board];
            if ((long)level_sector_count[current_board] > 31) {
                sprintf(error_buffer, board_door_limit_message, current_board);
                report_game_error(error_buffer);
            }
            level_sector_ids[current_board][level_sector_count[current_board]].id = index;
            first = sector[index].wallptr;
            end = first + sector[index].wallnum;
            center_x = 0;
            center_y = 0;
            for (j = first; j < end; ++j) {
                center_x += wall[j].x;
                center_y += wall[j].y;
            }
            center_x /= end - first;
            center_y /= end - first;
            level_sector_x[current_board][level_sector_count[current_board]].x = center_x;
            level_sector_x[current_board][level_sector_count[current_board]].y = center_y;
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
            /* The tag 3 wall determines which way the platform moves. */
            minx = 0x7fffffff;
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
            minx = miny = 0;
            for (j = first; j < end; ++j) {
                minx += wall[j].x;
                miny += wall[j].y;
            }
            rotating_x[rotating_sector_count] = minx / (end - first);
            rotating_y[rotating_sector_count] = miny / (end - first);
            k = 0;
            for (j = first; j < end; ++j) {
                rotating_wall_x[rotating_sector_count][k] = wall[j].x;
                rotating_wall_y[rotating_sector_count][k] = wall[j].y;
                setinterpolation(&wall[j].x);
                setinterpolation(&wall[j].y);
                setinterpolation(&wall[wall[j].nextwall].x);
                setinterpolation(&wall[wall[j].nextwall].y);
#ifdef STEP_WALL
                k = use_ebx(k + 1);
#else
                ++k;
#endif
            }
            rotating_sectors[rotating_sector_count] = index;
#ifdef STEP_WALL
            rotating_angle[rotating_sector_count++] = 0;
#elif defined(SETUP_ANGLE)
            rotating_angle[rotating_sector_count] = use_ecx(0);
            rotating_sector_count = use_esi(rotating_sector_count + 1);
#elif defined(SETUP_MODE)
            rotating_angle[rotating_sector_count] = 0;
            rotating_sector_count = use_si(rotating_sector_count + 1);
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

    {
        for (index = 0; index < 4096; ++index) {
            if ((long)(short)(sprite[index].lotag & 255) == 100) {
                sprite[index].position.z -= sprite[index].yrepeat * tilesizy[sprite[index].picnum] * 2;
                sprite[index].cstat = (long)sprite[index].cstat | 0x181L;
            }
        }
    }
    activation_sprite_count = 0;
    board_state_7deca = 0;
    for (index = 0; index < 4096; ++index) {
        tile = sprite[index].picnum;
        if (tile >= 934 && tile <= 937) {
#ifdef SETUP_SLOTS
            activation_sprite_count = use_bx(activation_sprite_count + 1);
#elif defined(SETUP_ANGLE)
            activation_sprite_count = use_ebx(activation_sprite_count + 1);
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
    /* Copy only the three position words with Build's copybuf intrinsic. */
#ifdef SETUP_DEPTH
    for (index = 4095; index >= 0; index = use_eax(index - 1))
#else
    for (index = 4095; index >= 0; --index)
#endif
#ifdef SETUP_ANGLE
        copybuf(&sprite[use_esi(index)], &frame_sprite_positions[index], 3);
#else
        copybuf(&sprite[index], &frame_sprite_positions[index], 3);
#endif
    finalize_board_state(player_sector[connecthead]);
    actor_clock = 0;
    last_tick = 0;
    rotate_saved_clock = 0;
    startofdynamicinterpolations = numinterpolations;
}
