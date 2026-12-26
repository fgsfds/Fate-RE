/* Adapted from Deer-RE 66896e14 for the DOS CLIB3R member. */
extern void __do_exit_with_msg__(const char *, int);
#pragma aux __do_exit_with_msg__ "__do_exit_with_msg__" parm reverse [edx] [eax] modify exact [eax edx];
extern int __EnterWVIDEO(const char __far *);
#pragma aux __EnterWVIDEO modify exact [eax edx];

void __exit_with_msg(const char *message, int status)
{
    __do_exit_with_msg__(message, status);
}

void __fatal_runtime_error(const char *message, int status)
{
    if (!__EnterWVIDEO(message))
        __do_exit_with_msg__(message, status);
}
