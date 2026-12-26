/* DOS timer interrupt state, locked as one range by the audio backend. */
#include "timdata.h"

char timer_state_start[4] = { 0 };
unsigned long old_vector_offset = 0;
unsigned short old_vector_selector = 0;
static unsigned short vector_reserved[3] = { 0 };
void (*dispatch_offset)(void) = 0;
unsigned short dispatch_selector = 0;

/* LSS reads the stack offset and selector together. ESP starts at the first
   byte past the dedicated stack, just before the dispatch context. */
extern unsigned long dispatch_stack;
unsigned long *irq_stack = &dispatch_stack;
unsigned short irq_stack_selector = 0;
static unsigned short irq_reserved = 0;
unsigned long saved_stack = 0;
unsigned short saved_stack_selector = 0;
static unsigned short saved_reserved = 0;
static unsigned char irq_stack_space[8192] = { 0 };
unsigned long dispatch_stack = 0;
unsigned long saved_chain_eax = 0;
unsigned short inside_timer_irq = 0;
TimerFlag pit_programming_enabled = { 0 };
TimerFlag use_dpmi_vector = { 0 };
char timer_state_end[4] = { 0 };
