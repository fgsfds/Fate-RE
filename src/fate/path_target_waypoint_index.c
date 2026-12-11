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
