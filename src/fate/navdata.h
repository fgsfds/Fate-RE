#ifndef FATE_NAVDATA_H
#define FATE_NAVDATA_H

#pragma pack(push, 1)

typedef struct {
    unsigned char *waypoints;
    unsigned char *sector_workspace;
    unsigned char *next_hops;
    short width;
    long ceiling_trace;
    long floor_trace;
} RouteRecord;

typedef struct {
    long zone_bounds[36];
    unsigned char zone_transitions[243];
    long zone_01_waypoints[22];
    unsigned char zone_01_next_hops[100];
    long zone_02_waypoints[22];
    unsigned char zone_02_next_hops[100];
    long zone_03_waypoints[14];
    unsigned char zone_03_next_hops[36];
    long zone_04_waypoints[22];
    unsigned char zone_04_next_hops[100];
    long zone_05_waypoints[36];
    unsigned char zone_05_next_hops[289];
    long zone_06_waypoints[12];
    unsigned char zone_06_next_hops[25];
    long zone_07_waypoints[12];
    unsigned char zone_07_next_hops[25];
    long zone_08_waypoints[16];
    unsigned char zone_08_next_hops[49];
    long zone_09_waypoints[16];
    unsigned char zone_09_next_hops[49];
} CommonNavigation;

typedef struct {
    long zone_bounds[60];
    unsigned char zone_transitions[675];
    long zone_01_waypoints[10];
    unsigned char zone_01_next_hops[16];
    long zone_02_waypoints[24];
    unsigned char zone_02_next_hops[121];
    long zone_03_waypoints[20];
    unsigned char zone_03_next_hops[81];
    long zone_04_waypoints[12];
    unsigned char zone_04_next_hops[25];
    long zone_05_waypoints[16];
    unsigned char zone_05_next_hops[49];
    long zone_06_waypoints[16];
    unsigned char zone_06_next_hops[49];
    long zone_07_waypoints[8];
    unsigned char zone_07_next_hops[9];
    long zone_08_waypoints[8];
    unsigned char zone_08_next_hops[9];
    long zone_09_waypoints[18];
    unsigned char zone_09_next_hops[64];
    long zone_10_waypoints[6];
    unsigned char zone_10_next_hops[4];
    long zone_11_waypoints[6];
    unsigned char zone_11_next_hops[4];
    long zone_12_waypoints[6];
    unsigned char zone_12_next_hops[4];
    long zone_13_waypoints[8];
    unsigned char zone_13_next_hops[9];
    long zone_14_waypoints[10];
    unsigned char zone_14_next_hops[16];
    long zone_15_waypoints[6];
    unsigned char zone_15_next_hops[4];
} NavigationBoard16;

typedef struct {
    long zone_bounds[96];
    unsigned char zone_transitions[1728];
    long zone_01_waypoints[24];
    unsigned char zone_01_next_hops[121];
    long zone_02_waypoints[20];
    unsigned char zone_02_next_hops[81];
    long zone_03_waypoints[18];
    unsigned char zone_03_next_hops[64];
    long zone_04_waypoints[20];
    unsigned char zone_04_next_hops[81];
    long zone_05_waypoints[10];
    unsigned char zone_05_next_hops[16];
    long zone_06_waypoints[12];
    unsigned char zone_06_next_hops[25];
    long zone_07_waypoints[12];
    unsigned char zone_07_next_hops[25];
    long zone_08_waypoints[36];
    unsigned char zone_08_next_hops[289];
    long zone_09_waypoints[12];
    unsigned char zone_09_next_hops[25];
    long zone_10_waypoints[22];
    unsigned char zone_10_next_hops[100];
    long zone_11_waypoints[16];
    unsigned char zone_11_next_hops[49];
    long zone_12_waypoints[16];
    unsigned char zone_12_next_hops[49];
    long zone_13_waypoints[36];
    unsigned char zone_13_next_hops[289];
    long zone_14_waypoints[20];
    unsigned char zone_14_next_hops[81];
    long zone_15_waypoints[12];
    unsigned char zone_15_next_hops[25];
    long zone_16_waypoints[18];
    unsigned char zone_16_next_hops[64];
    long zone_17_waypoints[14];
    unsigned char zone_17_next_hops[36];
    long zone_18_waypoints[14];
    unsigned char zone_18_next_hops[36];
    long zone_19_waypoints[16];
    unsigned char zone_19_next_hops[49];
    long zone_20_waypoints[16];
    unsigned char zone_20_next_hops[49];
    long zone_21_waypoints[16];
    unsigned char zone_21_next_hops[49];
    long zone_22_waypoints[20];
    unsigned char zone_22_next_hops[81];
    long zone_23_waypoints[20];
    unsigned char zone_23_next_hops[81];
    long zone_24_waypoints[26];
    unsigned char zone_24_next_hops[144];
} NavigationBoard18;

