unsigned long add_avoidance_offset_600(unsigned long value);
#pragma aux add_avoidance_offset_600 parm [ecx] value [edx] modify exact [edx];
unsigned long add_avoidance_offset_600(unsigned long value)
{
    return value + 0x600UL;
}

unsigned long add_avoidance_offset_200(unsigned long value);
#pragma aux add_avoidance_offset_200 parm [ecx] value [edx] modify exact [edx];
unsigned long add_avoidance_offset_200(unsigned long value)
{
    return value + 0x200UL;
}

unsigned long add_avoidance_offset_800(unsigned long value);
#pragma aux add_avoidance_offset_800 parm [ecx] value [edx] modify exact [edx];
unsigned long add_avoidance_offset_800(unsigned long value)
{
    return value + 0x800UL;
}

unsigned long add_avoidance_offset_400(unsigned long value);
#pragma aux add_avoidance_offset_400 parm [ecx] value [edx] modify exact [edx];
unsigned long add_avoidance_offset_400(unsigned long value)
{
    return value + 0x400UL;
}
