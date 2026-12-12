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
extern void getzsofslope(long sector_index, long x, long y,
                        volatile long *ceiling_z, volatile long *floor_z);
#pragma aux getzsofslope modify exact [eax ebx ecx edx];

/* The frame starts at ESP after the three coordinate pushes. */
struct visibility_frame {
    long z, y, x, floor_z, ceiling_z, hit_z, hit_y, hit_x;
    long cursor, sector_index, remaining;
    long saved_registers[3], return_address;
    long target_x, target_y, target_z, target_sector;
};
extern long current_eax(void);
#pragma aux current_eax = value [eax] modify exact [];
extern long sight_value(long);
#pragma aux sight_value = parm [eax] value [eax] modify exact [eax];
extern volatile long *floor_output(volatile long *);
#pragma aux floor_output = parm [eax] value [eax] modify exact [];
extern volatile long *ceiling_output(volatile long *);
#pragma aux ceiling_output = parm [ecx] value [ecx] modify exact [];
extern void begin_visibility(long x, long y, long z, short initial_sector);
#pragma aux begin_visibility = "push esi" "push edi" "push ebp" "sub esp,32" \
    "push eax" "push edx" "push ebx" parm [eax] [edx] [ebx] [cx] modify exact [];
extern short visibility_source_sector(void);
#pragma aux visibility_source_sector = value [cx] modify exact [];
extern long visibility_sector_index(void);
#pragma aux visibility_sector_index = value [esi] modify exact [];
extern void start_visibility_queue(void);
#pragma aux start_visibility_queue = "mov ebp,1" modify exact [];
extern long bind_esi(long);
#pragma aux bind_esi = parm [esi] value [esi] modify exact [];
extern long bind_edx(long);
#pragma aux bind_edx = parm [edx] value [edx] modify exact [];
extern void begin_wall_scan(const unsigned char *);
#pragma aux begin_wall_scan = "jmp visibility_wall_test" parm [esi] modify exact [];
/* Load the wall endpoints and the origin of the sight line. */
extern void keep_visibility_wall_offset(long offset);
#pragma aux keep_visibility_wall_offset = "" parm [eax] modify exact [];
extern long visibility_wall_offset(void);
#pragma aux visibility_wall_offset = value [eax] modify exact [];
extern void keep_visibility_wall_end(const unsigned char *ptr);
#pragma aux keep_visibility_wall_end = "" parm [eax] modify exact [];
extern const visibility_wall *visibility_wall_begin(void);
#pragma aux visibility_wall_begin = value [esi] modify exact [];
extern const visibility_wall *visibility_wall_end(void);
#pragma aux visibility_wall_end = value [eax] modify exact [];
extern long visibility_cross_origin_x(void);
#pragma aux visibility_cross_origin_x = value [ebx] modify exact [];
extern long visibility_cross_origin_y(void);
#pragma aux visibility_cross_origin_y = value [edx] modify exact [];
extern long current_ecx(void);
#pragma aux current_ecx = value [ecx] modify exact [];
extern void set_visibility_cross_left(long product);
#pragma aux set_visibility_cross_left = "" parm [edi] modify exact [];
extern void set_visibility_cross_right(long product);
#pragma aux set_visibility_cross_right = "" parm [edx] modify exact [];
extern void bind_ecx(long delta);
#pragma aux bind_ecx = "" parm [ecx] modify exact [];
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
extern long visibility_neighbor(void);
#pragma aux visibility_neighbor = value [edi] modify exact [];
extern void increase_visibility_queue(void);
#pragma aux increase_visibility_queue = "inc ebp" modify exact [];
extern long visibility_queue_count(void);
#pragma aux visibility_queue_count = value [ebp] modify exact [];
extern long bind_ebx(long);
#pragma aux bind_ebx = parm [ebx] value [ebx] modify exact [];
extern void advance_visibility_wall(const visibility_wall *);
#pragma aux advance_visibility_wall = parm [esi] modify exact [];
extern short destination_visibility_sector(void);
#pragma aux destination_visibility_sector = value [bx] modify exact [];
extern void drop_visibility_frame(void);
#pragma aux drop_visibility_frame = "add esp,44" modify exact [];
#pragma aux cansee parm caller [eax] [edx] [ebx] [ecx] aborts modify exact [eax ebx ecx edx esi edi];

/* Calculate modulo 2^32, then compare the products as signed longs. */
#define CROSS_DELTA(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))
#define CROSS_PRODUCT(a, b) ((long)((unsigned long)(a) * (unsigned long)(b)))