typedef struct {
    long zone_bounds[60];
    unsigned char zone_transitions[675];
    long zone_01_waypoints[10];
    unsigned char zone_01_next_hops[16];
    long zone_02_waypoints[32];
    unsigned char zone_02_next_hops[225];
    long zone_03_waypoints[20];
    unsigned char zone_03_next_hops[81];
    long zone_04_waypoints[26];
    unsigned char zone_04_next_hops[144];
    long zone_05_waypoints[16];
    unsigned char zone_05_next_hops[49];
    long zone_06_waypoints[16];
    unsigned char zone_06_next_hops[49];
    long zone_07_waypoints[8];
    unsigned char zone_07_next_hops[9];
    long zone_08_waypoints[8];
    unsigned char zone_08_next_hops[9];
    long zone_09_waypoints[18];
    unsigned char zone_09_next_hops[64];
    long zone_10_waypoints[6];
    unsigned char zone_10_next_hops[4];
    long zone_11_waypoints[6];
    unsigned char zone_11_next_hops[4];
    long zone_12_waypoints[6];
    unsigned char zone_12_next_hops[4];
    long zone_13_waypoints[8];
    unsigned char zone_13_next_hops[9];
    long zone_14_waypoints[10];
    unsigned char zone_14_next_hops[16];
    long zone_15_waypoints[6];
    unsigned char zone_15_next_hops[4];
} NavigationBoard19;

typedef struct {
    long zone_bounds[36];
    unsigned char zone_transitions[243];
    long zone_01_waypoints[22];
    unsigned char zone_01_next_hops[100];
    long zone_02_waypoints[8];
    unsigned char zone_02_next_hops[9];
    long zone_03_waypoints[16];
    unsigned char zone_03_next_hops[49];
    long zone_04_waypoints[18];
    unsigned char zone_04_next_hops[64];
    long zone_05_waypoints[22];
    unsigned char zone_05_next_hops[100];
    long zone_06_waypoints[10];
    unsigned char zone_06_next_hops[16];
    long zone_07_waypoints[16];
    unsigned char zone_07_next_hops[49];
    long zone_08_waypoints[26];
    unsigned char zone_08_next_hops[144];
    long zone_09_waypoints[12];
    unsigned char zone_09_next_hops[25];
} NavigationBoard20;

typedef struct {
    long zone_bounds[64];
    unsigned char zone_transitions[768];
    long zone_01_waypoints[52];
    unsigned char zone_01_next_hops[625];
    long zone_02_waypoints[24];
    unsigned char zone_02_next_hops[121];
    long zone_03_waypoints[10];
    unsigned char zone_03_next_hops[16];
    long zone_04_waypoints[20];
    unsigned char zone_04_next_hops[81];
    long zone_05_waypoints[16];
    unsigned char zone_05_next_hops[49];
    long zone_06_waypoints[14];
    unsigned char zone_06_next_hops[36];
    long zone_07_waypoints[16];
    unsigned char zone_07_next_hops[49];
    long zone_08_waypoints[24];
    unsigned char zone_08_next_hops[121];
    long zone_09_waypoints[8];
    unsigned char zone_09_next_hops[9];
    long zone_10_waypoints[8];
    unsigned char zone_10_next_hops[9];
    long zone_11_waypoints[42];
    unsigned char zone_11_next_hops[400];
    long zone_12_waypoints[26];
    unsigned char zone_12_next_hops[144];
    long zone_13_waypoints[40];
    unsigned char zone_13_next_hops[361];
    long zone_14_waypoints[14];
    unsigned char zone_14_next_hops[36];
    long zone_15_waypoints[24];
    unsigned char zone_15_next_hops[121];
    long zone_16_waypoints[52];
    unsigned char zone_16_next_hops[625];
} NavigationBoard21;

