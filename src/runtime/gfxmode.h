#ifndef FATE_GRAPHICS_MODE_TABLE_H
#define FATE_GRAPHICS_MODE_TABLE_H

struct graphics_device;

/* DOS packs the mode word immediately before the 32-bit device pointer. */
#pragma pack(push, 1)
struct video_mode_entry {
    short mode;
    const struct graphics_device *device;
};
#pragma pack(pop)

/* The next runtime object begins on a dword boundary. */
#pragma pack(push, 4)
union video_mode_map {
    struct video_mode_entry entries[23];
    unsigned long alignment;
};
#pragma pack(pop)

extern union video_mode_map video_device_table;

#endif
