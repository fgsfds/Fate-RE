/* Vertical movement and pose before wall use. The owner supplies SI
   and the input word at ESP+24. The private call uses ESP+20 for its
   return address. The in-frame path leaves the event there untouched.
   Packed layouts and ksgn from Build Engine & Tools, copyright (c)
   1993-1997 Ken Silverman. See BUILDLIC.TXT. */
#include "plgeom.h"

/* The original uses the first three slots for coordinates and geometry
   elsewhere. The sprite lookup saves the player at ESP+12. Watcom
   spills the sector pointer to ESP+16 during the shallow-water call. */
typedef struct {
    long y, x, geometry;
    volatile long sprite_player;
} VerticalLocals;
typedef char vertical_locals_size[sizeof(VerticalLocals)==16 ? 1 : -1];


/* Empty constraints expose the live registers without adding code.
   Return the live EBP and preserve the player in ESI. */
extern long vertical_ebp(void);
#pragma aux vertical_ebp = "" value [ebp] modify exact [];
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
extern short quiet_zero(short);
#pragma aux quiet_zero = "" parm [ax] value [ax] modify exact [edi];
extern short ax(short);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
extern short dx(short);
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
extern short cx(short);
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
extern short bx(short);
#pragma aux bx = "" parm [bx] value [bx] modify exact [];

extern unsigned long krand(void);
#pragma aux krand value [eax] modify exact [eax];
extern void play_positioned_sound(const char *, int, int, volatile long *, volatile long *, int);
#pragma aux play_positioned_sound parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

#define ADD32(a,b) ((long)((unsigned long)(a)+(unsigned long)(b)))
#define WORD_AT(array,offset) (*(volatile short *)((volatile unsigned char *)&(array)+(offset)))

extern volatile short horizontal_angle[16];
extern long horizontal_x[16], horizontal_y[16], horizontal_z[16];
extern short horizontal_sector[16];
extern volatile long mouse_status[16];
extern int adjust_player_status(int, int);
#pragma aux adjust_player_status parm [eax] [edx] value [eax] modify exact [eax edx];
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

extern volatile short horizontal_player_sprite[16];
extern volatile long horizontal_ceiling_z, horizontal_ceiling_hit;
extern unsigned long after_bx(unsigned long);
#pragma aux after_bx = "" parm [ecx] value [ecx] modify exact [ebx];
extern unsigned long live_ebx(void);
#pragma aux live_ebx = "" value [ebx] modify exact [];
extern unsigned char live_dh(void);
#pragma aux live_dh = "" value [dh] modify exact [];
extern void reserve_clock(void);
#pragma aux reserve_clock = "" modify exact [eax ecx ebx];
extern void reserve_height(void);
#pragma aux reserve_height = "" modify exact [ebx ecx];
#define ULONG_AT(array,offset) (*(volatile unsigned long *)((volatile unsigned char *)&(array)+(offset)))
extern long horizontal_clip(long *,long *,long *,short *,long,long,long,long,long,int);
#pragma aux horizontal_clip parm routine [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];
extern volatile long horizontal_floor_hit;
extern volatile short vertical_water_timer[16];
extern volatile long vertical_clock, vertical_until[16];
extern const char vertical_water_sound[];

extern long ksgn(long);
#pragma aux ksgn = \
    "add ebx, ebx" \
    "sbb eax, eax" \
    "cmp eax, ebx" \
    "adc al, 0" \
    parm nomemory [ebx] \
    modify exact [eax ebx];

extern volatile short entry_defer_mode_change[16], vertical_timer[16];
extern volatile long entry_hit_x[16], entry_hit_y[16];
extern long absolute_long(long);
#pragma aux absolute_long parm [eax] value [eax] modify exact [eax];

extern volatile long vertical_velocity[16];
extern volatile unsigned char pose_player_mode[16];
extern volatile long board_state_5ae1c[16];
extern volatile short pose_numsectors;
extern const char pose_damage_sound[];
extern int setsprite(int, long, long, long);
#pragma aux setsprite parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
#define SUB32(a,b) ((long)((unsigned long)(a)-(unsigned long)(b)))
#define LONG_AT(array,offset) (*(volatile long *)((volatile unsigned char *)&(array)+(offset)))

long update_vertical_pose(long raw_player, volatile unsigned long input_home);
#pragma aux update_vertical_pose parm caller [esi] [] value [ebp] modify exact [eax ebx ecx edx edi];