typedef struct {
    long zone_bounds[44];
    unsigned char zone_transitions[363];
    long zone_01_waypoints[6];
    unsigned char zone_01_next_hops[4];
    long zone_02_waypoints[24];
    unsigned char zone_02_next_hops[121];
    long zone_03_waypoints[8];
    unsigned char zone_03_next_hops[9];
    long zone_04_waypoints[50];
    unsigned char zone_04_next_hops[576];
    long zone_05_waypoints[14];
    unsigned char zone_05_next_hops[36];
    long zone_06_waypoints[12];
    unsigned char zone_06_next_hops[25];
    long zone_07_waypoints[24];
    unsigned char zone_07_next_hops[121];
    long zone_08_waypoints[22];
    unsigned char zone_08_next_hops[100];
    long zone_09_waypoints[6];
    unsigned char zone_09_next_hops[4];
    long zone_10_waypoints[6];
    unsigned char zone_10_next_hops[4];
    long zone_11_waypoints[22];
    unsigned char zone_11_next_hops[100];
} NavigationBoard22;

typedef struct {
    long zone_bounds[36];
    unsigned char zone_transitions[243];
    long zone_01_waypoints[6];
    unsigned char zone_01_next_hops[4];
    long zone_02_waypoints[44];
    unsigned char zone_02_next_hops[441];
    long zone_03_waypoints[12];
    unsigned char zone_03_next_hops[25];
    long zone_04_waypoints[6];
    unsigned char zone_04_next_hops[4];
    long zone_05_waypoints[6];
    unsigned char zone_05_next_hops[4];
    long zone_06_waypoints[6];
    unsigned char zone_06_next_hops[4];
    long zone_07_waypoints[22];
    unsigned char zone_07_next_hops[100];
    long zone_08_waypoints[6];
    unsigned char zone_08_next_hops[4];
    long zone_09_waypoints[8];
    unsigned char zone_09_next_hops[9];
} NavigationBoard23;

typedef struct {
    long zone_bounds[44];
    unsigned char zone_transitions[363];
    long zone_01_waypoints[50];
    unsigned char zone_01_next_hops[576];
    long zone_02_waypoints[10];
    unsigned char zone_02_next_hops[16];
    long zone_03_waypoints[16];
    unsigned char zone_03_next_hops[49];
    long zone_04_waypoints[10];
    unsigned char zone_04_next_hops[16];
    long zone_05_waypoints[54];
    unsigned char zone_05_next_hops[676];
    long zone_06_waypoints[6];
    unsigned char zone_06_next_hops[4];
    long zone_07_waypoints[12];
    unsigned char zone_07_next_hops[25];
    long zone_08_waypoints[54];
    unsigned char zone_08_next_hops[676];
    long zone_09_waypoints[6];
    unsigned char zone_09_next_hops[4];
    long zone_10_waypoints[8];
    unsigned char zone_10_next_hops[9];
    long zone_11_waypoints[6];
    unsigned char zone_11_next_hops[4];
    unsigned char alignment_padding[2];
} NavigationBoard25;

struct BoardNavigationLayouts {
    CommonNavigation boards_01_to_15[15];
    NavigationBoard16 board_16;
    unsigned char padding_before_17[1];
    CommonNavigation board_17;
    NavigationBoard18 board_18;
    unsigned char padding_before_19[3];
    NavigationBoard19 board_19;
    unsigned char padding_before_20[2];
    NavigationBoard20 board_20;
    unsigned char padding_before_21[1];
    NavigationBoard21 board_21;
    unsigned char padding_before_22[1];
    NavigationBoard22 board_22;
    unsigned char padding_before_23[1];
    NavigationBoard23 board_23;
    unsigned char padding_before_24[2];
    CommonNavigation board_24;
    NavigationBoard25 board_25;
};
#pragma pack(pop)

typedef char RouteRecordSize[sizeof(RouteRecord) == 22 ? 1 : -1];

typedef char BoardNavigationDataSize[sizeof(struct BoardNavigationLayouts) == 56008 ? 1 : -1];

extern struct BoardNavigationLayouts board_path_data;

#endif
