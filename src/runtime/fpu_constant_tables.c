/* Lookup tables used by the x87 emulator. */
#pragma data_seg("_TEXT", "CODE")

#define FRACTION_MASK(n) ((1UL << (n)) - 1UL)
const unsigned long x87_integer_fraction_masks[32] = {
    FRACTION_MASK(31), FRACTION_MASK(30), FRACTION_MASK(29), FRACTION_MASK(28),
    FRACTION_MASK(27), FRACTION_MASK(26), FRACTION_MASK(25), FRACTION_MASK(24),
    FRACTION_MASK(23), FRACTION_MASK(22), FRACTION_MASK(21), FRACTION_MASK(20),
    FRACTION_MASK(19), FRACTION_MASK(18), FRACTION_MASK(17), FRACTION_MASK(16),
    FRACTION_MASK(15), FRACTION_MASK(14), FRACTION_MASK(13), FRACTION_MASK(12),
    FRACTION_MASK(11), FRACTION_MASK(10), FRACTION_MASK(9), FRACTION_MASK(8),
    FRACTION_MASK(7), FRACTION_MASK(6), FRACTION_MASK(5), FRACTION_MASK(4),
    FRACTION_MASK(3), FRACTION_MASK(2), FRACTION_MASK(1), FRACTION_MASK(0)
};

#pragma pack(push, 1)
typedef struct {
    unsigned short next, previous, top_bits;
    unsigned long index;
} X87Slot;
#pragma pack(pop)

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
