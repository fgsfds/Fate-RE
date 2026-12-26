/* Adapted from Deer-RE 66896e14 for the DOS CLIB3R member. */
extern void __fatal_runtime_error(const char *, int);
#pragma aux __fatal_runtime_error parm reverse [edx] [eax] modify exact [eax edx];

static void _no_support_loaded(void)
{
    __fatal_runtime_error("Floating-point support not loaded\r\n", 1);
}

typedef void FormatHandler(void);
FormatHandler *__EFG_printf = _no_support_loaded;
FormatHandler *__EFG_scanf = _no_support_loaded;
