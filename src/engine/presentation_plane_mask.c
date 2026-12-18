/* Select one VGA presentation plane and widen a captured pixel byte. */
unsigned presentation_plane_1(void);
#pragma aux presentation_plane_1 value [eax] modify exact [eax];
unsigned presentation_plane_1(void) { return 1; }
unsigned presentation_plane_2(void);
#pragma aux presentation_plane_2 value [eax] modify exact [eax];
unsigned presentation_plane_2(void) { return 2; }
unsigned presentation_plane_4(void);
#pragma aux presentation_plane_4 value [eax] modify exact [eax];
unsigned presentation_plane_4(void) { return 4; }
unsigned presentation_plane_8(void);
#pragma aux presentation_plane_8 value [eax] modify exact [eax];
unsigned presentation_plane_8(void) { return 8; }
unsigned capture_byte_value(unsigned value);
#pragma aux capture_byte_value parm routine [ebx] value [ebx] modify exact [ebx];
unsigned capture_byte_value(unsigned value) { return value & 0xff; }
