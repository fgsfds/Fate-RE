/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern short visibility_queue[];

typedef struct {
    short first_wall, wall_count;
    unsigned char planes_and_tags[36];
} visibility_sector;

typedef struct {
    long x, y;
    short point2, nextwall, nextsector;
    unsigned short cstat;
    unsigned char surface_and_tags[16];
} visibility_wall;

extern visibility_sector sector[];
extern visibility_wall wall[];

extern void visibility_cleanup(void);
#pragma aux visibility_cleanup aborts modify exact [];
extern void visibility_blocked(void);
#pragma aux visibility_blocked aborts modify exact [];
extern void visibility_wall_test(void);
#pragma aux visibility_wall_test aborts modify exact [];
extern void visibility_wall_start(void);
#pragma aux visibility_wall_start aborts modify exact [];
extern int finish_visibility(int visible);
#pragma aux finish_visibility aborts parm [eax] modify exact [eax];
extern int lintersect(void);
#pragma aux lintersect value [eax] modify exact [eax ebx ecx edx];
extern void getzsofslope(void);
#pragma aux getzsofslope modify exact [eax ebx ecx edx];

extern void begin_visibility(long x, long y, long z, short initial_sector);
#pragma aux begin_visibility = "push esi" "push edi" "push ebp" "sub esp,32" \
    "push eax" "push edx" "push ebx" parm [eax] [edx] [ebx] [cx] modify exact [];
extern short visibility_source_sector(void);
#pragma aux visibility_source_sector = value [cx] modify exact [];
extern long visibility_sector_index(void);
#pragma aux visibility_sector_index = value [esi] modify exact [];
extern long stage_visibility_sector(long sector_index);
#pragma aux stage_visibility_sector = "mov [esp+36],eax" parm [eax] value [eax] modify exact [];
/* Shared cleanup returns the sector comparison for a zero-length sight line. */
extern void check_identical_visibility_xy(void);
#pragma aux check_identical_visibility_xy = "cmp eax,[esp+60]" "jne seed_queue" "mov eax,[esp+4]" "cmp eax,[esp+64]" \
    "jne seed_queue" "cmp cx,[esp+72]" "sete al" "and eax,255" \
    "jmp visibility_cleanup" "seed_queue:"  modify exact [eax];
extern void start_visibility_queue(void);
#pragma aux start_visibility_queue = "xor ecx,ecx" "mov ebp,1" "mov [esp+32],ecx"  modify exact [ecx];
extern long first_visibility_wall(long);
#pragma aux first_visibility_wall = parm [esi] value [esi] modify exact [];
extern long visibility_wall_count(long);
#pragma aux visibility_wall_count = parm [edx] value [edx] modify exact [];
extern long stage_wall_count(long count, long first_wall_offset);
#pragma aux stage_wall_count = "mov [esp+40],edx" parm [edx] [esi] value [esi] modify exact [];
extern void begin_wall_scan(const unsigned char *);
#pragma aux begin_wall_scan = "jmp visibility_wall_test" parm [esi] modify exact [];
/* Load the wall endpoints and the origin of the sight line. */
extern void keep_visibility_wall_offset(long offset);
#pragma aux keep_visibility_wall_offset = "" parm [eax] modify exact [];
extern long visibility_wall_offset(void);
#pragma aux visibility_wall_offset = value [eax] modify exact [];
extern void load_visibility_cross_origin_y(void);
#pragma aux load_visibility_cross_origin_y = "mov edx,[esp+4]" modify exact [edx];
extern void keep_visibility_wall_end(const unsigned char *ptr);
#pragma aux keep_visibility_wall_end = "" parm [eax] modify exact [];
extern void load_visibility_cross_origin_x(void);
#pragma aux load_visibility_cross_origin_x = "mov ebx,[esp+8]" modify exact [ebx];
extern const visibility_wall *visibility_wall_begin(void);
#pragma aux visibility_wall_begin = value [esi] modify exact [];
extern const visibility_wall *visibility_wall_end(void);
#pragma aux visibility_wall_end = value [eax] modify exact [];
extern long visibility_cross_origin_x(void);
#pragma aux visibility_cross_origin_x = value [ebx] modify exact [];
extern long visibility_cross_origin_y(void);
#pragma aux visibility_cross_origin_y = value [edx] modify exact [];
extern long visibility_cross_dy(void);
#pragma aux visibility_cross_dy = value [ecx] modify exact [];
extern void set_visibility_cross_left(long product);
#pragma aux set_visibility_cross_left = "" parm [edi] modify exact [];
extern void set_visibility_cross_right(long product);
#pragma aux set_visibility_cross_right = "" parm [edx] modify exact [];
extern void set_visibility_cross_dy(long delta);
#pragma aux set_visibility_cross_dy = "" parm [ecx] modify exact [];
extern long left_visibility_cross(void);
#pragma aux left_visibility_cross = value [edi] modify exact [];
extern long right_visibility_cross(void);
#pragma aux right_visibility_cross = value [edx] modify exact [];
extern void push_visibility_intersection_outputs(void);
#pragma aux push_visibility_intersection_outputs = "lea edx,[esp+20]" "push edx" "lea edx,[esp+28]" "push edx" \
    "lea edx,[esp+36]" "push edx"  modify exact [edx];
