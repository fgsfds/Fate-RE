/* Schedule an adjoining sector and finish the wall bunch scan.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_mask_count[16];
    long mask_count, occluders, clipped_count, sector, neighbor;
    unsigned char before_left[12];
    long left;
    unsigned char before_scan[12];
    long scan;
} WallTailFrame;

extern volatile short visible_columns, initial_mask_count;
extern const volatile unsigned char engine_data[], build_bit_masks[];
extern const volatile short upper_plane_edge[], lower_clip_edge[];
extern volatile long occluder_count, occluded_scans[];
extern volatile unsigned char occlusion_type[];

extern Dword eax(Dword), edx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern Dword from_eax(void), from_edx(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern short dx(short), read_dx(void), ax(short);
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux read_dx = "" value [dx] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
extern unsigned char al(unsigned char), dl(unsigned char), ch(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
extern void tail_frame(volatile WallTailFrame *);
#pragma aux tail_frame = "" parm [edi] modify exact [];

int wall_bunch_has_columns(void)
{
    return visible_columns >= 0;
}

int adjoining_sector_was_scanned(void)
{
    volatile WallTailFrame frame;
    long byte_index;
    Dword bit, mask;
    tail_frame(&frame);
    byte_index = eax(frame.neighbor);
    byte_index = eax(byte_index >> 3);
    edx(0);
    dl(engine_data[0x1ecd20L + byte_index]);
    bit = eax(frame.neighbor);
    bit = eax(bit & 7);
    mask = eax(al(build_bit_masks[bit]));
    return (from_edx() & mask) != 0;
}

int portal_right_column_open(void)
{
    Dword column = from_ebp();
    short top = dx(upper_plane_edge[column]);
    return top < lower_clip_edge[column];
}

extern void scansector(long);
void scan_adjoining_sector(void)
{
    volatile WallTailFrame frame;
    tail_frame(&frame);
    scansector(*(const volatile short *)((const volatile unsigned char *)&frame.neighbor));
}

void close_all_wall_columns(void)
{
    volatile WallTailFrame frame;
    Dword count, scan;
    unsigned char type;
    tail_frame(&frame);
    occluder_count = eax(frame.occluders);
    initial_mask_count = ax(eax(frame.mask_count));
    count = eax(frame.occluders);
    count = eax(count + 1);
    scan = edx(frame.scan);
    type = ch(0);
    occluded_scans[count - 1] = scan;
    occlusion_type[count - 1] = type;
    occluder_count = count;
}
