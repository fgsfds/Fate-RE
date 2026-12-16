extern volatile unsigned long runtime_hook, memory_limit;
extern volatile unsigned char dos_extender_type, extender_flags;
extern void zero_result(unsigned);
#pragma aux zero_result = parm [eax] modify exact [];
extern void expand_dgroup_return(void);
#pragma aux expand_dgroup_return modify exact [] aborts;
extern unsigned *stack_request(void);
#pragma aux stack_request = "mov eax,esp" value [eax] modify exact [eax];
extern unsigned round_heap_request(unsigned *);
#pragma aux round_heap_request parm [eax] value [eax] modify exact [eax];
extern unsigned char type_in_bl(unsigned char);
#pragma aux type_in_bl = parm [bl] value [bl] modify exact [];
extern unsigned data_segment_limit(void);
#pragma aux data_segment_limit = "xor eax,eax" 0x8c 0xd8 "lsl eax,eax" value [eax] modify exact [eax];
extern unsigned span_from_stack(void);
#pragma aux span_from_stack = "mov edx,[esp]" value [edx] modify exact [edx];
extern unsigned cx(void);
#pragma aux cx = value [ecx] modify exact [];
extern void in_cx(unsigned);
#pragma aux in_cx = parm [ecx] modify exact [];
extern unsigned dx(void);
#pragma aux dx = value [edx] modify exact [];
extern unsigned ax(void);
#pragma aux ax = value [eax] modify exact [];
extern void in_dx(unsigned);
#pragma aux in_dx = parm [edx] modify exact [];
extern void in_ax(unsigned);
#pragma aux in_ax = parm [eax] modify exact [];
extern void in_bx(unsigned);
#pragma aux in_bx = parm [ebx] modify exact [];
extern unsigned resize_data_segment(unsigned);
#pragma aux resize_data_segment parm [eax] value [eax] modify exact [eax];
extern void save_span(void);
#pragma aux save_span = "mov [esp],edx" modify exact [];
void growth_checks(void);
#pragma aux growth_checks modify exact [eax ebx ecx edx] aborts;
void growth_checks(void)
{
    unsigned char type;
    if (runtime_hook) goto check_limit;
failed:
    zero_result(0);
    expand_dgroup_return();
check_limit:
    if (memory_limit == ~1U) goto failed;
    if (!round_heap_request(stack_request())) expand_dgroup_return();
    type = type_in_bl(dos_extender_type);
    if (type < 2 || type > 8 || extender_flags) goto calculate;
    memory_limit = data_segment_limit() + 1;
calculate:
    in_dx(span_from_stack());
    in_cx(memory_limit);
    in_dx(dx() + cx());
    if (dx() < cx()) in_dx(~1U);
    in_ax(dx());
    resize_data_segment(ax());
    if (ax() == ~0U) goto failed;
    in_bx(ax());
    if (ax() > ~7U || dx() <= ax()) goto failed;
    in_dx(dx() - ax());
    in_ax(dx() - 4);
    save_span();
    if (ax() > dx()) goto failed;
}

