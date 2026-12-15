/* Move toward a waypoint or turn to face the next one. */
typedef unsigned long U32;
#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
#pragma pack()
typedef char check_stride[sizeof(Sprite) == 44 ? 1 : -1];

extern Sprite sprite[];
extern short actor_sprite_index[], advance_clock;
extern unsigned char actor_kind[];

/* Bind the DOS runtime entry directly. Its magnitude of 0x80000000
 * keeps the same bit pattern. The coordinate differences wrap at 32 bits. */
extern long distance_magnitude(long);
#pragma aux distance_magnitude "labs_";
extern int abs(int);
extern int getangle(long, long);
extern void route_actor_toward_target(int, long, long, int);
#define DELTA(a, b) ((long)((U32)(a) - (U32)(b)))

/* Keep both comparisons at full width after signed word narrowing.
 * These two register bindings contain no instructions. */
extern int turn_distance(int);
#pragma aux turn_distance = "" parm [eax] value [eax] modify exact [];
extern int wrap_distance(int);
#pragma aux wrap_distance = "" parm [edx] value [edx] modify exact [];

void move_actor(short actor, long x, long y, int target, long turn_x, long turn_y)
{
    short facing, angle;
    int delta, step;
    short distance, slot;

    slot = actor_sprite_index[actor];
    if (distance_magnitude(DELTA(x, sprite[slot].x)) <= 512 &&
        distance_magnitude(DELTA(y, sprite[slot].y)) <= 512) {
        if (turn_x == 0 && turn_y == 0) {
            actor_kind[actor] = 0;
        } else if (advance_clock) {
            actor_kind[actor] = 2;
            angle = sprite[slot].ang;
            facing = getangle(DELTA(turn_x, sprite[slot].x), DELTA(turn_y, sprite[slot].y));
            delta = abs(facing - angle);
            distance = delta;
            /* The first snap clears the turn state. A snap after a step
             * leaves that transition to the next update. */
            if (turn_distance(distance) < 256) {
                actor_kind[actor] = 0;
                angle = facing;
            } else {
                if (facing > angle)
                    step = 256;
                else
                    step = -256;
                /* Use the shorter arc on the 2048-unit circle. */
                if (wrap_distance(distance) > 1024)
                    step = -step;
                angle = (angle + step) & 2047;
                distance = abs(facing - angle);
                if (turn_distance(distance) < 256)
                    angle = facing;
            }
            sprite[slot].ang = angle;
        }
    } else {
        actor_kind[actor] = 1;
        route_actor_toward_target(actor, x, y, (short)target);
    }
}
