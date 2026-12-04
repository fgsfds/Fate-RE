/* Add the full partial-word angle base to the scaled offset with dword wrap. */
unsigned long camera_angle_sum(unsigned long, unsigned long);
#pragma aux camera_angle_sum parm [eax] [edx] value [edx] modify exact [edx];
unsigned long camera_angle_sum(unsigned long offset, unsigned long base) { return base + offset; }