int cansee(long x, long y, long z, short initial_sector,
           volatile struct visibility_frame frame)
{
    int visible;
    volatile long *floor, *ceiling;
    long hit_x, hit_y;
    const visibility_sector *current;
    long index, first_wall, count, hit_z;
    unsigned short flags;

    begin_visibility(x, y, z, initial_sector);
    /* A zero-length XY line needs only a sector comparison. */
    if (current_eax() == frame.target_x && sight_value(frame.y) == frame.target_y) {
        sight_value(visibility_source_sector() == (short)frame.target_sector);
        visibility_cleanup();
    }
    visibility_queue[0] = visibility_source_sector();
    bind_ecx(0);
    start_visibility_queue();
    frame.cursor = current_ecx();
    goto test_queue;
    do {
        index = sight_value(visibility_queue[visibility_sector_index()]);
        frame.sector_index = index;
        current = &sector[index];
        first_wall = bind_esi(current->first_wall);
        count = bind_edx(current->wall_count);
        first_wall = bind_esi(first_wall * sizeof(visibility_wall));
        frame.remaining = count;
        begin_wall_scan((const unsigned char *)wall + first_wall);
        /* Compare the two products of the wall-side cross product relative to the origin. */
        keep_visibility_wall_offset(visibility_wall_begin()->point2 * sizeof(visibility_wall));
        bind_edx(frame.y);
        keep_visibility_wall_end((const unsigned char *)wall + visibility_wall_offset());
        bind_ebx(frame.x);
        set_visibility_cross_left(visibility_wall_begin()->x);
        bind_ecx(visibility_wall_end()->y);
        set_visibility_cross_left(CROSS_DELTA(left_visibility_cross(), visibility_cross_origin_x()));
        bind_ecx(CROSS_DELTA(current_ecx(), visibility_cross_origin_y()));
        set_visibility_cross_left(CROSS_PRODUCT(left_visibility_cross(), current_ecx()));
        bind_ecx(CROSS_DELTA(visibility_wall_begin()->y, visibility_cross_origin_y()));
        set_visibility_cross_right(CROSS_DELTA(visibility_wall_end()->x, visibility_cross_origin_x()));
        set_visibility_cross_right(CROSS_PRODUCT(right_visibility_cross(), current_ecx()));
        if (left_visibility_cross() < right_visibility_cross())
            goto next_wall;
        /* Push hit Z, Y, X and both wall endpoints before the ray
         * coordinates. EBP remains the live queue length throughout. */
        push_visibility_intersection_outputs();
        push_visibility_intersection_arguments();
        if (!lintersect())
            goto next_wall;
        if (keep_visibility_neighbor(visibility_wall_begin()->nextsector) < 0)
            goto blocked;
        flags = visibility_flags(visibility_wall_begin()->cstat);
        if (visibility_blocked_flag((short)visibility_flags(flags & 32)))
            goto blocked;
        /* Form both addresses before pushing the fifth slope argument. */
        floor = floor_output(&frame.floor_z);
        ceiling = ceiling_output(&frame.ceiling_z);
        hit_y = bind_ebx(frame.hit_y);
        hit_x = bind_edx(frame.hit_x);
        getzsofslope((short)frame.sector_index, hit_x, hit_y, ceiling, floor);
        hit_z = sight_value(frame.hit_z);
        if (hit_z <= frame.ceiling_z)
            visibility_blocked();
        if (current_eax() >= frame.floor_z)
            visibility_blocked();
        floor = floor_output(&frame.floor_z);
        ceiling = ceiling_output(&frame.ceiling_z);
        hit_y = bind_ebx(frame.hit_y);
        hit_x = bind_edx(frame.hit_x);
        getzsofslope((short)visibility_neighbor(), hit_x, hit_y, ceiling, floor);
        hit_z = sight_value(frame.hit_z);
        if (hit_z <= frame.ceiling_z)
            visibility_blocked();
        if (current_eax() >= frame.floor_z)
            visibility_blocked();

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
        count = bind_ebx(bind_ebx(frame.remaining) - 1);
        advance_visibility_wall(visibility_wall_begin() + 1);
        frame.remaining = count;
        if (frame.remaining > 0)
            visibility_wall_start();
        ++frame.cursor;
test_queue:;
    } while (visibility_queue_count() > bind_esi(frame.cursor));

    bind_ebx(frame.target_sector);
    for (index = visibility_queue_count() - 1; index >= 0; --index) {
        if (destination_visibility_sector() == visibility_queue[index]) {
            visible = sight_value(1);
            goto done;
        }
    }
blocked:
    visible = sight_value(0);
done:
    drop_visibility_frame();
    return finish_visibility(visible);
}
