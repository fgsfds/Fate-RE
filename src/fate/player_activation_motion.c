/* Player pose, wall use and activation before weapon handling.
   The owner supplies the frame, player in SI and initialized event and
   input words at ESP+20 and ESP+24. A direct call puts the two coordinate
   locals and return slot before the same 16-byte frame suffix.
   Packed layouts from Build Engine & Tools, copyright (c) 1993-1997
   Ken Silverman. See BUILDLIC.TXT. */
typedef union {
    unsigned long full;
    short word;
    unsigned char byte[4];
} WordHome;

#pragma pack(push,1)
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    unsigned char before_hitag[24];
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
    long sprite_player;
    unsigned long prior_slot;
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

extern volatile short use_held_wall[16], use_heal_timer[16];

/* The wall and sprite output addresses are inferred from neartag's ABI.
   Older assembly names near_sprite and near_wall are reversed here. */
extern volatile long use_near_distance;
extern const char use_heal_sound[];

extern void neartag(long, long, long, int, int, volatile short *, volatile short *,
                    volatile short *, volatile long *, long, int);
#pragma aux neartag parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

extern volatile short horizontal_angle[16];
extern long horizontal_x[16], horizontal_y[16], horizontal_z[16];
extern short horizontal_sector[16];
extern volatile long mouse_status[16];
extern int adjust_player_status(int, int);
#pragma aux adjust_player_status parm [eax] [edx] value [eax] modify exact [eax edx];
/* The healing loop keeps its player in EDI across the audio and status
   calls. Reserve the live EDI at the later wall midpoint calculation so
   the linked x coordinate still reaches the caller in EBP. */
extern long live_edi(void);
#pragma aux live_edi = "" value [edi] modify exact [];
extern long edi(long);
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long live_eax(void);
#pragma aux live_eax = "" value [eax] modify exact [];
extern unsigned long live_edx(void);
#pragma aux live_edx = "" value [edx] modify exact [];
/* Reserve the scratch registers while Watcom assigns the view to
   EBP. The invalid-sector path keeps the scaled player offset in EAX
   and forms the Y base in EDX. Neither constraint emits instructions. */
extern void reserve_view(void);
#pragma aux reserve_view = "" modify exact [ebx ecx edx edi];
extern long before_y(long);
#pragma aux before_y = "" parm [eax] value [eax] modify exact [edx];
extern short bx(short);
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
extern unsigned char bh(unsigned char);
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#define WORD_AT(array,offset) (*(volatile short *)((volatile unsigned char *)&(array)+(offset)))

typedef struct {
    short sine[2048];
    ActivationWall walls[8192];
} BoardGeometry;
typedef char geometry_size[sizeof(BoardGeometry)==0x41000UL ? 1 : -1];
extern volatile BoardGeometry walls_and_sine;

/* The -1 wall sentinel selects three real sine words before the wall
   array. Complete the wrapped offset arithmetic before taking a pointer. */
enum { WALL_PICNUM = 16, WALL_OVERPICNUM = 18, WALL_LOTAG = 26 };
#define QUERY_WORD(at,field) \
    (*(volatile short *)((volatile unsigned char *)&walls_and_sine + \
        ((at) + sizeof(walls_and_sine.sine) + (field))))

extern volatile short horizontal_player_sprite[16];
extern volatile long horizontal_ceiling_z, horizontal_ceiling_hit;
extern volatile long vertical_velocity[16];
extern volatile unsigned char pose_player_mode[16];
extern volatile long board_state_5ae1c[16];
extern volatile short pose_numsectors;
extern const char pose_damage_sound[];
extern int setsprite(int, long, long, long);
#pragma aux setsprite parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
#define SUB32(a,b) ((long)((unsigned long)(a)-(unsigned long)(b)))
#define LONG_AT(array,offset) (*(volatile long *)((volatile unsigned char *)&(array)+(offset)))

long update_player_activation(long raw_player, volatile ActivationFrameSuffix frame);
#pragma aux update_player_activation parm caller [esi] [] value [ebp] modify exact [eax ebx ecx edx edi];

