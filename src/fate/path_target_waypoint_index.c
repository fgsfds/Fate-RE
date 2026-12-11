long sign_extend_waypoint_index(short value);
#pragma aux sign_extend_waypoint_index parm [esi] value [eax] modify exact [eax];
long sign_extend_waypoint_index(short value)
{
    return value;
}

typedef unsigned char Byte;
Byte *double_waypoint_index(long value);
#pragma aux double_waypoint_index parm [eax] value [edi] modify exact [edi];
Byte *double_waypoint_index(long value)
{
    return (Byte *)(value * 2);
}

long sign_extend_waypoint_sector(short value);
#pragma aux sign_extend_waypoint_sector parm [edi] value [edx] modify exact [edx];
long sign_extend_waypoint_sector(short value)
{
    return value;
}

long read_origin_sector(unsigned long pad0, unsigned long pad1,
                        unsigned long pad2, unsigned long pad3,
                        unsigned long pad4, unsigned long pad5,
                        unsigned long pad6, unsigned long pad7, short sector);
#pragma aux read_origin_sector parm caller [] value [ecx] modify exact [ecx];
long read_origin_sector(unsigned long pad0, unsigned long pad1,
                        unsigned long pad2, unsigned long pad3,
                        unsigned long pad4, unsigned long pad5,
                        unsigned long pad6, unsigned long pad7, short sector)
{
    return sector;
}
