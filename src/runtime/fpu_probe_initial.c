extern volatile unsigned char fpu_present;

extern unsigned char status_high_byte(unsigned status);
#pragma aux status_high_byte = parm [eax] value [ah] modify exact [];

void store_fpu_probe_presence(unsigned status);
#pragma aux store_fpu_probe_presence parm [eax] modify exact [];

void store_fpu_probe_presence(unsigned status)
{
    fpu_present = status_high_byte(status);
}
