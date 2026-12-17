extern volatile unsigned char fpu_type, fpu_present;

void update_fpu_probe_type(unsigned type);
#pragma aux update_fpu_probe_type parm [edx] modify exact [];

void update_fpu_probe_type(unsigned type)
{
    fpu_type = type;
    fpu_present = type;
}
