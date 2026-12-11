/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern unsigned char sector[];
extern unsigned short sqrtable[];

/* Preserve the frame used by the shared return and resolve the sector. */
extern void begin_combined_height(short sector_index, long x, long y, long *ceiling);
#pragma aux begin_combined_height = "push esi" "push edi" "push ebp" "sub esp,8" \
    "push edx" "push ebx" "push ecx" "cwde" "mov esi,eax" "shl esi,2" "add esi,eax" \
    "mov ebp,offset sector" "shl esi,3" "add ebp,esi" parm [ax] [edx] [ebx] [ecx] modify exact [eax esi];
extern long *initial_ceiling_output(void);
#pragma aux initial_ceiling_output = value [ecx] modify exact [];
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat;
    short ceilingpicnum, ceilingheinum;
    unsigned char ceiling_surface[4];
    short floorpicnum, floorheinum;
    unsigned char rest[12];
} slope_sector;

extern const slope_sector *current_sector(void);
#pragma aux current_sector = value [ebp] modify exact [];
extern long slope_edx(long);
#pragma aux slope_edx = parm [edx] value [edx] modify exact [];
extern long slope_eax(long);
#pragma aux slope_eax = parm [eax] value [eax] modify exact [];
extern short slope_ax(short);
#pragma aux slope_ax = parm [ax] value [ax] modify exact [];
extern short slope_dx(short);
#pragma aux slope_dx = parm [dx] value [dx] modify exact [];
extern long *floor_height_output(void);
#pragma aux floor_height_output = "mov edx,[esp+36]" value [edx] modify exact [edx];
extern long *ceiling_height_output(void);
#pragma aux ceiling_height_output = "mov edx,[esp]" value [edx] modify exact [edx];
/* Measure the first wall and keep its deltas for the slope projection. */
typedef struct {
    unsigned long x, y;
    short point2;
    unsigned char rest[22];
} slope_wall;
extern const slope_wall wall[];
extern const slope_wall *wall_begin(const slope_wall *);
#pragma aux wall_begin = parm [esi] value [esi] modify exact [];
extern const slope_wall *wall_end(const slope_wall *);
#pragma aux wall_end = parm [eax] value [eax] modify exact [];
extern unsigned long slope_ebx(unsigned long);
#pragma aux slope_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned long slope_ecx(unsigned long);
#pragma aux slope_ecx = parm [ecx] value [ecx] modify exact [];
extern unsigned long slope_edi(unsigned long);
#pragma aux slope_edi = parm [edi] value [edi] modify exact [];
extern unsigned long save_dx(unsigned long);
#pragma aux save_dx = "mov [esp+16],edx" parm [edx] value [edx] modify exact [];
extern void set_square(unsigned long, unsigned long, const slope_wall *);
#pragma aux set_square = "test eax,eax" "jns square_ready" "neg eax" "square_ready:" parm [eax] [edi] [esi] modify exact [eax];
extern long combined_wall_squared(void);
#pragma aux combined_wall_squared = value [eax] modify exact [];
extern signed char combined_sqrt_width(long square);
#pragma aux combined_sqrt_width = "bsr ecx,eax" parm [eax] value [cl] modify exact [ecx];
extern long load_combined_sqrt(long index);
#pragma aux load_combined_sqrt = "movzx eax,word ptr [eax*2+sqrtable]" parm [eax] value [eax] modify exact [eax];
extern long shrink_combined_square(void);
#pragma aux shrink_combined_square = "sub cl,9" "and cl,0feh" "sar eax,cl" value [eax] modify exact [eax ecx];
extern long expand_combined_root(long root);
#pragma aux expand_combined_root = "sar cl,1" "shl eax,cl" parm [eax] value [eax] modify exact [eax ecx];
extern long save_combined_length(long root);
#pragma aux save_combined_length = "mov [esp+12],eax" parm [eax] value [eax] modify exact [];
/* The square root leaves the wall and its Y delta live in ESI and EDI. */
extern const slope_wall *saved_wall(void);
#pragma aux saved_wall = value [esi] modify exact [];
extern unsigned long saved_dy(void);
#pragma aux saved_dy = value [edi] modify exact [];
extern unsigned long point_x(void);
#pragma aux point_x = "mov edx,[esp+8]" value [edx] modify exact [edx];
extern unsigned long point_y(void);
#pragma aux point_y = "mov ebx,[esp+4]" value [ebx] modify exact [ebx];
extern unsigned long origin_y(void);
#pragma aux origin_y = value [ecx] modify exact [];
extern unsigned long saved_dx(void);
#pragma aux saved_dx = "mov eax,[esp+16]" value [eax] modify exact [eax];
extern unsigned long slope_esi(unsigned long);
#pragma aux slope_esi = parm [esi] value [esi] modify exact [];

