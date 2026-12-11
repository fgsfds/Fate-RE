long movement_sign_extend_short(short value);
#pragma aux movement_sign_extend_short parm [eax] value [eax] modify exact [eax];
long movement_sign_extend_short(short value)
{
    return value;
}
