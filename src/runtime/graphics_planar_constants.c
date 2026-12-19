/* Constant byte values used by planar VGA scan entry points. */
unsigned char planar_count_two(void);
#pragma aux planar_count_two value [cl] modify exact [cl];
unsigned char planar_count_two(void) { return 5; }
unsigned char planar_count_four(void);
#pragma aux planar_count_four value [cl] modify exact [cl];
unsigned char planar_count_four(void) { return 15; }
unsigned char planar_mask_alternate(void);
#pragma aux planar_mask_alternate value [cl] modify exact [cl];
unsigned char planar_mask_alternate(void) { return 0x55; }
unsigned char planar_read_mode(void);
#pragma aux planar_read_mode value [al] modify exact [al];
unsigned char planar_read_mode(void) { return 5; }
