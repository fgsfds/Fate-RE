/* The opaque renderer stores its first VGA lane in a distinct frame byte. */
typedef struct {
    unsigned char before_lane[0x60];
    unsigned char first_lane, trailing[3];
} OpaqueWallFrame;

extern void use_opaque_wall_frame(volatile OpaqueWallFrame *);
#pragma aux use_opaque_wall_frame = "" parm [edi] modify exact [];
extern unsigned char in_al(unsigned char), from_al(void);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

void save_opaque_first_lane(void)
{
    volatile OpaqueWallFrame frame;
    use_opaque_wall_frame(&frame);
    frame.first_lane = from_al();
}

void read_opaque_first_lane(void)
{
    volatile OpaqueWallFrame frame;
    use_opaque_wall_frame(&frame);
    in_al(frame.first_lane);
}

extern void setupvlineasm(long);
#pragma aux setupvlineasm parm [eax] modify exact [eax ebx ecx edx esi edi];

#pragma aux setup_opaque_wall_columns parm [eax];
void setup_opaque_wall_columns(long shift)
{
    setupvlineasm(shift);
}
