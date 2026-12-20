/* Player motion, between use and weapon handling. Only the body shares
   the owner's stack. In the callable check, eight bytes of point locals
   and the return address precede the 16-byte suffix. The inherited event
   at ESP+20 may have any initialized 32-bit representation. */
typedef union {
    unsigned long full;
    short word;
    unsigned char byte[4];
} WordHome;

#pragma pack(push,1)
typedef struct {
    unsigned char before_hitag[36];
    short hitag, extra;
} ActivationSector;

typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} ActivationWall;

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} ActivationSprite;
#pragma pack(pop)

typedef struct {
    unsigned long prior_slots[2];
    long event_word;
    unsigned long input_home;
} ActivationFrameSuffix;

typedef struct {
    long y, x;
} ActivationPoint;

typedef char activation_sector_size[sizeof(ActivationSector)==40 ? 1 : -1];
typedef char activation_wall_size[sizeof(ActivationWall)==32 ? 1 : -1];
typedef char activation_sprite_size[sizeof(ActivationSprite)==44 ? 1 : -1];
typedef char activation_suffix_size[sizeof(ActivationFrameSuffix)==16 ? 1 : -1];
typedef char activation_point_size[sizeof(ActivationPoint)==8 ? 1 : -1];

extern volatile short activation_latch[16];
extern volatile short activation_near_sector, activation_near_wall, activation_near_sprite;
extern volatile ActivationSector activation_sectors[1024];
extern volatile ActivationWall activation_walls[8192];
extern volatile ActivationSprite activation_sprites[4096];
extern const char activation_sound[];

/* ESI still holds the player at the weapon handoff. The wall
   midpoint path leaves the linked x coordinate in EBP. Expose the live
   register on every exit instead of saving it in the private frame. */
