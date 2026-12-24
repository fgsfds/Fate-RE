/* Duplicate each color bit into the corresponding pair of planes. */
#pragma data_seg("_TEXT", "CODE")
enum { LOW_PLANES = 3, HIGH_PLANES = 3 << 2 };
const unsigned char planar_color_pairs[4] = {
    0, LOW_PLANES, HIGH_PLANES, LOW_PLANES | HIGH_PLANES
};
#pragma data_seg()
