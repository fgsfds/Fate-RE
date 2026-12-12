/* Weapon animation state machine. The complete Watcom object matches.
 * Clock subtraction wraps in 32 bits. Signed word narrowing follows Watcom.
 * Frame lookup addresses the mutable DATA image, including slot-zero reads
 * before the nominal frame table. Lookups must stay inside DATA.
 * Definition slots and displayed/selected/requested slots must be 0..7.
 */
typedef struct {
    short base_tile, ready_tile;
    short lower_start, lower_end;
    short primary_start, primary_end, primary_fire, primary_projectile;
    short secondary_start, secondary_end, secondary_fire, secondary_projectile;
} WeaponAnimation;

enum {
    WEAPON_COUNT = 8,
    ROW_UNIT = 8,
    ROW_UNITS = sizeof(WeaponAnimation) / ROW_UNIT,
    FRAME_OFFSET_BASE = 0x12868,
    DEFAULT_WEAPON_TILE = 1053,
    IDLE = 0,
    LOWERING = 1,
    START_RAISING = 2,
    RAISING = 3,
    FIRING = 4
};

typedef char animation_size_check[sizeof(WeaponAnimation) == 24 ? 1 : -1];
extern const WeaponAnimation weapon_animations[WEAPON_COUNT];
/* A complete DATA-image view keeps reachable non-table reads in bounds. */
extern short weapon_frame_words[0x28a300UL / sizeof(short)];
extern volatile unsigned long game_clock;
extern unsigned long last_frame_tick;
extern volatile short weapon_input_bits, weapon_action, weapon_animation_state;
extern volatile short selected_weapon, displayed_weapon, weapon_tile;
extern volatile short frame_direction, animation_limit, requested_weapon;
extern volatile short projectile_frame, projectile_type;
extern short weapon_x_offset, weapon_y_offset;

extern void fire_player_projectile(short type);
#pragma aux fire_player_projectile parm [eax] modify exact [eax];

/* Keep real values in the registers used by the original compiler.
 * These Watcom identities contain no instructions and change no register. */
extern int in_eax(int);
#pragma aux in_eax = "" parm nomemory [eax] value [eax] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = "" parm nomemory [edx] value [edx] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = "" parm nomemory [ax] value [ax] modify exact [];
extern short in_bx(short);
#pragma aux in_bx = "" parm nomemory [bx] value [bx] modify exact [];
extern short in_cx(short);
#pragma aux in_cx = "" parm nomemory [cx] value [cx] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = "" parm nomemory [dx] value [dx] modify exact [];
extern short in_si(short);
#pragma aux in_si = "" parm nomemory [si] value [si] modify exact [];
extern short in_di(short);
#pragma aux in_di = "" parm nomemory [di] value [di] modify exact [];

/* Watcom indexes a 24-byte definition as three eight-byte units. */
#define ROW(units) \
    ((const WeaponAnimation *)((const char *)&weapon_animations + (units) * ROW_UNIT))

