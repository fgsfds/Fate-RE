/* Empty timer-vector hook. */
void timer_vector_noop(void)
{
}

void audio_helper_region_end(void)
{
}

/* The DOS timer interrupt vector used by the DPMI services. */
unsigned char timer_vector_number(void);
#pragma aux timer_vector_number value [bl] modify exact [ebx];
unsigned char timer_vector_number(void)
{
    return 8;
}
