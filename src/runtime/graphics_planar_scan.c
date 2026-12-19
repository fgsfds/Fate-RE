/* Scan the two-plane left entry: set the mask count and jump into the scan. */
extern void scan_count_in_cl(unsigned char);
#pragma aux scan_count_in_cl = "" parm [cl] modify exact [];
extern void enter_plane_scan(void);
#pragma aux enter_plane_scan = 0xeb 0x02 modify exact [];
void scan_two_planes_left(void);
#pragma aux scan_two_planes_left aborts modify exact [];
void scan_two_planes_left(void)
{
    scan_count_in_cl(5);
    enter_plane_scan();
}

/* Scan the two-plane right entry: set the mask count and jump into the scan. */

void scan_two_planes_right(void);
#pragma aux scan_two_planes_right aborts modify exact [];
void scan_two_planes_right(void)
{
    scan_count_in_cl(5);
    enter_plane_scan();
}
