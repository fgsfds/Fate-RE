extern int *get_errno_address(void);
#pragma aux get_errno_address modify exact [eax];
unsigned resize_failure(void);
#pragma aux resize_failure value [eax] modify exact [eax];
unsigned resize_failure(void)
{
    *get_errno_address() = 5;
    return ~0U;
}
