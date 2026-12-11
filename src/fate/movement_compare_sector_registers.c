int movement_compare_sector_registers(short left, short right);
#pragma aux movement_compare_sector_registers parm [eax] [ebx] value [eax] modify exact [eax];
int movement_compare_sector_registers(short left, short right)
{
    return left == right;
}
