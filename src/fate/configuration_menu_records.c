#include "menurows.h"

/* Each dialog owns its copy of PREVIOUS MENU. Preserve the original
 * spelling and the fixed-width button labels used to format the rows. */
#pragma data_seg("CONST", "DATA")
const char first_demo_caption[] = "PYMANDROS DEMO";
const char second_demo_caption[] = "LESYRGIA DEMO";
const char demo_return_caption[] = "PREVIOUS MENU";
static const char demo_caption_padding = 0;

const char inventory_caption[] = "INVENTORY";
const char key_help_caption[] = "KEY DEFAULTS";
const char help_back_title[] = "ABOUT";
const char help_return_caption[] = "PREVIOUS MENU";
const char next_page_caption[] = "PG FOREWARD";
const char previous_page_caption[] = "PG BACKWARD";
const char help_page_title[] = "GAME PLAY HELP";
const char help_menu_title[] = "HELP OPTIONS";
static const char help_caption_padding = 0;

const char mouse_enable_caption[] = "MOUSE ENABLE ";
const char mouse_left_caption[] = "LEFT BUTTON  ";
const char mouse_middle_caption[] = "MIDDLE BUTTON";
const char mouse_right_caption[] = "RIGHT BUTTON ";
const char mouse_left_name[] = "L BTN        ";
const char mouse_middle_name[] = "M BTN        ";
const char mouse_right_name[] = "R BTN        ";
const char mouse_x_caption[] = "MOUSE X RATE";
const char mouse_y_caption[] = "MOUSE Y RATE";
const char mouse_return_caption[] = "PREVIOUS MENU";
const char mouse_sensitivity_caption[] = "MOUSE SENSITIVITY";
const char mouse_buttons_caption[] = "MOUSE BUTTONS";
const char mouse_sensitivity_title[] = "MOUSE CALIBRATION";
const float mouse_sensitivity_multiplier = 10.0f;
const double mouse_sensitivity_divisor = 10.0;
const char mouse_row_format[] = "%s %s";
const char mouse_blank[] = "";
const char mouse_empty_format[] = "%s %13s";
const char mouse_menu_title[] = "MOUSE CONFIG";
const char mouse_menu_prompt[] = "PRESS MOUSE BUTTON";
const char mouse_settings_title[] = "MOUSE OPTIONS";
static const char mouse_caption_padding[3] = { 0 };
#pragma data_seg()

MenuRecord demo_records[3] = {
    ACTION(first_demo_caption), ACTION(second_demo_caption), DISABLED(demo_return_caption)
};
static unsigned char demo_padding = 0;

MenuRecord help_records[4] = {
    ACTION(inventory_caption), ACTION(key_help_caption),
    DISABLED(help_back_title), ACTION(help_return_caption)
};
/* The about screen activates only its first slot. */
MenuRecord help_back_records[3] = { ACTION(help_return_caption) };
MenuRecord help_extra_records[3] = {
    ACTION(next_page_caption), ACTION(previous_page_caption), ACTION(help_return_caption)
};

static unsigned char mouse_label_padding[2] = { 0 };
const char *mouse_button_captions[4] = {
    mouse_enable_caption, mouse_left_caption, mouse_middle_caption, mouse_right_caption
};
static unsigned char mouse_reserved[4] = { 0 };
unsigned char mouse_button_bindings[3] = { 6, 7, 0 };
const char *mouse_button_names[3] = { mouse_left_name, mouse_middle_name, mouse_right_name };
MenuRecord mouse_button_records[3] = {
    SLIDER(mouse_x_caption), SLIDER(mouse_y_caption), ACTION(mouse_return_caption)
};
MenuRecord mouse_records[3] = {
    ACTION(mouse_sensitivity_caption), DISABLED(mouse_buttons_caption), ACTION(mouse_return_caption)
};

/* The independent input probe also uses these two sensitivity defaults. */
#ifdef FATE_DOS_SHORT_NAMES
#include "mousedef.c"
#else
#include "mouse_defaults.c"
#endif
int pending_mouse_action = -1;
unsigned short previous_mouse_action = 0;
static unsigned char mouse_state_padding = 0;
