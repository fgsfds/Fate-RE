/* Packed Build data layouts: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT.
   Game logic reconstructed from board_environment_update.asm. Only verified trigger
   sections are linked; later stages remain compiler context. Uncertain board-table
   names retain their DS offsets. */

#pragma pack(push, 1)
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat, ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    unsigned char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    unsigned char floorpal, floorxpanning, floorypanning, visibility, filler;
    short lotag, hitag, extra;
} Sector;

typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} Wall;

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum;
    unsigned short ang;
    short owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
#pragma pack(pop)

typedef char sector_size[sizeof(Sector) == 40 ? 1 : -1];
typedef char wall_size[sizeof(Wall) == 32 ? 1 : -1];
typedef char sprite_size[sizeof(Sprite) == 44 ? 1 : -1];

extern Sector sectors[];
extern Wall walls[];
extern Sprite sprite[];
extern short first_player, next_player[], player_sector[], previous_player_sector[];
extern short player_angle[], board_state_62f2c[];
extern short sector_sprite_head[], next_sprite_in_sector[], sintable[];
extern long player_x[], player_y[], player_z[], actor_clock;
extern signed char current_board;

extern char board_state_538[];
extern short board_state_7debc, board_state_7debe, board_state_7dec0;
extern short board_state_7dec2, board_state_7dec4, board_state_7dec6;
extern short board_state_7deca, board_state_7decc, board_state_7dece;
extern short board_state_1bab4[], board_state_1babc[], board_state_1bafc[];
extern short board_state_1bb3c[][5], board_state_1bc7c[], board_state_1bcbc[];
extern short board_state_1bd1c[][128], board_state_1c12c[], board_state_1c3fc[];
extern short board_state_1cc3c[], board_state_1cc44[], board_state_1cc4c[];
extern short board_state_1cc6c[], board_state_1cc8c[], board_state_1ccac[];
extern short board_state_1ceec[], board_state_1cf6c[], board_state_1d08c[];
extern short board_state_1d10c[];
extern long board_state_1a204[], board_state_1a214[], board_state_1a224[];
extern long board_state_1ba34[], board_state_1ba84[], board_state_1ba94[];
extern long board_state_1baa4[], board_state_1bcfc[], board_state_1bd0c[];
extern long board_state_1c11c[], board_state_1c16c[], board_state_1c17c[][8];
extern long board_state_1c1fc[][16], board_state_1c2fc[][16];
extern long board_state_1c43c[][8], board_state_1c83c[][8], board_state_1cd2c[];
extern long board_state_1cdec[], board_state_1ce2c[], board_state_1ce6c[];
extern long board_state_1ceac[];

extern void dispatch_hit_event(int tag);
#pragma aux dispatch_hit_event parm [eax] modify exact [eax];
extern int classify_sector_hit(int sector);
#pragma aux classify_sector_hit parm [eax] value [eax] modify exact [eax];
extern void handle_board_sector_event(int board, int sector);
#pragma aux handle_board_sector_event parm [eax] [edx] modify exact [eax edx];
extern void sub_2e9ec(int sprite_index);
#pragma aux sub_2e9ec parm [eax] modify exact [eax];
extern int sub_2f3ce(int sector, int other_sector);
#pragma aux sub_2f3ce parm [eax] [edx] value [eax] modify exact [eax edx];
extern void sub_3452a(long *coordinate);
#pragma aux sub_3452a parm [eax] modify exact [eax];
extern unsigned long krand(void);
#pragma aux krand value [eax] modify exact [eax];
extern void play_positioned_sound(const char *, int, int, long *, long *, int);
#pragma aux play_positioned_sound parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern int sub_4c0c7(long x, long y, int wall_index, int radius);
#pragma aux sub_4c0c7 parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern void set_sprite_position(int sprite_index, long x, long y, long z);
#pragma aux set_sprite_position parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void dragpoint(int wall_index, long x, long y);
#pragma aux dragpoint parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];
extern void rotate_point(long, long, long, long, int, long *, long *);
#pragma aux rotate_point parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

void update_board_environment(void);
#pragma aux update_board_environment modify exact [eax];

/* The DOS target uses 32-bit long, signed arithmetic right shift, and
   narrowing to the low representation bits. Wrap coordinate arithmetic. */
#define ADD32(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define SUB32(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))

#ifndef TRIGGER_ONLY
#define HINGE_ROTATE_WALLS() \
    for (wall_index = 1; wall_index <= 3; ++wall_index) { \
        Wall *point = &walls[board_state_1bb3c[index][wall_index]]; \
        rotate_point(board_state_1c43c[index][0], board_state_1c83c[index][0], \
                     board_state_1c43c[index][wall_index], board_state_1c83c[index][wall_index], \
                     board_state_1c12c[index], &point->x, &point->y); \
    }
