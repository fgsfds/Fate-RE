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

/* Access fields through an already selected extended-value address. */
Word read_x87_indirect_low(const char *);
#pragma aux read_x87_indirect_low parm [esi] value [eax] modify exact [eax];
Word read_x87_indirect_low(const char *value)
{
    return *(const Word *)value;
}
Word read_x87_indirect_high(const char *);
#pragma aux read_x87_indirect_high parm [esi] value [eax] modify exact [eax];
Word read_x87_indirect_high(const char *value)
{
    return *(const Word *)(value + 4);
}
unsigned short read_x87_indirect_exponent(const char *);
#pragma aux read_x87_indirect_exponent parm [esi] value [ax] modify exact [ax];
unsigned short read_x87_indirect_exponent(const char *value)
{
    return *(const unsigned short *)(value + 8);
}
void write_x87_indirect_low(char *, Word);
#pragma aux write_x87_indirect_low parm [esi] [eax] modify exact [];
void write_x87_indirect_low(char *value, Word field)
{
    *(Word *)value = field;
}
void write_x87_indirect_high(char *, Word);
#pragma aux write_x87_indirect_high parm [esi] [eax] modify exact [];
void write_x87_indirect_high(char *value, Word field)
{
    *(Word *)(value + 4) = field;
}
void write_x87_indirect_exponent(char *, Word);
#pragma aux write_x87_indirect_exponent parm [esi] [eax] modify exact [];
void write_x87_indirect_exponent(char *value, Word field)
{
    *(unsigned short *)(value + 8) = field;
}
