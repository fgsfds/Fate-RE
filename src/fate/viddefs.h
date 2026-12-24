#ifndef FATE_VIDEO_DEFAULTS_H
#define FATE_VIDEO_DEFAULTS_H

/* The default resolution is word-aligned in the code segment. */
#pragma pack(2)
struct VideoModeDefault {
    unsigned long mode_index;
    short width;
    short height;
};
#pragma pack()

extern const struct VideoModeDefault video_mode_default;

#endif
