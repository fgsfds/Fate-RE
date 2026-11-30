/* Stage the sprite address, projected X and depth in the original frame.
 * The production register saves remain in assembly. */
typedef struct { unsigned char parameters[44]; } Sprite;
typedef struct {
    unsigned char before_depth[0x68];
    long depth;
    Sprite *sprite;
    unsigned char before_screen_x[0x34];
    long screen_x;
    unsigned char tail[0x20];
} SpriteFrame;
extern Sprite projected_sprites[];
extern volatile long sprite_screen_x[], sprite_depth[];
extern void frame_allocated(volatile SpriteFrame *);
#pragma aux frame_allocated = "" parm [edi] modify exact [];
extern unsigned long index_in_ebx(unsigned long);
#pragma aux index_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long index_in_eax(unsigned long);
#pragma aux index_in_eax = "" parm [eax] value [eax] modify exact [];
extern long value_in_edx(long);
#pragma aux value_in_edx = "" parm [edx] value [edx] modify exact [];
extern void screen_x_ready(long);
#pragma aux screen_x_ready = "" parm [edx] modify exact [];

#pragma aux stage_sprite_entry parm [eax];
void stage_sprite_entry(unsigned long index)
{
    volatile SpriteFrame frame;
    unsigned long slot;
    long x;
    frame_allocated(&frame);
    slot = index_in_ebx(index);
    frame.sprite = &projected_sprites[index_in_eax(slot)];
    slot = index_in_eax(slot);
    x = value_in_edx(sprite_screen_x[slot]);
    frame.depth = sprite_depth[slot];
    screen_x_ready(x);
}
