/* Select separate-heap growth for the supported extender modes.
 * This fragment shares expand_dgroup's saved frame and returns through
 * its common epilogue. The request remains at the top of the stack.
 */
extern volatile unsigned char dos_extender_type, extender_subtype;
extern void request_in_ax(void);
#pragma aux request_in_ax = "mov eax,[esp]" modify exact [eax];
extern void expand_separate_heap(void);
#pragma aux expand_separate_heap modify exact [eax];
extern void expand_dgroup_return(void);
#pragma aux expand_dgroup_return modify exact [] aborts;

void dispatch_heap_growth(void);
#pragma aux dispatch_heap_growth modify exact [eax] aborts;
void dispatch_heap_growth(void)
{
    if ((dos_extender_type == 1 && extender_subtype == 0) || dos_extender_type == 9) {
        request_in_ax();
        expand_separate_heap();
        expand_dgroup_return();
    }
}
