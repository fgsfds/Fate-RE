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

/* The memory form of the decoder supplies ES:ESI. Keep the segment
 * override separate so Watcom emits the actual loads and stores. */
extern RegisterWord *x87_operand(void);
#pragma aux x87_operand = "db 26h" value [esi] modify exact [];

extern short x87_word(short);
#pragma aux x87_word = "" parm [ax] value [ax] modify exact [];
extern RegisterWord x87_high(RegisterWord);
#pragma aux x87_high = "" parm [edx] value [edx] modify exact [];
extern RegisterWord x87_result_high(void);
#pragma aux x87_result_high = "" value [edx] modify exact [];

/* Rebind a byte offset before computing a later slot address. Otherwise
 * Watcom can split the indexed LEA into a base calculation and an ADD. */
extern unsigned x87_top_slot(unsigned);
#pragma aux x87_top_slot = "" parm [edi] value [edi] modify exact [];
extern unsigned x87_source_slot(unsigned);
#pragma aux x87_source_slot = "" parm [esi] value [esi] modify exact [];

#define X87_MEMORY_WORD x87_left((RegisterWord)x87_word(*(short *)x87_operand()))
#define X87_MEMORY_LOW  x87_left(x87_operand()[0])
#define X87_MEMORY_HIGH x87_high(x87_operand()[1])

/* Arithmetic operations need the source in EDX before calculating the
 * result address in EBX. Computing both in C splits the first LEA. */
extern RegisterWord x87_right(void);
#pragma aux x87_right = "lea edx,[ebp+edi+1ch]" value [edx] modify exact [edx];
extern RegisterWord x87_peer_right(void);
#pragma aux x87_peer_right = "lea edx,[ebp+esi+1ch]" value [edx] modify exact [edx];

extern void x87_continue(void);
#pragma aux x87_continue = "jmp dword ptr ds:[ebp+76h]" aborts modify exact [];

#endif
