#include "menurows.h"

/* The two main menus share captions. The options row switches between
 * the two gore captions at runtime. */
#pragma data_seg("CONST", "DATA")
const char new_game_caption[] = "NEW GAME";
const char options_caption[] = "OPTIONS";
const char load_menu_title[] = "LOAD GAME";
const char save_menu_title[] = "SAVE GAME";
const char help_caption[] = "HELP";
const char intro_caption[] = "VIEW INTRO";
const char resume_caption[] = "BACK TO GAME";
const char quit_caption[] = "QUIT";
const char gore_on_caption[] = "GOREFEST";
const char graphics_caption[] = "GRAPHICS OPTIONS";
const char sound_caption[] = "SOUND OPTIONS";
const char settings_menu_title[] = "CONTROLLER OPTIONS";
const char general_caption[] = "GENERAL OPTIONS";
const char return_caption[] = "PREVIOUS MENU";
const char confirm_yes_caption[] = "YES INDEED";
const char confirm_no_caption[] = "NO ACTUALLY";
const char keyboard_caption[] = "KEYBOARD";
const char mouse_caption[] = "MOUSE";
const char joystick_caption[] = "JOYSTICKS";
const char headset_caption[] = "VR HEADSETS";

const char game_configuration_filename[] = "config.dat";
const unsigned char menu_on_caption[] = "ON ";
const unsigned char menu_off_caption[] = "OFF";
const char options_menu_title[] = "GAME OPTIONS";
const char gore_off_caption[] = "WUSSY JAMBOREE";
const char save_slot_name_format[] = "%-16s";
const char save_preview_filename[] = "sss.g00";
const char save_preview_format[] = "sss.g%02d";
const char save_names_filename[] = "svgmnms.sav";
const char save_names_open_error[] = "MEN_saveGameOption: cant open save names file";
const char confirm_menu_title[] = "LEAVING GAME";
const unsigned char main_menu_title[] = "MAIN MENU";
const unsigned char loading_caption[] = "LOADING";
#pragma data_seg()

#define MAIN_ROWS(new_game, resume) \
    MENU_ROW(new_game, 0, new_game_caption), ACTION(options_caption), \
    DISABLED(load_menu_title), DISABLED(save_menu_title), \
    ACTION(help_caption), DISABLED(intro_caption), \
    MENU_ROW(resume, 0, resume_caption), ACTION(quit_caption)

MenuRecord main_menu_records[8] = { MAIN_ROWS(1, 0) };
MenuRecord pause_records[8] = { MAIN_ROWS(0, 1) };

/* Only the first six slots are entered in the options list. */
MenuRecord options_records[8] = {
    ACTION(gore_on_caption), DISABLED(graphics_caption),
    ACTION(sound_caption), ACTION(settings_menu_title),
    ACTION(general_caption), ACTION(return_caption)
};
MenuRecord confirm_records[2] = {
    ACTION(confirm_yes_caption), ACTION(confirm_no_caption)
};

#define EMPTY_NAME "     EMPTY      "
char save_names[10][17] = {
    EMPTY_NAME, EMPTY_NAME, EMPTY_NAME, EMPTY_NAME, EMPTY_NAME,
    EMPTY_NAME, EMPTY_NAME, EMPTY_NAME, EMPTY_NAME, EMPTY_NAME
};

MenuRecord controller_records[5] = {
    ACTION(keyboard_caption), ACTION(mouse_caption),
    DISABLED(joystick_caption), DISABLED(headset_caption),
    ACTION(return_caption)
};

unsigned char save_slot_preview_enabled = 0;
unsigned char editing_save_slot_name = 0;
unsigned char menu_redraw_pending = 0;
unsigned long menu_animation_clock = 0;