extern void push_visibility_intersection_arguments(void);
#pragma aux push_visibility_intersection_arguments = "mov ecx,[eax+4]" "push ecx" "mov edi,[eax]" "push edi" \
    "mov eax,[esi+4]" "push eax" "mov edx,[esi]" "push edx" \
    "mov ebx,[esp+96]" "mov ecx,[esp+92]" "push ebx" "mov eax,[esp+40]" \
    "mov edx,[esp+36]" "push ecx" "mov ebx,[esp+36]" "mov ecx,[esp+96]"  modify exact [eax ebx ecx edx edi];
extern long keep_visibility_neighbor(long);
#pragma aux keep_visibility_neighbor = parm [edi] value [edi] modify exact [];
extern unsigned short visibility_flags(unsigned short);
#pragma aux visibility_flags = parm [ax] value [ax] modify exact [];
extern long visibility_blocked_flag(long);
#pragma aux visibility_blocked_flag = parm [eax] value [eax] modify exact [];
extern void prepare_visibility_sector_heights(void);
#pragma aux prepare_visibility_sector_heights = "lea eax,[esp+12]" "lea ecx,[esp+16]" "mov ebx,[esp+24]" "mov edx,[esp+28]" \
    "push eax" "movsx eax,word ptr [esp+40]"  modify exact [eax ebx ecx edx];
/* The shared frame stores both height outputs and the intersection Z. */
extern void check_visible_z(void);
#pragma aux check_visible_z = "mov eax,[esp+20]" "cmp eax,[esp+16]" "jle visibility_blocked" "cmp eax,[esp+12]" \
    "jge visibility_blocked"  modify exact [eax];
extern void prepare_visibility_neighbor_heights(void);
#pragma aux prepare_visibility_neighbor_heights = "lea eax,[esp+12]" "lea ecx,[esp+16]" "mov ebx,[esp+24]" "mov edx,[esp+28]" \
    "push eax" "movsx eax,di"  modify exact [eax ebx ecx edx];
extern long visibility_neighbor(void);
#pragma aux visibility_neighbor = value [edi] modify exact [];
extern void increase_visibility_queue(void);
#pragma aux increase_visibility_queue = "inc ebp" modify exact [];
extern long visibility_queue_count(void);
#pragma aux visibility_queue_count = value [ebp] modify exact [];
extern long remaining_visibility_walls(void);
#pragma aux remaining_visibility_walls = "mov ebx,[esp+40]" value [ebx] modify exact [ebx];
extern long keep_remaining_walls(long);
#pragma aux keep_remaining_walls = parm [ebx] value [ebx] modify exact [];
extern void save_remaining_walls(long);
#pragma aux save_remaining_walls = "mov [esp+40],ebx" parm [ebx] modify exact [];
extern void advance_visibility_wall(const visibility_wall *);
#pragma aux advance_visibility_wall = parm [esi] modify exact [];
/* Keep the original ESP-relative wall-loop condition. */
extern void check_visibility_wall(void);
#pragma aux check_visibility_wall = "cmp dword ptr [esp+40],0" "jg visibility_wall_start" "inc dword ptr [esp+32]"  modify exact [];
extern long load_visibility_queue_cursor(void);
#pragma aux load_visibility_queue_cursor = "mov esi,[esp+32]" value [esi] modify exact [esi];
extern void load_visibility_destination(void);
#pragma aux load_visibility_destination = "mov ebx,[esp+72]" modify exact [ebx];
extern short destination_visibility_sector(void);
#pragma aux destination_visibility_sector = value [bx] modify exact [];
extern void drop_visibility_frame(void);
#pragma aux drop_visibility_frame = "add esp,44" modify exact [];
#pragma aux cansee modify exact [eax ebx ecx edx esi edi];

