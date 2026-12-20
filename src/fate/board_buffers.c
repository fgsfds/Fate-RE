/* Consecutive uninitialized board lists, the exploration queue and the
 * timer's packet buffer. WLINK determines their shared DATA address. */
short floorpanninglist[64];
short dragsectorlist[16];
short sector_queue[1024];
unsigned char packet[546];
