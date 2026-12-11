long sign_extend_waypoint_index(short value);
#pragma aux sign_extend_waypoint_index parm [esi] value [eax] modify exact [eax];
long sign_extend_waypoint_index(short value)
{
    return value;
}
