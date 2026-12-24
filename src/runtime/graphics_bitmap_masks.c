/* The unaligned blitter indexes the first row by bit offset. The second
 * lookup starts on its final byte, so index zero reads the shared 0x01. */
#pragma data_seg("_TEXT", "CODE")
#define SKIP_LEFT(n) (0xffu >> (n))
#define KEEP_LEFT(n) ((0xffu << (8 - (n))) & 0xffu)
#define KEEP_RIGHT(n) ((1u << (n)) - 1)

const unsigned char bitmap_edge_masks[3][8] = {
    { SKIP_LEFT(0), SKIP_LEFT(1), SKIP_LEFT(2), SKIP_LEFT(3),
      SKIP_LEFT(4), SKIP_LEFT(5), SKIP_LEFT(6), SKIP_LEFT(7) },
    { KEEP_LEFT(1), KEEP_LEFT(2), KEEP_LEFT(3), KEEP_LEFT(4),
      KEEP_LEFT(5), KEEP_LEFT(6), KEEP_LEFT(7), KEEP_LEFT(8) },
    { KEEP_RIGHT(1), KEEP_RIGHT(2), KEEP_RIGHT(3), KEEP_RIGHT(4),
      KEEP_RIGHT(5), KEEP_RIGHT(6), KEEP_RIGHT(7), KEEP_RIGHT(8) }
};
#pragma data_seg()
