/* Advance packed pixel positions and scale graphics offsets. */

unsigned advance_packed_position(unsigned value);
#pragma aux advance_packed_position parm [ebx] value [ebx] modify exact [ebx];
unsigned advance_packed_position(unsigned value) { return value + 4; }

unsigned advance_bitmap_position(unsigned value);
#pragma aux advance_bitmap_position parm [ebx] value [ebx] modify exact [ebx];
unsigned advance_bitmap_position(unsigned value) { return value + 8; }

unsigned rewind_bitmap_position(unsigned value);
#pragma aux rewind_bitmap_position parm [ebx] value [ebx] modify exact [ebx];
unsigned rewind_bitmap_position(unsigned value) { return value - 8; }

unsigned advance_packed_source(unsigned value);
#pragma aux advance_packed_source parm [esi] value [esi] modify exact [esi];
unsigned advance_packed_source(unsigned value) { return value + 4; }

unsigned advance_plane_source(unsigned value);
#pragma aux advance_plane_source parm [esi] value [esi] modify exact [esi];
unsigned advance_plane_source(unsigned value) { return value + 8; }

unsigned rewind_plane_source(unsigned value);
#pragma aux rewind_plane_source parm [esi] value [esi] modify exact [esi];
unsigned rewind_plane_source(unsigned value) { return value - 8; }

unsigned scale_graphics_byte(unsigned value);
#pragma aux scale_graphics_byte parm [edx] value [edx] modify exact [edx];
unsigned scale_graphics_byte(unsigned value) { return value << 8; }

unsigned scale_graphics_byte_eax(unsigned value);
#pragma aux scale_graphics_byte_eax parm [eax] value [eax] modify exact [eax];
unsigned scale_graphics_byte_eax(unsigned value) { return value << 8; }

