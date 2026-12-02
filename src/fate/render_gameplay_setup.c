/* Camera and split-view setup for a private renderer context. */
typedef union {
    unsigned long full;
    short low_word;
} RenderWordHome;

typedef struct {
    RenderWordHome player;
    long zoom, z, horizon, y, x;
    unsigned char viewport_homes[0x28];
    long selection_winner, focus_y, focus_x, viewport_number;
    RenderWordHome angle;
} RenderSetupFrame;

typedef struct {
    unsigned long low, high;
} WideDword;

typedef char renderer_frame_width[(sizeof(RenderSetupFrame) == 0x54 &&
                                   sizeof(long) == 4 && sizeof(short) == 2) ? 1 : -1];

#define WRAP_ADD(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define WRAP_SUB(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))
#define WRAP_MUL(a, b) ((long)((unsigned long)(a) * (unsigned long)(b)))
#define PAIR_SHIFT(v, bits) (((v).low >> (bits)) | ((v).high << (32 - (bits))))
#define MAP_ONLY (-32769L)
#define SINGLE_VIEW (-32770L)

extern volatile long player_x[16], player_y[16], player_z[16];
extern volatile long player_horizon[16], player_zoom[16];
extern volatile short player_angle[16];
extern volatile long previous_x[16], previous_y[16], previous_z[16];
extern volatile long previous_horizon[16], previous_zoom[16];
extern volatile short previous_angle[16];
extern volatile unsigned char player_mode[16], network_enabled, video_backend;
extern volatile short player_count, first_player, next_player[16];
extern volatile unsigned char player_in_split_view[16];
extern volatile long viewport_age[16], smoothratio;

extern void dointerpolations(void);
#pragma aux dointerpolations modify exact [eax];
extern void apply_crush_view_kick(void);
#pragma aux apply_crush_view_kick modify exact [eax];

extern long clamp_eax(long), ratio_edx(long), player_esi(long);
#pragma aux clamp_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ratio_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux player_esi = "" parm [esi] value [esi] modify exact [];

/* Split the dword product into unsigned limbs before sign correction.
   The low dword is the same for signed and unsigned multiplication. */
static void multiply_pair(WideDword *product, long left, long right)
{
    unsigned long a = (unsigned long)left;
    unsigned long b = (unsigned long)right;
    unsigned long low_a = a & 0xffffUL, high_a = a >> 16;
    unsigned long low_b = b & 0xffffUL, high_b = b >> 16;
    unsigned long low = low_a * low_b;
    unsigned long middle = low_a * high_b + (low >> 16);
    unsigned long high = high_a * high_b + (middle >> 16);

    middle = (middle & 0xffffUL) + high_a * low_b;
    high += middle >> 16;
    if (left < 0)
        high -= b;
    if (right < 0)
        high -= a;
    product->low = (middle << 16) | (low & 0xffffUL);
    product->high = high;
}

static unsigned long scale16(long delta, long fraction)
{
    WideDword product;
    multiply_pair(&product, delta, fraction);
    return PAIR_SHIFT(product, 16);
}

static long squared_distance12(long delta_x, long delta_y)
{
    WideDword x, y, sum;
    multiply_pair(&x, delta_x, delta_x);
    multiply_pair(&y, delta_y, delta_y);
    sum.low = x.low + y.low;
    sum.high = x.high + y.high + (sum.low < x.low);
    return (long)PAIR_SHIFT(sum, 12);
}

/* The private frame formal supplies the owner's initial slot contents
   and exposes the volatile updates made by the original setup. */
