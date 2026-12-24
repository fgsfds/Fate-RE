extern unsigned stack_bottom;

/* Read ESP at entry. Saving a temporary register would change the available size. */
extern unsigned current_stack_pointer(void);
#pragma aux current_stack_pointer = value [esp] modify exact [];

unsigned stackavail(void);
#pragma aux stackavail modify exact [eax];
unsigned stackavail(void)
{
    return current_stack_pointer() - stack_bottom;
}