long update_player_activation(long raw_player, volatile ActivationFrameSuffix frame)
{
    long player, sector, wall, tag, carried_event, tile;
    long x, y, next_x, next_y, hold_edi;
    unsigned long offset, next_offset, sector_stride;
    WordHome latch, tags;
    short index;
    ActivationPoint point;

    long range_z, tag_low;
    unsigned long word_offset, player_offset, wall_offset;
    short held, new_tile, timer_word;
    WordHome tag_bits, input_bits;

    long damage, adjusted, range_x, range_y, ceiling, floor, hit_z, z, view, shifted, sprite_index;
    unsigned long mode, sprite_offset;
    short facing, checked_sector;

    /* Apply the live range and floor limits in their original order. */
    player=(long)eax((short)raw_player);
    ceiling=(long)edx(horizontal_ceiling_hit);
    player_offset=eax((unsigned long)player<<2);
    ceiling=(long)edx(SUB32(ceiling,0x400));
    if (ceiling<LONG_AT(horizontal_z,player_offset)) {
        LONG_AT(horizontal_z,player_offset)=ceiling;
        LONG_AT(vertical_velocity,player_offset)=(long)edx(0);
    }

    player=(long)eax((short)raw_player);
    ceiling=(long)edx(horizontal_ceiling_z);
    player_offset=eax((unsigned long)player<<2);
    ceiling=(long)edx(ADD32(ceiling,0x400));
    if (ceiling>LONG_AT(horizontal_z,player_offset)) {
        long stopped=(long)ecx(0);
        LONG_AT(horizontal_z,player_offset)=ceiling;
        LONG_AT(vertical_velocity,player_offset)=stopped;
    }

    /* The pre-callback player sector names a valid Build sector. */
    player=(long)edx((short)raw_player);
    sector=(long)ebx(WORD_AT(horizontal_sector,(unsigned long)player*2));
    sector_stride=eax((unsigned long)sector);
    sector_stride=eax(sector_stride<<2);
    sector_stride=eax(sector_stride+(unsigned long)sector);
    floor=(long)ebx(LONG_AT(activation_sectors,sector_stride*8+8));
    player_offset=eax((unsigned long)player);
    player_offset=eax(player_offset<<2);
    floor=(long)ebx(SUB32(floor,0x400));
    if (floor<LONG_AT(horizontal_z,player_offset))
        LONG_AT(horizontal_z,player_offset)=floor;

    /* This per-player board value is interpolated in the frame renderer. */
    player=(long)eax((short)raw_player);
    (void)edx(0);
    (void)dl(pose_player_mode[player]);
    mode=live_edx();
    if (mode!=3) {
        (void)edx(frame.input_home);
        (void)dh(0);
        (void)dl((unsigned char)live_edx()&0x20);
        if ((long)edx((short)live_edx())>0) {
            player_offset=eax((unsigned long)player<<2);
            view=LONG_AT(board_state_5ae1c,player_offset);
            reserve_view();
            if (view>0x30) {
                shifted=(long)edx(view);
                view=(long)ebx(view);
                shifted=(long)edx(shifted>>4);
                view=(long)ebx(SUB32(view,shifted));
                LONG_AT(board_state_5ae1c,player_offset)=view;
            }
        }

        (void)eax(frame.input_home);
        (void)ah(0);
        (void)al((unsigned char)live_eax()&0x10);
        if ((long)eax((short)live_eax())>0) {
            player=(long)eax((short)raw_player);
            player_offset=eax((unsigned long)player<<2);
            view=(long)ecx(LONG_AT(board_state_5ae1c,player_offset));
            if (view<0x1000) {
                shifted=(long)edx(view);
                shifted=(long)edx(shifted>>4);
                LONG_AT(board_state_5ae1c,player_offset)=edi(ADD32(view,shifted));
            }
        }
    }

    player=(long)eax((short)raw_player);
    /* Save the unscaled index for valid-sector damage. EAX holds it
       while Watcom scales EBP for dwords and then EDI for words. */
    player_offset=player;
    frame.sprite_player=player;
    (void)eax(player);
    player_offset<<=2;
    player=(long)live_eax();
    word_offset=(unsigned long)edi(player+player);
    z=(long)ecx(LONG_AT(horizontal_z,player_offset));
    range_y=(long)ebx(LONG_AT(horizontal_y,player_offset));
    range_x=(long)edx(LONG_AT(horizontal_x,player_offset));
    sprite_index=(long)eax(WORD_AT(horizontal_player_sprite,word_offset));
    z=(long)ecx(ADD32(z,0x2000));
    (void)setsprite(sprite_index,range_x,range_y,z);

    /* Reload mapping and angle after the callback before testing status. */
    sprite_index=(long)eax(WORD_AT(horizontal_player_sprite,word_offset));
    sprite_offset=eax((unsigned long)sprite_index*sizeof(ActivationSprite));
    facing=dx(WORD_AT(horizontal_angle,word_offset));
    SPRITE_AT(sprite_offset).angle=facing;
    if (LONG_AT(mouse_status,player_offset)<0)
        goto use_wall;

    checked_sector=cx(WORD_AT(horizontal_sector,word_offset));
    if (checked_sector<0 || checked_sector>=pose_numsectors) {
        player=edi((short)raw_player);
        player_offset=before_y(eax((unsigned long)player));
        range_y=(long)edx((unsigned long)&horizontal_y);
        player_offset=eax(player_offset<<2);
        play_positioned_sound(pose_damage_sound,(krand()&127UL)+4032,64,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)range_y+player_offset),1);
        damage=(long)edx(-3);
        adjusted=(long)eax(edi(player));
    } else {
        ceiling=(long)eax(horizontal_ceiling_z);
        hit_z=(long)edx(horizontal_ceiling_hit);
        ceiling=(long)eax(ADD32(ceiling,0x800));
        if (ceiling<=hit_z)
            goto use_wall;
        play_positioned_sound(pose_damage_sound,(krand()&127UL)+4032,64,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)&horizontal_y+player_offset),1);
        damage=(long)edx(-3);
        adjusted=(long)eax(frame.sprite_player);
    }
    (void)adjust_player_status(adjusted,damage);

