/* VGA graphics controller data port, returned in EDX. */
unsigned controller_data_port(void);
#pragma aux controller_data_port value [edx] modify exact [edx];
unsigned controller_data_port(void)
{
    return 0x3cf;
}
