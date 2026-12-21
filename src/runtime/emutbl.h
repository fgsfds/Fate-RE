/* Byte offsets in the software x87 register stack scale these rows. */
#ifndef EMUTBL_H
#define EMUTBL_H

#pragma pack(push, 1)
typedef struct {
    unsigned short next, previous, top_bits;
    unsigned long index;
} X87Slot;
#pragma pack(pop)
typedef char x87_slot_size[sizeof(X87Slot) == 10 ? 1 : -1];

extern const X87Slot x87_state_slots[8];
extern const unsigned short x87_tag_masks[8][5];

#endif