#define HINGE_STOP_SOUND() \
    play_positioned_sound(board_state_538, 0xf00 + (krand() & 0x1ff), 0x100, \
                          &board_state_1c43c[index][0], &board_state_1c83c[index][0], 0)
#define ATTACH_CURRENT_PLAYER_SPRITE() \
    set_sprite_position(board_state_62f2c[player], player_x[player], player_y[player], \
                        ADD32(player_z[player], 0x2000)); \
    sprite[board_state_62f2c[player]].ang = player_angle[player]
#endif

/* The engine supplies valid board map indices, counts, linked lists, and
   wall ranges. The callback boundary allows map/player state to change. */
void update_board_environment(void)
{
    short player;
    long lotag;
#ifndef TRIGGER_ONLY
    int index, wall_index, pass, counter;
    short sector_num, first_wall, end_wall, original_angle, linked_sprite;
    long delta, original_speed, speed, rotation_x, rotation_y;
#endif

    for (player = first_player; player >= 0; player = next_player[player]) {
        lotag = sectors[player_sector[player]].lotag;
        if (lotag == 1) {
            dispatch_hit_event((short)(sectors[player_sector[player]].hitag & 0xff));
            /* Dispatch can move the player. Reset the post-call sector. */
            sectors[player_sector[player]].lotag = 0;
            *(unsigned char *)&sectors[player_sector[player]].hitag = 0;
        }
        lotag = sectors[player_sector[player]].lotag;
        if (lotag == 2 && player_sector[player] != previous_player_sector[player])
            dispatch_hit_event((short)(sectors[player_sector[player]].hitag & 0xff));
        if (player_sector[player] != previous_player_sector[player] &&
            classify_sector_hit(player_sector[player]) == 1)
            handle_board_sector_event(current_board, player_sector[player]);
    }
#ifndef TRIGGER_ONLY
    /* Pulse floor, ceiling, and wall shades. */
    for (index = 0; index < board_state_7dece; ++index) {
        sector_num = board_state_1ccac[index];
        delta = (actor_clock & 127) >> 2;
        if (delta >= 16)
            delta = 31 - delta;
        sectors[sector_num].ceilingshade = (signed char)delta;
        sectors[sector_num].floorshade = (signed char)delta;
        first_wall = sectors[sector_num].wallptr;
        end_wall = (short)(first_wall + sectors[sector_num].wallnum);
        for (wall_index = first_wall; wall_index < end_wall; ++wall_index)
            walls[wall_index].shade = (signed char)delta;
    }

    for (player = first_player; player >= 0; player = next_player[player]) {
        if (sectors[player_sector[player]].lotag == 10 &&
            player_sector[player] != previous_player_sector[player]) {
            sub_2e9ec(board_state_62f2c[player]);
            linked_sprite = board_state_62f2c[player];
            player_x[player] = sprite[linked_sprite].x;
            player_y[player] = sprite[linked_sprite].y;
            player_z[player] = sprite[linked_sprite].z;
            player_angle[player] = (short)sprite[linked_sprite].ang;
            sprite[linked_sprite].z = ADD32(player_z[player], 0x2000);
            player_sector[player] = sprite[linked_sprite].sectnum;
        }
    }

    for (index = 0; index < board_state_7dec4; ++index) {
        sector_num = board_state_1cc8c[index];
        first_wall = sectors[sector_num].wallptr;
        end_wall = (short)(first_wall + sectors[sector_num].wallnum);
        for (wall_index = first_wall; wall_index < end_wall; ++wall_index)
            walls[wall_index].xpanning = (unsigned char)(actor_clock >> 2);
    }
    for (index = 0; index < board_state_7decc; ++index)
        walls[board_state_1ceec[index]].ypanning = (unsigned char)~(unsigned long)actor_clock;
    for (index = 0; index < board_state_7deca; ++index) {
        Sprite *target = &sprite[board_state_1cf6c[index]];
        target->ang = (unsigned short)(target->ang + 12);
        ((unsigned char *)&target->ang)[1] &= 7;
    }
    for (index = 0; index < board_state_7dec2; ++index) {
        unsigned char pan = (unsigned char)(actor_clock >> 2);
        sector_num = board_state_1d08c[index];
        sectors[sector_num].floorxpanning = pan;
        sectors[sector_num].floorypanning = pan;
    }

    /* Move sector walls and carry each player whose sector matches. */
    for (index = 0; index < board_state_7dec6; ++index) {
        sector_num = board_state_1d10c[index];
        first_wall = sectors[sector_num].wallptr;
        end_wall = (short)(first_wall + sectors[sector_num].wallnum);
        if (ADD32(walls[first_wall].x, board_state_1cc4c[index]) < board_state_1ce2c[index])
            board_state_1cc4c[index] = 16;
        if (ADD32(walls[first_wall].y, board_state_1cc6c[index]) < board_state_1ceac[index])
            board_state_1cc6c[index] = 16;
        if (ADD32(walls[first_wall].x, board_state_1cc4c[index]) > board_state_1cdec[index])
            board_state_1cc4c[index] = -16;
        if (ADD32(walls[first_wall].y, board_state_1cc6c[index]) > board_state_1ce6c[index])
            board_state_1cc6c[index] = -16;
        for (wall_index = first_wall; wall_index < end_wall; ++wall_index)
            dragpoint(wall_index, ADD32(walls[wall_index].x, board_state_1cc4c[index]),
                      ADD32(walls[wall_index].y, board_state_1cc6c[index]));
        sectors[sector_num].floorz =
            ADD32(board_state_1cd2c[index],
                  sintable[((unsigned long)actor_clock << 4) & 2047] >> 3);
        for (player = first_player; player >= 0; player = next_player[player]) {
            if (player_sector[player] == sector_num) {
                player_x[player] = ADD32(player_x[player], board_state_1cc4c[index]);
                player_y[player] = ADD32(player_y[player], board_state_1cc6c[index]);
                ATTACH_CURRENT_PLAYER_SPRITE();
            }
        }
    }

    /* Rotate a hinge, back off on player collisions, then update idle points. */
    for (index = 0; index < board_state_7debe; ++index) {
        if (board_state_1bafc[index] != 0) {
            original_angle = board_state_1c12c[index];
            for (pass = 0; pass < 12; ++pass) {
                board_state_1c12c[index] =
                    (short)((board_state_1c12c[index] + board_state_1bafc[index]) & 2047);
                if (board_state_1c12c[index] == board_state_1bcbc[index]) {
                    HINGE_STOP_SOUND();
                    board_state_1bafc[index] = 0;
                }
                if (board_state_1c12c[index] == board_state_1babc[index])
                    board_state_1bafc[index] = board_state_1c12c[index] ^ board_state_1babc[index];
            }
            HINGE_ROTATE_WALLS()
            if (board_state_1bafc[index] != 0) {
                for (player = first_player; player >= 0; player = next_player[player]) {
                    if (player_sector[player] != board_state_1bc7c[index] &&
                        sub_2f3ce(player_sector[player], board_state_1bc7c[index]) != 1)
                        continue;
                    for (counter = 256; counter > 0; --counter) {
                        int first = board_state_1c3fc[index] > 0;
                        for (wall_index = first + 3; wall_index >= first; --wall_index)
                            if (sub_4c0c7(player_x[player], player_y[player],
                                          board_state_1bb3c[index][wall_index], 128))
                                break;
                        if (wall_index < first)
                            break;
                        if (counter == 256) {
                            board_state_1bafc[index] = (short)-board_state_1bafc[index];
                            board_state_1c12c[index] = original_angle;
                        } else {
                            board_state_1c12c[index] =
                                (short)((board_state_1c12c[index] - board_state_1bafc[index]) & 2047);
                        }
                        HINGE_ROTATE_WALLS()
                        if (board_state_1c12c[index] == board_state_1bcbc[index]) {
                            HINGE_STOP_SOUND();
                            board_state_1bafc[index] = 0;
                            break;
                        }
                        if (board_state_1c12c[index] == board_state_1babc[index]) {
                            board_state_1bafc[index] = board_state_1c12c[index] ^ board_state_1babc[index];
                            break;
                        }
                    }
                }
            }
        }
        if (board_state_1bafc[index] == 0) {
            for (wall_index = 1; wall_index <= 3; ++wall_index) {
                sub_3452a(&walls[board_state_1bb3c[index][wall_index]].x);
                sub_3452a(&walls[board_state_1bb3c[index][wall_index]].y);
            }
        }
    }

    for (index = 0; index < board_state_7dec0; ++index) {
        sector_num = board_state_1bab4[index];
        first_wall = sectors[sector_num].wallptr;
        end_wall = (short)(first_wall + sectors[sector_num].wallnum);
        board_state_1cc44[index] = (short)((board_state_1cc44[index] - 12) & 2047);
        for (wall_index = first_wall; wall_index < end_wall; ++wall_index) {
            int point = wall_index - first_wall;
            rotate_point(board_state_1baa4[index], board_state_1ba94[index],
                         board_state_1c2fc[index][point], board_state_1c1fc[index][point],
                         board_state_1cc44[index], &rotation_x, &rotation_y);
            dragpoint(wall_index, rotation_x, rotation_y);
        }
    }

    /* Translate grouped sectors and update their X-direction state. */
    for (index = 0; index < board_state_7debc; ++index) {
        speed = board_state_1a204[index];
        if (speed < -2 || speed > 2) {
            sector_num = board_state_1bd1c[index][0];
            first_wall = sectors[sector_num].wallptr;
            end_wall = (short)(first_wall + sectors[sector_num].wallnum);
            for (wall_index = first_wall; wall_index < end_wall; ++wall_index) {
                Wall *point = &walls[wall_index];
                if (point->x > board_state_1bd0c[index] && point->y > board_state_1c11c[index] &&
                    point->x < board_state_1bcfc[index] && point->y < board_state_1a214[index])
                    point->x = ADD32(point->x, board_state_1a204[index]);
            }
            for (pass = 1; pass < board_state_1cc3c[index]; ++pass) {
                sector_num = board_state_1bd1c[index][pass];
                first_wall = sectors[sector_num].wallptr;
                end_wall = (short)(first_wall + sectors[sector_num].wallnum);
                for (wall_index = first_wall; wall_index < end_wall; ++wall_index)
                    walls[wall_index].x = ADD32(walls[wall_index].x, board_state_1a204[index]);
                linked_sprite = sector_sprite_head[sector_num];
                while (linked_sprite >= 0) {
                    short current_sprite = linked_sprite;
                    long x = ADD32(sprite[current_sprite].x, board_state_1a204[index]);
                    linked_sprite = next_sprite_in_sector[current_sprite];
                    sprite[current_sprite].x = x;
                }
            }
            for (player = first_player; player >= 0; player = next_player[player]) {
                if (player_sector[player] != board_state_1bd1c[index][0] &&
                    sectors[player_sector[player]].floorz != sectors[board_state_1bd1c[index][0]].floorz &&
                    player_x[player] > board_state_1bd0c[index] && player_y[player] > board_state_1c11c[index] &&
                    player_x[player] < board_state_1bcfc[index] && player_y[player] < board_state_1a214[index]) {
                    player_x[player] = ADD32(player_x[player], board_state_1a204[index]);
                    ATTACH_CURRENT_PLAYER_SPRITE();
                }
            }
            board_state_1ba34[index] = ADD32(board_state_1ba34[index], board_state_1a204[index]);
        }

        original_speed = board_state_1a204[index];
        delta = SUB32(board_state_1c17c[index][board_state_1a224[index]], board_state_1ba34[index]);
        if (delta > 0) {
            if (delta <= 4096)
                board_state_1a204[index] = (delta >> 4) + 1;
            else if (original_speed < 256)
                board_state_1a204[index] = original_speed + 1;
        } else if (delta < 0) {
            if (delta >= -4096)
                board_state_1a204[index] = (delta >> 4) - 1;
            else if (original_speed > -256)
                board_state_1a204[index] = original_speed - 1;
        }
        if (original_speed < 0 && board_state_1a204[index] >= 0)
            board_state_1a204[index] = -1;
        if (original_speed > 0 && board_state_1a204[index] <= 0)
            board_state_1a204[index] = 1;
        speed = board_state_1a204[index];
        if (speed < -2 || speed > 2 || (delta < 0 ? SUB32(0, delta) : delta) >= 2048)
            continue;
        counter = board_state_1ba84[index];
        if (counter == 720 || (counter >= 120 && SUB32(counter, 3) < 120))
            dispatch_hit_event((short)(sectors[board_state_1bd1c[index][0]].hitag & 0xff));
        board_state_1ba84[index] = SUB32(board_state_1ba84[index], 3);
        if (board_state_1ba84[index] >= 0)
            continue;
        board_state_1ba84[index] = 720;
        speed = board_state_1a204[index];
        if (speed < 0) {
            board_state_1a224[index] = SUB32(board_state_1a224[index], 1);
            if (board_state_1a224[index] < 0) {
                board_state_1a224[index] = 1;
                board_state_1a204[index] = 1;
            }
        } else if (speed > 0) {
            board_state_1a224[index] = ADD32(board_state_1a224[index], 1);
            if (board_state_1a224[index] >= board_state_1c16c[index]) {
                board_state_1a224[index] = SUB32(board_state_1c16c[index], 2);
                board_state_1a204[index] = -1;
            }
        }
    }
#endif
}

