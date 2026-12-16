extern volatile unsigned long memory_limit;
extern unsigned long requested_limit(void);
#pragma aux requested_limit = "mov ebx,[esp]" value [ebx] modify exact [ebx];
extern void result_in_ax(unsigned long);
#pragma aux result_in_ax = parm [eax] modify exact [];
void publish_resize_limit(void);
#pragma aux publish_resize_limit modify exact [eax ebx] aborts;
void publish_resize_limit(void)
{
    unsigned long requested = requested_limit();
    unsigned long old = memory_limit;
    memory_limit = requested;
    result_in_ax(old);
}
