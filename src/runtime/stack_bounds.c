extern unsigned stack_bottom;
extern unsigned short initial_stack_selector;
extern unsigned sp(void);
#pragma aux sp = value [esp] modify exact [];
extern unsigned ax(void);
#pragma aux ax = value [eax] modify exact [];
extern void in_ax(unsigned);
#pragma aux in_ax = parm [eax] modify exact [];
extern unsigned short stack_selector(void);
#pragma aux stack_selector = 0x66 0x8c 0xd0 value [ax] modify exact [eax];
extern void report_stack_overflow(void);
#pragma aux report_stack_overflow modify exact [] aborts;
void check_stack_space(unsigned);
#pragma aux check_stack_space parm [eax] modify exact [eax];
void check_stack_space(unsigned request)
{
    if (request < sp()) {
        in_ax(request - sp());
        in_ax(-ax());
        if (ax() > stack_bottom) return;
    }
    if (stack_selector() == initial_stack_selector)
        report_stack_overflow();
}
