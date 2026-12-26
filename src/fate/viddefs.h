#ifndef FATE_VIDEO_DEFAULTS_H
#define FATE_VIDEO_DEFAULTS_H

struct ResolutionIndices {
    short width;
    short height;
};
typedef char CheckVideoResolutionPair[sizeof(struct ResolutionIndices) == 4 ? 1 : -1];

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
