/* State changes at the actor sound joins. The private stack frames model
 * the caller's signed actor and sprite slots. Only the operations between
 * stack setup and teardown are placed. Bindings below emit no instructions. */
extern volatile unsigned char actor_has_fired[], actor_kind[];
extern volatile short actor_sector[];
extern volatile long actor_x[], actor_y[];
extern volatile char sprite_x[], sprite_y[], sprite_sector[];
extern volatile short loop_toggle_a;

extern int in_eax(int);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern int in_edx(int);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern int in_esi(int);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern unsigned char in_bl(unsigned char);
#pragma aux in_bl = parm [bl] value [bl] modify exact [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = parm [cl] value [cl] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = parm [dl] value [dl] modify exact [];
extern unsigned char in_bh(unsigned char);
#pragma aux in_bh = parm [bh] value [bh] modify exact [];
extern unsigned char in_ch(unsigned char);
#pragma aux in_ch = parm [ch] value [ch] modify exact [];
extern short in_bx(short);
#pragma aux in_bx = parm [bx] value [bx] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];

#pragma aux clear_fired parm [eax] modify exact [eax ebx ecx edx esi]
void clear_fired(int slot)
{
    volatile short stacked = (short)slot;
    int actor = in_eax(stacked);
    actor_has_fired[actor] = in_cl(0);
}

#pragma aux resume_chase parm [eax] modify exact [eax ebx ecx edx esi]
void resume_chase(int slot)
{
    volatile short stacked = (short)slot;
    int actor = in_edx(stacked);
    actor_has_fired[actor] = in_cl(0);
    actor_kind[actor] = 2;
}

#pragma aux finish_chase parm [eax] modify exact [eax ebx ecx edx esi]
void finish_chase(int slot)
{
    volatile short stacked = (short)slot;
    int actor = in_eax(stacked);
    actor_has_fired[actor] = in_dl(0);
    actor_kind[actor] = 2;
}

#pragma aux clear_kind parm [eax] modify exact [eax ebx ecx edx esi]
void clear_kind(int slot)
{
    volatile short stacked = (short)slot;
    int actor = in_eax(stacked);
    actor_kind[actor] = in_cl(0);
}

#pragma aux clear_kind_high parm [eax] modify exact [eax ebx ecx edx esi]
void clear_kind_high(int slot)
{
    volatile short stacked = (short)slot;
    int actor = in_eax(stacked);
    actor_kind[actor] = in_bh(0);
}

/* Same storage, distinct declaration to prevent a shared store tail. */
extern volatile unsigned char lost_actor_kind[];
#pragma aux lose_sector parm [eax] modify exact [eax ebx ecx edx esi]
void lose_sector(int slot)
{
    volatile short stacked = (short)slot;
    int actor = in_eax(stacked);
    actor_sector[actor] = -1;
    lost_actor_kind[actor] = in_cl(0);
}

#pragma aux finish_search parm [eax] modify exact [eax ebx ecx edx esi]
void finish_search(int slot)
{
    volatile short stacked = (short)slot;
    int actor = in_eax(stacked);
    /* The index copy and its low byte cancel in DL. */
    unsigned char copy = in_edx(actor);
    long none = in_ebx(-1);
    unsigned char zero = in_dl(copy ^ actor);
    actor_sector[actor] = none;
    actor_kind[actor] = zero;
}

#define SPRITE_FIELD(type, base) (*(volatile type *)((base) + offset))
#pragma aux track_stack_sprite parm [eax] [edi] modify exact [eax ebx ecx edx esi]
int track_stack_sprite(int slot, int sprite)
{
    volatile struct { short actor, pad, sprite; } frame;
    int offset, actor;
    unsigned char zero, kind, copy;
    short sector;
    frame.actor = slot;
    frame.sprite = sprite;
    offset = in_edx((int)frame.sprite * 44);
    actor = in_eax(frame.actor);
    actor_x[actor] = in_ebx(SPRITE_FIELD(long, sprite_x));
    actor_y[actor] = in_ebx(SPRITE_FIELD(long, sprite_y));
    /* Clear BL while retaining the rest of the copied index. */
    copy = in_ebx(actor);
    zero = in_bl(copy ^ in_eax(actor));
    sector = in_dx(SPRITE_FIELD(short, sprite_sector));
    actor_has_fired[actor] = zero;
    kind = in_bh(2);
    actor_sector[actor] = sector;
    actor_kind[actor] = kind;
    return loop_toggle_a;
}

#pragma aux track_sprite parm [eax] [edi] modify exact [eax ebx ecx edx esi]
int track_sprite(int slot, int sprite)
{
    volatile short stacked = (short)slot;
    int offset = in_esi((short)sprite * 44);
    int actor = in_edx(stacked);
    unsigned char zero = in_cl(0), kind;
    long x = in_ebx(SPRITE_FIELD(long, sprite_x)), y;
    short sector;
    actor_has_fired[actor] = zero;
    actor_x[actor] = x;
    y = in_ebx(SPRITE_FIELD(long, sprite_y));
    kind = in_ch(2);
    actor_y[actor] = y;
    sector = in_bx(SPRITE_FIELD(short, sprite_sector));
    actor_kind[actor] = kind;
    actor_sector[actor] = sector;
    return loop_toggle_a;
}

#pragma aux read_action_toggle modify exact [eax]
int read_action_toggle(void)
{
    return loop_toggle_a;
}
