/* Read fields of an x87 register slot. EBP holds the emulator frame and
 * EDI holds the byte offset of the selected slot within that frame.
 */
typedef unsigned long Word;
typedef struct { char prefix[0x1c]; char slots[80]; } EmulatorFrame;

extern EmulatorFrame *current_frame(void);
#pragma aux current_frame = "" value [ebp] modify exact [];
extern unsigned current_slot(void);
#pragma aux current_slot = "" value [edi] modify exact [];

Word read_x87_slot_low(void);
#pragma aux read_x87_slot_low value [eax] modify exact [eax];
Word read_x87_slot_low(void)
{
    return *(Word *)&current_frame()->slots[current_slot()];
}

Word read_x87_slot_high(void);
#pragma aux read_x87_slot_high value [eax] modify exact [eax];
Word read_x87_slot_high(void)
{
    return *(Word *)&current_frame()->slots[current_slot() + 4];
}

unsigned short read_x87_slot_exponent(void);
#pragma aux read_x87_slot_exponent value [ax] modify exact [ax];
unsigned short read_x87_slot_exponent(void)
{
    return *(unsigned short *)&current_frame()->slots[current_slot() + 8];
}
