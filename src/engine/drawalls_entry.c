/* Initialize a wall bunch and accumulate its ceiling and floor clip masks.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_flags[12];
    unsigned char ceiling_flags[2], floor_flags[2];
    unsigned char trailing[24];
} BunchSector;

typedef struct {
    long bunch;
    unsigned char before_sector_id[0x18];
    long sector_id;
    unsigned char before_sector[4];
    const volatile BunchSector *sector;
    unsigned char before_scan[0x18];
    long scan;
    unsigned char before_floor_mask[4];
    unsigned char floor_mask, before_floor_flags[3], floor_flags;
    unsigned char before_ceiling_mask[7];
    unsigned char ceiling_mask, before_ceiling_flags[3], ceiling_flags, trailing[3];
} BunchFrame;

extern const volatile short bunchfirst[], scan_sector[], scan_next[];
extern const volatile BunchSector sector[];
extern short upper_clip_edge[], lower_plane_edge[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern Dword from_eax(void), from_edx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

extern unsigned char in_al(unsigned char), in_ah(unsigned char), in_cl(unsigned char), in_ch(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_ah = "" parm [ah] value [ah] modify exact [];
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];
#pragma aux in_ch = "" parm [ch] value [ch] modify exact [];
extern unsigned char from_al(void);
#pragma aux from_al = "" value [al] modify exact [];
extern void bunch_frame(volatile BunchFrame *);
#pragma aux bunch_frame = "" parm [edi] modify exact [];

#pragma aux initialize_bunch_scan parm [eax];
void initialize_bunch_scan(long bunch)
{
    volatile BunchFrame frame;
    long scan, sector_id;
    bunch_frame(&frame);
    scan = eax(bunchfirst[bunch]);
    frame.scan = scan;
    sector_id = eax(scan_sector[scan]);
    frame.sector_id = sector_id;
}

#pragma aux bunch_sector_pointer parm [eax] value [edx];
const volatile BunchSector *bunch_sector_pointer(long id)
{
    Dword index, base, offset;
    index = edx(id);
    offset = eax((Dword)id << 2);
    offset = eax(offset + index);
    base = edx((Dword)sector);
    offset = eax(offset << 3);
    return (const volatile BunchSector *)(base + offset);
}

void initialize_bunch_plane_state(void)
{
    volatile BunchFrame frame;
    const volatile BunchSector *selection;
    unsigned char all;
    bunch_frame(&frame);
    selection = (const volatile BunchSector *)from_edx();
    frame.ceiling_flags = in_al(selection->ceiling_flags[0]);
    frame.floor_flags = in_al(selection->floor_flags[0]);
    all = in_ah(255);
    frame.sector = selection;
    frame.ceiling_mask = all;
    frame.floor_mask = all;
}

extern long wallmost(short *, long, long, long);
#pragma aux wallmost parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx esi edi];

long project_bunch_ceiling(void)
{
    volatile BunchFrame frame;
    long sector_id;
    bunch_frame(&frame);
    sector_id = ebx(frame.sector_id);
    return wallmost((short *)eax((Dword)upper_clip_edge), from_edx(), sector_id, ecx(0));
}

long project_bunch_floor(void)
{
    volatile BunchFrame frame;
    unsigned char mask;
    long sector_id, scan;
    short *target;
    bunch_frame(&frame);
    mask = in_cl(frame.ceiling_mask);
    sector_id = ebx(frame.sector_id);
    scan = edx(frame.scan);
    mask = in_cl(mask & from_al());
    target = (short *)eax((Dword)lower_plane_edge);
    frame.ceiling_mask = mask;
    return wallmost(target, scan, sector_id, ecx(1));
}

void fold_bunch_floor_mask(void)
{
    volatile BunchFrame frame;
    unsigned char mask;
    long scan;
    bunch_frame(&frame);
    mask = in_ch(frame.floor_mask);
    mask = in_ch(mask & from_al());
    scan = eax(frame.scan);
    scan = eax(scan_next[scan]);
    frame.floor_mask = mask;
    frame.scan = scan;
}

int bunch_has_next_plane_scan(void)
{
    volatile BunchFrame frame;
    long scan;
    bunch_frame(&frame);
    scan = edx(frame.scan);
    return scan >= 0;
}

int bunch_ceiling_is_clipped(void)
{
    volatile BunchFrame frame;
    unsigned char mask;
    Dword narrow;
    bunch_frame(&frame);
    mask = in_al(frame.ceiling_mask);
    in_al(mask & 3);
    narrow = eax(from_eax() & 255);
    return narrow == 3;
}
