/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman.
   See BUILDLIC.TXT. */
#pragma pack(push,1)
typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} ActivationWall;
#pragma pack(pop)

typedef struct {
    int sound_type;
    long y, x;
} MidpointFrameSuffix;

typedef char midpoint_wall_size[sizeof(ActivationWall)==32 ? 1 : -1];
typedef char midpoint_suffix_size[sizeof(MidpointFrameSuffix)==12 ? 1 : -1];

extern volatile ActivationWall activation_midpoint_walls[8192];

/* Input EAX is the byte offset of the valid linked wall. EBP is the
   explicit next-X result and is intentionally replaced. */
long activation_linked_wall_x(unsigned long next_offset);
#pragma aux activation_linked_wall_x parm [eax] value [ebp];
long activation_linked_wall_x(unsigned long next_offset)
{
    return ((volatile ActivationWall *)
            ((volatile unsigned char *)&activation_midpoint_walls+next_offset))->x;
}

extern unsigned long activation_next_x_in_ebp(void);
#pragma aux activation_next_x_in_ebp = "" value [ebp] modify exact [];

/* The owner keeps the linked coordinate in EBP across its Y load and
   pointer calculation. The game halves the wrapped dword sum afterwards. */
unsigned long activation_sum_wall_x(unsigned long first_x);
#pragma aux activation_sum_wall_x parm [ecx] value [ecx] modify exact [ecx];
unsigned long activation_sum_wall_x(unsigned long first_x)
{
    return first_x + activation_next_x_in_ebp();
}

/* At the owner placement ESP points to outgoing Y*. ESP+4 is the
   already-pushed sound type and ESP+8/+12 are the actual Y and X locals.
   A private CALL has its own ordinary return dword in place of Y*. */
void activation_store_wall_midpoint(long x, long y, volatile MidpointFrameSuffix frame);
#pragma aux activation_store_wall_midpoint parm caller [ecx] [edx] [] modify exact [];
void activation_store_wall_midpoint(long x, long y, volatile MidpointFrameSuffix frame)
{
    frame.x=x;
    frame.y=y;
}
