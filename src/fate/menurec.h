#ifndef FATE_MENU_RECORD_H
#define FATE_MENU_RECORD_H

/* Type 6 rows show a saved-game preview. Sliders reuse the two dwords
 * at offsets 7 and 11. Input rows keep their binding at offset 7.
 * The caption can also point at an editable name. */
#pragma pack(1)
typedef struct {
    unsigned char enabled;
    short kind;
    union {
        const char *caption;
        char *name;
    } text;
    union {
        int binding;
        struct { long value, limit; } slider;
        struct { long tile, scale; } preview;
    } detail;
    short reserved, y, marker_scale;
} MenuRecord;
#pragma pack()
typedef char CheckMenuRecord[sizeof(MenuRecord) == 21 ? 1 : -1];

#endif
