/* Collect the five-byte local record consumed by faketimerhandler.
 * The keyboard interrupt updates the key array and the FIFO indices. */
#pragma pack(1)
typedef struct {
    unsigned char forward, strafe, turn;
    short buttons;
} Input;
#pragma pack()
typedef char check_record_size[sizeof(Input) == 5 ? 1 : -1];

extern Input local_input;
extern unsigned char input_mode, key_toggle_mode, toggled_mode;
extern volatile unsigned char key_state[256];
extern short selection_1_enabled, selection_2_enabled, selection_3_enabled;
extern short selection_4_enabled, selection_5_enabled, selection_6_enabled;
extern short selection_7_enabled;
extern short selection_2_stock, selection_2_alternate_stock, selection_3_stock;
extern short selection_4_stock, selection_5_stock, selection_6_stock;
extern short selection_7_stock;
extern long selection;

extern unsigned char key_strafe, key_left, key_right, key_toggle_word, key_reset_view;
extern long keyboard_turn, keyboard_strafe, strafe_step, strafe_limit;
extern unsigned short toggled_word;
extern long view_adjustment;
extern unsigned char key_forward, key_backward, key_strafe_left, key_strafe_right;

extern short mouse_dx, mouse_dy, mouse_buttons;
extern short active_mouse_buttons;
extern long keyboard_forward;
extern int getmousevalues(short *, short *, short *);
extern void scale_mouse(short *, short *);
extern unsigned char cursor_mode, key_adjust_view, adjust_view_held;
extern short cursor_x, cursor_y, map_mode, map_x, map_scale_or_y, map_offset_y;
extern short mouse_motion_disabled, mouse_history_index;
extern short mouse_history[4];
extern short smoothed_mouse_dx;

extern unsigned char key_action_0, key_action_1, key_action_2, key_action_3;
extern unsigned char key_action_4, key_action_5, key_action_10, key_action_11;
extern unsigned char key_action_12, key_run, key_latched_secondary;
extern short saved_mouse_buttons;
extern short button_latch_disabled, primary_button_latch, secondary_button_latch;
extern short button_alternate, prior_action_word, brightness;

extern volatile unsigned char key_fifo_read, key_fifo_write;
extern unsigned char brightness_palette[768];
extern void setbrightness(long level, const unsigned char *rgb);

/* Keep the signed comparisons after 32-bit wraparound. */
#define ADD(a,b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define SUB(a,b) ((long)((unsigned long)(a) - (unsigned long)(b)))
#define KEY(k) key_state[key_##k]
#define MAX(a,b) ((a) > (b) ? (a) : (b))
#define MIN(a,b) ((a) < (b) ? (a) : (b))
#define CLAMP(x,lo,hi) MIN(MAX(x,lo),hi)

/* Watcom 10.0a emits this function in one piece. Three 10.5 builds
 * recover the remaining instructions between the earlier phase units.
 * Each empty identity constrains a value to one register, with no body. */
#if defined(INPUT_MAP) || defined(INPUT_LATCH) || defined(INPUT_MOTION)
#define INPUT_105
#ifdef INPUT_LATCH
#define collect_input collect_button_latches
extern long at_clear(long);
#pragma aux at_clear = parm [eax] value [eax] modify exact [eax];
#elif defined(INPUT_MAP)
#define collect_input collect_map_controls
#else
#define collect_input collect_mouse_motion
#endif

extern long at_eax(long);
#pragma aux at_eax = parm [eax] value [eax] modify exact [];
extern long at_ebx(long);
#pragma aux at_ebx = parm [ebx] value [ebx] modify exact [];
extern long at_ecx(long);
#pragma aux at_ecx = parm [ecx] value [ecx] modify exact [];
extern long at_esi(long);
#pragma aux at_esi = parm [esi] value [esi] modify exact [];
extern short at_ax(short);
#pragma aux at_ax = parm [ax] value [ax] modify exact [];
extern short at_bx(short);
#pragma aux at_bx = parm [bx] value [bx] modify exact [];
extern short at_si(short);
#pragma aux at_si = parm [si] value [si] modify exact [];
extern unsigned char at_bh(unsigned char);
#pragma aux at_bh = parm [bh] value [bh] modify exact [];
extern unsigned char at_bl(unsigned char);
#pragma aux at_bl = parm [bl] value [bl] modify exact [];
extern unsigned char at_ch(unsigned char);
#pragma aux at_ch = parm [ch] value [ch] modify exact [];
#ifdef INPUT_LATCH
extern long at_edx(long);
#pragma aux at_edx = parm [edx] value [edx] modify exact [];
extern long at_edi(long);
#pragma aux at_edi = parm [edi] value [edi] modify exact [];
extern short at_cx(short);
#pragma aux at_cx = parm [cx] value [cx] modify exact [];
#endif

