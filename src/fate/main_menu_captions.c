/* Stored menu captions, in their original table order. */
#pragma data_seg("_DATA", "DATA")
char main_menu_captions[222] =
    "\0"
    "\0"
    "NEW GAME\0"
    "OPTIONS\0"
    "LOAD GAME\0"
    "SAVE GAME\0"
    "HELP\0"
    "VIEW INTRO\0"
    "BACK TO GAME\0"
    "QUIT\0"
    "GOREFEST\0"
    "GRAPHICS OPTIONS\0"
    "SOUND OPTIONS\0"
    "CONTROLLER OPTIONS\0"
    "GENERAL OPTIONS\0"
    "PREVIOUS MENU\0"
    "YES INDEED\0"
    "NO ACTUALLY\0"
    "KEYBOARD\0"
    "MOUSE\0"
    "JOYSTICKS\0"
    "VR HEADSETS\0";
#pragma data_seg()
typedef char main_menu_captions_size_check[sizeof(main_menu_captions) == 222 ? 1 : -1];