extern long activation_ebp(void);
#pragma aux activation_ebp = "" value [ebp] modify exact [];
extern void keep_player(long);
#pragma aux keep_player = "" parm [esi] modify exact [];
extern unsigned long eax(unsigned long);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long ebx(unsigned long);
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long ecx(unsigned long);
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long edx(unsigned long);
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern unsigned char al(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
extern unsigned char ah(unsigned char);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
extern unsigned char dl(unsigned char);
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
extern unsigned char dh(unsigned char);
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
extern short ax(short);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
extern short dx(short);
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
extern short cx(short);
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
extern short di(short);
#pragma aux di = "" parm [di] value [di] modify exact [];

extern void activate_sector(int);
#pragma aux activate_sector parm [eax] modify exact [eax];
/* Both aliases pass an already sign-extended short in EAX. */
extern void dispatch_sprite_event(long);
#pragma aux dispatch_sprite_event "dispatch_hit_event_" parm [eax] modify exact [eax];

/* This entry invokes the same side-effecting dispatcher. It preserves the
   real ECX input all the way through the dispatcher's saved-register return. */
extern long dispatch_keep_ecx(long, long);
#pragma aux dispatch_keep_ecx "dispatch_hit_event_" parm [eax] [ecx] value [ecx] modify exact [eax];

extern unsigned long krand(void);
#pragma aux krand value [eax] modify exact [eax];
extern void play_sound(int, long, long, int);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void play_positioned_sound(const char *, int, int, volatile long *, volatile long *, int);
#pragma aux play_positioned_sound parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

#define ADD32(a,b) ((long)((unsigned long)(a)+(unsigned long)(b)))
#define WALL_AT(at) (*(volatile ActivationWall *)((volatile unsigned char *)&activation_walls+(at)))
#define SPRITE_AT(at) (*(volatile ActivationSprite *)((volatile unsigned char *)&activation_sprites+(at)))
#define SECTOR_HITAG(at) (*(volatile short *)((volatile unsigned char *)&activation_sectors+(at)*8+36))

long update_player_activation(long raw_player, volatile ActivationFrameSuffix frame);
#pragma aux update_player_activation parm caller [esi] [] value [ebp] modify exact [eax ebx ecx edx edi];

long update_player_activation(long raw_player, volatile ActivationFrameSuffix frame)
{
    long player, sector, wall, tag, carried_event, tile;
    long x, y, next_x, next_y;
    unsigned long offset, next_offset, sector_stride;
    WordHome latch, tags;
    short index;
    ActivationPoint point;

    player=(long)eax((short)raw_player);
    latch.word=ax(activation_latch[player]);
    latch.byte[0]=al(0);
    latch.byte[1]=ah(latch.byte[1]&4);
    if ((long)eax(latch.word)!=0)
        return activation_ebp();

    index=di(activation_near_sector);
    if (index>=0) {
        sector=(long)edx(index);
        sector_stride=eax((unsigned long)sector);
        sector_stride=eax(sector_stride<<2);
        sector_stride=eax(sector_stride+(unsigned long)sector);
        tags.word=ax(SECTOR_HITAG(sector_stride));
        tags.byte[1]=ah(0);
        if ((long)eax(tags.word)==0)
            activate_sector((int)sector);
    }

    index=ax(activation_near_wall);
    if (index>=0) {
        wall=(long)eax(index);
        offset=eax((unsigned long)wall<<5);
        tag=(long)edx(WALL_AT(offset).lotag);
        if (tag==2) {
            tag=(long)eax(WALL_AT(offset).hitag);
            carried_event=dispatch_keep_ecx(tag,frame.event_word);
            if (carried_event==0x568) {
                wall=(long)eax(activation_near_wall);
                offset=eax((unsigned long)wall<<5);
                WALL_AT(offset).overpicnum=0x567;
            }
            if (frame.event_word==0x567) {
                wall=(long)eax(activation_near_wall);
                offset=eax((unsigned long)wall<<5);
                WALL_AT(offset).overpicnum=0x568;
            }

            /* The callback can redirect the wall. Its result and the
               point2 link are valid indices whenever used here. */
            wall=(long)edx(activation_near_wall);
            offset=edx((unsigned long)wall<<5);
            /* Watcom pushes the final zero first. Compute the midpoint
               while forming the y argument. Wrap before each signed
               shift, including for negative odd totals. */
            play_positioned_sound(activation_sound,
                (krand()&255UL)+3968,256,&point.x,
                (next_offset=eax((long)WALL_AT(offset).point2),
                 x=(long)ecx(WALL_AT(offset).x),
                 next_offset=eax(next_offset<<5),
                 y=(long)edx(WALL_AT(offset).y),
                 next_x=WALL_AT(next_offset).x,
                 next_y=(long)ebx(WALL_AT(next_offset).y),
                 point.x=ADD32(x,next_x)>>1,
                 point.y=ADD32(y,next_y)>>1,
                 &point.y),0);
        }
    }

    keep_player(raw_player);
    index=cx(activation_near_sprite);
    if (index<0)
        return activation_ebp();
    offset=eax(eax((long)index)*sizeof(ActivationSprite));
    tags.word=dx(SPRITE_AT(offset).lotag);
    tags.byte[1]=dh(0);
    if ((long)edx(tags.word)!=4)
        return activation_ebp();

    tags.word=ax(SPRITE_AT(offset).hitag);
    tags.byte[1]=ah(0);
    dispatch_sprite_event((long)eax(tags.word));

    /* The original writes the widened tile to the same inherited word. */
    offset=eax(eax((long)activation_near_sprite)*sizeof(ActivationSprite));
    tile=(long)edx(SPRITE_AT(offset).picnum);
    frame.event_word=tile;
    if (tile==0x568)
        SPRITE_AT(offset).picnum=0x567;
    if (frame.event_word==0x567) {
        offset=eax(eax((long)activation_near_sprite)*sizeof(ActivationSprite));
        SPRITE_AT(offset).picnum=0x568;
    }
    if (frame.event_word==0x3aa) {
        int sound=(int)eax(0xa0);
        int flags=(int)ecx(0);
        long sound_y=(long)ebx(0);
        long sound_x=(long)edx(0);
        short active;
        unsigned char cleared;
        play_sound(sound,sound_x,sound_y,flags);
        offset=eax(eax((long)activation_near_sprite)*sizeof(ActivationSprite));
        active=(short)ebx(0x3ab);
        cleared=dl(0);
        SPRITE_AT(offset).picnum=active;
        ((volatile unsigned char *)&SPRITE_AT(offset).lotag)[0]=cleared;
        ((volatile unsigned char *)&SPRITE_AT(offset).hitag)[0]=cleared;
    }

    offset=edx(edx((long)activation_near_sprite)*sizeof(ActivationSprite));
    point.x=(long)eax(SPRITE_AT(offset).x);
    point.y=(long)eax(SPRITE_AT(offset).y);
    play_positioned_sound(activation_sound,(krand()&255UL)+3968,256,
                          &point.x,&point.y,0);
    return activation_ebp();
}
