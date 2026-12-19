/* Update the mouse-held sprite and the release input lockout.
 * All three builds have the same C behavior. The verified CODE selections
 * are in tools/held_projection.py. Only the four selected ranges enter the executable.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    unsigned short low_word;
} Coordinate;

#pragma pack(1)
typedef struct { long x, y, z; } Position;
#pragma pack()
typedef struct {
    Coordinate x, y;
    Dword z;
    unsigned short cstat;
    short tile;
    unsigned char unused_10[5], yrepeat, unused_16[2];
    short sector;
    unsigned char unused_1a[6];
    unsigned short xvel, yvel;
    short zvel;
    unsigned char unused_26[6];
} Sprite;

typedef struct {
    union {
        Position spawn;
        struct { Dword x, y; } motion;
    } position;
    long floor_hit, floor_z, ceiling_z, ceiling_hit;
} HeldSpriteFrame;

typedef char check_sprite_stride[sizeof(Sprite) == 44 ? 1 : -1];
typedef char check_frame_size[sizeof(HeldSpriteFrame) == 28 ? 1 : -1];

extern short mouse_side, mouse_forward, mouse_vertical;
extern short held_sprite_type, held_sprite, holding_sprite, mouse_motion_disabled;
extern short release_timer, advance_clock, player_sector, player_angle;
extern unsigned short mouse_buttons;
extern unsigned char cursor_mode;
extern Dword player_x, player_y, player_z, held_previous_z;
extern Dword vertical_bias;
extern Coordinate held_previous_x, held_previous_y;
extern short tile_height[], sine_table[2048];
extern Sprite sprite[4096];

extern int find_sprite_type(short);
#pragma aux find_sprite_type parm [eax] value [eax] modify exact [eax];
extern short spawn_sprite_at_position(short, const Position *, short);
#pragma aux spawn_sprite_at_position parm [eax] [edx] [ebx] value [ax] modify exact [eax ebx edx];
extern int set_sprite_motion(short, long, long, long, int, int, int);
#pragma aux set_sprite_motion parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void get_z_range(long, long, long, short, long *, long *, long *, long *,
                        long, unsigned long);
#pragma aux get_z_range parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void add_listed_sprite(short);
#pragma aux add_listed_sprite parm [eax] modify exact [eax];
extern int deletesprite(short);
#pragma aux deletesprite parm [eax] modify exact [eax];

/* Watcom 10.5 narrows to the low bits and uses arithmetic signed right shift.
 * Unsigned long arithmetic preserves the executable's 32-bit wrapping.
 */
extern int as_eax(int);
#pragma aux as_eax = "" parm nomemory [eax] value [eax] modify exact nomemory [];
extern int as_edx(int);
#pragma aux as_edx = "" parm nomemory [edx] value [edx] modify exact nomemory [];
extern Dword keep_ecx(Dword);
#pragma aux keep_ecx = "" parm nomemory [ecx] value [ecx] modify exact nomemory [];
extern Dword keep_ebx(Dword);
#pragma aux keep_ebx = "" parm nomemory [ebx] value [ebx] modify exact nomemory [];
extern Dword keep_edi(Dword);
#pragma aux keep_edi = "" parm nomemory [edi] value [edi] modify exact nomemory [];

/* The default build supplies the enclosing function and every branch.
 * The two projection builds supply straight-line calculations in the
 * same frame. The register bindings above emit no instructions. */