long update_vertical_pose(long raw_player, volatile unsigned long input_home)
{
    long player, sector, tag;
    unsigned long word_offset, player_offset, sector_stride;
    short timer_word;
    VerticalLocals locals;
    long damage, adjusted, range_x, range_y, ceiling, floor, hit_z, z, view, shifted, sprite_index;
    unsigned long mode, sprite_offset;
    short facing, checked_sector;

    long velocity, knock_x, knock_y;

    long target, timer, until, clock, fast, delta, quarter_velocity, sign;
    unsigned long floor_kind;

    /* Compute the standing target, then apply the shallow-water target and
       current. The short timers and clock remain separate game state. */
    player=(long)ebx((short)raw_player);
    word_offset=(unsigned long)(player+player);
    target=edi((long)horizontal_ceiling_hit);
    timer=(long)eax(WORD_AT(vertical_timer,word_offset));
    target=edi(SUB32(target,0x2400));
    timer=(long)eax((unsigned long)timer<<8);
    sector=(long)edx(WORD_AT(horizontal_sector,word_offset));
    target=edi(ADD32(target,timer));
    sector_stride=eax((unsigned long)sector);
    sector_stride=eax(sector_stride<<2);
    sector_stride=eax(sector_stride+(unsigned long)sector);
    tag=(long)eax(SECTOR_AT(sector_stride*8).lotag);
    if (tag==4) {
        floor_kind=eax(horizontal_floor_hit);
        floor_kind=eax(floor_kind&0xc000UL);
        if (floor_kind!=0xc000UL) {
            target=edi((long)horizontal_ceiling_hit);
            player_offset=eax((unsigned long)player);
            ceiling=(long)edx(horizontal_ceiling_hit);
            player_offset=eax(player_offset<<2);
            ceiling=(long)edx(SUB32(ceiling,0xa00));
            z=(long)ecx(LONG_AT(horizontal_z,player_offset));
            target=edi(SUB32(target,0x800));
            if (ceiling<=z) {
                (void)horizontal_clip((long *)((unsigned char *)&horizontal_x+player_offset),
                                      (long *)((unsigned char *)&horizontal_y+player_offset),
                                      (long *)ebx((unsigned long)&horizontal_z+player_offset),
                                      (short *)((unsigned char *)&horizontal_sector+word_offset),
                                      -0xc000L,-0xc000L,128,1024,1024,0);
                timer_word=ax(WORD_AT(vertical_water_timer,word_offset));
                if (timer_word>=0) {
                    WORD_AT(vertical_water_timer,word_offset)=dx((short)((int)timer_word-3));
                    for (;;) {
                        player=(long)edx((short)raw_player);
                        word_offset=eax((unsigned long)(player+player));
                        timer_word=bx(WORD_AT(vertical_water_timer,word_offset));
                        if (timer_word>=0)
                            break;
                        timer=(long)after_bx(live_ebx());
                        timer=(long)ecx(timer+120);
                        player_offset=edx((unsigned long)player<<2);
                        WORD_AT(vertical_water_timer,word_offset)=(short)timer;
                        play_positioned_sound(vertical_water_sound,(krand()&127UL)+4032,256,
                            (long *)((unsigned char *)&horizontal_x+player_offset),
                            (long *)((unsigned char *)&horizontal_y+player_offset),1);
                    }
                }
            }
        }
    }

    ceiling=(long)eax(horizontal_ceiling_z);
    ceiling=(long)eax(ADD32(ceiling,0x1000));
    if (target<ceiling) {
        hit_z=(long)eax(horizontal_ceiling_hit);
        target=edi(horizontal_ceiling_z);
        target=edi(ADD32(target,hit_z));
        target=edi(target>>1);
    }

    player=(long)eax((short)raw_player);
    player_offset=eax((unsigned long)player<<2);
    /* Low input bits request jump and duck. The high byte carries run. */
    if (LONG_AT(mouse_status,player_offset)>=0) {
        (void)edx(input_home);
        (void)dh(0);
        (void)dl((unsigned char)live_edx()&1);
        if ((long)edx((short)live_edx())>0) {
            (void)edx(input_home);
            clock=(long)ecx(vertical_clock);
            (void)dl(0);
            until=(long)ebx(LONG_AT(vertical_until,player_offset));
            (void)dh(live_dh()&1);
            if (until<=clock) {
                ceiling=(long)ebx(horizontal_ceiling_hit);
                z=(long)ecx(LONG_AT(horizontal_z,player_offset));
                ceiling=(long)ebx(SUB32(ceiling,0x2400));
                if (ceiling<=z) {
                    (void)eax((short)live_edx());
                    target=edi(SUB32(target,0x2000));
                    if (live_eax()==0)
                        goto down_key;
                    target=edi(SUB32(live_edi(),0x2000));
                }
            } else {
                velocity=LONG_AT(vertical_velocity,player_offset);
                reserve_height();
                velocity=SUB32(velocity,0xc0);
                fast=(long)(short)edx(live_edx());
                LONG_AT(vertical_velocity,player_offset)=velocity;
                if (fast!=0)
                    LONG_AT(vertical_velocity,player_offset)=(long)edx(SUB32(velocity,0xc0));
            }
        }

down_key:
        (void)eax(input_home);
        (void)ah(0);
        (void)al((unsigned char)live_eax()&2);
        if ((long)eax((short)live_eax())>0) {
            (void)edx(input_home);
            player=(long)eax((short)raw_player);
            clock=vertical_clock;
            reserve_height();
            player_offset=eax((unsigned long)player<<2);
            (void)dl(0);
            until=(long)ebx(LONG_AT(vertical_until,player_offset));
            (void)dh(live_dh()&1);
            if (until<=clock) {
                (void)eax((short)live_edx());
                target=edi(ADD32(target,0xc00));
                if (live_eax()==0)
                    goto damping;
                target=edi(ADD32(live_edi(),0xc00));
            } else {
                velocity=(long)ebx(LONG_AT(vertical_velocity,player_offset));
                velocity=(long)ebx(ADD32(velocity,0xc0));
                fast=(long)edx((short)live_edx());
                LONG_AT(vertical_velocity,player_offset)=velocity;
                if (fast!=0)
                    LONG_AT(vertical_velocity,player_offset)=(long)ecx(ADD32(velocity,0xc0));
            }
        }
    }

damping:
    /* Move towards the target after the deadline. Otherwise damp the
       existing velocity with the signed Build helper. */
    player=(long)edx((short)raw_player);
    player_offset=edx((unsigned long)player<<2);
    clock=vertical_clock;
    reserve_clock();
    if (clock>=LONG_AT(vertical_until,player_offset)) {
        z=LONG_AT(horizontal_z,player_offset);
        reserve_clock();
        if (target>z) {
            ULONG_AT(vertical_velocity,player_offset)+=0x60UL;
        } else {
            delta=(long)ebx(target);
            delta=(long)ebx(SUB32(delta,z));
            velocity=(long)eax(delta);
            velocity=(long)eax((unsigned long)velocity<<2);
            velocity=(long)eax(SUB32(velocity,delta));
            LONG_AT(vertical_velocity,player_offset)=velocity>>5;
        }
    } else {
        quarter_velocity=(long)eax(LONG_AT(vertical_velocity,player_offset));
        velocity=(long)ebx(LONG_AT(vertical_velocity,player_offset));
        quarter_velocity=(long)eax(quarter_velocity>>2);
        velocity=(long)ebx(SUB32(velocity,quarter_velocity));
        LONG_AT(vertical_velocity,player_offset)=velocity;
        sign=ksgn(velocity);
        ULONG_AT(vertical_velocity,player_offset)-=(unsigned long)sign;
    }

    /* Integrate the current player's Z, then clamp against its sector floor. */
    player=(long)edx((short)raw_player);
    player_offset=eax((unsigned long)player);
    player_offset=eax(player_offset<<2);
    velocity=(long)ebx(LONG_AT(vertical_velocity,player_offset));
    z=(long)ecx(LONG_AT(horizontal_z,player_offset));
    z=(long)ecx(ADD32(z,velocity));
    sector=(long)ebx(WORD_AT(horizontal_sector,(unsigned long)player*2));
    sector_stride=edx((unsigned long)sector);
    sector_stride=edx(sector_stride<<2);
    sector_stride=edx(sector_stride+(unsigned long)sector);
    sector_stride=edx(sector_stride<<3);
    floor=edi(
        SECTOR_AT(sector_stride).floorz);
    LONG_AT(horizontal_z,player_offset)=z;
    if (z>floor)
        LONG_AT(horizontal_z,player_offset)=(long)edx(SUB32(floor,0x400));

    /* The hit vector, defer flag and timer are the first slots here. They
       remain separate from the current player's Z integration above. */
    if (entry_hit_x[0]!=0 || entry_hit_y[0]!=0) {
        short deferred=(short)edx(1);
        shifted=(long)eax(entry_hit_x[0]);
        entry_defer_mode_change[0]=deferred;
        shifted=(long)eax(shifted>>3);
        knock_x=(long)edx(entry_hit_x[0]);
        knock_x=(long)edx(SUB32(knock_x,shifted));
        shifted=(long)eax(entry_hit_y[0]);
        knock_y=(long)ebx(entry_hit_y[0]);
        shifted=(long)eax(shifted>>3);
        entry_hit_x[0]=knock_x;
        knock_y=(long)ebx(SUB32(knock_y,shifted));
        knock_x=(long)eax(knock_x);
        entry_hit_y[0]=knock_y;
        if (absolute_long(knock_x)<0x1000)
            entry_hit_x[0]=(long)ecx(0);
        if (absolute_long(entry_hit_y[0])<0x1000)
            entry_hit_y[0]=edi(0);
        vertical_timer[0]=(short)ebx(0);
    } else if (absolute_long(vertical_velocity[0])<0x14) {
        short no_defer=(short)edi(0);
        short no_timer=(short)eax(0);
        entry_defer_mode_change[0]=no_defer;
        vertical_timer[0]=quiet_zero(no_timer);
    }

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
    floor=(long)ebx(SECTOR_AT(sector_stride*8).floorz);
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
        (void)edx(input_home);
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

        (void)eax(input_home);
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
    locals.sprite_player=player;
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
    sprite_offset=eax((unsigned long)sprite_index*sizeof(PlayerSprite));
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
        adjusted=(long)eax(locals.sprite_player);
    }
    (void)adjust_player_status(adjusted,damage);

use_wall:
    return vertical_ebp();
}
