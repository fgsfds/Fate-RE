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
extern long blast_player_x, blast_player_y;
extern short blast_head_sprite_status, blast_next_sprite_status[], blast_sprite_actor[];
extern unsigned char actor_kind[];
extern const float blast_horizontal_scale, blast_vertical_scale, blast_vertical_limit, blast_vertical_velocity;

extern long absolute_long(long);
#pragma aux absolute_long parm [eax] modify exact [eax];
extern void adjust_blast_player_status(long);
#pragma aux adjust_blast_player_status parm [eax] modify exact [eax];
extern int blast_random(void);
#pragma aux blast_random parm [] modify exact [eax];
extern void play_sound(long, long, long, long);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax];
extern long blast_distance_root(long);
#pragma aux blast_distance_root parm [eax] modify exact [eax];
extern void start_blast_sequence(int);
#pragma aux start_blast_sequence parm [eax] modify exact [eax];
extern void add_listed_sprite(int);
#pragma aux add_listed_sprite parm [eax] modify exact [eax];

#define DELTA(a, b) ((long)((U32)(a) - (U32)(b)))

void apply_sprite_blast(short);
#pragma aux apply_sprite_blast parm [eax] modify exact [eax];

void apply_sprite_blast(short source)
{
    short i, next;
    long x, y, distance;
    float horizontal, vertical;

    x = DELTA(blast_player_x, sprite[source].x);
    y = DELTA(blast_player_y, sprite[source].y);
    if (absolute_long(x) < 1024 && absolute_long(y) < 1024) {
        adjust_blast_player_status(-400);
        play_sound(15 + blast_random() % 2, 0, 0, 0);
    }

    for (i = blast_head_sprite_status; i >= 0; i = next) {
        /* A callback can unlink the current sprite. */
        next = blast_next_sprite_status[i];
        x = DELTA(sprite[i].x, sprite[source].x);
        y = DELTA(sprite[i].y, sprite[source].y);
        if (absolute_long(x) < 1024 && absolute_long(y) < 1024) {
            int tag = sprite[i].lotag & 255;
            if (tag == 100 || tag == 101) {
                distance = blast_distance_root((long)((U32)x * x + (U32)y * y));
                /* Keep the original float stores and the direct short conversions.
                 * Watcom uses the x87 truncation helper at each assignment. */
                horizontal = blast_horizontal_scale / distance;
                vertical = blast_vertical_scale / (distance * distance);
                if (vertical > blast_vertical_limit)
                    vertical = 3.0f;
                sprite[i].xvel = (short)(x * horizontal * vertical);
                sprite[i].yvel = (short)(y * horizontal * vertical);
                sprite[i].zvel = (short)(vertical * blast_vertical_velocity);
                start_blast_sequence(i);
                {
                    short actor = blast_sprite_actor[i];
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
                start_blast_sequence(i);
        }
    }
}