use_wall:
    /* Any nonnegative held index was previously obtained from the wall table. */
    player=(short)raw_player;
    if (use_held_wall[player]>=0 && mouse_status[player]>=0) {
        wall=(long)eax(activation_near_wall);
        wall_offset=eax((unsigned long)wall<<5);
        tag=(long)eax(QUERY_WORD(wall_offset,WALL_LOTAG));
        if (tag==7) {
            input_bits.full=eax(frame.input_home);
            input_bits.byte[0]=al(0);
            input_bits.byte[1]=ah(input_bits.byte[1]&4);
            if ((long)eax(input_bits.word)!=0)
                goto query_use;
        }

        player=(long)eax((short)raw_player);
        wall=(long)eax(use_held_wall[player]);
        wall_offset=eax((unsigned long)wall<<5);
        tile=(long)edx(WALL_AT(wall_offset).overpicnum);
        if (tile==91)
            WALL_AT(wall_offset).overpicnum=90;
        else {
            tile=(long)edx(WALL_AT(wall_offset).picnum);
            if (tile==91)
                WALL_AT(wall_offset).picnum=90;
        }
        player=(long)eax((short)raw_player);
        use_held_wall[player]=-1;
    }

query_use:
    input_bits.full=eax(frame.input_home);
    input_bits.byte[0]=al(0);
    input_bits.byte[1]=ah(input_bits.byte[1]&4);
    if ((long)eax(input_bits.word)<=0)
        goto exit_action;

    player=(short)raw_player;
    word_offset=(unsigned long)player*2;
    /* Read z before the query can change the player's sector. */
    range_z=horizontal_z[player];
    neartag(horizontal_x[player],horizontal_y[player],range_z,
            (int)WORD_AT(horizontal_sector,word_offset),
            (int)WORD_AT(horizontal_angle,word_offset),&activation_near_sector,
            &activation_near_wall,&activation_near_sprite,&use_near_distance,1024,3);

    sector=(long)eax(activation_near_sector);
    if (sector==-1) {
        /* The current sector is valid when used as a fallback table index. */
        sector=(long)eax(WORD_AT(horizontal_sector,word_offset));
        sector_stride=edx((unsigned long)sector);
        sector_stride=edx(sector_stride<<2);
        sector_stride=edx(sector_stride+(unsigned long)sector);
        tag_bits.word=bx(WORD_AT(activation_sectors,sector_stride*8+36));
        tag_bits.byte[1]=bh(0);
        tag=(long)edx(WORD_AT(activation_sectors,sector_stride*8+34));
        tag_low=(long)ebx(tag_bits.word);
        if (((unsigned long)tag|(unsigned long)tag_low)!=0)
            activation_near_sector=(short)eax(sector);
    }

    wall=(long)eax(activation_near_wall);
    wall_offset=eax((unsigned long)wall<<5);
    tag=(long)edx(QUERY_WORD(wall_offset,WALL_LOTAG));
    if (tag!=7)
        goto activation;

    tile=(long)edx(QUERY_WORD(wall_offset,WALL_OVERPICNUM));
    /* An idle overlay takes priority over the base wall texture. */
    if (tile==90) {
        player=edi((short)raw_player);
        player_offset=(unsigned long)player;
        player_offset=eax(player_offset<<2);
        play_positioned_sound(use_heal_sound,(krand()&127UL)+4032,256,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)&horizontal_y+player_offset),1);
        new_tile=(short)ecx(91);
        wall=(long)eax(activation_near_wall);
        held=dx(activation_near_wall);
        wall_offset=eax((unsigned long)wall<<5);
        use_held_wall[player]=held;
        QUERY_WORD(wall_offset,WALL_OVERPICNUM)=new_tile;
    } else {
        tile=(long)eax(QUERY_WORD(wall_offset,WALL_PICNUM));
        if (tile==90) {
            player=edi((short)raw_player);
            player_offset=(unsigned long)player;
            player_offset=eax(player_offset<<2);
            play_positioned_sound(use_heal_sound,(krand()&127UL)+4032,256,
                (long *)((unsigned char *)&horizontal_x+player_offset),
                (long *)((unsigned char *)&horizontal_y+player_offset),1);
            new_tile=(short)ebx(91);
            wall=(long)eax(activation_near_wall);
            held=dx(activation_near_wall);
            wall_offset=eax((unsigned long)wall<<5);
            use_held_wall[player]=held;
            QUERY_WORD(wall_offset,WALL_PICNUM)=new_tile;
        }
    }

    player=(long)eax((short)raw_player);
    word_offset=eax((unsigned long)(player+player));
    if (WORD_AT(use_held_wall,word_offset)<0)
        goto activation;
    timer_word=dx(WORD_AT(use_heal_timer,word_offset));
    timer_word=dx((short)((int)timer_word-3));
    (void)edi((short)raw_player);
    WORD_AT(use_heal_timer,word_offset)=timer_word;

    /* Charge three ticks and catch up in 120-tick healing intervals. */
    for (;;) {
        word_offset=eax((unsigned long)(live_edi()*2));
        timer_word=bx(WORD_AT(use_heal_timer,word_offset));
        if (timer_word>=0)
            break;
        timer_word=cx(timer_word);
        player_offset=edx((unsigned long)live_edi());
        timer_word=cx((short)(timer_word+120));
        player_offset=edx(player_offset<<2);
        WORD_AT(use_heal_timer,word_offset)=timer_word;
        play_positioned_sound(use_heal_sound,(krand()&127UL)+4032,256,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)&horizontal_y+player_offset),1);
        (void)adjust_player_status(live_edi(),2);
    }

activation:
    player=(long)eax((short)raw_player);
    latch.word=ax(activation_latch[player]);
    latch.byte[0]=al(0);
    latch.byte[1]=ah(latch.byte[1]&4);
    if ((long)eax(latch.word)!=0)
        goto exit_action;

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
                 hold_edi=live_edi(),
                 next_x=WALL_AT(next_offset).x,
                 next_y=(long)ebx(WALL_AT(next_offset).y),
                 (void)edi(hold_edi),
                 point.x=ADD32(x,next_x)>>1,
                 point.y=ADD32(y,next_y)>>1,
                 &point.y),0);
        }
    }

    keep_player(raw_player);
    index=cx(activation_near_sprite);
    if (index<0)
        goto exit_action;
    offset=eax(eax((long)index)*sizeof(ActivationSprite));
    tags.word=dx(SPRITE_AT(offset).lotag);
    tags.byte[1]=dh(0);
    if ((long)edx(tags.word)!=4)
        goto exit_action;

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

exit_action:
    return activation_ebp();
}
