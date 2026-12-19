/* Configure the VGA color-compare registers for each scan direction.
 * The incoming CL supplies the final comparison mask. */
extern unsigned port_register(unsigned);
#pragma aux port_register = "" parm [edx] value [edx] modify exact [eax];
extern void keep_port(unsigned);
#pragma aux keep_port = "" parm [edx] modify exact [eax];
extern void low_byte(unsigned char);
#pragma aux low_byte = "" parm [al] modify exact [];
extern void high_byte(unsigned char);
#pragma aux high_byte = "" parm [ah] modify exact [];
extern unsigned char count_byte(void);
#pragma aux count_byte = value [cl] modify exact [];
extern unsigned short accumulator_word(void);
#pragma aux accumulator_word = value [ax] modify exact [];
extern unsigned current_port(void);
#pragma aux current_port = value [edx] modify exact [];
extern void output_word(unsigned short, unsigned);
#pragma aux output_word = "out dx,ax" parm [ax] [edx] modify exact [eax];
void configure_plane_scan_left(void);
#pragma aux configure_plane_scan_left modify exact [eax edx];
void configure_plane_scan_left(void)
{
    keep_port(port_register(0x3ce));
    low_byte(2);
    output_word(accumulator_word(),current_port());
    high_byte(0x0a);
    low_byte(5);
    output_word(accumulator_word(),current_port());
    high_byte(count_byte());
    low_byte(7);
    output_word(accumulator_word(),current_port());
}

void configure_plane_scan_right(void);
#pragma aux configure_plane_scan_right modify exact [eax edx];
void configure_plane_scan_right(void)
{
    keep_port(port_register(0x3ce));
    low_byte(2);
    output_word(accumulator_word(),current_port());
    high_byte(0x1a);
    low_byte(5);
    output_word(accumulator_word(),current_port());
    high_byte(count_byte());
    low_byte(7);
    output_word(accumulator_word(),current_port());
}