#if defined(HELD_PROJECT) && defined(HELD_DELTA)
#error Select one held-sprite projection at a time
#elif defined(HELD_PROJECT)
void held_projection_setup(void);
#pragma aux held_projection_setup parm [] modify exact [eax];
void held_projection_setup(void)
#elif defined(HELD_DELTA)
void held_projection_delta(void);
#pragma aux held_projection_delta parm [] modify exact [eax];
void held_projection_delta(void)
#else
void update_mouse_held_sprite(void);
#pragma aux update_mouse_held_sprite parm [] modify exact [eax];
void update_mouse_held_sprite(void)
#endif
{
    HeldSpriteFrame frame;
    short index;
    Dword move_x, move_y, half_height, next_z;
#ifdef HELD_DELTA
    Dword final_x, final_y;
#else
    int angle;
    Dword forward, forward_cos, project_x, base_x;
#endif

    if (held_sprite_type != 0 && cursor_mode == 0) {
        if ((int)(short)(mouse_buttons & 1) != 0) {
            if (as_eax(holding_sprite) < 1) {
                short type;

                mouse_side = 0;
                mouse_forward = 512;
                mouse_vertical = 0;
                vertical_bias = 0;
                ++holding_sprite;
                type = (short)find_sprite_type(held_sprite_type);
                frame.position.spawn.x = (long)player_x;
                frame.position.spawn.y = (long)player_y;
                frame.position.spawn.z = (long)player_z;
                index = spawn_sprite_at_position(type, &frame.position.spawn, player_sector);
                frame.position.motion.x = (Dword)sine_table[(player_angle + 512) & 2047] << 8;
                held_sprite = index;
                frame.position.motion.y = (Dword)sine_table[player_angle & 2047] << 8;
                set_sprite_motion(index, (long)frame.position.motion.x, (long)frame.position.motion.y,
                                  0, 1024, 1024, 0);
            }

            held_previous_x.value = sprite[held_sprite].x.value;
            held_previous_y.value = sprite[held_sprite].y.value;
            held_previous_z = sprite[held_sprite].z;
            if ((int)(short)(mouse_buttons & 2) != 0)
                vertical_bias = (Dword)mouse_vertical << 5;

            /* Between the two motion calls, the spawn position doubles as
             * the fixed-point movement vector. Both forms compute the
             * projected displacement before scaling it for the engine. */
#ifdef HELD_DELTA
            frame.position.motion.x = ((Dword)sine_table[(player_angle + 512) & 2047] *
                                       (Dword)mouse_forward) << 1;
            frame.position.motion.y = ((Dword)sine_table[player_angle & 2047] *
                                       (Dword)mouse_forward) << 1;
            move_x = ((Dword)sine_table[(player_angle + 1024) & 2047] *
                      (Dword)mouse_side) << 1;
            move_y = ((Dword)sine_table[(player_angle + 512) & 2047] *
                      (Dword)mouse_side) << 1;
            frame.position.motion.x -= move_x;
            frame.position.motion.y -= move_y;
            move_x = (long)frame.position.motion.x >> 14;
            move_y = (long)frame.position.motion.y >> 14;
            final_x = (player_x + move_x) - sprite[held_sprite].x.value;
            final_y = (player_y + move_y) - sprite[held_sprite].y.value;
            set_sprite_motion(held_sprite,
                (long)(final_x << 13),
                (long)(final_y << 13),
                0, 1024, 1024, 0);
#else
            angle = as_edx(player_angle);
            forward_cos = keep_ecx((Dword)sine_table[(angle + 512) & 2047]);
            forward = (Dword)as_eax(mouse_forward);
            frame.position.motion.x = (forward_cos * forward) << 1;
            frame.position.motion.y = ((Dword)sine_table[player_angle & 2047] * forward) << 1;
            frame.position.motion.x -= ((Dword)sine_table[(angle + 1024) & 2047] *
                                        (Dword)mouse_side) << 1;
            frame.position.motion.y -= (forward_cos * (Dword)mouse_side) << 1;

            project_x = player_x;
            move_x = (long)frame.position.motion.x >> 14;
            move_y = (long)frame.position.motion.y >> 14;
            base_x = sprite[held_sprite].x.value;
            set_sprite_motion(held_sprite,
                (long)(keep_ecx(project_x + move_x - base_x) << 13),
#ifdef HELD_PROJECT
                (long)((player_y + move_y - sprite[held_sprite].y.value) << 13),
#else
                (long)((keep_ebx(player_y + move_y) -
                        keep_edi(sprite[held_sprite].y.value)) << 13),
#endif
                0, 1024, 1024, 0);
#endif

            if ((int)(short)(sprite[held_sprite].cstat & 0x80) != 0)
                half_height = ((Dword)tile_height[sprite[held_sprite].tile] *
                               sprite[held_sprite].yrepeat) << 1;
            else
                half_height = 0;

            get_z_range((long)sprite[held_sprite].x.value, (long)sprite[held_sprite].y.value,
                        (long)sprite[held_sprite].z, sprite[held_sprite].sector,
                        &frame.ceiling_z, &frame.ceiling_hit, &frame.floor_z,
                        &frame.floor_hit, 128, 0);

            next_z = sprite[held_sprite].z +
                     ((long)(player_z - sprite[held_sprite].z + vertical_bias) >> 4);
            /* The original stores the signed difference before its
             * negation on both clamps. The replay checks both writes. */
            if ((long)(next_z + half_height) > frame.floor_z) {
                vertical_bias = player_z - sprite[held_sprite].z;
                vertical_bias = 0UL - (player_z - sprite[held_sprite].z);
                sprite[held_sprite].z = (Dword)frame.floor_z - half_height;
            }
            if ((long)(next_z - half_height) < frame.ceiling_z) {
                vertical_bias = player_z - sprite[held_sprite].z;
                vertical_bias = 0UL - (player_z - sprite[held_sprite].z);
                sprite[held_sprite].z = (Dword)frame.ceiling_z + half_height;
            }
            sprite[held_sprite].z +=
                (long)(player_z - sprite[held_sprite].z + vertical_bias) >> 2;
        } else {
            held_sprite_type = 0;
            holding_sprite = 0;
            sprite[held_sprite].xvel =
                (unsigned short)(((Dword)sprite[held_sprite].x.low_word - held_previous_x.low_word) << 4);
            sprite[held_sprite].yvel =
                (unsigned short)(((Dword)sprite[held_sprite].y.low_word - held_previous_y.low_word) << 4);
            sprite[held_sprite].zvel = -220;
            add_listed_sprite(held_sprite);
        }
    } else if (holding_sprite != 0 && held_sprite_type != 0) {
        holding_sprite = 0;
        if (held_sprite >= 0) {
            deletesprite(held_sprite);
            held_sprite = -1;
        }
    }

    if (mouse_motion_disabled != 0 && holding_sprite == 0 && release_timer == 0)
        release_timer = 1;
    if (release_timer > 0) {
        if (advance_clock != 0)
            ++release_timer;
        if (as_eax(release_timer) >= 8) {
            mouse_motion_disabled = 0;
            release_timer = 0;
        }
    } else {
        mouse_motion_disabled = holding_sprite;
    }
}