/* Calculate modulo 2^32, then compare the products as signed longs. */
#define CROSS_DELTA(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))
#define CROSS_PRODUCT(a, b) ((long)((unsigned long)(a) * (unsigned long)(b)))

int cansee(long x, long y, long z, short initial_sector,
           long target_x, long target_y, long target_z, short target_sector)
{
    int visible;
    const visibility_sector *current;
    long index, first_wall, count;
    unsigned short flags;

    begin_visibility(x, y, z, initial_sector);
    check_identical_visibility_xy();
    visibility_queue[0] = visibility_source_sector();
    start_visibility_queue();
    goto test_queue;
    do {
        index = stage_visibility_sector(visibility_queue[visibility_sector_index()]);
        current = &sector[index];
        first_wall = first_visibility_wall(current->first_wall);
        count = visibility_wall_count(current->wall_count);
        begin_wall_scan((const unsigned char *)wall + stage_wall_count(count, first_wall * sizeof(visibility_wall)));
        /* Compare the two products of the wall-side cross product relative to the origin. */
        keep_visibility_wall_offset(visibility_wall_begin()->point2 * sizeof(visibility_wall));
        load_visibility_cross_origin_y();
        keep_visibility_wall_end((const unsigned char *)wall + visibility_wall_offset());
        load_visibility_cross_origin_x();
        set_visibility_cross_left(visibility_wall_begin()->x);
        set_visibility_cross_dy(visibility_wall_end()->y);
        set_visibility_cross_left(CROSS_DELTA(left_visibility_cross(), visibility_cross_origin_x()));
        set_visibility_cross_dy(CROSS_DELTA(visibility_cross_dy(), visibility_cross_origin_y()));
        set_visibility_cross_left(CROSS_PRODUCT(left_visibility_cross(), visibility_cross_dy()));
        set_visibility_cross_dy(CROSS_DELTA(visibility_wall_begin()->y, visibility_cross_origin_y()));
        set_visibility_cross_right(CROSS_DELTA(visibility_wall_end()->x, visibility_cross_origin_x()));
        set_visibility_cross_right(CROSS_PRODUCT(right_visibility_cross(), visibility_cross_dy()));
        if (left_visibility_cross() < right_visibility_cross())
            goto next_wall;
        push_visibility_intersection_outputs();
        push_visibility_intersection_arguments();
        if (!lintersect())
            goto next_wall;
        if (keep_visibility_neighbor(visibility_wall_begin()->nextsector) < 0)
            goto blocked;
        flags = visibility_flags(visibility_wall_begin()->cstat);
        if (visibility_blocked_flag((short)visibility_flags(flags & 32)))
            goto blocked;
        prepare_visibility_sector_heights();
        getzsofslope();
        check_visible_z();
        prepare_visibility_neighbor_heights();
        getzsofslope();
        check_visible_z();

        /* Enqueue the portal sector once. */
        for (index = visibility_queue_count() - 1; index >= 0; --index) {
            if ((long)visibility_queue[index] == visibility_neighbor())
                break;
        }
        if (index >= 0)
            goto next_wall;
        increase_visibility_queue();
        visibility_queue[visibility_queue_count() - 1] = (short)visibility_neighbor();
next_wall:
        count = keep_remaining_walls(remaining_visibility_walls() - 1);
        advance_visibility_wall(visibility_wall_begin() + 1);
        save_remaining_walls(count);
        check_visibility_wall();
test_queue:;
    } while (visibility_queue_count() > load_visibility_queue_cursor());

    load_visibility_destination();
    for (index = visibility_queue_count() - 1; index >= 0; --index) {
        if (destination_visibility_sector() == visibility_queue[index]) {
            visible = 1;
            goto done;
        }
    }
blocked:
    visible = 0;
done:
    drop_visibility_frame();
    return finish_visibility(visible);
}
