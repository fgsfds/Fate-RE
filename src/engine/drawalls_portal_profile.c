/* Save the portal ceiling clip profile or project its upper wall edge.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_neighbor[0x20];
    long neighbor;
    unsigned char before_left[0xc];
    long left;
    unsigned char before_scan[0xc];
    long scan, count;
} PortalProfileFrame;

extern const volatile short initial_mask_count, picking_state;
extern volatile short occlusion_offsets[], projected_top[];
extern const volatile short lower_plane_edge[];
extern short clipped_top[], profile_samples[];
extern volatile long occluder_count, occluded_scans[];
extern volatile unsigned char occlusion_type[];
extern const volatile long picking_x, picking_y;
extern void wallmost(volatile short *, long, long, long);

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_edx(void), from_ebp(void);
extern Dword from_esi(void), from_edi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern short ax(short), bx(short), cx(short);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
extern unsigned char cl(unsigned char);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
extern void portal_frame(volatile PortalProfileFrame *);
#pragma aux portal_frame = "" parm [eax] modify exact [];

int portal_profile_fits(void)
{
    volatile PortalProfileFrame frame;
    Dword left, count, used;
    portal_frame(&frame);
    left = ecx(frame.left);
    count = eax(from_ebp());
    count = eax(count - left);
    count = eax(count + 1);
    used = edx(initial_mask_count);
    frame.count = count;
    count = eax(count + used);
    return (long)count < 51200L;
}

void stage_portal_ceiling_profile(void)
{
    volatile PortalProfileFrame frame;
    Dword index;
    unsigned char type;
    short used;
    portal_frame(&frame);
    type = cl(1);
    edi((Dword)profile_samples);
    esi(frame.left);
    index = eax(occluder_count);
    used = bx(initial_mask_count);
    edx(from_edx() * 2UL);
    occlusion_offsets[index] = used;
    occlusion_type[index] = type;
}

void record_portal_ceiling_profile(void)
{
    volatile PortalProfileFrame frame;
    Dword index, left, count, scan;
    portal_frame(&frame);
    index = eax(from_eax() + 1);
    edi(from_edi() + from_edx());
    left = esi(from_esi() * 2UL);
    scan = ebx(frame.scan);
    count = ecx(frame.count);
    occluder_count = index;
    esi(left + (Dword)clipped_top);
    ecx(count * 2UL);
    occluded_scans[index - 1] = scan;
}

void project_portal_ceiling_edge(void)
{
    volatile PortalProfileFrame frame;
    Dword neighbor, scan;
    volatile short *edge;
    portal_frame(&frame);
    neighbor = ebx(frame.neighbor);
    scan = edx(frame.scan);
    edge = (short *)eax((Dword)projected_top);
    wallmost(edge, scan, neighbor, ecx(0));
    frame.count = eax(frame.left);
}

int portal_ceiling_edge_in_range(void)
{
    volatile PortalProfileFrame frame;
    Dword column;
    portal_frame(&frame);
    column = ebx(frame.count);
    return (long)from_ebp() >= (long)column;
}

void clamp_portal_ceiling_edge(void)
{
    Dword offset = esi(from_ebx() * 2UL);
    short ceiling = ax(*(const volatile short *)((const volatile unsigned char *)projected_top + offset));
    short floor = cx(*(const volatile short *)((const volatile unsigned char *)lower_plane_edge + offset));
    if (ceiling > floor)
        *(volatile short *)((volatile unsigned char *)projected_top + offset) = floor;
}

void advance_portal_ceiling_edge(void)
{
    volatile PortalProfileFrame frame;
    portal_frame(&frame);
    ++frame.count;
}

int upper_portal_is_picking(void)
{
    return eax(picking_state) == 2;
}

int cursor_after_upper_portal_start(void)
{
    volatile PortalProfileFrame frame;
    Dword x, left;
    portal_frame(&frame);
    left = ecx(frame.left);
    x = eax(picking_x);
    return (long)x >= (long)left;
}

int cursor_above_upper_portal_edge(void)
{
    Dword x = from_eax();
    Dword y = edi(picking_y);
    Dword edge = eax(projected_top[x]);
    return (long)edge >= (long)y;
}
