#include "emutbl.h"

/* Lookup tables used by the x87 emulator. */
#pragma data_seg("_TEXT", "CODE")

#define SLOT(n) { (((n)+1)&7)*10, (((n)-1)&7)*10, (n)<<11, (n) }
const X87Slot x87_state_slots[8] = {
    SLOT(0), SLOT(1), SLOT(2), SLOT(3), SLOT(4), SLOT(5), SLOT(6), SLOT(7)
};

/* Clear a tag, then select zero, valid, special or empty for that slot. */
#define TAGS(n) { (unsigned short)~(3U << (2*(n))), 1U << (2*(n)), \
                  0, 2U << (2*(n)), 3U << (2*(n)) }
const unsigned short x87_tag_masks[8][5] = {
    TAGS(0), TAGS(1), TAGS(2), TAGS(3), TAGS(4), TAGS(5), TAGS(6), TAGS(7)
};

const unsigned char x87_status_high_bytes[12] = {
    0x01, 0x40, 0x00, 0x45, 0x00, 0x02, 0x40, 0x42, 0x01, 0x03, 0x41, 0x43
};
#pragma data_seg()