/* Test the lower-clamped value against the high limit. As with CLAMP,
 * evaluate the coordinate again on the lower arm. */
#define CLAMP_COORD(coord, low, high) { \
    long value = at_ebx(coord); \
    if (MAX(value, low) < (high)) { \
        value = at_ebx(coord); \
        value = MAX(value, low); \
    } else { \
        value = (high); \
    } \
    (coord) = (short)at_ebx(value); \
}
#define MAP_BUTTON at_ebx((short)(at_bx(mouse_buttons) & 2))
#ifdef INPUT_MOTION
#define FORWARD_BUTTON at_eax((short)((unsigned char)at_ax(active_mouse_buttons) & 2))
#define PRIMARY_BUTTON at_eax((short)((unsigned char)at_ax(active_mouse_buttons) & 1))
#define store_forward at_eax
#else
#define FORWARD_BUTTON at_eax(at_ax((unsigned char)at_ax(active_mouse_buttons) & 2))
#define PRIMARY_BUTTON at_eax((short)(at_ax(active_mouse_buttons) & 1))
#define store_forward(value) (value)
#endif
#else
#define CLAMP_COORD(coord, low, high) ((coord) = CLAMP(coord, low, high))
#define MAP_BUTTON (mouse_buttons & 2)
#define FORWARD_BUTTON (active_mouse_buttons & 2)
#define PRIMARY_BUTTON (active_mouse_buttons & 1)
#define store_forward(value) (value)
#define at_bl(value) (value)
#define at_bh(value) (value)
#define at_ch(value) (value)
#define at_si(value) (value)
#define at_ebx(value) (value)
#endif

#if defined(INPUT_MAP) || defined(INPUT_LATCH)
#define REDUCE_STRAFE() { \
    long value = at_eax(SUB(keyboard_strafe, 3UL * strafe_step)); \
    long limit = at_ebx(SUB(0, strafe_limit)); \
    if (value <= limit) \
        value = limit; \
    keyboard_strafe = at_eax(value); \
}
#else
#define REDUCE_STRAFE() \
    (keyboard_strafe = MAX(SUB(keyboard_strafe, 3UL * strafe_step), SUB(0, strafe_limit)))
#endif

