/* Apply a nearby blast to the player and qualifying status-zero sprites. */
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
extern long player_x[], player_y[];
extern short headspritestat[], nextspritestat[], sprite_actor_index[];
extern unsigned char actor_kind[];
extern const float force_normalizer, force_numerator, force_cap, force_vertical;

extern long labs(long);
#pragma aux labs parm [eax] modify exact [eax];
extern void adjust_status_value(short);
#pragma aux adjust_status_value parm [eax] modify exact [eax];
extern int rand(void);
#pragma aux rand parm [] modify exact [eax];
extern void play_sound(int, long, long, int);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern long ksqrt(long);
#pragma aux ksqrt parm [eax] modify exact [eax];
extern void start_sequence(short);
#pragma aux start_sequence parm [eax] modify exact [eax];
extern void add_listed_sprite(short);
#pragma aux add_listed_sprite parm [eax] modify exact [eax];

#define DELTA(a, b) ((long)((U32)(a) - (U32)(b)))

void apply_sprite_blast(short);
#pragma aux apply_sprite_blast parm [eax] modify exact [eax];

void apply_sprite_blast(short source)
{
    short i, next;
    long x, y, distance;
    float horizontal, vertical;

    x = DELTA(player_x[0], sprite[source].x);
    y = DELTA(player_y[0], sprite[source].y);
    if (labs(x) < 1024 && labs(y) < 1024) {
        adjust_status_value(-400);
        play_sound(15 + rand() % 2, 0, 0, 0);
    }

    for (i = headspritestat[0]; i >= 0; i = next) {
        /* A callback can unlink the current sprite. */
        next = nextspritestat[i];
        x = DELTA(sprite[i].x, sprite[source].x);
        y = DELTA(sprite[i].y, sprite[source].y);
        if (labs(x) < 1024 && labs(y) < 1024) {
            int tag = sprite[i].lotag & 255;
            if (tag == 100 || tag == 101) {
                distance = ksqrt((long)((U32)x * x + (U32)y * y));
                /* Keep the original float stores and the direct short conversions.
                 * Watcom uses the x87 truncation helper at each assignment. */
                horizontal = force_normalizer / distance;
                vertical = force_numerator / (distance * distance);
                if (vertical > force_cap)
                    vertical = 3.0f;
                sprite[i].xvel = (short)(x * horizontal * vertical);
                sprite[i].yvel = (short)(y * horizontal * vertical);
                sprite[i].zvel = (short)(vertical * force_vertical);
                start_sequence(i);
                {
                    short actor = sprite_actor_index[i];
                    if (actor != -1) {
                        unsigned char clip;
                        actor_kind[actor] = 3;
                        clip = sprite[i].clipdist;
                        sprite[i].cstat = 0;
                        sprite[i].clipdist = clip * 2;
                    }
                }
                add_listed_sprite(i);
            }
            if ((long)sprite[i].picnum == 0x154)
                start_sequence(i);
        }
    }
}
