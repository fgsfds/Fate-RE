/* Reuse the slope driver's world state and its four test callbacks.
 * The scan indices and projected endpoints are per visible wall. */
#include "slhost.c"

short numwalls, numsectors, scan_wall_index[2048];
long wall_clip_top, wall_clip_bottom, xdimen;
long scan_left_depth[2048], scan_right_depth[2048], xb1[2048], xb2[2048];