/* Compute (wall_dx * point_dy - wall_dy * point_dx) >> 3 in 64 bits. */
extern long project_combined_wall_normal(unsigned long dx, unsigned long py, unsigned long negative_dy, unsigned long px);
#pragma aux project_combined_wall_normal = "imul ebx" "xchg esi,eax" "mov ebx,edx" \
    "imul edi" "add eax,esi" "adc edx,ebx" "shrd eax,edx,3" \
    parm [eax] [ebx] [esi] [edi] value [eax] modify exact [eax ebx edx esi];
extern long saved_distance(void);
#pragma aux saved_distance = "mov ecx,[esp+12]" value [ecx] modify exact [ecx];
extern long scale_height(long heinum, long normal, long distance);
#pragma aux scale_height = "imul ebx" "idiv ecx" parm [eax] [ebx] [ecx] value [eax] modify exact [eax edx];
extern void drop_combined_locals(void);
#pragma aux drop_combined_locals = "add esp,20" modify exact [];
extern void finish_combined_height(void);
#pragma aux finish_combined_height aborts modify exact [];
#pragma aux getzsofslope modify exact [eax ebx ecx edx esi edi];

void getzsofslope(short sector_index, long x, long y, long *ceiling, long *floor)
{
    long height, root, distance, offset, normal, floor_normal;
    long *output;
    long ceiling_flags, floor_flags;
    short flags, heinum;
    const slope_wall *start, *end;
    unsigned long dx, dy, x0, y0, squared_x, px, py, negative_dy;

    begin_combined_height(sector_index, x, y, ceiling);
    height = slope_eax(current_sector()->ceilingz);
    *initial_ceiling_output() = height;
    output = floor_height_output();
    height = slope_eax(current_sector()->floorz);
    *output = height;
    ceiling_flags = slope_edx(current_sector()->ceilingstat);
    floor_flags = slope_eax(current_sector()->floorstat);
    if (!((floor_flags | ceiling_flags) & 2))
        goto done;

    /* Preserve wraparound when squaring the first wall deltas. */
    start = wall_begin(wall + slope_eax(current_sector()->wallptr));
    end = wall_end(wall + start->point2);
    x0 = slope_ebx(start->x);
    dx = save_dx(slope_edx(end->x) - x0);
    squared_x = slope_edx(dx * dx);
    y0 = slope_ecx(start->y);
    dy = slope_edi(slope_edi(end->y) - y0);
    set_square(dy * dy + squared_x, dy, start);
    /* The table is exact for small squares. Normalize larger squares first. */
    if (combined_sqrt_width(combined_wall_squared()) < 11)
        root = load_combined_sqrt(combined_wall_squared());
    else
        root = expand_combined_root(load_combined_sqrt(shrink_combined_square()));
    distance = save_combined_length((root >> 10) << 5);
    if (distance == 0)
        goto done;

    /* Form the signed normal and the point relative to the first endpoint. */
    px = point_x();
    dy = slope_eax(saved_dy());
    x0 = slope_ebx(saved_wall()->x);
    slope_ecx(saved_wall()->y);
    negative_dy = slope_eax(0UL - dy);
    px = slope_edx(px - x0);
    py = point_y();
    px = slope_edi(px);
    negative_dy = slope_esi(negative_dy);
    dx = saved_dx();
    py = slope_ebx(py - origin_y());
    normal = project_combined_wall_normal(dx, py, negative_dy, px);

    flags = slope_dx(current_sector()->ceilingstat);
    ceiling_flags = slope_edx(slope_dx(flags & 2));
    floor_normal = slope_esi(normal);
    if (ceiling_flags) {
        distance = saved_distance();
        heinum = slope_dx(current_sector()->ceilingheinum);
        normal = slope_ebx(normal);
        offset = scale_height(heinum, normal, distance);
        output = ceiling_height_output();
        *output = (long)((unsigned long)*output + offset);
    }
    flags = slope_ax(current_sector()->floorstat);
    if (slope_eax(slope_ax(flags & 2))) {
        distance = saved_distance();
        heinum = slope_ax(current_sector()->floorheinum);
        floor_normal = slope_ebx(floor_normal);
        offset = scale_height(heinum, floor_normal, distance);
        output = floor_height_output();
        *output = (long)((unsigned long)*output + offset);
    }
done:
    drop_combined_locals();
    finish_combined_height();
}
