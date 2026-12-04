typedef unsigned long Dword;
typedef long Coordinate;

typedef struct {
    Dword scratch04[9];
    Dword item_index;
    Dword scratch2c[11];
    Dword wall_end;
    Dword scratch5c[6];
    Dword sector_index, sprite_x, sprite_y;
    Dword scratch80[9];
    Dword sprite_type, scratcha8;
    unsigned char color;
} OverlaySpriteFrame;

typedef struct {
    Dword x, y, z;
    short flags;
    unsigned char scratch0e[12];
    short status;
} OverlaySprite;

extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_ebp(void);
extern unsigned char from_ah(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword);
extern void al(unsigned char);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];
#pragma aux al = parm [al] modify exact [];

extern const volatile short numsectors, listener_index, player_sprite[], sector_sprite_head[];
extern const volatile unsigned char sprite_visibility[];
extern const volatile signed char map_sprite_type_by_status[];
extern const volatile Dword processed_frame_count;

extern void overlay_continuation_32871(void);
#pragma aux overlay_continuation_32871 parm [] aborts modify exact [];
extern void overlay_continuation_3282a(void);
#pragma aux overlay_continuation_3282a parm [] aborts modify exact [];
extern void overlay_continuation_33752(void);
#pragma aux overlay_continuation_33752 parm [] aborts modify exact [];
extern void overlay_continuation_32d05(void);
#pragma aux overlay_continuation_32d05 parm [] aborts modify exact [];
extern void overlay_continuation_337cd(void);
#pragma aux overlay_continuation_337cd parm [] aborts modify exact [];

void overlay_next_wall_index(volatile OverlaySpriteFrame);
#pragma aux overlay_next_wall_index modify exact [ecx];
void overlay_next_wall_index(volatile OverlaySpriteFrame frame)
{
    ecx(frame.item_index);
    ecx(from_ecx() + 1);
    frame.item_index = from_ecx();
}

#pragma code_seg("CG32b47")
void overlay_wall_index_in_range(volatile OverlaySpriteFrame frame)
{
    eax(frame.item_index);
    if ((Coordinate)from_eax() < (Coordinate)frame.wall_end)
        overlay_continuation_32871();
}

#pragma code_seg("CG33992")
void overlay_condition_33992(volatile OverlaySpriteFrame frame)
{
    eax(frame.item_index);
    if ((Coordinate)from_eax() < (Coordinate)frame.wall_end)
        overlay_continuation_337cd();
}
#pragma code_seg("_TEXT")

void overlay_next_sector_index(volatile OverlaySpriteFrame frame)
{
    ++frame.sector_index;
}

#pragma code_seg("CG32b5e")
void overlay_sector_index_in_range(volatile OverlaySpriteFrame frame);
#pragma aux overlay_sector_index_in_range modify exact [eax ebx];
void overlay_sector_index_in_range(volatile OverlaySpriteFrame frame)
{
    ebx(frame.sector_index);
    eax(numsectors);
    if ((Coordinate)from_eax() > (Coordinate)from_ebx())
        overlay_continuation_3282a();
}
#pragma code_seg("_TEXT")

void overlay_begin_sprite_pass(volatile OverlaySpriteFrame);
#pragma aux overlay_begin_sprite_pass modify exact [eax ecx];
void overlay_begin_sprite_pass(volatile OverlaySpriteFrame frame)
{
    eax(listener_index);
    ecx(0);
    eax(player_sprite[from_eax()]);
    frame.sector_index = from_ecx();
    frame.sprite_type = from_eax();
}

long overlay_sector_first_sprite(Dword);
#pragma aux overlay_sector_first_sprite parm [esi] value [eax] modify exact [eax];
long overlay_sector_first_sprite(Dword sector)
{
    return sector_sprite_head[sector];
}

#pragma code_seg("CG32bb2")
void overlay_sprite_is_visible(void);
#pragma aux overlay_sprite_is_visible modify exact [eax ecx edx];
void overlay_sprite_is_visible(void)
{
    Dword bit;
    eax(from_ebp());
    eax((Coordinate)from_eax() >> 3);
    al(sprite_visibility[from_eax()]);
    bit = from_ebp();
    ecx(bit);
    edx(1);
    bit &= 7;
    ecx(bit);
    eax(from_eax() & 0xff);
    edx(from_edx() << bit);
    eax(from_eax() & from_edx());
    if (!((Coordinate)from_eax() > 0))
        overlay_continuation_33752();
}
#pragma code_seg("_TEXT")

int overlay_sprite_is_hidden(void)
{
    const volatile OverlaySprite *sprite = (const volatile OverlaySprite *)from_ebp();
    eax(sprite->flags);
    return (from_ah() & 0x80) != 0;
}

void overlay_wall_sprite_color(volatile OverlaySpriteFrame frame)
{
    frame.color = 0xf8;
}

int overlay_is_listener_sprite(volatile OverlaySpriteFrame frame)
{
    eax(frame.item_index);
    return from_eax() == frame.sprite_type;
}

void overlay_listener_sprite_color(volatile OverlaySpriteFrame frame)
{
    frame.color = 0x1f;
}

#pragma code_seg("CG32c2a")
void overlay_read_sprite_type_and_position(volatile OverlaySpriteFrame frame);
#pragma aux overlay_read_sprite_type_and_position modify exact [eax ecx];
void overlay_read_sprite_type_and_position(volatile OverlaySpriteFrame frame)
{
    const volatile OverlaySprite *sprite = (const volatile OverlaySprite *)from_ebp();
    eax(sprite->status);
    eax(map_sprite_type_by_status[from_eax()]);
    frame.sprite_type = from_eax();
    eax(sprite->x);
    frame.sprite_x = from_eax();
    eax(sprite->y);
    ecx(frame.sprite_type);
    frame.sprite_y = from_eax();
    if ((Coordinate)from_ecx() < 0)
        overlay_continuation_32d05();
}
#pragma code_seg("_TEXT")

void overlay_sprite_frame_phase(volatile OverlaySpriteFrame);
#pragma aux overlay_sprite_frame_phase modify exact [eax esi];
void overlay_sprite_frame_phase(volatile OverlaySpriteFrame frame)
{
    esi(frame.item_index);
    eax(processed_frame_count);
    eax(from_eax() - from_esi());
}
