// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Independent compiler control for the board update. The full game
 * routine lives in tagcode.c. This version keeps a different loop and
 * callback structure for replaying the original sector-trigger paths. */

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
extern short player_angle[], playersprite[];
extern short sector_sprite_head[], next_sprite_in_sector[], sintable[];
extern long player_x[], player_y[], player_z[], actor_clock;
extern signed char current_board;

extern char door_close_sound[];
extern short warpsectorlist[], warpsectorcnt, turnspritelist[], turnspritecnt;
extern short xpanningsectorlist[], xpanningsectorcnt, ypanningwalllist[], ypanningwallcnt;
extern short floorpanninglist[], floorpanningcnt;

extern short dragsectorlist[], dragxdir[], dragydir[], dragsectorcnt;
extern long dragx1[], dragy1[], dragx2[], dragy2[], dragfloorz[];

extern short swingcnt, swingwall[][5], swingsector[];
extern short swingangopen[], swingangclosed[], swingangopendir[];
extern short swingang[], swinganginc[];
extern long swingx[][8], swingy[][8];

extern short revolvesector[], revolveang[], revolvecnt;
extern long revolvex[][16], revolvey[][16], revolvepivotx[], revolvepivoty[];

extern short subwaytracksector[][128], subwaynumsectors[], subwaytrackcnt;
extern long subwaystop[][8], subwaystopcnt[];
extern long subwaytrackx1[], subwaytracky1[], subwaytrackx2[], subwaytracky2[];
extern long subwayx[], subwaygoalstop[], subwayvel[], subwaypausetime[];

extern void dispatch_hit_event(int tag);
#pragma aux dispatch_hit_event parm [eax] modify exact [eax];
extern int classify_sector_hit(int sector);
#pragma aux classify_sector_hit parm [eax] value [eax] modify exact [eax];
extern void handle_board_sector_event(int board, int sector);
#pragma aux handle_board_sector_event parm [eax] [edx] modify exact [eax edx];
extern void warpsprite(int sprite_index);
#pragma aux warpsprite parm [eax] modify exact [eax];
extern int testneighborsectors(int sector, int other_sector);
#pragma aux testneighborsectors parm [eax] [edx] value [eax] modify exact [eax edx];
extern void stopinterpolation(long *coordinate);
#pragma aux stopinterpolation parm [eax] modify exact [eax];
extern unsigned long krand(void);
#pragma aux krand value [eax] modify exact [eax];
extern void play_positioned_sound(const char *, int, int, long *, long *, int);
#pragma aux play_positioned_sound parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern int clipinsidebox(long x, long y, int wall_index, int radius);
#pragma aux clipinsidebox parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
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
        Wall *point = &walls[swingwall[index][wall_index]]; \
        rotate_point(swingx[index][0], swingy[index][0], \
                     swingx[index][wall_index], swingy[index][wall_index], \
                     swingang[index], &point->x, &point->y); \
    }
#define HINGE_STOP_SOUND() \
    play_positioned_sound(door_close_sound, 0xf00 + (krand() & 0x1ff), 0x100, \
                          &swingx[index][0], &swingy[index][0], 0)