void collect_input(void)
{
    short horizontal, vertical;
#ifndef INPUT_105
    short bound;
#endif

    if (!input_mode) {
        if (KEY(toggle_mode)) {
            KEY(toggle_mode) = 0;
            toggled_mode ^= 1;
        }
        if (key_state[2] > 0) {
            key_state[2] = 0;
            selection = 0;
        }
        if (key_state[3] > 0) {
            key_state[3] = 0;
            if (selection_1_enabled == 1)
                selection = 1;
        }
        if (key_state[4] > 0) {
            key_state[4] = 0;
            if (selection_2_enabled == 1 &&
                (selection_2_stock > 0 || selection_2_alternate_stock > 0))
                selection = 2;
        }
        if (key_state[5] > 0) {
            key_state[5] = 0;
            if (selection_3_enabled == 1 && selection_3_stock > 0)
                selection = 3;
        }
        if (key_state[6] > 0) {
            key_state[6] = 0;
            if (selection_4_enabled == 1 && selection_4_stock > 0)
                selection = 4;
        }
        if (key_state[7] > 0) {
            key_state[7] = 0;
            if (selection_5_enabled == 1 && selection_5_stock > 0)
                selection = 5;
        }
        if (key_state[8] > 0) {
            key_state[8] = 0;
            if (selection_6_enabled == 1 && selection_6_stock > 0)
                selection = 6;
        }
        if (key_state[9] > 0) {
            key_state[9] = 0;
            if (selection_7_enabled == 1 && selection_7_stock > 0)
                selection = 7;
        }
    }

    if (!KEY(strafe)) {
        if (KEY(left) > 0)
            keyboard_turn = MAX(SUB(keyboard_turn, 48), -128);
        if (KEY(right) > 0)
            keyboard_turn = MIN(ADD(keyboard_turn, 48), 127);
    } else {
        if (KEY(left) > 0)
            keyboard_strafe = MIN(ADD(keyboard_strafe, 3UL * strafe_step), strafe_limit);
        if (KEY(right) > 0)
            REDUCE_STRAFE();
    }
    if (KEY(toggle_word) == 1) {
        KEY(toggle_word) = 0;
        toggled_word = ~toggled_word;
    }
    if (KEY(reset_view) == 1) {
        KEY(reset_view) = 0;
        view_adjustment = 100;
    }

    /* Forward movement still uses the previous button sample. */
    mouse_buttons = 0;
    getmousevalues(&mouse_dx, &mouse_dy, &mouse_buttons);
    scale_mouse(&mouse_dx, &mouse_dy);
    if (KEY(forward) > 0 || FORWARD_BUTTON)
        keyboard_forward = MIN(ADD(keyboard_forward, 12), 127);
    if (KEY(backward) > 0)
        keyboard_forward = MAX(SUB(keyboard_forward, 12), -128);
    if (KEY(strafe_left) > 0)
        keyboard_strafe = MIN(ADD(keyboard_strafe, 3UL * strafe_step), strafe_limit);
    if (KEY(strafe_right) > 0)
        REDUCE_STRAFE();

    /* Decay the three accumulated velocities before packing them. */
    if (keyboard_turn < 0)
        keyboard_turn = MIN(ADD(keyboard_turn, 36), 0);
    if (keyboard_turn > 0)
        keyboard_turn = MAX(SUB(keyboard_turn, 36), 0);
    if (keyboard_strafe < 0)
        keyboard_strafe = MIN(ADD(keyboard_strafe, 6), 0);
    if (keyboard_strafe > 0)
        keyboard_strafe = MAX(SUB(keyboard_strafe, 6), 0);
    if (keyboard_forward < 0)
        keyboard_forward = MIN(ADD(keyboard_forward, 6), 0);
    if (keyboard_forward > 0)
        keyboard_forward = MAX(SUB(keyboard_forward, 6), 0);
    local_input.forward = CLAMP(keyboard_forward, -120, 119);
    local_input.strafe = CLAMP(keyboard_strafe, -120, 119);
    local_input.turn = CLAMP(keyboard_turn, -112, 111);

    /* Cursor and map views consume mouse deltas before gameplay. */
    if (at_bl(cursor_mode) || map_mode) {
        horizontal = 0;
        vertical = 0;
        active_mouse_buttons = 0;
        if (!map_mode) {
            cursor_x += mouse_dx;
            cursor_y += mouse_dy;
            CLAMP_COORD(cursor_x, 316, 988);
            CLAMP_COORD(cursor_y, 364, 440);
#if defined(INPUT_MOTION)
            /* Keep both stores ordered when the two shifts are independent. */
            *(volatile short *)&map_x = cursor_x >> 2;
            *(volatile short *)&map_scale_or_y = cursor_y >> 2;
#elif defined(INPUT_LATCH)
            map_x = at_bx(at_ebx(at_ebx(cursor_x) >> 2));
            map_scale_or_y = at_bx(at_ebx(at_ebx(cursor_y) >> 2));
#elif defined(INPUT_MAP)
            map_x = at_ebx(at_ebx(cursor_x) >> 2);
            map_scale_or_y = at_ebx(at_ebx(cursor_y) >> 2);
#else
            map_x = cursor_x >> 2;
            map_scale_or_y = cursor_y >> 2;
#endif
            if (MAP_BUTTON)
                cursor_mode = at_bh(0);
        } else if (!MAP_BUTTON) {
            map_x -= mouse_dx;
            map_scale_or_y -= mouse_dy;
            CLAMP_COORD(map_scale_or_y, 256, 2048);
#ifdef INPUT_105
            /* The map can pan by seven eighths of its clamped scale.
             * The bound is positive and fits in a signed word. */
            {
                long position = at_ebx(map_scale_or_y);
                long limit = at_ebx(position - (position >> 3));
#ifdef INPUT_MAP
                long minimum = at_esi(limit);
#else
                long minimum = at_esi((short)limit);
#endif
                long x = at_ecx(map_x);
                minimum = at_esi(-minimum);
#ifdef INPUT_MOTION
                if (x <= minimum)
                    x = minimum;
#else
                x = at_ecx(MAX(x, minimum));
#endif
#ifdef INPUT_MAP
                position = limit;
#else
                position = at_ebx((short)limit);
#endif
                if (x < position) {
                    x = at_ecx(map_x);
                    position = at_ebx(-position);
                    if (x > position)
                        position = x;
                }
#ifdef INPUT_MOTION
                map_x = at_bx((short)position);
#else
                map_x = (short)at_ebx(position);
#endif
            }
#else
            bound = map_scale_or_y - (map_scale_or_y >> 3);
            map_x = CLAMP(map_x, -bound, bound);
#endif
        } else {
            map_offset_y += mouse_dy;
            CLAMP_COORD(map_offset_y, -256, 256);
        }
    } else if (!mouse_motion_disabled) {
        horizontal = mouse_dx;
        vertical = mouse_dy;
        active_mouse_buttons = mouse_buttons;
    } else {
        horizontal = 0;
        vertical = 0;
        active_mouse_buttons = 0;
    }

    if (at_ebx(KEY(adjust_view)) == 1) {
        adjust_view_held = 1;
    } else if (at_ebx(adjust_view_held) == 1) {
        adjust_view_held = 0;
        view_adjustment = 100;
    }
    if (!KEY(strafe)) {
        if (at_ebx(++mouse_history_index) > 3)
            mouse_history_index = 0;
        /* Only the upper bound is checked. A negative index can reach
         * another DATA field, so keep the original flat address arithmetic. */
        *(short *)((unsigned long)mouse_history +
                   sizeof(short) * mouse_history_index) = horizontal;
        smoothed_mouse_dx = (mouse_history[0] + mouse_history[1] +
                             mouse_history[2] + mouse_history[3]) >> 2;
        if (at_ch(adjust_view_held)) {
            if (vertical > 0) {
                view_adjustment = ADD(view_adjustment, 4);
                if (view_adjustment > 200)
                    view_adjustment = 200;
            } else if (vertical < 0) {
                view_adjustment = SUB(view_adjustment, 4);
                if (view_adjustment < 0)
                    view_adjustment = 0;
            }
        } else {
            local_input.forward =
                store_forward(CLAMP((signed char)local_input.forward - vertical * 8, -128, 127));
        }
    } else {
        smoothed_mouse_dx = 0;
        /* The network record stores bytes. Motion uses their signed values. */
        *(signed char *)&local_input.strafe +=
            CLAMP((signed char)local_input.turn - horizontal * 8, -128, 127);
    }

    /* Each action samples the interrupt-updated keys in this order. */
    local_input.buttons = (unsigned long)selection << 13;
    if (!input_mode)
        local_input.buttons |= (KEY(action_12) == 1) << 12;
    local_input.buttons |= KEY(action_0);
    local_input.buttons |= KEY(action_1) << 1;
    local_input.buttons |= KEY(action_4) << 4;
    local_input.buttons |= KEY(action_5) << 5;
    local_input.buttons |= KEY(run) << 8;
    local_input.buttons |= KEY(action_2) << 2;
    local_input.buttons |= KEY(action_3) << 3;
    local_input.buttons |= (KEY(action_10) == 1) << 10;
    local_input.buttons |= (KEY(action_11) == 1) << 11;
    {
#ifdef INPUT_LATCH
        short combined = at_cx(local_input.buttons |
            ((active_mouse_buttons & 1) > (saved_mouse_buttons & 1)) << 11);
        short down = at_ax(active_mouse_buttons & 1);
        local_input.buttons = at_cx(combined);
        if (at_eax(down) && !at_si(button_latch_disabled)) {
#else
        local_input.buttons |= ((active_mouse_buttons & 1) > (saved_mouse_buttons & 1)) << 11;
        if (PRIMARY_BUTTON && !at_si(button_latch_disabled)) {
#endif
            if ((prior_action_word >> 13) & 7)
                button_alternate = 0;
            if (!primary_button_latch && !secondary_button_latch) {
                if (!button_alternate) {
                    KEY(action_11) = 1;
#ifdef INPUT_LATCH
                    {
                        short latch = (short)at_edx(1);
                        primary_button_latch = latch;
                        button_alternate = latch;
                    }
#else
                    primary_button_latch = 1;
                    button_alternate = 1;
#endif
                } else {
                    KEY(latched_secondary) = 1;
#ifdef INPUT_LATCH
                    {
                        short latch = (short)at_edi(1);
                        short clear = (short)at_eax(0);
                        secondary_button_latch = latch;
                        button_alternate = clear;
                    }
#else
                    secondary_button_latch = 1;
                    button_alternate = 0;
#endif
                }
            }
        } else {
#ifdef INPUT_LATCH
            if (at_eax(primary_button_latch) == 1) {
                primary_button_latch = (short)at_edi(0);
#else
            if (primary_button_latch == 1) {
                primary_button_latch = 0;
#endif
                KEY(action_11) = 0;
            }
#ifdef INPUT_LATCH
            if (at_eax(secondary_button_latch) == 1) {
                secondary_button_latch = (short)at_clear(0);
#else
            if (secondary_button_latch == 1) {
                secondary_button_latch = 0;
#endif
                KEY(latched_secondary) = 0;
            }
        }
    }
    saved_mouse_buttons = active_mouse_buttons;
    if ((local_input.buttons & 0x0800) > 0 && selection == 3)
        saved_mouse_buttons &= ~1;
    if (key_state[0x57] > 0) {
        key_state[0x57] = 0;
        if (++brightness > 8)
            brightness = 0;
        setbrightness(brightness, brightness_palette);
    }

    if (input_mode) {
        /* Discard key/state pairs. Retain both volatile index reads
         * even though the pair itself is unused here. */
        while (key_fifo_read != key_fifo_write) {
            int key_index = key_fifo_read;
            int state_index = key_fifo_read;
            (void)key_index;
            (void)state_index;
            key_fifo_read = (key_fifo_read + 2) & 63;
        }
    }
}
