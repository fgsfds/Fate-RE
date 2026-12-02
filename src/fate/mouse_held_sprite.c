/* Update the mouse-held sprite and the release input lockout. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    unsigned short low_word;
} Coordinate;

#pragma pack(push, 1)
typedef struct { long x, y, z; } Position;
#pragma pack(pop)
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
extern volatile Dword vertical_bias;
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
void update_mouse_held_sprite(void);
#pragma aux update_mouse_held_sprite parm [] modify exact [eax];
void update_mouse_held_sprite(void)
{
    HeldSpriteFrame frame;
    Sprite *held;
    short index;
    unsigned angle;
    Dword forward_cos, forward_sin, side, half_height;
    Dword player_delta_z, next_z, current_z, vertical_target;

    if (held_sprite_type != 0 && cursor_mode == 0) {
        if ((mouse_buttons & 1) != 0) {
            if (holding_sprite < 1) {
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
                held_sprite = (short)index;
                frame.position.motion.y = (Dword)sine_table[player_angle & 2047] << 8;
                set_sprite_motion(index, (long)frame.position.motion.x, (long)frame.position.motion.y,
                                  0, 1024, 1024, 0);
            }

            held = &sprite[held_sprite];
            held_previous_x.value = held->x.value;
            held_previous_z = held->z;
            held_previous_y.value = held->y.value;
            if ((mouse_buttons & 2) != 0)
                vertical_bias = (Dword)mouse_vertical << 5;

            angle = (unsigned)player_angle;
            forward_cos = (Dword)sine_table[(angle + 512) & 2047];
            forward_sin = (Dword)sine_table[angle & 2047];
            frame.position.motion.x = (forward_cos * (Dword)mouse_forward) << 1;
            frame.position.motion.y = (forward_sin * (Dword)mouse_forward) << 1;
            side = (Dword)mouse_side;
            frame.position.motion.x -= ((Dword)sine_table[(angle + 1024) & 2047] * side) << 1;
            frame.position.motion.y -= (forward_cos * side) << 1;

            index = held_sprite;
            held = &sprite[index];
            frame.position.motion.x = player_x + ((long)frame.position.motion.x >> 14);
            frame.position.motion.y = player_y + ((long)frame.position.motion.y >> 14);
            set_sprite_motion(index, (long)((frame.position.motion.x - held->x.value) << 13),
                              (long)((frame.position.motion.y - held->y.value) << 13),
                              0, 1024, 1024, 0);

            held = &sprite[held_sprite];
            half_height = 0;
            if ((held->cstat & 0x80) != 0)
                half_height = ((Dword)tile_height[held->tile] * held->yrepeat) << 1;

            get_z_range((long)held->x.value, (long)held->y.value, (long)held->z, held->sector,
                        &frame.ceiling_z, &frame.ceiling_hit, &frame.floor_z,
                        &frame.floor_hit, 128, 0);

            held = &sprite[held_sprite];
            current_z = held->z;
            player_delta_z = player_z - current_z;
            vertical_target = vertical_bias + player_delta_z;
            next_z = current_z + ((long)vertical_target >> 4);
            if ((long)(next_z + half_height) > frame.floor_z) {
                vertical_bias = player_delta_z;
                vertical_bias = 0UL - player_delta_z;
                held->z = (Dword)frame.floor_z - half_height;
            }
            if ((long)(next_z - half_height) < frame.ceiling_z) {
                held = &sprite[held_sprite];
                player_delta_z = player_z - held->z;
                vertical_bias = player_delta_z;
                held->z = (Dword)frame.ceiling_z + half_height;
                vertical_bias = 0UL - player_delta_z;
            }
            held = &sprite[held_sprite];
            current_z = held->z;
            vertical_target = player_z - current_z + vertical_bias;
            held->z = current_z + ((long)vertical_target >> 2);
        } else {
            index = held_sprite;
            held = &sprite[index];
            held_sprite_type = 0;
            held->xvel = (unsigned short)(((Dword)held->x.low_word - held_previous_x.low_word) << 4);
            held->yvel = (unsigned short)(((Dword)held->y.low_word - held_previous_y.low_word) << 4);
            held->zvel = -220;
            holding_sprite = 0;
            add_listed_sprite(index);
        }
    } else if (holding_sprite != 0 && held_sprite_type != 0) {
        index = held_sprite;
        holding_sprite = 0;
        if (index >= 0) {
            deletesprite(index);
            held_sprite = -1;
        }
    }

    if (mouse_motion_disabled != 0 && holding_sprite == 0 && release_timer == 0)
        release_timer = 1;
    if (release_timer > 0) {
        if (advance_clock != 0)
            ++release_timer;
        if (release_timer >= 8) {
            mouse_motion_disabled = 0;
            release_timer = 0;
        }
    } else {
        mouse_motion_disabled = holding_sprite;
    }
}