long render_gameplay_setup(unsigned long, long, volatile RenderSetupFrame);
#pragma aux render_gameplay_setup parm caller [eax] [edx] [] value [eax] modify exact [eax edx];
long render_gameplay_setup(unsigned long player_carrier, long fraction, volatile RenderSetupFrame frame)
{
    WideDword angle_product;
    long player, slot, count, x, y, z, horizon, zoom, angle;
    long old_value, current, ratio, delta, partial_clamp, distance;
    long score, best, weight, increase, remaining, focus_x, focus_y;
    unsigned long scaled;
    unsigned char mode;

    frame.player.full = player_carrier;
    partial_clamp = clamp_eax(fraction < 65536L ? fraction : 65536L);
    if (partial_clamp <= 0)
        fraction = 0;
    else if (fraction >= 65536L)
        fraction = 65536L;

    player = player_esi(frame.player.low_word);
    smoothratio = ratio_edx(fraction);
    dointerpolations();
    apply_crush_view_kick();

    current = player_x[player];
    old_value = previous_x[player];
    ratio = smoothratio;
    scaled = scale16(WRAP_SUB(current, old_value), ratio);
    x = previous_x[player];
    old_value = previous_y[player];
    x = WRAP_ADD(x, scaled);

    current = player_y[player];
    ratio = smoothratio;
    delta = WRAP_SUB(current, old_value);
    frame.x = x;
    scaled = scale16(delta, ratio);
    y = previous_y[player];
    old_value = previous_z[player];
    y = WRAP_ADD(y, scaled);

    current = player_z[player];
    ratio = smoothratio;
    delta = WRAP_SUB(current, old_value);
    frame.y = y;
    scaled = scale16(delta, ratio);
    z = previous_z[player];
    frame.z = WRAP_ADD(z, scaled);

    current = player_horizon[player];
    old_value = previous_horizon[player];
    ratio = smoothratio;
    scaled = scale16(WRAP_SUB(current, old_value), ratio);
    horizon = previous_horizon[player];
    old_value = previous_zoom[player];
    horizon = WRAP_ADD(horizon, scaled);

    current = player_zoom[player];
    ratio = smoothratio;
    delta = WRAP_SUB(current, old_value);
    frame.horizon = horizon;
    scaled = scale16(delta, ratio);
    zoom = previous_zoom[player];
    zoom = WRAP_ADD(zoom, scaled);

    angle = player_angle[player];
    frame.zoom = zoom;
    old_value = previous_angle[player];
    delta = ((angle + 1024 - old_value) & 2047) - 1024;
    ratio = smoothratio;
    multiply_pair(&angle_product, delta, ratio);
    angle = (unsigned short)previous_angle[player];
    scaled = (angle_product.high & 0xffff0000UL) | (unsigned long)angle;
    scaled += PAIR_SHIFT(angle_product, 16);
    mode = player_mode[player];
    frame.angle.full = scaled;

    if (mode == 2)
        return MAP_ONLY;
    if (player_count <= 1 || network_enabled)
        return SINGLE_VIEW;

    if (video_backend == 2) {
        for (slot = first_player; slot >= 0; slot = next_player[slot])
            player_in_split_view[slot] = 0;
        player = frame.player.low_word;
        player_in_split_view[player] = 1;
        focus_x = player_x[player];
        frame.focus_y = player_y[player];
        count = player_count;
        frame.focus_x = focus_x;
        frame.viewport_number = (count >> 2) + 1;

        while (frame.viewport_number > 0) {
            best = (-2147483647L - 1L);
            for (slot = first_player; slot >= 0; slot = next_player[slot]) {
                if (player_in_split_view[slot] != 0)
                    continue;
                focus_x = frame.focus_x;
                focus_y = frame.focus_y;
                y = player_y[slot];
                x = player_x[slot];
                distance = squared_distance12(WRAP_SUB(x, focus_x), WRAP_SUB(y, focus_y));
                if (distance < 64)
                    score = 16384;
                else if (distance > 16384)
                    score = 64;
                else
                    score = 1048576L / distance;

                score = WRAP_MUL(score, viewport_age[slot]);
#define MOVED(position, previous) (current = (position)[slot], current != (previous)[slot])
                if (MOVED(player_x, previous_x) || MOVED(player_y, previous_y) ||
                    MOVED(player_z, previous_z) || MOVED(player_angle, previous_angle) ||
                    MOVED(player_horizon, previous_horizon))
                    score = WRAP_ADD(score, score);
#undef MOVED
                if (score > best) {
                    best = score;
                    frame.selection_winner = slot;
                }
            }

            for (slot = first_player; slot >= 0; slot = next_player[slot]) {
                increase = viewport_age[slot] >> 3;
                weight = viewport_age[slot];
                viewport_age[slot] = WRAP_ADD(weight, increase + 1);
            }
            slot = frame.selection_winner;
            remaining = WRAP_SUB(frame.viewport_number, 1);
            viewport_age[slot] = 0;
            frame.viewport_number = remaining;
            player_in_split_view[slot] = 1;
        }
    } else {
        for (slot = first_player; slot >= 0; slot = next_player[slot])
            player_in_split_view[slot] = 1;
    }

    /* The split continuation receives the first-player iterator. */
    slot = first_player;
    frame.viewport_number = 0;
    return slot;
}

/* This guard also receives the owner loop backedge, independently of setup. */
int render_gameplay_view_selected(long player);
#pragma aux render_gameplay_view_selected parm [eax] value [eax] modify exact [eax];
int render_gameplay_view_selected(long player)
{
    return player_in_split_view[player] != 0;
}
