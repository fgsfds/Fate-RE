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

void collect_input(void)
{
    short horizontal, vertical, bound;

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
            keyboard_strafe = MAX(SUB(keyboard_strafe, 3UL * strafe_step), SUB(0, strafe_limit));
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
    if (KEY(forward) > 0 || (active_mouse_buttons & 2))
        keyboard_forward = MIN(ADD(keyboard_forward, 12), 127);
    if (KEY(backward) > 0)
        keyboard_forward = MAX(SUB(keyboard_forward, 12), -128);
    if (KEY(strafe_left) > 0)
        keyboard_strafe = MIN(ADD(keyboard_strafe, 3UL * strafe_step), strafe_limit);
    if (KEY(strafe_right) > 0)
        keyboard_strafe = MAX(SUB(keyboard_strafe, 3UL * strafe_step), SUB(0, strafe_limit));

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
    if (cursor_mode || map_mode) {
        horizontal = 0;
        vertical = 0;
        active_mouse_buttons = 0;
        if (!map_mode) {
            cursor_x += mouse_dx;
            cursor_y += mouse_dy;
            cursor_x = CLAMP(cursor_x, 316, 988);
            cursor_y = CLAMP(cursor_y, 364, 440);
            map_x = cursor_x >> 2;
            map_scale_or_y = cursor_y >> 2;
            if (mouse_buttons & 2)
                cursor_mode = 0;
        } else if (!(mouse_buttons & 2)) {
            map_x -= mouse_dx;
            map_scale_or_y -= mouse_dy;
            map_scale_or_y = CLAMP(map_scale_or_y, 256, 2048);
            bound = map_scale_or_y - (map_scale_or_y >> 3);
            map_x = CLAMP(map_x, -bound, bound);
        } else {
            map_offset_y += mouse_dy;
            map_offset_y = CLAMP(map_offset_y, -256, 256);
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

    if (KEY(adjust_view) == 1) {
        adjust_view_held = 1;
    } else if (adjust_view_held == 1) {
        adjust_view_held = 0;
        view_adjustment = 100;
    }
    if (!KEY(strafe)) {
        if (++mouse_history_index > 3)
            mouse_history_index = 0;
        /* Only the upper bound is checked. A negative index can reach
         * another DATA field, so keep the original flat address arithmetic. */
        *(short *)((unsigned long)mouse_history +
                   sizeof(short) * mouse_history_index) = horizontal;
        smoothed_mouse_dx = (mouse_history[0] + mouse_history[1] +
                             mouse_history[2] + mouse_history[3]) >> 2;
        if (adjust_view_held) {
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
                CLAMP((signed char)local_input.forward - vertical * 8, -128, 127);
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
    local_input.buttons |= ((active_mouse_buttons & 1) > (saved_mouse_buttons & 1)) << 11;

    if ((active_mouse_buttons & 1) && !button_latch_disabled) {
        if ((prior_action_word >> 13) & 7)
            button_alternate = 0;
        if (!primary_button_latch && !secondary_button_latch) {
            if (!button_alternate) {
                KEY(action_11) = 1;
                primary_button_latch = 1;
                button_alternate = 1;
            } else {
                KEY(latched_secondary) = 1;
                secondary_button_latch = 1;
                button_alternate = 0;
            }
        }
    } else {
        if (primary_button_latch == 1) {
            primary_button_latch = 0;
            KEY(action_11) = 0;
        }
        if (secondary_button_latch == 1) {
            secondary_button_latch = 0;
            KEY(latched_secondary) = 0;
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