#define ATTACH_CURRENT_PLAYER_SPRITE() \
    set_sprite_position(playersprite[player], player_x[player], player_y[player], \
                        ADD32(player_z[player], 0x2000)); \
    sprite[playersprite[player]].ang = player_angle[player]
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
    for (index = 0; index < warpsectorcnt; ++index) {
        sector_num = warpsectorlist[index];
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
            warpsprite(playersprite[player]);
            linked_sprite = playersprite[player];
            player_x[player] = sprite[linked_sprite].x;
            player_y[player] = sprite[linked_sprite].y;
            player_z[player] = sprite[linked_sprite].z;
            player_angle[player] = (short)sprite[linked_sprite].ang;
            sprite[linked_sprite].z = ADD32(player_z[player], 0x2000);
            player_sector[player] = sprite[linked_sprite].sectnum;
        }
    }

    for (index = 0; index < xpanningsectorcnt; ++index) {
        sector_num = xpanningsectorlist[index];
        first_wall = sectors[sector_num].wallptr;
        end_wall = (short)(first_wall + sectors[sector_num].wallnum);
        for (wall_index = first_wall; wall_index < end_wall; ++wall_index)
            walls[wall_index].xpanning = (unsigned char)(actor_clock >> 2);
    }
    for (index = 0; index < ypanningwallcnt; ++index)
        walls[ypanningwalllist[index]].ypanning = (unsigned char)~(unsigned long)actor_clock;
    for (index = 0; index < turnspritecnt; ++index) {
        Sprite *target = &sprite[turnspritelist[index]];
        target->ang = (unsigned short)(target->ang + 12);
        ((unsigned char *)&target->ang)[1] &= 7;
    }
    for (index = 0; index < floorpanningcnt; ++index) {
        unsigned char pan = (unsigned char)(actor_clock >> 2);
        sector_num = floorpanninglist[index];
        sectors[sector_num].floorxpanning = pan;
        sectors[sector_num].floorypanning = pan;
    }

    /* Move sector walls and carry each player whose sector matches. */
    for (index = 0; index < dragsectorcnt; ++index) {
        sector_num = dragsectorlist[index];
        first_wall = sectors[sector_num].wallptr;
        end_wall = (short)(first_wall + sectors[sector_num].wallnum);
        if (ADD32(walls[first_wall].x, dragxdir[index]) < dragx1[index])
            dragxdir[index] = 16;
        if (ADD32(walls[first_wall].y, dragydir[index]) < dragy1[index])
            dragydir[index] = 16;
        if (ADD32(walls[first_wall].x, dragxdir[index]) > dragx2[index])
            dragxdir[index] = -16;
        if (ADD32(walls[first_wall].y, dragydir[index]) > dragy2[index])
            dragydir[index] = -16;
        for (wall_index = first_wall; wall_index < end_wall; ++wall_index)
            dragpoint(wall_index, ADD32(walls[wall_index].x, dragxdir[index]),
                      ADD32(walls[wall_index].y, dragydir[index]));
        sectors[sector_num].floorz =
            ADD32(dragfloorz[index],
                  sintable[((unsigned long)actor_clock << 4) & 2047] >> 3);
        for (player = first_player; player >= 0; player = next_player[player]) {
            if (player_sector[player] == sector_num) {
                player_x[player] = ADD32(player_x[player], dragxdir[index]);
                player_y[player] = ADD32(player_y[player], dragydir[index]);
                ATTACH_CURRENT_PLAYER_SPRITE();
            }
        }
    }

    /* Rotate a hinge, back off on player collisions, then update idle points. */
    for (index = 0; index < swingcnt; ++index) {
        if (swinganginc[index] != 0) {
            original_angle = swingang[index];
            for (pass = 0; pass < 12; ++pass) {
                swingang[index] =
                    (short)((swingang[index] + swinganginc[index]) & 2047);
                if (swingang[index] == swingangclosed[index]) {
                    HINGE_STOP_SOUND();
                    swinganginc[index] = 0;
                }
                if (swingang[index] == swingangopen[index])
                    swinganginc[index] = swingang[index] ^ swingangopen[index];
            }
            HINGE_ROTATE_WALLS()
            if (swinganginc[index] != 0) {
                for (player = first_player; player >= 0; player = next_player[player]) {
                    if (player_sector[player] != swingsector[index] &&
                        testneighborsectors(player_sector[player], swingsector[index]) != 1)
                        continue;
                    for (counter = 256; counter > 0; --counter) {
                        int first = swingangopendir[index] > 0;
                        for (wall_index = first + 3; wall_index >= first; --wall_index)
                            if (clipinsidebox(player_x[player], player_y[player],
                                          swingwall[index][wall_index], 128))
                                break;
                        if (wall_index < first)
                            break;
                        if (counter == 256) {
                            swinganginc[index] = (short)-swinganginc[index];
                            swingang[index] = original_angle;
                        } else {
                            swingang[index] =
                                (short)((swingang[index] - swinganginc[index]) & 2047);
                        }
                        HINGE_ROTATE_WALLS()
                        if (swingang[index] == swingangclosed[index]) {
                            HINGE_STOP_SOUND();
                            swinganginc[index] = 0;
                            break;
                        }
                        if (swingang[index] == swingangopen[index]) {
                            swinganginc[index] = swingang[index] ^ swingangopen[index];
                            break;
                        }
                    }
                }
            }
        }
        if (swinganginc[index] == 0) {
            for (wall_index = 1; wall_index <= 3; ++wall_index) {
                stopinterpolation(&walls[swingwall[index][wall_index]].x);
                stopinterpolation(&walls[swingwall[index][wall_index]].y);
            }
        }
    }

    for (index = 0; index < revolvecnt; ++index) {
        sector_num = revolvesector[index];
        first_wall = sectors[sector_num].wallptr;
        end_wall = (short)(first_wall + sectors[sector_num].wallnum);
        revolveang[index] = (short)((revolveang[index] - 12) & 2047);
        for (wall_index = first_wall; wall_index < end_wall; ++wall_index) {
            int point = wall_index - first_wall;
            rotate_point(revolvepivotx[index], revolvepivoty[index],
                         revolvex[index][point], revolvey[index][point],
                         revolveang[index], &rotation_x, &rotation_y);
            dragpoint(wall_index, rotation_x, rotation_y);
        }
    }

    /* Translate grouped sectors and update their X-direction state. */
    for (index = 0; index < subwaytrackcnt; ++index) {
        speed = subwayvel[index];
        if (speed < -2 || speed > 2) {
            sector_num = subwaytracksector[index][0];
            first_wall = sectors[sector_num].wallptr;
            end_wall = (short)(first_wall + sectors[sector_num].wallnum);
            for (wall_index = first_wall; wall_index < end_wall; ++wall_index) {
                Wall *point = &walls[wall_index];
                if (point->x > subwaytrackx1[index] && point->y > subwaytracky1[index] &&
                    point->x < subwaytrackx2[index] && point->y < subwaytracky2[index])
                    point->x = ADD32(point->x, subwayvel[index]);
            }
            for (pass = 1; pass < subwaynumsectors[index]; ++pass) {
                sector_num = subwaytracksector[index][pass];
                first_wall = sectors[sector_num].wallptr;
                end_wall = (short)(first_wall + sectors[sector_num].wallnum);
                for (wall_index = first_wall; wall_index < end_wall; ++wall_index)
                    walls[wall_index].x = ADD32(walls[wall_index].x, subwayvel[index]);
                linked_sprite = sector_sprite_head[sector_num];
                while (linked_sprite >= 0) {
                    short current_sprite = linked_sprite;
                    long x = ADD32(sprite[current_sprite].x, subwayvel[index]);
                    linked_sprite = next_sprite_in_sector[current_sprite];
                    sprite[current_sprite].x = x;
                }
            }
            for (player = first_player; player >= 0; player = next_player[player]) {
                if (player_sector[player] != subwaytracksector[index][0] &&
                    sectors[player_sector[player]].floorz != sectors[subwaytracksector[index][0]].floorz &&
                    player_x[player] > subwaytrackx1[index] && player_y[player] > subwaytracky1[index] &&
                    player_x[player] < subwaytrackx2[index] && player_y[player] < subwaytracky2[index]) {
                    player_x[player] = ADD32(player_x[player], subwayvel[index]);
                    ATTACH_CURRENT_PLAYER_SPRITE();
                }
            }
            subwayx[index] = ADD32(subwayx[index], subwayvel[index]);
        }

        original_speed = subwayvel[index];
        delta = SUB32(subwaystop[index][subwaygoalstop[index]], subwayx[index]);
        if (delta > 0) {
            if (delta <= 4096)
                subwayvel[index] = (delta >> 4) + 1;
            else if (original_speed < 256)
                subwayvel[index] = original_speed + 1;
        } else if (delta < 0) {
            if (delta >= -4096)
                subwayvel[index] = (delta >> 4) - 1;
            else if (original_speed > -256)
                subwayvel[index] = original_speed - 1;
        }
        if (original_speed < 0 && subwayvel[index] >= 0)
            subwayvel[index] = -1;
        if (original_speed > 0 && subwayvel[index] <= 0)
            subwayvel[index] = 1;
        speed = subwayvel[index];
        if (speed < -2 || speed > 2 || (delta < 0 ? SUB32(0, delta) : delta) >= 2048)
            continue;
        counter = subwaypausetime[index];
        if (counter == 720 || (counter >= 120 && SUB32(counter, 3) < 120))
            dispatch_hit_event((short)(sectors[subwaytracksector[index][0]].hitag & 0xff));
        subwaypausetime[index] = SUB32(subwaypausetime[index], 3);
        if (subwaypausetime[index] >= 0)
            continue;
        subwaypausetime[index] = 720;
        speed = subwayvel[index];
        if (speed < 0) {
            subwaygoalstop[index] = SUB32(subwaygoalstop[index], 1);
            if (subwaygoalstop[index] < 0) {
                subwaygoalstop[index] = 1;
                subwayvel[index] = 1;
            }
        } else if (speed > 0) {
            subwaygoalstop[index] = ADD32(subwaygoalstop[index], 1);
            if (subwaygoalstop[index] >= subwaystopcnt[index]) {
                subwaygoalstop[index] = SUB32(subwaystopcnt[index], 2);
                subwayvel[index] = -1;
            }
        }
    }
#endif
}

