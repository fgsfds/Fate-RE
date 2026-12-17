/* Initial exponent biases for signed integer conversion to extended format. */
unsigned positive_exponent(void);
#pragma aux positive_exponent parm [] value [edx] modify exact [edx];
unsigned positive_exponent(void) { return 0x3fffU; }

unsigned negative_exponent(void);
#pragma aux negative_exponent parm [] value [edx] modify exact [edx];
unsigned negative_exponent(void) { return 0xbfffU; }
