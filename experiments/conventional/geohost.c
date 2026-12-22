/* Reuse the slope driver's world state and its four test callbacks.
 * The scan indices and projected endpoints are per visible wall. */
#include "slhost.c"

unsigned char tempbuf[1600];
long transarea, window_left, window_top, window_right, window_bottom;
long mirror_row, mirror_z;
short mirror_sector;

short numwalls, numsectors, scan_wall_index[2048];
long wall_clip_top, wall_clip_bottom, xdimen;
long scan_left_depth[2048], scan_right_depth[2048], xb1[2048], xb2[2048];
