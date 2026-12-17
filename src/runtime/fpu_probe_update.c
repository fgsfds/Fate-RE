extern volatile unsigned char fpu_type, fpu_present;
extern volatile unsigned char skip_fpu_type_update;

void update_fpu_probe_type(unsigned type);
#pragma aux update_fpu_probe_type parm [edx] modify exact [];

void update_fpu_probe_type(unsigned type)
{
    if (!skip_fpu_type_update) {
        fpu_type = type;
        fpu_present = type;
    }
}
