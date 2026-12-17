extern volatile unsigned char fpu_present;

extern unsigned char status_high_byte(unsigned status);
#pragma aux status_high_byte = parm [eax] value [ah] modify exact [];

void store_fpu_probe_presence(unsigned status);
#pragma aux store_fpu_probe_presence parm [eax] modify exact [];

void store_fpu_probe_presence(unsigned status)
{
    fpu_present = status_high_byte(status);
}

extern volatile unsigned char fpu_type;
unsigned char read_fpu_probe_type(void);
#pragma aux read_fpu_probe_type value [ah] modify exact [eax];

unsigned char read_fpu_probe_type(void)
{
    return fpu_type;
}

extern unsigned char type_in_high_byte(void);
#pragma aux type_in_high_byte = value [ah] modify exact [];

unsigned fpu_probe_type_is_zero(void)
{
    return !type_in_high_byte();
}
