/* Private caller-cleaned ABI contexts for the live pushmove frame tail.
   The by-value area starts at entry ESP+4. Placement retains the owner
   frame and uses only the field operation from each compiled context. */
struct Sector;

typedef union { long full; short low; } PushQueueIndex;

typedef struct {
    long pass_status;
    short *sector_num;
    long *z;
    long direction;
    const struct Sector *neighbor;
    long retries;
    unsigned long fraction;
    long dx, dy;
    long nudge_x, nudge_y;
    long wall_index;
    PushQueueIndex queue_index;
} PushFrameTail;

typedef char push_frame_tail_size[sizeof(PushFrameTail) == 52 ? 1 : -1];

long stack_read_dx(PushFrameTail frame);
#pragma aux stack_read_dx parm caller [] value [ebx] modify exact [ebx];
long stack_read_dx(PushFrameTail frame)
{
    return frame.dx;
}

long stack_read_dy(PushFrameTail frame);
#pragma aux stack_read_dy parm caller [] value [edx] modify exact [edx];
long stack_read_dy(PushFrameTail frame)
{
    return frame.dy;
}

void stack_store_neighbor(const struct Sector *neighbor, volatile PushFrameTail frame);
#pragma aux stack_store_neighbor parm caller [edx] [] modify exact [];
void stack_store_neighbor(const struct Sector *neighbor, volatile PushFrameTail frame)
{
    frame.neighbor = neighbor;
}

long stack_read_pass(PushFrameTail frame);
#pragma aux stack_read_pass parm caller [] value [ecx] modify exact [ecx];
long stack_read_pass(PushFrameTail frame)
{
    return frame.pass_status;
}

void stack_store_pass_cx(long status, volatile PushFrameTail frame);
#pragma aux stack_store_pass_cx parm caller [ecx] [] modify exact [];
void stack_store_pass_cx(long status, volatile PushFrameTail frame)
{
    frame.pass_status = status;
}

void stack_store_pass_bx(long status, volatile PushFrameTail frame);
#pragma aux stack_store_pass_bx parm caller [ebx] [] modify exact [];
void stack_store_pass_bx(long status, volatile PushFrameTail frame)
{
    frame.pass_status = status;
}

long stack_read_queue_index(PushFrameTail frame);
#pragma aux stack_read_queue_index parm caller [] value [eax] modify exact [eax];
long stack_read_queue_index(PushFrameTail frame)
{
    return frame.queue_index.low;
}

void stack_store_queue_index(long index, volatile PushFrameTail frame);
#pragma aux stack_store_queue_index parm caller [ebx] [] modify exact [];
void stack_store_queue_index(long index, volatile PushFrameTail frame)
{
    frame.queue_index.full = index;
}

void stack_store_dx(long dx, volatile PushFrameTail frame);
#pragma aux stack_store_dx parm caller [edx] [] modify exact [];
void stack_store_dx(long dx, volatile PushFrameTail frame)
{
    frame.dx = dx;
}

void stack_store_dy(long dy, volatile PushFrameTail frame);
#pragma aux stack_store_dy parm caller [eax] [] modify exact [];
void stack_store_dy(long dy, volatile PushFrameTail frame)
{
    frame.dy = dy;
}

long stack_read_dy_bx(PushFrameTail frame);
#pragma aux stack_read_dy_bx parm caller [] value [ebx] modify exact [ebx];
long stack_read_dy_bx(PushFrameTail frame)
{
    return frame.dy;
}

long stack_read_dx_dx(PushFrameTail frame);
#pragma aux stack_read_dx_dx parm caller [] value [edx] modify exact [edx];
long stack_read_dx_dx(PushFrameTail frame)
{
    return frame.dx;
}
