/* Stage sprite animation, dimensions, sector and colors in the original frame.
 * The renderer keeps the high word when it replaces the low tile or owner word. */
#pragma pack(1)
typedef struct {
    unsigned char before_flags[12];
    short flags, tile;
    signed char shade;
    unsigned char palette, clip_distance, padding, x_repeat, y_repeat;
    signed char x_offset, y_offset;
    short sector, status, angle, owner;
    unsigned char tail[12];
} ProjectedSprite;
#pragma pack()
typedef struct { unsigned char bytes[40]; } MapSector;
typedef union {
    unsigned long raw;
    short signed_low;
    unsigned char bytes[4];
} FrameWord;
typedef struct {
    unsigned char before_flags[0x64];
    FrameWord flags;
    long depth;
    const volatile ProjectedSprite *sprite;
    unsigned char before_sector[0x28];
    long sector_index;
    long tile_height;
    MapSector *sector;
    long screen_x;
    unsigned char before_tile[0x14];
    FrameWord tile;
    FrameWord owner;
    unsigned char tail[4];
} SpriteFrame;

extern volatile short tile_width[], tile_height[];
extern volatile long sprite_palette, sprite_shade;
extern void frame_address(volatile SpriteFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern const volatile ProjectedSprite *sprite_in_edx(const volatile ProjectedSprite *);
#pragma aux sprite_in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned char in_bh(unsigned char);
#pragma aux in_bh = "" parm [bh] value [bh] modify exact [];
extern void settransnormal(void), settransreverse(void);

#pragma aux sprite_has_dimensions parm [eax] [edx] [ebx] value [eax];
int sprite_has_dimensions(unsigned long tile, unsigned long owner, const volatile ProjectedSprite *sprite)
{
    volatile SpriteFrame frame;
    unsigned long tile_offset;
    frame_address(&frame);
    frame.tile.raw = tile;
    frame.owner.raw = owner;
    frame.sprite = sprite;
    tile_offset = in_eax(2UL * frame.tile.signed_low);
    if (*(volatile short *)((volatile char *)&tile_width + tile_offset) <= 0)
        return 0;
    if (*(volatile short *)((volatile char *)&tile_height + tile_offset) <= 0)
        return 0;
    if (frame.owner.signed_low < 0)
        return 0;
    sprite = (const volatile ProjectedSprite *)in_eax((unsigned long)frame.sprite);
    return sprite->x_repeat != 0 && sprite->y_repeat != 0;
}

#pragma aux set_sprite_color parm [eax] [edx];
void set_sprite_color(unsigned long flags, const volatile ProjectedSprite *sprite)
{
    volatile SpriteFrame frame;
    long shade;
    unsigned char mode;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = sprite_in_edx(frame.sprite);
    frame.flags.raw = flags;
    sprite_palette = in_eax(sprite->palette);
    shade = in_eax(sprite->shade);
    mode = in_bh(frame.flags.bytes[0]);
    sprite_shade = shade;
    if (mode & 2) {
        if (frame.flags.bytes[1] & 2)
            settransreverse();
        else
            settransnormal();
    }
}

extern MapSector sprite_sectors[];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];

#pragma aux prepare_sprite_sector parm [eax] value [eax];
long prepare_sprite_sector(const volatile ProjectedSprite *sprite)
{
    volatile SpriteFrame frame;
    unsigned long slot, offset;
    MapSector *sector;
    frame_address(&frame);
    frame.sprite = sprite;
    slot = in_eax(sprite->sector);
    frame.sector_index = slot;
    offset = in_edx(slot);
    slot = in_eax(slot * 4UL);
    slot = in_eax(slot + offset);
    sector = (MapSector *)in_edx((unsigned long)sprite_sectors);
    slot = in_eax(slot * 8UL);
    sector = (MapSector *)in_edx((unsigned long)sector + slot);
    sprite = (const volatile ProjectedSprite *)in_eax((unsigned long)frame.sprite);
    frame.sector = sector;
    return sprite->flags;
}

extern short owner_in_ax(void);
#pragma aux owner_in_ax = "" value [ax] modify exact [];
extern long tile_in_ebx(void);
#pragma aux tile_in_ebx = "" value [ebx] modify exact [];
extern long animateoffs(long,long);
#pragma aux animateoffs parm [eax] [edx] value [eax] modify exact [eax ecx edx];

#pragma aux animate_sprite_tile parm [ecx];
void animate_sprite_tile(unsigned long raw_tile)
{
    volatile SpriteFrame frame;
    long offset;
    frame_address(&frame);
    frame.tile.raw = raw_tile;
    offset = animateoffs(tile_in_ebx(), (long)owner_in_ax() + 32768);
    frame.tile.raw += (unsigned long)offset;
}

extern unsigned long sprite_animation[];
extern unsigned char flags_in_dl(unsigned char);
#pragma aux flags_in_dl = "" parm [dl] value [dl] modify exact [];
extern unsigned long raw_in_eax(unsigned long);
#pragma aux raw_in_eax = "" parm [eax] value [eax] modify exact [];

#pragma aux queue_animation parm [eax] [ebx] value [eax];
int queue_animation(unsigned long raw_owner, long tile)
{
    volatile SpriteFrame frame;
    unsigned char flags;
    frame_address(&frame);
    flags = flags_in_dl((unsigned char)sprite_animation[tile]);
    frame.owner.raw = raw_in_eax(raw_owner);
    return (flags & 192) != 0;
}

#pragma aux read_sprite_tile_word parm [eax] value [ax];
short read_sprite_tile_word(const volatile ProjectedSprite *sprite)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = (const volatile ProjectedSprite *)in_eax((unsigned long)frame.sprite);
    return sprite->tile;
}

#pragma aux read_sprite_owner_word parm [eax] value [ax];
short read_sprite_owner_word(const volatile ProjectedSprite *sprite)
{
    return sprite->owner;
}

#pragma aux sprite_signed_tile parm [eax] value [ebx];
long sprite_signed_tile(unsigned long raw_tile)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.tile.raw = raw_tile;
    return frame.tile.signed_low;
}

#pragma aux sprite_inputs_ready parm [edx] [eax];
void sprite_inputs_ready(long screen, unsigned long raw_tile)
{
    volatile SpriteFrame frame;
    frame_address(&frame);
    frame.screen_x = screen;
    frame.tile.raw = raw_tile;
}

#pragma aux load_sprite_animation parm [ebx] value [dl];
unsigned char load_sprite_animation(long tile)
{
    return (unsigned char)sprite_animation[tile];
}
