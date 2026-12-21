/* The software x87 decoder keeps its state at EBP. Its eight 80-bit
 * registers are followed by the temporary used for memory operands.
 * The decoder passes the byte offset of ST(0) in EDI. */
#ifndef EMUFRAME_H
#define EMUFRAME_H

typedef unsigned long RegisterWord;

#define X87_SLOT_BASE 0x1c
typedef struct {
    char prefix[X87_SLOT_BASE];
    char slots[8][10];
    char scratch[10];
} EmulatorFrame;

extern EmulatorFrame *current_frame(void);
#pragma aux current_frame = "" value [ebp] modify exact [];

/* Bind the left operand before evaluating the right operand. */
extern RegisterWord x87_left(RegisterWord);
#pragma aux x87_left = "" parm [eax] value [eax] modify exact [];

#define X87_SLOT(slot) ((slot) + (RegisterWord)current_frame() + X87_SLOT_BASE)
#define X87_TEMP ((RegisterWord)current_frame()->scratch)

/* The memory operand lives at ES:ESI. The word form needs the ES
 * prefix before the operand-size override on this compiler. */
extern RegisterWord x87_memory_word(void);
#pragma aux x87_memory_word = "db 26h" "mov ax,[esi]" "cwde" \
    value [eax] modify exact [eax];
extern RegisterWord x87_memory_low(void);
#pragma aux x87_memory_low = "mov eax,es:[esi]" value [eax] modify exact [eax];
extern RegisterWord x87_memory_high(void);
#pragma aux x87_memory_high = "mov edx,es:[esi+4]" value [edx] modify exact [edx];

/* These two address calculations still need exact register encodings.
 * The compiler splits them into an LEA and an ADD under /or. */
extern RegisterWord x87_right(unsigned);
#pragma aux x87_right = "lea edx,[ebp+edi+1ch]" parm [edi] value [edx] modify exact [edx];
extern RegisterWord x87_destination(void);
#pragma aux x87_destination = "lea ebx,[ebp+edi+1ch]" value [ebx] modify exact [ebx];

extern void x87_continue(void);
#pragma aux x87_continue = "jmp dword ptr ds:[ebp+76h]" aborts modify exact [];

#endif
