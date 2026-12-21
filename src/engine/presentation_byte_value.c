/* Widen a presentation byte to an unsigned register value. */
unsigned presentation_byte_value(unsigned value);
#pragma aux presentation_byte_value parm routine [edx] value [edx] modify exact [edx];
unsigned presentation_byte_value(unsigned value)
{
    return value & 0xff;
}

int presentation_greater(long left, long right)
{
    return left > right;
}
