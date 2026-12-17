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

/* ESI selects the source slot for register-to-register loads. */
extern unsigned source_slot(void);
#pragma aux source_slot = "" value [esi] modify exact [];

Word read_x87_source_low(void);
#pragma aux read_x87_source_low value [eax] modify exact [eax];
Word read_x87_source_low(void)
{
    return *(Word *)&current_frame()->slots[source_slot()];
}

Word read_x87_source_high(void);
#pragma aux read_x87_source_high value [eax] modify exact [eax];
Word read_x87_source_high(void)
{
    return *(Word *)&current_frame()->slots[source_slot() + 4];
}

unsigned short read_x87_source_exponent(void);
#pragma aux read_x87_source_exponent value [ax] modify exact [ax];
unsigned short read_x87_source_exponent(void)
{
    return *(unsigned short *)&current_frame()->slots[source_slot() + 8];
}

/* Store into the slot selected by EDI or ESI. */
void write_x87_slot_low(Word);
#pragma aux write_x87_slot_low parm [eax] modify exact [];
void write_x87_slot_low(Word value)
{
    *(Word *)&current_frame()->slots[current_slot()] = value;
}
void write_x87_slot_high(Word);
#pragma aux write_x87_slot_high parm [eax] modify exact [];
void write_x87_slot_high(Word value)
{
    *(Word *)&current_frame()->slots[current_slot() + 4] = value;
}
void write_x87_slot_exponent(Word);
#pragma aux write_x87_slot_exponent parm [eax] modify exact [];
void write_x87_slot_exponent(Word value)
{
    *(unsigned short *)&current_frame()->slots[current_slot() + 8] = value;
}
void write_x87_source_low(Word);
#pragma aux write_x87_source_low parm [eax] modify exact [];
void write_x87_source_low(Word value)
{
    *(Word *)&current_frame()->slots[source_slot()] = value;
}
void write_x87_source_high(Word);
#pragma aux write_x87_source_high parm [eax] modify exact [];
void write_x87_source_high(Word value)
{
    *(Word *)&current_frame()->slots[source_slot() + 4] = value;
}
void write_x87_source_exponent(Word);
#pragma aux write_x87_source_exponent parm [eax] modify exact [];
void write_x87_source_exponent(Word value)
{
    *(unsigned short *)&current_frame()->slots[source_slot() + 8] = value;
}
