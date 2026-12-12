/* Initialized board scripts and the adjacent animation tables.
 * The final board 7 trigger sector also supplies slot 0 frame 0's X.
 * Store that shared word once in the trigger list. */
#include "animrow.h"

typedef struct {
    short triggers[2];
    short encounter[7];
    short exit_initialized;
    short exit_sequence[6];
    short clock, reserved;
} EncounterDefaults;
typedef struct { long x, y; } BoardPosition;
typedef struct { short x, y; } ScreenOffset;
typedef struct {
    short first_y;
    ScreenOffset first[WEAPON_FRAMES - 1];
    ScreenOffset remaining[WEAPON_COUNT - 1][WEAPON_FRAMES];
} FrameTail;

typedef char encounter_size_check[sizeof(EncounterDefaults) == 36 ? 1 : -1];
typedef char position_size_check[sizeof(BoardPosition) == 8 ? 1 : -1];
typedef char frame_tail_size_check[sizeof(FrameTail) == 766 ? 1 : -1];

EncounterDefaults encounter_defaults = {
    {0, 0}, {12, 2331, 2391, 833, 838, 843, -1},
    0, {12, 2441, 2470, 833, 843, -1}, 0, 0
};

short board5_actors[4] = {81, 82, 83, 84};
BoardPosition board5_destinations[4] = {
    {-43776, 3072}, {-43008, 4608}, {-44288, 5632}, {-43776, 6656}
};

long board7_key_consumed = 0;
short board7_reset = 0, board7_present = 0, board7_previous_present = 0;
short board7_trigger_sectors[16] = {
    87, 76, 75, 74, 72, 86, 80, 79, 78, 77, 56, 57, 58, 59, 60, 159
};

FrameTail weapon_frame_tail = {
    106,
    {{202, 108}, {253, 124}, {0, 0}, {25, 109}, {0, 133}, {12, 160}},
    {
        {
            {191, 175}, {160, 160}, {142, 144}, {141, 157}, {146, 170}, {150, 183},
            {149, 137}, {151, 122}, {144, 142}, {157, 183}, {115, 45}, {59, 0},
            {0, 0}, {40, 38}, {57, 136}, {0, 0}, {0, 0}, {142, 167}
        },
        {
            {155, 186}, {147, 157}, {138, 147}, {126, 130}, {138, 147}, {147, 157},
            {155, 186}, {0, 0}, {131, 110}, {136, 135}, {135, 131}, {133, 133}
        },
        {
            {140, 166}, {0, 146}, {0, 131}, {0, 116}, {0, 98}, {0, 124},
            {0, 126}, {0, 140}
        }
    }
};

WeaponAnimation weapon_animations[WEAPON_COUNT] = {
    {0, 0, 0, 0, 1057, 1059, 1057, 0, 1053, 1055, 1053, 0},
    {1033, 1035, 1036, 1038, 1039, 1041, 1040, 2, 1042, 1050, 1048, 0},
    {1021, 1024, 1025, 1027, 1029, 1032, 1030, 1, 0, 0, 0, 0},
    {1067, 1069, 1069, 1067, 1073, 1073, 1073, 3, 1070, 1072, 1070, 1}
};
