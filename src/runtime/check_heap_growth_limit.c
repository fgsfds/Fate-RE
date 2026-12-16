/* Check the runtime hook and the reserved memory-limit sentinel.
 * This fragment shares expand_dgroup's frame and falls through to rounding.
 */
extern volatile unsigned long runtime_hook, memory_limit;
extern void zero_result(unsigned);
#pragma aux zero_result = parm [eax] modify exact [];
extern void expand_dgroup_return(void);
#pragma aux expand_dgroup_return modify exact [] aborts;

void check_growth_limit(void);
#pragma aux check_growth_limit modify exact [eax] aborts;
void check_growth_limit(void)
{
    if (runtime_hook) goto check_limit;
failed:
    zero_result(0);
    expand_dgroup_return();
check_limit:
    if (memory_limit == ~1UL) goto failed;
}
