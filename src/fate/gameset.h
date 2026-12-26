#ifndef FATE_GAME_SETTINGS_H
#define FATE_GAME_SETTINGS_H

/* The configuration file stores two levels followed by two enable flags. */
typedef struct {
    long level_a, level_b, flag_a, flag_b;
} AudioSettings;

extern AudioSettings stored_audio_settings;
extern unsigned char mouse_button_bindings[3];

#endif
