/* Signed coordinate loads used by the graphics clipping loop. */
int read_clip_coordinate_edx(const short *);
#pragma aux read_clip_coordinate_edx parm [ecx] value [edx] modify exact [edx];
int read_clip_coordinate_edx(const short *coordinate) { return *coordinate; }

int read_clip_coordinate_eax(const short *);
#pragma aux read_clip_coordinate_eax parm [ebx] value [eax] modify exact [eax];
int read_clip_coordinate_eax(const short *coordinate) { return *coordinate; }
