// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See ../engine/BUILDLIC.TXT for license info.
// Door motion adapted from GAME.C operatesector, with the registered
// centers, lock checks, active state, speeds and sounds used here.
#pragma pack(1)
struct door_sector {
    short wallptr, wallnum;
    long ceilingz, floorz;
    char attributes[22];
    short lotag, hitag, extra;
};
struct door_wall {
    long x,y;
    short point2;
    char attributes[16];
    short lotag, hitag, extra;
};
#pragma pack()
extern struct door_sector sector[];
extern struct door_wall wall[];
extern long animategoal[], animatevel[];
extern const char door_sound[];
extern int getanimationgoal(long);
extern int setanimation(long *, long, long, long);
extern int nextsectorneighborz(short, long, long, long);
extern unsigned long krand(void);
extern void play_positioned_sound(const char *, int, int, long *, long *, int);
struct sector_slot { short id, active; };
extern struct sector_slot level_sector_ids[][32];
extern signed char current_board;
extern short level_sector_count[];
struct position { long x, y; };
extern struct position level_sector_x[][32];
extern short left_icon, middle_icon, right_icon;
extern void play_sound(int sound, long x, long y, int repeat);
extern void select_item(int);

#define SPLIT (kind == 8 || kind == 81 || kind == 82 || kind == 83)
#define ACTIVE level_sector_ids[current_board][index].active

/* The four door families have separate dispatch cases with shared tails. */
#define CHOOSE_SOUND \
    if (!ACTIVE) { \
        if ((long)current_board > 5) sound = 117; \
        else sound = 115; \
    } else { \
        if ((long)current_board > 5) sound = 118; \
        else sound = 116; \
    }

/* Both configurations compile the complete routine. The frame variant
 * puts the tag and first wall in their original slots. Keeping the face
 * index for closing panels gives the original branch distances and
 * register assignment. See tools/sector_activation.py for the boundaries. */
#ifdef ACTIVATION_FRAME
#define activate_sector activate_sector_frame
#define CLOSING_FACE FRONT
#else
#define CLOSING_FACE wall[edge]
#endif