void update_weapon_animation(void);
#pragma aux update_weapon_animation modify exact [eax];
void update_weapon_animation(void)
{
    int index;
    short advance;
    int active_state;
    short state, request, selected, displayed;
    short tile, limit, next, previous, fire_tile, direction;
    short frame, x, y;
    short ready_tile;
    int offset;

    if ((long)(game_clock - last_frame_tick) > 6) {
        last_frame_tick = game_clock;
        advance = in_eax(1);
    } else {
        advance = in_eax(0);
    }
    state = in_dx(weapon_animation_state);
    if (state != IDLE)
        goto advance_animation;

    /* The mask retains bits 13 to 15 after signed promotion. */
    request = in_ax((short)((weapon_input_bits >> 13) & 7));
    selected = in_bx(selected_weapon);
    requested_weapon = request;
    if (request != selected) {
        tile = in_ax(weapon_animations[selected].lower_start);
        /* Re-promote the word for the second indexed load. */
        index = in_edx((short)(selected & 0xffffU));
        weapon_tile = tile;
        offset = in_eax(index * ROW_UNITS);
        state = in_di(LOWERING);
        limit = in_ax(ROW(offset)->lower_end);
        displayed_weapon = selected;
        animation_limit = limit;
        tile = in_ax(weapon_tile);
        limit = animation_limit;
        weapon_animation_state = state;
        if (tile > limit)
            goto reverse;
        frame_direction = in_cx(0);
        goto offsets;
    reverse:
        frame_direction = -1;
        goto offsets;
    }

    /* The two actions have distinct frame sets and share a single call. */
    if (in_eax(weapon_action) == 1) {
        request = in_ax(requested_weapon);
        index = in_edx(request);
        displayed_weapon = request;
        tile = in_ax(weapon_animations[index].primary_start);
        index = in_edx(requested_weapon);
        weapon_tile = tile;
        limit = in_ax(weapon_animations[index].primary_end);
        index = in_edx(requested_weapon);
        animation_limit = limit;
        fire_tile = in_ax(weapon_animations[index].primary_fire);
        index = in_edx(requested_weapon);
        projectile_frame = fire_tile;
        offset = in_eax(index * ROW_UNITS);
        state = in_bx(FIRING);
        direction = ROW(offset)->primary_projectile;
        limit = in_cx(animation_limit);
        projectile_type = direction;
        tile = in_ax(weapon_tile);
        weapon_animation_state = state;
        direction = (short)((tile <= limit) - 1);
        fire_tile = in_si(projectile_frame);
        frame_direction = direction;
        if (fire_tile == weapon_tile)
            fire_player_projectile(projectile_type);
        goto offsets;
    }
    if (in_eax(weapon_action) != 2)
        goto offsets;
    if (weapon_animations[requested_weapon].secondary_start == 0)
        goto offsets;

    request = in_ax(requested_weapon);
    index = in_edx(request);
    displayed_weapon = request;
    tile = in_ax(weapon_animations[index].secondary_start);
    index = in_edx(requested_weapon);
    weapon_tile = tile;
    limit = in_ax(weapon_animations[index].secondary_end);
    index = in_edx(requested_weapon);
    animation_limit = limit;
    fire_tile = weapon_animations[index].secondary_fire;
    index = in_edx(requested_weapon);
    projectile_frame = fire_tile;
    offset = in_eax(index * ROW_UNITS);
    state = in_si(FIRING);
    direction = ROW(offset)->secondary_projectile;
    limit = in_di(animation_limit);
    projectile_type = direction;
    tile = in_ax(weapon_tile);
    weapon_animation_state = state;
    direction = (short)((tile <= limit) - 1);
    fire_tile = in_dx(projectile_frame);
    frame_direction = direction;
    if (fire_tile == weapon_tile)
        fire_player_projectile(projectile_type);
    goto offsets;

advance_animation:
    active_state = state;
    if (active_state == LOWERING) {
        if (frame_direction == 0) {
            tile = in_dx(weapon_tile);
            if (tile >= animation_limit)
                goto begin_raising;
            if (advance)
                weapon_tile = in_dx((short)(tile + 1));
            goto offsets;
        begin_raising:
            weapon_animation_state = START_RAISING;
            goto offsets;
        }
        tile = in_dx(weapon_tile);
        if (tile <= animation_limit)
            goto begin_raising;
        if (advance)
            weapon_tile = in_si((short)(tile - 1));
        goto offsets;
    }

    if (active_state == START_RAISING) {
        state = in_dx(RAISING);
        request = requested_weapon;
        weapon_animation_state = state;
        index = request;
        displayed_weapon = request;
        offset = in_eax(index * ROW_UNITS);
        tile = in_dx(ROW(offset)->base_tile);
        limit = ROW(offset)->ready_tile;
        weapon_tile = tile;
        animation_limit = limit;
        if (tile > limit)
            goto reverse;
        frame_direction = in_si(0);
        goto offsets;
    }

    next = weapon_tile;
    previous = weapon_tile;
    next = (short)(next + 1);
    previous = (short)(previous - 1);
    if (active_state == RAISING) {
        if (frame_direction == 0) {
            tile = weapon_tile;
            if (tile >= animation_limit)
                goto raised;
            if (advance)
                weapon_tile = next;
            goto offsets;
        raised:
            selected_weapon = requested_weapon;
            weapon_animation_state = in_ax(IDLE);
            goto offsets;
        }
        tile = weapon_tile;
        if (tile <= animation_limit)
            goto finish_raising;
        if (advance)
            weapon_tile = previous;
        goto offsets;
    finish_raising:
        request = requested_weapon;
        state = in_si(IDLE);
        selected_weapon = request;
        weapon_animation_state = state;
        goto offsets;
    }

    if (active_state != FIRING || !advance)
        goto offsets;
    direction = in_si(frame_direction);
    if (direction == 0) {
        tile = in_ax(weapon_tile);
        if (tile >= animation_limit)
            goto ready;
        fire_tile = in_si(projectile_frame);
        weapon_tile = next;
        if (next == fire_tile)
            fire_player_projectile(projectile_type);
        goto offsets;
    ready:
        request = requested_weapon;
        index = request;
        displayed_weapon = request;
        ready_tile = weapon_animations[index].ready_tile;
        weapon_animation_state = direction;
        goto store_ready_tile;
    }
    tile = in_dx(weapon_tile);
    if (tile <= animation_limit)
        goto ready_reverse;
    /* The reverse path tests the original tick a second time. */
    if (!advance)
        goto offsets;
    fire_tile = in_dx(projectile_frame);
    weapon_tile = previous;
    if (previous == fire_tile)
        fire_player_projectile(projectile_type);
    goto offsets;
ready_reverse:
    weapon_animation_state = in_ax(IDLE);
    request = requested_weapon;
    index = request;
    displayed_weapon = request;
    ready_tile = weapon_animations[index].ready_tile;

store_ready_tile:
    weapon_tile = ready_tile;

offsets:
    displayed = in_si(displayed_weapon);
    if (displayed != 0) {
        index = in_edx((int)displayed * (int)sizeof(WeaponAnimation));
        frame = in_bx(weapon_tile);
        frame = (short)(frame - ((const WeaponAnimation *)
                      ((const char *)&weapon_animations + index))->base_tile);
    } else {
        frame = (short)(weapon_tile - DEFAULT_WEAPON_TILE);
    }
    /* Each slot holds 24 pairs of signed words, or 96 bytes. */
    index = in_edx((int)displayed_weapon * 3);
    offset = (int)frame * 4 + index * 32;
    x = in_dx(*(short *)((char *)&weapon_frame_words + FRAME_OFFSET_BASE + offset));
    y = *(short *)((char *)&weapon_frame_words + FRAME_OFFSET_BASE + 2 + offset);
    weapon_x_offset = x;
    weapon_y_offset = y;
}
