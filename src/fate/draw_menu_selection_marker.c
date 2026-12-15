#define MENU_MARKER_TILE 0x824

#pragma pack(1)
typedef struct {
    unsigned char flags;
    short type;
    char reserved_before_tile[4];
    long tile;
    long zoom;
    char reserved_before_y[2];
    short y;
    short marker_scale;
} MenuMarkerEntry;
#pragma pack()

extern short menu_tile_frame, tilesizy[];
extern long menu_marker_scale[];
extern long presentation_width, presentation_height;
extern void rotatesprite(long, long, long, short, short, signed char, unsigned char,
                         unsigned char, long, long, long, long);
#pragma aux rotatesprite modify exact [eax edx ebx ecx];

/* The selected row and projected y survive the first renderer call. */
extern long hold_marker_y(long);
#pragma aux hold_marker_y = parm [edi] value [edi] modify exact [];
extern long index_in_esi(long);
#pragma aux index_in_esi = parm [esi] value [esi] modify exact [];

void draw_menu_selection_marker(int selected, int ignored, MenuMarkerEntry **items);
#pragma aux draw_menu_selection_marker parm routine [eax] [edx] [ebx] modify exact [eax edx ebx];
void draw_menu_selection_marker(int selected, int ignored, MenuMarkerEntry **items)
{
    long index = index_in_esi((short)selected);
    MenuMarkerEntry **row = items + index;
    MenuMarkerEntry *entry = *row;
    long y, height, right, bottom;
    short type;

    if (!entry->marker_scale)
        return;

    height = tilesizy[MENU_MARKER_TILE];
    y = entry->y;
    type = entry->type;
    y += height >> 1;
    bottom = presentation_height;
    y -= height >> 2;
    right = presentation_width;
    --bottom;
    --right;

    if (type == 6) {
        if (!entry->tile)
            return;
        rotatesprite(90 * 65536L, 100 * 65536L, entry->zoom, 512, entry->tile, 0, 0, 0x44,
                     0, 0, right, bottom);
    } else {
        y = hold_marker_y(y);
        rotatesprite(32 * 65536L, (unsigned long)y << 16, menu_marker_scale[entry->marker_scale],
                     0, MENU_MARKER_TILE + menu_tile_frame, 0, 0, 2, 0, 0, right, bottom);
        rotatesprite(288 * 65536L, (unsigned long)y << 16, menu_marker_scale[(*row)->marker_scale],
                     0, MENU_MARKER_TILE + menu_tile_frame, 0, 0, 2, 0, 0,
                     presentation_width - 1, presentation_height - 1);
    }
}