void activate_sector(short id)
{
#ifdef ACTIVATION_FRAME
    long i, j, x, y, destination, xstep, ystep, kind;
#else
    long i, j, kind, x, y, destination, xstep, ystep;
#endif
    short first, end, panel[2], tag, index, sound;

    /* Registrations are one-based. The low byte of the high tag
     * suppresses sound on an unlocked door when it is two. */
    kind = sector[id].lotag;
    tag = sector[id].hitag & 255;
    for (index = 1; index <= level_sector_count[current_board]; index++)
        if (level_sector_ids[current_board][index].id == id) goto found;
    return;
found:
    first = sector[id].wallptr;
    end = first + sector[id].wallnum;
    x = level_sector_x[current_board][index].x;
    y = level_sector_x[current_board][index].y;

    switch (kind) {
    case 6: case 61: case 62: case 63:
        CHOOSE_SOUND;
        break;
    case 7: case 71: case 72: case 73:
        CHOOSE_SOUND;
        break;
    case 8: case 81: case 82: case 83:
        CHOOSE_SOUND;
        break;
    case 16: case 161: case 162: case 163:
        CHOOSE_SOUND;
        break;
    }

    switch (kind) {
    case 6: case 7: case 8: case 16:
        if ((long)tag != 2) play_sound(sound, x, y, 2);
        break;
    case 61: case 71: case 81: case 161:
        if (left_icon) play_sound(sound, x, y, 2);
        else select_item(15);
        break;
    case 62: case 72: case 82: case 162:
        if (middle_icon) play_sound(sound, x, y, 2);
        else select_item(16);
        break;
    case 63: case 73: case 83: case 163:
        if (right_icon) play_sound(sound, x, y, 2);
        else select_item((long)current_board == 7 ? 24 : 17);
        break;
    }

    /* Split doors run both paths. Toggle the registration only once. */
    if (kind == 6 || kind == 8 ||
        (kind == 61 && left_icon) || (kind == 62 && middle_icon) ||
        (kind == 63 && right_icon) || (kind == 81 && left_icon) ||
        (kind == 82 && middle_icon) || (kind == 83 && right_icon)) {
        ACTIVE ^= 1;
        i = getanimationgoal((long)&sector[id].ceilingz);
        if (i >= 0) {
            if (SPLIT)
                destination = (sector[id].ceilingz + sector[id].floorz) >> 1;
            else
                destination = sector[id].floorz;
            if (animategoal[i] == destination)
                animategoal[i] = sector[nextsectorneighborz(id, sector[id].floorz, -1, -1)].ceilingz;
            else
                animategoal[i] = destination;
            animatevel[i] = 0;
        } else {
            if (sector[id].ceilingz == sector[id].floorz)
                destination = sector[nextsectorneighborz(id, sector[id].floorz, -1, -1)].ceilingz;
            else if (SPLIT)
                destination = (sector[id].ceilingz + sector[id].floorz) >> 1;
            else
                destination = sector[id].floorz;
            if (setanimation(&sector[id].ceilingz, destination, 48, 48) >= 0)
                play_positioned_sound(door_sound, 3968 + (krand() & 255), 256, &x, &y, 0);
        }
    }

    if (kind == 7 || kind == 8 ||
        (kind == 71 && left_icon) || (kind == 72 && middle_icon) ||
        (kind == 73 && right_icon) || (kind == 81 && left_icon) ||
        (kind == 82 && middle_icon) || (kind == 83 && right_icon)) {
        if (kind == 7 || kind == 71 || kind == 72 || kind == 73)
            ACTIVE ^= 1;
        i = getanimationgoal((long)&sector[id].floorz);
        if (i >= 0) {
            if (SPLIT)
                destination = (sector[id].ceilingz + sector[id].floorz) >> 1;
            else
                destination = sector[id].ceilingz;
            if (animategoal[i] == destination)
                animategoal[i] = sector[nextsectorneighborz(id, sector[id].ceilingz, 1, 1)].floorz;
            else
                animategoal[i] = destination;
            animatevel[i] = 0;
        } else {
            if (sector[id].floorz == sector[id].ceilingz)
                destination = sector[nextsectorneighborz(id, sector[id].ceilingz, 1, 1)].floorz;
            else if (SPLIT)
                destination = (sector[id].ceilingz + sector[id].floorz) >> 1;
            else
                destination = sector[id].ceilingz;
            if (setanimation(&sector[id].floorz, destination, 48, 48) >= 0)
                play_positioned_sound(door_sound, 3968 + (krand() & 255), 256, &x, &y, 0);
        }
    }

    /* Sliding doors use the first and last eligible face. Maps supply
     * both faces. A centered face marks a closed panel. */
    if (kind == 16 || (kind == 161 && left_icon) ||
        (kind == 162 && middle_icon) || (kind == 163 && right_icon)) {
        ACTIVE &= ~1;
        panel[0] = -1;
        panel[1] = -1;
        for (i = first; i < end; i++)
            if ((long)wall[i].lotag == 6 || ((long)wall[i].lotag == 61 && left_icon) ||
                ((long)wall[i].lotag == 62 && middle_icon) || ((long)wall[i].lotag == 63 && right_icon)) {
                if (panel[0] == -1)
                    panel[0] = i;
                else
                    panel[1] = i;
            }

#define FRONT wall[panel[j]]
#define OTHER wall[FRONT.point2]
#define BACK wall[OTHER.point2]
        for (j = 0; j < 2; j++) {
            if (((FRONT.x + OTHER.x) >> 1) == x && ((FRONT.y + OTHER.y) >> 1) == y) {
                /* Open along the track following the far edge. */
                ACTIVE |= 1;
                i = panel[j] - 1;
                if (i < first) i = end - 1;
                xstep = wall[i].x - FRONT.x;
                ystep = wall[i].y - FRONT.y;
                if (xstep != 0) {
                    xstep = wall[BACK.point2].x;
                    xstep -= BACK.x;
                    setanimation(&FRONT.x, FRONT.x + xstep, 48, 0);
                    setanimation(&wall[i].x, wall[i].x + xstep, 48, 0);
                    setanimation(&OTHER.x, OTHER.x + xstep, 48, 0);
                    setanimation(&BACK.x, BACK.x + xstep, 48, 0);
                } else if (ystep != 0) {
                    ystep = wall[BACK.point2].y;
                    ystep -= BACK.y;
                    setanimation(&FRONT.y, FRONT.y + ystep, 48, 0);
                    setanimation(&wall[i].y, wall[i].y + ystep, 48, 0);
                    setanimation(&OTHER.y, OTHER.y + ystep, 48, 0);
                    setanimation(&BACK.y, BACK.y + ystep, 48, 0);
                }
            } else {
                /* Close at the registered center, retaining the panel width. */
#ifndef ACTIVATION_FRAME
                long edge;
#endif
                i = panel[j] - 1;
                if (i < first) i = end - 1;
#ifndef ACTIVATION_FRAME
                edge = panel[j];
#endif
                xstep = wall[i].x - CLOSING_FACE.x;
                ystep = wall[i].y - CLOSING_FACE.y;
                if (xstep != 0) {
                    setanimation(&CLOSING_FACE.x, x, 48, 0);
                    setanimation(&wall[i].x, x + xstep, 48, 0);
                    setanimation(&OTHER.x, x, 48, 0);
                    setanimation(&BACK.x, x + xstep, 48, 0);
                } else if (ystep != 0) {
                    setanimation(&CLOSING_FACE.y, y, 48, 0);
                    setanimation(&wall[i].y, y + ystep, 48, 0);
                    setanimation(&OTHER.y, y, 48, 0);
                    setanimation(&BACK.y, y + ystep, 48, 0);
                }
            }
        }
        play_positioned_sound(door_sound, 4032, 256, &x, &y, 0);
        play_positioned_sound(door_sound, 4160, 256, &x, &y, 0);
    }
}
