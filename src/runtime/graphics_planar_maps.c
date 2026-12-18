/* VGA rotate operations and two-bit interleaved plane masks. */
typedef struct {
    unsigned char rotate[4];
    unsigned char colors[4];
} PlanarMaps;
#pragma data_seg("_DATA", "DATA")
PlanarMaps graphics_planar_maps = {
    { 0, 0x18, 0x08, 0x10 },
    { 0, 3, 12, 15 }
};
#pragma data_seg()
typedef char planar_maps_size_check[sizeof(PlanarMaps) == 8 ? 1 : -1];
