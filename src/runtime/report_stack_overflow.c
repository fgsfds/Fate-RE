extern char overflow_message[];
extern void fatal_runtime_error(unsigned, char *);
#pragma aux fatal_runtime_error parm [edx] [eax] modify exact [eax ecx edx];

/* The fatal call does not return. The compiler's return is outside the placed span. */
unsigned report_stack_overflow(void);
#pragma aux report_stack_overflow value [eax] modify exact [eax ecx edx];
unsigned report_stack_overflow(void)
{
    fatal_runtime_error(1, overflow_message);
    return 0;
}
