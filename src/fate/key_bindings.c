#include "keydata.h"
#include "menuinit.h"
#include "menurows.h"

/* Set 1 scan codes. The interrupt handler folds an E0 prefix into bit 7. */
const char *key_scan_names[256] = {
    "",      "ESC",   "1",     "2",     "3",     "4",     "5",     "6",
    "7",     "8",     "9",     "0",     "-",     "=",     "BKSPC", "TAB",
    "Q",     "W",     "E",     "R",     "T",     "Y",     "U",     "I",
    "O",     "P",     "[",     "]",     "ENTER", "LCTRL", "A",     "S",
    "D",     "F",     "G",     "H",     "J",     "K",     "L",     ";",
    "'",     "`",     "LSHFT", "\\",    "Z",     "X",     "C",     "V",
    "B",     "N",     "M",     ",",     ".",     "/",     "RSHFT", "KPD *",
    "L ALT", "SPACE", "CPSLK", "F1",    "F2",    "F3",    "F4",    "F5",
    "F6",    "F7",    "F8",    "F9",    "F10",   "KP NL", "SCRLK", "KPD 7",
    "KPD 8", "KPD 9", "KPD -", "KPD 4", "KPD 5", "KPD 6", "KPD +", "KPD 1",
    "KPD 2", "KPD 3", "KPD 0", "KPD .", "",      "",      "",      "F11",
    "F12",   "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "KP EN", "RCTRL", "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "KPD /", "",      "PRSCR",
    "R ALT", "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "HOME",
    "UPARW", "PG UP", "",      "L ARW", "",      "R ARW", "",      "END",
    "DNARW", "PG DN", "INS",   "DEL",   "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
    "",      "",      "",      "",      "",      "",      "",      "",
};

/* Each caption occupies thirteen display columns. */
#define BINDINGS(A) \
    A( 0, "MOVE FORWARD ", 0xc8) \
    A( 1, "MOVE BACKWARD", 0xd0) \
    A( 2, "TURN LEFT    ", 0xcb) \
    A( 3, "TURN RIGHT   ", 0xcd) \
    A( 4, "RUN MODE     ", 0x2a) \
    A( 5, "STRAFE MODE  ", 0xb8) \
    A( 6, "WEAPON USE 1 ", 0x1d) \
    A( 7, "OPEN/CLOSE   ", 0x39) \
    A( 8, "JUMP         ", 0x1e) \
    A( 9, "DUCK         ", 0x2c) \
    A(10, "LOOK UP      ", 0xc9) \
    A(11, "LOOK DOWN    ", 0xd1) \
    A(12, "LOOK CENTER  ", 0xc7) \
    A(13, "STRAFE LEFT  ", 0x33) \
    A(14, "STRAFE RIGHT ", 0x34) \
    A(15, "MAP MODE     ", 0x0f) \
    A(16, "MAP ZOOM IN  ", 0x0c) \
    A(17, "MAP ZOOM OUT ", 0x0d) \
    A(18, "WEAPON USE 2 ", 0x38) \
    A(19, "STATUS METERS", 0x1f) \
    A(20, "INVENTORY    ", 0x1c) \
    A(21, "TOSS GRENADE ", 0x2d) \
    A(22, "RUN LOCK     ", 0x13) \
    A(23, "INV DISASMBLE", 0x20) \
    A(24, "MOUSE LK UPDN", 0xd3)

#define KEY_DECL(index, label, scan) { index, label },
KeyAction key_actions[KEY_ACTION_COUNT] = {
    BINDINGS(KEY_DECL)
};

/* The initialized bindings follow eight zero bytes. */
unsigned char key_reserved[8] = { 0 };

#define SCAN(index, label, scan) scan,
unsigned char default_key_bindings[KEY_ACTION_COUNT] = { BINDINGS(SCAN) };
unsigned char active_key_bindings[KEY_ACTION_COUNT] = { BINDINGS(SCAN) };

/* Two columns of editable rows, thirteen on the left and twelve on the right. */
#define ROW(index, label, scan) \
    { 1, 0, { key_menu_rows[index] }, { 0 }, \
      2 + (index / 13) * 160, 20 + (index % 13) * 10, 0 },
MenuRecord key_records[KEY_ACTION_COUNT] = {
    BINDINGS(ROW)
};
#undef ROW
#undef SCAN
#undef KEY_DECL
#undef BINDINGS

extern MenuRecord *key_action_entries[], *key_confirm_entries[];

#define KEY_DEFAULTS_TITLE "KEYBOARD DEFAULTS"
MenuRecord key_confirm_records[2] = {
    ACTION("RESET TO DEFAULTS"), ACTION("PREVIOUS MENU")
};
MenuRecord key_action_records[3] = {
    ACTION("KEYBOARD CONFIGURE"), ACTION(KEY_DEFAULTS_TITLE), ACTION("PREVIOUS MENU")
};

void initialize_key_menu(void)
{
    int index;
    INIT_ENTRIES(index, key_entries, key_records, KEY_ACTION_COUNT);
    INIT_ENTRIES(index, key_action_entries, key_action_records, 3);
    INIT_ENTRIES(index, key_confirm_entries, key_confirm_records, 2);
}

#ifdef FATE_DOS_SHORT_NAMES
#include "keyvalid.c"
#else
#include "validate_key_binding.c"
#endif

void reset_key_bindings(void)
{
    int index = 0;

    do {
        ++index;
        active_key_bindings[index - 1] = default_key_bindings[index - 1];
    } while (index < KEY_ACTION_COUNT);
}

#ifdef FATE_DOS_SHORT_NAMES
#include "cfmreset.c"
#include "keybind.c"
#include "keyset.c"
#else
#include "confirm_reset_key_bindings.c"
#include "run_key_binding_menu.c"
#include "run_keyboard_settings.c"
#endif
