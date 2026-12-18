/* Test the presentation timer interval after advancing a row counter. */
unsigned advance_row_tick(unsigned value);
#pragma aux advance_row_tick parm routine [edx] value [edx] modify exact [edx];
unsigned advance_row_tick(unsigned value)
{
    return (++value & 31) == 0;
}
unsigned reverse_row_tick(unsigned value);
#pragma aux reverse_row_tick parm routine [ebx] value [ebx] modify exact [ebx];
unsigned reverse_row_tick(unsigned value)
{
    return (--value & 31) == 0;
}
